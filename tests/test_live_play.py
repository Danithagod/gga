"""Tests for Studio LivePlayManager, /api/play/* SSE API, and watch_arch2_play CLI."""

from __future__ import annotations

import io
import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient
from PIL import Image

from env.train_state import TrainState
from gga_core.official import Action, Observation, ToolSpec, tools as official_tools
from gga_core.protocol_helpers import Phase
from scripts.watch_arch2_play import _resolve_game_id
from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.live_play import LivePlayManager
from tools.game_studio.server import create_app


def _make_jpeg_bytes(color: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (64, 40), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return buf.getvalue()


class _FakeHarness:
    def __init__(self, *, step_delay_s: float = 0.0) -> None:
        self.step_delay_s = step_delay_s
        self.tick = 0
        self.closed = False
        self.executor = SimpleNamespace(total_refusals=0)

    def tools(self) -> list[ToolSpec]:
        return list(official_tools(1600, 1000))

    def reset(self) -> Observation:
        self.tick = 0
        return Observation(
            image=_make_jpeg_bytes((20, 40, 80)),
            elapsed_s=0.0,
            info={
                "description": "Test arena",
                "controls": "Arrow keys",
                "width": 1600,
                "height": 1000,
                "remaining_s": 120.0,
            },
            frame=0,
        )

    def step(self, action: Action) -> tuple[Observation, float, bool, dict[str, Any]]:
        if self.step_delay_s > 0:
            time.sleep(self.step_delay_s)
        self.tick += 1
        obs = Observation(
            image=_make_jpeg_bytes((min(255, 20 + self.tick * 25), 80, 120)),
            elapsed_s=self.tick * 0.2,
            info={
                "description": "Test arena",
                "controls": "Arrow keys",
                "width": 1600,
                "height": 1000,
                "remaining_s": max(0.0, 120.0 - self.tick * 0.2),
            },
            frame=self.tick * 4,
        )
        ts = TrainState(
            score=float(self.tick * 10),
            delta_score=10.0,
            phase=Phase.ACTIVE,
            game_over=False,
            player_xy=(0.25, 0.5),
            goal_xy=(0.75, 0.5),
            has_reset=True,
        )
        return obs, 10.0, False, {"train_state": ts}

    def close(self) -> None:
        self.closed = True


class _FakeAgent:
    def __init__(self) -> None:
        self.system1 = SimpleNamespace(last_prediction=None)
        self.calls = 0

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        self.calls += 1
        self.system1.last_prediction = SimpleNamespace(target_xy=(0.62, 0.44))
        return Action(
            tool="sequence",
            params={"steps": [{"keys": ["ArrowRight"], "duration_ms": 180}]},
        )

    def diagnostics(self) -> dict[str, Any]:
        return {
            "blackboard_goal": "Move right toward target",
            "s1_vlm_stats": {"mean_latency_ms": 12.5, "requests_ok": self.calls, "fallback_count": 0},
        }

    def close(self) -> None:
        pass


def _make_catalog(tmp_path: Path) -> StudioCatalog:
    cat = StudioCatalog(
        workspace_dir=tmp_path / "studio_ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=False,
        include_official_samples=True,
    )
    cat.create_game(
        game_id="demo_watch_001",
        html="<!doctype html><html><body><canvas width='1600' height='1000'></canvas></body></html>",
        title="Demo Watch Game",
        genre="dodging_arcade",
        source="deepseek_factory",
        description="Dodge hazards.",
        controls="Arrow keys",
    )
    return cat


def test_live_play_manager_completes_and_streams(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    harnesses: list[_FakeHarness] = []

    def _mk_harness(entry: Any, headed: bool = False) -> _FakeHarness:
        h = _FakeHarness()
        harnesses.append(h)
        return h

    mgr = LivePlayManager(
        cat,
        harness_factory=_mk_harness,
        agent_factory=lambda **kw: _FakeAgent(),
    )
    snap = mgr.start_run("demo_watch_001", ticks=4, use_vlm=False)
    frames = [f for f in mgr.iter_frames(snap["run_id"], heartbeat_s=1.0) if f is not None]
    final = mgr.get_run(snap["run_id"], include_frame=True)

    assert final["status"] == "completed"
    assert final["tick"] == 4
    assert final["score"] == 40.0
    assert final["max_score"] == 40.0
    assert final["target_xy"] == [0.62, 0.44]
    assert final["last_action"]["keys"] == ["ArrowRight"]
    assert str(final["latest_frame_b64"]).startswith("data:image/jpeg;base64,")
    assert len(frames) >= 2
    assert harnesses[0].closed is True


def test_live_play_manager_stop_and_single_active_session(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    mgr = LivePlayManager(
        cat,
        harness_factory=lambda entry, headed=False: _FakeHarness(step_delay_s=0.08),
        agent_factory=lambda **kw: _FakeAgent(),
    )
    r1 = mgr.start_run("demo_watch_001", ticks=40, use_vlm=False)
    time.sleep(0.12)
    # Starting a second run automatically stops r1 cleanly
    r2 = mgr.start_run("demo_watch_001", ticks=40, use_vlm=False)
    r1_after = mgr.get_run(r1["run_id"], include_frame=False)
    assert r1_after["status"] in ("stopped", "completed")

    stopped = mgr.stop_run(r2["run_id"], wait_s=3.0)
    assert stopped["status"] == "stopped"
    assert mgr.active_snapshot() is None


def test_live_play_api_routes_and_sse(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    mgr = LivePlayManager(
        cat,
        harness_factory=lambda entry, headed=False: _FakeHarness(step_delay_s=0.01),
        agent_factory=lambda **kw: _FakeAgent(),
    )
    app = create_app(catalog=cat, live_play_manager=mgr, auto_frames=False)
    client = TestClient(app)

    # Status endpoint
    st = client.get("/api/play/status?s1_url=http://127.0.0.1:19999/v1")
    assert st.status_code == 200
    body = st.json()
    assert "vlm" in body
    assert body["vlm"]["reachable"] is False
    assert body["active"] is None

    # 404 on unknown game
    assert client.post("/api/play/runs", json={"game_id": "nonexistent_999", "ticks": 2}).status_code == 404

    # Start & stream SSE
    started = client.post(
        "/api/play/runs",
        json={"game_id": "demo_watch_001", "ticks": 3, "use_vlm": False, "headed": False},
    )
    assert started.status_code == 200
    run_id = started.json()["run_id"]

    events: list[tuple[str, dict[str, Any]]] = []
    with client.stream("GET", f"/api/play/runs/{run_id}/stream") as resp:
        assert resp.status_code == 200
        ev_name = ""
        for line in resp.iter_lines():
            if line.startswith("event: "):
                ev_name = line[7:].strip()
            elif line.startswith("data: "):
                events.append((ev_name, json.loads(line[6:])))

    names = [e[0] for e in events]
    assert "snapshot" in names
    assert "done" in names
    done_payload = [p for n, p in events if n == "done"][-1]
    assert done_payload["status"] == "completed"
    assert done_payload["tick"] == 3
    assert done_payload["score"] == 30.0


def test_watch_cli_resolves_staged_and_official_games(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    assert _resolve_game_id(cat, "demo_watch_001") == "demo_watch_001"
    # Official Kaggle samples are auto-registered in StudioCatalog if generalist-gaming-agent is present
    entries = {e.game_id for e in cat.list_entries()}
    if "official_off_line" in entries:
        assert _resolve_game_id(cat, "off_line") == "official_off_line"
        assert _resolve_game_id(cat, "official_off_line") == "official_off_line"
