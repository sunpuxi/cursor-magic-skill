#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "pillow>=10.0.0",
# ]
# ///
"""Build custom Windows (.cur/.ani/.inf) & macOS Mousecape (.cape) cursor packs from any image."""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Dict

# Ensure sibling modules import cleanly whether invoked directly or via uv run
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from PIL import Image

from cursor_formats import encode_mousecape, export_windows_pack
from image_ops import build_cursor_pack
from preview_gen import generate_preview_html


def _slugify(name: str) -> str:
    cleaned = "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-")
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned or "custom-cursor"


def _parse_state_images(items: list[str]) -> Dict[str, Image.Image]:
    result: Dict[str, Image.Image] = {}
    valid_roles = {"normal", "link", "busy", "working", "text", "unavailable", "precision", "move"}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Invalid --state-image '{item}'. Expected format: role=path/to/img.png")
        role, path_str = item.split("=", 1)
        role = role.strip().lower()
        if role not in valid_roles:
            raise ValueError(f"Unknown cursor role '{role}'. Choose from: {', '.join(sorted(valid_roles))}")
        img_path = Path(path_str.strip()).expanduser().resolve()
        if not img_path.exists():
            raise FileNotFoundError(f"State image not found: {img_path}")
        result[role] = Image.open(img_path).convert("RGBA")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Turn any photo/sticker/AI illustration into a full Windows & macOS custom cursor pack."
    )
    parser.add_argument("--input", "-i", required=True, help="Path to primary image (PNG/JPG/WEBP)")
    parser.add_argument("--name", "-n", default="", help="Cursor pack display name")
    parser.add_argument("--out", "-o", default="", help="Output directory")
    parser.add_argument(
        "--platform",
        choices=["all", "windows", "macos", "auto"],
        default="all",
        help="Target export format (default: all)",
    )
    parser.add_argument(
        "--remove-bg",
        choices=["auto", "rembg", "flood", "none"],
        default="auto",
        help="Background removal strategy (default: auto)",
    )
    parser.add_argument("--bg-tolerance", type=int, default=38, help="Flood-fill color tolerance (default: 38)")
    parser.add_argument("--outline", type=int, default=5, help="Sticker outline thickness in px at 128px canvas (0=off)")
    parser.add_argument("--outline-color", default="#FFFFFF", help="Sticker outline hex color (default: #FFFFFF)")
    parser.add_argument("--accent-color", default="#FF6B9D", help="Accent hex color for sparkles & spinners")
    parser.add_argument("--with-tip", action="store_true", help="Overlay a mini pointer arrow tip at top-left (off by default)")
    parser.add_argument("--pixel-art", action="store_true", help="Convert subject into retro pixel-art style")
    parser.add_argument("--hotspot", default="auto", help="Hotspot preset (auto|top-left|center) or x,y")
    parser.add_argument(
        "--state-image",
        action="append",
        default=[],
        help="Override a specific state with another image, e.g. --state-image link=paw.png",
    )
    parser.add_argument("--open-preview", action="store_true", help="Open preview.html in default browser")
    parser.add_argument("--install", action="store_true", help="Install/apply cursor pack to current OS")
    args = parser.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        print(f"Error: input image not found: {input_path}", file=sys.stderr)
        return 1

    pack_name = args.name.strip() or input_path.stem
    slug = _slugify(pack_name)
    out_dir = Path(args.out).expanduser().resolve() if args.out else (Path.cwd() / "output" / slug)
    out_dir.mkdir(parents=True, exist_ok=True)

    host_os = platform.system().lower()
    target = args.platform
    if target == "auto":
        target = "windows" if host_os == "windows" else ("macos" if host_os == "darwin" else "all")

    primary_img = Image.open(input_path).convert("RGBA")
    state_images = _parse_state_images(args.state_image)

    specs = build_cursor_pack(
        primary_img,
        remove_bg_mode=args.remove_bg,
        bg_tolerance=args.bg_tolerance,
        outline_px=args.outline,
        outline_color=args.outline_color,
        accent_color=args.accent_color,
        with_tip=args.with_tip,
        pixel_art=args.pixel_art,
        hotspot_str=args.hotspot,
        state_images=state_images,
    )

    manifest: Dict[str, object] = {
        "name": pack_name,
        "slug": slug,
        "host_os": host_os,
        "outputs": {},
    }

    # Export PNG previews for inspection + pure pet.png (always without pointer arrow tip)
    png_dir = out_dir / "png"
    png_dir.mkdir(exist_ok=True)
    for spec in specs:
        spec.frames[0].save(png_dir / f"{spec.role}.png", format="PNG")

    from image_ops import _parse_hex_color, remove_background, render_sticker_canvas

    pure_pet = render_sticker_canvas(
        remove_background(primary_img, mode=args.remove_bg, tolerance=args.bg_tolerance),
        canvas_size=128,
        content_scale=0.80,
        offset_xy=(0, 0),
        outline_px=args.outline,
        outline_color=_parse_hex_color(args.outline_color),
        dark_rim=True,
        shadow=True,
        pixel_art=args.pixel_art,
    )
    pet_png_path = png_dir / "pet.png"
    pure_pet.save(pet_png_path, format="PNG")
    manifest["outputs"]["pet_png"] = str(pet_png_path)

    # Export Windows (.cur / .ani / install.inf)
    if target in ("all", "windows"):
        win_dir = out_dir / "windows"
        win_files = export_windows_pack(specs, win_dir, scheme_name=pack_name)
        manifest["outputs"]["windows_dir"] = str(win_dir)
        manifest["outputs"]["windows_inf"] = str(win_files["inf"])

    # Export macOS Mousecape (.cape)
    if target in ("all", "macos"):
        mac_dir = out_dir / "macos"
        mac_dir.mkdir(exist_ok=True)
        cape_path = mac_dir / f"{slug}.cape"
        cape_bytes = encode_mousecape(specs, cape_name=pack_name)
        cape_path.write_bytes(cape_bytes)
        manifest["outputs"]["macos_cape"] = str(cape_path)

    # Export Interactive HTML Playground
    preview_path = generate_preview_html(
        specs,
        pack_name=pack_name,
        out_path=out_dir / "preview.html",
        pet_image=pure_pet,
    )
    manifest["outputs"]["preview_html"] = str(preview_path)

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(manifest, ensure_ascii=False, indent=2))

    if args.open_preview:
        webbrowser.open(preview_path.as_uri())

    if args.install:
        installer = SCRIPT_DIR / "install_cursor.py"
        cmd = [sys.executable, str(installer), "apply", "--pack-dir", str(out_dir)]
        subprocess.run(cmd, check=False)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
