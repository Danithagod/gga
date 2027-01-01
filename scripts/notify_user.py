"""Gentle local audio buzzer/chime to alert the user on real blockers or goal completion.

Generates a soft, low-volume (default 18% amplitude) smooth-enveloped sine wave in
memory using only Python stdlib (`wave`, `math`, `struct`, `winsound`) so it never
blasts harsh full-volume system beeps or requires third-party packages.

Usage:
    python scripts/notify_user.py --kind blocker --message "Colab OAuth expired — need sign-in"
    python scripts/notify_user.py --kind done --message "Goal complete: Run #3 promoted (+0.18 CI_low)"
    python scripts/notify_user.py --kind test --message "Gentle buzzer check"
"""

from __future__ import annotations

import argparse
import io
import math
import struct
import sys
import time
import wave

_PATTERNS: dict[str, list[tuple[float, float]]] = {
    # (frequency_hz, duration_s); 0 Hz = short silent gap
    "test": [(523.25, 0.14), (0.0, 0.05), (659.25, 0.18)],
    "progress": [(587.33, 0.14), (0.0, 0.04), (783.99, 0.16)],
    "done": [(523.25, 0.14), (0.0, 0.04), (659.25, 0.14), (0.0, 0.04), (783.99, 0.24)],
    "blocker": [
        (440.0, 0.18),
        (0.0, 0.06),
        (370.0, 0.20),
        (0.0, 0.18),
        (440.0, 0.18),
        (0.0, 0.06),
        (370.0, 0.22),
    ],
}


def build_soft_buzzer_wav(
    kind: str = "blocker",
    *,
    volume: float = 0.18,
    sample_rate: int = 22050,
) -> bytes:
    """Synthesize a gentle, fade-enveloped 16-bit mono PCM WAV buzzer in memory."""
    vol = max(0.02, min(0.50, float(volume)))  # hard-capped <= 50% so it's never too loud
    pattern = _PATTERNS.get(kind, _PATTERNS["blocker"])
    fade_samples = max(1, int(sample_rate * 0.022))  # 22 ms smooth ramp eliminates clicks
    frames = bytearray()

    for freq, dur in pattern:
        n = max(1, int(round(sample_rate * dur)))
        for i in range(n):
            if freq <= 0.0:
                sample = 0
            else:
                env = 1.0
                if i < fade_samples:
                    env = i / fade_samples
                elif i > n - fade_samples:
                    env = max(0.0, (n - i) / fade_samples)
                # Warm gentle tone (fundamental + subtle soft 2nd harmonic)
                t = i / sample_rate
                val = 0.82 * math.sin(2.0 * math.pi * freq * t) + 0.18 * math.sin(4.0 * math.pi * freq * t)
                sample = int(round(32767.0 * vol * env * val))
            frames.extend(struct.pack("<h", max(-32768, min(32767, sample))))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def ring_buzzer(
    kind: str = "blocker",
    *,
    message: str = "",
    volume: float = 0.18,
    repeats: int = 1,
    silent: bool = False,
) -> bool:
    """Play the gentle buzzer (Windows `winsound.PlaySound`) and print a clear alert."""
    ts = time.strftime("%H:%M:%S")
    tag = kind.upper()
    print(f"[{ts}] [GGA BUZZER:{tag}] {message or 'Attention requested'}", flush=True)
    if silent:
        return True
    wav_bytes = build_soft_buzzer_wav(kind, volume=volume)
    played = False
    for r in range(max(1, min(3, int(repeats)))):
        if r > 0:
            time.sleep(0.35)
        try:
            import winsound

            winsound.PlaySound(wav_bytes, winsound.SND_MEMORY)
            played = True
        except Exception:
            # Cross-platform fallback terminal bell
            sys.stdout.write("\a")
            sys.stdout.flush()
    return played


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gentle local buzzer to alert the user on blockers or completion.")
    parser.add_argument("--kind", default="blocker", choices=list(_PATTERNS.keys()))
    parser.add_argument("--message", default="")
    parser.add_argument("--volume", type=float, default=0.18, help="Soft amplitude 0.02..0.50 (default 0.18).")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--silent", action="store_true", help="Synthesize/log only without playing sound.")
    args = parser.parse_args(argv)
    ring_buzzer(args.kind, message=args.message, volume=args.volume, repeats=args.repeats, silent=args.silent)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
