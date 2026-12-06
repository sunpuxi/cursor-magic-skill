"""Built-in procedural cute mascot & icon library so users can pick a cursor with one click."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List

from PIL import Image, ImageDraw


@dataclass(frozen=True)
class PresetDef:
    id: str
    name: str
    accent: str
    pixel_art: bool
    outline: int
    render: Callable[[int], Image.Image]


def _draw_orange_cat(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(52, 118), (64, 34), (118, 84)], fill=(255, 168, 76, 255), outline=(66, 42, 28, 255), width=6)
    d.polygon([(204, 118), (192, 34), (138, 84)], fill=(255, 168, 76, 255), outline=(66, 42, 28, 255), width=6)
    d.polygon([(66, 102), (72, 54), (104, 86)], fill=(255, 194, 204, 255))
    d.polygon([(190, 102), (184, 54), (152, 86)], fill=(255, 194, 204, 255))
    d.ellipse((42, 66, 214, 224), fill=(255, 178, 92, 255), outline=(66, 42, 28, 255), width=6)
    d.rounded_rectangle((121, 74, 135, 102), radius=6, fill=(224, 122, 42, 255))
    d.rounded_rectangle((100, 78, 112, 98), radius=5, fill=(224, 122, 42, 255))
    d.rounded_rectangle((144, 78, 156, 98), radius=5, fill=(224, 122, 42, 255))
    d.ellipse((86, 146, 170, 208), fill=(255, 244, 224, 255))
    d.ellipse((80, 124, 108, 152), fill=(46, 32, 26, 255))
    d.ellipse((148, 124, 176, 152), fill=(46, 32, 26, 255))
    d.ellipse((87, 129, 97, 139), fill=(255, 255, 255, 255))
    d.ellipse((155, 129, 165, 139), fill=(255, 255, 255, 255))
    d.ellipse((62, 156, 88, 174), fill=(255, 150, 168, 190))
    d.ellipse((168, 156, 194, 174), fill=(255, 150, 168, 190))
    d.polygon([(128, 166), (118, 156), (138, 156)], fill=(255, 118, 138, 255))
    d.arc((106, 162, 128, 182), start=0, end=180, fill=(66, 42, 28, 255), width=4)
    d.arc((128, 162, 150, 182), start=0, end=180, fill=(66, 42, 28, 255), width=4)
    for y_off in (-8, 6):
        d.line([(30, 156 + y_off), (66, 160 + y_off)], fill=(66, 42, 28, 255), width=4)
        d.line([(226, 156 + y_off), (190, 160 + y_off)], fill=(66, 42, 28, 255), width=4)
    return img


def _draw_shiba(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Pointy shiba ears
    d.polygon([(48, 114), (62, 34), (114, 82)], fill=(228, 148, 68, 255), outline=(72, 44, 24, 255), width=6)
    d.polygon([(208, 114), (194, 34), (142, 82)], fill=(228, 148, 68, 255), outline=(72, 44, 24, 255), width=6)
    d.polygon([(64, 100), (70, 56), (102, 86)], fill=(255, 224, 194, 255))
    d.polygon([(192, 100), (186, 56), (154, 86)], fill=(255, 224, 194, 255))
    # Fluffy round cheeks
    d.ellipse((34, 72, 222, 222), fill=(235, 158, 76, 255), outline=(72, 44, 24, 255), width=6)
    # Cream lower face & cheeks
    d.ellipse((46, 134, 210, 218), fill=(255, 246, 232, 255))
    d.ellipse((86, 118, 170, 192), fill=(255, 246, 232, 255))
    # Iconic shiba cream eyebrows
    d.ellipse((84, 102, 106, 118), fill=(255, 246, 232, 255))
    d.ellipse((150, 102, 172, 118), fill=(255, 246, 232, 255))
    # Happy eyes
    d.ellipse((80, 128, 106, 154), fill=(46, 30, 22, 255))
    d.ellipse((150, 128, 176, 154), fill=(46, 30, 22, 255))
    d.ellipse((87, 133, 96, 142), fill=(255, 255, 255, 255))
    d.ellipse((157, 133, 166, 142), fill=(255, 255, 255, 255))
    # Blush
    d.ellipse((58, 154, 86, 174), fill=(255, 156, 164, 175))
    d.ellipse((170, 154, 198, 174), fill=(255, 156, 164, 175))
    # Nose & smile
    d.ellipse((116, 152, 140, 168), fill=(52, 34, 26, 255))
    d.arc((106, 164, 128, 186), start=0, end=180, fill=(72, 44, 24, 255), width=4)
    d.arc((128, 164, 150, 186), start=0, end=180, fill=(72, 44, 24, 255), width=4)
    return img


def _draw_panda(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Round black ears
    d.ellipse((42, 38, 104, 100), fill=(38, 40, 48, 255))
    d.ellipse((152, 38, 214, 100), fill=(38, 40, 48, 255))
    # White round head
    d.ellipse((40, 62, 216, 224), fill=(255, 255, 255, 255), outline=(38, 40, 48, 255), width=6)
    # Eye patches
    d.ellipse((64, 114, 114, 164), fill=(38, 40, 48, 255))
    d.ellipse((142, 114, 192, 164), fill=(38, 40, 48, 255))
    # Sparkly eyes
    d.ellipse((80, 128, 100, 148), fill=(255, 255, 255, 255))
    d.ellipse((156, 128, 176, 148), fill=(255, 255, 255, 255))
    d.ellipse((86, 134, 96, 144), fill=(38, 40, 48, 255))
    d.ellipse((160, 134, 170, 144), fill=(38, 40, 48, 255))
    # Blush
    d.ellipse((56, 164, 86, 182), fill=(255, 158, 178, 190))
    d.ellipse((170, 164, 200, 182), fill=(255, 158, 178, 190))
    # Nose & smile
    d.ellipse((116, 158, 140, 174), fill=(38, 40, 48, 255))
    d.arc((106, 170, 128, 190), start=0, end=180, fill=(38, 40, 48, 255), width=4)
    d.arc((128, 170, 150, 190), start=0, end=180, fill=(38, 40, 48, 255), width=4)
    return img


def _draw_ghost(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Ghost body (dome + wavy bottom)
    d.pieslice((52, 36, 204, 188), start=180, end=360, fill=(246, 244, 255, 255), outline=(88, 76, 138, 255), width=6)
    d.rectangle((52, 110, 204, 194), fill=(246, 244, 255, 255))
    d.line([(52, 110), (52, 196)], fill=(88, 76, 138, 255), width=6)
    d.line([(204, 110), (204, 196)], fill=(88, 76, 138, 255), width=6)
    # 3 bottom scallops
    for cx in (77, 128, 179):
        d.ellipse((cx - 26, 170, cx + 26, 222), fill=(246, 244, 255, 255), outline=(88, 76, 138, 255), width=6)
    d.rectangle((55, 166, 201, 196), fill=(246, 244, 255, 255))
    # Cute face
    d.ellipse((86, 108, 110, 134), fill=(62, 52, 98, 255))
    d.ellipse((146, 108, 170, 134), fill=(62, 52, 98, 255))
    d.ellipse((92, 113, 100, 121), fill=(255, 255, 255, 255))
    d.ellipse((152, 113, 160, 121), fill=(255, 255, 255, 255))
    d.ellipse((68, 136, 94, 152), fill=(255, 166, 200, 190))
    d.ellipse((162, 136, 188, 152), fill=(255, 166, 200, 190))
    d.arc((114, 136, 142, 158), start=0, end=180, fill=(88, 76, 138, 255), width=5)
    return img


def _draw_strawberry(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Plump berry body
    d.polygon(
        [(128, 224), (58, 156), (48, 102), (82, 68), (174, 68), (208, 102), (198, 156)],
        fill=(255, 92, 122, 255),
    )
    d.ellipse((48, 66, 208, 206), fill=(255, 92, 122, 255), outline=(146, 36, 62, 255), width=6)
    # Seeds
    for sx, sy in [(84, 110), (172, 110), (74, 150), (182, 150), (104, 184), (152, 184)]:
        d.ellipse((sx - 4, sy - 6, sx + 4, sy + 6), fill=(255, 232, 150, 255))
    # Green leaf crown
    d.polygon([(128, 36), (112, 74), (144, 74)], fill=(74, 196, 106, 255), outline=(36, 110, 58, 255), width=4)
    d.polygon([(76, 68), (118, 62), (104, 96)], fill=(74, 196, 106, 255), outline=(36, 110, 58, 255), width=4)
    d.polygon([(180, 68), (138, 62), (152, 96)], fill=(74, 196, 106, 255), outline=(36, 110, 58, 255), width=4)
    d.polygon([(104, 72), (152, 72), (128, 102)], fill=(96, 214, 124, 255), outline=(36, 110, 58, 255), width=4)
    # Kawaii face
    d.ellipse((92, 126, 112, 148), fill=(58, 24, 34, 255))
    d.ellipse((144, 126, 164, 148), fill=(58, 24, 34, 255))
    d.ellipse((97, 130, 104, 137), fill=(255, 255, 255, 255))
    d.ellipse((149, 130, 156, 137), fill=(255, 255, 255, 255))
    d.arc((116, 142, 140, 160), start=0, end=180, fill=(58, 24, 34, 255), width=4)
    return img


def _draw_pixel_alien(size: int = 256) -> Image.Image:
    # Crisp 11x8 classic arcade cute alien scaled cleanly
    grid = [
        "..X.....X..",
        "...X...X...",
        "..XXXXXXX..",
        ".XX.XXX.XX.",
        "XXXXXXXXXXX",
        "X.XXXXXXX.X",
        "X.X.....X.X",
        "...XX.XX...",
    ]
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cell = 18
    ox = (size - 11 * cell) // 2
    oy = (size - 8 * cell) // 2
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "X":
                x0, y0 = ox + c * cell, oy + r * cell
                fill = (56, 189, 248, 255) if r < 5 else (129, 140, 248, 255)
                d.rectangle((x0, y0, x0 + cell - 1, y0 + cell - 1), fill=fill)
    return img


def _draw_sakura(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    for i in range(5):
        a = -math.pi / 2 + i * (2 * math.pi / 5)
        px = cx + math.cos(a) * 48
        py = cy + math.sin(a) * 48
        d.ellipse((px - 42, py - 42, px + 42, py + 42), fill=(255, 186, 206, 255), outline=(214, 102, 140, 255), width=5)
    d.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), fill=(255, 224, 234, 255))
    # Cute smiling center
    d.ellipse((cx - 22, cy - 10, cx - 10, cy + 4), fill=(92, 42, 62, 255))
    d.ellipse((cx + 10, cy - 10, cx + 22, cy + 4), fill=(92, 42, 62, 255))
    d.arc((cx - 10, cy + 2, cx + 10, cy + 18), start=0, end=180, fill=(92, 42, 62, 255), width=4)
    return img


def _draw_cyber_arrow(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(36, 28), (36, 212), (96, 162), (144, 226), (176, 204), (130, 142), (206, 134)]
    d.polygon(pts, fill=(24, 28, 44, 255), outline=(34, 211, 238, 255), width=10)
    inner = [(56, 58), (56, 174), (96, 140), (168, 122)]
    d.polygon(inner, fill=(56, 189, 248, 255))
    return img


PRESETS: List[PresetDef] = [
    PresetDef("orange-cat", "橘猫大王", "#FF6B9D", False, 5, _draw_orange_cat),
    PresetDef("shiba", "柴犬团子", "#FF9F1C", False, 5, _draw_shiba),
    PresetDef("panda", "呆萌熊猫", "#4ADE80", False, 5, _draw_panda),
    PresetDef("ghost", "软萌幽灵", "#A78BFA", False, 5, _draw_ghost),
    PresetDef("strawberry", "草莓小甜", "#FF4D6D", False, 5, _draw_strawberry),
    PresetDef("pixel-alien", "像素外星人", "#38BDF8", True, 4, _draw_pixel_alien),
    PresetDef("sakura", "樱花团子", "#FF8FAB", False, 5, _draw_sakura),
    PresetDef("cyber-arrow", "赛博箭头", "#22D3EE", False, 3, _draw_cyber_arrow),
]

PRESETS_BY_ID: Dict[str, PresetDef] = {p.id: p for p in PRESETS}
