"""Tests for annotated MP4/WebM gameplay replay recording, store, and Studio Replay API."""

from __future__ import annotations

import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from env.train_state import TrainState
from gga_core.official import Action, Observation, ToolSpec, tools as official_tools
from gga_core.protocol_helpers import Phase
from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.live_play import LivePlayManager
from tools.game_studio.replays import (
    ReplayRecorder,
    ReplayStore,
    find_ffmpeg,
    render_annotated_frame,
)
from tools.game_studio.server import create_app


def _make_jpeg_bytes(color: tuple[int, int, int], size: tuple[int, int] = (320, 200)) -> bytes:
    img = Image.new("RGB", size, color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


class _FakeHarness:
    def __init__(self) -> None:
        self.tick = 0
        self.executor = SimpleNamespace(total_refusals=0)

    def tools(self) -> list[ToolSpec]:
        return list(official_tools(1600, 1000))

    def reset(self) -> Observation:
        self.tick = 0
        return Observation(
            image=_make_jpeg_bytes((20, 30, 60)),
            elapsed_s=0.0,
            info={"description": "Test", "controls": "Arrows", "width": 1600, "height": 1000, "remaining_s": 120.0},
            frame=0,
        )

    def step(self, action: Action) -> tuple[Observation, float, bool, dict[str, Any]]:
        self.tick += 1
        obs = Observation(
            image=_make_jpeg_bytes((min(255, 30 + self.tick * 40), 70, 130)),
            elapsed_s=self.tick * 0.2,
            info={"description": "Test", "controls": "Arrows", "width": 1600, "height": 1000, "remaining_s": 119.0},
            frame=self.tick * 4,
        )
        ts = TrainState(
            score=float(self.tick * 25),
            delta_score=25.0,
            phase=Phase.ACTIVE,
            game_over=False,
            player_xy=(0.3, 0.5),
            goal_xy=(0.8, 0.4),
            has_reset=True,
        )
        return obs, 25.0, False, {"train_state": ts}

    def close(self) -> None:
        pass


class _FakeAgent:
    def __init__(self) -> None:
        self.system1 = SimpleNamespace(last_prediction=None)
        self.calls = 0

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        self.calls += 1
        self.system1.last_prediction = SimpleNamespace(target_xy=(0.75, 0.42))
        return Action(
            tool="sequence",
            params={"steps": [{"keys": ["ArrowRight"], "buttons": ["left"], "x": 1200, "y": 420, "duration_ms": 180}]},
        )

    def diagnostics(self) -> dict[str, Any]:
        return {
            "last_thought": "Aiming right at target cell to score +25 points.",
            "blackboard_goal": "Move right and click glowing target",
            "s1_vlm_stats": {"mean_latency_ms": 180.0, "requests_ok": self.calls, "fallback_count": 0},
        }

    def close(self) -> None:
        pass


def test_render_annotated_frame_even_dimensions_and_overlays() -> None:
    raw = _make_jpeg_bytes((15, 25, 45), size=(961, 641))
    frame = render_annotated_frame(
        raw,
        viewport=(961, 641),
        tick=3,
        max_ticks=30,
        score=75.0,
        delta_score=25.0,
        phase="active",
        model="mPLUG/GUI-Owl-1.5-4B-Instruct",
        action_summary={"tool": "sequence", "keys": ["ArrowRight"], "buttons": ["left"], "x": 500, "y": 300},
        target_xy=[0.52, 0.47],
        player_xy=[0.2, 0.5],
        goal_xy=[0.8, 0.5],
        thought="Moving right toward drone and firing for 25 points.",
        blackboard_goal="Destroy red drones",
        decision_ms=420.5,
        vlm_requests_ok=3,
    )
    assert frame.mode == "RGB"
    assert frame.width % 2 == 0
    assert frame.height % 2 == 0
    assert frame.height > 640  # includes top + bottom diagnostic bars


@pytest.mark.skipif(find_ffmpeg() is None, reason="ffmpeg binary unavailable")
def test_replay_recorder_and_store_roundtrip_and_pruning(tmp_path: Path) -> None:
    replays_dir = tmp_path / "replays"
    rec = ReplayRecorder(
        replays_dir,
        game_id="demo_rep_001",
        title="Demo Replay",
        viewport=(640, 400),
        model="mPLUG/GUI-Owl-1.5-4B-Instruct",
        clock_mode="realtime_20fps",
        source="benchmark",
        fps=2.5,
        max_replays_per_game=2,
    )
    for t in range(4):
        rec.add_frame(
            _make_jpeg_bytes((20 + t * 50, 40, 90), size=(640, 400)),
            tick=t,
            max_ticks=3,
            score=float(t * 10),
            delta_score=10.0 if t > 0 else 0.0,
            phase="active",
            action_summary={"tool": "sequence", "keys": ["Space"] if t > 0 else []},
            target_xy=[0.5, 0.5],
            thought=f"Tick {t} thought",
            decision_ms=250.0,
            vlm_requests_ok=t,
        )
    meta = rec.finish(status="completed")
    assert meta is not None
    assert meta["ticks"] == 3
    assert meta["max_score"] == 30.0
    assert meta["video_size_bytes"] > 500
    assert len(meta["timeline"]) == 4

    store = ReplayStore(replays_dir)
    listed = store.list_replays(game_id="demo_rep_001")
    assert len(listed) == 1
    assert listed[0]["replay_id"] == meta["replay_id"]
    assert "timeline" not in listed[0]  # compact list payload

    detail = store.get_replay("demo_rep_001", meta["replay_id"])
    assert len(detail["timeline"]) == 4
    vp, media_type = store.video_path("demo_rep_001", meta["replay_id"])
    assert vp.is_file()
    assert media_type in ("video/mp4", "video/webm")

    # Path traversal protection
    with pytest.raises(ValueError):
        store.get_replay("../escape", meta["replay_id"])

    assert store.delete_replay("demo_rep_001", meta["replay_id"]) is True
    assert store.list_replays(game_id="demo_rep_001") == []


@pytest.mark.skipif(find_ffmpeg() is None, reason="ffmpeg binary unavailable")
def test_live_play_records_video_and_serves_over_studio_api(tmp_path: Path) -> None:
    cat = StudioCatalog(
        workspace_dir=tmp_path / "studio_ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=False,
        include_official_samples=False,
    )
    cat.create_game(
        game_id="video_test_001",
        html="<!doctype html><html><body><canvas width='1600' height='1000'></canvas></body></html>",
        title="Video Test Game",
        genre="top_down_shooter",
        source="deepseek_factory",
    )
    mgr = LivePlayManager(
        cat,
        harness_factory=lambda entry, headed=False: _FakeHarness(),
        agent_factory=lambda **kw: _FakeAgent(),
    )
    app = create_app(catalog=cat, live_play_manager=mgr, auto_frames=False)
    client = TestClient(app)

    started = client.post(
        "/api/play/runs",
        json={"game_id": "video_test_001", "ticks": 3, "use_vlm": False, "record_video": True},
    )
    assert started.status_code == 200
    run_id = started.json()["run_id"]

    # Consume SSE to completion
    with client.stream("GET", f"/api/play/runs/{run_id}/stream") as resp:
        assert resp.status_code == 200
        for _ in resp.iter_lines():
            pass

    final = client.get(f"/api/play/runs/{run_id}").json()
    assert final["status"] == "completed"
    assert final["replay_id"] == run_id
    assert final["replay_video_url"] == f"/api/replays/video_test_001/{run_id}/video"

    # List & inspect via Replay REST API
    lst = client.get("/api/replays?game_id=video_test_001").json()
    assert lst["ffmpeg_available"] is True
    assert len(lst["replays"]) == 1
    assert lst["counts_by_game"]["video_test_001"] == 1

    det = client.get(f"/api/replays/video_test_001/{run_id}").json()
    assert det["max_score"] == 75.0
    assert len(det["timeline"]) == 4

    vid_resp = client.get(f"/api/replays/video_test_001/{run_id}/video")
    assert vid_resp.status_code == 200
    assert vid_resp.headers["content-type"].startswith("video/")
    assert len(vid_resp.content) > 500

    # Delete cleanly
    assert client.delete(f"/api/replays/video_test_001/{run_id}").status_code == 200
    assert client.get(f"/api/replays/video_test_001/{run_id}").status_code == 404
