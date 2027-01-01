"""Regression tests for Game Studio data safety, live frames and Pi run control."""

from __future__ import annotations

import io
import json
import sys
import time
from pathlib import Path

import pytest

from tests.test_pi_orchestrator import _write_fake_pi
from tools.game_studio import frames as frames_mod
from tools.game_studio import pi_bridge
from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.frames import FRAME_FILES, FrameService
from tools.game_studio.pi_bridge import PiOrchestrator

HUMAN_HTML = "<!doctype html><html><head></head><body><canvas></canvas><script>let a = 1;</script></body></html>"


def _catalog(tmp_path: Path, **kw) -> StudioCatalog:
    return StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        include_official_samples=kw.pop("official", False),
        **kw,
    )


def _human(cat: StudioCatalog, gid: str = "human_01"):
    return cat.create_game(
        game_id=gid, title="Human", genre="racing", html=HUMAN_HTML, source="human_repo", license_name="MIT"
    )


def _client(cat: StudioCatalog, orch: PiOrchestrator | None = None):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from tools.game_studio.server import create_app

    return TestClient(create_app(cat, pi_orchestrator=orch or PiOrchestrator(cat, rpc_cmd_factory=lambda _c: ["x"])))


def _wait(predicate, seconds: float = 6.0) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.03)
    return False


# ── Data safety ───────────────────────────────────────────────────────────


def test_import_never_overwrites_an_existing_game(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    cat.add_revision("orb_dash_001", "<html><head></head><body>second version of the game</body></html>", note="edit")
    client = _client(cat)
    folder = tmp_path / "bundle"
    folder.mkdir()
    (folder / "index.html").write_text(HUMAN_HTML, encoding="utf-8")

    single = client.post("/api/games/import", json={"game_id": "Orb Dash 001", "html": HUMAN_HTML})
    bundle = client.post("/api/games/import-bundle", json={"game_id": "orb_dash_001", "directory_path": str(folder)})

    for res in (single, bundle):
        assert res.status_code == 400
        assert "already exists" in res.json()["detail"]
    entry = cat.get_entry("orb_dash_001")
    assert entry.current_revision == 1 and len(entry.revisions) == 2
    assert "second version" in cat.read_html("orb_dash_001")


def test_editing_a_placed_game_updates_its_exported_copy(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    cat.triage("orb_dash_001", "approve_train")
    genre = cat.get_entry("orb_dash_001").genre
    exported = tmp_path / "train_games" / genre / "orb_dash_001.html"
    cat.add_revision("orb_dash_001", "<html><body>new train version</body></html>", note="edit", author="human", mark_llm_modified=False)
    assert "new train version" in exported.read_text(encoding="utf-8")
    cat.rollback_revision("orb_dash_001", 0)
    assert "new train version" not in exported.read_text(encoding="utf-8")

    # An AI edit makes a human game ineligible for eval, so its exported copy has to go too.
    _human(cat)
    cat.triage("human_01", "approve_eval")
    held_out = tmp_path / "eval_games" / "racing" / "human_01.html"
    assert held_out.is_file()
    cat.add_revision("human_01", HUMAN_HTML + "<!-- ai -->", note="ai edit")
    assert cat.get_entry("human_01").status == "pending"
    assert not held_out.exists()


def test_edited_bundle_keeps_its_assets(tmp_path: Path) -> None:
    folder = tmp_path / "bundle"
    folder.mkdir()
    (folder / "index.html").write_text(HUMAN_HTML, encoding="utf-8")
    (folder / "sprite.js").write_text("window.sprite = 1;", encoding="utf-8")
    cat = _catalog(tmp_path)
    client = _client(cat)
    assert client.post("/api/games/import-bundle", json={"game_id": "multi", "directory_path": str(folder)}).status_code == 200
    edited = HUMAN_HTML.replace("let a = 1;", "let edited = 2;")
    assert client.post("/api/games/multi/save-code", json={"html": edited}).status_code == 200

    page, root = cat.entry_file_path("multi")
    assert "let edited" in page.read_text(encoding="utf-8")
    assert (root / "sprite.js").is_file()
    assert "/sandbox-bundle/multi/index.html" in client.get("/sandbox/multi").text
    assert "let edited" in client.get("/sandbox-bundle/multi/index.html").text
    assert client.get("/sandbox-bundle/multi/sprite.js").status_code == 200
    client.post("/api/games/multi/rollback", json={"version": 0})
    assert "let a = 1;" in client.get("/sandbox-bundle/multi/index.html").text


def test_rollback_keeps_the_eval_rules(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    _human(cat)
    client = _client(cat)
    client.post("/api/games/human_01/save-code", json={"html": HUMAN_HTML + "<!-- tidy -->"})
    res = client.post("/api/games/human_01/rollback", json={"version": 0}).json()
    assert res["qa_report"]["qa_profile"] == "eval"
    assert res["qa_report"]["passed"] is True


def test_games_cannot_embed_the_studio(tmp_path: Path) -> None:
    res = _client(_catalog(tmp_path)).get("/")
    assert "frame-ancestors 'none'" in res.headers["content-security-policy"]


def test_studio_page_loads_nothing_from_the_network(tmp_path: Path) -> None:
    client = _client(_catalog(tmp_path))
    html = client.get("/").text
    for name in ("studio-ui.js", "studio-ui.css"):
        assert f"/static/vendor/{name}" in html
        assert client.get(f"/static/vendor/{name}").status_code == 200
    assert 'src="http' not in html and 'href="http' not in html


# ── Frames and thumbnails ─────────────────────────────────────────────────


def _jpeg(shade: int) -> bytes:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (640, 400), (shade, 40, 90))
    ImageDraw.Draw(img).rectangle((80, 80, 400, 300), fill=(250, 250, 250))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def fake_checks(monkeypatch):
    calls: list[Path] = []

    def run(html_path, probes_dir, **_kw):
        calls.append(html_path)
        probes_dir.mkdir(parents=True, exist_ok=True)
        for i, name in enumerate(FRAME_FILES):
            (probes_dir / name).write_bytes(_jpeg(20 * i + len(calls)))
        probes = [{"id": n[8:-4], "label": n, "file": n, "delta_pct": 1.0} for n in FRAME_FILES]
        return {"mode": "playwright_lockstep", "qa_profile": "train", "passed": True, "checks": {}, "probes": probes, "verified_at": time.time()}

    monkeypatch.setattr(frames_mod, "run_playwright_qa", run)
    monkeypatch.setattr(frames_mod, "playwright_available", lambda: True)
    return calls


def test_every_game_gets_frames_and_a_thumbnail(tmp_path: Path, fake_checks) -> None:
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from tools.game_studio.server import create_app

    cat = _catalog(tmp_path, official=True)
    orch = PiOrchestrator(cat, rpc_cmd_factory=lambda _c: ["x"])
    client = TestClient(create_app(cat, pi_orchestrator=orch, auto_frames=True))

    def rows():
        return {g["game_id"]: g for g in client.get("/api/catalog").json()["games"]}

    assert _wait(lambda: all(g["frames_state"] == "ready" for g in rows().values()), 15)
    for g in rows().values():
        res = client.get(g["thumb_url"])
        assert res.status_code == 200 and res.headers["content-type"] == "image/jpeg"
        assert len(client.get(f"/api/games/{g['game_id']}").json()["probe_urls"]) == 4
    official = next(g for g in rows() if g.startswith("official_"))
    assert client.get(f"/api/games/{official}").json()["qa_report"] == {}
    assert rows()[official]["status"] == "official"

    # A new version makes the old frames stale, and they are replaced without being asked for.
    before = rows()["orb_dash_001"]["thumb_url"]
    client.post("/api/games/orb_dash_001/save-code", json={"html": HUMAN_HTML})
    assert _wait(lambda: rows()["orb_dash_001"]["frames_state"] == "ready" and rows()["orb_dash_001"]["thumb_url"] != before)
    detail = client.get("/api/games/orb_dash_001").json()
    assert detail["frames"]["revision"] == detail["entry"]["current_revision"] == 1
    assert detail["qa_report"]["mode"] == "playwright_lockstep"


def test_results_of_an_outdated_version_are_dropped(tmp_path: Path, fake_checks, monkeypatch) -> None:
    cat = _catalog(tmp_path)
    svc = FrameService(cat)
    inner = frames_mod.run_playwright_qa

    def edited_meanwhile(html_path, probes_dir, **kw):
        report = inner(html_path, probes_dir, **kw)
        cat.add_revision("orb_dash_001", "<html><body>edited while checking</body></html>", note="edit")
        return report

    monkeypatch.setattr(frames_mod, "run_playwright_qa", edited_meanwhile)
    svc.check("orb_dash_001")
    assert cat.read_qa_report("orb_dash_001") == {}
    assert svc.info(cat.get_entry("orb_dash_001"))["frames_state"] == "missing"


def test_failed_capture_says_so(tmp_path: Path, fake_checks, monkeypatch) -> None:
    cat = _catalog(tmp_path)

    def broken(*_a, **_k):
        raise RuntimeError("Browser did not start")

    monkeypatch.setattr(frames_mod, "run_playwright_qa", broken)
    svc = FrameService(cat, auto=True)
    svc.request("orb_dash_001")
    assert _wait(lambda: svc.info(cat.get_entry("orb_dash_001"))["frames_state"] == "failed")
    assert svc.info(cat.get_entry("orb_dash_001"))["frames_error"] == "Browser did not start"


# ── Pi run control ────────────────────────────────────────────────────────


def _orch(cat: StudioCatalog, tmp_path: Path, *args: str, **kw) -> PiOrchestrator:
    script = _write_fake_pi(tmp_path)
    return PiOrchestrator(cat, rpc_cmd_factory=lambda _c: [sys.executable, "-u", str(script), *args], **kw)


def test_abort_stops_a_run_that_is_still_waiting(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    orch = _orch(cat, tmp_path, "slow_steer", "wait_abort", max_concurrent_runs=1)
    first = orch.start_edit_run("neon_drift_001", "Hold the only slot")["run_id"]
    assert _wait(lambda: orch.get_run(first)["status"] == "running")
    waiting = orch.start_edit_run("orb_dash_001", "Wait for a slot")["run_id"]
    assert orch.get_run(waiting)["status"] == "queued"
    orch.abort(waiting)
    orch.abort(first)
    assert orch.wait_for_run(waiting, timeout_s=8)["status"] == "aborted"
    assert orch.get_run(waiting)["tool_calls"] == []
    chat = cat.read_chat_history("orb_dash_001")
    assert [m["role"] for m in chat] == ["user", "assistant"]
    assert chat[-1]["meta"]["status"] == "aborted"


def test_silent_pi_is_stopped_at_the_time_limit(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    orch = PiOrchestrator(
        cat, rpc_cmd_factory=lambda _c: [sys.executable, "-c", "import time; time.sleep(60)"], run_timeout_s=0.5
    )
    run = orch.start_edit_run("orb_dash_001", "Never answers")["run_id"]
    final = orch.wait_for_run(run, timeout_s=8)
    assert final["status"] == "failed" and "timed out" in final["error"]
    assert cat.read_chat_history("orb_dash_001")[-1]["meta"]["status"] == "failed"


def test_abort_ends_a_pi_process_that_ignores_it(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(pi_bridge, "ABORT_GRACE_S", 0.3)
    cat = _catalog(tmp_path)
    orch = PiOrchestrator(cat, rpc_cmd_factory=lambda _c: [sys.executable, "-c", "import time; time.sleep(60)"])
    run = orch.start_edit_run("orb_dash_001", "Ignores abort")["run_id"]
    assert _wait(lambda: orch.get_run(run)["status"] == "running" and orch._handles[run].process is not None)
    orch.abort(run)
    assert orch.wait_for_run(run, timeout_s=8)["status"] == "aborted"


def test_brief_edited_during_a_run_survives_it(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    orch = _orch(cat, tmp_path, "edit")
    real = orch._commit_workdir_results

    def edit_then_commit(**kw):
        cat.update_brief("orb_dash_001", controls="My own controls")
        real(**kw)

    orch._commit_workdir_results = edit_then_commit
    assert orch.start_edit_run("orb_dash_001", "Change the code", wait=True)["status"] == "completed"
    assert cat.get_entry("orb_dash_001").controls == "My own controls"


def test_streamed_text_matches_the_snapshot(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    orch = _orch(cat, tmp_path, "edit")
    done = orch.start_edit_run("orb_dash_001", "Edit", wait=True)
    streamed = "".join(e["summary"] for e in done["events"] if e["kind"] == "text_delta")
    assert streamed == done["assistant_text"] == "Updated index.html via Pi RPC."


def test_compact_run_list_leaves_out_bulky_fields(tmp_path: Path) -> None:
    cat = _catalog(tmp_path)
    orch = _orch(cat, tmp_path, "edit")
    orch.start_edit_run("orb_dash_001", "Edit", wait=True)
    client = _client(cat, orch)
    full = client.get("/api/pi/runs").json()["runs"][0]
    small = client.get("/api/pi/runs?compact=true").json()["runs"][0]
    assert "diff" in full and "diff" not in small
    assert small["tool_calls"] and small["status"] == "completed"
    assert json.dumps(small)


def test_short_model_list_is_checked_again(tmp_path, monkeypatch):
    """A provider extension that loads slowly must not change the default model."""
    monkeypatch.delenv("GGA_PI_DEFAULT_MODEL", raising=False)

    def info(*ids):
        models = [{"id": i} for i in ids]
        return pi_bridge.PiRuntimeInfo(
            installed=True, models=models, default_model=pi_bridge.select_preferred_pi_default_model(models)
        )

    short, full = info("groq/a"), info("groq/a", "vultr/deepseek-v4.1-flash-1214")
    answers = [short, full, short, full, full]
    monkeypatch.setattr(pi_bridge, "discover_pi_runtime", lambda **_: answers.pop(0))
    orch = PiOrchestrator(_catalog(tmp_path))
    for left in (3, 1, 0):  # First look, a later look that comes back short, and a complete one.
        assert orch.runtime_info(refresh=True).default_model == "vultr/deepseek-v4.1-flash-1214"
        assert len(answers) == left


def test_export_manifests_preserves_sealed_eval_and_mit_human(tmp_path: Path) -> None:
    """Promoting a train game in Studio must NEVER prune sealed eval_games/ or train_games/mit_human/."""
    cat = _catalog(tmp_path)
    # Seed sealed eval_games/
    eval_dir = cat.eval_games_dir
    eval_game_dir = eval_dir / "eval_galaga"
    eval_game_dir.mkdir(parents=True, exist_ok=True)
    eval_html = eval_game_dir / "index.html"
    eval_html.write_text("<html><body>sealed eval</body></html>", encoding="utf-8")
    eval_manifest = eval_dir / "manifest.json"
    eval_manifest_payload = json.dumps({"sealed_eval_only": True, "games": [{"game_id": "eval_galaga"}]})
    eval_manifest.write_text(eval_manifest_payload, encoding="utf-8")

    # Seed train_games/mit_human/
    mit_dir = cat.train_games_dir / "mit_human" / "mit_snake"
    mit_dir.mkdir(parents=True, exist_ok=True)
    mit_html = mit_dir / "index.html"
    mit_html.write_text("<html><body>mit human snake</body></html>", encoding="utf-8")
    mit_manifest = cat.train_games_dir / "mit_human" / "manifest.json"
    mit_manifest.write_text(json.dumps({"games": [{"game_id": "mit_snake"}]}), encoding="utf-8")

    # Trigger export_manifests (as happens on promote)
    cat.export_manifests()

    assert eval_html.is_file() and eval_html.read_text(encoding="utf-8") == "<html><body>sealed eval</body></html>"
    assert eval_manifest.read_text(encoding="utf-8") == eval_manifest_payload
    assert mit_html.is_file() and mit_html.read_text(encoding="utf-8") == "<html><body>mit human snake</body></html>"
    assert mit_manifest.is_file()

