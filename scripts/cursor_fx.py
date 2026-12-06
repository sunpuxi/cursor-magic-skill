#!/usr/bin/env python3
"""Launch or stop a lightweight, click-through desktop cursor effects overlay (macOS & Windows).

Effects included:
- Star / Sakura particle trail following mouse movement
- Spring-physics Pet Follower (uses your generated cursor mascot PNG, sleeps with Zzz when idle)
- Click Fireworks bursting on mouse clicks
"""

from __future__ import annotations

import argparse
import os
import platform
import signal
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
STATE_DIR = SKILL_ROOT / ".runtime"
PID_FILE = STATE_DIR / "fx_overlay.pid"
MAC_SWIFT_SRC = SCRIPT_DIR / "macos_fx.swift"
MAC_BIN = STATE_DIR / "macos_fx_bin"


def _stop_existing() -> bool:
    if not PID_FILE.exists():
        return False
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
        os.kill(pid, signal.SIGTERM)
        PID_FILE.unlink(missing_ok=True)
        return True
    except (ValueError, ProcessLookupError, PermissionError):
        PID_FILE.unlink(missing_ok=True)
        return False


def _ensure_macos_binary() -> Path:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    need_build = (not MAC_BIN.exists()) or (MAC_SWIFT_SRC.stat().st_mtime > MAC_BIN.stat().st_mtime)
    if need_build:
        print("Compiling native macOS 60fps overlay (one-time)...")
        subprocess.run(
            [
                "swiftc",
                "-O",
                "-module-cache-path",
                "/tmp/swift_mod_cache",
                str(MAC_SWIFT_SRC),
                "-o",
                str(MAC_BIN),
                "-framework",
                "AppKit",
            ],
            check=True,
        )
    return MAC_BIN


def _run_windows_overlay(trail: str, pet_image: str | None, pet_size: int, no_pet: bool, no_firework: bool) -> int:
    """Lightweight click-through tkinter canvas overlay for Windows (zero extra dependencies)."""
    import ctypes
    import math
    import random
    import time
    import tkinter as tk

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    user32 = ctypes.windll.user32
    root = tk.Tk()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{sw}x{sh}+0+0")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    transparent_key = "#010101"
    root.config(bg=transparent_key)
    root.attributes("-transparentcolor", transparent_key)

    canvas = tk.Canvas(root, width=sw, height=sh, bg=transparent_key, highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    # Make window click-through (WS_EX_LAYERED | WS_EX_TRANSPARENT)
    root.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    GWL_EXSTYLE = -20
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | 0x80000 | 0x20)

    pet_photo = None
    if not no_pet and pet_image and Path(pet_image).exists():
        try:
            from PIL import Image, ImageTk

            im = Image.open(pet_image).convert("RGBA").resize((pet_size, pet_size), Image.Resampling.LANCZOS)
            pet_photo = ImageTk.PhotoImage(im)
        except Exception:
            pet_photo = None

    particles: list[dict] = []
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    last_x, last_y = pt.x, pt.y
    pet_x, pet_y, pet_vx, pet_vy = float(pt.x + 34), float(pt.y + 34), 0.0, 0.0
    prev_down = False
    star_colors = ["#FFD166", "#FF6B9D", "#7BDFF2", "#C77DFF", "#FFFFFF"]
    sakura_colors = ["#FFB7C5", "#FF8FAB", "#FFD6E0", "#FFF0F3"]
    fw_colors = ["#FF5C8A", "#FFD166", "#4CC9F0", "#A8E6CF", "#C77DFF"]

    def tick() -> None:
        nonlocal last_x, last_y, pet_x, pet_y, pet_vx, pet_vy, prev_down
        user32.GetCursorPos(ctypes.byref(pt))
        mx, my = pt.x, pt.y

        if trail != "off" and math.hypot(mx - last_x, my - last_y) >= 8:
            palette = sakura_colors if trail == "sakura" else star_colors
            particles.append({
                "x": float(mx), "y": float(my),
                "vx": random.uniform(-1.2, 1.2),
                "vy": random.uniform(0.5, 1.4) if trail == "sakura" else random.uniform(-1.0, 1.0),
                "r": random.uniform(3.5, 6.5),
                "life": 1.0, "decay": 0.03,
                "color": random.choice(palette),
            })
            last_x, last_y = mx, my

        is_down = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
        if is_down and not prev_down and not no_firework:
            for i in range(18):
                a = (math.pi * 2 * i) / 18 + random.uniform(-0.2, 0.2)
                sp = random.uniform(2.5, 5.5)
                particles.append({
                    "x": float(mx), "y": float(my),
                    "vx": math.cos(a) * sp, "vy": math.sin(a) * sp,
                    "r": random.uniform(3.0, 5.0),
                    "life": 1.0, "decay": 0.035,
                    "color": random.choice(fw_colors),
                })
        prev_down = is_down

        canvas.delete("all")
        alive = []
        for p in particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] -= p["decay"]
            if p["life"] > 0:
                r = p["r"] * p["life"]
                canvas.create_oval(p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r, fill=p["color"], outline="")
                alive.append(p)
        particles[:] = alive

        if pet_photo is not None:
            pet_vx = (pet_vx + (mx + 34 - pet_x) * 0.1) * 0.78
            pet_vy = (pet_vy + (my + 34 - pet_y) * 0.1) * 0.78
            pet_x += pet_vx
            pet_y += pet_vy
            canvas.create_image(pet_x, pet_y, image=pet_photo)

        root.after(16, tick)

    root.after(16, tick)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Desktop click-through cursor effects overlay.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="Start the desktop cursor effects overlay")
    p_start.add_argument("--pack-dir", default="", help="Generated cursor pack directory (auto-loads png/pet.png)")
    p_start.add_argument("--pet-image", default="", help="Explicit PNG path for the pet follower")
    p_start.add_argument("--pet-size", type=int, default=52, help="Pet follower size in points/px (default: 52)")
    p_start.add_argument(
        "--trail",
        choices=["off", "star", "sakura", "ribbon", "bubble", "snow", "coin"],
        default="off",
        help="Trail style (default: off)",
    )
    p_start.add_argument(
        "--click-fx",
        choices=["off", "firework", "ripple", "merit"],
        default="off",
        help="Click effect style (default: off)",
    )
    p_start.add_argument("--pet", action="store_true", help="Enable spring-physics pet follower")
    p_start.add_argument("--firework", action="store_true", help="Alias for --click-fx firework")
    p_start.add_argument("--background", action="store_true", help="Detach and run in background (stop with `cursor_fx.py stop`)")

    sub.add_parser("stop", help="Stop any running background desktop overlay")

    args = parser.parse_args()
    host = platform.system().lower()

    if args.command == "stop":
        if _stop_existing():
            print("Stopped desktop cursor effects overlay.")
        else:
            print("No running desktop overlay found.")
        return 0

    pet_image = args.pet_image
    if not pet_image and args.pack_dir:
        pack_png = Path(args.pack_dir).expanduser().resolve() / "png"
        for fname in ("pet.png", "normal.png"):
            candidate = pack_png / fname
            if candidate.exists():
                pet_image = str(candidate)
                break

    click_fx = "firework" if args.firework and args.click_fx == "off" else args.click_fx
    # If user didn't pick any specific effect, default to pet follower only (clean, not cluttered)
    pet_on = args.pet or (args.trail == "off" and click_fx == "off")

    _stop_existing()
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    if host == "darwin":
        binary = _ensure_macos_binary()
        cmd = [str(binary), "--trail", args.trail, "--click-fx", click_fx, "--pet-size", str(args.pet_size)]
        if pet_image:
            cmd.extend(["--pet-image", pet_image])
        if pet_on:
            cmd.append("--pet")

        if args.background:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            PID_FILE.write_text(str(proc.pid), encoding="utf-8")
            print(f"Started macOS desktop overlay in background (PID {proc.pid}). Click ✨ in the top menu bar to toggle effects, or run `cursor_fx.py stop`.")
            return 0

        print("Running macOS desktop cursor effects overlay (click ✨ in menu bar to toggle, or Ctrl+C to stop)...")
        return subprocess.call(cmd)

    if host == "windows":
        return _run_windows_overlay(args.trail, pet_image or None, args.pet_size, not pet_on, click_fx == "off")

    print(f"Desktop overlay is currently supported on macOS and Windows (detected: {host}).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
