"""Deterministic tests for the Pi Coding Agent RPC Orchestrator & Studio API.

Uses a lightweight pure-Python fake Pi RPC subprocess speaking the exact Pi
v1.12.0 JSONL protocol (`get_state`, `prompt`, `steer`, `follow_up`, `abort`,
`tool_execution_start/end`, `message_update`, `agent_settled`) so tests verify
real subprocess pipe streaming, catalog revisioning, Eval-Lock enforcement,
FastAPI `/api/pi/*` endpoints, and SSE streaming with zero external API calls.
"""

from __future__ import annotations

import json
import sys
import textwrap
import time
from pathlib import Path

import pytest

from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.pi_bridge import PiOrchestrator, _split_provider_model
from tools.game_studio import pi_ctl

FAKE_PI_RPC_SCRIPT = textwrap.dedent(
    """
    import json, sys, time
    from pathlib import Path

    mode = sys.argv[1] if len(sys.argv) > 1 else "edit"
    workdir = Path.cwd()

    def send(obj):
        sys.stdout.write(json.dumps(obj) + "\\n")
        sys.stdout.flush()

    aborted = False
    steers = []
    follow_ups = []

    while True:
        raw = sys.stdin.readline()
        if not raw:
            break
        line = raw.strip()
        if not line:
            continue
        cmd = json.loads(line)
        cid = cmd.get("id")
        ctype = cmd.get("type")

        if ctype == "get_state":
            send({
                "id": cid,
                "type": "response",
                "command": "get_state",
                "success": True,
                "data": {"model": {"provider": "fake-pi", "id": "pi-test-model"}},
            })
        elif ctype == "steer":
            steers.append(cmd.get("message", ""))
            send({"id": cid, "type": "response", "command": "steer", "success": True, "data": {"disposition": "queued"}})
        elif ctype == "follow_up":
            follow_ups.append(cmd.get("message", ""))
            send({"id": cid, "type": "response", "command": "follow_up", "success": True, "data": {"disposition": "queued"}})
        elif ctype == "abort":
            aborted = True
            # Repeat what arrived, so a test can tell that it did.
            send({"type": "message_update", "assistantMessageEvent": {
                "type": "text_delta", "contentIndex": 0, "delta": json.dumps({"steer": steers, "follow_up": follow_ups})}})
            send({"id": cid, "type": "response", "command": "abort", "success": True})
            send({"type": "agent_settled", "aborted": True})
            break
        elif ctype == "prompt":
            send({"id": cid, "type": "response", "command": "prompt", "success": True, "data": {"disposition": "started"}})
            send({"type": "agent_start"})
            send({"type": "turn_start"})

            if mode == "slow_steer":
                # Wait briefly so caller can send steer/abort over stdin
                send({"type": "tool_execution_start", "toolCallId": "tc1", "toolName": "read", "args": {"path": "index.html"}})
                time.sleep(0.25)
                send({"type": "tool_execution_end", "toolCallId": "tc1", "toolName": "read", "isError": False, "durationMs": 20})
                # Check if stdin already has another command queued (handled in outer loop on abort)
                # Keep running until steer/abort arrives if slow_abort
                if len(sys.argv) > 2 and sys.argv[2] == "wait_abort":
                    continue

            if mode == "generate":
                send({"type": "tool_execution_start", "toolCallId": "tc1", "toolName": "write", "args": {"path": "index.html"}})
                html = (
                    "<!doctype html><html><head><title>Pi Generated Arena</title>"
                    "<style>html,body{margin:0;padding:0;width:100%;height:100%;overflow:hidden;}</style></head>"
                    "<body><canvas id='c' width='640' height='640' tabindex='0'></canvas>"
                    "<script>window.__TRAIN_STATE__={score:0,delta_score:0,phase:'menu',game_over:false,"
                    "player_xy:[0.5,0.5],goal_xy:[0.7,0.3],reset:()=>{}};</script></body></html>"
                )
                (workdir / "index.html").write_text(html, encoding="utf-8")
                (workdir / "brief.json").write_text(json.dumps({
                    "title": "Pi Generated Arena",
                    "genre": "dodging_arcade",
                    "viewport": [640, 640],
                    "description": "Arena built by Pi RPC agent.",
                    "controls": "WASD to move, Space to start.",
                }), encoding="utf-8")
                send({"type": "tool_execution_end", "toolCallId": "tc1", "toolName": "write", "isError": False, "durationMs": 12})
            else:
                send({"type": "tool_execution_start", "toolCallId": "tc1", "toolName": "read", "args": {"path": "index.html"}})
                cur = (workdir / "index.html").read_text(encoding="utf-8")
                send({"type": "tool_execution_end", "toolCallId": "tc1", "toolName": "read", "isError": False, "durationMs": 5})

                send({"type": "tool_execution_start", "toolCallId": "tc2", "toolName": "edit", "args": {"path": "index.html"}})
                updated = cur.replace("</head>", "<!-- pi-edited-ok -->\\n</head>") if "</head>" in cur else cur + "\\n<!-- pi-edited-ok -->"
                (workdir / "index.html").write_text(updated, encoding="utf-8")
                send({"type": "tool_execution_end", "toolCallId": "tc2", "toolName": "edit", "isError": False, "durationMs": 9})

            send({
                "type": "message_update",
                "usage": {"input": 120, "output": 45, "totalTokens": 165},
                "assistantMessageEvent": {"type": "text_delta", "contentIndex": 0, "delta": "Updated index.html via Pi RPC."},
            })
            send({
                "type": "message_end",
                "message": {
                    "role": "assistant",
                    "content": [{"type": "text", "text": "Updated index.html via Pi RPC."}],
                    "usage": {"input": 120, "output": 45, "totalTokens": 165},
                },
            })
            send({"type": "turn_end"})
            send({"type": "agent_end", "messages": [], "willRetry": False})
            send({"type": "agent_settled", "aborted": False})
            break
    """
).strip()


def _write_fake_pi(tmp_path: Path) -> Path:
    script = tmp_path / "fake_pi_rpc.py"
    script.write_text(FAKE_PI_RPC_SCRIPT, encoding="utf-8")
    return script


def test_split_provider_model_helper() -> None:
    assert _split_provider_model("groq/qwen/qwen3.8-27b") == ("groq", "qwen/qwen3.8-27b")
    assert _split_provider_model("vultr/deepseek-v4.1-flash-1214") == ("vultr", "deepseek-v4.1-flash-1214")
    assert _split_provider_model("claude-sonnet-4") == (None, "claude-sonnet-4")
    assert _split_provider_model(None) == (None, None)


def test_pi_orchestrator_edit_and_eval_lock(tmp_path: Path) -> None:
    script = _write_fake_pi(tmp_path)
    cat = StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        include_official_samples=False,
    )
    # Import a clean MIT human game (initially eval-eligible)
    cat.create_game(
        game_id="human_mit_racer",
        title="Human MIT Racer",
        genre="racing",
        html=(
            "<!doctype html><html><head><title>R</title></head>"
            "<body><canvas width='1600' height='1000'></canvas>"
            "<script>window.__TRAIN_STATE__={score:0,delta_score:0,phase:'menu',game_over:false,"
            "player_xy:[0.5,0.5],goal_xy:[0.8,0.5],reset:()=>{}};</script></body></html>"
        ),
        source="human_repo",
        license_name="MIT",
        was_llm_modified=False,
    )
    assert cat.get_entry("human_mit_racer").eval_eligible is True

    orch = PiOrchestrator(
        cat,
        rpc_cmd_factory=lambda _ctx: [sys.executable, "-u", str(script), "edit"],
    )
    snap = orch.start_edit_run(
        "human_mit_racer",
        "Polish visuals and HUD",
        wait=True,
    )

    assert snap["status"] == "completed"
    assert snap["code_updated"] is True
    assert snap["new_revision"] == 1
    assert "pi-edited-ok" in cat.read_html("human_mit_racer")
    assert snap["qa_report"]["passed"] is True
    assert snap["usage"]["totalTokens"] == 165
    assert len(snap["tool_calls"]) == 2
    assert snap["tool_calls"][0]["tool"] == "read"
    assert snap["tool_calls"][1]["tool"] == "edit"
    # Eval-Purity Lock MUST engage once Pi edits the game
    updated_entry = cat.get_entry("human_mit_racer")
    assert updated_entry.was_llm_modified is True
    assert updated_entry.eval_eligible is False


def test_pi_orchestrator_generate_new_game(tmp_path: Path) -> None:
    script = _write_fake_pi(tmp_path)
    cat = StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        include_official_samples=False,
    )
    orch = PiOrchestrator(
        cat,
        rpc_cmd_factory=lambda _ctx: [sys.executable, "-u", str(script), "generate"],
    )
    snap = orch.start_generate_run(
        prompt="Build a neon dodging arena",
        genre="dodging_arcade",
        viewport=(640, 640),
        game_id="pi_arena_001",
        wait=True,
    )

    assert snap["status"] == "completed"
    assert snap["game_id"] == "pi_arena_001"
    assert snap["qa_report"]["passed"] is True
    entry = cat.get_entry("pi_arena_001")
    assert entry.title == "Pi Generated Arena"
    assert entry.viewport == [640, 640]
    assert entry.eval_eligible is False


def test_pi_orchestrator_steer_and_abort(tmp_path: Path) -> None:
    script = _write_fake_pi(tmp_path)
    cat = StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        include_official_samples=False,
    )
    orch = PiOrchestrator(
        cat,
        rpc_cmd_factory=lambda _ctx: [sys.executable, "-u", str(script), "slow_steer", "wait_abort"],
    )
    started = orch.start_edit_run("neon_drift_001", "Slow task to test steer + abort", wait=False)
    run_id = started["run_id"]

    # Wait briefly until running
    deadline = time.time() + 5.0
    while time.time() < deadline:
        cur = orch.get_run(run_id)
        if cur["status"] == "running" and cur["tool_calls"]:
            break
        time.sleep(0.05)

    orch.steer(run_id, "Switch to synthwave palette")
    orch.follow_up(run_id, "Verify hitbox sizes")
    orch.abort(run_id)
    final = orch.wait_for_run(run_id, timeout_s=5.0)

    assert final["status"] == "aborted"
    kinds = [e["kind"] for e in final["events"]]
    # Pi really received both messages.
    assert json.loads(final["assistant_text"]) == {
        "steer": ["Switch to synthwave palette"],
        "follow_up": ["Verify hitbox sizes"],
    }
    assert "steer_sent" in kinds
    assert "follow_up_sent" in kinds
    assert "abort_requested" in kinds
    assert "run_aborted" in kinds


def test_pi_fastapi_endpoints_and_sse_stream(tmp_path: Path) -> None:
    fastapi = pytest.importorskip("fastapi")
    _ = fastapi
    from fastapi.testclient import TestClient
    from tools.game_studio.server import create_app

    script = _write_fake_pi(tmp_path)
    cat = StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        include_official_samples=False,
    )
    orch = PiOrchestrator(
        cat,
        rpc_cmd_factory=lambda _ctx: [sys.executable, "-u", str(script), "edit"],
    )
    client = TestClient(create_app(cat, pi_orchestrator=orch))

    r_status = client.get("/api/pi/status")
    assert r_status.status_code == 200
    assert "runtime" in r_status.json()

    r_start = client.post(
        "/api/pi/runs",
        json={
            "mode": "edit",
            "game_id": "neon_drift_001",
            "instruction": "Add nitro flames",
        },
    )
    assert r_start.status_code == 202
    run_id = r_start.json()["run_id"]

    # Stream SSE to completion
    with client.stream("GET", f"/api/pi/runs/{run_id}/stream") as stream_resp:
        assert stream_resp.status_code == 200
        body = "".join(stream_resp.iter_text())
    assert "event: snapshot" in body
    assert "event: done" in body

    r_get = client.get(f"/api/pi/runs/{run_id}")
    assert r_get.status_code == 200
    assert r_get.json()["status"] == "completed"
    assert r_get.json()["new_revision"] == 1

    r_list = client.get("/api/pi/runs", params={"game_id": "neon_drift_001"})
    assert r_list.status_code == 200
    assert r_list.json()["count"] >= 1


def test_pi_ctl_commands_reach_the_studio(tmp_path: Path, monkeypatch, capsys) -> None:
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from tools.game_studio.server import create_app

    script = _write_fake_pi(tmp_path)
    cat = StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        include_official_samples=False,
    )

    def fake_pi(ctx):
        return [sys.executable, "-u", str(script), *mode]

    client = TestClient(create_app(cat, pi_orchestrator=PiOrchestrator(cat, rpc_cmd_factory=fake_pi)))

    class Http:  # Sends the CLI's requests to this app instead of a running Studio.
        get = staticmethod(lambda url, timeout: client.get(url))
        request = staticmethod(lambda method, url, json, params, timeout: client.request(method, url, json=json, params=params))

    monkeypatch.setattr(pi_ctl, "httpx", Http)

    mode = ["edit"]
    assert pi_ctl.main(["prompt", "neon_drift_001", "Add drift sparks", "--wait"]) == 0
    assert "pi-edited-ok" in cat.read_html("neon_drift_001")
    assert "Status: completed" in capsys.readouterr().out

    mode = ["generate"]
    args = ["generate", "Neon arena", "--game-id", "cli_arena", "--genre", "roguelike", "--viewport", "640x640", "--wait"]
    assert pi_ctl.main(args) == 0
    assert cat.get_entry("cli_arena").viewport == [640, 640]

    mode = ["slow_steer", "wait_abort"]
    assert pi_ctl.main(["prompt", "orb_dash_001", "Long edit"]) == 0
    run = client.get("/api/pi/runs", params={"game_id": "orb_dash_001"}).json()["runs"][0]["run_id"]
    deadline = time.time() + 5.0
    while client.get(f"/api/pi/runs/{run}").json()["status"] != "running" and time.time() < deadline:
        time.sleep(0.02)
    assert pi_ctl.main(["steer", run, "Make it faster"]) == 0
    assert pi_ctl.main(["abort", run]) == 0
    assert pi_ctl.main(["watch", run, "--wait"]) == 0
    assert "Make it faster" in client.get(f"/api/pi/runs/{run}").json()["assistant_text"]

    capsys.readouterr()
    assert pi_ctl.main(["runs", "--game-id", "orb_dash_001"]) == 0
    assert f"{run}  [aborted" in capsys.readouterr().out
    with pytest.raises(RuntimeError, match="not active"):
        pi_ctl.main(["steer", run, "Too late"])


def test_pi_memory_eviction_and_per_game_concurrency_guard(tmp_path: Path) -> None:
    from tools.game_studio.pi_bridge import ConcurrentRunError

    script = _write_fake_pi(tmp_path)
    cat = StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        include_official_samples=False,
    )
    # 1. Verify LRU eviction keeps RAM bounded while evicted runs remain lazy-loadable from disk
    orch = PiOrchestrator(
        cat,
        rpc_cmd_factory=lambda _ctx: [sys.executable, "-u", str(script), "edit"],
        max_handles_in_memory=5,
    )
    run_ids = []
    for i in range(7):
        snap = orch.start_edit_run("neon_drift_001", f"Iteration {i}", wait=True)
        run_ids.append(snap["run_id"])
    assert len(orch._handles) <= 5
    # Oldest evicted run must still load transparently from disk via get_run()
    oldest = orch.get_run(run_ids[0])
    assert oldest["run_id"] == run_ids[0]
    assert oldest["status"] == "completed"

    # 2. Verify concurrent edit on the SAME game_id raises ConcurrentRunError
    slow_orch = PiOrchestrator(
        cat,
        rpc_cmd_factory=lambda _ctx: [sys.executable, "-u", str(script), "slow_steer", "wait_abort"],
    )
    first = slow_orch.start_edit_run("orb_dash_001", "Long edit", wait=False)
    try:
        with pytest.raises(ConcurrentRunError):
            slow_orch.start_edit_run("orb_dash_001", "Conflicting edit", wait=False)
    finally:
        slow_orch.abort(first["run_id"])
        slow_orch.wait_for_run(first["run_id"], timeout_s=5.0)
