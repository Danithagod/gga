"""Keeps real check frames and a queue thumbnail for every game in GGA Game Studio.

Each game owns four frames (`probe_0_init.jpg` .. `probe_3_reset.jpg`) and a
`frames.json` that records which version and viewport they show. When a game is
created, edited, rolled back or resized its frames no longer show the current
version, so `FrameService` runs the browser checks again in the background and
replaces them. Official samples get frames too; their checks are never recorded.
"""

from __future__ import annotations

import json
import queue
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from eval_games.readers import get_eval_reader
from tools.game_studio.catalog import GameEntry, StudioCatalog
from tools.game_studio.verifier import _luma_stats, playwright_available, run_playwright_qa

FRAME_FILES = ("probe_0_init.jpg", "probe_1_opened.jpg", "probe_2_active.jpg", "probe_3_reset.jpg")
# Active play says more about a game than its title screen.
_THUMB_PREFERENCE = ("probe_1_opened.jpg", "probe_2_active.jpg", "probe_0_init.jpg")
_THUMB_WIDTH = 320


class FrameService:
    """Runs browser checks and stores their frames, on request or by itself.

    With `auto=True` a single worker thread captures any game whose frames are
    missing or show an older version, one game at a time.
    """

    def __init__(self, catalog: StudioCatalog, *, auto: bool = False) -> None:
        self.catalog = catalog
        self.auto = auto
        self._lock = threading.Lock()
        self._game_locks: dict[str, threading.Lock] = {}
        self._queue: queue.Queue[str] = queue.Queue()
        self._waiting: set[str] = set()
        self._running: set[str] = set()
        self._errors: dict[str, tuple[Any, str]] = {}  # game_id -> (frame key, message)
        self._meta: dict[str, dict[str, Any] | None] = {}
        self._worker: threading.Thread | None = None

    # ── Reading ───────────────────────────────────────────────────────────

    def frames_dir(self, entry: GameEntry) -> Path:
        if entry.read_only:
            return self.catalog.workspace_dir / "official_frames" / entry.game_id
        return self.catalog.candidates_dir / entry.game_id / "probes"

    @staticmethod
    def _key(entry: GameEntry) -> list[Any]:
        return [entry.current_revision, *entry.viewport, entry.full_viewport]

    def _read_meta(self, entry: GameEntry) -> dict[str, Any] | None:
        gid = entry.game_id
        if gid not in self._meta:
            try:
                raw = json.loads((self.frames_dir(entry) / "frames.json").read_text(encoding="utf-8"))
                self._meta[gid] = raw if isinstance(raw, dict) else None
            except (OSError, ValueError):
                self._meta[gid] = None
        return self._meta[gid]

    def is_current(self, entry: GameEntry) -> bool:
        """True if the stored frames show this version of the game at this viewport."""
        fdir = self.frames_dir(entry)
        if not all((fdir / name).is_file() for name in FRAME_FILES):
            return False
        meta = self._read_meta(entry)
        if meta is not None:
            return meta.get("key") == self._key(entry)
        # Frames from before frames.json existed: trust them if taken after this version was saved.
        created = next(
            (float(r.get("created_at") or 0) for r in entry.revisions if r.get("version") == entry.current_revision), 0.0
        )
        return (fdir / FRAME_FILES[0]).stat().st_mtime >= created

    def frame_urls(self, entry: GameEntry) -> list[dict[str, Any]]:
        fdir = self.frames_dir(entry)
        out: list[dict[str, Any]] = []
        for name in FRAME_FILES:
            try:
                mtime = (fdir / name).stat().st_mtime_ns
            except OSError:
                continue
            out.append({"file": name, "url": f"/api/games/{entry.game_id}/probes/{name}?v={mtime // 1_000_000}"})
        return out

    def info(self, entry: GameEntry) -> dict[str, Any]:
        """Return `thumb_url` and `frames_state` for one catalog row.

        States: `ready`, `capturing`, `stale` (an older version's frames), `missing`, `failed`.
        """
        gid = entry.game_id
        with self._lock:
            busy = gid in self._waiting or gid in self._running
            failed = self._errors.get(gid)
        source = self._thumb_source(entry)
        error = failed[1] if failed and failed[0] == self._key(entry) else None
        if busy:
            state = "capturing"
        elif error:
            state = "failed"
        elif source is None:
            state = "missing"
        else:
            state = "ready" if self.is_current(entry) else "stale"
        url = None
        if source is not None:
            url = f"/api/games/{gid}/thumb?v={source.stat().st_mtime_ns // 1_000_000}"
        return {"thumb_url": url, "frames_state": state, "frames_error": error}

    # ── Thumbnail ─────────────────────────────────────────────────────────

    def _thumb_source(self, entry: GameEntry) -> Path | None:
        fdir = self.frames_dir(entry)
        for name in _THUMB_PREFERENCE:
            if (fdir / name).is_file():
                return fdir / name
        return None

    def thumb_file(self, entry: GameEntry) -> Path | None:
        """Return a small JPEG of the most telling frame, rebuilt when the frames change."""
        newest = self._thumb_source(entry)
        if newest is None:
            return None
        fdir = self.frames_dir(entry)
        thumb = fdir / "thumb.jpg"
        if thumb.is_file() and thumb.stat().st_mtime_ns >= newest.stat().st_mtime_ns:
            return thumb
        from PIL import Image

        # Prefer the game in play, unless that frame is nearly empty next to the others.
        have = [fdir / name for name in _THUMB_PREFERENCE if (fdir / name).is_file()]
        contrast = {f: _luma_stats(f.read_bytes())[1] for f in have}
        source = next(f for f in have if contrast[f] >= 0.6 * max(contrast.values()))
        with Image.open(source) as img:
            small = img.convert("RGB")
            small.thumbnail((_THUMB_WIDTH, _THUMB_WIDTH))
            tmp = fdir / f"thumb.{uuid.uuid4().hex[:6]}.tmp"
            small.save(tmp, format="JPEG", quality=84)
        tmp.replace(thumb)
        return thumb

    # ── Capturing ─────────────────────────────────────────────────────────

    def check(self, game_id: str) -> tuple[GameEntry, dict[str, Any]]:
        """Run the browser checks now, store the frames, and record the report."""
        with self._lock:
            game_lock = self._game_locks.setdefault(game_id, threading.Lock())
        with game_lock:
            with self._lock:
                self._running.add(game_id)
            try:
                return self._check_locked(game_id)
            finally:
                with self._lock:
                    self._running.discard(game_id)

    def _check_locked(self, game_id: str) -> tuple[GameEntry, dict[str, Any]]:
        entry = self.catalog.get_entry(game_id)
        key = self._key(entry)
        html_path, serve_root = self.catalog.entry_file_path(game_id)
        reader = (
            get_eval_reader(game_id, readers_json_path=self.catalog.readers_json_path())
            if entry.qa_profile == "eval" and not entry.read_only
            else None
        )
        tmp = self.catalog.workspace_dir / "frames_tmp" / uuid.uuid4().hex[:10]
        try:
            report = run_playwright_qa(
                html_path,
                tmp,
                viewport=(entry.viewport[0], entry.viewport[1]),
                full_viewport=entry.full_viewport,
                qa_profile=entry.qa_profile,
                bundle_root=serve_root if entry.is_bundle or entry.read_only else None,
                eval_reader=reader,
            )
            now = self.catalog.get_entry(game_id)  # Raises if the game was deleted meanwhile.
            if self._key(now) != key:
                self.request(game_id)  # Edited while the checks ran: these results are already old.
                return now, report
            if report.get("probes"):
                self._store(entry, tmp, key, report)
            with self._lock:
                self._errors.pop(game_id, None)
            if entry.read_only:
                return entry, {"mode": "official_readonly", "passed": True}
            report["revision"] = entry.current_revision
            return self.catalog.save_qa_report(game_id, report), report
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _store(self, entry: GameEntry, tmp: Path, key: list[Any], report: dict[str, Any]) -> None:
        fdir = self.frames_dir(entry)
        fdir.mkdir(parents=True, exist_ok=True)
        for name in FRAME_FILES:
            if (tmp / name).is_file():
                (tmp / name).replace(fdir / name)
        meta = {"key": key, "revision": entry.current_revision, "captured_at": time.time(), "probes": report["probes"]}
        (fdir / "frames.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        self._meta[entry.game_id] = meta

    def captions(self, entry: GameEntry) -> list[dict[str, Any]]:
        """Frame labels and measured change, kept apart from the report so edits do not lose them."""
        meta = self._read_meta(entry)
        if meta is not None:
            return list(meta.get("probes") or [])
        return list(self.catalog.read_qa_report(entry.game_id).get("probes") or []) if not entry.read_only else []

    def frames_revision(self, entry: GameEntry) -> int | None:
        meta = self._read_meta(entry)
        if meta is not None:
            return meta.get("revision")
        return entry.current_revision if self.is_current(entry) else None

    def forget(self, game_id: str) -> None:
        with self._lock:
            self._meta.pop(game_id, None)
            self._errors.pop(game_id, None)

    # ── Background worker ─────────────────────────────────────────────────

    def request(self, game_id: str) -> None:
        """Ask for fresh frames if this game's are missing or show an older version."""
        if not self.auto or not playwright_available():
            return
        try:
            if self.is_current(self.catalog.get_entry(game_id)):
                return
        except KeyError:
            return
        with self._lock:
            if game_id in self._waiting:
                return
            self._waiting.add(game_id)
            if self._worker is None:
                self._worker = threading.Thread(target=self._work, name="studio-frames", daemon=True)
                self._worker.start()
        self._queue.put(game_id)

    def request_missing(self) -> None:
        for entry in self.catalog.list_entries():
            self.request(entry.game_id)

    def _work(self) -> None:
        while True:
            game_id = self._queue.get()
            time.sleep(0.3)  # Let the request that changed the game finish writing first.
            with self._lock:
                self._waiting.discard(game_id)
                self._running.add(game_id)
            key: Any = None
            try:
                entry = self.catalog.get_entry(game_id)
                key = self._key(entry)
                if not self.is_current(entry):
                    self.check(game_id)
            except KeyError:
                self.forget(game_id)  # Deleted while waiting.
            except Exception as exc:
                message = (str(exc) or type(exc).__name__).splitlines()[0][:300]
                with self._lock:
                    self._errors[game_id] = (key, message)
            finally:
                with self._lock:
                    self._running.discard(game_id)
