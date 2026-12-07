#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "pillow>=10.0.0",
# ]
# ///
"""Automated QA acceptance test suite for cursor-magic-skill."""

from __future__ import annotations

import argparse
import base64
import io
import json
import platform
import plistlib
import py_compile
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from PIL import Image, ImageDraw

from cursor_formats import encode_ani, encode_cur, encode_mousecape, export_windows_pack
from image_ops import build_cursor_pack, remove_background
from preset_library import PRESETS
from preview_gen import generate_preview_html

RESULTS: List[Tuple[str, bool, str]] = []


def run_test(name: str, fn: Callable[[], None]) -> None:
    try:
        fn()
        RESULTS.append((name, True, "PASS"))
        print(f"  [PASS] {name}")
    except Exception as exc:
        RESULTS.append((name, False, str(exc)))
        print(f"  [FAIL] {name} -> {exc}")


# === 1. Preset Library & Image Processing ===

def test_all_20_presets() -> None:
    assert len(PRESETS) == 35, f"Expected 35 presets, got {len(PRESETS)}"
    ids = set()
    for p in PRESETS:
        assert p.id not in ids, f"Duplicate preset id: {p.id}"
        ids.add(p.id)
        img = p.render(256)
        assert img.size == (256, 256) and img.mode == "RGBA"
        bbox = img.getchannel("A").getbbox()
        assert bbox is not None, f"Preset {p.id} rendered empty!"


def test_edge_case_images_and_params() -> None:
    # 1. Tiny 16x16 RGBA
    tiny = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    ImageDraw.Draw(tiny).ellipse((2, 2, 13, 13), fill=(255, 100, 120, 255))
    specs = build_cursor_pack(tiny, outline_px=0, pixel_art=True, with_tip=True)
    assert len(specs) == 8

    # 2. Extreme aspect ratio 1200x400 solid white background (simulates JPG upload)
    wide = Image.new("RGB", (1200, 400), (255, 255, 255))
    ImageDraw.Draw(wide).rounded_rectangle((200, 80, 1000, 320), radius=40, fill=(60, 140, 255))
    cleaned = remove_background(wide, mode="flood", tolerance=35)
    assert cleaned.getpixel((0, 0))[3] == 0, "Corner white background was not removed"
    assert cleaned.getpixel((600, 200))[3] > 200, "Center subject was incorrectly removed"
    specs2 = build_cursor_pack(wide, outline_px=8, with_tip=False)
    assert len(specs2) == 8
    assert all(s.frames[0].size == (128, 128) for s in specs2)


# === 2. Binary Formats (.cur, .ani, .inf, .cape) ===

def test_binary_formats_and_special_name() -> None:
    img = PRESETS[0].render(256)
    specs = build_cursor_pack(img)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        win_dir = out / "windows"
        files = export_windows_pack(specs, win_dir, scheme_name="我的猫猫!@# 2026")
        assert (win_dir / "install.inf").exists()

        # Verify static .cur
        for role in ("normal", "link", "text", "unavailable", "precision", "move"):
            raw = (win_dir / f"{role}.cur").read_bytes()
            res, typ, cnt = struct.unpack_from("<HHH", raw, 0)
            assert (res, typ, cnt) == (0, 2, 3), f"{role}.cur bad header"
            w, h, _, _, hx, hy, sz, off = struct.unpack_from("<BBBBHHII", raw, 6)
            assert (w, h) == (32, 32) and 0 <= hx < 32 and 0 <= hy < 32 and off + sz <= len(raw)

        # Verify animated .ani
        for role in ("busy", "working"):
            raw = (win_dir / f"{role}.ani").read_bytes()
            assert raw[:4] == b"RIFF" and raw[8:12] == b"ACON"
            riff_sz = struct.unpack_from("<I", raw, 4)[0]
            assert riff_sz == len(raw) - 8
            assert raw.count(b"icon") >= 8

        # Verify macOS .cape plist & Retina strip dimensions
        cape_bytes = encode_mousecape(specs, cape_name="我的猫猫")
        cape = plistlib.loads(cape_bytes)
        assert cape["HiDPI"] is True
        assert len(cape["Cursors"]) == 8
        for cid, entry in cape["Cursors"].items():
            fc = entry["FrameCount"]
            im1x = Image.open(io.BytesIO(entry["Representations"][0]))
            im2x = Image.open(io.BytesIO(entry["Representations"][1]))
            assert im1x.size == (32, 32 * fc), f"{cid} 1x size mismatch: {im1x.size}"
            assert im2x.size == (64, 64 * fc), f"{cid} 2x size mismatch: {im2x.size}"

        # Verify standalone preview.html
        html_path = generate_preview_html(specs, "Test Pack", out / "preview.html")
        assert html_path.exists() and "data:image/png;base64," in html_path.read_text(encoding="utf-8")


# === 3. Python Compilation & Windows Parity Static Checks ===

def test_python_compile_and_windows_hooks() -> None:
    for py_file in SCRIPTS.glob("*.py"):
        py_compile.compile(str(py_file), doraise=True)
    fx_src = (SCRIPTS / "cursor_fx.py").read_text(encoding="utf-8")
    for token in ("SetProcessDpiAwareness", "CREATE_NO_WINDOW", "taskkill", "_win_daemon", "merit", "ribbon", "bubble", "snow", "coin", "ripple"):
        assert token in fx_src, f"Missing Windows parity token in cursor_fx.py: {token}"
    inst_src = (SCRIPTS / "install_cursor.py").read_text(encoding="utf-8")
    assert "SystemParametersInfoW" in inst_src and "windows_backup.json" in inst_src


# === 4. Swift Compilation (Cold-Start Verification) ===

def test_swift_compilation() -> None:
    if platform.system().lower() != "darwin":
        return
    with tempfile.TemporaryDirectory() as tmp:
        fx_bin = Path(tmp) / "fx_test"
        ap_bin = Path(tmp) / "apply_test"
        subprocess.run(
            ["swiftc", "-O", "-module-cache-path", "/tmp/swift_mod_cache", str(SCRIPTS / "macos_fx.swift"), "-o", str(fx_bin), "-framework", "AppKit"],
            check=True,
        )
        subprocess.run(
            ["swiftc", "-O", "-module-cache-path", "/tmp/swift_mod_cache", str(SCRIPTS / "macos_apply.swift"), "-o", str(ap_bin), "-framework", "AppKit", "-framework", "CoreGraphics", "-framework", "ImageIO"],
            check=True,
        )
        assert fx_bin.exists() and ap_bin.exists()


# === 5. Web Studio Live API & Fault Tolerance ===

def _http_req(url: str, data: bytes | None = None, content_type: str = "application/json") -> Tuple[int, dict | str]:
    req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET")
    if data is not None:
        req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, raw
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8")
        try:
            return err.code, json.loads(raw)
        except Exception:
            return err.code, raw


def test_studio_api_and_fault_tolerance() -> None:
    # Occupy port 18765 to also test auto-port-fallback
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(("127.0.0.1", 18765))
    blocker.listen(1)

    proc = subprocess.Popen(
        [sys.executable, str(SCRIPTS / "studio_server.py"), "--port", "18765", "--no-browser"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        url = ""
        deadline = time.time() + 10
        while time.time() < deadline:
            line = proc.stdout.readline() if proc.stdout else ""
            if "http://127.0.0.1:" in line:
                url = line.strip().split("at: ")[-1]
                break
        assert url and ":18765" not in url, f"Expected fallback port, got: {url}"

        # GET /
        code, body = _http_req(url + "/")
        assert code == 200 and isinstance(body, str) and "Cursor Magic" in body

        # GET /api/state
        code, st = _http_req(url + "/api/state")
        assert code == 200 and isinstance(st, dict)
        assert len(st["presets"]) == 35 and len(st["cursors"]) == 8

        # POST /api/generate (preset switch)
        code, res = _http_req(url + "/api/generate", json.dumps({"preset_id": "muyu", "name": "电子木鱼"}).encode())
        assert code == 200 and res.get("ok") is True and res["state"]["active_preset"] == "muyu"

        # POST /api/generate (base64 upload)
        buf = io.BytesIO()
        Image.new("RGBA", (64, 64), (120, 200, 255, 255)).save(buf, format="PNG")
        b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        code, res = _http_req(url + "/api/generate", json.dumps({"image_base64": b64, "name": "UploadTest"}).encode())
        assert code == 200 and res.get("ok") is True and res["state"]["pack_name"] == "UploadTest"

        # Fault tolerance: malformed JSON -> 400, server survives
        code, _ = _http_req(url + "/api/generate", b"{not valid json")
        assert code == 400

        # Fault tolerance: corrupted base64 image -> 500 error JSON, server survives
        code, err_res = _http_req(url + "/api/generate", json.dumps({"image_base64": "data:image/png;base64,AAAA"}).encode())
        assert code == 500 and "error" in err_res

        # Verify server is still healthy after errors
        code, st2 = _http_req(url + "/api/state")
        assert code == 200 and st2["pack_name"] == "UploadTest"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
        blocker.close()


# === 6. Live Desktop Process Lifecycle (no zombies!) ===

def test_live_desktop_fx_lifecycle() -> None:
    if platform.system().lower() != "darwin":
        return

    def count_fx_procs() -> int:
        r = subprocess.run(["pgrep", "-x", "macos_fx_bin"], capture_output=True, text=True)
        return len([x for x in r.stdout.strip().splitlines() if x.strip()])

    # Rapidly switch FX 4 times (including Office Stamp, Tarot, Xianxia & cyber FX) -> must never accumulate >1 process
    for trail, click_fx in [("constellation", "tarot"), ("ink", "stamp"), ("sword", "bagua"), ("lightning", "target")]:
        subprocess.run(
            [sys.executable, str(SCRIPTS / "cursor_fx.py"), "start", "--trail", trail, "--click-fx", click_fx, "--background"],
            check=True,
        )
        time.sleep(0.25)
        cnt = count_fx_procs()
        assert cnt == 1, f"Expected exactly 1 macos_fx_bin after switching to {trail}/{click_fx}, found {cnt}"

    # Stop -> must reach 0
    subprocess.run([sys.executable, str(SCRIPTS / "cursor_fx.py"), "stop"], check=True)
    time.sleep(0.25)
    assert count_fx_procs() == 0, f"Zombie macos_fx_bin still running after stop!"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run automated QA suite for cursor-magic-skill.")
    parser.add_argument("--live-desktop", action="store_true", help="Include live macOS desktop FX process lifecycle test")
    args = parser.parse_args()

    print("=== Cursor Magic Skill Automated QA Suite ===")
    run_test("1. All 20 built-in presets render cleanly", test_all_20_presets)
    run_test("2. Edge-case images (16px, 1200x400 JPG, bg removal, params)", test_edge_case_images_and_params)
    run_test("3. Binary formats (.cur, .ani, .inf, Retina .cape, preview.html)", test_binary_formats_and_special_name)
    run_test("4. Python syntax & Windows parity hooks check", test_python_compile_and_windows_hooks)
    run_test("5. Swift cold-start compilation (macos_fx & macos_apply)", test_swift_compilation)
    run_test("6. Web Studio API, port fallback & fault tolerance", test_studio_api_and_fault_tolerance)
    if args.live_desktop:
        run_test("7. Live macOS desktop FX switching & zero-zombie stop", test_live_desktop_fx_lifecycle)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    print(f"\nSummary: {passed}/{len(RESULTS)} passed, {failed} failed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
