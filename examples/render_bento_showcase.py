#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "pillow>=10.0.0",
# ]
# ///
"""Render a 6-panel Bento Grid animated showcase:
1) assets/showcase_bento.gif (3x2 horizontal, 900x560, for GitHub README)
2) output/xhs_bento_vertical.mp4 (2x3 vertical, 720x960, for Xiaohongshu Live Photo / Reel)
"""

from __future__ import annotations

import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from image_ops import render_sticker_canvas
from preset_library import PRESETS_BY_ID


def load_font(sz: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = "/System/Library/Fonts/PingFang.ttc"
    if Path(p).exists():
        try:
            return ImageFont.truetype(p, sz, index=2 if bold else 0)
        except Exception:
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def get_cursor(pid: str, sz: int = 38) -> Image.Image:
    p = PRESETS_BY_ID[pid]
    st = render_sticker_canvas(
        p.render(256),
        canvas_size=128,
        content_scale=0.80,
        outline_px=p.outline,
        pixel_art=p.pixel_art,
    )
    return st.resize((sz, sz), Image.Resampling.LANCZOS)


def vertical_gradient(w: int, h: int, top: Tuple[int, int, int], bot: Tuple[int, int, int]) -> Image.Image:
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        c = (
            int(top[0] + (bot[0] - top[0]) * t),
            int(top[1] + (bot[1] - top[1]) * t),
            int(top[2] + (bot[2] - top[2]) * t),
            255,
        )
        d.line([(0, y), (w, y)], fill=c)
    return im


def rounded_mask(w: int, h: int, r: int) -> Image.Image:
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


# === 6 Custom Themed Panel Backgrounds ===

def make_bg_approval(w: int, h: int) -> Image.Image:
    bg = vertical_gradient(w, h, (252, 249, 242), (245, 239, 226))
    d = ImageDraw.Draw(bg, "RGBA")
    f_card = load_font(12, True)
    # Subtle ledger lines
    for y in range(28, h, 26):
        d.line([(12, y), (w - 12, y)], fill=(214, 198, 174, 65), width=1)
    # Two office approval mini-cards
    cards = [
        (16, 28, int(w * 0.48), int(h * 0.50), "周末加班申请"),
        (int(w * 0.52), int(h * 0.36), w - 16, int(h * 0.78), "提前下班申请"),
    ]
    for x0, y0, x1, y1, title in cards:
        d.rounded_rectangle((x0, y0, x1, y1), radius=8, fill=(255, 255, 255, 220), outline=(214, 198, 174, 180), width=1)
        d.text((x0 + 10, y0 + 8), title, fill=(100, 82, 64, 210), font=f_card)
        d.line([(x0 + 10, y0 + 28), (x1 - 14, y0 + 28)], fill=(224, 212, 196, 180), width=2)
        d.line([(x0 + 10, y0 + 38), (x1 - 30, y0 + 38)], fill=(224, 212, 196, 150), width=2)
    return bg


def make_bg_xianxia(w: int, h: int) -> Image.Image:
    bg = vertical_gradient(w, h, (11, 22, 38), (22, 52, 68))
    d = ImageDraw.Draw(bg, "RGBA")
    # Crescent moon top-right
    mx, my = w - 42, 38
    d.ellipse((mx - 16, my - 16, mx + 16, my + 16), fill=(254, 249, 195, 215))
    d.ellipse((mx - 8, my - 20, mx + 20, my + 12), fill=(13, 28, 46, 255))
    # Layered ink mountain silhouettes at bottom
    m1 = [(0, h), (0, int(h * 0.72)), (int(w * 0.25), int(h * 0.56)), (int(w * 0.55), int(h * 0.74)), (int(w * 0.82), int(h * 0.58)), (w, int(h * 0.70)), (w, h)]
    m2 = [(0, h), (0, int(h * 0.82)), (int(w * 0.35), int(h * 0.68)), (int(w * 0.68), int(h * 0.80)), (w, int(h * 0.72)), (w, h)]
    d.polygon(m1, fill=(15, 35, 48, 210))
    d.polygon(m2, fill=(9, 20, 32, 235))
    return bg


def make_bg_tarot(w: int, h: int) -> Image.Image:
    bg = vertical_gradient(w, h, (19, 15, 44), (36, 24, 72))
    d = ImageDraw.Draw(bg, "RGBA")
    cx, cy = w // 2, h // 2
    # Subtle celestial astrolabe rings
    for r in (42, 74, 108):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(251, 191, 36, 36), width=1)
    rng = random.Random(101)
    for _ in range(28):
        sx, sy = rng.randint(8, w - 8), rng.randint(8, h - 8)
        d.ellipse((sx, sy, sx + 2, sy + 2), fill=(255, 255, 255, rng.randint(60, 160)))
    return bg


def make_bg_cyber(w: int, h: int) -> Image.Image:
    bg = vertical_gradient(w, h, (11, 15, 25), (18, 26, 44))
    d = ImageDraw.Draw(bg, "RGBA")
    for x in range(0, w, 26):
        d.line([(x, 0), (x, h)], fill=(34, 211, 238, 24), width=1)
    for y in range(0, h, 26):
        d.line([(0, y), (w, y)], fill=(34, 211, 238, 24), width=1)
    # Corner HUD brackets
    for (x, y, sx, sy) in [(12, 12, 1, 1), (w - 12, 12, -1, 1), (12, h - 12, 1, -1), (w - 12, h - 12, -1, -1)]:
        d.line([(x, y), (x + sx * 14, y)], fill=(34, 211, 238, 120), width=2)
        d.line([(x, y), (x, y + sy * 14)], fill=(34, 211, 238, 120), width=2)
    return bg


def make_bg_muyu(w: int, h: int) -> Image.Image:
    bg = vertical_gradient(w, h, (254, 249, 240), (247, 236, 218))
    d = ImageDraw.Draw(bg, "RGBA")
    cx, cy = w // 2, h // 2
    for r in (36, 68, 100):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(217, 119, 6, 36), width=1)
    return bg


def make_bg_sakura(w: int, h: int) -> Image.Image:
    bg = vertical_gradient(w, h, (255, 242, 247), (255, 224, 236))
    d = ImageDraw.Draw(bg, "RGBA")
    for bx, by, br in [(48, 44, 28), (w - 50, 62, 34), (w // 2, h - 42, 40)]:
        d.ellipse((bx - br, by - br, bx + br, by + br), fill=(255, 255, 255, 85))
    return bg


# === Per-Panel Animator ===

class PanelAnimator:
    def __init__(self, kind: str, w: int, h: int, click_frame: int, n_frames: int):
        self.kind = kind
        self.w = w
        self.h = h
        self.click_frame = click_frame
        self.n_frames = n_frames
        self.rng = random.Random(hash(kind) & 0xFFFF)
        self.f_cap = load_font(12, True)
        self.f_txt = load_font(14, True)

        builders = {
            "approval": (make_bg_approval, "imperial-seal", "批阅奏折 · 盖红章", False, (220, 38, 38)),
            "xianxia": (make_bg_xianxia, "flying-sword", "剑修飞升 · 剑气天雷", True, (45, 212, 191)),
            "tarot": (make_bg_tarot, "astrolabe", "占星塔罗 · 星座星阵", True, (192, 132, 252)),
            "cyber": (make_bg_cyber, "mecha-arrow", "赛博极客 · 闪电锁定", True, (34, 211, 238)),
            "muyu": (make_bg_muyu, "muyu", "功德打工 · 暴富+1", False, (217, 119, 6)),
            "sakura": (make_bg_sakura, "sakura", "樱花物语 · 花瓣烟花", False, (236, 72, 153)),
        }
        bg_fn, pid, self.label, self.dark, self.accent = builders[kind]
        self.base_bg = bg_fn(w, h)
        self.icon = get_cursor(pid, 38)

        self.ribbon: list = []
        self.particles: list = []
        self.nodes: list = []
        self.stamps: list = []
        self.baguas: list = []
        self.hexes: list = []
        self.bolts: list = []
        self.locks: list = []
        self.ripples: list = []
        self.texts: list = []
        self.last_pos = self._pos(0)

    def _pos(self, i: int) -> Tuple[float, float]:
        phase = {"approval": 0.0, "xianxia": 1.0, "tarot": 2.1, "cyber": 3.1, "muyu": 4.2, "sakura": 5.2}[self.kind]
        t = (i / self.n_frames) * math.pi * 2 + phase
        x = self.w * 0.50 + math.sin(t) * (self.w * 0.30)
        y = self.h * 0.46 + math.sin(2 * t) * (self.h * 0.22)
        return x, y

    def render_frame(self, i: int) -> Image.Image:
        mx, my = self._pos(i)
        fr = self.base_bg.copy()
        d = ImageDraw.Draw(fr, "RGBA")

        # Trail spawning
        if self.kind in ("approval", "xianxia"):
            self.ribbon.append([mx, my, 1.0])
            if len(self.ribbon) > 15:
                self.ribbon.pop(0)
            if self.kind == "approval" and i % 2 == 0:
                self.particles.append([mx + self.rng.uniform(-8, 8), my + self.rng.uniform(-8, 8), self.rng.uniform(-0.5, 0.5), self.rng.uniform(-0.4, 0.6), 2.2, 1.0, (245, 185, 45)])
        elif self.kind == "tarot" and i % 3 == 0:
            self.nodes.append([mx + self.rng.uniform(-10, 10), my + self.rng.uniform(-10, 10), self.rng.uniform(-0.18, 0.18), self.rng.uniform(-0.18, 0.18), 1.0, self.rng.choice([(253, 224, 71), (192, 132, 252), (245, 243, 255)])])
            if len(self.nodes) > 18:
                self.nodes.pop(0)
        elif self.kind == "cyber" and i % 2 == 0:
            lx, ly = self.last_pos
            pts = [(lx, ly)]
            for k in range(1, 4):
                t = k / 4.0
                pts.append((lx + (mx - lx) * t + self.rng.uniform(-7, 7), ly + (my - ly) * t + self.rng.uniform(-7, 7)))
            pts.append((mx, my))
            self.bolts.append([pts, 1.0, self.rng.choice([(34, 211, 238), (168, 85, 247)])])
        elif self.kind == "sakura":
            self.particles.append([mx + self.rng.uniform(-6, 6), my + self.rng.uniform(-6, 6), self.rng.uniform(-1.0, 1.0), self.rng.uniform(0.5, 1.4), self.rng.uniform(3.2, 5.2), 1.0, self.rng.choice([(255, 183, 197), (255, 143, 171), (255, 214, 224)])])

        # Trigger staggered climax click FX (twice per loop for lively energy)
        is_click = (i == self.click_frame) or (i == (self.click_frame + self.n_frames // 2) % self.n_frames)
        if is_click:
            if self.kind == "approval":
                txt = "准予下班" if i >= self.n_frames // 2 else "驳 回"
                self.stamps.append([mx, my, txt, self.rng.uniform(-0.14, 0.14), 1.0])
            elif self.kind == "xianxia":
                if i < self.n_frames // 2:
                    self.baguas.append([mx, my, 1.0, 0.0])
                else:
                    pts = [(mx + self.rng.uniform(-18, 18), 0)]
                    for k in range(1, 7):
                        t = k / 7.0
                        pts.append((pts[0][0] + (mx - pts[0][0]) * t + self.rng.uniform(-11, 11), my * t))
                    pts.append((mx, my))
                    self.bolts.append([pts, 1.15, (168, 85, 247)])
                    self.ripples.append([mx, my, 46.0, 1.0, (192, 132, 252)])
                    self.texts.append([mx - 28, my - 16, "修为 +100", 1.0, (253, 224, 71)])
            elif self.kind == "tarot":
                self.hexes.append([mx, my, 1.0, 0.0])
                txt = "✦ 水逆退散 ✦" if i < self.n_frames // 2 else "✦ 今日大吉 ✦"
                self.texts.append([mx - 38, my - 16, txt, 1.0, (216, 180, 254)])
            elif self.kind == "cyber":
                self.locks.append([mx, my, 1.0])
                self.ripples.append([mx, my, 36.0, 1.0, (34, 211, 238)])
            elif self.kind == "muyu":
                txt = "功德 +1" if i < self.n_frames // 2 else "暴富 +1"
                self.ripples.append([mx, my, 40.0, 1.0, (245, 158, 11)])
                self.texts.append([mx - 24, my - 16, txt, 1.0, (217, 119, 6)])
            elif self.kind == "sakura":
                for m in range(14):
                    a = m * math.pi * 2 / 14
                    sp = self.rng.uniform(1.8, 4.0)
                    self.particles.append([mx, my, math.cos(a) * sp, math.sin(a) * sp, 3.2, 1.0, self.rng.choice([(255, 92, 138), (255, 209, 102), (76, 201, 240), (199, 125, 255)])])

        # Draw ribbons
        for r in self.ribbon:
            r[2] -= 0.065
        self.ribbon = [r for r in self.ribbon if r[2] > 0]
        for k in range(1, len(self.ribbon)):
            a, b = self.ribbon[k - 1], self.ribbon[k]
            if self.kind == "xianxia":
                d.line([(a[0], a[1]), (b[0], b[1])], fill=(45, 212, 191, int(b[2] * 140)), width=max(2, int(b[2] * 12)))
                d.line([(a[0], a[1]), (b[0], b[1])], fill=(240, 253, 250, int(b[2] * 245)), width=max(1, int(b[2] * 4)))
            else:
                d.line([(a[0], a[1]), (b[0], b[1])], fill=(24, 26, 34, int(b[2] * 175)), width=max(2, int(b[2] * 10)))

        # Draw constellation graph
        for n in self.nodes:
            n[0] += n[2]; n[1] += n[3]; n[4] -= 0.025
        self.nodes = [n for n in self.nodes if n[4] > 0]
        for ai in range(len(self.nodes)):
            for bi in range(ai + 1, len(self.nodes)):
                a, b = self.nodes[ai], self.nodes[bi]
                dist = math.hypot(a[0] - b[0], a[1] - b[1])
                if dist < 74:
                    d.line([(a[0], a[1]), (b[0], b[1])], fill=(253, 224, 71, int(min(a[4], b[4]) * (1 - dist / 74) * 185)), width=1)
        for n in self.nodes:
            r = 2.8 * n[4] + 1.0
            d.ellipse((n[0] - r, n[1] - r, n[0] + r, n[1] + r), fill=(*n[5], int(n[4] * 255)))

        # Draw Bagua
        for g in self.baguas:
            g[2] -= 0.032; g[3] += 0.06
            if g[2] > 0:
                gx, gy, life, rot = g
                rad = 14 + (1 - life) * 34
                al = int(life * 235)
                d.ellipse((gx - rad, gy - rad, gx + rad, gy + rad), outline=(251, 191, 36, al), width=2)
                d.ellipse((gx - rad * 0.55, gy - rad * 0.55, gx + rad * 0.55, gy + rad * 0.55), outline=(253, 224, 71, al), width=1)
                oct_pts = [(gx + math.cos(rot + m * math.pi / 4) * rad * 0.85, gy + math.sin(rot + m * math.pi / 4) * rad * 0.85) for m in range(8)]
                d.polygon(oct_pts, outline=(251, 191, 36, al))
        self.baguas = [g for g in self.baguas if g[2] > 0]

        # Draw Hexagram
        for h in self.hexes:
            h[2] -= 0.030; h[3] -= 0.05
            if h[2] > 0:
                hx, hy, life, rot = h
                rad = 12 + (1 - life) * 34
                al = int(life * 235)
                d.ellipse((hx - rad, hy - rad, hx + rad, hy + rad), outline=(192, 132, 252, al), width=2)
                for off in (0.0, math.pi):
                    tri = [(hx + math.cos(rot + off + k * 2 * math.pi / 3) * rad * 0.9, hy + math.sin(rot + off + k * 2 * math.pi / 3) * rad * 0.9) for k in range(3)]
                    d.polygon(tri, outline=(251, 191, 36, al))
        self.hexes = [h for h in self.hexes if h[2] > 0]

        # Draw Bolts & Tactical Locks & Ripples
        for b in self.bolts:
            b[1] -= 0.11
            if b[1] > 0:
                al = int(min(1.0, b[1]) * 255)
                d.line(b[0], fill=(*b[2], int(al * 0.65)), width=5)
                d.line(b[0], fill=(255, 255, 255, al), width=2)
        self.bolts = [b for b in self.bolts if b[1] > 0]

        for l in self.locks:
            l[2] -= 0.055
            if l[2] > 0:
                s = 10 + l[2] * 18
                al = int(l[2] * 255)
                for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                    cx, cy = l[0] + sx * s, l[1] + sy * s
                    d.line([(cx - sx * 7, cy), (cx, cy), (cx, cy - sy * 7)], fill=(255, 59, 92, al), width=2)
        self.locks = [l for l in self.locks if l[2] > 0]

        for rp in self.ripples:
            rp[3] -= 0.045
            if rp[3] > 0:
                rr = rp[2] * (1.0 - rp[3] * rp[3])
                d.ellipse((rp[0] - rr, rp[1] - rr, rp[0] + rr, rp[1] + rr), outline=(*rp[4], int(rp[3] * 230)), width=2)
        self.ripples = [rp for rp in self.ripples if rp[3] > 0]

        # Draw Particles
        for p in self.particles:
            p[0] += p[2]; p[1] += p[3]; p[5] -= 0.036
            if p[5] > 0:
                r = p[4] * (0.4 + p[5] * 0.6)
                d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=(*p[6], int(p[5] * 240)))
        self.particles = [p for p in self.particles if p[5] > 0]

        # Draw Red Stamps
        for s in self.stamps:
            s[4] -= 0.028
            if s[4] > 0:
                sx, sy, txt, ang, life = s
                alpha = int(min(1.0, life * 1.4) * 255)
                sw, sh = (76, 32) if len(txt) >= 4 else (58, 30)
                st_im = Image.new("RGBA", (sw + 8, sh + 8), (0, 0, 0, 0))
                sd = ImageDraw.Draw(st_im, "RGBA")
                sd.rounded_rectangle((4, 4, sw + 4, sh + 4), radius=4, fill=(255, 246, 244, int(alpha * 0.88)), outline=(220, 38, 38, alpha), width=3)
                sd.rounded_rectangle((7, 7, sw + 1, sh + 1), radius=2, outline=(220, 38, 38, alpha), width=1)
                tb = sd.textbbox((0, 0), txt, font=self.f_txt)
                sd.text(((sw + 8 - (tb[2] - tb[0])) // 2, (sh + 8 - (tb[3] - tb[1])) // 2 - 2), txt, fill=(220, 38, 38, alpha), font=self.f_txt)
                rot = st_im.rotate(math.degrees(ang), resample=Image.Resampling.BICUBIC, expand=True)
                fr.alpha_composite(rot, (int(sx - rot.width // 2), int(sy - rot.height // 2)))
                d = ImageDraw.Draw(fr, "RGBA")
        self.stamps = [s for s in self.stamps if s[4] > 0]

        # Draw Floating Texts
        for tx in self.texts:
            tx[1] -= 0.9; tx[3] -= 0.032
            if tx[3] > 0:
                d.text((tx[0], tx[1]), tx[2], fill=(*tx[4], int(tx[3] * 255)), font=self.f_txt)
        self.texts = [t for t in self.texts if t[3] > 0]

        # Draw actual cursor icon
        fr.alpha_composite(self.icon, (int(mx - 6), int(my - 6)))
        d = ImageDraw.Draw(fr, "RGBA")

        # Bottom-left sleek label pill
        tb = d.textbbox((0, 0), self.label, font=self.f_cap)
        pw = (tb[2] - tb[0]) + 20
        pill_bg = (15, 20, 34, 215) if self.dark else (255, 255, 255, 232)
        d.rounded_rectangle((10, self.h - 29, 10 + pw, self.h - 8), radius=10, fill=pill_bg, outline=(*self.accent, 140), width=1)
        d.text((20, self.h - 27), self.label, fill=(*self.accent, 255), font=self.f_cap)

        self.last_pos = (mx, my)
        return fr


def render_bento(
    cols: int,
    rows: int,
    canvas_w: int,
    canvas_h: int,
    n_frames: int,
    header_h: int = 0,
) -> List[Image.Image]:
    pad = 14
    gap = 12
    panel_w = (canvas_w - pad * 2 - gap * (cols - 1)) // cols
    panel_h = (canvas_h - header_h - pad * 2 - gap * (rows - 1)) // rows
    mask = rounded_mask(panel_w, panel_h, 16)

    kinds = ["approval", "xianxia", "tarot", "cyber", "muyu", "sakura"]
    stagger = max(1, n_frames // 12)
    anims = [PanelAnimator(k, panel_w, panel_h, click_frame=4 + idx * stagger, n_frames=n_frames) for idx, k in enumerate(kinds)]

    # Warm up 10 frames so trails are already alive at frame 0 (seamless feel!)
    for warm in range(n_frames - 10, n_frames):
        for a in anims:
            a.render_frame(warm)

    f_hdr = load_font(26, True)
    f_sub = load_font(13, False)
    frames: List[Image.Image] = []
    for i in range(n_frames):
        canvas = Image.new("RGBA", (canvas_w, canvas_h), (14, 16, 24, 255))
        cd = ImageDraw.Draw(canvas, "RGBA")
        if header_h > 0:
            cd.text((pad + 4, 16), "Cursor Magic Studio", fill=(248, 250, 252, 255), font=f_hdr)
            cd.text((pad + 4, 52), "35 套免传图指针 · 20+ 全桌面特效 · Mac/Win 免装直换", fill=(148, 163, 184, 255), font=f_sub)

        for idx, anim in enumerate(anims):
            r_idx = idx // cols
            c_idx = idx % cols
            px = pad + c_idx * (panel_w + gap)
            py = header_h + pad + r_idx * (panel_h + gap)
            panel_im = anim.render_frame(i)
            canvas.paste(panel_im, (px, py), mask)
            cd.rounded_rectangle((px, py, px + panel_w - 1, py + panel_h - 1), radius=16, outline=(255, 255, 255, 28), width=1)
        frames.append(canvas.convert("RGB"))
    return frames


def main() -> None:
    # 1. Horizontal 3x2 Bento GIF for GitHub README (900x540, 64 frames @ 22fps)
    print("Rendering 3x2 horizontal Bento GIF...")
    h_frames = render_bento(cols=3, rows=2, canvas_w=900, canvas_h=540, n_frames=64, header_h=0)
    gif_path = ROOT / "assets" / "showcase_bento.gif"
    gif_path.parent.mkdir(exist_ok=True)
    pal = [f.quantize(colors=160, method=Image.Quantize.FASTOCTREE) for f in h_frames]
    pal[0].save(gif_path, save_all=True, append_images=pal[1:], duration=45, loop=0, optimize=True)
    print(f"Saved GIF: {gif_path} ({gif_path.stat().st_size // 1024} KB)")

    # 2. Vertical 2x3 Bento MP4 for Xiaohongshu Live Photo / Short Video (720x960, 120 frames @ 24fps = 5s)
    print("Rendering 2x3 vertical Xiaohongshu MP4...")
    v_frames = render_bento(cols=2, rows=3, canvas_w=720, canvas_h=960, n_frames=120, header_h=82)
    mp4_path = ROOT / "output" / "xhs_bento_vertical.mp4"
    mp4_path.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for idx, f in enumerate(v_frames):
            f.save(tmp_dir / f"f_{idx:04d}.png")
        subprocess.run(
            [
                "ffmpeg", "-y", "-framerate", "24",
                "-i", str(tmp_dir / "f_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
                str(mp4_path),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    print(f"Saved MP4: {mp4_path} ({mp4_path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
