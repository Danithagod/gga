"""Unit tests for the Adaption Labs training & data backend (`training/adaption/`)."""

from __future__ import annotations

import json
import tarfile
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from architectures.arch1_surprise_kv.train import main as arch1_train_main
from architectures.arch2_split_reflex_planner.train import main as arch2_train_main
from architectures.arch3_latent_world_option_critic.train import main as arch3_train_main
from gga_core.dataset import (
    DataLeakageError,
    SubgoalNode,
    TrajectoryRecord,
    TrajectoryStep,
    save_trajectory_jsonl,
)
from gga_core.protocol_helpers import Genre, Phase, make_sequence_step
from training.adaption.config import (
    ADAPTION_RESPONSES_MODELS,
    AdaptionCreditBudgetConfig,
    AdaptionTrainingConfig,
)
from training.adaption.export import export_dpo_jsonl, export_sft_jsonl
from training.adaption.runner import (
    download_and_extract_checkpoint,
    submit_autoscientist_run,
)


def _sample_records(tmp_path: Path, *, include_rejected: bool = True) -> list[TrajectoryRecord]:
    frame_file = tmp_path / "frame_0004.jpg"
    frame_file.write_bytes(b"\xff\xd8\xff\xe0MOCKJPEG")
    step_meta: dict[str, Any] = {}
    if include_rejected:
        step_meta["student_rejected_action"] = {"tool": "press_key", "params": {"key": "ArrowLeft"}}
        step_meta["failure_trigger"] = "death"
    return [
        TrajectoryRecord(
            episode_id="ep_train_01",
            game_id="racing_001",
            game_path="train_games/racing/racing_001.html",
            genre=Genre.RACING,
            brief_description="Stay on the track and collect gold orbs.",
            brief_controls="Arrow keys to steer, Space to boost.",
            clock_mode="pause_the_clock",
            viewport=(1600, 1000),
            steps=[
                TrajectoryStep(
                    frame=4,
                    elapsed_s=0.2,
                    frame_paths=[str(frame_file)],
                    phase=Phase.ACTIVE,
                    goal="Steer toward gold orb",
                    subgoal_hierarchy=[SubgoalNode("align_car", "active")],
                    accomplished=["exit_menu"],
                    target_xy=(0.74, 0.31),
                    action_sequence=[make_sequence_step(keys=["ArrowRight"], duration_ms=200)],
                    source="dagger" if include_rejected else "oracle",
                    metadata=step_meta,
                )
            ],
        )
    ]


def test_adaption_credit_budget_and_yaml_presets() -> None:
    budget = AdaptionCreditBudgetConfig()
    assert budget.total_credits_usd == pytest.approx(500.0)
    cost = budget.estimate_responses_cost_usd(
        "qwen4-35b-a3b",
        uncached_input_tokens=1_000_000,
        cached_input_tokens=10_000_000,
        output_tokens=1_000_000,
    )
    assert cost == pytest.approx(0.06 + 0.03 + 0.36)
    assert ADAPTION_RESPONSES_MODELS["qwen3.5-397b"].supports_image is True

    for preset in (
        "training/adaption/configs/arch2_s1_sft.yaml",
        "training/adaption/configs/arch2_s1_dpo.yaml",
        "training/adaption/configs/arch2_s2_coach_sft.yaml",
    ):
        cfg = AdaptionTrainingConfig.from_yaml(preset)
        assert cfg.processing_mode == "raw"

    with pytest.raises(ValueError, match="arch3"):
        AdaptionTrainingConfig(arch_target="arch3")


def test_adaption_sft_dpo_exporters_and_anti_leakage(tmp_path: Path) -> None:
    records = _sample_records(tmp_path, include_rejected=True)

    sft_out = tmp_path / "sft.jsonl"
    sft_summary = export_sft_jsonl(records, sft_out, arch_target="arch2_s1")
    assert sft_summary.rows_written == 1
    row = json.loads(sft_out.read_text(encoding="utf-8").strip())
    assert row["image"].startswith("data:image/jpeg;base64,")
    assert "Viewport: 1600x1000" in row["prompt"] and "Strategic Goal:" in row["prompt"]
    parsed_completion = json.loads(row["completion"])
    assert parsed_completion["target_xy"] == [740, 310]
    assert "steps" in parsed_completion and "thought" in parsed_completion

    dpo_out = tmp_path / "dpo.jsonl"
    dpo_summary = export_dpo_jsonl(records, dpo_out, arch_target="arch2_s1")
    assert dpo_summary.rows_written == 1
    dpo_row = json.loads(dpo_out.read_text(encoding="utf-8").strip())
    assert "chosen" in dpo_row and "rejected" in dpo_row
    chosen_obj = json.loads(dpo_row["chosen"])
    rejected_obj = json.loads(dpo_row["rejected"])
    assert set(chosen_obj.keys()) == set(rejected_obj.keys()) == {"thought", "target_xy", "steps"}
    assert rejected_obj["steps"][0]["keys"] == ["ArrowLeft"]
    assert dpo_row["failure_trigger"] == "death"

    # Anti-leakage guard MUST block eval_games/ from ever being exported to Adaption
    leaked = _sample_records(tmp_path, include_rejected=False)
    leaked[0].game_path = "eval_games/human_racer/index.html"
    with pytest.raises(DataLeakageError):
        export_sft_jsonl(leaked, tmp_path / "leaked.jsonl")


def test_adaption_sdk_submission_and_checkpoint_download(tmp_path: Path) -> None:
    records = _sample_records(tmp_path, include_rejected=True)
    ds_file = tmp_path / "trajectories.jsonl"
    save_trajectory_jsonl(records, ds_file)

    # Build a realistic fake .tgz checkpoint containing Hugging Face LoRA adapter files
    src_ckpt = tmp_path / "fake_lora"
    src_ckpt.mkdir()
    (src_ckpt / "adapter_config.json").write_text('{"r": 16}', encoding="utf-8")
    (src_ckpt / "adapter_model.safetensors").write_bytes(b"SAFETENSORS_MOCK")
    tgz_fixture = tmp_path / "fixture.tgz"
    with tarfile.open(tgz_fixture, "w:gz") as tar:
        tar.add(src_ckpt / "adapter_config.json", arcname="adapter_config.json")
        tar.add(src_ckpt / "adapter_model.safetensors", arcname="adapter_model.safetensors")

    calls: dict[str, Any] = {}

    class _FakeDatasets:
        def upload_file(self, path: str, **kwargs: Any) -> Any:
            calls["upload"] = {"path": path, **kwargs}
            return SimpleNamespace(dataset_id="ds_gga_001")

    class _FakeStreaming:
        @contextmanager
        def download(self, run_id: str) -> Any:
            calls["download_run_id"] = run_id

            class _Resp:
                def stream_to_file(self, dest: str) -> None:
                    Path(dest).write_bytes(tgz_fixture.read_bytes())

            yield _Resp()

    class _FakeAutoScientist:
        with_streaming_response = _FakeStreaming()

        def create(self, **kwargs: Any) -> Any:
            calls["create"] = kwargs
            return SimpleNamespace(
                id="run_gga_dpo_42",
                status="running",
                model=kwargs["model"],
            )

        def get(self, run_id: str) -> Any:
            return SimpleNamespace(id=run_id, status="succeeded", download_available=True)

    fake_client = SimpleNamespace(
        datasets=_FakeDatasets(),
        autoscientist=_FakeAutoScientist(),
    )

    cfg = AdaptionTrainingConfig(
        arch_target="arch2_s1",
        base_model="Qwen/Qwen3.5-4B",
        training_method="alignment",
        alignment_dpo_fraction=0.5,
        warm_start="run_gga_sft_01",
        output_dir=str(tmp_path / "out"),
    )
    res = submit_autoscientist_run(ds_file, cfg, dry_run=False, client=fake_client)
    assert res.run_id == "run_gga_dpo_42"
    assert calls["create"]["training_method"] == "alignment"
    assert calls["create"]["alignment_dpo_fraction"] == 0.5
    assert calls["create"]["warm_start"] == "run_gga_sft_01"

    dl = download_and_extract_checkpoint("run_gga_dpo_42", tmp_path / "downloads", client=fake_client)
    assert dl["has_adapter_config"] is True
    assert dl["has_adapter_safetensors"] is True


def test_arch_train_cli_adaption_backend_wiring(tmp_path: Path) -> None:
    records = _sample_records(tmp_path, include_rejected=True)
    ds_file = tmp_path / "trajectories.jsonl"
    save_trajectory_jsonl(records, ds_file)

    r1 = arch1_train_main(
        [
            "--dataset",
            str(ds_file),
            "--backend",
            "adaption",
            "--adaption-output-dir",
            str(tmp_path / "a1"),
            "--dry-run",
        ]
    )
    assert r1["backend"] == "adaption" and r1["status"] == "dry_run_validated"

    r2 = arch2_train_main(
        [
            "--dataset",
            str(ds_file),
            "--backend",
            "adaption",
            "--adaption-config",
            "training/adaption/configs/arch2_s1_dpo.yaml",
            "--dry-run",
        ]
    )
    assert r2["backend"] == "adaption" and r2["training_method"] == "alignment"

    with pytest.raises(ValueError, match="LatentWorldStateModule"):
        arch3_train_main(["--dataset", str(ds_file), "--backend", "adaption", "--dry-run"])
