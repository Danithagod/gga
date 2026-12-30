"""Automated 4-Axis Batch Game Factory CLI (`Generate -> 4-Shot QA -> Auto-Repair`).

Scales `train_games/` cleanly toward 200 diverse, offline HTML5 training games
while enforcing strict quality, diversity, anti-leakage, and USD budget caps:

1. **4-Axis Diversity Scheduler (`plan_4axis_specs`)**:
   - Balances all 10 GGA genres (prioritizing least-covered genres in `StudioCatalog`).
   - Rotates across 7 `VISUAL_THEMES` while capping `dark_matte_synth` to `<= 20%`
     so VLMs never overfit to black-background neon shortcuts.
   - Covers all 6 `CONTROL_MODALITIES` (continuous keyboard, turn tap, mouse aim +
     hold-fire, right-click + hover hotkeys, drag-and-drop, scroll+click strategy)
     and all 5 `TARGET_VIEWPORTS` (`1600x1000`, `1600x900`, `640x640`, `1280x720`,
     `960x640`).
2. **Closed-Loop Generation + Real Chromium QA + Auto-Repair**:
   - Generates each game via `PiOrchestrator` using DeepSeek by default
     (`vultr/deepseek-v4.1-flash-1214` at $0.15/M in, $0.60/M out — or
     `vultr/deepseek-v4.1-flash-1214:free`).
   - Verifies via headless Chromium `run_playwright_qa(..., qa_profile="train")`
     (all 7 Kaggle-faithful `LOCKSTEP_JS` checks + 4 probe JPEGs).
   - On failure, synthesizes a surgical repair instruction from the exact failed
     checks / console errors and runs Pi auto-repair (up to `max_retries`, default 2).
3. **Persistent USD Spend Ledger & Hard Cap**:
   - Records every generate/repair run in `studio_workspace/spend_ledger.json`.
   - Refuses to start new games once `--max-usd` session cap or `--max-total-usd`
     global cap is reached (`BudgetExceededError`).

Example:
    # Preview the planned 10-game 4-axis schedule ($0)
    python -m tools.game_studio.batch_factory --count 10 --dry-run

    # Generate 5 diverse games with DeepSeek + real Chromium QA + up to 2 repairs, capped at $0.25
    python -m tools.game_studio.batch_factory --count 5 --max-usd 0.25 \
      --model vultr/deepseek-v4.1-flash-1214 --repair-model vultr/deepseek-v4.1-flash-1214

    # Inspect cumulative spend ledger
    python -m tools.game_studio.batch_factory --ledger-summary
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

from data_engine.prompts import (
    CONTROL_MODALITIES,
    TARGET_VIEWPORTS,
    VISUAL_THEMES,
    build_game_factory_prompt,
)
from gga_core.protocol_helpers import Genre
from tools.game_studio.catalog import StudioCatalog, sanitize_game_id
from tools.game_studio.pi_bridge import PiOrchestrator
from tools.game_studio.spend_ledger import BudgetExceededError, SpendLedger
from tools.game_studio.verifier import run_playwright_qa

_NON_DARK_THEMES: tuple[str, ...] = tuple(
    t for t in VISUAL_THEMES if t != "dark_matte_synth"
)
_ALL_GENRES: tuple[Genre, ...] = tuple(Genre)


@dataclass(frozen=True)
class GameSpecPlan:
    """One scheduled 4-axis game generation target."""

    index: int
    game_id: str
    genre: Genre
    visual_theme: str
    control_modality: str
    viewport: tuple[int, int]
    prompt: str


@dataclass
class BatchItemResult:
    """Outcome for one game through Generate -> QA -> Auto-Repair."""

    game_id: str
    genre: str
    visual_theme: str
    control_modality: str
    viewport: list[int]
    status: str  # "passed" | "promoted_train" | "failed_qa" | "failed_gen" | "skipped_budget"
    qa_passed: bool = False
    repair_attempts: int = 0
    cost_usd: float = 0.0
    duration_s: float = 0.0
    run_ids: list[str] = field(default_factory=list)
    failed_checks: list[str] = field(default_factory=list)
    error: str | None = None


def plan_4axis_specs(
    catalog: StudioCatalog,
    *,
    count: int,
    genres: list[str] | None = None,
    id_prefix: str = "fac",
    start_variant: int | None = None,
) -> list[GameSpecPlan]:
    """Plan `count` games balanced across genres, themes (<=20% dark), controls & viewports."""
    if count <= 0:
        return []

    cov = catalog.coverage_stats()
    staged_counts: dict[str, int] = dict(cov.get("per_genre_staged") or {})
    existing_ids = {e.game_id for e in catalog.list_entries()}
    base_idx = start_variant if start_variant is not None else len(existing_ids)

    if genres:
        selected_genres = [Genre(g) for g in genres]
    else:
        selected_genres = list(_ALL_GENRES)

    # Track planned per-genre counts so each pick fills the least-covered genre
    running_counts = {g.value: int(staged_counts.get(g.value, 0)) for g in selected_genres}

    plans: list[GameSpecPlan] = []
    for i in range(count):
        # Pick genre with lowest current count (tie-broken deterministically by order)
        chosen_genre = min(selected_genres, key=lambda g: (running_counts[g.value], selected_genres.index(g)))
        running_counts[chosen_genre.value] += 1

        slot = base_idx + i
        # Cap dark_matte_synth at 1-in-6 (~16.7% <= 20%)
        if slot % 6 == 5:
            theme = "dark_matte_synth"
        else:
            theme = _NON_DARK_THEMES[(slot - (slot // 6)) % len(_NON_DARK_THEMES)]

        modality = CONTROL_MODALITIES[slot % len(CONTROL_MODALITIES)]
        viewport = TARGET_VIEWPORTS[slot % len(TARGET_VIEWPORTS)]

        # Unique clean game_id
        num = running_counts[chosen_genre.value]
        candidate_id = sanitize_game_id(f"{id_prefix}_{chosen_genre.value}_{num:03d}")
        while candidate_id in existing_ids:
            num += 1
            candidate_id = sanitize_game_id(f"{id_prefix}_{chosen_genre.value}_{num:03d}")
        existing_ids.add(candidate_id)

        prompt = build_game_factory_prompt(
            chosen_genre,
            slot,
            visual_theme=theme,
            viewport=viewport,
            control_modality=modality,
        )
        plans.append(
            GameSpecPlan(
                index=i + 1,
                game_id=candidate_id,
                genre=chosen_genre,
                visual_theme=theme,
                control_modality=modality,
                viewport=viewport,
                prompt=prompt,
            )
        )
    return plans


def build_repair_instruction(qa_report: dict[str, Any], attempt: int) -> str:
    """Build a focused Pi repair instruction from failed Playwright/Static QA checks."""
    checks = qa_report.get("checks") or {}
    failed_lines: list[str] = []
    for name, info in checks.items():
        if isinstance(info, dict) and not info.get("passed"):
            failed_lines.append(f"- FAIL `{name}`: {info.get('detail', '')}")

    console_errs = qa_report.get("console_errors") or []
    blocked_urls = qa_report.get("blocked_urls") or []

    parts = [
        f"AUTOMATED QA REPAIR (Attempt #{attempt}): Fix every failed check in `index.html` without breaking gameplay:",
        *(failed_lines or ["- QA failed; verify offline rules, non-blank canvas, input response, and window.__TRAIN_STATE__."]),
    ]
    if console_errs:
        parts.append("\nRuntime console/page errors observed in Chromium:")
        parts.extend(f"- {e}" for e in console_errs[:6])
    if blocked_urls:
        parts.append("\nBlocked external URLs (remove completely for 100% offline compliance):")
        parts.extend(f"- {u}" for u in blocked_urls[:5])

    parts.append(
        "\nChecklist before finishing:\n"
        "1. Zero external URLs or CDN links.\n"
        "2. Clicking the canvas center OR pressing Space transitions cleanly from 'menu' to 'active' with visible visual change.\n"
        "3. Score MUST stay 0 while idle before inputs.\n"
        "4. NEVER render '__TRAIN_STATE__' or debug variable names as visible text on screen.\n"
        "5. `window.__TRAIN_STATE__` has finite numbers, `player_xy` and `goal_xy` strictly in [0.0, 1.0], and `reset()` restores score=0 and game_over=false cleanly."
    )
    return "\n".join(parts)


class BatchGameFactory:
    """Closed-loop 4-axis factory: Generate -> 4-Shot Chromium QA -> Auto-Repair -> Ledger."""

    def __init__(
        self,
        catalog: StudioCatalog,
        pi_orchestrator: PiOrchestrator,
        *,
        spend_ledger: SpendLedger | None = None,
        qa_runner: Callable[..., dict[str, Any]] | None = None,
    ) -> None:
        self.catalog = catalog
        self.pi = pi_orchestrator
        self.ledger = spend_ledger or pi_orchestrator.spend_ledger
        self.qa_runner = qa_runner or run_playwright_qa
        self.reports_dir = self.catalog.workspace_dir / "factory_runs"
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def _run_qa_for_game(self, game_id: str) -> dict[str, Any]:
        entry = self.catalog.get_entry(game_id)
        entry_html, serve_root = self.catalog.entry_file_path(game_id)
        report = self.qa_runner(
            entry_html,
            self.catalog.probes_dir(game_id),
            viewport=(entry.viewport[0], entry.viewport[1]),
            full_viewport=entry.full_viewport,
            qa_profile=entry.qa_profile,
            bundle_root=serve_root if entry.is_bundle else None,
        )
        self.catalog.save_qa_report(game_id, report)
        return report

    def run_batch(
        self,
        *,
        count: int,
        genres: list[str] | None = None,
        model: str | None = None,
        repair_model: str | None = None,
        max_retries: int = 2,
        max_session_usd: float | None = 1.0,
        max_total_usd: float | None = None,
        auto_promote_train: bool = False,
        id_prefix: str = "fac",
        progress_cb: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        plans = plan_4axis_specs(
            self.catalog,
            count=count,
            genres=genres,
            id_prefix=id_prefix,
        )
        session_start_ts = time.time()
        batch_t0 = time.perf_counter()
        results: list[BatchItemResult] = []
        stopped_by_budget = False

        def _log(msg: str) -> None:
            if progress_cb is not None:
                progress_cb(msg)

        for plan in plans:
            item_t0 = time.perf_counter()
            item = BatchItemResult(
                game_id=plan.game_id,
                genre=plan.genre.value,
                visual_theme=plan.visual_theme,
                control_modality=plan.control_modality,
                viewport=list(plan.viewport),
                status="failed_gen",
            )
            try:
                self.ledger.check_budget(
                    max_total_usd=max_total_usd,
                    session_start_ts=session_start_ts,
                    max_session_usd=max_session_usd,
                )
            except BudgetExceededError as exc:
                item.status = "skipped_budget"
                item.error = str(exc)
                results.append(item)
                stopped_by_budget = True
                _log(f"[BUDGET STOP] {exc}")
                break

            _log(
                f"[{plan.index}/{len(plans)}] Generating `{plan.game_id}` "
                f"({plan.genre.value} | {plan.visual_theme} | {plan.control_modality} | {plan.viewport[0]}x{plan.viewport[1]})..."
            )
            try:
                gen_snap = self.pi.start_generate_run(
                    prompt=plan.prompt,
                    genre=plan.genre.value,
                    viewport=plan.viewport,
                    game_id=plan.game_id,
                    model=model,
                    wait=True,
                )
            except Exception as exc:
                item.error = str(exc)
                item.duration_s = round(time.perf_counter() - item_t0, 2)
                results.append(item)
                _log(f"  -> Generate ERROR: {exc}")
                continue

            item.game_id = str(gen_snap.get("game_id") or plan.game_id)
            item.run_ids.append(str(gen_snap.get("run_id") or ""))
            gen_ev = self.ledger.record_from_pi_run(gen_snap, operation="generate")
            item.cost_usd = round(item.cost_usd + gen_ev.cost_usd, 6)

            if gen_snap.get("status") != "completed":
                item.error = str(gen_snap.get("error") or f"Generate ended with status={gen_snap.get('status')}")
                item.duration_s = round(time.perf_counter() - item_t0, 2)
                results.append(item)
                _log(f"  -> Generate FAILED: {item.error}")
                continue

            # Run 4-shot Chromium QA
            qa = self._run_qa_for_game(item.game_id)
            failed_checks = [
                k for k, v in (qa.get("checks") or {}).items()
                if isinstance(v, dict) and not v.get("passed")
            ]

            # Auto-repair loop (<= max_retries)
            attempt = 0
            while not qa.get("passed") and attempt < max(0, max_retries):
                try:
                    self.ledger.check_budget(
                        max_total_usd=max_total_usd,
                        session_start_ts=session_start_ts,
                        max_session_usd=max_session_usd,
                    )
                except BudgetExceededError as exc:
                    item.error = str(exc)
                    stopped_by_budget = True
                    _log(f"  -> Repair halted by budget cap: {exc}")
                    break

                attempt += 1
                item.repair_attempts = attempt
                _log(
                    f"  -> QA failed ({', '.join(failed_checks)}); running Pi repair #{attempt}/{max_retries}..."
                )
                repair_instr = build_repair_instruction(qa, attempt)
                try:
                    rep_snap = self.pi.start_edit_run(
                        item.game_id,
                        repair_instr,
                        model=repair_model or model,
                        console_errors=list(qa.get("console_errors") or [])[:10],
                        wait=True,
                    )
                    item.run_ids.append(str(rep_snap.get("run_id") or ""))
                    rep_ev = self.ledger.record_from_pi_run(rep_snap, operation="repair")
                    item.cost_usd = round(item.cost_usd + rep_ev.cost_usd, 6)
                except Exception as exc:
                    item.error = f"Repair #{attempt} failed: {exc}"
                    break

                qa = self._run_qa_for_game(item.game_id)
                failed_checks = [
                    k for k, v in (qa.get("checks") or {}).items()
                    if isinstance(v, dict) and not v.get("passed")
                ]

            item.qa_passed = bool(qa.get("passed"))
            item.failed_checks = failed_checks
            if item.qa_passed:
                if auto_promote_train:
                    try:
                        self.catalog.triage(item.game_id, "approve_train")
                        item.status = "promoted_train"
                    except Exception as exc:
                        item.status = "passed"
                        item.error = f"QA passed but auto-promote blocked: {exc}"
                else:
                    item.status = "passed"
            else:
                item.status = "failed_qa"

            item.duration_s = round(time.perf_counter() - item_t0, 2)
            results.append(item)
            _log(
                f"  -> {item.game_id}: {item.status.upper()} | repairs={item.repair_attempts} | "
                f"${item.cost_usd:.4f} | {item.duration_s:.1f}s"
            )

        summary = {
            "started_at": session_start_ts,
            "duration_s": round(time.perf_counter() - batch_t0, 2),
            "requested": count,
            "completed": len(results),
            "passed": sum(1 for r in results if r.qa_passed),
            "promoted_train": sum(1 for r in results if r.status == "promoted_train"),
            "failed_qa": sum(1 for r in results if r.status == "failed_qa"),
            "failed_gen": sum(1 for r in results if r.status == "failed_gen"),
            "stopped_by_budget": stopped_by_budget,
            "session_cost_usd": round(sum(r.cost_usd for r in results), 6),
            "ledger_total_usd": self.ledger.total_usd(),
            "items": [asdict(r) for r in results],
        }
        report_file = self.reports_dir / f"batch_{int(session_start_ts)}.json"
        report_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        summary["report_path"] = str(report_file).replace("\\", "/")
        return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Automated 4-axis GGA Game Factory (Generate -> 4-Shot Chromium QA -> Auto-Repair + USD Ledger)."
    )
    parser.add_argument("--count", type=int, default=3, help="Number of diverse games to generate.")
    parser.add_argument("--genres", nargs="*", default=None, help="Optional subset of genres.")
    parser.add_argument(
        "--model",
        default="vultr/deepseek-v4.1-flash-1214",
        help="Pi model for generation (default: vultr/deepseek-v4.1-flash-1214).",
    )
    parser.add_argument(
        "--repair-model",
        default="vultr/deepseek-v4.1-flash-1214",
        help="Pi model for QA auto-repair (default: vultr/deepseek-v4.1-flash-1214).",
    )
    parser.add_argument("--max-retries", type=int, default=2, help="Max QA auto-repair attempts per game.")
    parser.add_argument("--run-timeout", type=float, default=480.0, help="Per-run Pi RPC timeout in seconds.")
    parser.add_argument("--max-usd", type=float, default=1.0, help="Hard USD spend cap for this batch session.")
    parser.add_argument("--max-total-usd", type=float, default=None, help="Optional global ledger USD cap.")
    parser.add_argument("--auto-promote-train", action="store_true", help="Auto-approve QA-passing games into train_games/.")
    parser.add_argument("--id-prefix", default="fac", help="Prefix for generated game IDs.")
    parser.add_argument("--workspace-dir", default="studio_workspace")
    parser.add_argument("--dry-run", action="store_true", help="Print planned 4-axis matrix without calling Pi.")
    parser.add_argument("--ledger-summary", action="store_true", help="Print persistent USD spend ledger summary and exit.")
    args = parser.parse_args(argv)

    catalog = StudioCatalog(workspace_dir=args.workspace_dir)
    ledger = SpendLedger(Path(args.workspace_dir) / "spend_ledger.json")

    if args.ledger_summary:
        print(json.dumps(ledger.summary(), indent=2))
        return 0

    if args.dry_run:
        plans = plan_4axis_specs(catalog, count=args.count, genres=args.genres, id_prefix=args.id_prefix)
        print(f"Planned {len(plans)} 4-axis training games (DRY RUN, $0.00):")
        for p in plans:
            print(
                f"  {p.index:02d}. {p.game_id:<28} | {p.genre.value:<18} | {p.visual_theme:<26} | "
                f"{p.control_modality:<26} | {p.viewport[0]}x{p.viewport[1]}"
            )
        dark_n = sum(1 for p in plans if p.visual_theme == "dark_matte_synth")
        print(f"Dark theme ratio: {dark_n}/{len(plans)} ({(100.0 * dark_n / max(1, len(plans))):.1f}% <= 20%)")
        return 0

    pi = PiOrchestrator(catalog, spend_ledger=ledger, run_timeout_s=args.run_timeout)
    factory = BatchGameFactory(catalog, pi, spend_ledger=ledger)
    summary = factory.run_batch(
        count=args.count,
        genres=args.genres,
        model=args.model,
        repair_model=args.repair_model,
        max_retries=args.max_retries,
        max_session_usd=args.max_usd,
        max_total_usd=args.max_total_usd,
        auto_promote_train=args.auto_promote_train,
        id_prefix=args.id_prefix,
        progress_cb=lambda line: print(line, flush=True),
    )
    print("\n=== Batch Factory Summary ===")
    print(
        f"Passed: {summary['passed']}/{summary['requested']} | "
        f"Promoted Train: {summary['promoted_train']} | "
        f"Session Spend: ${summary['session_cost_usd']:.4f} | "
        f"Ledger Total: ${summary['ledger_total_usd']:.4f} | "
        f"Report: {summary['report_path']}"
    )
    return 0 if summary["passed"] == summary["requested"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
