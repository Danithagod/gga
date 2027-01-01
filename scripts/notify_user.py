"""Gentle local audio buzzer/chime to alert the user on real blockers or goal completion.

Generates a soft, low-volume (default 18% amplitude) smooth-enveloped sine wave in
memory using only Python stdlib (`wave`, `math`, `struct`, `winsound`, `tkinter`) so
it never blasts harsh full-volume system beeps or requires third-party packages.

Modes:
- One-shot chime (default): plays once and exits (`--kind done` / `--kind test`).
- Persistent alert (`--until-stopped`): keeps gently pulsing every `--interval` seconds
  and shows a small always-on-top desktop window with a big "Stop Buzzer" button until
  the user manually comes back and dismisses it (or presses Enter / Ctrl+C).

Usage:
    python scripts/notify_user.py --kind blocker --until-stopped --message "Colab OAuth expired"
    python scripts/notify_user.py --kind done --message "Goal complete: Run #3 promoted"
    python scripts/notify_user.py --kind test --message "Gentle buzzer check"
"""

from __future__ import annotations

import argparse
import io
import math
import struct
import sys
import threading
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


def _play_wav_once(wav_bytes: bytes) -> bool:
    try:
        import winsound

        winsound.PlaySound(wav_bytes, winsound.SND_MEMORY)
        return True
    except Exception:
        sys.stdout.write("\a")
        sys.stdout.flush()
        return False


def _stop_playback_now() -> None:
    try:
        import winsound

        winsound.PlaySound(None, 0)
    except Exception:
        pass


def ring_buzzer(
    kind: str = "blocker",
    *,
    message: str = "",
    volume: float = 0.18,
    repeats: int = 1,
    silent: bool = False,
) -> bool:
    """Play a one-shot gentle buzzer (Windows `winsound.PlaySound`) and print a clear alert."""
    ts = time.strftime("%H:%M:%S")
    tag = kind.upper()
    print(f"[{ts}] [GGA BUZZER:{tag}] {message or 'Attention requested'}", flush=True)
    if silent:
        return True
    wav_bytes = build_soft_buzzer_wav(kind, volume=volume)
    played = False
    for r in range(max(1, min(5, int(repeats)))):
        if r > 0:
            time.sleep(0.35)
        played = _play_wav_once(wav_bytes) or played
    return played


def ring_until_stopped(
    kind: str = "blocker",
    *,
    message: str = "",
    volume: float = 0.18,
    interval_s: float = 3.5,
    max_minutes: float = 0.0,
    silent: bool = False,
) -> None:
    """Keep gently pulsing the buzzer until the user manually clicks 'Stop Buzzer' or presses Enter."""
    ts = time.strftime("%H:%M:%S")
    tag = kind.upper()
    body = message or "Your autonomous GGA session hit a blocker and needs your input."
    print(f"[{ts}] [GGA BUZZER:{tag}:PERSISTENT] {body}", flush=True)

    if silent:
        return

    wav_bytes = build_soft_buzzer_wav(kind, volume=volume)
    stop_evt = threading.Event()
    deadline = (time.monotonic() + max_minutes * 60.0) if max_minutes > 0 else None
    gap = max(1.0, float(interval_s))

    def _sound_loop() -> None:
        while not stop_evt.is_set():
            if deadline is not None and time.monotonic() >= deadline:
                stop_evt.set()
                break
            _play_wav_once(wav_bytes)
            if stop_evt.wait(timeout=gap):
                break
        _stop_playback_now()

    worker = threading.Thread(target=_sound_loop, name="gga-gentle-buzzer", daemon=True)
    worker.start()

    # Try showing a clean, compact always-on-top desktop popup with a big "Stop Buzzer" button
    gui_shown = False
    try:
        import tkinter as tk

        root = tk.Tk()
        root.title(f"GGA Needs You ({tag})")
        root.configure(bg="#1e222a")
        root.attributes("-topmost", True)
        root.resizable(False, False)

        w, h = 440, 200
        sx = root.winfo_screenwidth()
        sy = root.winfo_screenheight()
        root.geometry(f"{w}x{h}+{(sx - w) // 2}+{(sy - h) // 2}")

        def _ack(_event: object = None) -> None:
            stop_evt.set()
            _stop_playback_now()
            root.destroy()

        hdr = tk.Label(
            root,
            text=f"GGA Session Needs You  ({ts})",
            fg="#ebcb8b",
            bg="#1e222a",
            font=("Segoe UI", 12, "bold"),
        )
        hdr.pack(pady=(16, 6), padx=18, anchor="w")

        msg_lbl = tk.Label(
            root,
            text=body,
            fg="#e5e9f0",
            bg="#1e222a",
            font=("Segoe UI", 10),
            wraplength=400,
            justify="left",
        )
        msg_lbl.pack(pady=(0, 16), padx=18, anchor="w", fill="x")

        btn = tk.Button(
            root,
            text="Stop Buzzer / Acknowledge",
            command=_ack,
            bg="#bf616a",
            fg="#ffffff",
            activebackground="#d08770",
            activeforeground="#ffffff",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=18,
            pady=8,
            cursor="hand2",
        )
        btn.pack(pady=(0, 14))

        root.protocol("WM_DELETE_WINDOW", _ack)
        root.bind("<Return>", _ack)
        root.bind("<space>", _ack)
        root.bind("<Escape>", _ack)

        def _poll_stop() -> None:
            if stop_evt.is_set():
                try:
                    root.destroy()
                except Exception:
                    pass
            else:
                root.after(250, _poll_stop)

        root.after(250, _poll_stop)
        gui_shown = True
        root.mainloop()
    except Exception:
        gui_shown = False

    if not gui_shown and not stop_evt.is_set():
        try:
            input("Press Enter (or Ctrl+C) to stop buzzer...")
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            stop_evt.set()
            _stop_playback_now()

    stop_evt.set()
    _stop_playback_now()
    worker.join(timeout=1.5)
    print(f"[{time.strftime('%H:%M:%S')}] [GGA BUZZER] Acknowledged and stopped.", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gentle local buzzer to alert the user on blockers or completion.")
    parser.add_argument("--kind", default="blocker", choices=list(_PATTERNS.keys()))
    parser.add_argument("--message", default="")
    parser.add_argument("--volume", type=float, default=0.18, help="Soft amplitude 0.02..0.50 (default 0.18).")
    parser.add_argument("--repeats", type=int, default=1, help="Number of chimes in one-shot mode.")
    parser.add_argument(
        "--until-stopped",
        action="store_true",
        help="Keep gently pulsing every --interval seconds with a Stop Buzzer popup until manually dismissed.",
    )
    parser.add_argument("--interval", type=float, default=3.5, help="Seconds between pulses in --until-stopped mode.")
    parser.add_argument(
        "--max-minutes",
        type=float,
        default=0.0,
        help="Optional auto-stop safety cap in minutes (0 = keep buzzing until manually stopped).",
    )
    parser.add_argument("--silent", action="store_true", help="Synthesize/log only without playing sound.")
    args = parser.parse_args(argv)
    if args.until_stopped:
        ring_until_stopped(
            args.kind,
            message=args.message,
            volume=args.volume,
            interval_s=args.interval,
            max_minutes=args.max_minutes,
            silent=args.silent,
        )
    else:
        ring_buzzer(args.kind, message=args.message, volume=args.volume, repeats=args.repeats, silent=args.silent)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
