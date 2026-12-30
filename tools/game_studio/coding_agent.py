"""Interactive Multi-Turn Coding Agent for GGA Game Studio.

Handles ANY natural-language instruction on HTML5 games:
- Generate new single-file offline HTML5 games from scratch across all 10 GGA genres.
- Edit gameplay, visuals, physics, HUD, controls, difficulty, or viewport sizing.
- Inject/repair `window.__TRAIN_STATE__` (`score`, `delta_score`, `phase`, `game_over`,
  `player_xy`, `goal_xy`, `reset`) and strip external CDN calls.
- Diagnose console errors, blank canvases, or stuck states using live telemetry +
  canvas screenshots (vision).
- Auto-draft GGA `description` & `controls` briefs.

Providers:
- `pi` (default — runs the Pi coding agent; see `pi_bridge.py`)
- `adaption` (optional — within $500 credit cap via `ADAPTION_API_KEY`)
- `mock` (offline deterministic mode for instant UI/unit testing with zero API key)
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any

from gga_core.protocol_helpers import Genre
from tools.game_studio.catalog import GameEntry, StudioCatalog, sanitize_game_id
from tools.game_studio.pi_bridge import (
    PiOrchestrator,
    _build_pi_subprocess_env,
    discover_pi_runtime,
)
from tools.game_studio.starter_games import NEON_DRIFT_HTML, ORB_DASH_HTML
from tools.game_studio.verifier import run_static_qa

AGENT_SYSTEM_PROMPT = """You are the GGA Game Studio Coding Agent — an elite HTML5 Canvas/WebGL game engineer building offline browser games for the Kaggle Generalist Gaming Agent (GGA) benchmark.

Strict engineering rules for every HTML5 game you create or edit:
1. 100% OFFLINE SINGLE-FILE HTML5: Zero external <script>, <link>, fonts, images, or CDN URLs (no https:// anywhere in src/href/fetch). Everything inline in one .html file.
2. EXACT KAGGLE VIEWPORT CLEANLINESS:
   - `html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; }`
   - Prominent `<canvas>` matching the game's logical viewport (e.g. 1600x1000, 1600x900, or 640x640) with `tabindex="0"` and smooth `requestAnimationFrame` loop.
3. PLAYABLE VIA UNIVERSAL GGA CONTROLS:
   - Clean start screen dismissed by clicking the canvas OR pressing Space / Enter.
   - Standard US keyboard controls (Arrow keys, WASD, Space, Enter) and/or mouse clicks.
   - Clear game-over state that can restart via Space/Enter/R/Click AND via `window.__TRAIN_STATE__.reset()`.
4. UNIFORM HIDDEN RL HOOK (`window.__TRAIN_STATE__`, NEVER rendered visually as debug text):
   window.__TRAIN_STATE__ = {
     score: <number>,
     delta_score: <number since last tick>,
     phase: "menu" | "active" | "dialogue" | "game_over",
     game_over: <boolean>,
     player_xy: [x_norm, y_norm],   // normalized [0, 1]
     goal_xy: [x_norm, y_norm],     // normalized [0, 1]
     reset: () => { /* deterministic full reset */ }
   };

Response format — ALWAYS return ONE strict JSON object (no surrounding markdown prose):
{
  "explanation": "<concise 1-4 sentence summary of what you built, fixed, or answered>",
  "actions_taken": ["<bullet 1>", "<bullet 2>"],
  "updated_html": "<complete standalone HTML5 document string, OR null if this was purely a Q&A question with no code edits>",
  "brief_patch": {
    "title": "<optional>",
    "genre": "<optional one of the 10 GGA genres>",
    "description": "<optional concise GGA description>",
    "controls": "<optional concise GGA controls>",
    "viewport": [1600, 1000]
  }
}
"""

PROVIDER_MODELS: dict[str, list[str]] = {
    "adaption": [
        "qwen4-35b-a3b",
        "deepseek-v4.1-flash-1017",
        "glm-5.3-flash",
        "gemma-4-31b-it",
        "qwen3.5-397b",
    ],
    "mock": [
        "studio-mock-coder",
    ],
}

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_HTML_FENCE_RE = re.compile(r"```(?:html)?\s*(<!doctype html.*?</html>)\s*```", re.DOTALL | re.IGNORECASE)
_EXTERNAL_TAG_RE = re.compile(
    r"""<(?:script|link)[^>]+(?:src|href)\s*=\s*["']https?://[^"']+["'][^>]*(?:/>|>.*?</script>)""",
    re.IGNORECASE | re.DOTALL,
)


def _unsupported(provider: str) -> str:
    return f"Unsupported provider '{provider}'. Use 'pi', {', '.join(repr(p) for p in PROVIDER_MODELS)}."


@dataclass(frozen=True)
class AgentTurnResult:
    """Structured outcome from one Coding Agent instruction turn."""

    game_id: str
    provider: str
    model: str
    explanation: str
    actions_taken: list[str]
    code_updated: bool
    new_revision: int
    diff: str
    qa_report: dict[str, Any]
    entry: dict[str, Any]
    chat_history: list[dict[str, Any]]
    latency_ms: float


def configured_providers(
    pi_orchestrator: PiOrchestrator | None = None,
    *,
    wait: bool = True,
) -> dict[str, dict[str, Any]]:
    """Report which coding-agent providers have credentials/runtime ready.

    With `wait=False`, Pi discovery never blocks: `pi.checking` is true until it finishes.
    """
    if pi_orchestrator is None:
        pi_info = discover_pi_runtime(probe_models=False)
    else:
        pi_info = pi_orchestrator.runtime_info() if wait else pi_orchestrator.runtime_info_nowait()
    pi_models = [m["id"] for m in pi_info.models] if pi_info.models else ["pi-default"]
    pi_ready = bool(pi_info.installed and (pi_info.models or pi_orchestrator is None))
    pi_note = "Checking the Pi installation." if pi_info.checking else (
        f"Pi v{pi_info.version or '?'} RPC agent (read/edit/write tools, live stream, steer/abort)"
        if pi_info.installed
        else "Install: npm i -g @earendil-works/pi-coding-agent"
    )
    return {
        "pi": {
            "configured": pi_ready,
            "env_var": "pi auth login",
            "default_model": pi_info.default_model or pi_models[0],
            "models": pi_models,
            "note": pi_note,
            "streaming_rpc": True,
            "checking": pi_info.checking,
            "version": pi_info.version,
        },
        "adaption": {
            "configured": bool(_build_pi_subprocess_env().get("ADAPTION_API_KEY")),
            "env_var": "ADAPTION_API_KEY",
            "default_model": "qwen4-35b-a3b",
            "models": PROVIDER_MODELS["adaption"],
            "note": "Adaption Labs API, billed to your key",
        },
        "mock": {
            "configured": True,
            "env_var": None,
            "default_model": "studio-mock-coder",
            "models": PROVIDER_MODELS["mock"],
            "note": "Offline deterministic demo agent (zero API spend)",
            "test_only": True,  # Usable through the API and tests; the UI does not offer it.
        },
    }


def _parse_agent_json(raw_text: str) -> dict[str, Any]:
    """Resilient parser extracting structured JSON (or fallback HTML) from LLM output."""
    text = raw_text.strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    m = _JSON_FENCE_RE.search(text)
    if m:
        try:
            parsed = json.loads(m.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    # Fallback: locate outermost {...}
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    # Fallback: model returned raw HTML instead of JSON wrapper
    hm = _HTML_FENCE_RE.search(text)
    if hm:
        return {
            "explanation": "Applied updated HTML5 implementation from model output.",
            "actions_taken": ["Replaced HTML5 game code"],
            "updated_html": hm.group(1),
            "brief_patch": {},
        }
    if "<!doctype html" in text.lower() and "</html>" in text.lower():
        i0 = text.lower().find("<!doctype html")
        i1 = text.lower().rfind("</html>") + len("</html>")
        return {
            "explanation": "Applied updated HTML5 implementation from model output.",
            "actions_taken": ["Replaced HTML5 game code"],
            "updated_html": text[i0:i1],
            "brief_patch": {},
        }

    return {
        "explanation": text[:2000] or "Received empty response from model.",
        "actions_taken": [],
        "updated_html": None,
        "brief_patch": {},
    }


class StudioCodingAgent:
    """Multi-provider Coding Agent plugged into `StudioCatalog` (plus Pi RPC)."""

    def __init__(
        self,
        catalog: StudioCatalog,
        *,
        pi_orchestrator: PiOrchestrator | None = None,
    ) -> None:
        self.catalog = catalog
        self.pi_orchestrator = pi_orchestrator

    def _call_adaption(
        self,
        *,
        model: str,
        user_prompt: str,
        history: list[dict[str, Any]],
        screenshot_b64: str | None = None,
    ) -> str:
        api_key = os.environ.get("ADAPTION_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ADAPTION_API_KEY is not set. Export ADAPTION_API_KEY or switch provider."
            )
        from adaption import Adaption

        client = Adaption(api_key=api_key)
        history_text = ""
        if history:
            snippets = [f"{t.get('role')}: {str(t.get('content', ''))[:400]}" for t in history[-4:]]
            history_text = "Recent conversation:\n" + "\n".join(snippets) + "\n\n"
        full_prompt = history_text + user_prompt

        input_payload: Any
        if screenshot_b64:
            img_url = (
                screenshot_b64
                if screenshot_b64.startswith("data:")
                else f"data:image/jpeg;base64,{screenshot_b64}"
            )
            input_payload = [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": full_prompt},
                        {"type": "input_image", "image_url": img_url},
                    ],
                }
            ]
        else:
            input_payload = full_prompt

        resp = client.responses.create(
            model=model,
            instructions=AGENT_SYSTEM_PROMPT,
            input=input_payload,
        )
        return getattr(resp, "output_text", "") or str(resp)

    def _call_mock(
        self,
        *,
        instruction: str,
        current_html: str,
        entry: GameEntry | None,
        genre_hint: str = "dodging_arcade",
        viewport_hint: tuple[int, int] = (1600, 1000),
    ) -> dict[str, Any]:
        """Offline deterministic agent for zero-API-key testing & instant local edits."""
        low = instruction.lower()
        actions: list[str] = []
        updated: str | None = None
        brief_patch: dict[str, Any] = {}

        if entry is None:
            # Generate a brand-new offline single-file game
            base_html = NEON_DRIFT_HTML if viewport_hint[0] >= 1000 else ORB_DASH_HTML
            title_clean = instruction.strip()[:48] or f"Generated {genre_hint}"
            patched = re.sub(
                r"<title>.*?</title>",
                f"<title>{title_clean}</title>",
                base_html,
                count=1,
                flags=re.IGNORECASE,
            )
            return {
                "explanation": (
                    f"[Mock Agent] Generated offline single-file HTML5 game for genre '{genre_hint}' "
                    f"at {viewport_hint[0]}x{viewport_hint[1]} with live window.__TRAIN_STATE__."
                ),
                "actions_taken": [
                    f"Created self-contained {viewport_hint[0]}x{viewport_hint[1]} HTML5 Canvas game",
                    "Wired window.__TRAIN_STATE__ with score, delta_score, phase, xy, and reset()",
                ],
                "updated_html": patched,
                "brief_patch": {
                    "title": title_clean,
                    "genre": genre_hint,
                    "viewport": list(viewport_hint),
                    "description": f"Playable {genre_hint} game generated from prompt: {instruction[:120]}",
                    "controls": "Click or press Space to start. Use Arrow keys or WASD to play, R to reset.",
                },
            }

        html = current_html
        # 1. Strip external CDN refs if asked or detected
        if ("offline" in low or "cdn" in low or "external" in low or "fix" in low) and _EXTERNAL_TAG_RE.search(html):
            html = _EXTERNAL_TAG_RE.sub("<!-- removed external CDN tag -->", html)
            actions.append("Removed external http(s) script/stylesheet tags for strict offline play")
            updated = html

        # 2. Inject window.__TRAIN_STATE__ if missing or requested
        if ("train_state" in low or "__train_state__" in low or "hook" in low or "fix" in low) and "window.__TRAIN_STATE__" not in html:
            shim = (
                "\n<script>\n"
                "window.__TRAIN_STATE__ = window.__TRAIN_STATE__ || {\n"
                "  score: 0, delta_score: 0, phase: 'menu', game_over: false,\n"
                "  player_xy: [0.5, 0.5], goal_xy: [0.75, 0.5],\n"
                "  reset: () => { window.location.reload(); }\n"
                "};\n"
                "</script>\n"
            )
            html = html.replace("</body>", shim + "</body>") if "</body>" in html else html + shim
            actions.append("Injected fallback window.__TRAIN_STATE__ RL hook + reset()")
            updated = html

        # 3. Draft brief if asked
        if "brief" in low or "description" in low or "controls" in low:
            brief_patch = {"description": entry.description, "controls": entry.controls}
            actions.append("Kept the existing description and controls (mock mode cannot write a brief)")

        # 4. General edit fallback so freeform instructions demonstrably create a clean diff
        if updated is None and not brief_patch and any(
            w in low for w in ("add", "change", "edit", "fix", "faster", "slower", "color", "harder", "easier", "tune", "resize", "score")
        ):
            stamp = f"<!-- Coding Agent edit: {instruction.replace('--', '-')[:120]} -->"
            updated = html.replace("</head>", f"{stamp}\n</head>") if "</head>" in html else stamp + "\n" + html
            actions.append(f"Applied instruction note in mock mode: '{instruction[:80]}'")

        explanation = (
            f"[Mock Agent] Completed instruction on '{entry.game_id}'. "
            + ("Choose Pi or Adaption for real code generation and rewrites." if actions else "Answered without code modifications.")
        )
        return {
            "explanation": explanation,
            "actions_taken": actions,
            "updated_html": updated,
            "brief_patch": brief_patch,
        }

    def _invoke_provider(
        self,
        *,
        provider: str,
        model: str,
        instruction: str,
        user_prompt: str,
        current_html: str,
        entry: GameEntry | None,
        history: list[dict[str, Any]],
        screenshot_b64: str | None = None,
        genre_hint: str = "dodging_arcade",
        viewport_hint: tuple[int, int] = (1600, 1000),
    ) -> dict[str, Any]:
        if provider == "mock":
            return self._call_mock(
                instruction=instruction,
                current_html=current_html,
                entry=entry,
                genre_hint=genre_hint,
                viewport_hint=viewport_hint,
            )
        if provider == "adaption":
            raw = self._call_adaption(
                model=model,
                user_prompt=user_prompt,
                history=history,
                screenshot_b64=screenshot_b64,
            )
            return _parse_agent_json(raw)
        raise ValueError(_unsupported(provider))

    def instruct_game(
        self,
        game_id: str,
        instruction: str,
        *,
        provider: str = "pi",
        model: str | None = None,
        live_state: dict[str, Any] | None = None,
        console_errors: list[str] | None = None,
        screenshot_b64: str | None = None,
        allow_code_edit: bool = True,
    ) -> AgentTurnResult:
        """Execute any natural-language instruction on an existing staged game."""
        t0 = time.perf_counter()
        entry = self.catalog.get_entry(game_id)
        if entry.read_only:
            raise ValueError(
                f"Official sample game '{game_id}' is read-only. Create or select a staged game instead."
            )

        if provider == "pi":
            orch = self.pi_orchestrator or PiOrchestrator(self.catalog)
            snap = orch.start_edit_run(
                game_id,
                instruction,
                model=None if model in (None, "", "pi-default") else model,
                live_state=live_state,
                console_errors=console_errors,
                screenshot_b64=screenshot_b64,
                wait=True,
            )
            if snap.get("status") != "completed":
                raise RuntimeError(str(snap.get("error") or f"Pi run ended with status={snap.get('status')}"))
            return AgentTurnResult(
                game_id=game_id,
                provider="pi",
                model=str(snap.get("pi_model") or model or "pi-default"),
                explanation=str(snap.get("assistant_text") or "Pi completed the instruction."),
                actions_taken=[
                    f"{tc.get('tool')} {tc.get('target', '')}".strip()
                    for tc in (snap.get("tool_calls") or [])
                ],
                code_updated=bool(snap.get("code_updated")),
                new_revision=int(snap.get("new_revision") or entry.current_revision),
                diff=str(snap.get("diff") or ""),
                qa_report=dict(snap.get("qa_report") or {}),
                entry=dict(snap.get("entry") or self.catalog.get_entry(game_id).to_public_dict()),
                chat_history=self.catalog.read_chat_history(game_id),
                latency_ms=float(snap.get("latency_ms") or 0.0),
            )

        if provider not in PROVIDER_MODELS:
            raise ValueError(_unsupported(provider))
        selected_model = model or configured_providers(self.pi_orchestrator)[provider]["default_model"]
        current_html = self.catalog.read_html(game_id)
        qa_before = self.catalog.read_qa_report(game_id) or run_static_qa(current_html, qa_profile=entry.qa_profile)
        history = self.catalog.read_chat_history(game_id)

        user_prompt = (
            f"USER INSTRUCTION:\n{instruction}\n\n"
            f"GAME METADATA:\n"
            f"- game_id: {entry.game_id}\n"
            f"- title: {entry.title}\n"
            f"- genre: {entry.genre}\n"
            f"- viewport: {entry.viewport[0]}x{entry.viewport[1]}\n"
            f"- description: {entry.description}\n"
            f"- controls: {entry.controls}\n\n"
            f"CURRENT QA REPORT:\n{json.dumps(qa_before, indent=2)[:2500]}\n\n"
            f"LIVE window.__TRAIN_STATE__:\n{json.dumps(live_state or {}, indent=2)}\n\n"
            f"LIVE CONSOLE ERRORS:\n{json.dumps(console_errors or [], indent=2)}\n\n"
            f"CURRENT HTML SOURCE (v{entry.current_revision}):\n```html\n{current_html}\n```\n"
        )

        self.catalog.append_chat_message(
            game_id,
            "user",
            instruction,
            meta={"provider": provider, "model": selected_model, "had_screenshot": bool(screenshot_b64)},
        )

        try:
            parsed = self._invoke_provider(
                provider=provider,
                model=selected_model,
                instruction=instruction,
                user_prompt=user_prompt,
                current_html=current_html,
                entry=entry,
                history=history,
                screenshot_b64=screenshot_b64,
            )
        except Exception as exc:
            # Answer the request in the chat too, so it does not look unanswered later.
            self.catalog.append_chat_message(
                game_id,
                "assistant",
                f"This request failed: {exc}",
                meta={"provider": provider, "model": selected_model, "status": "failed", "code_updated": False},
            )
            raise

        explanation = str(parsed.get("explanation") or "Done.")
        actions_taken = [str(a) for a in parsed.get("actions_taken") or []]
        updated_html = parsed.get("updated_html")
        brief_patch = parsed.get("brief_patch") or {}

        code_updated = False
        if allow_code_edit and isinstance(updated_html, str) and len(updated_html.strip()) > 40:
            if updated_html.strip() != current_html.strip():
                entry = self.catalog.add_revision(
                    game_id,
                    updated_html,
                    note=f"[{provider}/{selected_model}] {instruction[:100]}",
                    author=f"{provider}:{selected_model}",
                    mark_llm_modified=True,
                )
                code_updated = True

        if isinstance(brief_patch, dict) and brief_patch:
            valid_genres = {g.value for g in Genre}
            g_val = brief_patch.get("genre")
            entry = self.catalog.update_brief(
                game_id,
                title=brief_patch.get("title"),
                genre=g_val if g_val in valid_genres else None,
                description=brief_patch.get("description"),
                controls=brief_patch.get("controls"),
                viewport=brief_patch.get("viewport"),
            )

        qa_after = run_static_qa(self.catalog.read_html(game_id), qa_profile=entry.qa_profile)
        entry = self.catalog.save_qa_report(game_id, qa_after)
        diff_text = self.catalog.unified_diff(game_id)
        updated_history = self.catalog.append_chat_message(
            game_id,
            "assistant",
            explanation,
            meta={
                "provider": provider,
                "model": selected_model,
                "code_updated": code_updated,
                "revision": entry.current_revision,
                "actions_taken": actions_taken,
            },
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        return AgentTurnResult(
            game_id=game_id,
            provider=provider,
            model=selected_model,
            explanation=explanation,
            actions_taken=actions_taken,
            code_updated=code_updated,
            new_revision=entry.current_revision,
            diff=diff_text,
            qa_report=qa_after,
            entry=entry.to_public_dict(),
            chat_history=updated_history,
            latency_ms=elapsed_ms,
        )

    def generate_new_game(
        self,
        *,
        prompt: str,
        genre: str = "dodging_arcade",
        viewport: tuple[int, int] = (1600, 1000),
        game_id: str | None = None,
        provider: str = "pi",
        model: str | None = None,
    ) -> AgentTurnResult:
        """Generate a brand-new offline HTML5 game from any natural-language prompt."""
        t0 = time.perf_counter()
        if provider == "pi":
            orch = self.pi_orchestrator or PiOrchestrator(self.catalog)
            snap = orch.start_generate_run(
                prompt=prompt,
                genre=genre,
                viewport=viewport,
                game_id=game_id,
                model=None if model in (None, "", "pi-default") else model,
                wait=True,
            )
            if snap.get("status") != "completed":
                raise RuntimeError(str(snap.get("error") or f"Pi generate run ended with status={snap.get('status')}"))
            gid = str(snap["game_id"])
            return AgentTurnResult(
                game_id=gid,
                provider="pi",
                model=str(snap.get("pi_model") or model or "pi-default"),
                explanation=str(snap.get("assistant_text") or f"Generated {gid} via Pi."),
                actions_taken=[
                    f"{tc.get('tool')} {tc.get('target', '')}".strip()
                    for tc in (snap.get("tool_calls") or [])
                ],
                code_updated=True,
                new_revision=0,
                diff="",
                qa_report=dict(snap.get("qa_report") or {}),
                entry=dict(snap.get("entry") or self.catalog.get_entry(gid).to_public_dict()),
                chat_history=self.catalog.read_chat_history(gid),
                latency_ms=float(snap.get("latency_ms") or 0.0),
            )

        if provider not in PROVIDER_MODELS:
            raise ValueError(_unsupported(provider))
        selected_model = model or configured_providers(self.pi_orchestrator)[provider]["default_model"]
        vw, vh = int(viewport[0]), int(viewport[1])
        user_prompt = (
            f"CREATE A BRAND-NEW SELF-CONTAINED OFFLINE HTML5 GAME.\n"
            f"- Genre: {genre}\n"
            f"- Exact Canvas & Viewport Size: {vw}x{vh}\n"
            f"- User Creative Brief / Instructions:\n{prompt}\n\n"
            "Make it visually crisp, immediately playable via keyboard/mouse, 100% offline, "
            "and expose accurate live window.__TRAIN_STATE__ (score, delta_score, phase, "
            "game_over, player_xy, goal_xy, reset)."
        )

        parsed = self._invoke_provider(
            provider=provider,
            model=selected_model,
            instruction=prompt,
            user_prompt=user_prompt,
            current_html="",
            entry=None,
            history=[],
            genre_hint=genre,
            viewport_hint=(vw, vh),
        )

        html = parsed.get("updated_html")
        if not isinstance(html, str) or len(html.strip()) < 50:
            raise RuntimeError("Coding agent did not return valid HTML5 code for the new game.")

        brief = parsed.get("brief_patch") or {}
        gid = sanitize_game_id(game_id or f"{genre}_{int(time.time()) % 100000}")
        # Ensure unique ID
        existing_ids = {e.game_id for e in self.catalog.list_entries()}
        if gid in existing_ids:
            gid = f"{gid}_{int(time.time()) % 1000}"

        entry = self.catalog.create_game(
            game_id=gid,
            title=str(brief.get("title") or gid.replace("_", " ").title()),
            genre=genre,
            html=html,
            source="mock" if provider == "mock" else "deepseek_factory",
            license_name="MIT",
            viewport=(vw, vh),
            description=str(brief.get("description") or prompt[:200]),
            controls=str(brief.get("controls") or ""),  # Left empty so the UI can flag it.
            was_llm_modified=True,
            note=f"Generated via {provider}/{selected_model}",
        )
        qa = run_static_qa(html)
        entry = self.catalog.save_qa_report(gid, qa)
        self.catalog.append_chat_message(gid, "user", f"[Generate {genre} @ {vw}x{vh}] {prompt}")
        history = self.catalog.append_chat_message(
            gid,
            "assistant",
            str(parsed.get("explanation") or f"Generated {gid}."),
            meta={"provider": provider, "model": selected_model, "revision": 0, "code_updated": True},
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return AgentTurnResult(
            game_id=gid,
            provider=provider,
            model=selected_model,
            explanation=str(parsed.get("explanation") or f"Generated {gid}."),
            actions_taken=[str(a) for a in parsed.get("actions_taken") or []],
            code_updated=True,
            new_revision=0,
            diff="",
            qa_report=qa,
            entry=entry.to_public_dict(),
            chat_history=history,
            latency_ms=elapsed_ms,
        )
