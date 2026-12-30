"""Byte-identical prompt-cache-stable templates + 4-axis diversity game factory prompts.

CRITICAL: Keep `ORACLE_SYSTEM_PROMPT` byte-identical across all Pause-the-Clock
oracle calls to sustain prefix cache hits. Covers ALL official GGA v1.3 control
modalities (keyboard continuous/tap, left/right mouse click & hold-fire, drag,
scroll, hover+hotkey, `skip` when a program is already executing, and refusal /
reload recovery) and enforces 4-axis diversity across generated training games
(10 genres × visual themes × viewports × control modalities) to prevent dark-neon
shortcut collapse.
"""

from __future__ import annotations

import hashlib

from gga_core.protocol_helpers import Genre

VISUAL_THEMES: tuple[str, ...] = (
    "daylight_paper_editorial",    # Warm parchment / crisp ink / flat daylight UI
    "retro_pixel_arcade",          # Vibrant 16-bit daylight/colorful pixel tiles
    "clean_pastel_vector",         # Soft pastel geometric surfaces, high-contrast silhouettes
    "isometric_tactical_map",      # Textured terrain grid, crisp unit icons, top-right minimap
    "monochrome_terminal_ascii",   # High-contrast green/amber or white-on-charcoal tile grid
    "bright_blueprint_physics",    # Technical cobalt/ivory drafting blueprint & clean physics lines
    "dark_matte_synth",            # Capped to <= 20% of factory so VLMs never overfit to dark neon
)

CONTROL_MODALITIES: tuple[str, ...] = (
    "keyboard_continuous",         # Smooth Arrow/WASD steering + Space boost/action
    "keyboard_turn_tap",           # Discrete 1-tile-per-tap roguelike/puzzle (ignores held spam; R to retry)
    "mouse_aim_hold_fire",         # WASD movement + mouse pointer aim + held left mouse button firing
    "right_click_hover_hotkeys",   # Left-click select/dig, right-click move, hover + Q/W/E/R build hotkeys
    "drag_and_drop_puzzle",        # Click-hold-drag tiles/units/slingshot to target coordinates
    "scroll_and_click_strategy",   # Mouse wheel zoom/cycle + left-click UI & world targets + multi-step OK/PLAY modal
)

TARGET_VIEWPORTS: tuple[tuple[int, int], ...] = (
    (1600, 1000),  # Kaggle default
    (1600, 900),   # 16:9 wide (like cavebots)
    (640, 640),    # Square arcade (like off_line)
    (1280, 720),   # 720p standard
    (960, 640),    # 3:2 indie canvas
)

ORACLE_SYSTEM_PROMPT: str = (
    "You are an expert Generalist Gaming Agent (GGA) Oracle Teacher operating in "
    "Pause-the-Clock mode with zero latency handicap under Kaggle GGA API v1.3.\n"
    "Given the current game brief (description, controls, viewport width x height), "
    "current held inputs, in-flight program, last_action status, and sequential "
    "20 FPS / 200 ms RGB frames, output a single strict JSON object:\n"
    "{\n"
    '  "phase": "menu" | "active" | "dialogue" | "game_over" | "stuck",\n'
    '  "goal": "<concise active goal>",\n'
    '  "subgoal_hierarchy": [{"label": "...", "status": "active|pending|done|blocked"}],\n'
    '  "accomplished": ["<completed milestone>"],\n'
    '  "target_xy": [x_norm, y_norm] | null,\n'
    '  "urgency": 0.0..1.0,\n'
    '  "option_label": "click_ui" | "track_collect" | "evade" | "explore" | "invoke_llm_replan",\n'
    '  "action_sequence": [\n'
    '    {"keys": ["ArrowRight"], "buttons": [], "x": 800, "y": 500, "duration_ms": 200}\n'
    "  ]\n"
    "}\n"
    "Rules:\n"
    "1. `target_xy` uses normalized coordinates in [0.0, 1.0].\n"
    "2. Each entry in `action_sequence` is a COMPLETE official GGA v1.3 step (keys max 8, "
    "optional buttons from left/middle/right, optional integer pixel x & y together, and "
    "exact duration_ms in 0..10000). Return `action_sequence: []` when `skip` is optimal "
    "(e.g. an active drag or timed program is already executing cleanly).\n"
    "3. Match the game's true controls: use left/right mouse buttons, hover+hotkeys (q/w/e/r), "
    "held mouse buttons for continuous fire/drag, discrete 100ms taps for turn-based games, "
    "and explicit release steps only when releasing.\n"
    "4. If `last_action.ok` is false or `last_action.dropped` indicates a reload/relaunch, "
    "immediately adapt by correcting invalid params or re-entering the game from menu.\n"
    "5. Output ONLY valid JSON without markdown fences or extra commentary.\n"
)


def oracle_prefix_sha256() -> str:
    """Fingerprint of the cached oracle prompt prefix for cache-bust drift detection."""
    return hashlib.sha256(ORACLE_SYSTEM_PROMPT.encode("utf-8")).hexdigest()


def build_game_factory_prompt(
    genre: Genre,
    variant_index: int,
    *,
    visual_theme: str | None = None,
    viewport: tuple[int, int] | None = None,
    control_modality: str | None = None,
) -> str:
    """Prompt asking a coding LLM/Pi to synthesize a diverse offline HTML5 training game."""
    theme = visual_theme or VISUAL_THEMES[variant_index % len(VISUAL_THEMES)]
    vp = viewport or TARGET_VIEWPORTS[variant_index % len(TARGET_VIEWPORTS)]
    modality = control_modality or CONTROL_MODALITIES[variant_index % len(CONTROL_MODALITIES)]
    return (
        f"Generate a complete, playable, self-contained single-file HTML5 Canvas game "
        f"for genre '{genre.value}' (variant #{variant_index:03d}).\n"
        f"- Visual Theme: `{theme}` (DO NOT reuse generic black-bg + green-player + gold-orb tropes!)\n"
        f"- Exact Logical Viewport: `{vp[0]}x{vp[1]}`\n"
        f"- Primary Control Modality: `{modality}`\n\n"
        "Strict requirements:\n"
        "1. Zero external scripts, fonts, images, or CDN imports (100% offline single .html).\n"
        f"2. Exact {vp[0]}x{vp[1]} <canvas tabindex='0'> with html,body margin:0; overflow:hidden; and smooth rAF loop.\n"
        "3. Start on a clear title/menu screen, transition cleanly into active play, never award free idle score "
        "when no inputs are pressed, and support deterministic full restart via UI/hotkey AND reset().\n"
        "4. Expose a hidden RL hook (NEVER rendered as visible text on canvas or DOM) at window.__TRAIN_STATE__:\n"
        "   { score, delta_score, phase ('menu'|'active'|'dialogue'|'game_over'), "
        "game_over, player_xy: [x_norm_0_1, y_norm_0_1], goal_xy: [x_norm_0_1, y_norm_0_1], reset: () => {} }.\n"
        "   Ensure `player_xy` and `goal_xy` are finite numbers clamped in [0.0, 1.0] and `delta_score` stays "
        "observable across rendered frames (not zeroed between sub-steps).\n"
        "5. Include clear HTML comments at the top with a realistic, nuanced GGA brief: DESCRIPTION and CONTROLS.\n"
    )
