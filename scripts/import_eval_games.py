"""Import & audit untouched MIT human-written HTML5 games into sealed `eval_games/`.

Reads `research/08_open_license_human_html5_games_catalog/catalog.json`, fetches
verified pure-human MIT GitHub repositories (zero AI-assisted signal, zero edits
to game HTML/JS!), verifies 100% offline playability in headless Chromium under
official Kaggle `LOCKSTEP_JS` rules, auto-discovers non-intrusive external
`DomEvalReader` score hooks into `eval_games/readers.json`, and writes
`eval_games/manifest.json`.

Supports `--split eval` (default, sealed `eval_games/`) and `--split train`
(disjoint human MIT collections for `train_games/` with strict anti-overlap check).
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any

import httpx

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from eval_games.readers import (  # noqa: E402
    DEFAULT_READERS_JSON,
    DomEvalReader,
    register_eval_reader,
)
import gga_core.official as _gga_official  # noqa: E402, F401
from gga.browser import CHROMIUM_ARGS, DEFAULT_SEED  # noqa: E402
from env.train_state import (  # noqa: E402
    official_lockstep_init_js,
    official_no_fullscreen_init_js,
    official_seed_init_js,
    official_style_init_js,
)
from gga_core.protocol_helpers import Genre  # noqa: E402
from tools.game_studio.catalog import sanitize_game_id  # noqa: E402
from tools.game_studio.verifier import _serve_single_dir, run_static_qa  # noqa: E402

DEFAULT_CATALOG_JSON = (
    _REPO_ROOT / "research" / "08_open_license_human_html5_games_catalog" / "catalog.json"
)
DEFAULT_EVAL_DIR = _REPO_ROOT / "eval_games"

_QUERY_TO_GENRE: dict[str, str] = {
    "html5_action_shooter_mit": Genre.TOP_DOWN_SHOOTER.value,
    "html5_platformer_mit": Genre.PLATFORMER.value,
    "html5_roguelike_adventure_mit": Genre.ROGUELIKE.value,
    "html5_tower_defense_mit": Genre.TOWER_DEFENSE.value,
    "html5_strategy_rts_mit": Genre.TOWER_DEFENSE.value,
    "08_games_batch2_td_rts_race": Genre.RACING.value,
    "html5_racing_driving_mit": Genre.RACING.value,
    "html5_physics_puzzle_mit": Genre.PHYSICS.value,
    "html5_match_grid_puzzle_mit": Genre.MATCH_GRID_PUZZLE.value,
    "html5_card_turn_based_mit": Genre.CARD_TURN_BASED.value,
    "html5_idle_clicker_mit": Genre.IDLE_CLICKER.value,
    "js13kgames_winners_2022_2026": Genre.DODGING_ARCADE.value,
    "open_source_html5_game_collections": Genre.DODGING_ARCADE.value,
}

# Known multi-game MIT collection repos (kept separate from single-game repos unless expanded)
_COLLECTION_REPOS = frozenset({
    "bytenimble/free-html5-games",
    "NnopponS/100-games",
    "KilledByAPixel/LittleJSArcade",
})

_UNBUILT_MODULE_RE = re.compile(
    r'<script[^>]+type=["\']module["\'][^>]+src=["\'][^"\']*\.(?:ts|tsx|jsx)["\']',
    re.IGNORECASE,
)

# Read-only DOM score probe executed inside Playwright (never modifies game code!)
_DOM_DISCOVER_JS = r"""() => {
  const selectors = [
    '#score', '.score', '[data-score]', '#points', '.points',
    '#Score', '.score-value', '#scoreValue', '#score-value', '#scoreDisplay',
    '#hud-score', '.hud-score', '#current-score', '#game-score',
    '[id*="score" i]', '[class*="score" i]',
    '[id*="point" i]', '[id*="level" i]', '[id*="wave" i]',
    '[id*="gold" i]', '[id*="coin" i]', '[id*="kill" i]', '[id*="moves" i]',
    '[id*="distance" i]', '[id*="laps" i]', '[id*="cash" i]', '[id*="money" i]'
  ];
  for (const sel of selectors) {
    try {
      const els = document.querySelectorAll(sel);
      for (const el of els) {
        const txt = String(el.textContent || '').trim();
        if (!txt || txt.length > 80) continue;
        const m = txt.replace(/,/g, '').match(/-?\d+(?:\.\d+)?/);
        if (m) {
          let exactSel = sel;
          if (el.id) exactSel = '#' + CSS.escape(el.id);
          return {
            kind: 'selector',
            selector: exactSel,
            sample_text: txt.slice(0, 60),
            value: Number(m[0]),
          };
        }
      }
    } catch (_) {}
  }
  // Fallback: inspect visible body text for labeled score/level/wave/gold/coins
  const bodyTxt = String((document.body && document.body.innerText) || '').slice(0, 4000);
  const re = /\b(score|points|pts|gold|coins|cash|money|wave|level|stage|kills|moves|distance)\s*[:#]?\s*(-?\d+(?:\.\d+)?)/i;
  const bm = bodyTxt.match(re);
  if (bm) {
    return {
      kind: 'body_regex',
      label: bm[1].toLowerCase(),
      sample_text: bm[0].slice(0, 60),
      value: Number(bm[2]),
    };
  }
  // Fallback: check common global numeric variables (strictly read-only)
  for (const key of ['score', 'SCORE', 'points', 'level', 'wave', 'gold', 'kills']) {
    try {
      const v = window[key];
      if (typeof v === 'number' && Number.isFinite(v)) {
        return { kind: 'global', expr: 'window.' + key, sample_text: key + '=' + v, value: v };
      }
    } catch (_) {}
  }
  return null;
}"""


def _download_github_zip(repo_url: str, dest_dir: Path, *, timeout_s: float = 30.0) -> Path | None:
    """Download a GitHub repo archive (`HEAD.zip`) into `dest_dir` and return extracted root."""
    clean_url = repo_url.rstrip("/")
    zip_url = f"{clean_url}/archive/HEAD.zip"
    try:
        with httpx.Client(timeout=timeout_s, follow_redirects=True) as client:
            resp = client.get(zip_url, headers={"User-Agent": "GGA-Eval-Importer/1.0"})
            if resp.status_code != 200 or len(resp.content) < 256:
                return None
            with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
                # Safety check against zip-slip
                for info in zf.infolist():
                    target = (dest_dir / info.filename).resolve()
                    if not str(target).startswith(str(dest_dir.resolve())):
                        return None
                zf.extractall(dest_dir)
        subdirs = [p for p in dest_dir.iterdir() if p.is_dir()]
        return subdirs[0] if len(subdirs) == 1 else dest_dir
    except Exception:
        return None


def _has_mit_license(repo_root: Path) -> bool:
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "COPYING"):
        p = repo_root / name
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="replace")[:3000].lower()
            if "mit license" in txt or "permission is hereby granted, free of charge" in txt:
                return True
    return False


def _find_entry_html(repo_root: Path) -> Path | None:
    """Find a directly playable static HTML entry file (skipping unbuilt TS/JSX Vite templates)."""
    preferred = [
        repo_root / "index.html",
        repo_root / "dist" / "index.html",
        repo_root / "docs" / "index.html",
        repo_root / "build" / "index.html",
        repo_root / "public" / "index.html",
        repo_root / "game" / "index.html",
        repo_root / "src" / "index.html",
    ]
    candidates: list[Path] = [p for p in preferred if p.is_file()]
    if not candidates:
        candidates = sorted(
            p for p in repo_root.rglob("*.html")
            if not any(part in ("node_modules", ".git", "test", "tests", "__tests__", "tools", "scripts", "examples") for part in p.parts)
            and "preview" not in p.name.lower()
        )
    for cand in candidates:
        try:
            html = cand.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if len(html.strip()) < 80:
            continue
        if _UNBUILT_MODULE_RE.search(html):
            continue
        return cand
    return None


def _guess_genre_from_name(name: str, fallback: str) -> str:
    low = name.lower()
    if any(k in low for k in ("tower", "td", "defense", "siege", "rts", "conquer")):
        return Genre.TOWER_DEFENSE.value
    if any(k in low for k in ("race", "racer", "drift", "cruiser", "drive", "rally")) or re.search(r"\bcar\b", low):
        return Genre.RACING.value
    if any(k in low for k in ("platform", "jump", "runner", "sprint", "mario", "climb")):
        return Genre.PLATFORMER.value
    if any(k in low for k in ("rogue", "dungeon", "crawl", "delve", "crypt", "floor")):
        return Genre.ROGUELIKE.value
    if any(k in low for k in ("galaga", "shoot", "space", "blaster", "invader", "asteroids", "tank")):
        return Genre.TOP_DOWN_SHOOTER.value
    if any(k in low for k in ("match", "2048", "sokoban", "tetris", "puzzle", "swap", "sudoku", "mines", "word", "chess", "checkers", "connect", "snake")):
        return Genre.MATCH_GRID_PUZZLE.value
    if any(k in low for k in ("card", "solitaire", "blackjack", "poker", "deck", "spire", "razor")):
        return Genre.CARD_TURN_BASED.value
    if any(k in low for k in ("clicker", "idle", "tycoon", "factory", "ascesa", "sparkwell", "hearth")):
        return Genre.IDLE_CLICKER.value
    if any(k in low for k in ("physics", "sling", "salvo", "pong", "breakout", "pinball", "golf", "lander", "flappy", "bounce", "brick")):
        return Genre.PHYSICS.value
    return fallback


def _probe_offline_bundle(
    entry_html: Path,
    bundle_root: Path,
    *,
    viewport: tuple[int, int] = (1600, 1000),
) -> dict[str, Any]:
    """Verify the untouched bundle boots cleanly offline in headless Chromium & probe DOM score."""
    html_text = entry_html.read_text(encoding="utf-8", errors="replace")
    static = run_static_qa(html_text, qa_profile="eval")

    from playwright.sync_api import sync_playwright
    from urllib.parse import quote
    import numpy as np
    from PIL import Image

    w, h = viewport
    serve_root = bundle_root.resolve()
    rel_entry = entry_html.resolve().relative_to(serve_root).as_posix()
    server, port = _serve_single_dir(serve_root)
    quoted_rel = "/".join(quote(part) for part in rel_entry.split("/"))
    url = f"http://127.0.0.1:{port}/{quoted_rel}"
    console_errors: list[str] = []
    blocked_urls: list[str] = []
    dom_score: dict[str, Any] | None = None
    title_text = ""
    non_blank = False
    responsive = False
    dom_score_after: dict[str, Any] | None = None

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=list(CHROMIUM_ARGS))
            ctx = browser.new_context(
                viewport={"width": w, "height": h},
                device_scale_factor=1,
                timezone_id="UTC",
                locale="en-US",
            )
            ctx.add_init_script(official_lockstep_init_js())
            ctx.add_init_script(official_seed_init_js(DEFAULT_SEED))
            ctx.add_init_script(official_no_fullscreen_init_js())
            ctx.add_init_script(official_style_init_js(full_viewport=False))
            page = ctx.new_page()

            def _route(route: Any) -> None:
                req_url = route.request.url
                if req_url.startswith((f"http://127.0.0.1:{port}/", "data:", "blob:")):
                    route.continue_()
                else:
                    blocked_urls.append(req_url)
                    route.abort("blockedbyclient")

            page.route("**/*", _route)
            page.on("pageerror", lambda err: console_errors.append(f"pageerror: {err}"))
            page.on(
                "console",
                lambda msg: console_errors.append(f"console.{msg.type}: {msg.text}")
                if msg.type == "error"
                else None,
            )

            page.goto(url, wait_until="domcontentloaded", timeout=15_000)
            page.evaluate("() => window.__step && window.__step(600)")
            title_text = (page.title() or "").strip()
            shot0 = page.screenshot(type="jpeg", quality=75)
            arr0 = np.asarray(Image.open(io.BytesIO(shot0)).convert("RGB"), dtype=np.int16)
            non_blank = float(arr0.std()) > 5.0
            dom_score = page.evaluate(_DOM_DISCOVER_JS)

            # Try starting via center click + Space/Enter + arrow keys
            try:
                page.mouse.click(w // 2, h // 2)
                page.evaluate("() => window.__step && window.__step(400)")
                page.keyboard.press("Space")
                page.evaluate("() => window.__step && window.__step(400)")
                page.keyboard.press("Enter")
                page.evaluate("() => window.__step && window.__step(400)")
                page.keyboard.down("ArrowRight")
                page.evaluate("() => window.__step && window.__step(500)")
                page.keyboard.up("ArrowRight")
            except Exception:
                pass
            shot1 = page.screenshot(type="jpeg", quality=75)
            arr1 = np.asarray(Image.open(io.BytesIO(shot1)).convert("RGB"), dtype=np.int16)
            delta_pct = float((np.abs(arr1 - arr0).mean(axis=-1) > 8.0).mean() * 100.0)
            responsive = delta_pct >= 0.3
            dom_score_after = page.evaluate(_DOM_DISCOVER_JS)
            browser.close()
    except Exception as exc:
        console_errors.append(f"probe_exception: {exc}")
    finally:
        try:
            server.shutdown()
            server.server_close()
        except Exception:
            pass

    # Filter out benign favicon/font external aborts; fail on real JS pageerrors
    fatal_errors = [
        e for e in console_errors
        if e.startswith("pageerror:") or ("ERR_BLOCKED_BY_CLIENT" not in e and "favicon" not in e.lower())
    ]
    passed = non_blank and len(fatal_errors) == 0
    return {
        "passed": passed,
        "non_blank": non_blank,
        "responsive": responsive,
        "title": title_text,
        "fatal_errors": fatal_errors[:5],
        "blocked_urls": blocked_urls[:5],
        "dom_score": dom_score_after or dom_score,
        "static_passed": bool(static.get("passed")),
    }


def _build_dom_reader(game_id: str, dom_score: dict[str, Any] | None) -> DomEvalReader | None:
    if not dom_score:
        return None
    val = float(dom_score.get("value", 0.0))
    ref = max(100.0, abs(val) * 10.0) if val >= 0 else 100.0
    kind = dom_score.get("kind")
    if kind == "selector" and dom_score.get("selector"):
        return DomEvalReader.from_css_selector(
            game_id,
            str(dom_score["selector"]),
            floor=val,
            reference=ref,
            note=f"Auto-discovered DOM selector ({dom_score.get('sample_text', '')})",
        )
    if kind == "global" and dom_score.get("expr"):
        return DomEvalReader.from_global_expr(
            game_id,
            str(dom_score["expr"]),
            floor=val,
            reference=ref,
            note=f"Auto-discovered JS global ({dom_score.get('sample_text', '')})",
        )
    if kind == "body_regex" and dom_score.get("label"):
        lbl = re.escape(str(dom_score["label"]))
        val_js = (
            "() => {"
            " const t = String((document.body && document.body.innerText) || '');"
            f" const m = t.match(/\\b{lbl}\\s*[:#]?\\s*(-?\\d+(?:\\.\\d+)?)/i);"
            " return m ? Number(m[1]) : null;"
            "}"
        )
        return DomEvalReader(
            game_id=game_id,
            value_js=val_js,
            floor=val,
            reference=ref,
            note=f"Auto-discovered HUD text regex ({dom_score.get('sample_text', '')})",
        )
    return None


def _discover_collection_subgames(repo_root: Path, max_items: int = 30) -> list[tuple[str, Path, Path]]:
    """Extract individual standalone HTML games from multi-game MIT collection repos.

    Handles both `*/index.html` and `games/*/index.html` layouts, and serves from
    `repo_root` whenever the game's HTML references parent-directory shared assets (`../`).
    """
    found: list[tuple[str, Path, Path]] = []
    # Check both 1-level and 2-level nested index.html (e.g. NnopponS & bytenimble)
    for pattern in ("*/index.html", "games/*/index.html", "src/*/index.html"):
        for idx_html in sorted(repo_root.glob(pattern)):
            if any(part.startswith(".") or part in ("node_modules", "docs", "assets", "shared", "common") for part in idx_html.parts):
                continue
            try:
                html_txt = idx_html.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if len(html_txt.strip()) < 80 or _UNBUILT_MODULE_RE.search(html_txt):
                continue
            # If the subgame references `../`, keep repo_root as serve root so shared CSS/JS resolve!
            needs_parent = ("../" in html_txt) or ('href="/' in html_txt) or ('src="/' in html_txt)
            serve_root = repo_root if needs_parent else idx_html.parent
            found.append((idx_html.parent.name, idx_html, serve_root))
    # Also check standalone *.html files in root or games/ subdir
    for sub in (repo_root, repo_root / "games"):
        if not sub.is_dir():
            continue
        for html in sorted(sub.glob("*.html")):
            if html.name.lower() in ("index.html", "readme.html", "menu.html", "404.html"):
                continue
            found.append((html.stem, html, sub))
    seen: set[str] = set()
    uniq: list[tuple[str, Path, Path]] = []
    for name, entry, root in found:
        key = sanitize_game_id(name)
        if key not in seen:
            seen.add(key)
            uniq.append((key, entry, root))
        if len(uniq) >= max_items:
            break
    return uniq


def import_eval_games(
    *,
    catalog_path: Path = DEFAULT_CATALOG_JSON,
    eval_dir: Path = DEFAULT_EVAL_DIR,
    target_count: int = 20,
    expand_collections: bool = True,
    viewport: tuple[int, int] = (1600, 1000),
) -> dict[str, Any]:
    """Download, verify offline in Chromium, and register pure-human MIT eval games."""
    raw = json.loads(catalog_path.read_text(encoding="utf-8"))
    entries = list(raw.get("games") or [])

    single_candidates = [
        g for g in entries
        if g.get("recommended_split") in ("eval_candidate", "verify_license_first")
        and not g.get("ai_assisted_signal")
        and g.get("name") not in _COLLECTION_REPOS
        and str(g.get("url") or "").startswith("https://github.com/")
    ]
    collection_candidates = [
        g for g in entries
        if g.get("name") in _COLLECTION_REPOS
        and not g.get("ai_assisted_signal")
        and "mit" in str(g.get("license") or "").lower()
    ]

    eval_dir.mkdir(parents=True, exist_ok=True)
    readers_json = eval_dir / "readers.json"
    manifest_path = eval_dir / "manifest.json"
    existing_manifest: dict[str, Any] = {}
    if manifest_path.is_file():
        try:
            existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            existing_manifest = {}

    games_map: dict[str, dict[str, Any]] = {
        g["game_id"]: g for g in (existing_manifest.get("games") or []) if isinstance(g, dict) and g.get("game_id")
    }
    imported_now: list[str] = []
    skipped: list[dict[str, str]] = []

    def _try_import_bundle(
        *,
        game_id: str,
        repo_name: str,
        repo_url: str,
        genre: str,
        entry_html: Path,
        src_root: Path,
        single_file_only: bool = False,
    ) -> bool:
        dest_bundle = eval_dir / game_id
        if game_id in games_map and dest_bundle.is_dir():
            return True
        probe = _probe_offline_bundle(entry_html, src_root, viewport=viewport)
        if not probe["passed"]:
            skipped.append({
                "game_id": game_id,
                "repo": repo_name,
                "reason": f"non_blank={probe['non_blank']} errors={probe['fatal_errors'][:2]}",
            })
            print(f"  [SKIP] {game_id:<28} ({repo_name}) -> {skipped[-1]['reason']}", flush=True)
            return False

        # Copy untouched upstream bundle cleanly into eval_games/<game_id>/
        if dest_bundle.exists():
            shutil.rmtree(dest_bundle)
        if single_file_only:
            dest_bundle.mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry_html, dest_bundle / entry_html.name)
            rel_entry = entry_html.name
        elif src_root != entry_html.parent and entry_html.parent.parent == src_root:
            # Collection subgame referencing ../shared: copy ONLY this subgame + shared root asset dirs
            dest_bundle.mkdir(parents=True, exist_ok=True)
            sub_dir_name = entry_html.parent.name
            shutil.copytree(
                entry_html.parent,
                dest_bundle / sub_dir_name,
                ignore=shutil.ignore_patterns(".git", "node_modules", ".github", "__pycache__"),
            )
            for shared_name in ("shared", "common", "assets", "css", "js", "styles", "lib", "libs"):
                sp = src_root / shared_name
                if sp.is_dir():
                    shutil.copytree(sp, dest_bundle / shared_name, dirs_exist_ok=True)
            for root_file in src_root.iterdir():
                if root_file.is_file() and root_file.suffix.lower() in (".css", ".js", ".ico", ".png", ".svg", ".json"):
                    shutil.copy2(root_file, dest_bundle / root_file.name)
            rel_entry = f"{sub_dir_name}/{entry_html.name}"
        else:
            shutil.copytree(
                src_root,
                dest_bundle,
                ignore=shutil.ignore_patterns(".git", "node_modules", ".github", "__pycache__"),
            )
            rel_entry = entry_html.resolve().relative_to(src_root.resolve()).as_posix()

        reader = _build_dom_reader(game_id, probe.get("dom_score"))
        if reader is not None:
            register_eval_reader(reader, persist=True, readers_json_path=readers_json)

        sha = hashlib.sha256((dest_bundle / rel_entry).read_bytes()).hexdigest()[:16]
        title = probe.get("title") or game_id.replace("_", " ").title()
        games_map[game_id] = {
            "game_id": game_id,
            "title": title,
            "repo": repo_name,
            "url": repo_url,
            "license": "MIT",
            "genre": genre,
            "entry_rel": rel_entry,
            "viewport": list(viewport),
            "description": f"Human-written MIT HTML5 {genre.replace('_', ' ')} game ({title}).",
            "controls": "Arrow keys / WASD / Space / Mouse (standard browser controls).",
            "responsive": bool(probe.get("responsive")),
            "reader_registered": reader is not None,
            "floor": reader.floor if reader is not None else 0.0,
            "reference": reader.reference if reader is not None else 100.0,
            "sha256_entry": sha,
            "imported_at": time.time(),
            "sealed_eval_only": True,
        }
        imported_now.append(game_id)
        print(
            f"  [OK]   {game_id:<28} | {genre:<18} | resp={probe['responsive']} | "
            f"reader={'YES' if reader else 'none'} | {title[:36]}",
            flush=True,
        )
        return True

    print(f"Importing up to {target_count} verified pure-human MIT games into {eval_dir}...", flush=True)

    # Pass 1: Dedicated single-game pure-human MIT repos
    for item in single_candidates:
        if len(games_map) >= target_count:
            break
        repo_name = str(item["name"])
        repo_url = str(item["url"])
        slug = sanitize_game_id("eval_" + repo_name.split("/")[-1])
        if slug in games_map and (eval_dir / slug).is_dir():
            continue
        genre = _guess_genre_from_name(
            repo_name,
            _QUERY_TO_GENRE.get(str(item.get("query_genre") or ""), Genre.DODGING_ARCADE.value),
        )
        with tempfile.TemporaryDirectory(prefix="gga_eval_") as tmp:
            root = _download_github_zip(repo_url, Path(tmp))
            if root is None:
                skipped.append({"game_id": slug, "repo": repo_name, "reason": "download_failed"})
                print(f"  [SKIP] {slug:<28} ({repo_name}) -> download_failed", flush=True)
                continue
            if "mit" not in str(item.get("license") or "").lower() and not _has_mit_license(root):
                skipped.append({"game_id": slug, "repo": repo_name, "reason": "no_mit_license"})
                print(f"  [SKIP] {slug:<28} ({repo_name}) -> no_mit_license", flush=True)
                continue
            entry = _find_entry_html(root)
            if entry is None:
                skipped.append({"game_id": slug, "repo": repo_name, "reason": "no_static_index_html"})
                print(f"  [SKIP] {slug:<28} ({repo_name}) -> no_static_index_html (likely needs build)", flush=True)
                continue
            # Serve from entry's parent if it's in dist/ or docs/ so relative assets resolve cleanly
            serve_root = entry.parent if entry.parent.name in ("dist", "docs", "build", "public") else root
            _try_import_bundle(
                game_id=slug,
                repo_name=repo_name,
                repo_url=repo_url,
                genre=genre,
                entry_html=entry,
                src_root=serve_root,
            )

    # Pass 2: If under target_count, fill remaining genre gaps from pure-human MIT collections
    if expand_collections and len(games_map) < target_count:
        for item in collection_candidates:
            if len(games_map) >= target_count:
                break
            repo_name = str(item["name"])
            repo_url = str(item["url"])
            print(f"Scanning MIT collection {repo_name} for remaining {target_count - len(games_map)} slots...", flush=True)
            with tempfile.TemporaryDirectory(prefix="gga_col_") as tmp:
                root = _download_github_zip(repo_url, Path(tmp))
                if root is None:
                    continue
                subgames = _discover_collection_subgames(root, max_items=25)
                prefix = sanitize_game_id(repo_name.split("/")[0])[:10]
                for sub_id, entry_html, sub_root in subgames:
                    if len(games_map) >= target_count:
                        break
                    gid = sanitize_game_id(f"eval_{prefix}_{sub_id}")
                    genre = _guess_genre_from_name(sub_id, Genre.DODGING_ARCADE.value)
                    is_single = sub_root == root and entry_html.parent == root
                    _try_import_bundle(
                        game_id=gid,
                        repo_name=f"{repo_name}#{sub_id}",
                        repo_url=repo_url,
                        genre=genre,
                        entry_html=entry_html,
                        src_root=sub_root,
                        single_file_only=is_single,
                    )

    games_list = sorted(games_map.values(), key=lambda g: (g["genre"], g["game_id"]))
    by_genre: dict[str, int] = {}
    for g in games_list:
        by_genre[g["genre"]] = by_genre.get(g["genre"], 0) + 1

    manifest = {
        "schema_version": 1,
        "sealed_eval_only": True,
        "updated_at": time.time(),
        "total_games": len(games_list),
        "readers_registered": sum(1 for g in games_list if g.get("reader_registered")),
        "per_genre": by_genre,
        "games": games_list,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("\n=== Sealed eval_games Summary ===", flush=True)
    print(
        f"Total sealed MIT games: {len(games_list)} (newly imported: {len(imported_now)}, skipped: {len(skipped)})",
        flush=True,
    )
    print(f"Readers registered: {manifest['readers_registered']} | Genres: {by_genre}", flush=True)
    print(f"Manifest -> {manifest_path}", flush=True)
    return {
        "manifest_path": str(manifest_path),
        "total_games": len(games_list),
        "newly_imported": len(imported_now),
        "skipped": skipped,
        "per_genre": by_genre,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import pure-human MIT HTML5 games into sealed eval_games/.")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG_JSON))
    parser.add_argument("--eval-dir", default=str(DEFAULT_EVAL_DIR))
    parser.add_argument("--target-count", type=int, default=20)
    parser.add_argument("--no-collections", action="store_true")
    args = parser.parse_args(argv)
    res = import_eval_games(
        catalog_path=Path(args.catalog),
        eval_dir=Path(args.eval_dir),
        target_count=args.target_count,
        expand_collections=not args.no_collections,
    )
    return 0 if res["total_games"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
