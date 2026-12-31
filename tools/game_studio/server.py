"""FastAPI server for GGA Game Studio (`localhost:8765`).

Serves:
- Visual workbench UI (`static/index.html`)
- Sandboxed offline game preview iframe (`/sandbox/{game_id}`) with strict CSP
  (`connect-src 'none'`) and an ephemeral local-only 5 Hz telemetry/snapshot bridge
- Read-only official Kaggle sample preview (`/official-assets/...`)
- Full REST API for catalog, QA verification, triage, revisions, and the
  interactive multi-turn Coding Agent (Pi / Adaption / Mock).
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from eval_games.readers import (
    DomEvalReader,
    list_eval_readers,
    register_eval_reader,
)
from gga_core.official import OFFICIAL_GGA_ROOT
from gga_core.protocol_helpers import Genre
from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.coding_agent import StudioCodingAgent, configured_providers
from tools.game_studio.frames import FrameService
from tools.game_studio.live_play import (
    DEFAULT_LOCAL_VLM_MODEL,
    DEFAULT_LOCAL_VLM_URL,
    LivePlayManager,
    probe_local_vlm,
)
from tools.game_studio.pi_bridge import ConcurrentRunError, PiOrchestrator
from tools.game_studio.replays import ReplayStore, find_ffmpeg
from tools.game_studio.spend_ledger import SpendLedger
from tools.game_studio.verifier import playwright_available, run_static_qa
from tools.game_studio.vlm_runtime import LocalVlmRuntime

_STATIC_DIR = Path(__file__).resolve().parent / "static"

# Ephemeral preview-only telemetry/console/snapshot bridge injected ONLY into the
# Studio HTTP preview response (never written into saved HTML5 game files).
_STUDIO_BRIDGE_JS = """
<script data-gga-studio-bridge="true">
(() => {
  const send = (payload) => {
    try { window.parent.postMessage(payload, '*'); } catch (_) {}
  };
  let errCountWindow = 0;
  setInterval(() => { errCountWindow = 0; }, 1000);
  const sendErr = (msg) => {
    if (errCountWindow >= 10) return;
    errCountWindow += 1;
    send({ type: 'gga_studio_error', message: String(msg).slice(0, 400) });
  };
  const origErr = console.error.bind(console);
  console.error = (...args) => {
    sendErr(args.map(String).join(' '));
    origErr(...args);
  };
  window.addEventListener('error', (e) => {
    sendErr(e.message || String(e.error || 'Script error'));
  });
  window.addEventListener('unhandledrejection', (e) => {
    sendErr('UnhandledRejection: ' + String(e.reason));
  });

  function readState() {
    const s = window.__TRAIN_STATE__;
    if (!s || typeof s !== 'object') return null;
    return {
      score: Number(s.score ?? 0),
      delta_score: Number(s.delta_score ?? 0),
      phase: String(s.phase ?? 'menu'),
      game_over: Boolean(s.game_over),
      player_xy: Array.isArray(s.player_xy) ? s.player_xy.slice(0, 2).map(Number) : null,
      goal_xy: Array.isArray(s.goal_xy) ? s.goal_xy.slice(0, 2).map(Number) : null,
      has_reset: typeof s.reset === 'function'
    };
  }

  function mainCanvas() {
    const list = Array.from(document.querySelectorAll('canvas'));
    let best = null, bestArea = 0;
    for (const c of list) {
      const r = c.getBoundingClientRect();
      const area = r.width * r.height;
      if (area > bestArea) { bestArea = area; best = c; }
    }
    return best;
  }

  setInterval(() => {
    const c = mainCanvas();
    const bbox = c ? { width: Math.round(c.width), height: Math.round(c.height) } : null;
    send({ type: 'gga_studio_telemetry', state: readState(), canvas: bbox });
  }, 200);

  window.addEventListener('message', (ev) => {
    const d = ev.data || {};
    if (d.type !== 'gga_studio_cmd') return;
    if (d.cmd === 'reset') {
      if (window.__TRAIN_STATE__ && typeof window.__TRAIN_STATE__.reset === 'function') {
        try { window.__TRAIN_STATE__.reset(); } catch (e) { send({ type: 'gga_studio_error', message: String(e) }); }
      } else {
        window.location.reload();
      }
    } else if (d.cmd === 'snapshot') {
      const c = mainCanvas();
      let dataUrl = null;
      if (c) {
        try { dataUrl = c.toDataURL('image/jpeg', 0.82); } catch (_) {}
      }
      send({ type: 'gga_studio_snapshot', tag: d.tag || 'live', data_url: dataUrl });
    }
  });
})();
</script>
"""


class GenerateGameRequest(BaseModel):
    prompt: str = Field(..., min_length=3)
    genre: str = "dodging_arcade"
    viewport: list[int] = Field(default_factory=lambda: [1600, 1000])
    game_id: str | None = None
    provider: str = "pi"
    model: str | None = None


class ImportGameRequest(BaseModel):
    game_id: str = Field(..., min_length=1)
    title: str = ""
    genre: str = "dodging_arcade"
    source: str = "human_repo"  # "human_repo" | "hf_dataset"
    license: str = "MIT"
    viewport: list[int] = Field(default_factory=lambda: [1600, 1000])
    description: str = ""
    controls: str = ""
    html: str = Field(..., min_length=20)


class ImportBundleRequest(BaseModel):
    game_id: str = Field(..., min_length=1)
    title: str = ""
    genre: str = "dodging_arcade"
    source: str = "human_repo"
    license: str = "MIT"
    viewport: list[int] = Field(default_factory=lambda: [1600, 1000])
    full_viewport: bool = False
    description: str = ""
    controls: str = ""
    source_url: str = ""
    directory_path: str | None = None
    zip_b64: str | None = None
    entry_relpath: str | None = None
    scoring: dict[str, Any] | None = None
    eval_reader_selector: str | None = None
    eval_reader_js: str | None = None
    game_over_selector: str | None = None


class RegisterEvalReaderRequest(BaseModel):
    game_id: str = Field(..., min_length=1)
    selector: str | None = None
    js_expr: str | None = None
    game_over_selector: str | None = None
    direction: str = "maximize"
    floor: float | None = None
    reference: float | None = None
    note: str = ""


class AgentInstructionRequest(BaseModel):
    instruction: str = Field(..., min_length=1)
    provider: str = "pi"
    model: str | None = None
    live_state: dict[str, Any] | None = None
    console_errors: list[str] | None = None
    screenshot_b64: str | None = None
    allow_code_edit: bool = True


class SaveCodeRequest(BaseModel):
    html: str = Field(..., min_length=20)
    note: str = "Manual code edit"


class UpdateBriefRequest(BaseModel):
    title: str | None = None
    genre: str | None = None
    description: str | None = None
    controls: str | None = None
    viewport: list[int] | None = None
    full_viewport: bool | None = None


class TriageRequest(BaseModel):
    decision: str


class RollbackRequest(BaseModel):
    version: int


class SaveSnapshotProbeRequest(BaseModel):
    slot: str  # "init" | "opened" | "active" | "reset"
    data_url: str


class CreatePiRunRequest(BaseModel):
    mode: str = "edit"  # "edit" | "generate"
    game_id: str | None = None
    instruction: str = Field(..., min_length=1)
    provider: str | None = None
    model: str | None = None
    thinking_level: str | None = None
    live_state: dict[str, Any] | None = None
    console_errors: list[str] | None = None
    screenshot_b64: str | None = None
    allow_shell: bool = False
    genre: str = "dodging_arcade"
    viewport: list[int] = Field(default_factory=lambda: [1600, 1000])


class PiMessageRequest(BaseModel):
    message: str = Field(..., min_length=1)


class StartLivePlayRequest(BaseModel):
    game_id: str = Field(..., min_length=1)
    ticks: int = Field(default=40, ge=1, le=200)
    s1_url: str | None = DEFAULT_LOCAL_VLM_URL
    s1_model: str = DEFAULT_LOCAL_VLM_MODEL
    s1_api_key: str | None = None
    s2_url: str | None = None
    s2_model: str = "Hcompany/Holo-3.1-35B-A3B"
    s2_api_key: str | None = None
    image_mode: str = "single_image"
    max_image_dim: int = Field(default=640, ge=384, le=1600)
    clock_mode: str = "pause_the_clock"
    enable_thinking: bool = False
    use_vlm: bool = True
    headed: bool = False
    latency_ticks: int = Field(default=0, ge=0, le=2)
    s1_timeout_s: float = Field(default=25.0, ge=1.0, le=120.0)
    record_video: bool = True


class VlmSettingsRequest(BaseModel):
    host: str | None = None
    port: int | None = None
    model_path: str | None = None
    mmproj_path: str | None = None
    alias: str | None = None
    ctx_size: int | None = None
    n_gpu_layers: int | None = None
    parallel: int | None = None
    enable_mtp: bool | None = None
    reasoning_budget: int | None = None
    image_min_tokens: int | None = None
    restart_if_running: bool = False


def _inject_preview_wrapper(html: str, *, full_viewport: bool = False) -> str:
    css = (
        "<style data-gga-studio-css='true'>"
        "html, body { overflow: hidden !important; } "
        "canvas { vertical-align: top !important; }"
        + (" body { margin: 0 !important; }" if full_viewport else "")
        + "</style>"
    )
    out = html
    if "</head>" in out:
        out = out.replace("</head>", css + "\n</head>", 1)
    else:
        out = css + "\n" + out
    if "</body>" in out:
        out = out.replace("</body>", _STUDIO_BRIDGE_JS + "\n</body>", 1)
    else:
        out = out + "\n" + _STUDIO_BRIDGE_JS
    return out


def create_app(
    catalog: StudioCatalog | None = None,
    pi_orchestrator: PiOrchestrator | None = None,
    live_play_manager: LivePlayManager | None = None,
    vlm_runtime: LocalVlmRuntime | None = None,
    *,
    auto_frames: bool = False,
) -> FastAPI:
    """Build the Studio app. `auto_frames` keeps every game's frames current in the background."""
    cat = catalog or StudioCatalog()
    frames = FrameService(cat, auto=auto_frames)
    cat.on_visual_change = frames.request
    frames.request_missing()
    ledger = SpendLedger(cat.workspace_dir / "spend_ledger.json")
    pi_orch = pi_orchestrator or PiOrchestrator(cat, spend_ledger=ledger)
    coder = StudioCodingAgent(cat, pi_orchestrator=pi_orch)
    live_play = live_play_manager or LivePlayManager(cat)
    vlm_rt = vlm_runtime or LocalVlmRuntime(cat.workspace_dir)
    replays = ReplayStore(cat.workspace_dir / "replays")
    app = FastAPI(title="GGA Game Studio", version="0.3.0")

    # Start Pi model discovery in the background so the first run does not wait for it
    if pi_orchestrator is None:
        pi_orch.runtime_info_nowait()

    # Self-hosted UI fonts, so the Studio stays fully offline.
    app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "service": "gga_game_studio"}

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(
            (_STATIC_DIR / "index.html").read_text(encoding="utf-8"),
            # A game must not be able to embed the Studio and press its buttons.
            headers={"Content-Security-Policy": "frame-ancestors 'none'", "Cache-Control": "no-cache"},
        )

    @app.get("/api/catalog")
    def get_catalog() -> dict[str, Any]:
        entries = [
            {**e.to_summary_dict(), **frames.info(e)} for e in cat.list_entries()
        ]
        return {
            "games": entries,
            "coverage": cat.coverage_stats(),
            "genres": [g.value for g in Genre],
            "providers": configured_providers(pi_orch, wait=False),
            "playwright_available": playwright_available(),
            "pi_runtime": pi_orch.runtime_info_nowait().to_dict(),
        }

    @app.get("/api/games/{game_id}")
    def get_game(game_id: str) -> dict[str, Any]:
        try:
            entry = cat.get_entry(game_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        html = cat.read_html(game_id)
        qa = cat.read_qa_report(game_id) or (
            run_static_qa(html, qa_profile=entry.qa_profile) if not entry.read_only else {}
        )
        return {
            "entry": entry.to_public_dict(),
            "html": html,
            "diff": cat.unified_diff(game_id),
            "chat_history": cat.read_chat_history(game_id) if not entry.read_only else [],
            "qa_report": qa,
            "probe_urls": frames.frame_urls(entry),
            "frames": {
                **frames.info(entry),
                "revision": frames.frames_revision(entry),
                "probes": frames.captions(entry),
            },
        }

    @app.get("/sandbox/{game_id}", response_class=HTMLResponse)
    def serve_sandbox_game(game_id: str) -> HTMLResponse:
        try:
            entry = cat.get_entry(game_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if entry.official_entry:
            # Redirect cleanly to read-only official assets mount
            target_url = f"/official-assets/{entry.official_entry}"
            return HTMLResponse(
                f"<!doctype html><html><head><meta http-equiv='refresh' content='0;url={target_url}'></head></html>"
            )
        if entry.is_bundle:
            target_url = f"/sandbox-bundle/{game_id}/{entry.entry_relpath}"
            return HTMLResponse(
                f"<!doctype html><html><head><meta http-equiv='refresh' content='0;url={target_url}'></head></html>"
            )
        html = _inject_preview_wrapper(
            cat.read_html(game_id),
            full_viewport=entry.full_viewport,
        )
        return HTMLResponse(
            content=html,
            headers={
                "Content-Security-Policy": (
                    "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob:; "
                    "connect-src 'none'; img-src 'self' data: blob:; font-src 'self' data:;"
                ),
                "Cache-Control": "no-store",
            },
        )

    @app.get("/sandbox-bundle/{game_id}/{asset_path:path}")
    def serve_sandbox_bundle_asset(game_id: str, asset_path: str) -> Any:
        try:
            entry = cat.get_entry(game_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        broot = cat.bundle_dir(game_id).resolve()
        target = (broot / asset_path).resolve()
        if not str(target).startswith(str(broot)) or not target.is_file():
            raise HTTPException(status_code=404, detail="Bundle asset not found.")
        csp = (
            "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob:; "
            "connect-src 'none'; img-src 'self' data: blob:; font-src 'self' data:;"
        )
        rel = target.relative_to(broot).as_posix()
        if rel == entry.entry_relpath:
            html = _inject_preview_wrapper(
                target.read_text(encoding="utf-8", errors="replace"),
                full_viewport=entry.full_viewport,
            )
            return HTMLResponse(
                content=html,
                headers={"Content-Security-Policy": csp, "Cache-Control": "no-store"},
            )
        return FileResponse(target, headers={"Content-Security-Policy": csp, "Cache-Control": "no-store"})

    @app.get("/official-assets/{asset_path:path}")
    def serve_official_asset(asset_path: str) -> FileResponse:
        assets_root = (OFFICIAL_GGA_ROOT / "assets").resolve()
        target = (assets_root / asset_path).resolve()
        if not str(target).startswith(str(assets_root)) or not target.is_file():
            raise HTTPException(status_code=404, detail="Official asset not found.")
        return FileResponse(target)

    @app.get("/api/games/{game_id}/probes/{filename}")
    def serve_probe_image(game_id: str, filename: str) -> FileResponse:
        try:
            pdir = frames.frames_dir(cat.get_entry(game_id)).resolve()
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        target = (pdir / Path(filename).name).resolve()
        if not str(target).startswith(str(pdir)) or not target.is_file():
            raise HTTPException(status_code=404, detail="Probe image not found.")
        return FileResponse(target)

    @app.get("/api/games/{game_id}/thumb")
    def serve_thumb(game_id: str) -> FileResponse:
        try:
            thumb = frames.thumb_file(cat.get_entry(game_id))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if thumb is None:
            raise HTTPException(status_code=404, detail="This game has no frames yet.")
        return FileResponse(thumb, media_type="image/jpeg")

    @app.post("/api/games/generate")
    def generate_game(req: GenerateGameRequest) -> dict[str, Any]:
        try:
            res = coder.generate_new_game(
                prompt=req.prompt,
                genre=req.genre,
                viewport=(req.viewport[0], req.viewport[1]),
                game_id=req.game_id,
                provider=req.provider,
                model=req.model,
            )
            return {
                "game_id": res.game_id,
                "provider": res.provider,
                "model": res.model,
                "explanation": res.explanation,
                "actions_taken": res.actions_taken,
                "qa_report": res.qa_report,
                "entry": res.entry,
                "chat_history": res.chat_history,
                "latency_ms": res.latency_ms,
                "coverage": cat.coverage_stats(),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/import")
    def import_game(req: ImportGameRequest) -> dict[str, Any]:
        try:
            entry = cat.create_game(
                game_id=req.game_id,
                title=req.title or req.game_id,
                genre=req.genre,
                html=req.html,
                source=req.source,
                license_name=req.license,
                viewport=(req.viewport[0], req.viewport[1]),
                description=req.description,
                controls=req.controls,
                was_llm_modified=False,
                note=f"Imported ({req.source}, {req.license})",
            )
            qa = run_static_qa(req.html, qa_profile=entry.qa_profile)
            entry = cat.save_qa_report(entry.game_id, qa)
            return {
                "entry": entry.to_public_dict(),
                "qa_report": qa,
                "coverage": cat.coverage_stats(),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/import-bundle")
    def import_bundle(req: ImportBundleRequest) -> dict[str, Any]:
        try:
            zip_raw: bytes | None = None
            if req.zip_b64:
                payload_b64 = req.zip_b64.split(",", 1)[1] if "," in req.zip_b64 else req.zip_b64
                zip_raw = base64.b64decode(payload_b64)
            entry = cat.import_bundle(
                game_id=req.game_id,
                title=req.title,
                genre=req.genre,
                source_dir=req.directory_path,
                zip_bytes=zip_raw,
                entry_relpath=req.entry_relpath,
                source=req.source,
                license_name=req.license,
                viewport=(req.viewport[0], req.viewport[1]),
                full_viewport=req.full_viewport,
                description=req.description,
                controls=req.controls,
                source_url=req.source_url,
                scoring=req.scoring,
                eval_reader_selector=req.eval_reader_selector or None,
                eval_reader_js=req.eval_reader_js or None,
                game_over_selector=req.game_over_selector or None,
            )
            qa = run_static_qa(cat.read_html(entry.game_id), qa_profile=entry.qa_profile)
            entry = cat.save_qa_report(entry.game_id, qa)
            return {
                "entry": entry.to_public_dict(),
                "qa_report": qa,
                "coverage": cat.coverage_stats(),
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/eval/readers")
    def get_eval_readers() -> dict[str, Any]:
        readers = list_eval_readers(readers_json_path=cat.readers_json_path())
        return {
            "count": len(readers),
            "readers": {
                gid: (r.to_dict() if hasattr(r, "to_dict") else {"kind": "hook", "game_id": r.game_id})
                for gid, r in sorted(readers.items())
            },
        }

    @app.post("/api/eval/readers")
    def register_reader_endpoint(req: RegisterEvalReaderRequest) -> dict[str, Any]:
        try:
            if req.selector:
                reader = DomEvalReader.from_css_selector(
                    req.game_id,
                    req.selector,
                    game_over_selector=req.game_over_selector,
                    direction=req.direction,
                    floor=req.floor,
                    reference=req.reference,
                    note=req.note,
                )
            elif req.js_expr:
                reader = DomEvalReader.from_global_expr(
                    req.game_id,
                    req.js_expr,
                    direction=req.direction,
                    floor=req.floor,
                    reference=req.reference,
                    note=req.note,
                )
            else:
                raise ValueError("Provide either `selector` or `js_expr`.")
            register_eval_reader(reader, persist=True, readers_json_path=cat.readers_json_path())
            return {"reader": reader.to_dict()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/ledger")
    def get_spend_ledger() -> dict[str, Any]:
        return ledger.summary()

    @app.post("/api/games/{game_id}/agent")
    def instruct_agent(game_id: str, req: AgentInstructionRequest) -> dict[str, Any]:
        try:
            res = coder.instruct_game(
                game_id,
                req.instruction,
                provider=req.provider,
                model=req.model,
                live_state=req.live_state,
                console_errors=req.console_errors,
                screenshot_b64=req.screenshot_b64,
                allow_code_edit=req.allow_code_edit,
            )
            return {
                "game_id": res.game_id,
                "provider": res.provider,
                "model": res.model,
                "explanation": res.explanation,
                "actions_taken": res.actions_taken,
                "code_updated": res.code_updated,
                "new_revision": res.new_revision,
                "diff": res.diff,
                "qa_report": res.qa_report,
                "entry": res.entry,
                "html": cat.read_html(game_id),
                "chat_history": res.chat_history,
                "latency_ms": res.latency_ms,
                "coverage": cat.coverage_stats(),
            }
        except ConcurrentRunError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/{game_id}/save-code")
    def save_code(game_id: str, req: SaveCodeRequest) -> dict[str, Any]:
        try:
            entry = cat.add_revision(
                game_id,
                req.html,
                note=req.note,
                author="human",
                mark_llm_modified=False,
            )
            qa = run_static_qa(req.html, qa_profile=entry.qa_profile)
            entry = cat.save_qa_report(game_id, qa)
            return {
                "entry": entry.to_public_dict(),
                "diff": cat.unified_diff(game_id),
                "qa_report": qa,
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/{game_id}/brief")
    def update_brief(game_id: str, req: UpdateBriefRequest) -> dict[str, Any]:
        try:
            entry = cat.update_brief(
                game_id,
                title=req.title,
                genre=req.genre,
                description=req.description,
                controls=req.controls,
                viewport=req.viewport,
                full_viewport=req.full_viewport,
            )
            return {"entry": entry.to_public_dict(), "coverage": cat.coverage_stats()}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/{game_id}/verify")
    def verify_game(game_id: str) -> dict[str, Any]:
        try:
            entry, report = frames.check(game_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"The checks could not run: {exc}") from exc
        return {
            "entry": entry.to_public_dict(),
            "qa_report": report,
            "coverage": cat.coverage_stats(),
        }

    @app.post("/api/games/{game_id}/probe-snapshot")
    def save_probe_snapshot(game_id: str, req: SaveSnapshotProbeRequest) -> dict[str, Any]:
        slot_map = {"init": "probe_0_init.jpg", "opened": "probe_1_opened.jpg", "active": "probe_2_active.jpg", "reset": "probe_3_reset.jpg"}
        if req.slot not in slot_map:
            raise HTTPException(status_code=400, detail=f"Invalid probe slot: {req.slot}")
        if "," not in req.data_url:
            raise HTTPException(status_code=400, detail="Invalid data URL")
        try:
            if cat.get_entry(game_id).read_only:
                raise HTTPException(status_code=400, detail="Official samples are read-only.")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        raw = base64.b64decode(req.data_url.split(",", 1)[1])
        fname = slot_map[req.slot]
        (cat.probes_dir(game_id) / fname).write_bytes(raw)
        return {"saved": fname, "url": f"/api/games/{game_id}/probes/{fname}"}

    @app.delete("/api/games/{game_id}")
    def delete_game(game_id: str) -> dict[str, Any]:
        if any(pi_orch.list_runs(game_id=game_id, status=s, limit=1) for s in ("queued", "running")):
            raise HTTPException(status_code=409, detail="Pi is still working on this game. Abort the run first.")
        try:
            res = cat.delete_game(game_id)
            frames.forget(game_id)
            return {**res, "coverage": cat.coverage_stats()}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/{game_id}/triage")
    def triage_game(game_id: str, req: TriageRequest) -> dict[str, Any]:
        try:
            entry = cat.triage(game_id, req.decision)
            return {
                "entry": entry.to_public_dict(),
                "coverage": cat.coverage_stats(),
            }
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/games/{game_id}/rollback")
    def rollback(game_id: str, req: RollbackRequest) -> dict[str, Any]:
        try:
            entry = cat.rollback_revision(game_id, req.version)
            html = cat.read_html(game_id)
            qa = run_static_qa(html, qa_profile=entry.qa_profile)
            entry = cat.save_qa_report(game_id, qa)
            return {
                "entry": entry.to_public_dict(),
                "html": html,
                "diff": cat.unified_diff(game_id),
                "qa_report": qa,
            }
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ── Pi Coding Agent Orchestrator REST + SSE API ───────────────────────

    @app.get("/api/pi/status")
    def pi_status(refresh: bool = False) -> dict[str, Any]:
        rt = pi_orch.runtime_info(refresh=refresh).to_dict()
        runs = pi_orch.list_runs(limit=100)
        return {
            "runtime": rt,
            "active_runs": sum(1 for r in runs if r["status"] in ("queued", "running")),
            "total_runs": len(runs),
        }

    @app.get("/api/pi/runs")
    def list_pi_runs(
        game_id: str | None = None,
        status: str | None = None,
        limit: int = 50,
        compact: bool = False,
    ) -> dict[str, Any]:
        """List runs. `compact` leaves out the bulky fields, for frequent polling."""
        runs = pi_orch.list_runs(game_id=game_id, status=status, limit=limit)
        if compact:
            heavy = {"diff", "qa_report", "entry", "stderr_tail", "thinking_text"}
            runs = [{k: v for k, v in r.items() if k not in heavy} for r in runs]
        return {"runs": runs, "count": len(runs)}

    @app.post("/api/pi/runs", status_code=202)
    def create_pi_run(req: CreatePiRunRequest) -> dict[str, Any]:
        try:
            model = None if req.model in (None, "", "pi-default") else req.model
            if req.mode == "generate":
                return pi_orch.start_generate_run(
                    prompt=req.instruction,
                    genre=req.genre,
                    viewport=(req.viewport[0], req.viewport[1]),
                    game_id=req.game_id,
                    provider=req.provider,
                    model=model,
                    thinking_level=req.thinking_level,
                    allow_shell=req.allow_shell,
                    wait=False,
                )
            if req.mode == "edit":
                if not req.game_id:
                    raise ValueError("game_id is required when mode='edit'.")
                return pi_orch.start_edit_run(
                    req.game_id,
                    req.instruction,
                    provider=req.provider,
                    model=model,
                    thinking_level=req.thinking_level,
                    live_state=req.live_state,
                    console_errors=req.console_errors,
                    screenshot_b64=req.screenshot_b64,
                    allow_shell=req.allow_shell,
                    wait=False,
                )
            raise ValueError(f"Unsupported mode '{req.mode}'. Expected 'edit' or 'generate'.")
        except ConcurrentRunError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/pi/runs/{run_id}")
    def get_pi_run(run_id: str, since_seq: int = 0) -> dict[str, Any]:
        try:
            return pi_orch.get_run(run_id, since_seq=since_seq)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/pi/runs/{run_id}/stream")
    def stream_pi_run(run_id: str, since_seq: int = 0) -> StreamingResponse:
        try:
            initial = pi_orch.get_run(run_id, since_seq=since_seq)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        def _event_gen():
            yield f"event: snapshot\ndata: {json.dumps(initial, ensure_ascii=False)}\n\n"
            cursor = int(initial.get("last_seq") or since_seq)
            if initial.get("status") in ("completed", "aborted", "failed"):
                yield f"event: done\ndata: {json.dumps(initial, ensure_ascii=False)}\n\n"
                return
            for ev in pi_orch.iter_run_events(run_id, since_seq=cursor):
                if ev is None:
                    yield ": heartbeat\n\n"
                    continue
                yield f"event: progress\ndata: {json.dumps(ev, ensure_ascii=False)}\n\n"
            final = pi_orch.get_run(run_id, since_seq=cursor)
            yield f"event: done\ndata: {json.dumps(final, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            _event_gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/pi/runs/{run_id}/steer")
    def steer_pi_run(run_id: str, req: PiMessageRequest) -> dict[str, Any]:
        try:
            return pi_orch.steer(run_id, req.message)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/pi/runs/{run_id}/follow-up")
    def follow_up_pi_run(run_id: str, req: PiMessageRequest) -> dict[str, Any]:
        try:
            return pi_orch.follow_up(run_id, req.message)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/pi/runs/{run_id}/abort")
    def abort_pi_run(run_id: str) -> dict[str, Any]:
        try:
            return pi_orch.abort(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # ── Live Arch 2 AI-Play Streaming Endpoints ───────────────────────────

    @app.get("/api/play/status")
    def get_play_status(s1_url: str | None = None, api_key: str | None = None) -> dict[str, Any]:
        target_url = s1_url or vlm_rt.status(include_logs=False, include_resources=False, include_assets=False)["base_url"]
        return {
            "vlm": probe_local_vlm(target_url, api_key=api_key),
            "active": live_play.active_snapshot(include_frame=False),
            "playwright_available": playwright_available(),
        }

    @app.post("/api/play/runs")
    def start_play_run(req: StartLivePlayRequest) -> dict[str, Any]:
        try:
            return live_play.start_run(
                req.game_id,
                ticks=req.ticks,
                s1_url=req.s1_url,
                s1_model=req.s1_model,
                s1_api_key=req.s1_api_key,
                s2_url=req.s2_url,
                s2_model=req.s2_model,
                s2_api_key=req.s2_api_key,
                image_mode=req.image_mode,
                max_image_dim=req.max_image_dim,
                clock_mode=req.clock_mode,
                enable_thinking=req.enable_thinking,
                use_vlm=req.use_vlm,
                headed=req.headed,
                latency_ticks=req.latency_ticks,
                s1_timeout_s=req.s1_timeout_s,
                record_video=req.record_video,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/play/runs/{run_id}")
    def get_play_run(run_id: str, include_frame: bool = True) -> dict[str, Any]:
        try:
            return live_play.get_run(run_id, include_frame=include_frame)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/play/runs/{run_id}/stream")
    def stream_play_run(run_id: str) -> StreamingResponse:
        try:
            initial = live_play.get_run(run_id, include_frame=True)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        def _event_gen():
            yield f"event: snapshot\ndata: {json.dumps(initial, ensure_ascii=False)}\n\n"
            sent_seq = int(initial.get("frame_seq") or 0)
            had_initial_frame = bool(initial.get("latest_frame_b64"))
            if initial.get("status") in ("completed", "stopped", "failed"):
                yield f"event: done\ndata: {json.dumps(initial, ensure_ascii=False)}\n\n"
                return
            for snap in live_play.iter_frames(run_id):
                if snap is None:
                    yield ": heartbeat\n\n"
                    continue
                seq = int(snap.get("frame_seq") or 0)
                if seq <= sent_seq and had_initial_frame:
                    continue
                sent_seq = seq
                had_initial_frame = had_initial_frame or bool(snap.get("latest_frame_b64"))
                yield f"event: frame\ndata: {json.dumps(snap, ensure_ascii=False)}\n\n"
            final = live_play.get_run(run_id, include_frame=not had_initial_frame)
            yield f"event: done\ndata: {json.dumps(final, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            _event_gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/api/play/runs/{run_id}/stop")
    def stop_play_run(run_id: str) -> dict[str, Any]:
        try:
            return live_play.stop_run(run_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    # ── Annotated Gameplay Replay Videos (MP4/WebM + Tick Timeline) ───────

    @app.get("/api/replays")
    def list_replays(game_id: str | None = None, limit: int = 40) -> dict[str, Any]:
        try:
            return {
                "replays": replays.list_replays(game_id=game_id, limit=limit),
                "counts_by_game": replays.counts_by_game(),
                "ffmpeg_available": bool(find_ffmpeg()),
            }
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/replays/{game_id}/{replay_id}")
    def get_replay_detail(game_id: str, replay_id: str) -> dict[str, Any]:
        try:
            return replays.get_replay(game_id, replay_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/replays/{game_id}/{replay_id}/video")
    def get_replay_video(game_id: str, replay_id: str) -> FileResponse:
        try:
            vp, media_type = replays.video_path(game_id, replay_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return FileResponse(vp, media_type=media_type, filename=vp.name)

    @app.delete("/api/replays/{game_id}/{replay_id}")
    def delete_replay(game_id: str, replay_id: str) -> dict[str, Any]:
        try:
            ok = replays.delete_replay(game_id, replay_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not ok:
            raise HTTPException(status_code=404, detail=f"Replay '{game_id}/{replay_id}' not found.")
        return {"ok": True, "game_id": game_id, "replay_id": replay_id}

    # ── Local VLM Server Control & Hardware Resource Monitor ──────────────

    @app.get("/api/vlm/status")
    def get_vlm_status(
        include_logs: bool = False,
        include_resources: bool = True,
        include_assets: bool = True,
    ) -> dict[str, Any]:
        return vlm_rt.status(
            include_logs=include_logs,
            include_resources=include_resources,
            include_assets=include_assets,
        )

    @app.post("/api/vlm/settings")
    def update_vlm_settings(req: VlmSettingsRequest) -> dict[str, Any]:
        try:
            patch = req.model_dump(exclude={"restart_if_running"}, exclude_unset=True)
            vlm_rt.update_settings(patch)
            if req.restart_if_running:
                st = vlm_rt.status(include_logs=False, include_resources=False, include_assets=False)
                if st["state"] in ("running", "starting"):
                    return vlm_rt.restart()
            return vlm_rt.status(include_logs=True, include_resources=True, include_assets=True)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/vlm/start")
    def start_vlm() -> dict[str, Any]:
        try:
            return vlm_rt.start()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/vlm/stop")
    def stop_vlm() -> dict[str, Any]:
        try:
            return vlm_rt.stop()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/vlm/restart")
    def restart_vlm() -> dict[str, Any]:
        try:
            return vlm_rt.restart()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/system/resources")
    def get_system_resources() -> dict[str, Any]:
        return vlm_rt.status(include_logs=False, include_resources=True, include_assets=False)["resources"]

    return app


def __getattr__(name: str) -> Any:
    """Build `app` for `uvicorn tools.game_studio.server:app` only when something asks for it.

    Importing this module must not create a workspace or start Pi discovery.
    """
    if name == "app":
        globals()["app"] = create_app(auto_frames=True)
        return globals()["app"]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Launch GGA Game Studio local workbench.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    import uvicorn

    print(f"GGA Game Studio running at http://{args.host}:{args.port}")
    uvicorn.run(create_app(auto_frames=True), host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
