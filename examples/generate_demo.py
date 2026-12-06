#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "pillow>=10.0.0",
# ]
# ///
"""Generate a cute sample mascot PNG (orange cat) to demo and test custom-cursor-skill."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw


def draw_demo_cat(out_path: Path, size: int = 256) -> Path:
    """Draw a clean, adorable orange tabby cat head on a pastel solid background (to test bg removal too)."""
    img = Image.new("RGBA", (size, size), (242, 246, 255, 255))
    d = ImageDraw.Draw(img)

    # Ears (orange triangles + pink inner ears)
    d.polygon([(52, 118), (64, 34), (118, 84)], fill=(255, 168, 76, 255), outline=(66, 42, 28, 255), width=6)
    d.polygon([(204, 118), (192, 34), (138, 84)], fill=(255, 168, 76, 255), outline=(66, 42, 28, 255), width=6)
    d.polygon([(66, 102), (72, 54), (104, 86)], fill=(255, 194, 204, 255))
    d.polygon([(190, 102), (184, 54), (152, 86)], fill=(255, 194, 204, 255))

    # Head oval
    d.ellipse((42, 66, 214, 224), fill=(255, 178, 92, 255), outline=(66, 42, 28, 255), width=6)

    # Forehead tabby stripes
    d.rounded_rectangle((121, 74, 135, 102), radius=6, fill=(224, 122, 42, 255))
    d.rounded_rectangle((100, 78, 112, 98), radius=5, fill=(224, 122, 42, 255))
    d.rounded_rectangle((144, 78, 156, 98), radius=5, fill=(224, 122, 42, 255))

    # Cream muzzle patch
    d.ellipse((86, 146, 170, 208), fill=(255, 244, 224, 255))

    # Eyes + highlights
    d.ellipse((80, 124, 108, 152), fill=(46, 32, 26, 255))
    d.ellipse((148, 124, 176, 152), fill=(46, 32, 26, 255))
    d.ellipse((87, 129, 97, 139), fill=(255, 255, 255, 255))
    d.ellipse((155, 129, 165, 139), fill=(255, 255, 255, 255))

    # Rosy cheeks
    d.ellipse((62, 156, 88, 174), fill=(255, 150, 168, 180))
    d.ellipse((168, 156, 194, 174), fill=(255, 150, 168, 180))

    # Nose + cute ":3" mouth
    d.polygon([(128, 166), (118, 156), (138, 156)], fill=(255, 118, 138, 255))
    d.arc((106, 162, 128, 182), start=0, end=180, fill=(66, 42, 28, 255), width=4)
    d.arc((128, 162, 150, 182), start=0, end=180, fill=(66, 42, 28, 255), width=4)

    # Whiskers
    for y_off in (-8, 6):
        d.line([(30, 156 + y_off), (66, 160 + y_off)], fill=(66, 42, 28, 255), width=4)
        d.line([(226, 156 + y_off), (190, 160 + y_off)], fill=(66, 42, 28, 255), width=4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return out_path


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "demo_cat.png"
    saved = draw_demo_cat(target)
    print(f"Saved demo mascot to: {saved}")
