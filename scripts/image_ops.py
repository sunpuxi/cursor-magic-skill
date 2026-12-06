"""Image processing, background removal, sticker styling, and multi-state cursor generator."""

from __future__ import annotations

import math
from collections import deque
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

from cursor_formats import CursorSpec


def has_meaningful_alpha(img: Image.Image, threshold: float = 0.03) -> bool:
    """Return True if at least `threshold` fraction of pixels are transparent."""
    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    hist = alpha.histogram()
    total = rgba.width * rgba.height
    transparent = sum(hist[:128])
    return (transparent / max(1, total)) >= threshold


def _flood_fill_remove_bg(img: Image.Image, tolerance: int = 38) -> Image.Image:
    """Remove background connected to image borders using color-distance BFS."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    # Sample border pixels to find dominant background colors (corners + mid-edges)
    sample_coords = [
        (0, 0),
        (w - 1, 0),
        (0, h - 1),
        (w - 1, h - 1),
        (w // 2, 0),
        (w // 2, h - 1),
        (0, h // 2),
        (w - 1, h // 2),
    ]
    seeds = [px[x, y][:3] for x, y in sample_coords]

    tol_sq = tolerance * tolerance

    def is_bg_color(rgb: Tuple[int, int, int]) -> bool:
        r, g, b = rgb
        for sr, sg, sb in seeds:
            dr = r - sr
            dg = g - sg
            db = b - sb
            if dr * dr + dg * dg + db * db <= tol_sq:
                return True
        return False

    visited = bytearray(w * h)
    removed = bytearray(w * h)
    q: deque[Tuple[int, int]] = deque()

    # Enqueue all border pixels matching background color
    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx] and is_bg_color(px[x, y][:3]):
                visited[idx] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx] and is_bg_color(px[x, y][:3]):
                visited[idx] = 1
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        removed[cy * w + cx] = 1
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx]:
                    visited[nidx] = 1
                    if is_bg_color(px[nx, ny][:3]):
                        q.append((nx, ny))

    out = rgba.copy()
    out_px = out.load()
    for y in range(h):
        row_off = y * w
        for x in range(w):
            if removed[row_off + x]:
                r, g, b, _ = out_px[x, y]
                out_px[x, y] = (r, g, b, 0)

    # Smooth 1px halo around cut edges
    alpha = out.getchannel("A").filter(ImageFilter.GaussianBlur(radius=0.6))
    out.putalpha(alpha)
    return out


def remove_background(img: Image.Image, mode: str = "auto", tolerance: int = 38) -> Image.Image:
    """Remove background using rembg (if available) or border flood-fill."""
    rgba = img.convert("RGBA")
    if mode == "none":
        return rgba

    if mode == "auto" and has_meaningful_alpha(rgba):
        return rgba

    if mode in ("auto", "rembg"):
        try:
            from rembg import remove as rembg_remove  # type: ignore

            return rembg_remove(rgba).convert("RGBA")
        except ImportError:
            if mode == "rembg":
                raise RuntimeError(
                    "rembg is not installed. Run `pip install rembg onnxruntime` or use `--remove-bg flood`."
                )

    return _flood_fill_remove_bg(rgba, tolerance=tolerance)


def crop_to_content(img: Image.Image, alpha_threshold: int = 16) -> Image.Image:
    """Crop transparent margins around the subject."""
    rgba = img.convert("RGBA")
    alpha = rgba.getchannel("A")
    mask = alpha.point(lambda a: 255 if a >= alpha_threshold else 0)
    bbox = mask.getbbox()
    if not bbox:
        return rgba
    return rgba.crop(bbox)


def _parse_hex_color(color_str: str) -> Tuple[int, int, int]:
    s = color_str.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return (255, 255, 255)
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def render_sticker_canvas(
    subject: Image.Image,
    canvas_size: int = 128,
    content_scale: float = 0.78,
    offset_xy: Tuple[int, int] = (0, 0),
    outline_px: int = 5,
    outline_color: Tuple[int, int, int] = (255, 255, 255),
    dark_rim: bool = True,
    shadow: bool = True,
    pixel_art: bool = False,
) -> Image.Image:
    """Place cropped subject onto a square RGBA canvas with sticker outline & drop shadow."""
    cropped = crop_to_content(subject)

    if pixel_art:
        # Quantize into crisp pixel-art style
        px_dim = 22
        cropped.thumbnail((px_dim, px_dim), Image.Resampling.LANCZOS)
        cropped = cropped.quantize(colors=24, method=Image.Quantize.FASTOCTREE).convert("RGBA")

    max_dim = max(8, int(canvas_size * content_scale))
    sw, sh = cropped.size
    scale = min(max_dim / max(1, sw), max_dim / max(1, sh))
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    resample = Image.Resampling.NEAREST if pixel_art else Image.Resampling.LANCZOS
    resized = cropped.resize((nw, nh), resample)

    base = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    px = (canvas_size - nw) // 2 + offset_xy[0]
    py = (canvas_size - nh) // 2 + offset_xy[1]
    base.paste(resized, (px, py), resized)

    alpha = base.getchannel("A")
    # Build dilated mask for white sticker outline
    result = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))

    if outline_px > 0:
        # MaxFilter requires odd kernel size >= 3
        k = max(3, outline_px * 2 + 1)
        outline_mask = alpha.filter(ImageFilter.MaxFilter(k))
        if not pixel_art:
            outline_mask = outline_mask.filter(ImageFilter.GaussianBlur(0.8))
            outline_mask = outline_mask.point(lambda a: 255 if a > 90 else int(a * 2.5))

        if shadow:
            sh_mask = outline_mask.filter(ImageFilter.GaussianBlur(3.2))
            sh_layer = Image.new("RGBA", (canvas_size, canvas_size), (18, 22, 32, 0))
            sh_alpha = sh_mask.point(lambda a: int(a * 0.34))
            sh_layer.putalpha(sh_alpha)
            result.alpha_composite(sh_layer, (2, 4))

        if dark_rim:
            rim_mask = outline_mask.filter(ImageFilter.MaxFilter(3))
            rim_layer = Image.new("RGBA", (canvas_size, canvas_size), (28, 30, 38, 0))
            rim_layer.putalpha(rim_mask.point(lambda a: int(a * 0.72)))
            result.alpha_composite(rim_layer)

        outline_layer = Image.new("RGBA", (canvas_size, canvas_size), (*outline_color, 0))
        outline_layer.putalpha(outline_mask)
        result.alpha_composite(outline_layer)
    elif shadow:
        sh_mask = alpha.filter(ImageFilter.GaussianBlur(3.0))
        sh_layer = Image.new("RGBA", (canvas_size, canvas_size), (18, 22, 32, 0))
        sh_layer.putalpha(sh_mask.point(lambda a: int(a * 0.35)))
        result.alpha_composite(sh_layer, (2, 4))

    result.alpha_composite(base)
    return result


def draw_mini_pointer_tip(canvas: Image.Image) -> Image.Image:
    """Draw a crisp mini cursor arrow at (0, 0) so click precision is unmistakable."""
    out = canvas.copy()
    w, h = out.size
    s = w / 128.0
    draw = ImageDraw.Draw(out)

    # Outer white halo + dark outline + crisp white fill
    pts = [
        (int(round(2 * s)), int(round(2 * s))),
        (int(round(2 * s)), int(round(44 * s))),
        (int(round(14 * s)), int(round(33 * s))),
        (int(round(24 * s)), int(round(48 * s))),
        (int(round(31 * s)), int(round(44 * s))),
        (int(round(22 * s)), int(round(29 * s))),
        (int(round(36 * s)), int(round(28 * s))),
    ]
    # Dark outer border
    draw.polygon(pts, fill=(255, 255, 255, 255), outline=(24, 24, 30, 255), width=max(2, int(round(4 * s))))
    return out


def _draw_sparkle_badge(canvas: Image.Image, accent: Tuple[int, int, int] = (255, 107, 157)) -> Image.Image:
    """Draw a cute 4-point sparkle + heart dot badge for Link/Pointer state."""
    out = canvas.copy()
    w = out.size[0]
    s = w / 128.0
    draw = ImageDraw.Draw(out)

    cx, cy = int(round(100 * s)), int(round(26 * s))
    r_out = int(round(18 * s))
    r_in = int(round(6 * s))
    star = [
        (cx, cy - r_out),
        (cx + r_in, cy - r_in),
        (cx + r_out, cy),
        (cx + r_in, cy + r_in),
        (cx, cy + r_out),
        (cx - r_in, cy + r_in),
        (cx - r_out, cy),
        (cx - r_in, cy - r_in),
    ]
    draw.polygon(star, fill=(*accent, 255), outline=(255, 255, 255, 255), width=max(2, int(round(3 * s))))

    # Small companion dot
    dx, dy, dr = int(round(112 * s)), int(round(48 * s)), max(3, int(round(5 * s)))
    draw.ellipse((dx - dr, dy - dr, dx + dr, dy + dr), fill=(255, 214, 70, 255), outline=(255, 255, 255, 255), width=max(1, int(round(2 * s))))
    return out


def _draw_ibeam_badge(canvas: Image.Image) -> Image.Image:
    """Draw a crisp I-beam indicator on the left for Text selection state."""
    out = canvas.copy()
    w = out.size[0]
    s = w / 128.0
    draw = ImageDraw.Draw(out)

    x = int(round(22 * s))
    y0, y1 = int(round(14 * s)), int(round(114 * s))
    cap = int(round(12 * s))

    # White halo first
    halo_w = max(5, int(round(11 * s)))
    draw.line([(x, y0), (x, y1)], fill=(255, 255, 255, 255), width=halo_w)
    draw.line([(x - cap, y0), (x + cap, y0)], fill=(255, 255, 255, 255), width=halo_w)
    draw.line([(x - cap, y1), (x + cap, y1)], fill=(255, 255, 255, 255), width=halo_w)

    # Dark core
    core_w = max(2, int(round(5 * s)))
    draw.line([(x, y0), (x, y1)], fill=(30, 32, 40, 255), width=core_w)
    draw.line([(x - cap, y0), (x + cap, y0)], fill=(30, 32, 40, 255), width=core_w)
    draw.line([(x - cap, y1), (x + cap, y1)], fill=(30, 32, 40, 255), width=core_w)
    return out


def _draw_forbidden_badge(canvas: Image.Image) -> Image.Image:
    """Slightly desaturate and add a crisp red forbidden badge."""
    out = ImageEnhance.Color(canvas).enhance(0.45)
    w = out.size[0]
    s = w / 128.0
    draw = ImageDraw.Draw(out)

    cx, cy = int(round(94 * s)), int(round(94 * s))
    r = int(round(24 * s))
    draw.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill=(255, 255, 255, 255))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(235, 64, 78, 255), width=max(3, int(round(6 * s))))
    off = int(round(r * 0.68))
    draw.line([(cx - off, cy - off), (cx + off, cy + off)], fill=(235, 64, 78, 255), width=max(3, int(round(6 * s))))
    return out


def _draw_move_badge(canvas: Image.Image) -> Image.Image:
    """Draw a subtle 4-way arrow badge at bottom-right."""
    out = canvas.copy()
    w = out.size[0]
    s = w / 128.0
    draw = ImageDraw.Draw(out)

    cx, cy = int(round(96 * s)), int(round(96 * s))
    r = int(round(22 * s))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 240), outline=(30, 34, 46, 255), width=max(2, int(round(3 * s))))
    arm = int(round(13 * s))
    lw = max(2, int(round(3 * s)))
    draw.line([(cx - arm, cy), (cx + arm, cy)], fill=(30, 34, 46, 255), width=lw)
    draw.line([(cx, cy - arm), (cx, cy + arm)], fill=(30, 34, 46, 255), width=lw)
    return out


def _build_precision_cursor(subject: Image.Image, canvas_size: int = 128) -> Image.Image:
    """Create a centered crosshair with a miniature mascot in the corner."""
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    c = canvas_size // 2
    s = canvas_size / 128.0
    gap = int(round(10 * s))
    arm = int(round(44 * s))

    # White halo
    for pts in [
        [(c - arm, c), (c - gap, c)],
        [(c + gap, c), (c + arm, c)],
        [(c, c - arm), (c, c - gap)],
        [(c, c + gap), (c, c + arm)],
    ]:
        draw.line(pts, fill=(255, 255, 255, 255), width=max(4, int(round(9 * s))))
        draw.line(pts, fill=(26, 28, 36, 255), width=max(2, int(round(4 * s))))

    # Center dot
    r = max(2, int(round(3 * s)))
    draw.ellipse((c - r, c - r, c + r, c + r), fill=(255, 92, 138, 255))

    # Tiny mascot in bottom-right
    mini = render_sticker_canvas(subject, canvas_size=canvas_size, content_scale=0.34, offset_xy=(int(34 * s), int(34 * s)), outline_px=3, shadow=False)
    canvas.alpha_composite(mini)
    return canvas


def _build_busy_frames(
    base_sticker: Image.Image,
    n_frames: int = 8,
    accent: Tuple[int, int, int] = (255, 138, 92),
) -> List[Image.Image]:
    """Generate smooth animated frames: gentle bounce/wobble + orbiting dots."""
    w, h = base_sticker.size
    s = w / 128.0
    frames: List[Image.Image] = []

    for i in range(n_frames):
        theta = (2.0 * math.pi * i) / n_frames
        angle = math.sin(theta) * 9.0  # +/- 9 deg cute wobble
        dy = int(round(math.sin(theta * 2) * 3.5 * s))

        rotated = base_sticker.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False)
        frame = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        frame.alpha_composite(rotated, (0, dy))

        # Orbiting loading dots around outer edge
        draw = ImageDraw.Draw(frame)
        cx, cy = w / 2.0, h / 2.0
        orbit_r = 52.0 * s
        for k in range(3):
            a = theta + k * (2.0 * math.pi / 3.0)
            dx = cx + math.cos(a) * orbit_r
            dy_dot = cy + math.sin(a) * orbit_r
            dot_r = (6.5 - k * 1.1) * s
            alpha = 255 - k * 45
            draw.ellipse(
                (dx - dot_r, dy_dot - dot_r, dx + dot_r, dy_dot + dot_r),
                fill=(*accent, alpha),
                outline=(255, 255, 255, alpha),
                width=max(1, int(round(2 * s))),
            )
        frames.append(frame)

    return frames


def _build_working_frames(
    normal_cursor: Image.Image,
    n_frames: int = 8,
    accent: Tuple[int, int, int] = (76, 175, 255),
) -> List[Image.Image]:
    """Generate animated 'working in background' frames: normal cursor + mini spinner."""
    w, h = normal_cursor.size
    s = w / 128.0
    frames: List[Image.Image] = []
    cx, cy = int(round(98 * s)), int(round(98 * s))
    r = int(round(19 * s))

    for i in range(n_frames):
        frame = normal_cursor.copy()
        draw = ImageDraw.Draw(frame)
        # White backing circle
        draw.ellipse((cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), fill=(255, 255, 255, 235))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(220, 226, 236, 255), width=max(2, int(round(5 * s))))
        start_deg = (360.0 * i) / n_frames
        draw.arc(
            (cx - r, cy - r, cx + r, cy + r),
            start=start_deg,
            end=start_deg + 135,
            fill=(*accent, 255),
            width=max(2, int(round(5 * s))),
        )
        frames.append(frame)

    return frames


def parse_hotspot_arg(hotspot_str: str, with_tip: bool) -> Tuple[float, float]:
    """Parse hotspot preset ('auto', 'top-left', 'center') or 'x,y' normalized/pixel pair."""
    s = hotspot_str.strip().lower()
    if s == "auto":
        return (0.02, 0.02) if with_tip else (0.15, 0.15)
    if s in ("top-left", "tl"):
        return (0.02, 0.02)
    if s in ("center", "mid"):
        return (0.5, 0.5)
    if "," in s:
        parts = s.split(",", 1)
        x, y = float(parts[0]), float(parts[1])
        # Support either 0..1 normalized or 0..32/64 pixel coords
        if x > 1.0 or y > 1.0:
            x = min(1.0, max(0.0, x / 32.0))
            y = min(1.0, max(0.0, y / 32.0))
        return (x, y)
    return (0.02, 0.02)


def build_cursor_pack(
    primary_img: Image.Image,
    *,
    remove_bg_mode: str = "auto",
    bg_tolerance: int = 38,
    outline_px: int = 5,
    outline_color: str = "#FFFFFF",
    accent_color: str = "#FF6B9D",
    with_tip: bool = True,
    pixel_art: bool = False,
    hotspot_str: str = "auto",
    state_images: Optional[Dict[str, Image.Image]] = None,
    canvas_size: int = 128,
) -> List[CursorSpec]:
    """Build a cohesive 8-state CursorSpec list from one primary image (+ optional per-state overrides)."""
    state_images = state_images or {}
    outline_rgb = _parse_hex_color(outline_color)
    accent_rgb = _parse_hex_color(accent_color)
    base_hotspot = parse_hotspot_arg(hotspot_str, with_tip=with_tip)

    def prep(img: Image.Image) -> Image.Image:
        return remove_background(img, mode=remove_bg_mode, tolerance=bg_tolerance)

    primary_clean = prep(primary_img)
    clean_overrides = {k: prep(v) for k, v in state_images.items()}

    # Slight bottom-right offset when mini pointer tip is enabled
    tip_offset = (int(canvas_size * 0.08), int(canvas_size * 0.08)) if with_tip else (0, 0)
    content_scale = 0.72 if with_tip else 0.80

    def make_sticker(subj: Image.Image, offset: Tuple[int, int] = tip_offset, scale: float = content_scale) -> Image.Image:
        return render_sticker_canvas(
            subj,
            canvas_size=canvas_size,
            content_scale=scale,
            offset_xy=offset,
            outline_px=outline_px,
            outline_color=outline_rgb,
            dark_rim=True,
            shadow=True,
            pixel_art=pixel_art,
        )

    # 1. Normal
    normal_base = make_sticker(clean_overrides.get("normal", primary_clean))
    normal_img = draw_mini_pointer_tip(normal_base) if with_tip else normal_base

    # 2. Link / Pointer
    link_subj = clean_overrides.get("link", primary_clean)
    link_sticker = make_sticker(link_subj)
    if "link" not in clean_overrides:
        # Cute tilt + sparkle badge when derived from single image
        link_sticker = link_sticker.rotate(-10, resample=Image.Resampling.BICUBIC, expand=False)
        link_sticker = _draw_sparkle_badge(link_sticker, accent=accent_rgb)
    link_img = draw_mini_pointer_tip(link_sticker) if with_tip else link_sticker

    # 3. Busy (animated 8 frames)
    busy_subj = clean_overrides.get("busy", primary_clean)
    busy_center = make_sticker(busy_subj, offset=(0, 0), scale=0.66)
    busy_frames = _build_busy_frames(busy_center, n_frames=8, accent=accent_rgb)

    # 4. Working in background (animated 8 frames)
    working_base = make_sticker(clean_overrides.get("working", primary_clean))
    if with_tip:
        working_base = draw_mini_pointer_tip(working_base)
    working_frames = _build_working_frames(working_base, n_frames=8, accent=accent_rgb)

    # 5. Text (I-beam)
    text_subj = clean_overrides.get("text", primary_clean)
    text_sticker = make_sticker(text_subj, offset=(int(canvas_size * 0.14), int(canvas_size * 0.04)), scale=0.62)
    text_img = _draw_ibeam_badge(text_sticker)

    # 6. Unavailable
    unavail_subj = clean_overrides.get("unavailable", primary_clean)
    unavail_base = make_sticker(unavail_subj)
    if with_tip:
        unavail_base = draw_mini_pointer_tip(unavail_base)
    unavail_img = _draw_forbidden_badge(unavail_base)

    # 7. Precision
    precision_img = _build_precision_cursor(clean_overrides.get("precision", primary_clean), canvas_size=canvas_size)

    # 8. Move
    move_subj = clean_overrides.get("move", primary_clean)
    move_base = make_sticker(move_subj, offset=(0, 0), scale=0.74)
    move_img = _draw_move_badge(move_base)

    return [
        CursorSpec(role="normal", frames=[normal_img], hotspot=base_hotspot),
        CursorSpec(role="link", frames=[link_img], hotspot=base_hotspot),
        CursorSpec(role="busy", frames=busy_frames, hotspot=(0.5, 0.5), frame_duration_ms=105),
        CursorSpec(role="working", frames=working_frames, hotspot=base_hotspot, frame_duration_ms=95),
        CursorSpec(role="text", frames=[text_img], hotspot=(0.17, 0.5)),
        CursorSpec(role="unavailable", frames=[unavail_img], hotspot=base_hotspot),
        CursorSpec(role="precision", frames=[precision_img], hotspot=(0.5, 0.5)),
        CursorSpec(role="move", frames=[move_img], hotspot=(0.5, 0.5)),
    ]
