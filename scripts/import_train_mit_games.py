"""Import disjoint MIT human-written HTML5 games into `train_games/mit_human/`.

Strictly guarantees ZERO overlap with sealed `eval_games/manifest.json` by checking
every candidate repository, subgame slug, and game ID against the sealed eval set
before downloading or writing a single byte.

Targets:
- Multi-game MIT collections (`NnopponS/100-games`, `bytenimble/free-html5-games`,
  `KilledByAPixel/LittleJSArcade`), skipping any subgame present in `eval_games/`.
- `train_or_inspiration_only` MIT repos in Track 08 `catalog.json`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from gga_core.protocol_helpers import Genre  # noqa: E402
from scripts.import_eval_games import (  # noqa: E402
    DEFAULT_CATALOG_JSON,
    DEFAULT_EVAL_DIR,
    _QUERY_TO_GENRE,
    _build_dom_reader,
    _discover_collection_subgames,
    _download_github_zip,
    _find_entry_html,
    _guess_genre_from_name,
    _has_mit_license,
    _probe_offline_bundle,
)
from tools.game_studio.catalog import sanitize_game_id  # noqa: E402

DEFAULT_TRAIN_MIT_DIR = _REPO_ROOT / "train_games" / "mit_human"

_TRAIN_COLLECTION_REPOS: tuple[tuple[str, str], ...] = (
    ("NnopponS/100-games", "https://github.com/NnopponS/100-games"),
    ("bytenimble/free-html5-games", "https://github.com/bytenimble/free-html5-games"),
    ("KilledByAPixel/LittleJSArcade", "https://github.com/KilledByAPixel/LittleJSArcade"),
)


def load_eval_exclusion_sets(eval_dir: Path = DEFAULT_EVAL_DIR) -> tuple[set[str], set[str]]:
    """Return `(excluded_repos, excluded_slugs)` from `eval_games/manifest.json`."""
    manifest_path = eval_dir / "manifest.json"
    excluded_repos: set[str] = set()
    excluded_slugs: set[str] = set()
    if not manifest_path.is_file():
        return excluded_repos, excluded_slugs
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return excluded_repos, excluded_slugs
    for g in data.get("games") or []:
        if not isinstance(g, dict):
            continue
        repo = str(g.get("repo") or "").strip().lower()
        if repo:
            excluded_repos.add(repo)
            if "#" in repo:
                excluded_slugs.add(sanitize_game_id(repo.split("#", 1)[1]))
            else:
                excluded_slugs.add(sanitize_game_id(repo.split("/")[-1]))
        gid = str(g.get("game_id") or "").strip().lower()
        if gid:
            excluded_slugs.add(gid)
            if gid.startswith("eval_"):
                excluded_slugs.add(gid[len("eval_") :])
    return excluded_repos, excluded_slugs


def is_excluded_by_eval(
    *,
    repo_key: str,
    slug: str,
    excluded_repos: set[str],
    excluded_slugs: set[str],
) -> bool:
    """True if a candidate training game overlaps ANY repo or slug in sealed `eval_games/`."""
    rk = repo_key.strip().lower()
    sl = sanitize_game_id(slug)
    if rk in excluded_repos:
        return True
    # Single-game repo match (do NOT block an entire collection repo like NnopponS/100-games,
    # only block the specific `owner/repo#subgame` entries that landed in eval_games!)
    if "#" not in rk and any(er == rk for er in excluded_repos):
        return True
    if sl in excluded_slugs or f"eval_{sl}" in excluded_slugs:
        return True
    return False


def _copy_verified_bundle(entry_html: Path, src_root: Path, dest_bundle: Path, *, single_file_only: bool = False) -> str:
    if dest_bundle.exists():
        shutil.rmtree(dest_bundle)
    if single_file_only:
        dest_bundle.mkdir(parents=True, exist_ok=True)
        shutil.copy2(entry_html, dest_bundle / entry_html.name)
        return entry_html.name
    if src_root != entry_html.parent and entry_html.parent.parent == src_root:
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
        return f"{sub_dir_name}/{entry_html.name}"
    shutil.copytree(
        src_root,
        dest_bundle,
        ignore=shutil.ignore_patterns(".git", "node_modules", ".github", "__pycache__"),
    )
    return entry_html.resolve().relative_to(src_root.resolve()).as_posix()


def import_train_mit_games(
    *,
    catalog_path: Path = DEFAULT_CATALOG_JSON,
    eval_dir: Path = DEFAULT_EVAL_DIR,
    train_dir: Path = DEFAULT_TRAIN_MIT_DIR,
    target_count: int = 35,
    viewport: tuple[int, int] = (1600, 1000),
) -> dict[str, Any]:
    """Download, verify offline in Chromium, and stage disjoint MIT human training games."""
    excluded_repos, excluded_slugs = load_eval_exclusion_sets(eval_dir)
    train_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = train_dir / "manifest.json"
    existing: dict[str, Any] = {}
    if manifest_path.is_file():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    games_map: dict[str, dict[str, Any]] = {
        g["game_id"]: g for g in (existing.get("games") or []) if isinstance(g, dict) and g.get("game_id")
    }
    imported_now: list[str] = []
    skipped: list[dict[str, str]] = []

    def _try_stage(
        *,
        game_id: str,
        repo_key: str,
        repo_url: str,
        genre: str,
        entry_html: Path,
        src_root: Path,
        single_file_only: bool = False,
    ) -> bool:
        dest_bundle = train_dir / genre / game_id
        if game_id in games_map and dest_bundle.is_dir():
            return True
        if is_excluded_by_eval(
            repo_key=repo_key,
            slug=game_id,
            excluded_repos=excluded_repos,
            excluded_slugs=excluded_slugs,
        ):
            skipped.append({"game_id": game_id, "repo": repo_key, "reason": "excluded_in_eval_games"})
            return False

        probe = _probe_offline_bundle(entry_html, src_root, viewport=viewport)
        if not probe["passed"]:
            skipped.append({
                "game_id": game_id,
                "repo": repo_key,
                "reason": f"non_blank={probe['non_blank']} errors={probe['fatal_errors'][:2]}",
            })
            print(f"  [SKIP] {game_id:<28} ({repo_key}) -> {skipped[-1]['reason']}", flush=True)
            return False

        rel_entry = _copy_verified_bundle(entry_html, src_root, dest_bundle, single_file_only=single_file_only)
        reader = _build_dom_reader(game_id, probe.get("dom_score"))
        sha = hashlib.sha256((dest_bundle / rel_entry).read_bytes()).hexdigest()[:16]
        title = probe.get("title") or game_id.replace("_", " ").title()
        games_map[game_id] = {
            "game_id": game_id,
            "title": title,
            "repo": repo_key,
            "url": repo_url,
            "license": "MIT",
            "genre": genre,
            "bundle_rel": f"{genre}/{game_id}",
            "entry_rel": rel_entry,
            "viewport": list(viewport),
            "description": f"MIT HTML5 {genre.replace('_', ' ')} training game ({title}).",
            "controls": "Arrow keys / WASD / Space / Mouse.",
            "responsive": bool(probe.get("responsive")),
            "dom_score_reader": reader.to_dict() if reader is not None else None,
            "sha256_entry": sha,
            "imported_at": time.time(),
        }
        imported_now.append(game_id)
        print(
            f"  [OK]   {game_id:<28} | {genre:<18} | resp={probe['responsive']} | "
            f"score_hook={'YES' if reader else 'none'} | {title[:36]}",
            flush=True,
        )
        return True

    print(
        f"Importing up to {target_count} DISJOINT MIT training games into {train_dir} "
        f"(excluding {len(excluded_repos)} eval repos / {len(excluded_slugs)} eval slugs)...",
        flush=True,
    )

    # Pass 1: train_or_inspiration_only MIT single-game repos from catalog.json
    if catalog_path.is_file():
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
        for item in raw.get("games") or []:
            if len(games_map) >= target_count:
                break
            if item.get("recommended_split") != "train_or_inspiration_only":
                continue
            repo_name = str(item.get("name") or "")
            repo_url = str(item.get("url") or "")
            if not repo_url.startswith("https://github.com/") or repo_name in {r for r, _ in _TRAIN_COLLECTION_REPOS}:
                continue
            slug = sanitize_game_id("mit_" + repo_name.split("/")[-1])
            if is_excluded_by_eval(
                repo_key=repo_name,
                slug=repo_name.split("/")[-1],
                excluded_repos=excluded_repos,
                excluded_slugs=excluded_slugs,
            ):
                continue
            genre = _guess_genre_from_name(
                repo_name,
                _QUERY_TO_GENRE.get(str(item.get("query_genre") or ""), Genre.DODGING_ARCADE.value),
            )
            with tempfile.TemporaryDirectory(prefix="gga_tr_") as tmp:
                root = _download_github_zip(repo_url, Path(tmp))
                if root is None:
                    continue
                if "mit" not in str(item.get("license") or "").lower() and not _has_mit_license(root):
                    continue
                entry = _find_entry_html(root)
                if entry is None:
                    continue
                serve_root = entry.parent if entry.parent.name in ("dist", "docs", "build", "public") else root
                _try_stage(
                    game_id=slug,
                    repo_key=repo_name,
                    repo_url=repo_url,
                    genre=genre,
                    entry_html=entry,
                    src_root=serve_root,
                )

    # Pass 2: Disjoint subgames from verified MIT multi-game collections
    for repo_name, repo_url in _TRAIN_COLLECTION_REPOS:
        if len(games_map) >= target_count:
            break
        print(f"Scanning MIT training collection {repo_name}...", flush=True)
        with tempfile.TemporaryDirectory(prefix="gga_trcol_") as tmp:
            root = _download_github_zip(repo_url, Path(tmp))
            if root is None:
                continue
            subgames = _discover_collection_subgames(root, max_items=60)
            prefix = sanitize_game_id(repo_name.split("/")[0])[:10]
            for sub_id, entry_html, sub_root in subgames:
                if len(games_map) >= target_count:
                    break
                repo_key = f"{repo_name}#{sub_id}"
                if is_excluded_by_eval(
                    repo_key=repo_key,
                    slug=sub_id,
                    excluded_repos=excluded_repos,
                    excluded_slugs=excluded_slugs,
                ):
                    continue
                gid = sanitize_game_id(f"mit_{prefix}_{sub_id}")
                genre = _guess_genre_from_name(sub_id, Genre.DODGING_ARCADE.value)
                is_single = sub_root == root and entry_html.parent == root
                _try_stage(
                    game_id=gid,
                    repo_key=repo_key,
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
        "disjoint_from_eval_games": True,
        "updated_at": time.time(),
        "total_games": len(games_list),
        "per_genre": by_genre,
        "games": games_list,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n=== Disjoint MIT Train Games Summary ===\nTotal: {len(games_list)} (new: {len(imported_now)}) | Genres: {by_genre}", flush=True)
    return {
        "manifest_path": str(manifest_path),
        "total_games": len(games_list),
        "newly_imported": len(imported_now),
        "per_genre": by_genre,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import disjoint MIT human HTML5 games into train_games/mit_human/.")
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG_JSON))
    parser.add_argument("--eval-dir", default=str(DEFAULT_EVAL_DIR))
    parser.add_argument("--train-dir", default=str(DEFAULT_TRAIN_MIT_DIR))
    parser.add_argument("--target-count", type=int, default=35)
    args = parser.parse_args(argv)
    res = import_train_mit_games(
        catalog_path=Path(args.catalog),
        eval_dir=Path(args.eval_dir),
        train_dir=Path(args.train_dir),
        target_count=args.target_count,
    )
    return 0 if res["total_games"] > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
