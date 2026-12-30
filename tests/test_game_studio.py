"""End-to-end tests for GGA Game Studio (`tools/game_studio/`)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.coding_agent import StudioCodingAgent
from tools.game_studio.verifier import run_static_qa


def _make_catalog(tmp_path: Path) -> StudioCatalog:
    return StudioCatalog(
        workspace_dir=tmp_path / "studio_ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=True,
        include_official_samples=True,
    )


def test_catalog_seeding_eval_locks_revisions_and_export(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    entries = cat.list_entries()
    ids = {e.game_id for e in entries}
    # 3 built-in starters + 4 read-only official Kaggle sample games
    assert {"neon_drift_001", "orb_dash_001", "grid_pulse_001"}.issubset(ids)
    assert "official_off_line" in ids
    assert cat.get_entry("official_off_line").read_only is True

    # Official samples cannot be edited or triaged
    with pytest.raises(ValueError, match="read-only"):
        cat.triage("official_off_line", "approve_train")

    # Starters can be approved to train_games/, NOT eval_games/
    with pytest.raises(ValueError, match="eval_games"):
        cat.triage("neon_drift_001", "approve_eval")
    tr = cat.triage("neon_drift_001", "approve_train")
    assert tr.status == "train"
    assert (tmp_path / "train_games" / "manifest.json").is_file()
    assert (tmp_path / "train_games" / "racing" / "neon_drift_001.html").is_file()

    # Untouched human MIT game IS eligible for eval_games/ until an LLM edits it
    human = cat.create_game(
        game_id="human_js13k_puzzle",
        title="Human Puzzle",
        genre="match_grid_puzzle",
        html="<!doctype html><html><body><canvas></canvas></body></html>",
        source="human_repo",
        license_name="MIT",
        was_llm_modified=False,
    )
    assert human.eval_eligible is True
    ev = cat.triage("human_js13k_puzzle", "approve_eval")
    assert ev.status == "eval"
    assert (tmp_path / "eval_games" / "manifest.json").is_file()

    # Editing via Coding Agent flips was_llm_modified=True and revokes eval eligibility
    edited = cat.add_revision(
        "human_js13k_puzzle",
        "<!doctype html><html><body><canvas id='c'></canvas></body></html>",
        note="LLM patch",
        author="pi:vultr/deepseek-v4.1-flash-1214",
        mark_llm_modified=True,
    )
    assert edited.was_llm_modified is True
    assert edited.eval_eligible is False
    assert edited.current_revision == 1
    assert "id='c'" in cat.unified_diff("human_js13k_puzzle")

    rolled = cat.rollback_revision("human_js13k_puzzle", 0)
    assert rolled.current_revision == 0


def test_coding_agent_generate_repair_and_qa(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    agent = StudioCodingAgent(cat)

    # 1. Generate a brand-new offline single-file HTML5 game
    gen = agent.generate_new_game(
        prompt="Build a fast neon dodging game with boost and gold orbs.",
        genre="dodging_arcade",
        viewport=(640, 640),
        game_id="custom_neon_01",
        provider="mock",
    )
    assert gen.game_id == "custom_neon_01"
    assert gen.qa_report["passed"] is True
    assert gen.entry["viewport"] == [640, 640]

    # 2. Import a broken game (external CDN + missing __TRAIN_STATE__) and let Coding Agent fix it
    broken_html = (
        '<!doctype html><html><head><script src="https://cdn.example.com/lib.js"></script></head>'
        "<body><canvas id='c'></canvas></body></html>"
    )
    assert run_static_qa(broken_html)["passed"] is False
    cat.create_game(
        game_id="broken_cdn_game",
        title="Broken Game",
        genre="platformer",
        html=broken_html,
        source="hf_dataset",
        license_name="MIT",
    )

    fixed = agent.instruct_game(
        "broken_cdn_game",
        "Fix offline CDN errors and inject window.__TRAIN_STATE__ + draft brief.",
        provider="mock",
    )
    assert fixed.code_updated is True
    assert fixed.new_revision == 1
    assert fixed.qa_report["passed"] is True
    assert "window.__TRAIN_STATE__" in cat.read_html("broken_cdn_game")
    assert len(fixed.chat_history) == 2


@pytest.mark.skipif(
    importlib.util.find_spec("fastapi") is None or importlib.util.find_spec("httpx") is None,
    reason="fastapi/httpx not installed in this Python runtime",
)
def test_game_studio_fastapi_endpoints(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from tools.game_studio.server import create_app

    cat = _make_catalog(tmp_path)
    client = TestClient(create_app(cat))

    r_root = client.get("/")
    assert r_root.status_code == 200 and "GGA Game Studio" in r_root.text

    r_cat = client.get("/api/catalog")
    assert r_cat.status_code == 200
    payload = r_cat.json()
    assert len(payload["games"]) >= 3
    assert set(payload["providers"]) == {"pi", "adaption", "mock"}

    # Sandbox preview serves strict offline CSP + ephemeral studio bridge
    r_sand = client.get("/sandbox/neon_drift_001")
    assert r_sand.status_code == 200
    assert "connect-src 'none'" in r_sand.headers["content-security-policy"]
    assert "gga_studio_telemetry" in r_sand.text

    # Generate new game via HTTP API
    r_gen = client.post(
        "/api/games/generate",
        json={
            "prompt": "Neon racer with drifting corners",
            "genre": "racing",
            "viewport": [1600, 1000],
            "provider": "mock",
        },
    )
    assert r_gen.status_code == 200
    new_id = r_gen.json()["game_id"]

    # Instruct coding agent via HTTP API
    r_agent = client.post(
        f"/api/games/{new_id}/agent",
        json={"instruction": "Draft concise GGA brief and make controls snappier", "provider": "mock"},
    )
    assert r_agent.status_code == 200
    assert r_agent.json()["qa_report"]["passed"] is True

    # A provider that does not exist is refused, and leaves nothing behind in the chat
    chat = len(r_agent.json()["chat_history"])
    for url, body in (
        (f"/api/games/{new_id}/agent", {"instruction": "Change the color"}),
        ("/api/games/generate", {"prompt": "Neon racer", "game_id": "never_made"}),
    ):
        r_bad = client.post(url, json={**body, "provider": "deepseek"})
        assert r_bad.status_code == 400 and "Unsupported provider" in r_bad.json()["detail"]
    assert len(cat.read_chat_history(new_id)) == chat
    assert client.get("/api/games/never_made").status_code == 404

    # Approve to train_games works; eval_games is rejected because LLM-generated
    assert client.post(f"/api/games/{new_id}/triage", json={"decision": "approve_eval"}).status_code == 400
    r_tr = client.post(f"/api/games/{new_id}/triage", json={"decision": "approve_train"})
    assert r_tr.status_code == 200
    manifest = json.loads((tmp_path / "train_games" / "manifest.json").read_text(encoding="utf-8"))
    assert any(g["game_id"] == new_id for g in manifest["games"])
    # Catalog summary payload omits heavy per-game revisions[] arrays
    r_cat2 = client.get("/api/catalog").json()
    assert all("revisions" not in g and "revision_count" in g for g in r_cat2["games"])


def test_restage_undoes_triage_and_keeps_check_result(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    gid = "neon_drift_001"
    cat.save_qa_report(gid, {"passed": True, "checks": {}})
    assert cat.triage(gid, "approve_train").status == "train"
    manifest = tmp_path / "train_games" / "manifest.json"
    assert gid in manifest.read_text(encoding="utf-8")

    assert cat.triage(gid, "restage").status == "qa_pass"
    assert gid not in manifest.read_text(encoding="utf-8")

    # Never checked: goes back to pending. An explicit "pending" still means pending.
    cat.triage("orb_dash_001", "reject")
    assert cat.triage("orb_dash_001", "restage").status == "pending"
    assert cat.triage(gid, "pending").status == "pending"


def test_mock_games_are_labelled_and_missing_controls_stay_empty(tmp_path: Path, monkeypatch) -> None:
    cat = _make_catalog(tmp_path)
    agent = StudioCodingAgent(cat)
    kwargs = dict(prompt="Dodge the falling orbs", viewport=(640, 640), provider="mock")

    made = agent.generate_new_game(game_id="mock_01", **kwargs)
    assert made.entry["source"] == "mock"
    assert made.entry["eval_eligible"] is False

    original = agent._invoke_provider

    def without_controls(**kw):
        parsed = original(**kw)
        parsed["brief_patch"].pop("controls")
        return parsed

    monkeypatch.setattr(agent, "_invoke_provider", without_controls)
    assert agent.generate_new_game(game_id="mock_02", **kwargs).entry["controls"] == ""


@pytest.mark.skipif(
    importlib.util.find_spec("fastapi") is None or importlib.util.find_spec("httpx") is None,
    reason="fastapi/httpx not installed in this Python runtime",
)
def test_delete_is_refused_while_pi_is_working(tmp_path: Path, monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from tools.game_studio.pi_bridge import PiOrchestrator
    from tools.game_studio.server import create_app

    cat = _make_catalog(tmp_path)
    orch = PiOrchestrator(cat)
    client = TestClient(create_app(cat, pi_orchestrator=orch))

    monkeypatch.setattr(orch, "list_runs", lambda **kw: [{}] if kw["status"] == "running" else [])
    assert client.delete("/api/games/orb_dash_001").status_code == 409
    assert cat.get_entry("orb_dash_001").game_id == "orb_dash_001"

    monkeypatch.setattr(orch, "list_runs", lambda **kw: [])
    assert client.delete("/api/games/orb_dash_001").status_code == 200
    assert client.get("/api/games/orb_dash_001").status_code == 404


def test_pi_discovery_does_not_block_and_serves_stale(tmp_path: Path, monkeypatch) -> None:
    import threading
    import time

    from tools.game_studio import pi_bridge

    gate = threading.Event()
    calls: list[int] = []

    def slow_discovery(**_kw):
        calls.append(1)
        assert gate.wait(10)
        model = "vultr/deepseek-v4.1-flash-1214"
        return pi_bridge.PiRuntimeInfo(installed=True, version=str(len(calls)), models=[{"id": model}], default_model=model)

    def wait_until(cond) -> None:
        deadline = time.monotonic() + 10
        while not cond():
            assert time.monotonic() < deadline
            time.sleep(0.01)

    monkeypatch.setattr(pi_bridge, "discover_pi_runtime", slow_discovery)
    orch = pi_bridge.PiOrchestrator(_make_catalog(tmp_path))

    # Nothing known yet: answers at once, and repeated calls share one discovery.
    assert orch.runtime_info_nowait().checking is True
    assert orch.runtime_info_nowait().checking is True
    gate.set()
    assert orch.runtime_info().version == "1"
    assert orch.runtime_info_nowait().checking is False
    assert len(calls) == 1

    # Expired: the old answer is served while a new one is fetched.
    wait_until(lambda: not orch._runtime_refreshing)
    gate.clear()
    orch._runtime_cached_at = 0.0
    assert orch.runtime_info().version == "1"
    gate.set()
    wait_until(lambda: orch._runtime_cache.version == "2")
    assert len(calls) == 2


def test_eval_qa_profile_ignores_benign_xmlns_and_prunes_stale_exports(tmp_path: Path) -> None:
    cat = _make_catalog(tmp_path)
    human_html = (
        "<!doctype html><!-- MIT License https://opensource.org/licenses/MIT -->"
        "<html><body><canvas id='c' width='800' height='600'></canvas>"
        "<svg xmlns='http://www.w3.org/2000/svg'></svg>"
        "<script>// author docs https://mit-license.org/\nconst x = 1;</script></body></html>"
    )
    # Untouched human eval game has no window.__TRAIN_STATE__ — MUST pass eval QA, fail train QA
    assert run_static_qa(human_html, qa_profile="eval")["passed"] is True
    assert run_static_qa(human_html, qa_profile="train")["passed"] is False

    entry = cat.create_game(
        game_id="human_svg_mit_01",
        title="Human SVG MIT",
        genre="platformer",
        html=human_html,
        source="human_repo",
        license_name="MIT",
        was_llm_modified=False,
    )
    assert entry.qa_profile == "eval"
    cat.triage("human_svg_mit_01", "approve_eval")
    exported_html = tmp_path / "eval_games" / "platformer" / "human_svg_mit_01.html"
    assert exported_html.is_file()

    # Rejecting must immediately prune the stale .html file and clear manifest.json
    cat.triage("human_svg_mit_01", "reject")
    assert not exported_html.exists()
    eval_manifest = json.loads((tmp_path / "eval_games" / "manifest.json").read_text(encoding="utf-8"))
    assert eval_manifest["games"] == []


def test_listing_games_does_not_read_them_from_disk_again(tmp_path: Path, monkeypatch) -> None:
    """The Studio page asks for the list every few seconds."""
    cat = _make_catalog(tmp_path)
    before = [e.game_id for e in cat.list_entries()]
    assert len(before) == 7

    def no_reading(self, *_a, **_kw):
        raise AssertionError(f"read {self}")

    monkeypatch.setattr(Path, "read_text", no_reading)
    assert [e.game_id for e in cat.list_entries()] == before
    assert cat.coverage_stats()["counts"]["all"] >= 3
