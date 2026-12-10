"""Built-in procedural mascot, icon & minimalist cursor library (44 themed cursors across 9 categories)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List

from PIL import Image, ImageDraw


@dataclass(frozen=True)
class PresetDef:
    id: str
    name: str
    category: str  # pets | food | tech | season
    accent: str
    pixel_art: bool
    outline: int
    render: Callable[[int], Image.Image]


# === 1. Pets (萌宠动物) ===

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
    d.polygon([(48, 114), (62, 34), (114, 82)], fill=(228, 148, 68, 255), outline=(72, 44, 24, 255), width=6)
    d.polygon([(208, 114), (194, 34), (142, 82)], fill=(228, 148, 68, 255), outline=(72, 44, 24, 255), width=6)
    d.polygon([(64, 100), (70, 56), (102, 86)], fill=(255, 224, 194, 255))
    d.polygon([(192, 100), (186, 56), (154, 86)], fill=(255, 224, 194, 255))
    d.ellipse((34, 72, 222, 222), fill=(235, 158, 76, 255), outline=(72, 44, 24, 255), width=6)
    d.ellipse((46, 134, 210, 218), fill=(255, 246, 232, 255))
    d.ellipse((86, 118, 170, 192), fill=(255, 246, 232, 255))
    d.ellipse((84, 102, 106, 118), fill=(255, 246, 232, 255))
    d.ellipse((150, 102, 172, 118), fill=(255, 246, 232, 255))
    d.ellipse((80, 128, 106, 154), fill=(46, 30, 22, 255))
    d.ellipse((150, 128, 176, 154), fill=(46, 30, 22, 255))
    d.ellipse((87, 133, 96, 142), fill=(255, 255, 255, 255))
    d.ellipse((157, 133, 166, 142), fill=(255, 255, 255, 255))
    d.ellipse((58, 154, 86, 174), fill=(255, 156, 164, 175))
    d.ellipse((170, 154, 198, 174), fill=(255, 156, 164, 175))
    d.ellipse((116, 152, 140, 168), fill=(52, 34, 26, 255))
    d.arc((106, 164, 128, 186), start=0, end=180, fill=(72, 44, 24, 255), width=4)
    d.arc((128, 164, 150, 186), start=0, end=180, fill=(72, 44, 24, 255), width=4)
    return img


def _draw_panda(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((42, 38, 104, 100), fill=(38, 40, 48, 255))
    d.ellipse((152, 38, 214, 100), fill=(38, 40, 48, 255))
    d.ellipse((40, 62, 216, 224), fill=(255, 255, 255, 255), outline=(38, 40, 48, 255), width=6)
    d.ellipse((64, 114, 114, 164), fill=(38, 40, 48, 255))
    d.ellipse((142, 114, 192, 164), fill=(38, 40, 48, 255))
    d.ellipse((80, 128, 100, 148), fill=(255, 255, 255, 255))
    d.ellipse((156, 128, 176, 148), fill=(255, 255, 255, 255))
    d.ellipse((86, 134, 96, 144), fill=(38, 40, 48, 255))
    d.ellipse((160, 134, 170, 144), fill=(38, 40, 48, 255))
    d.ellipse((56, 164, 86, 182), fill=(255, 158, 178, 190))
    d.ellipse((170, 164, 200, 182), fill=(255, 158, 178, 190))
    d.ellipse((116, 158, 140, 174), fill=(38, 40, 48, 255))
    d.arc((106, 170, 128, 190), start=0, end=180, fill=(38, 40, 48, 255), width=4)
    d.arc((128, 170, 150, 190), start=0, end=180, fill=(38, 40, 48, 255), width=4)
    return img


def _draw_capybara(size: int = 256) -> Image.Image:
    """Chill capybara with a little tangerine on its head."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Small round ears
    d.ellipse((54, 82, 92, 120), fill=(150, 104, 68, 255), outline=(74, 48, 30, 255), width=6)
    d.ellipse((164, 82, 202, 120), fill=(150, 104, 68, 255), outline=(74, 48, 30, 255), width=6)
    # Square-ish soft head
    d.rounded_rectangle((42, 88, 214, 224), radius=64, fill=(176, 126, 84, 255), outline=(74, 48, 30, 255), width=6)
    # Lighter snout
    d.rounded_rectangle((74, 136, 182, 212), radius=38, fill=(208, 162, 120, 255))
    # Chill half-closed eyes (iconic zen vibe)
    d.line([(72, 138), (100, 138)], fill=(54, 34, 22, 255), width=7)
    d.line([(156, 138), (184, 138)], fill=(54, 34, 22, 255), width=7)
    # Nose & calm mouth
    d.ellipse((116, 152, 140, 168), fill=(74, 48, 30, 255))
    d.line([(128, 168), (128, 184)], fill=(74, 48, 30, 255), width=4)
    d.arc((110, 174, 146, 194), start=0, end=180, fill=(74, 48, 30, 255), width=4)
    # Tangerine on head!
    d.ellipse((100, 42, 156, 94), fill=(255, 148, 36, 255), outline=(146, 68, 16, 255), width=5)
    d.polygon([(128, 44), (144, 26), (156, 38)], fill=(72, 188, 92, 255), outline=(36, 102, 48, 255), width=3)
    return img


def _draw_duck(size: int = 256) -> Image.Image:
    """Cute chubby yellow duckling."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Top hair tuft
    d.ellipse((116, 32, 140, 68), fill=(255, 220, 74, 255), outline=(92, 62, 20, 255), width=5)
    # Round head
    d.ellipse((44, 58, 212, 220), fill=(255, 224, 82, 255), outline=(92, 62, 20, 255), width=6)
    # Eyes
    d.ellipse((80, 114, 104, 138), fill=(46, 32, 20, 255))
    d.ellipse((152, 114, 176, 138), fill=(46, 32, 20, 255))
    d.ellipse((86, 118, 94, 126), fill=(255, 255, 255, 255))
    d.ellipse((158, 118, 166, 126), fill=(255, 255, 255, 255))
    # Rosy cheeks
    d.ellipse((58, 142, 86, 160), fill=(255, 146, 150, 185))
    d.ellipse((170, 142, 198, 160), fill=(255, 146, 150, 185))
    # Orange beak
    d.ellipse((98, 138, 158, 174), fill=(255, 136, 48, 255), outline=(116, 52, 16, 255), width=5)
    return img


# === 2. Food & Office Worker (打工人 & 美食) ===

def _draw_iced_coffee(size: int = 256) -> Image.Image:
    """Iced Americano cup for office workers."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Straw
    d.polygon([(142, 22), (160, 26), (144, 88), (126, 84)], fill=(64, 196, 146, 255), outline=(34, 88, 68, 255), width=4)
    # Cup body
    cup = [(66, 86), (190, 86), (174, 224), (82, 224)]
    d.polygon(cup, fill=(134, 82, 48, 255), outline=(58, 36, 24, 255), width=6)
    # Milk swirl top layer
    d.polygon([(70, 88), (186, 88), (181, 136), (75, 136)], fill=(238, 214, 186, 255))
    # Ice cubes
    d.rounded_rectangle((88, 96, 118, 124), radius=6, fill=(255, 255, 255, 210), outline=(180, 196, 210, 255), width=3)
    d.rounded_rectangle((134, 102, 164, 130), radius=6, fill=(255, 255, 255, 210), outline=(180, 196, 210, 255), width=3)
    # Dome lid
    d.rounded_rectangle((58, 70, 198, 92), radius=10, fill=(248, 250, 255, 255), outline=(58, 36, 24, 255), width=5)
    # Cup sleeve + smiley
    d.polygon([(74, 142), (182, 142), (176, 194), (80, 194)], fill=(248, 236, 214, 255), outline=(58, 36, 24, 255), width=4)
    d.ellipse((104, 158, 116, 170), fill=(58, 36, 24, 255))
    d.ellipse((140, 158, 152, 170), fill=(58, 36, 24, 255))
    d.arc((116, 166, 140, 182), start=0, end=180, fill=(58, 36, 24, 255), width=4)
    return img


def _draw_muyu(size: int = 256) -> Image.Image:
    """Cyber wooden fish (电子木鱼 — 功德+1)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Stick mallet on top-right
    d.line([(168, 92), (218, 42)], fill=(120, 74, 42, 255), width=12)
    d.ellipse((152, 76, 188, 112), fill=(255, 196, 98, 255), outline=(88, 48, 24, 255), width=5)
    # Wooden fish body
    d.ellipse((36, 92, 214, 224), fill=(214, 136, 68, 255), outline=(82, 44, 20, 255), width=7)
    # Highlight crescent
    d.arc((54, 106, 190, 196), start=200, end=330, fill=(246, 186, 120, 255), width=8)
    # Sound slit + circle
    d.line([(40, 164), (156, 164)], fill=(72, 36, 16, 255), width=10)
    d.ellipse((142, 146, 178, 182), fill=(72, 36, 16, 255))
    return img


def _draw_boba_tea(size: int = 256) -> Image.Image:
    """Cute brown-sugar boba milk tea."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Wide boba straw
    d.polygon([(116, 22), (140, 22), (140, 86), (116, 86)], fill=(255, 118, 152, 255), outline=(84, 42, 52, 255), width=5)
    # Cup
    d.polygon([(64, 84), (192, 84), (176, 224), (80, 224)], fill=(246, 214, 178, 255), outline=(84, 52, 36, 255), width=6)
    # Lid rim
    d.rounded_rectangle((56, 70, 200, 92), radius=10, fill=(255, 182, 198, 255), outline=(84, 52, 36, 255), width=5)
    # Boba pearls at bottom
    for bx, by in [(96, 204), (118, 208), (140, 206), (160, 202), (108, 186), (132, 188), (154, 184)]:
        d.ellipse((bx - 10, by - 10, bx + 10, by + 10), fill=(58, 34, 24, 255))
        d.ellipse((bx - 5, by - 5, bx - 1, by - 1), fill=(255, 255, 255, 190))
    # Cute face
    d.ellipse((98, 124, 114, 140), fill=(58, 34, 24, 255))
    d.ellipse((142, 124, 158, 140), fill=(58, 34, 24, 255))
    d.ellipse((82, 140, 102, 152), fill=(255, 146, 166, 180))
    d.ellipse((154, 140, 174, 152), fill=(255, 146, 166, 180))
    d.arc((116, 136, 140, 152), start=0, end=180, fill=(58, 34, 24, 255), width=4)
    return img


def _draw_fried_egg(size: int = 256) -> Image.Image:
    """Sunny-side-up fried egg with kawaii yolk face."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Organic egg white puffs
    for cx, cy, r in [(100, 112, 66), (160, 122, 60), (126, 160, 62), (156, 164, 52), (96, 156, 54)]:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 253, 246, 255), outline=(218, 206, 188, 255), width=5)
    for cx, cy, r in [(100, 112, 61), (160, 122, 55), (126, 160, 57), (156, 164, 47), (96, 156, 49)]:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 253, 246, 255))
    # Golden yolk
    d.ellipse((86, 88, 174, 176), fill=(255, 198, 42, 255), outline=(218, 138, 20, 255), width=5)
    d.ellipse((100, 98, 122, 116), fill=(255, 240, 176, 210))
    # Face on yolk
    d.ellipse((106, 126, 118, 138), fill=(72, 42, 18, 255))
    d.ellipse((142, 126, 154, 138), fill=(72, 42, 18, 255))
    d.arc((120, 136, 140, 150), start=0, end=180, fill=(72, 42, 18, 255), width=4)
    return img


def _draw_strawberry(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((48, 66, 208, 206), fill=(255, 92, 122, 255), outline=(146, 36, 62, 255), width=6)
    for sx, sy in [(84, 110), (172, 110), (74, 150), (182, 150), (104, 184), (152, 184)]:
        d.ellipse((sx - 4, sy - 6, sx + 4, sy + 6), fill=(255, 232, 150, 255))
    d.polygon([(128, 36), (112, 74), (144, 74)], fill=(74, 196, 106, 255), outline=(36, 110, 58, 255), width=4)
    d.polygon([(76, 68), (118, 62), (104, 96)], fill=(74, 196, 106, 255), outline=(36, 110, 58, 255), width=4)
    d.polygon([(180, 68), (138, 62), (152, 96)], fill=(74, 196, 106, 255), outline=(36, 110, 58, 255), width=4)
    d.polygon([(104, 72), (152, 72), (128, 102)], fill=(96, 214, 124, 255), outline=(36, 110, 58, 255), width=4)
    d.ellipse((92, 126, 112, 148), fill=(58, 24, 34, 255))
    d.ellipse((144, 126, 164, 148), fill=(58, 24, 34, 255))
    d.ellipse((97, 130, 104, 137), fill=(255, 255, 255, 255))
    d.ellipse((149, 130, 156, 137), fill=(255, 255, 255, 255))
    d.arc((116, 142, 140, 160), start=0, end=180, fill=(58, 24, 34, 255), width=4)
    return img


def _draw_onigiri(size: int = 256) -> Image.Image:
    """Smiling Japanese rice ball."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Rounded triangle rice ball
    d.polygon([(128, 42), (44, 196), (212, 196)], fill=(255, 255, 255, 255), outline=(52, 56, 68, 255), width=12)
    d.ellipse((100, 36, 156, 92), fill=(255, 255, 255, 255))
    d.ellipse((38, 154, 100, 214), fill=(255, 255, 255, 255))
    d.ellipse((156, 154, 218, 214), fill=(255, 255, 255, 255))
    d.polygon([(128, 48), (52, 192), (204, 192)], fill=(255, 255, 255, 255))
    # Nori seaweed wrap
    d.rounded_rectangle((84, 158, 172, 214), radius=10, fill=(42, 52, 48, 255))
    # Cute face
    d.ellipse((94, 114, 110, 130), fill=(42, 46, 54, 255))
    d.ellipse((146, 114, 162, 130), fill=(42, 46, 54, 255))
    d.ellipse((78, 132, 100, 146), fill=(255, 154, 172, 190))
    d.ellipse((156, 132, 178, 146), fill=(255, 154, 172, 190))
    d.arc((116, 126, 140, 144), start=0, end=180, fill=(42, 46, 54, 255), width=4)
    return img


# === 3. Tech & Magic (极简 & 魔法) ===

def _draw_glass_arrow(size: int = 256) -> Image.Image:
    """Translucent liquid-glass aesthetic minimal arrow."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(40, 30), (40, 208), (94, 160), (140, 224), (170, 204), (126, 142), (198, 136)]
    d.polygon(pts, fill=(230, 242, 255, 220), outline=(255, 255, 255, 255), width=10)
    inner = [(56, 56), (56, 172), (96, 138), (162, 124)]
    d.polygon(inner, fill=(148, 197, 255, 170))
    return img


def _draw_cyber_arrow(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(36, 28), (36, 212), (96, 162), (144, 226), (176, 204), (130, 142), (206, 134)]
    d.polygon(pts, fill=(24, 28, 44, 255), outline=(34, 211, 238, 255), width=10)
    inner = [(56, 58), (56, 174), (96, 140), (168, 122)]
    d.polygon(inner, fill=(56, 189, 248, 255))
    return img


def _draw_magic_wand(size: int = 256) -> Image.Image:
    """Sparkly star magic wand pointing top-left."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Handle
    d.line([(92, 92), (214, 214)], fill=(255, 130, 178, 255), width=22)
    d.line([(92, 92), (214, 214)], fill=(255, 214, 230, 255), width=8)
    # 5-point golden star at tip (top-left)
    cx, cy = 84, 84
    star_pts = []
    for i in range(10):
        a = -math.pi / 2 + i * (math.pi / 5)
        r = 56 if i % 2 == 0 else 24
        star_pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(star_pts, fill=(255, 214, 70, 255), outline=(214, 134, 24, 255), width=6)
    return img


def _draw_pixel_hand(size: int = 256) -> Image.Image:
    """Retro classic pixel pointing hand."""
    grid = [
        "....XX......",
        "...X..X.....",
        "...X..X.....",
        "...X..X.....",
        "...X..XXX...",
        "...X..X..XX.",
        ".XXX..X..X.X",
        "X..X..X..X.X",
        "X..........X",
        ".X.........X",
        "..X.......X.",
        "...XXXXXXX..",
    ]
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cell = 16
    ox = (size - 12 * cell) // 2
    oy = (size - 12 * cell) // 2
    # Fill interior white first
    d.rectangle((ox + 3 * cell, oy + 1 * cell, ox + 6 * cell, oy + 11 * cell), fill=(255, 255, 255, 255))
    d.rectangle((ox + 1 * cell, oy + 6 * cell, ox + 11 * cell, oy + 11 * cell), fill=(255, 255, 255, 255))
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "X":
                x0, y0 = ox + c * cell, oy + r * cell
                d.rectangle((x0, y0, x0 + cell - 1, y0 + cell - 1), fill=(30, 32, 40, 255))
    return img


def _draw_pixel_alien(size: int = 256) -> Image.Image:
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


# === 4. Vibe & Seasonal (氛围 & 节日) ===

def _draw_ghost(size: int = 256) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.pieslice((52, 36, 204, 188), start=180, end=360, fill=(246, 244, 255, 255), outline=(88, 76, 138, 255), width=6)
    d.rectangle((52, 110, 204, 194), fill=(246, 244, 255, 255))
    d.line([(52, 110), (52, 196)], fill=(88, 76, 138, 255), width=6)
    d.line([(204, 110), (204, 196)], fill=(88, 76, 138, 255), width=6)
    for cx in (77, 128, 179):
        d.ellipse((cx - 26, 170, cx + 26, 222), fill=(246, 244, 255, 255), outline=(88, 76, 138, 255), width=6)
    d.rectangle((55, 166, 201, 196), fill=(246, 244, 255, 255))
    d.ellipse((86, 108, 110, 134), fill=(62, 52, 98, 255))
    d.ellipse((146, 108, 170, 134), fill=(62, 52, 98, 255))
    d.ellipse((92, 113, 100, 121), fill=(255, 255, 255, 255))
    d.ellipse((152, 113, 160, 121), fill=(255, 255, 255, 255))
    d.ellipse((68, 136, 94, 152), fill=(255, 166, 200, 190))
    d.ellipse((162, 136, 188, 152), fill=(255, 166, 200, 190))
    d.arc((114, 136, 142, 158), start=0, end=180, fill=(88, 76, 138, 255), width=5)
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
    d.ellipse((cx - 22, cy - 10, cx - 10, cy + 4), fill=(92, 42, 62, 255))
    d.ellipse((cx + 10, cy - 10, cx + 22, cy + 4), fill=(92, 42, 62, 255))
    d.arc((cx - 10, cy + 2, cx + 10, cy + 18), start=0, end=180, fill=(92, 42, 62, 255), width=4)
    return img


def _draw_snowman(size: int = 256) -> Image.Image:
    """Cute winter snowman with red scarf & carrot nose."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Body & head
    d.ellipse((56, 126, 200, 234), fill=(246, 250, 255, 255), outline=(92, 118, 152, 255), width=6)
    d.ellipse((74, 56, 182, 158), fill=(255, 255, 255, 255), outline=(92, 118, 152, 255), width=6)
    # Red scarf
    d.rounded_rectangle((74, 138, 182, 162), radius=10, fill=(238, 68, 86, 255), outline=(146, 28, 42, 255), width=4)
    d.rounded_rectangle((144, 152, 168, 198), radius=8, fill=(238, 68, 86, 255), outline=(146, 28, 42, 255), width=4)
    # Mini top hat
    d.rectangle((92, 28, 164, 62), fill=(46, 52, 68, 255))
    d.rounded_rectangle((76, 54, 180, 68), radius=6, fill=(46, 52, 68, 255))
    # Eyes & carrot nose
    d.ellipse((102, 92, 116, 106), fill=(36, 40, 52, 255))
    d.ellipse((140, 92, 154, 106), fill=(36, 40, 52, 255))
    d.polygon([(128, 108), (128, 122), (166, 116)], fill=(255, 132, 42, 255))
    return img


def _draw_ingot(size: int = 256) -> Image.Image:
    """Lucky Chinese New Year golden ingot (新年元宝)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Top golden dome
    d.ellipse((78, 64, 178, 148), fill=(255, 212, 68, 255), outline=(168, 102, 18, 255), width=6)
    # Boat-shaped ingot body
    d.chord((30, 88, 226, 214), start=0, end=180, fill=(255, 192, 42, 255), outline=(168, 102, 18, 255), width=6)
    d.polygon([(34, 134), (78, 118), (178, 118), (222, 134), (196, 188), (60, 188)], fill=(255, 192, 42, 255))
    d.arc((30, 88, 226, 214), start=0, end=180, fill=(168, 102, 18, 255), width=6)
    # Cute lucky face
    d.ellipse((98, 138, 112, 152), fill=(116, 62, 14, 255))
    d.ellipse((144, 138, 158, 152), fill=(116, 62, 14, 255))
    d.ellipse((82, 152, 102, 164), fill=(255, 118, 118, 180))
    d.ellipse((154, 152, 174, 164), fill=(255, 118, 118, 180))
    d.arc((116, 146, 140, 162), start=0, end=180, fill=(116, 62, 14, 255), width=4)
    return img


# === 5. Cool / Cyber / Gaming (酷炫电竞) ===

def _draw_lightsaber(size: int = 256) -> Image.Image:
    """Cyber neon lightsaber pointing top-left."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Outer cyan glow blade
    d.line([(40, 40), (168, 168)], fill=(34, 211, 238, 120), width=34)
    d.line([(40, 40), (168, 168)], fill=(56, 189, 248, 220), width=20)
    # White hot core
    d.line([(40, 40), (166, 166)], fill=(245, 253, 255, 255), width=9)
    # Metallic hilt (bottom-right)
    d.line([(162, 162), (218, 218)], fill=(42, 48, 62, 255), width=26)
    d.line([(166, 166), (214, 214)], fill=(148, 163, 184, 255), width=12)
    # Emitter guard & power button
    d.line([(152, 178), (178, 152)], fill=(226, 232, 240, 255), width=10)
    d.ellipse((182, 182, 196, 196), fill=(255, 72, 102, 255))
    return img


def _draw_tactical_reticle(size: int = 256) -> Image.Image:
    """FPS esports tactical crosshair reticle."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size // 2
    cyan = (34, 211, 238, 255)
    dark = (15, 23, 42, 255)
    # Outer dark halo ring + neon cyan segmented arcs
    d.ellipse((34, 34, 222, 222), outline=dark, width=14)
    for start in (15, 105, 195, 285):
        d.arc((38, 38, 218, 218), start=start, end=start + 60, fill=cyan, width=8)
    # 4 tactical ticks
    for seg in [((c, 16), (c, 74)), ((c, 182), (c, 240)), ((16, c), (74, c)), ((182, c), (240, c))]:
        d.line(seg, fill=dark, width=14)
        d.line(seg, fill=cyan, width=6)
    # Center red-dot sight
    d.ellipse((c - 12, c - 12, c + 12, c + 12), fill=(255, 59, 92, 255), outline=(255, 255, 255, 255), width=3)
    return img


def _draw_mecha_arrow(size: int = 256) -> Image.Image:
    """Black-and-gold angular mecha cursor for dark desk setups."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Sharp chamfered mecha chevron
    outer = [(34, 26), (34, 216), (94, 168), (138, 228), (176, 208), (134, 148), (212, 140)]
    d.polygon(outer, fill=(22, 24, 32, 255), outline=(245, 196, 81, 255), width=9)
    # Gold geometric bevel accents
    d.polygon([(52, 54), (52, 168), (94, 136)], fill=(54, 60, 78, 255))
    d.polygon([(52, 54), (174, 128), (94, 136)], fill=(245, 196, 81, 255))
    return img


def _draw_hacker_term(size: int = 256) -> Image.Image:
    """Matrix neon-green geek terminal >_ badge."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Sleek dark terminal plate
    d.rounded_rectangle((28, 42, 228, 214), radius=32, fill=(14, 20, 18, 255), outline=(34, 197, 94, 255), width=8)
    # Glowing '>' prompt
    d.line([(66, 94), (118, 128), (66, 162)], fill=(74, 222, 128, 255), width=18, joint="curve")
    # Blinking '_' block cursor
    d.rounded_rectangle((134, 152, 194, 172), radius=5, fill=(74, 222, 128, 255))
    return img


def _draw_starfighter(size: int = 256) -> Image.Image:
    """Sleek top-left pointing sci-fi starfighter."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Thruster flame (bottom-right)
    d.polygon([(170, 170), (232, 232), (192, 148)], fill=(255, 120, 48, 255))
    d.polygon([(176, 176), (218, 218), (190, 162)], fill=(255, 220, 92, 255))
    # Delta wings
    d.polygon([(40, 40), (208, 136), (160, 160), (136, 208)], fill=(38, 46, 66, 255), outline=(148, 163, 184, 255), width=6)
    # Fuselage spine
    d.polygon([(40, 40), (176, 144), (144, 176)], fill=(226, 232, 240, 255), outline=(30, 41, 59, 255), width=5)
    # Glowing blue cockpit
    d.ellipse((96, 96, 136, 136), fill=(56, 189, 248, 255), outline=(15, 23, 42, 255), width=4)
    return img


def _draw_diamond_sword(size: int = 256) -> Image.Image:
    """Classic 8-bit pixel diamond sword pointing top-left."""
    grid = [
        "XX..........",
        "XBX.........",
        ".XBX........",
        "..XBX.......",
        "...XBX......",
        "....XBX.....",
        ".....XBX..G.",
        "......XBXGG.",
        ".......XGG..",
        "......GGBG..",
        ".....GG..GG.",
        "..........G.",
    ]
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cell = 17
    ox = (size - 12 * cell) // 2
    oy = (size - 12 * cell) // 2
    colors = {
        "X": (14, 116, 144, 255),
        "B": (56, 232, 248, 255),
        "G": (120, 74, 42, 255),
    }
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch in colors:
                x0, y0 = ox + c * cell, oy + r * cell
                d.rectangle((x0, y0, x0 + cell - 1, y0 + cell - 1), fill=colors[ch])
    return img


# === 6. Xianxia / Cultivation (国风修仙) ===

def _draw_flying_sword(size: int = 256) -> Image.Image:
    """Jade-cyan Xianxia flying sword with golden crossguard pointing top-left."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Soft cyan spirit aura behind blade
    d.polygon([(26, 26), (76, 44), (178, 146), (146, 178), (44, 76)], fill=(45, 212, 191, 95))
    # Jade sword blade
    d.polygon([(34, 34), (72, 50), (168, 146), (146, 168), (50, 72)], fill=(94, 234, 212, 255), outline=(15, 118, 110, 255), width=6)
    # Bright central spine ridge
    d.line([(42, 42), (154, 154)], fill=(240, 253, 250, 255), width=6)
    # Golden lotus crossguard
    d.line([(134, 186), (186, 134)], fill=(217, 119, 6, 255), width=22)
    d.line([(138, 182), (182, 138)], fill=(252, 211, 77, 255), width=12)
    # Hilt & golden pommel
    d.line([(164, 164), (210, 210)], fill=(120, 53, 15, 255), width=18)
    d.ellipse((196, 196, 226, 226), fill=(251, 191, 36, 255), outline=(146, 64, 14, 255), width=5)
    # Crimson sword tassel
    d.line([(212, 216), (232, 238)], fill=(239, 68, 68, 255), width=8)
    return img


def _draw_talisman(size: int = 256) -> Image.Image:
    """Imperial yellow Taoist talisman paper with vermilion cinnabar runes."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Paper rectangle slightly tilted feel via clean vertical scroll
    d.rounded_rectangle((68, 24, 188, 232), radius=14, fill=(253, 224, 71, 255), outline=(180, 83, 9, 255), width=7)
    d.rounded_rectangle((80, 36, 176, 220), radius=8, outline=(220, 38, 38, 220), width=4)
    red = (220, 38, 38, 255)
    # Classic 3-check top crown rune
    d.line([(98, 56), (112, 74), (128, 52), (144, 74), (158, 56)], fill=red, width=8, joint="curve")
    # Vertical spine & mystic zig-zag strokes
    d.line([(128, 72), (128, 198)], fill=red, width=8)
    d.line([(98, 102), (158, 102)], fill=red, width=7)
    d.line([(104, 128), (152, 144), (104, 162), (154, 178)], fill=red, width=7, joint="curve")
    d.ellipse((116, 188, 140, 208), outline=red, width=6)
    return img


def _draw_taiji(size: int = 256) -> Image.Image:
    """Ink black-and-white Taiji Yin-Yang spirit seal with golden rim."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Golden spirit rim
    d.ellipse((24, 24, 232, 232), fill=(251, 191, 36, 255), outline=(146, 64, 14, 255), width=6)
    # Outer circle white + right half black
    d.ellipse((38, 38, 218, 218), fill=(252, 252, 250, 255), outline=(24, 24, 30, 255), width=5)
    d.pieslice((38, 38, 218, 218), start=-90, end=90, fill=(24, 26, 34, 255))
    # S-curve circles
    d.ellipse((83, 38, 173, 128), fill=(252, 252, 250, 255))
    d.ellipse((83, 128, 173, 218), fill=(24, 26, 34, 255))
    # Yin-Yang eyes
    d.ellipse((114, 69, 142, 97), fill=(24, 26, 34, 255))
    d.ellipse((114, 159, 142, 187), fill=(252, 252, 250, 255))
    return img


# === 7. Office Meme / Imperial Approval (打工批阅) ===

def _draw_imperial_seal(size: int = 256) -> Image.Image:
    """Imperial jade-and-gold seal stamp with vermilion cinnabar ink pad base."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Vermilion cinnabar ink glow at bottom
    d.rounded_rectangle((46, 174, 210, 224), radius=14, fill=(220, 38, 38, 255), outline=(127, 29, 29, 255), width=6)
    # Jade-cream square seal block
    d.rounded_rectangle((44, 114, 212, 194), radius=16, fill=(254, 243, 199, 255), outline=(161, 98, 7, 255), width=6)
    # Decorative golden trim band
    d.rectangle((50, 160, 206, 176), fill=(245, 158, 11, 255))
    # Ornate golden knob handle on top
    d.rounded_rectangle((96, 68, 160, 122), radius=18, fill=(251, 191, 36, 255), outline=(146, 64, 14, 255), width=6)
    d.ellipse((86, 32, 170, 92), fill=(252, 211, 77, 255), outline=(146, 64, 14, 255), width=6)
    # Inner jade jewel + red tassel loop
    d.ellipse((114, 48, 142, 76), fill=(45, 212, 191, 255), outline=(15, 118, 110, 255), width=4)
    d.arc((154, 68, 208, 122), start=-60, end=130, fill=(220, 38, 38, 255), width=7)
    # Cute stern royal eyes on seal block
    d.ellipse((96, 132, 110, 146), fill=(120, 53, 15, 255))
    d.ellipse((146, 132, 160, 146), fill=(120, 53, 15, 255))
    d.arc((118, 138, 138, 152), start=0, end=180, fill=(120, 53, 15, 255), width=4)
    return img


def _draw_retreat_drum(size: int = 256) -> Image.Image:
    """Traditional crimson 'Retreat Drum' (退堂鼓) with wooden mallet."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Crimson barrel side
    d.rounded_rectangle((42, 78, 206, 220), radius=46, fill=(220, 38, 38, 255), outline=(127, 29, 29, 255), width=6)
    # Cream drumhead face (tilted oval feel)
    d.ellipse((46, 52, 202, 184), fill=(254, 249, 231, 255), outline=(146, 64, 14, 255), width=6)
    # Golden studs around rim
    for sx in (68, 98, 128, 158, 184):
        d.ellipse((sx - 6, 190, sx + 6, 202), fill=(251, 191, 36, 255), outline=(120, 53, 15, 255), width=2)
    # Cute 'want to go home' face on drumhead
    d.line([(86, 108), (108, 114)], fill=(92, 45, 22, 255), width=6)
    d.line([(162, 108), (140, 114)], fill=(92, 45, 22, 255), width=6)
    d.arc((112, 126, 136, 142), start=180, end=360, fill=(92, 45, 22, 255), width=4)
    d.ellipse((74, 122, 94, 134), fill=(251, 113, 133, 175))
    d.ellipse((154, 122, 174, 134), fill=(251, 113, 133, 175))
    # Wooden drumstick striking from top-right
    d.line([(164, 86), (226, 28)], fill=(146, 64, 14, 255), width=12)
    d.ellipse((144, 70, 180, 106), fill=(251, 191, 36, 255), outline=(120, 53, 15, 255), width=5)
    return img


def _draw_green_banana(size: int = 256) -> Image.Image:
    """'禁止蕉绿' (No Anxiety) fresh lime-green smiling banana with sprout."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Plump curved green-yellow banana body constructed with overlapping smooth shapes
    pts = [
        (68, 54), (104, 48), (124, 96), (154, 144), (206, 174),
        (214, 204), (172, 220), (114, 204), (72, 160), (54, 102),
    ]
    d.polygon(pts, fill=(163, 230, 53, 255), outline=(63, 98, 18, 255), width=7)
    # Inner sunny highlight curve
    d.polygon([(84, 78), (104, 82), (132, 142), (176, 178), (152, 192), (98, 162)], fill=(217, 249, 157, 220))
    # Cute fresh sprout leaves at stem top-left
    d.polygon([(78, 52), (46, 28), (64, 62)], fill=(34, 197, 94, 255), outline=(20, 83, 45, 255), width=4)
    d.polygon([(84, 50), (106, 22), (98, 56)], fill=(74, 222, 128, 255), outline=(20, 83, 45, 255), width=4)
    # Brown banana tip at bottom-right
    d.ellipse((196, 176, 220, 202), fill=(113, 63, 18, 255))
    # Relaxed smiley face
    d.ellipse((94, 126, 108, 140), fill=(42, 62, 14, 255))
    d.ellipse((132, 146, 146, 160), fill=(42, 62, 14, 255))
    d.arc((104, 142, 128, 160), start=10, end=190, fill=(42, 62, 14, 255), width=4)
    return img


# === 8. Tarot & Western Astrology / Magic (占星塔罗) ===

def _draw_quill_pen(size: int = 256) -> Image.Image:
    """Mystic twilight-violet feather quill pen with sharp golden nib at top-left."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Golden fountain nib pointing top-left (32, 32)
    nib = [(32, 32), (82, 54), (92, 92), (54, 82)]
    d.polygon(nib, fill=(251, 191, 36, 255), outline=(146, 64, 14, 255), width=5)
    d.line([(34, 34), (72, 72)], fill=(120, 53, 15, 255), width=4)
    # Feather plume body sweeping to bottom-right
    plume_outer = [(82, 82), (144, 72), (206, 118), (228, 214), (178, 224), (116, 198), (72, 144)]
    d.polygon(plume_outer, fill=(139, 92, 246, 255), outline=(76, 29, 149, 255), width=6)
    plume_inner = [(94, 94), (148, 92), (198, 138), (212, 202), (142, 188), (92, 146)]
    d.polygon(plume_inner, fill=(192, 132, 252, 255))
    # Feather notches + golden rachis shaft
    d.line([(76, 76), (222, 222)], fill=(253, 230, 138, 255), width=7)
    # Tiny starlight sparkles on plume
    for sx, sy in [(146, 118), (176, 152), (132, 162)]:
        d.ellipse((sx - 4, sy - 4, sx + 4, sy + 4), fill=(255, 255, 255, 240))
    return img


def _draw_astrolabe(size: int = 256) -> Image.Image:
    """Golden celestial astrolabe compass with crescent moon & top-left pointer needle."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = 138, 138
    # Deep night-sky disc + golden engraved ring
    d.ellipse((cx - 84, cy - 84, cx + 84, cy + 84), fill=(30, 27, 75, 255), outline=(251, 191, 36, 255), width=10)
    d.ellipse((cx - 60, cy - 60, cx + 60, cy + 60), outline=(245, 158, 11, 220), width=4)
    # Crescent moon inside astrolabe
    d.ellipse((cx - 34, cy - 34, cx + 26, cy + 26), fill=(253, 230, 138, 255))
    d.ellipse((cx - 18, cy - 40, cx + 36, cy + 16), fill=(30, 27, 75, 255))
    # Sharp golden pointer needle extending to top-left (30, 30)
    d.polygon([(28, 28), (154, 122), (122, 154)], fill=(252, 211, 77, 255), outline=(146, 64, 14, 255), width=5)
    d.polygon([(28, 28), (138, 138), (122, 154)], fill=(245, 158, 11, 255))
    # Centralviolet-cyan celestial jewel
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(167, 139, 250, 255), outline=(255, 255, 255, 255), width=4)
    return img


def _draw_magic_broom(size: int = 256) -> Image.Image:
    """Enchanted witch broomstick pointing top-left with starry lavender ribbon."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Mahogany wooden handle pointing to top-left (34, 34)
    d.line([(36, 36), (152, 152)], fill=(120, 53, 15, 255), width=18)
    d.line([(38, 38), (148, 148)], fill=(180, 83, 9, 255), width=7)
    d.ellipse((28, 28, 48, 48), fill=(251, 191, 36, 255), outline=(120, 53, 15, 255), width=4)
    # Golden broom bristles flaring out to bottom-right
    bristle = [(136, 156), (156, 136), (232, 186), (218, 218), (186, 232)]
    d.polygon(bristle, fill=(251, 191, 36, 255), outline=(161, 98, 7, 255), width=6)
    for off in (-14, 0, 14):
        d.line([(152, 152), (210 + off // 2, 210 - off // 2)], fill=(180, 83, 9, 200), width=4)
    # Starry lavender binding ribbon
    d.line([(132, 160), (160, 132)], fill=(192, 132, 252, 255), width=14)
    return img


# === 9. Minimalist (极简简约) ===

def _new_hi_canvas(size: int = 256, scale: int = 4):
    """Create a supersampled RGBA canvas for crisp anti-aliased vector shapes."""
    hi = size * scale
    img = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = hi / 256.0

    def pt(x: float, y: float):
        return (x * k, y * k)

    def pts(coords):
        return [(x * k, y * k) for x, y in coords]

    def box(x0: float, y0: float, x1: float, y1: float):
        return (x0 * k, y0 * k, x1 * k, y1 * k)

    def w(px: float) -> int:
        return max(1, int(round(px * k)))

    return img, d, pt, pts, box, w


def _finish_hi(img: Image.Image, size: int) -> Image.Image:
    return img.resize((size, size), Image.Resampling.LANCZOS)


def _draw_minimal_outline(size: int = 256) -> Image.Image:
    """Ultra-clean hollow hairline arrow with dual-contrast edge for light & dark themes."""
    img, d, _, pts, _, w = _new_hi_canvas(size)
    arrow = [(42, 26), (42, 214), (96, 162), (140, 226), (168, 210), (126, 146), (206, 138)]
    closed = arrow + [arrow[0]]
    # Subtle translucent frosted core
    d.polygon(pts(arrow), fill=(255, 255, 255, 42))
    # Crisp white outer halo (extends outward for dark-mode legibility)
    d.line(pts(closed), fill=(255, 255, 255, 240), width=w(15), joint="curve")
    # Razor-sharp charcoal hairline stroke
    d.line(pts(closed), fill=(24, 24, 27, 255), width=w(7), joint="curve")
    return _finish_hi(img, size)


def _draw_minimal_ring(size: int = 256) -> Image.Image:
    """iPadOS-inspired floating translucent ring with precision center dot."""
    img, d, _, _, box, w = _new_hi_canvas(size)
    # Soft frosted disc
    d.ellipse(box(38, 38, 218, 218), fill=(148, 163, 184, 58))
    # Dual-contrast outer ring (subtle dark shadow rim + clean white inner ring)
    d.ellipse(box(38, 38, 218, 218), outline=(15, 23, 42, 165), width=w(11))
    d.ellipse(box(44, 44, 212, 212), outline=(255, 255, 255, 240), width=w(6))
    # Precision center dot with crisp halo
    d.ellipse(box(112, 112, 144, 144), fill=(255, 255, 255, 245))
    d.ellipse(box(117, 117, 139, 139), fill=(15, 23, 42, 255))
    return _finish_hi(img, size)


def _draw_minimal_bauhaus(size: int = 256) -> Image.Image:
    """Swiss/Bauhaus geometric matte-white triangle with vermilion red accent dot."""
    img, d, _, pts, box, w = _new_hi_canvas(size)
    tri = [(34, 28), (54, 214), (212, 108)]
    # Clean matte-white geometric wedge + crisp charcoal edge
    d.polygon(pts(tri), fill=(250, 250, 250, 255), outline=(24, 24, 27, 255), width=w(10))
    # Subtle light-gray geometric fold on lower-right half
    d.polygon(pts([(44, 42), (108, 174), (196, 112)]), fill=(238, 238, 240, 255))
    d.polygon(pts(tri), outline=(24, 24, 27, 255), width=w(10))
    # Iconic Bauhaus vermilion circle nestled in the negative space
    d.ellipse(box(144, 152, 212, 220), fill=(225, 29, 72, 255), outline=(24, 24, 27, 255), width=w(8))
    return _finish_hi(img, size)


def _draw_minimal_obsidian(size: int = 256) -> Image.Image:
    """Matte obsidian faceted arrow with cool-silver hairline rim."""
    img, d, _, pts, _, w = _new_hi_canvas(size)
    outer = [(38, 24), (38, 214), (96, 162), (138, 228), (170, 210), (128, 144), (208, 136)]
    left_facet = [(44, 38), (44, 200), (96, 152), (120, 140)]
    right_facet = [(44, 38), (194, 132), (120, 140)]
    # Base fill
    d.polygon(pts(outer), fill=(17, 24, 39, 255))
    # Faceted shading (matte obsidian left, brushed charcoal right)
    d.polygon(pts(left_facet), fill=(24, 24, 27, 255))
    d.polygon(pts(right_facet), fill=(52, 56, 66, 255))
    # Subtle center ridge highlight
    d.line(pts([(44, 38), (120, 140)]), fill=(148, 163, 184, 140), width=w(3))
    # Crisp cool-silver outer border for dark-mode clarity
    d.polygon(pts(outer), outline=(226, 232, 240, 245), width=w(7))
    return _finish_hi(img, size)


def _draw_minimal_titanium(size: int = 256) -> Image.Image:
    """Industrial satin titanium pointer with crisp metallic bevels."""
    img, d, _, pts, _, w = _new_hi_canvas(size)
    outer = [(38, 24), (38, 214), (96, 162), (138, 228), (170, 210), (128, 144), (208, 136)]
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts(outer), fill=255)
    metal = Image.new("RGBA", img.size, (203, 213, 225, 255))
    md = ImageDraw.Draw(metal)
    # Smooth pixel-by-pixel satin titanium vertical sheen
    hi = img.size[1]
    for py in range(hi):
        t = py / max(1, hi - 1)
        r = int(241 - 56 * t)
        g = int(245 - 52 * t)
        b = int(249 - 44 * t)
        md.line([(0, py), (hi, py)], fill=(r, g, b, 255), width=1)
    # Two-facet metallic light split + crisp center specular ridge
    md.polygon(pts([(38, 24), (208, 136), (124, 144)]), fill=(166, 178, 194, 140))
    md.line(pts([(42, 32), (196, 132)]), fill=(255, 255, 255, 220), width=w(5))
    md.line(pts([(42, 32), (124, 144)]), fill=(255, 255, 255, 190), width=w(4))
    img.paste(metal, (0, 0), mask)
    # Refined gunmetal edge
    d.polygon(pts(outer), outline=(71, 85, 105, 255), width=w(7))
    return _finish_hi(img, size)


def _draw_minimal_morandi(size: int = 256) -> Image.Image:
    """Soft low-saturation Morandi mist-blue & oat-cream rounded arrow."""
    img, d, _, pts, box, w = _new_hi_canvas(size)
    poly = [(50, 40), (58, 198), (114, 154), (196, 130)]
    closed = poly + [poly[0], poly[1]]
    stroke = (88, 102, 114, 255)
    mist_blue = (146, 172, 188, 255)
    oat_cream = (245, 240, 232, 255)

    # Smooth rounded outer border using wide curved-joint contour
    d.line(pts(closed), fill=stroke, width=w(26), joint="curve")
    d.polygon(pts(poly), fill=stroke)
    # Smooth rounded inner mist-blue body
    d.line(pts(closed), fill=mist_blue, width=w(14), joint="curve")
    d.polygon(pts(poly), fill=mist_blue)
    # Warm oat-cream upper-right facet composited cleanly inside inner mask
    inner_mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(inner_mask)
    md.line(pts(closed), fill=255, width=w(14), joint="curve")
    md.polygon(pts(poly), fill=255)
    facet_mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(facet_mask).polygon(pts([(20, 10), (230, 126), (114, 154)]), fill=255)
    # Intersect facet_mask with inner_mask
    from PIL import ImageChops
    clip_mask = ImageChops.darker(inner_mask, facet_mask)
    cream_layer = Image.new("RGBA", img.size, oat_cream)
    img.paste(cream_layer, (0, 0), clip_mask)
    return _finish_hi(img, size)


def _draw_minimal_origami(size: int = 256) -> Image.Image:
    """Airy minimalist folded paper plane pointing top-left."""
    img, d, _, pts, _, w = _new_hi_canvas(size)
    tip = (30, 30)
    upper_wing = [tip, (224, 96), (132, 132)]
    inner_fold = [tip, (132, 132), (104, 168)]
    lower_wing = [tip, (104, 168), (94, 224), (132, 132)]
    # Crisp 3-facet paper shading
    d.polygon(pts(upper_wing), fill=(255, 255, 255, 255))
    d.polygon(pts(lower_wing), fill=(226, 232, 240, 255))
    d.polygon(pts(inner_fold), fill=(148, 163, 184, 255))
    # Clean graphite fold lines & outer outline
    edge = (51, 65, 85, 255)
    d.polygon(pts([tip, (224, 96), (132, 132), (94, 224)]), outline=edge, width=w(7))
    d.line(pts([tip, (132, 132)]), fill=edge, width=w(5))
    d.line(pts([tip, (104, 168)]), fill=edge, width=w(4))
    d.line(pts([(104, 168), (132, 132)]), fill=edge, width=w(4))
    return _finish_hi(img, size)


def _draw_minimal_crosshair(size: int = 256) -> Image.Image:
    """Designer's precision hairline crosshair with open center gap."""
    img, d, _, pts, box, w = _new_hi_canvas(size)
    c = 128
    segs = [
        [(c, 26), (c, 92)],
        [(c, 164), (c, 230)],
        [(26, c), (92, c)],
        [(164, c), (230, c)],
    ]
    # Soft white backing halo for dark-theme visibility
    for seg in segs:
        d.line(pts(seg), fill=(255, 255, 255, 235), width=w(16))
    # Ultra-crisp charcoal arms
    for seg in segs:
        d.line(pts(seg), fill=(24, 24, 27, 255), width=w(7))
    # Subtle micro center dot (sky-blue accent with white halo)
    d.ellipse(box(c - 11, c - 11, c + 11, c + 11), fill=(255, 255, 255, 240))
    d.ellipse(box(c - 6, c - 6, c + 6, c + 6), fill=(14, 165, 233, 255))
    return _finish_hi(img, size)


def _draw_minimal_nib(size: int = 256) -> Image.Image:
    """Minimalist architectural fountain pen nib pointing top-left."""
    img, d, _, pts, box, w = _new_hi_canvas(size)
    # Symmetrical nib along the 45-degree diagonal from (30, 30) to (186, 186)
    nib_poly = [(30, 30), (144, 62), (178, 134), (134, 178), (62, 144)]
    left_half = [(30, 30), (62, 144), (134, 178), (156, 156)]
    right_half = [(30, 30), (144, 62), (178, 134), (156, 156)]
    ink = (30, 41, 59, 255)
    # Two-tone ivory / cool-silver nib faces
    d.polygon(pts(left_half), fill=(248, 250, 252, 255))
    d.polygon(pts(right_half), fill=(226, 232, 240, 255))
    d.polygon(pts(nib_poly), outline=ink, width=w(8))
    # Classic ink slit & breather hole
    d.line(pts([(34, 34), (112, 112)]), fill=ink, width=w(6))
    d.ellipse(box(102, 102, 126, 126), fill=ink)
    # Minimalist dark collar band at base
    collar = [(132, 180), (180, 132), (214, 166), (166, 214)]
    d.polygon(pts(collar), fill=ink, outline=(255, 255, 255, 220), width=w(4))
    return _finish_hi(img, size)


PRESETS: List[PresetDef] = [
    # Minimalist
    PresetDef("minimal-outline", "极细空心", "minimal", "#18181B", False, 0, _draw_minimal_outline),
    PresetDef("minimal-ring", "悬浮圆环", "minimal", "#64748B", False, 0, _draw_minimal_ring),
    PresetDef("minimal-bauhaus", "包豪斯三角", "minimal", "#E11D48", False, 2, _draw_minimal_bauhaus),
    PresetDef("minimal-obsidian", "哑光黑曜石", "minimal", "#334155", False, 2, _draw_minimal_obsidian),
    PresetDef("minimal-titanium", "拉丝钛金属", "minimal", "#94A3B8", False, 2, _draw_minimal_titanium),
    PresetDef("minimal-morandi", "莫兰迪奶油", "minimal", "#7C98AB", False, 2, _draw_minimal_morandi),
    PresetDef("minimal-origami", "极简折纸", "minimal", "#3B82F6", False, 2, _draw_minimal_origami),
    PresetDef("minimal-crosshair", "细线十字", "minimal", "#0EA5E9", False, 0, _draw_minimal_crosshair),
    PresetDef("minimal-nib", "极简钢笔", "minimal", "#1E293B", False, 2, _draw_minimal_nib),
    # Office Meme / Imperial Approval
    PresetDef("imperial-seal", "御批玉玺", "office", "#EF4444", False, 4, _draw_imperial_seal),
    PresetDef("retreat-drum", "退堂鼓", "office", "#F59E0B", False, 4, _draw_retreat_drum),
    PresetDef("green-banana", "禁止蕉绿", "office", "#84CC16", False, 5, _draw_green_banana),
    # Tarot & Astrology
    PresetDef("astrolabe", "黄金星盘", "tarot", "#A78BFA", False, 3, _draw_astrolabe),
    PresetDef("quill-pen", "占星羽笔", "tarot", "#C084FC", False, 3, _draw_quill_pen),
    PresetDef("magic-broom", "魔法飞帚", "tarot", "#FBBF24", False, 4, _draw_magic_broom),
    # Xianxia / Cultivation
    PresetDef("flying-sword", "青莲飞剑", "xianxia", "#2DD4BF", False, 3, _draw_flying_sword),
    PresetDef("talisman", "镇魂符箓", "xianxia", "#F59E0B", False, 4, _draw_talisman),
    PresetDef("taiji", "太极灵印", "xianxia", "#FBBF24", False, 3, _draw_taiji),
    # Cool / Cyber / Gaming
    PresetDef("mecha-arrow", "黑金机甲", "cool", "#F5C451", False, 3, _draw_mecha_arrow),
    PresetDef("lightsaber", "赛博光剑", "cool", "#22D3EE", False, 3, _draw_lightsaber),
    PresetDef("tactical-reticle", "战术准星", "cool", "#22D3EE", False, 3, _draw_tactical_reticle),
    PresetDef("hacker-term", "极客终端", "cool", "#22C55E", False, 3, _draw_hacker_term),
    PresetDef("starfighter", "星际战机", "cool", "#38BDF8", False, 4, _draw_starfighter),
    PresetDef("diamond-sword", "像素钻剑", "cool", "#22D3EE", True, 4, _draw_diamond_sword),
    # Pets
    PresetDef("orange-cat", "橘猫大王", "pets", "#FF6B9D", False, 5, _draw_orange_cat),
    PresetDef("shiba", "柴犬团子", "pets", "#FF9F1C", False, 5, _draw_shiba),
    PresetDef("panda", "呆萌熊猫", "pets", "#4ADE80", False, 5, _draw_panda),
    PresetDef("capybara", "卡皮巴拉", "pets", "#FB923C", False, 5, _draw_capybara),
    PresetDef("duck", "咸鱼小鸭", "pets", "#FACC15", False, 5, _draw_duck),
    # Food & Office
    PresetDef("iced-coffee", "冰美式", "food", "#D97706", False, 5, _draw_iced_coffee),
    PresetDef("muyu", "电子木鱼", "food", "#F59E0B", False, 5, _draw_muyu),
    PresetDef("boba-tea", "珍珠奶茶", "food", "#F472B6", False, 5, _draw_boba_tea),
    PresetDef("fried-egg", "荷包蛋", "food", "#FBBF24", False, 5, _draw_fried_egg),
    PresetDef("strawberry", "草莓小甜", "food", "#FF4D6D", False, 5, _draw_strawberry),
    PresetDef("onigiri", "微笑饭团", "food", "#34D399", False, 5, _draw_onigiri),
    # Tech & Magic
    PresetDef("glass-arrow", "液态玻璃", "tech", "#60A5FA", False, 3, _draw_glass_arrow),
    PresetDef("cyber-arrow", "赛博箭头", "tech", "#22D3EE", False, 3, _draw_cyber_arrow),
    PresetDef("magic-wand", "星光魔棒", "tech", "#F472B6", False, 4, _draw_magic_wand),
    PresetDef("pixel-hand", "像素小手", "tech", "#818CF8", True, 4, _draw_pixel_hand),
    PresetDef("pixel-alien", "像素外星", "tech", "#38BDF8", True, 4, _draw_pixel_alien),
    # Vibe & Seasonal
    PresetDef("ghost", "软萌幽灵", "season", "#A78BFA", False, 5, _draw_ghost),
    PresetDef("sakura", "樱花团子", "season", "#FF8FAB", False, 5, _draw_sakura),
    PresetDef("snowman", "圣诞雪人", "season", "#60A5FA", False, 5, _draw_snowman),
    PresetDef("ingot", "新年元宝", "season", "#F59E0B", False, 5, _draw_ingot),
]

PRESETS_BY_ID: Dict[str, PresetDef] = {p.id: p for p in PRESETS}
