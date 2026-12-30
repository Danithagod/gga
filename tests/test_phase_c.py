"""End-to-end tests for Phase C:
1. Arch 2 OpenAI-compatible VLM HTTP client (System 1 + System 2 + live local HTTP server)
2. Multi-file human MIT eval bundle import (dir + zip + zip-slip guard) & external non-intrusive score readers (DOM + Hook/OBSERVER_JS)
3. Automated 4-axis batch game factory (Generate -> QA -> Auto-Repair -> Auto-Promote) + persistent USD Spend Ledger & budget caps
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import sys
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent
from architectures.arch2_split_reflex_planner.vlm_client import (
    OpenAIVLMSystem1Backend,
    VLMHTTPConfig,
    sanitize_predicted_steps,
)
from env.playwright_harness import (
    ClockMode,
    DeterministicSimHarness,
    HarnessConfig,
    PlaywrightGGAHarness,
)
from eval_games.readers import (
    DomEvalReader,
    Hook,
    HookEvalReader,
    Reader,
    compute_normalized_score,
    get_eval_reader,
)
from gga_core.base import SafeOfficialAgent
from gga_core.official import Action
from tools.game_studio.batch_factory import BatchGameFactory, plan_4axis_specs
from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.pi_bridge import PiOrchestrator, select_preferred_pi_default_model
from tools.game_studio.server import create_app
from tools.game_studio.spend_ledger import BudgetExceededError, SpendLedger
from tools.game_studio.verifier import playwright_available, run_playwright_qa


# ── Track 1: Arch 2 OpenAI-Compatible VLM HTTP Client ──────────────────────


def _start_mock_openai_vlm_server() -> tuple[ThreadingHTTPServer, int, list[dict[str, Any]], dict[str, bool]]:
    received: list[dict[str, Any]] = []
    state = {"fail_next": False}

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            received.append(body)
            if state["fail_next"]:
                state["fail_next"] = False
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b'{"error":"overloaded"}')
                return

            sys_prompt = body["messages"][0]["content"]
            if "System 2" in sys_prompt:
                reply = {
                    "goal": "Collect gold orbs rapidly",
                    "subgoal_hierarchy": ["start_game", "chase_gold_orb"],
                    "target_spec": "gold orb",
                    "key_map": {"move_right": "ArrowRight", "action": "Space"},
                    "reflect_notes": "Keep steering right.",
                }
            else:
                reply = {
                    "target_xy": [500, 500],
                    "steps": [
                        {"keys": ["ArrowRight"], "buttons": ["left"], "x": 500, "y": 500, "duration_ms": 200},
                        {"keys": ["ArrowRight"], "buttons": [], "duration_ms": 200},
                    ],
                    "confidence": 0.92,
                }
            payload = {
                "id": "chatcmpl-test",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(reply)}}],
            }
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1], received, state


def test_arch2_live_vlm_http_client_motion_strip_and_fallback() -> None:
    srv, port, received, state = _start_mock_openai_vlm_server()
    try:
        base_url = f"http://127.0.0.1:{port}/v1"
        agent = SplitReflexPlannerAgent.from_vlm_endpoints(
            system1_url=base_url,
            system1_model="Qwen/Qwen3.5-4B",
            system2_url=base_url,
            system2_model="Qwen/Qwen3.6-35B-A3B",
            image_mode="motion_strip",
            enable_async_thread=False,
        )
        sim = DeterministicSimHarness(viewport=(1600, 900), max_ticks=8)
        safe = SafeOfficialAgent(agent, strict_validate=True)
        obs = sim.reset()
        tools = sim.tools()

        try:
            for tick in range(6):
                if tick == 4:
                    state["fail_next"] = True  # verify graceful fallback on HTTP 503
                action = safe.step(obs, tools)
                obs, _r, _done, _info = sim.step(action)
        finally:
            diag = agent.diagnostics()
            safe.close()

        assert sim.executor.total_refusals == 0
        assert diag["s1_vlm_stats"]["requests_ok"] >= 2
        assert diag["s2_vlm_stats"]["requests_ok"] >= 1
        assert diag["blackboard_goal"] == "Collect gold orbs rapidly"
        # Verify motion_strip sends 1 image block per System 1 call (even when prev_frame is present)
        s1_calls = [r for r in received if "System 1" in r["messages"][0]["content"]]
        assert len(s1_calls) >= 2
        last_s1_img_blocks = [
            b for b in s1_calls[-1]["messages"][1]["content"] if b.get("type") == "image_url"
        ]
        assert len(last_s1_img_blocks) == 1

        # Verify [0..1000] denormalization on 1600x900
        steps = sanitize_predicted_steps(
            [{"keys": ["ArrowRight"], "buttons": ["left"], "x": 500, "y": 500, "duration_ms": 200}],
            viewport=(1600, 900),
            horizon_steps=5,
            coords_are_norm1000=True,
        )
        assert steps[0]["x"] == 800
        assert steps[0]["y"] == 450
    finally:
        srv.shutdown()
        srv.server_close()


def test_arch2_vlm_multi_image_mode() -> None:
    srv, port, received, _state = _start_mock_openai_vlm_server()
    try:
        backend = OpenAIVLMSystem1Backend(
            VLMHTTPConfig(
                base_url=f"http://127.0.0.1:{port}/v1",
                model="Qwen/Qwen3.5-4B",
                image_mode="multi_image",
            )
        )
        import numpy as np
        from architectures.arch2_split_reflex_planner.blackboard import BlackboardSnapshot

        f1 = np.zeros((64, 96, 3), dtype=np.uint8)
        f2 = np.full((64, 96, 3), 120, dtype=np.uint8)
        try:
            pred = backend.predict_chunk(f1, f2, BlackboardSnapshot(), (), 5, (640, 640), [])
        finally:
            backend.close()
        assert len(pred.steps) == 2
        assert pred.steps[0]["x"] == 320 and pred.steps[0]["y"] == 320
        img_blocks = [b for b in received[0]["messages"][1]["content"] if b.get("type") == "image_url"]
        assert len(img_blocks) == 2
    finally:
        srv.shutdown()
        srv.server_close()


# ── Track 2: Multi-File Human MIT Eval Import + External Score Readers ─────


def _create_sample_multifile_mit_game(root: Path) -> Path:
    """Create a realistic untouched multi-file HTML5 game (NO window.__TRAIN_STATE__)."""
    (root / "js").mkdir(parents=True, exist_ok=True)
    (root / "css").mkdir(parents=True, exist_ok=True)
    (root / "css" / "style.css").write_text(
        "html,body{margin:0;padding:0;overflow:hidden;background:#f4efe6;}"
        "#hud{position:fixed;top:8px;left:12px;font:700 22px monospace;color:#1e293b;z-index:2;}",
        encoding="utf-8",
    )
    (root / "js" / "engine.js").write_text(
        """
(function () {
  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');
  const scoreEl = document.getElementById('hud-score');
  let started = false;
  let score = 0;
  let px = 320;
  let py = 240;
  window.__GAME_STATE__ = { get score() { return score; }, get started() { return started; } };

  window.addEventListener('keydown', (e) => {
    if (e.code === 'Space') { started = true; score += 10; }
    if (e.code === 'ArrowRight') { started = true; px += 25; score += 5; }
    if (e.code === 'ArrowUp') { py -= 20; }
  });
  canvas.addEventListener('click', () => { started = true; score += 15; });

  function draw() {
    ctx.fillStyle = started ? '#e2e8f0' : '#fef3c7';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = '#0f766e';
    ctx.fillRect(px - 24, py - 24, 48, 48);
    ctx.fillStyle = '#b45309';
    ctx.beginPath();
    ctx.arc(520, 240, 20, 0, Math.PI * 2);
    ctx.fill();
    scoreEl.textContent = 'SCORE: ' + score;
    requestAnimationFrame(draw);
  }
  requestAnimationFrame(draw);
})();
""",
        encoding="utf-8",
    )
    (root / "index.html").write_text(
        """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Parchment Dash MIT</title>
  <link rel="stylesheet" href="css/style.css" />
</head>
<body>
  <div id="hud"><span id="hud-score">SCORE: 0</span></div>
  <canvas id="game" width="640" height="480" tabindex="0"></canvas>
  <script src="js/engine.js"></script>
</body>
</html>
""",
        encoding="utf-8",
    )
    return root


def test_multifile_mit_bundle_import_eval_export_and_readers(tmp_path: Path) -> None:
    bundle_src = _create_sample_multifile_mit_game(tmp_path / "src_mit_game")
    cat = StudioCatalog(
        workspace_dir=tmp_path / "studio_ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=False,
        include_official_samples=False,
    )
    app = create_app(cat)
    client = TestClient(app)

    # 1. Import directory via REST API with external DOM score reader
    resp = client.post(
        "/api/games/import-bundle",
        json={
            "game_id": "parchment_dash_mit",
            "title": "Parchment Dash",
            "genre": "dodging_arcade",
            "source": "human_repo",
            "license": "MIT",
            "viewport": [640, 480],
            "directory_path": str(bundle_src),
            "scoring": {"metric": "score", "direction": "maximize", "floor": 0, "reference": 100},
            "eval_reader_selector": "#hud-score",
        },
    )
    assert resp.status_code == 200, resp.text
    entry = resp.json()["entry"]
    assert entry["is_bundle"] is True
    assert entry["asset_count"] == 3
    assert entry["eval_eligible"] is True
    assert entry["qa_profile"] == "eval"

    # 2. Verify sandbox serves multi-file CSS & JS assets under strict offline CSP
    r_sb = client.get("/sandbox/parchment_dash_mit")
    assert r_sb.status_code == 200
    assert "/sandbox-bundle/parchment_dash_mit/index.html" in r_sb.text
    r_js = client.get("/sandbox-bundle/parchment_dash_mit/js/engine.js")
    assert r_js.status_code == 200
    assert "connect-src 'none'" in r_js.headers.get("content-security-policy", "")
    assert "__GAME_STATE__" in r_js.text

    # 3. Verify .zip bundle import + zip-slip blocking
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        for f in bundle_src.rglob("*"):
            if f.is_file():
                zf.write(f, f"wrapped/{f.relative_to(bundle_src).as_posix()}")
    r_zip = client.post(
        "/api/games/import-bundle",
        json={
            "game_id": "parchment_zip_mit",
            "genre": "dodging_arcade",
            "source": "human_repo",
            "license": "MIT",
            "viewport": [640, 480],
            "zip_b64": base64.b64encode(zbuf.getvalue()).decode("ascii"),
        },
    )
    assert r_zip.status_code == 200, r_zip.text
    assert r_zip.json()["entry"]["asset_count"] == 3

    bad_zip = io.BytesIO()
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../escape.html", "<html>evil</html>")
    r_bad = client.post(
        "/api/games/import-bundle",
        json={
            "game_id": "zip_slip_test",
            "zip_b64": base64.b64encode(bad_zip.getvalue()).decode("ascii"),
        },
    )
    assert r_bad.status_code == 400

    # 4. Approve into eval_games/ and confirm full multi-file bundle exports cleanly
    r_triage = client.post("/api/games/parchment_dash_mit/triage", json={"decision": "approve_eval"})
    assert r_triage.status_code == 200, r_triage.text
    exported_js = tmp_path / "eval_games" / "dodging_arcade" / "parchment_dash_mit" / "js" / "engine.js"
    assert exported_js.is_file()
    manifest = json.loads((tmp_path / "eval_games" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["games"][0]["is_bundle"] is True
    assert manifest["games"][0]["eval_reader"]["kind"] == "dom"

    # 5. Live Chromium QA + Live PlaywrightGGAHarness with BOTH DomEvalReader and HookEvalReader
    if playwright_available():
        reader = get_eval_reader("parchment_dash_mit", readers_json_path=cat.readers_json_path())
        assert isinstance(reader, DomEvalReader)
        entry_html, serve_root = cat.entry_file_path("parchment_dash_mit")
        qa = run_playwright_qa(
            entry_html,
            cat.probes_dir("parchment_dash_mit"),
            viewport=(640, 480),
            qa_profile="eval",
            bundle_root=serve_root,
            eval_reader=reader,
        )
        assert qa["passed"] is True, qa
        assert qa["checks"]["eval_reader_valid"]["passed"] is True
        assert qa["eval_reading"]["value"] > 0

        # Also test official-style serve-time HookEvalReader (zero bytes modified on disk!)
        eng_path = serve_root / "js" / "engine.js"
        eng_sha = hashlib.sha256(eng_path.read_bytes()).hexdigest()
        hook_reader = HookEvalReader(
            reader=Reader(
                game="parchment_dash_mit",
                hooks=(
                    Hook(
                        path="js/engine.js",
                        sha256=eng_sha,
                        append=(
                            "globalThis.__ggaGroundTruthRead = () => ("
                            "{ state: window.__GAME_STATE__.started ? 'playing' : 'menu', "
                            "value: window.__GAME_STATE__.score });"
                        ),
                    ),
                ),
            ),
            direction="maximize",
            floor=0.0,
            reference=100.0,
        )
        harness = PlaywrightGGAHarness(
            entry_html,
            description="Parchment Dash MIT eval",
            controls="Click or ArrowRight/Space",
            game_id="parchment_dash_mit",
            config=HarnessConfig(
                clock_mode=ClockMode.PAUSE_THE_CLOCK,
                viewport=(640, 480),
                headless=True,
                read_train_state=False,
            ),
            bundle_root=serve_root,
            eval_reader=hook_reader,
        )
        try:
            harness.reset()
            _o, _rew, _done, info = harness.step(
                Action("sequence", {"steps": [{"keys": ["Space", "ArrowRight"], "buttons": [], "duration_ms": 200}]})
            )
            assert info["best_eval_score"] is not None and info["best_eval_score"] >= 15.0
            norm = compute_normalized_score(info["best_eval_score"], reader=hook_reader)
            assert norm is not None and norm >= 0.15
        finally:
            harness.close()
        # Confirm original file on disk was NEVER modified by serve-time instrumentation
        assert hashlib.sha256(eng_path.read_bytes()).hexdigest() == eng_sha

    # 6. Deleting the candidate prunes the exported bundle directory cleanly
    r_del = client.delete("/api/games/parchment_dash_mit")
    assert r_del.status_code == 200
    assert not exported_js.exists()


# ── Track 3: 4-Axis Batch Game Factory + Persistent USD Spend Ledger ───────


def _write_fake_pi_factory_script(path: Path) -> None:
    """Fake Pi RPC agent: generates broken HTML first, then fixes it on repair."""
    script = """
import json, sys
from pathlib import Path

GOOD_HTML = '''<!doctype html><html><head><style>html,body{margin:0;overflow:hidden}</style></head>
<body><canvas id="c" width="640" height="640" tabindex="0"></canvas><script>
const c = document.getElementById('c'), ctx = c.getContext('2d');
let phase = 'menu', score = 0, px = 0.5, py = 0.5;
function draw(){ ctx.fillStyle = phase==='menu'?'#f3efe6':'#dbeafe'; ctx.fillRect(0,0,640,640);
ctx.fillStyle='#0f766e'; ctx.fillRect(px*640-20,py*640-20,40,40); requestAnimationFrame(draw); }
window.addEventListener('keydown', e => { if(e.code==='Space') phase='active'; if(e.code==='ArrowRight'){ phase='active'; px=Math.min(0.9,px+0.05); }});
c.addEventListener('click', () => { phase='active'; });
window.__TRAIN_STATE__ = { get score(){return score;}, delta_score:0, get phase(){return phase;}, game_over:false,
  get player_xy(){return [px, py];}, goal_xy:[0.8,0.5], reset(){ phase='menu'; score=0; px=0.5; py=0.5; } };
requestAnimationFrame(draw);
</script></body></html>'''

BAD_HTML = '''<!doctype html><html><body><canvas id="c" width="640" height="640"></canvas></body></html>'''

for raw in sys.stdin:
    msg = json.loads(raw)
    t = msg.get("type")
    if t == "get_state":
        print(json.dumps({"type":"response","id":msg.get("id"),"command":"get_state","success":True,
                          "data":{"model":{"provider":"vultr","id":"deepseek-v4.1-flash-1214"}}}), flush=True)
    elif t == "prompt":
        text = msg.get("message", "")
        is_repair = "AUTOMATED QA REPAIR" in text
        Path("index.html").write_text(GOOD_HTML if is_repair else BAD_HTML, encoding="utf-8")
        print(json.dumps({"type":"turn_start"}), flush=True)
        print(json.dumps({
            "type":"message_end",
            "message":{
                "role":"assistant",
                "content":[{"type":"text","text":"Repaired index.html" if is_repair else "Generated initial index.html"}],
                "usage":{"input":1000,"output":500,"cost":{"total":0.002 if is_repair else 0.010}},
            }
        }), flush=True)
        print(json.dumps({"type":"agent_end"}), flush=True)
        print(json.dumps({"type":"response","id":msg.get("id"),"command":"prompt","success":True,"data":{"disposition":"handled"}}), flush=True)
        break
"""
    path.write_text(script.strip(), encoding="utf-8")


def test_batch_factory_4axis_planner_repair_loop_and_spend_ledger(tmp_path: Path) -> None:
    cat = StudioCatalog(
        workspace_dir=tmp_path / "studio_ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=False,
        include_official_samples=False,
    )

    # 1. Verify 4-axis diversity distribution across 12 planned games
    plans = plan_4axis_specs(cat, count=12, start_variant=0)
    assert len(plans) == 12
    assert len({p.genre for p in plans}) == 10  # all 10 genres covered!
    dark_count = sum(1 for p in plans if p.visual_theme == "dark_matte_synth")
    assert dark_count <= 2  # <= 20% cap strictly honored
    assert len({p.viewport for p in plans}) == 5
    assert len({p.control_modality for p in plans}) == 6

    # 2. Verify SpendLedger atomic persistence, deduplication & hard budget cap
    ledger = SpendLedger(tmp_path / "studio_ws" / "spend_ledger.json")
    ev1 = ledger.record(provider="vultr", model="deepseek-v4.1-flash-1214", operation="generate", cost_usd=0.002, run_id="r1")
    ev1_dup = ledger.record(provider="vultr", model="deepseek-v4.1-flash-1214", operation="generate", cost_usd=0.002, run_id="r1")
    assert ev1.event_id == ev1_dup.event_id
    assert ledger.total_usd() == pytest.approx(0.002)
    with pytest.raises(BudgetExceededError):
        ledger.check_budget(max_total_usd=0.002)

    # Verify Pi default model prefers DeepSeek over Kimi
    chosen = select_preferred_pi_default_model(
        [
            {"id": "vultr/kimi-k3.1-pro"},
            {"id": "vultr/deepseek-v4.1-flash-1214"},
            {"id": "vultr/qwen4-35b-a3b"},
        ],
        raw_default="vultr/kimi-k3.1-pro",
    )
    assert chosen == "vultr/deepseek-v4.1-flash-1214"

    # 3. End-to-end closed-loop batch factory: Generate (fails QA) -> Auto-Repair (passes QA) -> Promote -> Ledger
    fake_pi = tmp_path / "fake_pi_factory.py"
    _write_fake_pi_factory_script(fake_pi)
    ledger2 = SpendLedger(tmp_path / "studio_ws" / "factory_ledger.json")
    pi = PiOrchestrator(
        cat,
        rpc_cmd_factory=lambda _ctx: [sys.executable, str(fake_pi)],
        spend_ledger=ledger2,
    )

    def _fast_qa(html_path: Path, probes_dir: Path, **kwargs: Any) -> dict[str, Any]:
        from tools.game_studio.verifier import run_static_qa

        return run_static_qa(html_path.read_text(encoding="utf-8"), qa_profile=kwargs.get("qa_profile", "train"))

    factory = BatchGameFactory(cat, pi, spend_ledger=ledger2, qa_runner=_fast_qa)
    summary = factory.run_batch(
        count=2,
        max_retries=2,
        max_session_usd=0.015,  # Allows 1st game ($0.010 gen + $0.002 repair = $0.012), stops before 2nd if cap reached? No: 0.012 < 0.015 -> starts 2nd, then blocks repair!
        auto_promote_train=True,
    )
    assert summary["items"][0]["status"] == "promoted_train"
    assert summary["items"][0]["repair_attempts"] == 1
    assert summary["items"][0]["cost_usd"] == pytest.approx(0.012, abs=1e-5)
    assert summary["stopped_by_budget"] is True
    assert Path(summary["report_path"]).is_file()
    assert ledger2.summary()["event_count"] >= 3


def test_catalog_sanitizes_privileged_tokens_from_public_briefs(tmp_path: Path) -> None:
    cat = StudioCatalog(
        workspace_dir=tmp_path / "studio_ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=False,
        include_official_samples=False,
    )
    entry = cat.create_game(
        game_id="clean_brief_game",
        title="Clean Brief Game",
        genre="platformer",
        html="<!doctype html><html><body><canvas></canvas></body></html>",
        description="Jump across platforms. Hidden RL hook exposes player_xy and goal_xy.",
        controls="Arrow keys to move, Space to jump. window.__TRAIN_STATE__.reset() resets cleanly.",
    )
    assert "__train_state__" not in entry.controls.lower()
    assert "player_xy" not in entry.description.lower()
    assert "Arrow keys to move, Space to jump." in entry.controls
    assert "Jump across platforms." in entry.description
