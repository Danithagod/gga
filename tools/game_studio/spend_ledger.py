"""Persistent USD spend ledger & budget guard for GGA Game Studio / Batch Factory.

Tracks exact token & dollar spend across Pi/Vultr, DeepSeek, Adaption Labs, and
any custom providers, persisted atomically to `studio_workspace/spend_ledger.json`.
Enforces hard budget caps (`BudgetExceededError`) before starting new generation
or repair runs so automated batch factories can never silently overrun budgets.
"""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


class BudgetExceededError(RuntimeError):
    """Raised when an operation would breach a configured USD spend cap."""


# Conservative fallback per-1M-token rates (USD) used ONLY when a provider omits
# exact cost fields in its usage payload.
_FALLBACK_RATES_PER_M: dict[str, tuple[float, float]] = {
    "deepseek": (0.28, 0.42),
    "vultr": (0.35, 1.05),
    "groq": (0.20, 0.60),
    "adaption": (0.50, 1.50),
    "anthropic": (3.00, 15.00),
    "openai": (2.50, 10.00),
}


@dataclass
class SpendEvent:
    event_id: str
    ts: float
    provider: str
    model: str
    operation: str  # "generate" | "repair" | "edit" | "oracle" | "other"
    game_id: str = ""
    run_id: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cost_usd: float = 0.0
    estimated: bool = False
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> SpendEvent:
        known = {k: v for k, v in raw.items() if k in cls.__dataclass_fields__}
        return cls(**known)


def extract_cost_from_usage(
    usage: dict[str, Any] | None,
    *,
    provider: str = "",
) -> tuple[float, int, int, int, bool]:
    """Return `(cost_usd, input_tokens, output_tokens, cache_read_tokens, estimated)`."""
    if not isinstance(usage, dict) or not usage:
        return 0.0, 0, 0, 0, True

    inp = int(usage.get("input") or usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
    out = int(usage.get("output") or usage.get("completion_tokens") or usage.get("output_tokens") or 0)
    cache_read = int(usage.get("cacheRead") or usage.get("cache_read_tokens") or 0)

    cost_obj = usage.get("cost")
    if isinstance(cost_obj, dict) and isinstance(cost_obj.get("total"), (int, float)):
        return max(0.0, float(cost_obj["total"])), inp, out, cache_read, False
    if isinstance(cost_obj, (int, float)):
        return max(0.0, float(cost_obj)), inp, out, cache_read, False
    if isinstance(usage.get("cost_usd"), (int, float)):
        return max(0.0, float(usage["cost_usd"])), inp, out, cache_read, False

    if inp == 0 and out == 0:
        return 0.0, 0, 0, cache_read, True

    prov_key = (provider or "").lower().split("/")[0]
    in_rate, out_rate = _FALLBACK_RATES_PER_M.get(prov_key, (0.40, 1.20))
    est = (inp / 1_000_000.0) * in_rate + (out / 1_000_000.0) * out_rate
    return round(est, 6), inp, out, cache_read, True


class SpendLedger:
    """Thread-safe atomic JSON spend ledger with hard USD budget enforcement."""

    def __init__(self, ledger_path: str | Path = "studio_workspace/spend_ledger.json") -> None:
        self.path = Path(ledger_path)
        self._lock = threading.RLock()
        self._events: list[SpendEvent] = []
        self._load()

    def _load(self) -> None:
        with self._lock:
            if not self.path.is_file():
                self._events = []
                return
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                items = raw.get("events", []) if isinstance(raw, dict) else []
                self._events = [SpendEvent.from_dict(e) for e in items if isinstance(e, dict)]
            except Exception:
                self._events = []

    def _save_locked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "updated_at": time.time(),
            "events": [e.to_dict() for e in self._events],
        }
        tmp = self.path.with_suffix(self.path.suffix + f".{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def record(
        self,
        *,
        provider: str,
        model: str,
        operation: str,
        cost_usd: float,
        game_id: str = "",
        run_id: str = "",
        input_tokens: int = 0,
        output_tokens: int = 0,
        cache_read_tokens: int = 0,
        estimated: bool = False,
        note: str = "",
    ) -> SpendEvent:
        with self._lock:
            # Idempotent deduplication by run_id when non-empty
            if run_id and any(e.run_id == run_id for e in self._events):
                return next(e for e in self._events if e.run_id == run_id)
            ev = SpendEvent(
                event_id=f"sp_{int(time.time())}_{uuid.uuid4().hex[:6]}",
                ts=time.time(),
                provider=provider or "unknown",
                model=model or "unknown",
                operation=operation or "other",
                game_id=game_id,
                run_id=run_id,
                input_tokens=int(input_tokens),
                output_tokens=int(output_tokens),
                cache_read_tokens=int(cache_read_tokens),
                cost_usd=round(max(0.0, float(cost_usd)), 6),
                estimated=bool(estimated),
                note=note,
            )
            self._events.append(ev)
            self._save_locked()
            return ev

    def record_from_pi_run(self, snap: dict[str, Any], *, operation: str | None = None) -> SpendEvent:
        provider = str(snap.get("pi_provider") or "pi")
        model = str(snap.get("pi_model") or "pi-default")
        op = operation or str(snap.get("mode") or "edit")
        cost, inp, out, cache_r, est = extract_cost_from_usage(snap.get("usage"), provider=provider)
        return self.record(
            provider=provider,
            model=model,
            operation=op,
            cost_usd=cost,
            game_id=str(snap.get("game_id") or ""),
            run_id=str(snap.get("run_id") or ""),
            input_tokens=inp,
            output_tokens=out,
            cache_read_tokens=cache_r,
            estimated=est,
            note=f"status={snap.get('status')}",
        )

    def total_usd(self, *, provider: str | None = None, since_ts: float | None = None) -> float:
        with self._lock:
            self._load()
            tot = 0.0
            for e in self._events:
                if provider and e.provider.lower() != provider.lower():
                    continue
                if since_ts is not None and e.ts < since_ts:
                    continue
                tot += e.cost_usd
            return round(tot, 6)

    def check_budget(
        self,
        *,
        max_total_usd: float | None = None,
        provider: str | None = None,
        max_provider_usd: float | None = None,
        session_start_ts: float | None = None,
        max_session_usd: float | None = None,
    ) -> None:
        if max_total_usd is not None:
            cur = self.total_usd()
            if cur >= max_total_usd:
                raise BudgetExceededError(
                    f"Global spend cap reached: ${cur:.4f} >= ${max_total_usd:.4f} ({self.path})."
                )
        if provider and max_provider_usd is not None:
            cur_p = self.total_usd(provider=provider)
            if cur_p >= max_provider_usd:
                raise BudgetExceededError(
                    f"Provider '{provider}' spend cap reached: ${cur_p:.4f} >= ${max_provider_usd:.4f}."
                )
        if session_start_ts is not None and max_session_usd is not None:
            cur_s = self.total_usd(since_ts=session_start_ts)
            if cur_s >= max_session_usd:
                raise BudgetExceededError(
                    f"Batch session spend cap reached: ${cur_s:.4f} >= ${max_session_usd:.4f}."
                )

    def summary(self, *, recent_limit: int = 25) -> dict[str, Any]:
        with self._lock:
            self._load()
            by_provider: dict[str, float] = {}
            by_model: dict[str, float] = {}
            by_operation: dict[str, float] = {}
            total_in = 0
            total_out = 0
            total_cost = 0.0
            for e in self._events:
                total_cost += e.cost_usd
                total_in += e.input_tokens
                total_out += e.output_tokens
                by_provider[e.provider] = round(by_provider.get(e.provider, 0.0) + e.cost_usd, 6)
                mk = f"{e.provider}/{e.model}" if "/" not in e.model else e.model
                by_model[mk] = round(by_model.get(mk, 0.0) + e.cost_usd, 6)
                by_operation[e.operation] = round(by_operation.get(e.operation, 0.0) + e.cost_usd, 6)
            return {
                "ledger_path": str(self.path).replace("\\", "/"),
                "event_count": len(self._events),
                "total_usd": round(total_cost, 6),
                "total_input_tokens": total_in,
                "total_output_tokens": total_out,
                "by_provider": by_provider,
                "by_model": by_model,
                "by_operation": by_operation,
                "recent_events": [e.to_dict() for e in self._events[-recent_limit:]],
            }
