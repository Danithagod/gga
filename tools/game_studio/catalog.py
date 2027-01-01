"""Candidate workspace catalog, provenance tracker, revision diffs & manifest export."""

from __future__ import annotations

import difflib
import hashlib
import io
import json
import os
import re
import shutil
import threading
import time
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

from eval_games.readers import DomEvalReader, register_eval_reader
from gga_core.official import OFFICIAL_GGA_ROOT, load_games as load_official_games
from gga_core.protocol_helpers import Genre
from tools.game_studio.starter_games import STARTER_GAMES

PERMISSIVE_EVAL_LICENSES: frozenset[str] = frozenset(
    {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC0-1.0", "Unlicense"}
)
_SAFE_ID_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_PRIVILEGED_BRIEF_TOKEN_RE = re.compile(
    r"__train_state__|player_xy|goal_xy|delta_score|studio_context|hidden rl hook",
    re.IGNORECASE,
)
_BUNDLE_SKIP_PARTS = frozenset({".git", "__pycache__", "node_modules", ".DS_Store"})
_MAX_BUNDLE_FILES = 2000
_MAX_BUNDLE_BYTES = 64 * 1024 * 1024  # 64 MB safety cap


def sanitize_public_brief_text(text: str) -> str:
    """Strip any sentences mentioning hidden RL hooks from public game descriptions/controls."""
    raw = (text or "").strip()
    if not raw or not _PRIVILEGED_BRIEF_TOKEN_RE.search(raw):
        return raw
    parts = re.split(r"(?<=[.!?])\s+", raw)
    kept = [p.strip() for p in parts if p.strip() and not _PRIVILEGED_BRIEF_TOKEN_RE.search(p)]
    return " ".join(kept).strip()


def sanitize_game_id(raw: str) -> str:
    cleaned = _SAFE_ID_RE.sub("_", raw.strip().lower()).strip("_")
    return cleaned or f"game_{int(time.time())}"


def _atomic_write_text(path: Path, text: str) -> None:
    """Crash-safe atomic write via sibling temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class GameEntry:
    """Tracked candidate or read-only official reference game in GGA Game Studio."""

    game_id: str
    title: str
    genre: str
    source: str  # "starter" | "deepseek_factory" | "mock" | "hf_dataset" | "human_repo" | "official_sample"
    license: str = "MIT"
    status: str = "pending"  # "pending" | "qa_pass" | "qa_fail" | "train" | "eval" | "rejected" | "official"
    viewport: list[int] = field(default_factory=lambda: [1600, 1000])
    full_viewport: bool = False
    description: str = ""
    controls: str = ""
    was_llm_modified: bool = False
    read_only: bool = False
    current_revision: int = 0
    revisions: list[dict[str, Any]] = field(default_factory=list)
    official_entry: str | None = None
    is_bundle: bool = False
    entry_relpath: str = "index.html"
    asset_count: int = 1
    source_url: str = ""
    scoring: dict[str, Any] | None = None
    eval_reader: dict[str, Any] | None = None
    qa_summary: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    @property
    def eval_eligible(self) -> bool:
        if self.read_only or self.was_llm_modified:
            return False
        if self.source in ("deepseek_factory", "mock", "official_sample", "starter"):
            return False
        return self.license in PERMISSIVE_EVAL_LICENSES

    @property
    def eval_lock_reason(self) -> str | None:
        if self.read_only or self.source == "official_sample":
            return "Official Kaggle sample (read-only)"
        if self.was_llm_modified:
            return "Locked: LLM-Modified"
        if self.source in ("deepseek_factory", "mock", "starter"):
            return "Locked: Synthetic / Starter"
        if self.license not in PERMISSIVE_EVAL_LICENSES:
            return f"Locked: License '{self.license}'"
        return None

    @property
    def qa_profile(self) -> str:
        """Select `'eval'` QA profile for untouched human MIT games, else `'train'`."""
        if self.read_only or self.status == "eval":
            return "eval"
        if self.source == "human_repo" and not self.was_llm_modified:
            return "eval"
        return "train"

    def to_public_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["eval_eligible"] = self.eval_eligible
        d["eval_lock_reason"] = self.eval_lock_reason
        d["qa_profile"] = self.qa_profile
        return d

    def to_summary_dict(self) -> dict[str, Any]:
        """Lightweight list-row payload for `/api/catalog` (O(1) size at 500+ games)."""
        return {
            "game_id": self.game_id,
            "title": self.title,
            "genre": self.genre,
            "source": self.source,
            "license": self.license,
            "status": self.status,
            "viewport": list(self.viewport),
            "full_viewport": self.full_viewport,
            "was_llm_modified": self.was_llm_modified,
            "read_only": self.read_only,
            "current_revision": self.current_revision,
            "revision_count": len(self.revisions),
            "is_bundle": self.is_bundle,
            "asset_count": self.asset_count,
            "eval_eligible": self.eval_eligible,
            "eval_lock_reason": self.eval_lock_reason,
            "qa_profile": self.qa_profile,
            "qa_passed": self.qa_summary.get("passed") if isinstance(self.qa_summary, dict) else None,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> GameEntry:
        known = {k: v for k, v in raw.items() if k in cls.__dataclass_fields__}
        return cls(**known)


class StudioCatalog:
    """Persistent file-backed manager for staged games, revisions, chat logs & manifests."""

    def __init__(
        self,
        *,
        workspace_dir: str | Path = "studio_workspace",
        train_games_dir: str | Path = "train_games",
        eval_games_dir: str | Path = "eval_games",
        seed_starters_if_empty: bool = True,
        include_official_samples: bool = True,
    ) -> None:
        self.workspace_dir = Path(workspace_dir)
        self.candidates_dir = self.workspace_dir / "candidates"
        self.candidates_dir.mkdir(parents=True, exist_ok=True)
        self.train_games_dir = Path(train_games_dir)
        self.eval_games_dir = Path(eval_games_dir)
        self.include_official_samples = include_official_samples
        self._lock = threading.RLock()
        self._entries_cache: dict[str, GameEntry] = {}
        self._official_cache: dict[str, GameEntry] | None = None
        self._cache_loaded = False
        self._candidates_dir_mtime_ns: int = -1
        # Called with a game_id whenever its picture changes: new, edited, rolled back or resized.
        self.on_visual_change: Callable[[str], None] | None = None

        if seed_starters_if_empty and not any(self.candidates_dir.iterdir()):
            self.seed_starter_games()
        self._ensure_cache_loaded()

    def _ensure_cache_loaded(self) -> None:
        with self._lock:
            try:
                cur_mtime = self.candidates_dir.stat().st_mtime_ns
            except OSError:
                cur_mtime = -1
            if self._cache_loaded and cur_mtime == self._candidates_dir_mtime_ns:
                return
            loaded: dict[str, GameEntry] = {}
            for child in sorted(self.candidates_dir.iterdir()):
                mpath = child / "meta.json"
                if mpath.is_file():
                    try:
                        entry = GameEntry.from_dict(json.loads(mpath.read_text(encoding="utf-8")))
                        loaded[entry.game_id] = entry
                    except Exception:
                        continue
            self._entries_cache = loaded
            self._candidates_dir_mtime_ns = cur_mtime
            self._cache_loaded = True

    def invalidate_cache(self) -> None:
        with self._lock:
            self._cache_loaded = False
            self._candidates_dir_mtime_ns = -1
            self._entries_cache.clear()
            self._official_cache = None

    def _game_dir(self, game_id: str) -> Path:
        return self.candidates_dir / game_id

    def _meta_path(self, game_id: str) -> Path:
        return self._game_dir(game_id) / "meta.json"

    def _revisions_dir(self, game_id: str) -> Path:
        return self._game_dir(game_id) / "revisions"

    def _chat_path(self, game_id: str) -> Path:
        return self._game_dir(game_id) / "chat_history.json"

    def _qa_path(self, game_id: str) -> Path:
        return self._game_dir(game_id) / "qa_report.json"

    def probes_dir(self, game_id: str) -> Path:
        d = self._game_dir(game_id) / "probes"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def bundle_dir(self, game_id: str) -> Path:
        return self._game_dir(game_id) / "bundle"

    def readers_json_path(self) -> Path:
        return self.eval_games_dir / "readers.json"

    def entry_file_path(self, game_id: str) -> tuple[Path, Path]:
        """Return `(entry_html_path, serve_root_dir)` for single-file OR multi-file bundle games."""
        entry = self.get_entry(game_id)
        if entry.official_entry:
            root = (OFFICIAL_GGA_ROOT / "assets").resolve()
            return (root / entry.official_entry).resolve(), root
        if entry.is_bundle:
            bdir = self.bundle_dir(game_id).resolve()
            target = (bdir / entry.entry_relpath).resolve()
            if target.is_file():
                return target, bdir
        rev_file = (self._revisions_dir(game_id) / f"v{entry.current_revision}.html").resolve()
        return rev_file, rev_file.parent

    def _assert_new_id(self, game_id: str) -> None:
        """Creating over an existing game would destroy its versions, so refuse."""
        if self._meta_path(game_id).exists():
            raise ValueError(f"A game with the ID '{game_id}' already exists. Choose another ID.")

    def _write_bundle_entry(self, entry: GameEntry) -> None:
        """Put the current version of a bundle's page next to its assets.

        The preview, the checks and the export all read the bundle folder, so an edited
        page keeps its images and scripts. Every version stays in `revisions/`.
        """
        if entry.is_bundle and self.bundle_dir(entry.game_id).is_dir():
            page = self.bundle_dir(entry.game_id) / entry.entry_relpath
            _atomic_write_text(page, self.read_html(entry.game_id, entry.current_revision))

    def _changed(self, entry: GameEntry, *, was: str, visual: bool = True) -> None:
        """Keep the exported copy and the frames in step with a changed game."""
        if was in ("train", "eval"):
            self.export_manifests()
        if visual and self.on_visual_change is not None:
            self.on_visual_change(entry.game_id)

    def _official_entries(self) -> dict[str, GameEntry]:
        if not self.include_official_samples:
            return {}
        with self._lock:
            if self._official_cache is not None:
                return self._official_cache
            out: dict[str, GameEntry] = {}
            try:
                specs = load_official_games()
            except Exception:
                self._official_cache = {}
                return {}
            for gid, spec in specs.items():
                key = f"official_{gid}"
                out[key] = GameEntry(
                    game_id=key,
                    title=f"{spec.title} (Official Sample)",
                    genre=spec.genre.lower(),
                    source="official_sample",
                    license="Official Kaggle Dataset",
                    status="official",
                    viewport=[spec.viewport[0], spec.viewport[1]],
                    full_viewport=spec.full_viewport,
                    description=spec.description,
                    controls=spec.controls,
                    was_llm_modified=False,
                    read_only=True,
                    current_revision=0,
                    revisions=[],
                    official_entry=spec.entry,
                )
            self._official_cache = out
            return out

    def seed_starter_games(self) -> list[GameEntry]:
        created: list[GameEntry] = []
        for tmpl in STARTER_GAMES:
            if self._meta_path(tmpl.game_id).exists():
                continue
            created.append(
                self.create_game(
                    game_id=tmpl.game_id,
                    title=tmpl.title,
                    genre=tmpl.genre.value,
                    html=tmpl.html,
                    source="starter",
                    license_name="MIT",
                    viewport=tmpl.viewport,
                    description=tmpl.description,
                    controls=tmpl.controls,
                    was_llm_modified=False,
                    note="Built-in studio starter",
                )
            )
        return created

    def create_game(
        self,
        *,
        game_id: str,
        title: str,
        genre: str,
        html: str,
        source: str = "deepseek_factory",
        license_name: str = "MIT",
        viewport: tuple[int, int] = (1600, 1000),
        full_viewport: bool = False,
        description: str = "",
        controls: str = "",
        was_llm_modified: bool = False,
        note: str = "Initial import",
    ) -> GameEntry:
        gid = sanitize_game_id(game_id)
        if gid.startswith("official_"):
            raise ValueError("Game IDs starting with 'official_' are reserved.")
        self._assert_new_id(gid)
        rdir = self._revisions_dir(gid)
        rdir.mkdir(parents=True, exist_ok=True)

        rev_file = rdir / "v0.html"
        rev_file.write_text(html, encoding="utf-8")
        digest = hashlib.sha256(html.encode("utf-8")).hexdigest()[:16]
        now = time.time()
        entry = GameEntry(
            game_id=gid,
            title=title or gid,
            genre=genre,
            source=source,
            license=license_name,
            status="pending",
            viewport=[int(viewport[0]), int(viewport[1])],
            full_viewport=bool(full_viewport),
            description=sanitize_public_brief_text(description),
            controls=sanitize_public_brief_text(controls),
            was_llm_modified=bool(was_llm_modified or source == "deepseek_factory"),
            read_only=False,
            current_revision=0,
            revisions=[
                {
                    "version": 0,
                    "filename": "v0.html",
                    "sha256": digest,
                    "note": note,
                    "author": source,
                    "created_at": now,
                }
            ],
            created_at=now,
            updated_at=now,
        )
        self._save_meta(entry)
        self._changed(entry, was="pending")
        return entry

    def _detect_bundle_entry(self, bundle_root: Path, requested: str | None = None) -> str:
        if requested:
            norm = requested.replace("\\", "/").lstrip("/")
            cand = (bundle_root / norm).resolve()
            if str(cand).startswith(str(bundle_root.resolve())) and cand.is_file():
                return norm
            raise ValueError(f"Requested entry_relpath '{requested}' not found inside bundle.")
        for preferred in ("index.html", "dist/index.html", "build/index.html", "src/index.html", "web/index.html"):
            if (bundle_root / preferred).is_file():
                return preferred
        html_files = sorted(
            (p.relative_to(bundle_root).as_posix() for p in bundle_root.rglob("*.html") if p.is_file()),
            key=lambda rel: (rel.count("/"), len(rel), rel),
        )
        if not html_files:
            raise ValueError("Bundle contains no .html entry file.")
        return html_files[0]

    def import_bundle(
        self,
        *,
        game_id: str,
        title: str = "",
        genre: str = "dodging_arcade",
        source_dir: str | Path | None = None,
        zip_bytes: bytes | None = None,
        entry_relpath: str | None = None,
        source: str = "human_repo",
        license_name: str = "MIT",
        viewport: tuple[int, int] = (1600, 1000),
        full_viewport: bool = False,
        description: str = "",
        controls: str = "",
        source_url: str = "",
        scoring: dict[str, Any] | None = None,
        eval_reader_selector: str | None = None,
        eval_reader_js: str | None = None,
        game_over_selector: str | None = None,
        note: str = "Imported multi-file HTML5 bundle",
    ) -> GameEntry:
        """Import a multi-file directory or .zip bundle verbatim (eval-eligible if human MIT)."""
        if (source_dir is None) == (zip_bytes is None):
            raise ValueError("Provide exactly one of `source_dir` or `zip_bytes`.")
        gid = sanitize_game_id(game_id)
        if gid.startswith("official_"):
            raise ValueError("Game IDs starting with 'official_' are reserved.")
        self._assert_new_id(gid)

        bdir = self.bundle_dir(gid)
        if bdir.exists():
            shutil.rmtree(bdir)
        bdir.mkdir(parents=True, exist_ok=True)
        bdir_resolved = bdir.resolve()

        total_files = 0
        total_bytes = 0

        if source_dir is not None:
            src_root = Path(source_dir).resolve()
            if not src_root.is_dir():
                raise ValueError(f"Bundle directory does not exist: {source_dir}")
            for src_file in sorted(src_root.rglob("*")):
                if src_file.is_dir():
                    continue
                if src_file.is_symlink():
                    resolved_target = src_file.resolve()
                    if not str(resolved_target).startswith(str(src_root)):
                        raise ValueError(f"Refusing symlink escaping bundle root: {src_file}")
                rel = src_file.relative_to(src_root)
                if any(part in _BUNDLE_SKIP_PARTS for part in rel.parts):
                    continue
                total_files += 1
                size = src_file.stat().st_size
                total_bytes += size
                if total_files > _MAX_BUNDLE_FILES or total_bytes > _MAX_BUNDLE_BYTES:
                    shutil.rmtree(bdir, ignore_errors=True)
                    raise ValueError(
                        f"Bundle exceeds safety limits ({_MAX_BUNDLE_FILES} files / {_MAX_BUNDLE_BYTES // (1024*1024)} MB)."
                    )
                dest = (bdir_resolved / rel).resolve()
                if not str(dest).startswith(str(bdir_resolved)):
                    shutil.rmtree(bdir, ignore_errors=True)
                    raise ValueError(f"Unsafe bundle path: {rel}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest)
        else:
            assert zip_bytes is not None
            try:
                zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
            except zipfile.BadZipFile as exc:
                shutil.rmtree(bdir, ignore_errors=True)
                raise ValueError("Uploaded archive is not a valid .zip file.") from exc
            with zf:
                infos = [i for i in zf.infolist() if not i.is_dir()]
                # Validate EVERY original zip member path BEFORE any top-folder unwrapping
                for info in infos:
                    orig_parts = Path(info.filename).parts
                    if (
                        not orig_parts
                        or Path(info.filename).is_absolute()
                        or any(p in ("..", "/", "\\", "") or ":" in p for p in orig_parts)
                    ):
                        shutil.rmtree(bdir, ignore_errors=True)
                        raise ValueError(f"Unsafe path inside zip: {info.filename!r}")
                # Unwrap a single safe common top-level folder inside zip if present
                top_parts = {Path(i.filename).parts[0] for i in infos if Path(i.filename).parts}
                strip_top = (
                    len(top_parts) == 1
                    and next(iter(top_parts)) not in (".", "..", "/", "\\")
                    and all(len(Path(i.filename).parts) > 1 for i in infos)
                )
                for info in infos:
                    raw_parts = Path(info.filename).parts
                    if strip_top:
                        raw_parts = raw_parts[1:]
                    if not raw_parts or any(p in ("..", "") or ":" in p for p in raw_parts):
                        shutil.rmtree(bdir, ignore_errors=True)
                        raise ValueError(f"Unsafe path inside zip: {info.filename!r}")
                    if any(part in _BUNDLE_SKIP_PARTS for part in raw_parts):
                        continue
                    total_files += 1
                    total_bytes += info.file_size
                    if total_files > _MAX_BUNDLE_FILES or total_bytes > _MAX_BUNDLE_BYTES:
                        shutil.rmtree(bdir, ignore_errors=True)
                        raise ValueError(
                            f"Zip bundle exceeds safety limits ({_MAX_BUNDLE_FILES} files / {_MAX_BUNDLE_BYTES // (1024*1024)} MB)."
                        )
                    dest = (bdir_resolved / Path(*raw_parts)).resolve()
                    if not str(dest).startswith(str(bdir_resolved)):
                        shutil.rmtree(bdir, ignore_errors=True)
                        raise ValueError(f"Zip path escape blocked: {info.filename!r}")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(zf.read(info))

        detected_entry = self._detect_bundle_entry(bdir_resolved, entry_relpath)
        entry_html_path = bdir_resolved / detected_entry
        entry_html_text = entry_html_path.read_text(encoding="utf-8", errors="replace")

        rdir = self._revisions_dir(gid)
        rdir.mkdir(parents=True, exist_ok=True)
        (rdir / "v0.html").write_text(entry_html_text, encoding="utf-8")
        digest = hashlib.sha256(entry_html_text.encode("utf-8")).hexdigest()[:16]

        reader_meta: dict[str, Any] | None = None
        direction = str((scoring or {}).get("direction") or "maximize")
        ref_val = (scoring or {}).get("reference")
        floor_val = (scoring or {}).get("floor")
        if eval_reader_selector:
            dom_reader = DomEvalReader.from_css_selector(
                gid,
                eval_reader_selector,
                game_over_selector=game_over_selector,
                direction=direction,
                floor=float(floor_val) if floor_val is not None else None,
                reference=float(ref_val) if ref_val is not None else None,
            )
            register_eval_reader(dom_reader, persist=True, readers_json_path=self.readers_json_path())
            reader_meta = dom_reader.to_dict()
        elif eval_reader_js:
            dom_reader = DomEvalReader.from_global_expr(
                gid,
                eval_reader_js,
                direction=direction,
                floor=float(floor_val) if floor_val is not None else None,
                reference=float(ref_val) if ref_val is not None else None,
            )
            register_eval_reader(dom_reader, persist=True, readers_json_path=self.readers_json_path())
            reader_meta = dom_reader.to_dict()

        now = time.time()
        entry = GameEntry(
            game_id=gid,
            title=title or gid.replace("_", " ").title(),
            genre=genre,
            source=source,
            license=license_name,
            status="pending",
            viewport=[int(viewport[0]), int(viewport[1])],
            full_viewport=bool(full_viewport),
            description=description,
            controls=controls,
            was_llm_modified=False,
            read_only=False,
            current_revision=0,
            revisions=[
                {
                    "version": 0,
                    "filename": "v0.html",
                    "sha256": digest,
                    "note": f"{note} ({total_files} file(s), entry={detected_entry})",
                    "author": source,
                    "created_at": now,
                }
            ],
            is_bundle=True,
            entry_relpath=detected_entry,
            asset_count=total_files,
            source_url=source_url,
            scoring=dict(scoring) if scoring else None,
            eval_reader=reader_meta,
            created_at=now,
            updated_at=now,
        )
        self._save_meta(entry)
        self._changed(entry, was="pending")
        return entry

    def _save_meta(self, entry: GameEntry) -> None:
        with self._lock:
            entry.updated_at = time.time()
            path = self._meta_path(entry.game_id)
            _atomic_write_text(path, json.dumps(asdict(entry), indent=2))
            self._entries_cache[entry.game_id] = GameEntry.from_dict(asdict(entry))

    def get_entry(self, game_id: str) -> GameEntry:
        official = self._official_entries()
        if game_id in official:
            return GameEntry.from_dict(asdict(official[game_id]))
        self._ensure_cache_loaded()
        with self._lock:
            cached = self._entries_cache.get(game_id)
            if cached is not None:
                return GameEntry.from_dict(asdict(cached))
            mpath = self._meta_path(game_id)
            if not mpath.is_file():
                raise KeyError(f"Unknown game_id '{game_id}'.")
            loaded = GameEntry.from_dict(json.loads(mpath.read_text(encoding="utf-8")))
            self._entries_cache[game_id] = loaded
            return GameEntry.from_dict(asdict(loaded))

    def list_entries(self) -> list[GameEntry]:
        self._ensure_cache_loaded()
        with self._lock:
            items = [
                GameEntry.from_dict(asdict(self._entries_cache[gid]))
                for gid in sorted(self._entries_cache.keys())
            ]
        items.extend(
            GameEntry.from_dict(asdict(e)) for e in self._official_entries().values()
        )
        return items

    def read_html(self, game_id: str, version: int | None = None) -> str:
        entry = self.get_entry(game_id)
        if entry.official_entry:
            target = OFFICIAL_GGA_ROOT / "assets" / entry.official_entry
            return target.read_text(encoding="utf-8", errors="replace")
        ver = entry.current_revision if version is None else version
        path = self._revisions_dir(game_id) / f"v{ver}.html"
        if not path.is_file():
            raise FileNotFoundError(f"Revision v{ver} not found for '{game_id}'.")
        return path.read_text(encoding="utf-8")

    def add_revision(
        self,
        game_id: str,
        new_html: str,
        *,
        note: str,
        author: str = "coding_agent",
        mark_llm_modified: bool = True,
    ) -> GameEntry:
        entry = self.get_entry(game_id)
        if entry.read_only:
            raise ValueError(f"Game '{game_id}' is read-only and cannot be edited.")
        next_ver = max((r["version"] for r in entry.revisions), default=-1) + 1
        rdir = self._revisions_dir(game_id)
        rdir.mkdir(parents=True, exist_ok=True)
        fname = f"v{next_ver}.html"
        (rdir / fname).write_text(new_html, encoding="utf-8")
        digest = hashlib.sha256(new_html.encode("utf-8")).hexdigest()[:16]
        entry.revisions.append(
            {
                "version": next_ver,
                "filename": fname,
                "sha256": digest,
                "note": note,
                "author": author,
                "created_at": time.time(),
            }
        )
        was = entry.status
        entry.current_revision = next_ver
        if mark_llm_modified:
            entry.was_llm_modified = True
            if entry.status == "eval":
                entry.status = "pending"
        self._save_meta(entry)
        self._write_bundle_entry(entry)
        self._changed(entry, was=was)
        return entry

    def rollback_revision(self, game_id: str, version: int) -> GameEntry:
        entry = self.get_entry(game_id)
        if entry.read_only:
            raise ValueError(f"Game '{game_id}' is read-only.")
        valid = {r["version"] for r in entry.revisions}
        if version not in valid:
            raise ValueError(f"Revision v{version} does not exist for '{game_id}'.")
        entry.current_revision = version
        self._save_meta(entry)
        self._write_bundle_entry(entry)
        self._changed(entry, was=entry.status)
        return entry

    def unified_diff(
        self,
        game_id: str,
        from_ver: int | None = None,
        to_ver: int | None = None,
    ) -> str:
        entry = self.get_entry(game_id)
        if entry.read_only or len(entry.revisions) < 2:
            return ""
        v_to = entry.current_revision if to_ver is None else to_ver
        v_from = max(0, v_to - 1) if from_ver is None else from_ver
        if v_from == v_to:
            return ""
        a = self.read_html(game_id, v_from).splitlines(keepends=True)
        b = self.read_html(game_id, v_to).splitlines(keepends=True)
        return "".join(
            difflib.unified_diff(
                a,
                b,
                fromfile=f"{game_id}/v{v_from}.html",
                tofile=f"{game_id}/v{v_to}.html",
                n=3,
            )
        )

    def update_brief(
        self,
        game_id: str,
        *,
        description: str | None = None,
        controls: str | None = None,
        genre: str | None = None,
        viewport: list[int] | tuple[int, int] | None = None,
        full_viewport: bool | None = None,
        title: str | None = None,
    ) -> GameEntry:
        entry = self.get_entry(game_id)
        if entry.read_only:
            raise ValueError(f"Game '{game_id}' is read-only.")
        look = (list(entry.viewport), entry.full_viewport)
        if description is not None:
            entry.description = sanitize_public_brief_text(description)
        if controls is not None:
            entry.controls = sanitize_public_brief_text(controls)
        if genre is not None:
            entry.genre = genre
        if viewport is not None and len(viewport) == 2:
            entry.viewport = [max(160, int(viewport[0])), max(160, int(viewport[1]))]
        if full_viewport is not None:
            entry.full_viewport = bool(full_viewport)
        if title is not None:
            entry.title = title
        self._save_meta(entry)
        self._changed(entry, was=entry.status, visual=look != (list(entry.viewport), entry.full_viewport))
        return entry

    def read_chat_history(self, game_id: str) -> list[dict[str, Any]]:
        path = self._chat_path(game_id)
        if not path.is_file():
            return []
        return json.loads(path.read_text(encoding="utf-8"))

    def append_chat_message(self, game_id: str, role: str, content: str, meta: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        with self._lock:
            history = self.read_chat_history(game_id)
            history.append(
                {
                    "role": role,
                    "content": content,
                    "meta": meta or {},
                    "timestamp": time.time(),
                }
            )
            # Cap stored chat history per game to keep memory & JSON size bounded
            if len(history) > 200:
                history = history[-200:]
            _atomic_write_text(self._chat_path(game_id), json.dumps(history, indent=2))
            return history

    def save_qa_report(self, game_id: str, report: dict[str, Any]) -> GameEntry:
        with self._lock:
            entry = self.get_entry(game_id)
            if not entry.read_only:
                _atomic_write_text(self._qa_path(game_id), json.dumps(report, indent=2))
                entry.qa_summary = report
                if entry.status in ("pending", "qa_pass", "qa_fail"):
                    entry.status = "qa_pass" if report.get("passed") else "qa_fail"
                self._save_meta(entry)
            return entry

    def read_qa_report(self, game_id: str) -> dict[str, Any]:
        path = self._qa_path(game_id)
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
        return {}

    def _official_html_hashes(self) -> set[str]:
        hashes: set[str] = set()
        for entry in self._official_entries().values():
            if entry.official_entry:
                p = OFFICIAL_GGA_ROOT / "assets" / entry.official_entry
                if p.is_file():
                    try:
                        hashes.add(_file_sha256(p))
                    except OSError:
                        pass
        return hashes

    def _current_html_hash(self, entry: GameEntry) -> str | None:
        if entry.read_only:
            return None
        p = self._revisions_dir(entry.game_id) / f"v{entry.current_revision}.html"
        return _file_sha256(p) if p.is_file() else None

    def _assert_no_cross_split_duplicate(self, entry: GameEntry, target_split: str) -> None:
        """Prevent identical HTML from existing in both train_games/ and eval_games/ (or official samples)."""
        digest = self._current_html_hash(entry)
        if not digest:
            return
        if target_split == "train" and digest in self._official_html_hashes():
            raise ValueError(
                f"Refusing to approve '{entry.game_id}' into train_games/: HTML matches an official Kaggle sample game!"
            )
        opposite = "eval" if target_split == "train" else "train"
        for other in self.list_entries():
            if other.game_id == entry.game_id or other.read_only or other.status != opposite:
                continue
            if self._current_html_hash(other) == digest:
                raise ValueError(
                    f"Cross-split leakage blocked: '{entry.game_id}' has identical HTML to "
                    f"'{other.game_id}' in {opposite}_games/."
                )

    def delete_game(self, game_id: str) -> dict[str, Any]:
        """Permanently delete a non-official staged candidate and prune exported manifests."""
        with self._lock:
            entry = self.get_entry(game_id)
            if entry.read_only:
                raise ValueError(f"Official sample game '{game_id}' is read-only and cannot be deleted.")
            self._entries_cache.pop(game_id, None)
            gdir = self._game_dir(game_id)
            if gdir.exists():
                shutil.rmtree(gdir, ignore_errors=True)
            export_info = self.export_manifests()
            return {"deleted": game_id, **export_info}

    def triage(self, game_id: str, decision: str) -> GameEntry:
        """Approve into train_games/ or eval_games/, reject, reset to pending, or restage.

        `restage` takes a game back out of train/eval/rejected with the status its last
        check earned, so undoing a decision does not lose a pass or a fail.
        """
        entry = self.get_entry(game_id)
        if entry.read_only:
            raise ValueError(f"Official sample game '{game_id}' is read-only and cannot be triaged.")
        if decision == "approve_eval":
            if not entry.eval_eligible:
                raise ValueError(
                    f"Refusing to approve '{game_id}' into eval_games/: {entry.eval_lock_reason}"
                )
            self._assert_no_cross_split_duplicate(entry, "eval")
            entry.status = "eval"
            self._save_meta(entry)
            self.export_manifests()
            return entry
        if decision == "approve_train":
            self._assert_no_cross_split_duplicate(entry, "train")
            entry.status = "train"
            self._save_meta(entry)
            self.export_manifests()
            return entry
        if decision == "reject":
            entry.status = "rejected"
            self._save_meta(entry)
            self.export_manifests()
            return entry
        if decision in ("pending", "restage"):
            passed = entry.qa_summary.get("passed") if decision == "restage" else None
            entry.status = "pending" if passed is None else ("qa_pass" if passed else "qa_fail")
            self._save_meta(entry)
            self.export_manifests()
            return entry
        raise ValueError(f"Unknown triage decision: {decision!r}")

    def export_manifests(self) -> dict[str, int]:
        """Incrementally materialize approved HTML files & prune stale/rejected exports."""
        with self._lock:
            entries = [e for e in self.list_entries() if not e.read_only]
            train_items: list[dict[str, Any]] = []
            eval_items: list[dict[str, Any]] = []
            desired_train_files: set[Path] = set()
            desired_eval_files: set[Path] = set()
            desired_train_dirs: set[Path] = set()
            desired_eval_dirs: set[Path] = set()

            def _sync_html(src: Path, dst: Path) -> None:
                dst.parent.mkdir(parents=True, exist_ok=True)
                if dst.is_file() and _file_sha256(src) == _file_sha256(dst):
                    return
                shutil.copyfile(src, dst)

            def _sync_bundle(src_dir: Path, dst_dir: Path) -> set[Path]:
                synced: set[Path] = set()
                dst_dir.mkdir(parents=True, exist_ok=True)
                for src_f in src_dir.rglob("*"):
                    if src_f.is_dir():
                        continue
                    rel = src_f.relative_to(src_dir)
                    dst_f = (dst_dir / rel).resolve()
                    dst_f.parent.mkdir(parents=True, exist_ok=True)
                    if not (dst_f.is_file() and _file_sha256(src_f) == _file_sha256(dst_f)):
                        shutil.copy2(src_f, dst_f)
                    synced.add(dst_f)
                return synced

            # Check if eval_games/ is sealed by external human MIT importer (`sealed_eval_only: true`).
            eval_manifest_path = self.eval_games_dir / "manifest.json"
            eval_dir_is_sealed = False
            if eval_manifest_path.is_file():
                try:
                    raw_em = json.loads(eval_manifest_path.read_text(encoding="utf-8"))
                    if raw_em.get("sealed_eval_only") is True:
                        eval_dir_is_sealed = True
                except Exception:
                    pass
            if not eval_dir_is_sealed and self.eval_games_dir.is_dir():
                if any(p.is_dir() and p.name.startswith("eval_") for p in self.eval_games_dir.iterdir()):
                    eval_dir_is_sealed = True

            for entry in entries:
                if entry.status not in ("train", "eval"):
                    continue
                if entry.status == "eval" and not entry.eval_eligible:
                    continue
                if entry.status == "eval" and eval_dir_is_sealed:
                    continue

                is_eval = entry.status == "eval"
                root_target = self.eval_games_dir if is_eval else self.train_games_dir
                target_items = eval_items if is_eval else train_items
                target_files = desired_eval_files if is_eval else desired_train_files
                target_dirs = desired_eval_dirs if is_eval else desired_train_dirs

                if entry.is_bundle and self.bundle_dir(entry.game_id).is_dir():
                    dest_bundle = (root_target / entry.genre / entry.game_id).resolve()
                    synced = _sync_bundle(self.bundle_dir(entry.game_id), dest_bundle)
                    target_files.update(synced)
                    target_dirs.add(dest_bundle)
                    rel_entry_html = str(
                        root_target / entry.genre / entry.game_id / entry.entry_relpath
                    ).replace("\\", "/")
                    rel_bundle_root = str(root_target / entry.genre / entry.game_id).replace("\\", "/")
                    item: dict[str, Any] = {
                        "game_id": entry.game_id,
                        "title": entry.title,
                        "genre": entry.genre,
                        "license": entry.license,
                        "source": entry.source,
                        "source_url": entry.source_url,
                        "is_bundle": True,
                        "asset_count": entry.asset_count,
                        "viewport": entry.viewport,
                        "full_viewport": entry.full_viewport,
                        "bundle_root": rel_bundle_root,
                        "entry_html": rel_entry_html,
                        "brief": {
                            "description": entry.description,
                            "controls": entry.controls,
                        },
                    }
                    if entry.scoring:
                        item["scoring"] = entry.scoring
                    if entry.eval_reader:
                        item["eval_reader"] = entry.eval_reader
                    target_items.append(item)
                    continue

                src_html = self._revisions_dir(entry.game_id) / f"v{entry.current_revision}.html"
                if not src_html.is_file():
                    continue
                dest_file = (root_target / entry.genre / f"{entry.game_id}.html").resolve()
                _sync_html(src_html, dest_file)
                target_files.add(dest_file)
                item = {
                    "game_id": entry.game_id,
                    "title": entry.title,
                    "genre": entry.genre,
                    "license": entry.license,
                    "source": entry.source,
                    "viewport": entry.viewport,
                    "full_viewport": entry.full_viewport,
                    "entry_html": str(root_target / entry.genre / f"{entry.game_id}.html").replace("\\", "/"),
                    "brief": {
                        "description": entry.description,
                        "controls": entry.controls,
                    },
                }
                if entry.scoring:
                    item["scoring"] = entry.scoring
                if entry.eval_reader:
                    item["eval_reader"] = entry.eval_reader
                target_items.append(item)

            # Prune stale/rejected exported .html files and obsolete bundle directories
            # NEVER prune externally imported `train_games/mit_human/` or sealed `eval_games/`!
            pruned = 0
            prune_targets = [(self.train_games_dir, desired_train_files, desired_train_dirs)]
            if not eval_dir_is_sealed:
                prune_targets.append((self.eval_games_dir, desired_eval_files, desired_eval_dirs))

            for root_dir, desired_files, desired_dirs in prune_targets:
                if not root_dir.is_dir():
                    continue
                for existing_html in root_dir.rglob("*.html"):
                    if "mit_human" in existing_html.parts:
                        continue
                    resolved_f = existing_html.resolve()
                    if resolved_f not in desired_files:
                        try:
                            existing_html.unlink()
                            pruned += 1
                        except OSError:
                            pass
                # Prune bundle subdirectories inside <root>/<genre>/<game_id>/ no longer desired
                for genre_dir in root_dir.iterdir():
                    if not genre_dir.is_dir() or genre_dir.name == "mit_human":
                        continue
                    for sub in genre_dir.iterdir():
                        if sub.is_dir() and sub.resolve() not in desired_dirs:
                            shutil.rmtree(sub, ignore_errors=True)
                            pruned += 1

            if train_items or (self.train_games_dir / "manifest.json").is_file():
                _atomic_write_text(
                    self.train_games_dir / "manifest.json",
                    json.dumps({"games": train_items}, indent=2),
                )
            if not eval_dir_is_sealed and (eval_items or eval_manifest_path.is_file()):
                _atomic_write_text(
                    eval_manifest_path,
                    json.dumps({"games": eval_items}, indent=2),
                )
            return {
                "train_exported": len(train_items),
                "eval_exported": len(eval_items),
                "pruned_stale": pruned,
            }

    def coverage_stats(self, *, train_target: int = 200, eval_target: int = 50) -> dict[str, Any]:
        entries = self.list_entries()
        genres = [g.value for g in Genre]
        per_genre_train = {g: 0 for g in genres}
        per_genre_eval = {g: 0 for g in genres}
        per_genre_staged = {g: 0 for g in genres}
        viewport_counts: dict[str, int] = {}
        source_counts: dict[str, int] = {}
        counts = {
            "all": 0,
            "qa_pass": 0,
            "qa_fail": 0,
            "pending": 0,
            "train": 0,
            "eval": 0,
            "rejected": 0,
            "official": 0,
        }
        for e in entries:
            counts["all"] += 1
            if e.status in counts:
                counts[e.status] += 1
            if not e.read_only:
                vp_key = f"{e.viewport[0]}x{e.viewport[1]}"
                viewport_counts[vp_key] = viewport_counts.get(vp_key, 0) + 1
                source_counts[e.source] = source_counts.get(e.source, 0) + 1
            if e.genre in per_genre_staged and not e.read_only:
                per_genre_staged[e.genre] += 1
                if e.status == "train":
                    per_genre_train[e.genre] += 1
                elif e.status == "eval":
                    per_genre_eval[e.genre] += 1
        return {
            "counts": counts,
            "train_target": train_target,
            "eval_target": eval_target,
            "per_genre_target_train": max(1, train_target // len(genres)),
            "per_genre_train": per_genre_train,
            "per_genre_eval": per_genre_eval,
            "per_genre_staged": per_genre_staged,
            "viewport_counts": viewport_counts,
            "source_counts": source_counts,
        }
