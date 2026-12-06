"""Pure-Python encoders for Windows (.cur, .ani, .inf) and macOS Mousecape (.cape) cursors."""

from __future__ import annotations

import io
import plistlib
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

from PIL import Image


@dataclass
class CursorSpec:
    """Represents a single logical cursor (static or animated)."""

    role: str  # e.g. "normal", "link", "busy", "working", "text", "unavailable", "precision", "move"
    frames: List[Image.Image]  # RGBA images at base high-res (e.g. 64x64 or 128x128)
    hotspot: Tuple[float, float] = (0.0, 0.0)  # Normalized (0..1, 0..1) relative to canvas
    frame_duration_ms: int = 110  # Only used when len(frames) > 1
    sizes: Tuple[int, ...] = (32, 48, 64)

    @property
    def is_animated(self) -> bool:
        return len(self.frames) > 1


def _rgba_to_dib_bytes(img: Image.Image) -> bytes:
    """Encode an RGBA PIL Image as a 32-bit BGRA DIB (BITMAPINFOHEADER + XOR + AND masks)."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    pixels = rgba.tobytes()  # RGBA top-down

    # XOR mask: bottom-up BGRA
    xor_rows = bytearray()
    row_stride = w * 4
    for y in range(h - 1, -1, -1):
        start = y * row_stride
        row = pixels[start : start + row_stride]
        for x in range(0, row_stride, 4):
            r, g, b, a = row[x], row[x + 1], row[x + 2], row[x + 3]
            xor_rows.extend((b, g, r, a))

    # AND mask: bottom-up 1bpp, each row padded to 4-byte boundary
    and_row_bytes = ((w + 31) // 32) * 4
    and_rows = bytearray()
    for y in range(h - 1, -1, -1):
        start = y * row_stride
        row_bits = bytearray(and_row_bytes)
        for x in range(w):
            alpha = pixels[start + x * 4 + 3]
            if alpha == 0:
                row_bits[x // 8] |= 1 << (7 - (x % 8))
        and_rows.extend(row_bits)

    image_size = len(xor_rows) + len(and_rows)
    header = struct.pack(
        "<IiiHHIIiiII",
        40,  # biSize
        w,  # biWidth
        h * 2,  # biHeight (XOR + AND)
        1,  # biPlanes
        32,  # biBitCount
        0,  # biCompression (BI_RGB)
        image_size,  # biSizeImage
        0,  # biXPelsPerMeter
        0,  # biYPelsPerMeter
        0,  # biClrUsed
        0,  # biClrImportant
    )
    return header + bytes(xor_rows) + bytes(and_rows)


def _resize_frame(img: Image.Image, size: int) -> Image.Image:
    if img.size == (size, size):
        return img.convert("RGBA")
    return img.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)


def _clamp_hotspot(norm_xy: Tuple[float, float], size: int) -> Tuple[int, int]:
    hx = int(round(norm_xy[0] * (size - 1)))
    hy = int(round(norm_xy[1] * (size - 1)))
    return max(0, min(size - 1, hx)), max(0, min(size - 1, hy))


def encode_cur(
    img: Image.Image,
    hotspot: Tuple[float, float] = (0.0, 0.0),
    sizes: Sequence[int] = (32, 48, 64),
) -> bytes:
    """Encode a PIL image into a multi-resolution Windows .cur binary."""
    valid_sizes = [s for s in sizes if 1 <= s <= 256]
    if not valid_sizes:
        valid_sizes = [32]

    entries: List[Tuple[int, int, int, bytes]] = []
    for sz in valid_sizes:
        resized = _resize_frame(img, sz)
        dib = _rgba_to_dib_bytes(resized)
        hx, hy = _clamp_hotspot(hotspot, sz)
        entries.append((sz, hx, hy, dib))

    count = len(entries)
    header = struct.pack("<HHH", 0, 2, count)  # type=2 for CUR
    offset = 6 + 16 * count
    directory = bytearray()
    payload = bytearray()

    for sz, hx, hy, dib in entries:
        dim = 0 if sz == 256 else sz
        directory.extend(
            struct.pack(
                "<BBBBHHII",
                dim,  # bWidth
                dim,  # bHeight
                0,  # bColorCount
                0,  # bReserved
                hx,  # wXHotspot
                hy,  # wYHotspot
                len(dib),  # dwBytesInRes
                offset,  # dwImageOffset
            )
        )
        payload.extend(dib)
        offset += len(dib)

    return header + bytes(directory) + bytes(payload)


def _riff_chunk(fourcc: bytes, data: bytes) -> bytes:
    pad = b"\x00" if (len(data) % 2 == 1) else b""
    return fourcc + struct.pack("<I", len(data)) + data + pad


def _riff_list(list_type: bytes, subchunks: Iterable[bytes]) -> bytes:
    body = list_type + b"".join(subchunks)
    return _riff_chunk(b"LIST", body)


def encode_ani(
    frames: Sequence[Image.Image],
    hotspot: Tuple[float, float] = (0.0, 0.0),
    frame_duration_ms: int = 110,
    sizes: Sequence[int] = (32, 48),
    title: str = "Custom Cursor",
    author: str = "custom-cursor-skill",
) -> bytes:
    """Encode a sequence of PIL images into a Windows .ani (RIFF ACON) binary."""
    if not frames:
        raise ValueError("encode_ani requires at least one frame")

    # 1 jiffy = 1/60 sec (~16.67ms)
    jiffies = max(1, int(round(frame_duration_ms * 60.0 / 1000.0)))
    n_frames = len(frames)

    # anih header (36 bytes)
    anih_data = struct.pack(
        "<9I",
        36,  # cbSize
        n_frames,  # nFrames
        n_frames,  # nSteps
        0,  # iWidth
        0,  # iHeight
        0,  # iBitCount
        0,  # nPlanes
        jiffies,  # iDispRate
        1,  # bfAttributes (AF_ICON = 1)
    )
    anih_chunk = _riff_chunk(b"anih", anih_data)

    info_list = _riff_list(
        b"INFO",
        [
            _riff_chunk(b"INAM", title.encode("utf-8") + b"\x00"),
            _riff_chunk(b"IART", author.encode("utf-8") + b"\x00"),
        ],
    )

    icon_chunks = []
    for frame in frames:
        cur_bytes = encode_cur(frame, hotspot=hotspot, sizes=sizes)
        icon_chunks.append(_riff_chunk(b"icon", cur_bytes))

    fram_list = _riff_list(b"fram", icon_chunks)
    body = b"ACON" + info_list + anih_chunk + fram_list
    return b"RIFF" + struct.pack("<I", len(body)) + body


WINDOWS_ROLE_FILES = {
    "normal": ("pointer", "normal.cur"),
    "link": ("link", "link.cur"),
    "busy": ("busy", "busy.ani"),
    "working": ("work", "working.ani"),
    "text": ("text", "text.cur"),
    "unavailable": ("unavailiable", "unavailable.cur"),
    "precision": ("cross", "precision.cur"),
    "move": ("move", "move.cur"),
}


def generate_windows_inf(scheme_name: str, generated_files: Dict[str, str]) -> str:
    """Generate a right-click installable Windows .inf cursor scheme file."""
    pointer = generated_files.get("normal", "normal.cur")
    link = generated_files.get("link", pointer)
    busy = generated_files.get("busy", pointer)
    work = generated_files.get("working", busy)
    text = generated_files.get("text", pointer)
    unavailable = generated_files.get("unavailable", pointer)
    cross = generated_files.get("precision", pointer)
    move = generated_files.get("move", pointer)

    unique_files = sorted(set(generated_files.values()))
    copy_lines = "\n".join(unique_files)

    # Order required by HKCU\Control Panel\Cursors\Schemes:
    # Arrow, Help, AppStarting, Wait, Crosshair, IBeam, NWPen, No, SizeNS, SizeWE, SizeNWSE, SizeNESW, SizeAll, UpArrow, Hand
    scheme_csv = ",".join(
        [
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%work%",
            f"%10%\\%CUR_DIR%\\%busy%",
            f"%10%\\%CUR_DIR%\\%cross%",
            f"%10%\\%CUR_DIR%\\%text%",
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%unavailable%",
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%move%",
            f"%10%\\%CUR_DIR%\\%pointer%",
            f"%10%\\%CUR_DIR%\\%link%",
        ]
    )

    safe_dir = "".join(c if c.isalnum() or c in "-_" else "_" for c in scheme_name).strip("_") or "CustomCursor"

    return f"""; Auto-generated by custom-cursor-skill
; Right-click this file on Windows and select "Install" (安装)

[Version]
signature="$CHICAGO$"

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%",,"{scheme_csv}"

[Scheme.Cur]
{copy_lines}

[Strings]
CUR_DIR       = "Cursors\\{safe_dir}"
SCHEME_NAME   = "{scheme_name}"
pointer       = "{pointer}"
link          = "{link}"
busy          = "{busy}"
work          = "{work}"
text          = "{text}"
unavailable   = "{unavailable}"
cross         = "{cross}"
move          = "{move}"
"""


MACOS_ROLE_IDS = {
    "normal": ["com.apple.coregraphics.Arrow"],
    "link": ["com.apple.cursor.13"],  # Pointing Hand
    "busy": ["com.apple.coregraphics.Wait", "com.apple.cursor.4"],
    "working": ["com.apple.cursor.4"],
    "text": ["com.apple.coregraphics.IBeam"],
    "unavailable": ["com.apple.cursor.16"],  # Forbidden / Not Allowed
    "precision": ["com.apple.coregraphics.Crosshair"],
    "move": ["com.apple.cursor.11"],  # Open Hand
}


def _vertical_strip_png(frames: Sequence[Image.Image], size: int) -> bytes:
    """Stack frames vertically into a single PNG sprite sheet (Mousecape format)."""
    strip = Image.new("RGBA", (size, size * len(frames)), (0, 0, 0, 0))
    for idx, frame in enumerate(frames):
        resized = _resize_frame(frame, size)
        strip.paste(resized, (0, idx * size))
    buf = io.BytesIO()
    strip.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def encode_mousecape(
    specs: Sequence[CursorSpec],
    cape_name: str,
    author: str = "custom-cursor-skill",
    point_size: int = 32,
) -> bytes:
    """Encode a list of CursorSpecs into a macOS Mousecape .cape (Apple XML plist) file."""
    slug = "".join(c.lower() if c.isalnum() else "-" for c in cape_name).strip("-") or "custom"
    cursors_dict: Dict[str, dict] = {}

    for spec in specs:
        apple_ids = MACOS_ROLE_IDS.get(spec.role, [])
        if not apple_ids:
            continue

        png_1x = _vertical_strip_png(spec.frames, point_size)
        png_2x = _vertical_strip_png(spec.frames, point_size * 2)
        hx = round(spec.hotspot[0] * (point_size - 1), 2)
        hy = round(spec.hotspot[1] * (point_size - 1), 2)
        duration_sec = round(spec.frame_duration_ms / 1000.0, 4) if spec.is_animated else 1.0

        entry = {
            "FrameCount": len(spec.frames),
            "FrameDuration": duration_sec,
            "HotSpotX": float(hx),
            "HotSpotY": float(hy),
            "PointsHigh": float(point_size),
            "PointsWide": float(point_size),
            "Representations": [png_1x, png_2x],
        }
        for apple_id in apple_ids:
            cursors_dict[apple_id] = entry

    cape_plist = {
        "Author": author,
        "CapeName": cape_name,
        "CapeVersion": 1.0,
        "Cloud": False,
        "Cursors": cursors_dict,
        "HiDPI": True,
        "Identifier": f"com.customcursor.{slug}",
        "MinimumVersion": 2.0,
        "Version": 2.0,
    }
    return plistlib.dumps(cape_plist, fmt=plistlib.FMT_XML)


def export_windows_pack(
    specs: Sequence[CursorSpec],
    out_dir: Path,
    scheme_name: str,
    author: str = "custom-cursor-skill",
) -> Dict[str, Path]:
    """Write .cur, .ani, and install.inf files to out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: Dict[str, Path] = {}
    role_filenames: Dict[str, str] = {}

    for spec in specs:
        if spec.is_animated:
            filename = f"{spec.role}.ani"
            data = encode_ani(
                spec.frames,
                hotspot=spec.hotspot,
                frame_duration_ms=spec.frame_duration_ms,
                sizes=(32, 48),
                title=f"{scheme_name} - {spec.role}",
                author=author,
            )
        else:
            filename = f"{spec.role}.cur"
            data = encode_cur(
                spec.frames[0],
                hotspot=spec.hotspot,
                sizes=spec.sizes,
            )
        path = out_dir / filename
        path.write_bytes(data)
        written[spec.role] = path
        role_filenames[spec.role] = filename

    inf_text = generate_windows_inf(scheme_name, role_filenames)
    inf_path = out_dir / "install.inf"
    inf_path.write_text(inf_text, encoding="utf-8")
    written["inf"] = inf_path
    return written
