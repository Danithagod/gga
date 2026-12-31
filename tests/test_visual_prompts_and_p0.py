"""Tests for P0 zero-training visual prompting, Decoupled Grounding, Qwen4/DSL, guards, and P3.1 export fixes."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from PIL import Image

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent
from architectures.arch2_split_reflex_planner.blackboard import (
    BlackboardSnapshot,
    FailureScratchpad,
)
from architectures.arch2_split_reflex_planner.config import Arch2Config
from architectures.arch2_split_reflex_planner.vlm_client import (
    OpenAICompatibleVLMClient,
    OpenAIVLMSystem1Backend,
    OpenAIVLMSystem2Backend,
    VLMHTTPConfig,
    encode_frames_for_vlm,
    parse_terse_dsl,
    sanitize_predicted_steps,
)
from gga_core.dataset import SubgoalNode, TrajectoryRecord, TrajectoryStep
from gga_core.official import Observation, tools as official_tools
from gga_core.protocol_helpers import Genre, Phase, make_sequence_step
from gga_core.visual_prompts import (
    compute_changed_pixel_fraction,
    compute_playfield_dhash,
    hamming_distance_64,
    render_coordinate_ruler_overlay,
    render_labeled_contact_sheet,
    render_motion_trails_overlay,
    render_retry_crosshair,
)
from training.adaption.export import (
    export_dpo_jsonl,
    export_sft_jsonl,
    export_unsloth_messages_jsonl,
)


def _rgb_to_jpg(rgb: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def test_visual_prompt_overlays_preserve_dimensions_and_draw_cues() -> None:
    base = np.full((320, 480, 3), 40, dtype=np.uint8)
    ruled = render_coordinate_ruler_overlay(base, grid_alpha=0.30, show_labels=True)
    assert ruled.shape == base.shape
    assert not np.array_equal(ruled, base)  # ruler grid & border labels rendered cleanly

    # Moving bright box across two frames -> motion trail overlay modifies pixels without changing shape
    f0 = np.full((240, 320, 3), 18, dtype=np.uint8)
    f0[100:120, 40:60, :] = 240
    f1 = np.full((240, 320, 3), 18, dtype=np.uint8)
    f1[100:120, 120:140, :] = 240
    trailed = render_motion_trails_overlay([f0, f1], min_disp_frac=0.03)
    assert trailed.shape == f1.shape
    assert not np.array_equal(trailed, f1)

    # Retry crosshair draws bright red ring around previous click
    crossed = render_retry_crosshair(base, (500, 500))
    assert crossed.shape == base.shape
    assert int(crossed[:, :, 0].max()) > 200

    # White-gutter labeled contact sheet for System 2 Coach
    sheet = render_labeled_contact_sheet(
        [(f0, "[1] t=-4.0s"), (f1, "[2] t=-2.0s"), (base, "[3] NOW")],
        gutter_px=12,
        tile_width=240,
    )
    assert sheet.ndim == 3 and sheet.shape[2] == 3
    assert sheet.shape[1] == 2 * 240 + 3 * 12
    # Top-left gutter corner is bright white
    assert int(sheet[2, 2, 0]) > 230

    # dHash distinguishes different playfields and ignores minor HUD-bar changes
    h_a = compute_playfield_dhash(f0)
    h_b = compute_playfield_dhash(f1)
    f0_hud = f0.copy()
    f0_hud[:10, :, :] = 255  # top HUD strip only (<8% crop margin)
    assert hamming_distance_64(h_a, compute_playfield_dhash(f0_hud)) == 0
    assert compute_changed_pixel_fraction(f0, f0) == 0.0
    assert compute_changed_pixel_fraction(f0, f1) >= 0.01
    assert isinstance(h_b, int)


def test_terse_dsl_parser_and_qwen4_reasoning_extraction() -> None:
    steps, xy, thought = parse_terse_dsl(
        "click 500 750 # hit Start button",
        viewport=(1600, 1000),
        horizon_steps=4,
    )
    assert len(steps) == 2
    assert steps[0]["buttons"] == ["left"]
    assert 798 <= steps[0]["x"] <= 801 and 748 <= steps[0]["y"] <= 751
    assert xy == pytest.approx((0.5, 0.75), abs=1e-3)
    assert "Start" in thought

    seq_steps, seq_xy, _ = parse_terse_dsl(
        "seq 200 d+Space click 720 310; 200 d # strafe right and fire",
        viewport=(1600, 1000),
        horizon_steps=4,
    )
    assert len(seq_steps) == 2
    assert seq_steps[0]["keys"] == ["d", "Space"]
    assert seq_steps[0]["buttons"] == ["left"]
    assert seq_steps[1]["keys"] == ["d"]
    assert seq_xy == pytest.approx((0.72, 0.31), abs=1e-3)

    drag_steps, drag_xy, _ = parse_terse_dsl(
        "drag 200 500 800 500 # drag card to board",
        viewport=(1000, 1000),
        horizon_steps=4,
    )
    assert len(drag_steps) == 3
    assert drag_steps[0]["buttons"] == ["left"] and drag_steps[1]["buttons"] == ["left"]
    assert drag_xy == pytest.approx((0.8, 0.5), abs=1e-3)

    # Verify Qwen4 `reasoning` field extraction AND `reasoning_effort` request forwarding
    seen_payloads: list[dict[str, Any]] = []

    class _FakeResp:
        status_code = 200

        def raise_for_status(self) -> None:
            pass

        def json(self) -> dict[str, Any]:
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"thought":"go right","target_xy":[600,400],"steps":[{"keys":["d"],"duration_ms":200}]}',
                            "reasoning": "Qwen4 internal chain of thought",
                        }
                    }
                ]
            }

    class _FakeHttp:
        def post(self, url: str, json: dict[str, Any], headers: dict[str, str]) -> _FakeResp:
            seen_payloads.append(json)
            return _FakeResp()

        def close(self) -> None:
            pass

    client = OpenAICompatibleVLMClient(
        VLMHTTPConfig(
            base_url="http://127.0.0.1:18080/v1",
            model="Qwen/Qwen4-35B-A3B-FP8",
            reasoning_effort="low",
        ),
        http_client=_FakeHttp(),  # type: ignore[arg-type]
    )
    parsed = client.chat_json(system_prompt="sys", user_text="usr", image_blocks=[])
    assert parsed["_reasoning"] == "Qwen4 internal chain of thought"
    assert seen_payloads[0]["reasoning_effort"] == "low"
    assert "response_format" not in seen_payloads[0]  # avoids vLLM #78399 under MTP


def test_decoupled_grounding_contact_sheet_scratchpad_and_scene_epoch() -> None:
    # 1. Decoupled Grounding: single_image sends ONLY 1 image block even when prev_frame is provided
    f0 = np.full((160, 160, 3), 25, dtype=np.uint8)
    f1 = np.full((160, 160, 3), 25, dtype=np.uint8)
    f1[50:80, 90:120, 1] = 240
    blocks = encode_frames_for_vlm(
        f0, f1, image_mode="single_image", enable_visual_overlays=True, last_click_norm1000=(500, 500)
    )
    assert len(blocks) == 1

    # 2. FailureScratchpad enforces max 8 rules, strike 1 soft -> strike 2+ hard, and 150s TTL
    sp = FailureScratchpad(max_rules=8, ttl_s=150.0)
    assert sp.record_failure("k1", "Space failed on menu", now=100.0) == 1
    assert "SOFT WARN" in sp.active_rules(now=110.0)[0]
    assert sp.record_failure("k1", "Space failed on menu", now=120.0) == 2
    assert "HARD AVOID" in sp.active_rules(now=125.0)[0]
    assert sp.active_rules(now=300.0) == []  # expired after 150s TTL

    # 3. System 2 Coach receives multi-frame contact sheet & bumps epoch on restart/scene cuts
    s2_contact_counts: list[int] = []

    class _RecordingS2:
        accepts_contact_sheet = True

        def plan_update(self, info, frame_rgb, frame_num, last_action, current_blackboard, *, contact_frames=None):
            s2_contact_counts.append(len(contact_frames or []))
            return {"goal": "Play active arena"}

    agent = SplitReflexPlannerAgent(
        config=Arch2Config(enable_async_thread=False),
        system2_backend=_RecordingS2(),
    )
    try:
        tspecs = list(official_tools(640, 640))
        o1 = Observation(image=_rgb_to_jpg(f0), elapsed_s=0.0, info={"width": 640, "height": 640}, frame=0)
        o2 = Observation(image=_rgb_to_jpg(f1), elapsed_s=2.0, info={"width": 640, "height": 640}, frame=40)
        agent.step(o1, tspecs)
        epoch_before = agent.system2._game_epoch
        agent.on_game_restarted(o2, tspecs)
        assert agent.system2._game_epoch == epoch_before + 1

        # After 2+ seconds, System 2 builds a multi-frame contact sheet
        o3 = Observation(image=_rgb_to_jpg(f0), elapsed_s=4.2, info={"width": 640, "height": 640}, frame=84)
        agent.system2.submit_observation(o3, urgent=True)
        agent.system2.step_once_sync()
        assert max(s2_contact_counts) >= 2
    finally:
        agent.close()


def test_p31_export_unified_schema_dsl_messages_and_colab_compat(tmp_path: Path) -> None:
    f0 = tmp_path / "f0.jpg"
    f1 = tmp_path / "f1.jpg"
    arr0 = np.full((160, 240, 3), 20, dtype=np.uint8)
    arr1 = arr0.copy()
    arr1[60:90, 120:160, 2] = 240
    f0.write_bytes(_rgb_to_jpg(arr0))
    f1.write_bytes(_rgb_to_jpg(arr1))

    rec = TrajectoryRecord(
        episode_id="ep_p31",
        game_id="shooter_p31",
        game_path="train_games/top_down_shooter/shooter_p31.html",
        genre=Genre.TOP_DOWN_SHOOTER,
        brief_description="Blast drones and collect amber cells.",
        brief_controls="WASD move, left click shoot.",
        clock_mode="pause_the_clock",
        viewport=(1600, 1000),
        steps=[
            TrajectoryStep(
                frame=4,
                elapsed_s=0.2,
                frame_paths=[str(f0), str(f1)],
                phase=Phase.ACTIVE,
                goal="Shoot blue target",
                subgoal_hierarchy=[SubgoalNode("aim_shoot", "active")],
                accomplished=[],
                target_xy=(0.60, 0.45),
                action_sequence=[make_sequence_step(keys=["d"], buttons=["left"], x=960, y=450, duration_ms=200)],
                source="dagger",
                metadata={
                    "thought": "Active: strafe right and fire at target [600,450]",
                    "student_rejected_action": [make_sequence_step(keys=["a"], duration_ms=200)],
                    "failure_trigger": "stagnation",
                },
            )
        ],
    )

    # 1. JSON SFT + DPO export: identical keys & [0..1000] coords
    sft_p = tmp_path / "sft.jsonl"
    export_sft_jsonl([rec], sft_p, arch_target="arch2_s1", image_mode="single_image")
    sft_row = json.loads(sft_p.read_text(encoding="utf-8").strip())
    comp = json.loads(sft_row["completion"])
    assert comp["target_xy"] == [600, 450]
    assert comp["steps"][0]["x"] == 600 and comp["steps"][0]["y"] == 450

    dpo_p = tmp_path / "dpo.jsonl"
    export_dpo_jsonl([rec], dpo_p, arch_target="arch2_s1", image_mode="single_image")
    dpo_row = json.loads(dpo_p.read_text(encoding="utf-8").strip())
    ch = json.loads(dpo_row["chosen"])
    rj = json.loads(dpo_row["rejected"])
    assert set(ch.keys()) == set(rj.keys()) == {"thought", "target_xy", "steps"}
    assert rj["steps"][0]["keys"] == ["a"]

    # 2. Terse DSL SFT + DPO export
    dpo_dsl = tmp_path / "dpo_dsl.jsonl"
    export_dpo_jsonl([rec], dpo_dsl, arch_target="arch2_s1", output_format="dsl")
    dsl_row = json.loads(dpo_dsl.read_text(encoding="utf-8").strip())
    assert dsl_row["chosen"].startswith("seq 200 d click 600 450")
    assert dsl_row["rejected"].startswith("seq 200 a")

    # 3. Unsloth `messages` JSONL export (1:1 system + user + assistant + coord QA replay)
    msg_p = tmp_path / "unsloth_messages.jsonl"
    export_unsloth_messages_jsonl(
        [rec],
        msg_p,
        arch_target="arch2_s1",
        include_system_prompt=True,
        include_coord_qa_replay=True,
        coord_qa_stride=1,
    )
    msg_lines = [json.loads(ln) for ln in msg_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(msg_lines) >= 2  # 1 trajectory row + 1 coord_qa_replay row
    msg_row = msg_lines[0]
    assert [m["role"] for m in msg_row["messages"]] == ["system", "user", "assistant"]
    assert any(p.get("type") == "image_url" for p in msg_row["messages"][1]["content"])
    assert any(r.get("source") == "coord_qa_replay" for r in msg_lines)

    # 4. Verify Colab notebook JSON is valid and contains merged_16bit + Qwen4 --moe-backend triton + safe LR
    nb = json.loads(Path("notebooks/colab_gga_gpu.ipynb").read_text(encoding="utf-8"))
    nb_src = "\n".join("".join(c.get("source", [])) for c in nb["cells"])
    assert "save_pretrained_merged" in nb_src
    assert "--moe-backend" in nb_src
    assert "Qwen/Qwen4-35B-A3B-FP8" in nb_src
    assert "FINETUNE_VISION_LAYERS = False" in nb_src
    assert "LEARNING_RATE = 3e-5" in nb_src


def test_click_auto_release_guard_preserves_drags() -> None:
    # Stationary single-step button click -> MUST append a release step so DOM click fires
    click_steps = sanitize_predicted_steps(
        [{"buttons": ["left"], "x": 500, "y": 600, "duration_ms": 100}],
        viewport=(1600, 1000),
        horizon_steps=4,
        coords_are_norm1000=True,
    )
    assert len(click_steps) == 2
    assert click_steps[0]["buttons"] == ["left"]
    assert not click_steps[1].get("buttons")

    # Drag with moving coordinates -> MUST NOT append an early release step
    drag_steps = sanitize_predicted_steps(
        [
            {"buttons": ["left"], "x": 200, "y": 300, "duration_ms": 150},
            {"buttons": ["left"], "x": 700, "y": 300, "duration_ms": 200},
        ],
        viewport=(1600, 1000),
        horizon_steps=4,
        coords_are_norm1000=True,
    )
    assert len(drag_steps) == 2
    assert drag_steps[0]["buttons"] == ["left"] and drag_steps[1]["buttons"] == ["left"]

