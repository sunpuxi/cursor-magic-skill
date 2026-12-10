#!/usr/bin/env python3
"""Launch or stop a lightweight, click-through desktop cursor effects overlay (macOS & Windows).

Full feature parity on both macOS and Windows:
- 6 Trails: star, sakura, ribbon (rainbow), bubble, snow, coin
- 3 Click FX: firework, ripple, merit (功德+1 floating text)
- Spring-physics Pet Follower (sleeps with Zzz when idle)
"""

from __future__ import annotations

import argparse
import colorsys
import math
import os
import platform
import random
import signal
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
STATE_DIR = SKILL_ROOT / ".runtime"
PID_FILE = STATE_DIR / "fx_overlay.pid"
MAC_SWIFT_SRC = SCRIPT_DIR / "macos_fx.swift"
MAC_BIN = STATE_DIR / "macos_fx_bin"


def _stop_existing() -> bool:
    stopped = False
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text(encoding="utf-8").strip())
            if platform.system().lower() == "windows":
                subprocess.run(
                    ["taskkill", "/F", "/PID", str(pid)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            else:
                os.kill(pid, signal.SIGTERM)
            stopped = True
        except (ValueError, ProcessLookupError, PermissionError, OSError):
            pass
        PID_FILE.unlink(missing_ok=True)

    # Safety net on macOS: ensure no orphaned overlay process remains on any display
    if platform.system().lower() == "darwin":
        res = subprocess.run(
            ["pkill", "-x", "macos_fx_bin"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if res.returncode == 0:
            stopped = True
    return stopped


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


def _hsv_hex(h: float, s: float = 0.78, v: float = 1.0) -> str:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


def _enable_windows_dpi_awareness() -> None:
    import ctypes

    try:
        # PROCESS_PER_MONITOR_DPI_AWARE = 2
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _run_windows_overlay(
    trail: str,
    click_fx: str,
    pet_image: str | None,
    pet_size: int,
    pet_enabled: bool,
) -> int:
    """Click-through transparent Windows overlay with full FX parity & DPI awareness."""
    import ctypes
    import tkinter as tk

    _enable_windows_dpi_awareness()

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    user32 = ctypes.windll.user32
    # Cover full virtual desktop across monitors
    vx = user32.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
    vy = user32.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
    vw = user32.GetSystemMetrics(78)  # SM_CXVIRTUALSCREEN
    vh = user32.GetSystemMetrics(79)  # SM_CYVIRTUALSCREEN

    root = tk.Tk()
    if vw <= 0 or vh <= 0:
        vx, vy = 0, 0
        vw, vh = root.winfo_screenwidth(), root.winfo_screenheight()

    root.geometry(f"{vw}x{vh}+{vx}+{vy}")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    transparent_key = "#010101"
    root.config(bg=transparent_key)
    root.attributes("-transparentcolor", transparent_key)

    canvas = tk.Canvas(root, width=vw, height=vh, bg=transparent_key, highlightthickness=0)
    canvas.pack(fill="both", expand=True)

    # Make window click-through (WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW)
    root.update_idletasks()
    hwnd = user32.GetParent(root.winfo_id())
    if not hwnd:
        hwnd = root.winfo_id()
    GWL_EXSTYLE = -20
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | 0x80000 | 0x20 | 0x80)

    pet_photo = None
    if pet_enabled and pet_image and Path(pet_image).exists():
        try:
            from PIL import Image, ImageTk

            im = Image.open(pet_image).convert("RGBA").resize((pet_size, pet_size), Image.Resampling.LANCZOS)
            # Crisp alpha cutout to avoid dark fringe on Windows color-key transparency
            px = im.load()
            for y in range(im.height):
                for x in range(im.width):
                    r, g, b, a = px[x, y]
                    if a < 110:
                        px[x, y] = (1, 1, 1, 0)
                    else:
                        px[x, y] = (r, g, b, 255)
            pet_photo = ImageTk.PhotoImage(im)
        except Exception:
            pet_photo = None

    particles: list[dict] = []
    ribbon: list[dict] = []
    ripples: list[dict] = []
    float_texts: list[dict] = []
    const_nodes: list[dict] = []
    stamps: list[dict] = []
    hexagrams: list[dict] = []
    minimal_ticks: list[dict] = []
    minimal_pulses: list[dict] = []

    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    mx0, my0 = pt.x - vx, pt.y - vy
    last_spawn_x, last_spawn_y = mx0, my0
    last_mouse_x, last_mouse_y = mx0, my0
    halo_x, halo_y = float(mx0), float(my0)
    last_move_ts = time.monotonic()
    last_zzz_ts = 0.0
    pet_x, pet_y, pet_vx, pet_vy = float(mx0 + 34), float(my0 + 34), 0.0, 0.0
    prev_down = False
    ribbon_hue = 0.0
    merit_idx = 0

    star_colors = ["#FFD166", "#FF6B9D", "#7BDFF2", "#C77DFF", "#FFFFFF"]
    sakura_colors = ["#FFB7C5", "#FF8FAB", "#FFD6E0", "#FFF0F3"]
    bubble_colors = ["#8FD9FF", "#FFB3E0", "#C2FAD8", "#D1C2FF"]
    fw_colors = ["#FF5C8A", "#FFD166", "#4CC9F0", "#A8E6CF", "#C77DFF", "#FF9F1C"]
    merit_phrases = ["功德 +1", "暴富 +1", "好运 +1", "摸鱼 +1", "开心 +1"]
    merit_colors = ["#FF942E", "#FF6194", "#2EC28F", "#7385FF"]
    stamp_phrases = ["已 阅", "准 奏", "驳 回", "准予下班", "禁止蕉绿"]
    tarot_phrases = ["✦ 水逆退散 ✦", "✦ 今日大吉 ✦", "✦ 好运暴击 ✦", "✦ 桃花 +1 ✦", "✦ 财运亨通 ✦", "✦ 万事顺遂 ✦"]
    stamp_idx = 0
    tarot_idx = 0

    def spawn_trail(x: float, y: float) -> None:
        if trail == "star":
            for _ in range(2):
                particles.append({
                    "kind": "star",
                    "x": x + random.uniform(-5, 5), "y": y + random.uniform(-5, 5),
                    "vx": random.uniform(-1.0, 1.0), "vy": random.uniform(-1.0, 1.0),
                    "r": random.uniform(4.0, 7.5), "rot": random.uniform(0, 6.28),
                    "vrot": random.uniform(-0.14, 0.14), "life": 1.0, "decay": 0.032,
                    "color": random.choice(star_colors),
                })
        elif trail == "sakura":
            particles.append({
                "kind": "sakura",
                "x": x + random.uniform(-5, 5), "y": y + random.uniform(-5, 5),
                "vx": random.uniform(-1.2, 1.2), "vy": random.uniform(0.6, 1.6),
                "r": random.uniform(5.0, 8.5), "rot": random.uniform(0, 6.28),
                "vrot": random.uniform(-0.12, 0.12), "life": 1.0, "decay": 0.018,
                "color": random.choice(sakura_colors),
            })
        elif trail == "bubble":
            particles.append({
                "kind": "bubble",
                "x": x + random.uniform(-6, 6), "y": y + random.uniform(-6, 6),
                "vx": random.uniform(-0.8, 0.8), "vy": random.uniform(-1.8, -0.8),
                "r": random.uniform(6.0, 12.0), "rot": 0.0, "vrot": 0.0,
                "life": 1.0, "decay": 0.018, "color": random.choice(bubble_colors),
            })
        elif trail == "snow":
            particles.append({
                "kind": "snow",
                "x": x + random.uniform(-8, 8), "y": y + random.uniform(-4, 4),
                "vx": random.uniform(-0.7, 0.7), "vy": random.uniform(0.7, 1.7),
                "r": random.uniform(5.0, 8.5), "rot": random.uniform(0, 3.14),
                "vrot": random.uniform(-0.06, 0.06), "life": 1.0, "decay": 0.016,
                "color": "#DCF2FF",
            })
        elif trail == "coin":
            particles.append({
                "kind": "coin",
                "x": x + random.uniform(-6, 6), "y": y,
                "vx": random.uniform(-1.5, 1.5), "vy": random.uniform(-3.0, -1.5),
                "r": random.uniform(7.0, 9.5), "rot": 0.0, "vrot": 0.24,
                "life": 1.0, "decay": 0.022, "color": "#FFCC29",
            })
        elif trail == "ember":
            for _ in range(2):
                particles.append({
                    "kind": "ember",
                    "x": x + random.uniform(-5, 5), "y": y + random.uniform(-5, 5),
                    "vx": random.uniform(-1.3, 1.3), "vy": random.uniform(-2.0, -0.6),
                    "r": random.uniform(2.5, 5.2), "rot": 0.0, "vrot": 0.0,
                    "life": 1.0, "decay": 0.032, "color": random.choice(["#FF6B1F", "#FFAD2E", "#FF3D2E"]),
                })
        elif trail == "matrix":
            float_texts.append({
                "x": x + random.uniform(-8, 8), "y": y,
                "text": random.choice(["0", "1", "0", "1", ">", "_"]),
                "life": 1.0, "color": "#2EEB75", "size": 12, "fall": True,
            })
        elif trail == "lightning":
            particles.append({
                "kind": "spark", "x": x + random.uniform(-8, 8), "y": y + random.uniform(-8, 8),
                "vx": random.uniform(-2.2, 2.2), "vy": random.uniform(-2.2, 2.2),
                "r": random.uniform(2.5, 4.5), "rot": 0.0, "vrot": 0.0,
                "life": 1.0, "decay": 0.08, "color": random.choice(["#38D9FF", "#AE7BFF", "#FFFFFF"]),
            })
        elif trail == "dots":
            particles.append({
                "kind": "dot", "x": x, "y": y,
                "vx": 0.0, "vy": 0.0, "r": 3.5, "rot": 0.0, "vrot": 0.0,
                "life": 1.0, "decay": 0.07, "color": "#334155",
            })
        elif trail == "constellation":
            const_nodes.append({
                "x": x + random.uniform(-10, 10), "y": y + random.uniform(-10, 10),
                "vx": random.uniform(-0.22, 0.22), "vy": random.uniform(-0.22, 0.22),
                "r": random.uniform(3.5, 6.2), "life": 1.0,
                "color": random.choice(["#FDE047", "#C084FC", "#F5F3FF"]),
            })
            if len(const_nodes) > 28:
                del const_nodes[:-28]

    def spawn_click(x: float, y: float) -> None:
        nonlocal merit_idx, stamp_idx, tarot_idx
        if click_fx == "ring":
            ripples.append({"x": x, "y": y, "r": 3.0, "max_r": 22.0, "life": 1.0, "color": "#1E293B", "minimal": True})
        elif click_fx == "ticks":
            minimal_ticks.append({"x": x, "y": y, "life": 1.0})
        elif click_fx == "pulse":
            minimal_pulses.append({"x": x, "y": y, "life": 1.0})
        elif click_fx == "firework":
            for i in range(20):
                a = (math.pi * 2 * i) / 20 + random.uniform(-0.2, 0.2)
                sp = random.uniform(2.4, 5.8)
                particles.append({
                    "kind": "spark", "x": x, "y": y,
                    "vx": math.cos(a) * sp, "vy": math.sin(a) * sp,
                    "r": random.uniform(2.8, 5.2), "rot": 0.0, "vrot": 0.0,
                    "life": 1.0, "decay": random.uniform(0.024, 0.036),
                    "color": random.choice(fw_colors),
                })
        elif click_fx == "ripple":
            ripples.append({"x": x, "y": y, "r": 6.0, "max_r": 46.0, "life": 1.0, "color": "#4CB8FF"})
            ripples.append({"x": x, "y": y, "r": 2.0, "max_r": 30.0, "life": 0.85, "color": "#FF73AD"})
        elif click_fx == "merit":
            phrase = merit_phrases[merit_idx % len(merit_phrases)]
            color = merit_colors[merit_idx % len(merit_colors)]
            merit_idx += 1
            float_texts.append({"x": x, "y": y - 16, "text": phrase, "life": 1.0, "color": color, "size": 14})
        elif click_fx == "target":
            ripples.append({"x": x, "y": y, "r": 4.0, "max_r": 38.0, "life": 0.9, "color": "#22D3EE"})
            ripples.append({"x": x, "y": y, "r": 2.0, "max_r": 22.0, "life": 0.9, "color": "#FF3B60"})
        elif click_fx == "bagua":
            ripples.append({"x": x, "y": y, "r": 12.0, "max_r": 62.0, "life": 1.0, "color": "#FBBF24"})
            ripples.append({"x": x, "y": y, "r": 6.0, "max_r": 38.0, "life": 1.0, "color": "#FDE68A"})
        elif click_fx == "tribulation":
            ripples.append({"x": x, "y": y, "r": 6.0, "max_r": 54.0, "life": 1.0, "color": "#C084FC"})
            float_texts.append({"x": x, "y": y - 18, "text": random.choice(["修为 +100", "渡劫成功", "御剑飞升"]), "life": 1.0, "color": "#FBBF24", "size": 14})
        elif click_fx == "stamp":
            txt = stamp_phrases[stamp_idx % len(stamp_phrases)]
            stamp_idx += 1
            stamps.append({"x": x, "y": y, "text": txt, "life": 1.0})
        elif click_fx == "tarot":
            hexagrams.append({"x": x, "y": y, "life": 1.0, "rot": random.uniform(0, 1.0)})
            fortune = tarot_phrases[tarot_idx % len(tarot_phrases)]
            tarot_idx += 1
            float_texts.append({"x": x, "y": y - 20, "text": fortune, "life": 1.0, "color": "#C084FC", "size": 13})

    def tick() -> None:
        nonlocal last_spawn_x, last_spawn_y, last_mouse_x, last_mouse_y, halo_x, halo_y
        nonlocal last_move_ts, last_zzz_ts, pet_x, pet_y, pet_vx, pet_vy, prev_down, ribbon_hue

        now = time.monotonic()
        user32.GetCursorPos(ctypes.byref(pt))
        mx, my = float(pt.x - vx), float(pt.y - vy)

        halo_x += (mx - halo_x) * 0.28
        halo_y += (my - halo_y) * 0.28

        if math.hypot(mx - last_mouse_x, my - last_mouse_y) > 0.6:
            last_mouse_x, last_mouse_y = mx, my
            last_move_ts = now
            if trail in ("ribbon", "sword", "ink", "hairline"):
                ribbon_hue = (ribbon_hue + 0.018) % 1.0
                ribbon.append({"x": mx, "y": my, "life": 1.0, "hue": ribbon_hue})
                max_pts = 14 if trail == "hairline" else 22
                if len(ribbon) > max_pts:
                    del ribbon[:-max_pts]

        min_dist = 24.0 if trail == "constellation" else (14.0 if trail == "dots" else (18.0 if trail in ("bubble", "coin") else 9.0))
        if trail not in ("off", "ribbon", "hairline", "halo") and math.hypot(mx - last_spawn_x, my - last_spawn_y) >= min_dist:
            spawn_trail(mx, my)
            last_spawn_x, last_spawn_y = mx, my

        is_down = bool(user32.GetAsyncKeyState(0x01) & 0x8000)
        if is_down and not prev_down and click_fx != "off":
            spawn_click(mx, my)
        prev_down = is_down

        canvas.delete("all")

        # 0.5 Minimalist soft halo
        if trail == "halo":
            r_h = 15.0
            canvas.create_oval(halo_x - r_h, halo_y - r_h, halo_x + r_h, halo_y + r_h, fill="", outline="#CBD5E1", width=1.4)

        # 1. Ribbon trail
        alive_ribbon = []
        r_decay = 0.085 if trail == "hairline" else 0.05
        for rpt in ribbon:
            rpt["life"] -= r_decay
            if rpt["life"] > 0:
                alive_ribbon.append(rpt)
        ribbon[:] = alive_ribbon
        for i in range(1, len(ribbon)):
            a, b = ribbon[i - 1], ribbon[i]
            if trail == "hairline":
                canvas.create_line(a["x"], a["y"], b["x"], b["y"], fill="#FFFFFF", width=3.0, capstyle=tk.ROUND)
                canvas.create_line(a["x"], a["y"], b["x"], b["y"], fill="#1E293B", width=max(1.0, b["life"] * 1.6), capstyle=tk.ROUND)
                continue
            if trail == "sword":
                col = "#2DD4BF"
            elif trail == "ink":
                col = "#1E222D"
            else:
                col = _hsv_hex(b["hue"])
            canvas.create_line(
                a["x"], a["y"], b["x"], b["y"],
                fill=col,
                width=max(1.5, b["life"] * (11.0 if trail in ("sword", "ink") else 8.5)),
                capstyle=tk.ROUND,
            )

        # 1.2 Constellation graph, Tarot hexagrams & Red stamps
        alive_cn = []
        for nd in const_nodes:
            nd["x"] += nd["vx"]
            nd["y"] += nd["vy"]
            nd["life"] -= 0.016
            if nd["life"] > 0:
                alive_cn.append(nd)
        const_nodes[:] = alive_cn
        for i in range(len(const_nodes)):
            for j in range(i + 1, len(const_nodes)):
                a, b = const_nodes[i], const_nodes[j]
                if math.hypot(a["x"] - b["x"], a["y"] - b["y"]) < 96.0:
                    canvas.create_line(a["x"], a["y"], b["x"], b["y"], fill="#FDE68A", width=1.2)
        for nd in const_nodes:
            r = nd["r"]
            canvas.create_oval(nd["x"] - r, nd["y"] - r, nd["x"] + r, nd["y"] + r, fill=nd["color"], outline="")

        alive_hx = []
        for h in hexagrams:
            h["life"] -= 0.022
            h["rot"] -= 0.03
            if h["life"] > 0:
                r = 16.0 + (1.0 - h["life"]) * 42.0
                canvas.create_oval(h["x"] - r, h["y"] - r, h["x"] + r, h["y"] + r, outline="#C084FC", width=1.6)
                for off in (0.0, math.pi):
                    pts = []
                    for k in range(3):
                        ang = h["rot"] + off + k * (2.0 * math.pi / 3.0)
                        pts.extend([h["x"] + math.cos(ang) * r * 0.9, h["y"] + math.sin(ang) * r * 0.9])
                    canvas.create_polygon(pts, fill="", outline="#FBBF24", width=1.8)
                alive_hx.append(h)
        hexagrams[:] = alive_hx

        alive_st = []
        for s in stamps:
            s["life"] -= 0.018
            if s["life"] > 0:
                w = 80 if len(s["text"]) >= 4 else 60
                h = 34
                canvas.create_rectangle(s["x"] - w / 2, s["y"] - h / 2, s["x"] + w / 2, s["y"] + h / 2, fill="#FFF5F5", outline="#DC2626", width=2.6)
                canvas.create_rectangle(s["x"] - w / 2 + 3, s["y"] - h / 2 + 3, s["x"] + w / 2 - 3, s["y"] + h / 2 - 3, outline="#DC2626", width=1.0)
                canvas.create_text(s["x"], s["y"], text=s["text"], fill="#DC2626", font=("Microsoft YaHei UI", 13, "bold"))
                alive_st.append(s)
        stamps[:] = alive_st

        # 2. Ripples & minimalist click bursts
        alive_ripples = []
        for rp in ripples:
            rp["life"] -= 0.068 if rp.get("minimal") else 0.04
            if rp["life"] > 0:
                r = rp["max_r"] * (1.0 - rp["life"] * rp["life"])
                if rp.get("minimal"):
                    canvas.create_oval(rp["x"] - r, rp["y"] - r, rp["x"] + r, rp["y"] + r, outline="#FFFFFF", width=2.4)
                    canvas.create_oval(rp["x"] - r, rp["y"] - r, rp["x"] + r, rp["y"] + r, outline=rp["color"], width=1.2)
                else:
                    canvas.create_oval(
                        rp["x"] - r, rp["y"] - r, rp["x"] + r, rp["y"] + r,
                        outline=rp["color"], width=max(1.0, rp["life"] * 2.8),
                    )
                alive_ripples.append(rp)
        ripples[:] = alive_ripples

        alive_ticks = []
        for tk_fx in minimal_ticks:
            tk_fx["life"] -= 0.075
            if tk_fx["life"] > 0:
                prog = 1.0 - tk_fx["life"]
                r0 = 4.5 + prog * 10.0
                r1 = r0 + 6.5 * tk_fx["life"] + 2.0
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    x0, y0 = tk_fx["x"] + dx * r0, tk_fx["y"] + dy * r0
                    x1, y1 = tk_fx["x"] + dx * r1, tk_fx["y"] + dy * r1
                    canvas.create_line(x0, y0, x1, y1, fill="#FFFFFF", width=2.8, capstyle=tk.ROUND)
                    canvas.create_line(x0, y0, x1, y1, fill="#1E293B", width=1.4, capstyle=tk.ROUND)
                alive_ticks.append(tk_fx)
        minimal_ticks[:] = alive_ticks

        alive_pulses = []
        for mp in minimal_pulses:
            mp["life"] -= 0.062
            if mp["life"] > 0:
                r = 3.5 + (1.0 - mp["life"]) * 19.0
                canvas.create_oval(mp["x"] - r, mp["y"] - r, mp["x"] + r, mp["y"] + r, outline="#FFFFFF", width=2.2)
                canvas.create_oval(mp["x"] - r, mp["y"] - r, mp["x"] + r, mp["y"] + r, outline="#1E293B", width=1.1)
                if mp["life"] > 0.45:
                    dr = 3.6 * ((mp["life"] - 0.45) / 0.55) + 0.8
                    canvas.create_oval(mp["x"] - dr, mp["y"] - dr, mp["x"] + dr, mp["y"] + dr, fill="#1E293B", outline="#FFFFFF", width=1.0)
                alive_pulses.append(mp)
        minimal_pulses[:] = alive_pulses

        # 3. Particles
        alive_p = []
        for p in particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["rot"] += p["vrot"]
            k = p["kind"]
            if k == "spark":
                p["vx"] *= 0.94
                p["vy"] = p["vy"] * 0.94 + 0.11
            elif k in ("sakura", "snow"):
                p["vx"] += math.sin(now * 4.0 + p["rot"]) * 0.03
            elif k == "bubble":
                p["vx"] += math.sin(now * 3.0 + p["r"]) * 0.03
            elif k == "coin":
                p["vy"] += 0.16
            p["life"] -= p["decay"]
            if p["life"] <= 0:
                continue

            x, y, r = p["x"], p["y"], p["r"] * (0.45 + p["life"] * 0.55)
            if k == "star":
                pts = []
                for i in range(4):
                    a1 = p["rot"] + i * math.pi / 2
                    a2 = a1 + math.pi / 4
                    pts.extend([x + math.cos(a1) * r, y + math.sin(a1) * r])
                    pts.extend([x + math.cos(a2) * r * 0.35, y + math.sin(a2) * r * 0.35])
                canvas.create_polygon(pts, fill=p["color"], outline="")
            elif k == "sakura":
                canvas.create_oval(x - r, y - r * 0.6, x + r, y + r * 0.6, fill=p["color"], outline="")
            elif k == "bubble":
                rb = p["r"]
                canvas.create_oval(x - rb, y - rb, x + rb, y + rb, outline=p["color"], width=1.6)
                canvas.create_oval(x - rb * 0.45, y - rb * 0.45, x - rb * 0.15, y - rb * 0.15, fill="#FFFFFF", outline="")
            elif k == "snow":
                for i in range(3):
                    a = p["rot"] + i * math.pi / 3
                    canvas.create_line(
                        x - math.cos(a) * r, y - math.sin(a) * r,
                        x + math.cos(a) * r, y + math.sin(a) * r,
                        fill=p["color"], width=1.6,
                    )
            elif k == "coin":
                w = max(2.2, abs(math.cos(p["rot"])) * p["r"])
                h = p["r"]
                canvas.create_oval(x - w, y - h, x + w, y + h, fill=p["color"], outline="#C47A0D", width=1.5)
            elif k == "dot":
                rd = max(0.8, p["r"] * p["life"])
                canvas.create_oval(x - rd, y - rd, x + rd, y + rd, fill=p["color"], outline="#FFFFFF", width=1.0)
            else:
                canvas.create_oval(x - r, y - r, x + r, y + r, fill=p["color"], outline="")
            alive_p.append(p)
        particles[:] = alive_p

        # 4. Pet follower
        if pet_photo is not None:
            pet_vx = (pet_vx + (mx + 34 - pet_x) * 0.09) * 0.78
            pet_vy = (pet_vy + (my + 34 - pet_y) * 0.09) * 0.78
            pet_x += pet_vx
            pet_y += pet_vy
            speed = math.hypot(pet_vx, pet_vy)
            is_idle = (now - last_move_ts) > 1.5 and speed < 0.4
            bob = math.sin(now * 3.8) * 2.0 if is_idle else math.sin(now * 18.0) * min(4.0, speed * 0.5)
            canvas.create_image(pet_x, pet_y + bob, image=pet_photo)
            if is_idle and (now - last_zzz_ts) > 0.9:
                last_zzz_ts = now
                float_texts.append({"x": pet_x + 18, "y": pet_y - 22, "text": "z", "life": 1.0, "color": "#FF6B9D", "size": 11})

        # 5. Floating texts (功德+1 / Matrix / Zzz)
        alive_t = []
        for t in float_texts:
            if t.get("fall"):
                t["y"] += 1.5
                t["life"] -= 0.03
            else:
                t["y"] -= 1.0 if t["size"] > 12 else 0.55
                t["life"] -= 0.02
            if t["life"] > 0:
                canvas.create_text(
                    t["x"], t["y"], text=t["text"], fill=t["color"],
                    font=("Microsoft YaHei UI", t["size"], "bold"),
                )
                alive_t.append(t)
        float_texts[:] = alive_t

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

    for cmd_name in ("start", "_win_daemon"):
        p = sub.add_parser(cmd_name, help="Start the desktop cursor effects overlay")
        p.add_argument("--pack-dir", default="", help="Generated cursor pack directory (auto-loads png/pet.png)")
        p.add_argument("--pet-image", default="", help="Explicit PNG path for the pet follower")
        p.add_argument("--pet-size", type=int, default=52, help="Pet follower size in points/px (default: 52)")
        p.add_argument(
            "--trail",
            choices=["off", "hairline", "dots", "halo", "star", "sakura", "ribbon", "bubble", "snow", "coin", "lightning", "ember", "matrix", "sword", "ink", "constellation"],
            default="off",
            help="Trail style (default: off)",
        )
        p.add_argument(
            "--click-fx",
            choices=["off", "ring", "ticks", "pulse", "firework", "ripple", "merit", "target", "bagua", "tribulation", "stamp", "tarot"],
            default="off",
            help="Click effect style (default: off)",
        )
        p.add_argument("--pet", action="store_true", help="Enable spring-physics pet follower")
        p.add_argument("--firework", action="store_true", help="Alias for --click-fx firework")
        p.add_argument("--background", action="store_true", help="Detach and run in background (stop with `cursor_fx.py stop`)")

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
    pet_on = args.pet or (args.trail == "off" and click_fx == "off")

    if args.command == "_win_daemon":
        return _run_windows_overlay(args.trail, click_fx, pet_image or None, args.pet_size, pet_on)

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
            print(f"Started macOS desktop overlay in background (PID {proc.pid}).")
            return 0

        print("Running macOS desktop cursor effects overlay (click ✨ in menu bar to toggle, or Ctrl+C to stop)...")
        return subprocess.call(cmd)

    if host == "windows":
        if args.background:
            cmd = [
                sys.executable,
                str(Path(__file__).resolve()),
                "_win_daemon",
                "--trail",
                args.trail,
                "--click-fx",
                click_fx,
                "--pet-size",
                str(args.pet_size),
            ]
            if pet_image:
                cmd.extend(["--pet-image", pet_image])
            if pet_on:
                cmd.append("--pet")
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
            PID_FILE.write_text(str(proc.pid), encoding="utf-8")
            print(f"Started Windows desktop overlay in background (PID {proc.pid}).")
            return 0
        return _run_windows_overlay(args.trail, click_fx, pet_image or None, args.pet_size, pet_on)

    print(f"Desktop overlay is currently supported on macOS and Windows (detected: {host}).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
