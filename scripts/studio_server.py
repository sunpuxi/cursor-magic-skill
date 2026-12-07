#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "pillow>=10.0.0",
# ]
# ///
"""Local Web Studio for cursor-magic-skill: 3-column product UI with 20 presets, desktop FX, and native OS apply."""

from __future__ import annotations

import argparse
import base64
import io
import json
import platform
import socket
import subprocess
import sys
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from PIL import Image

from cursor_formats import CursorSpec, encode_mousecape, export_windows_pack
from image_ops import _parse_hex_color, build_cursor_pack, remove_background, render_sticker_canvas
from preset_library import PRESETS, PRESETS_BY_ID
from preview_gen import ROLE_LABELS, generate_preview_html

DEFAULT_OUT_ROOT = SKILL_ROOT / "output"


def _slugify(name: str) -> str:
    cleaned = "".join(c.lower() if c.isalnum() else "-" for c in name).strip("-")
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned or "custom-cursor"


def _img_to_uri(img: Image.Image, size: int) -> str:
    resized = img.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    resized.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


class StudioState:
    def __init__(self) -> None:
        self.pack_dir: Optional[Path] = None
        self.pack_name: str = "橘猫大王"
        self.active_preset: str = "orange-cat"
        self.cursors_payload: Dict[str, Any] = {}
        self.pet_uri: str = ""
        self.fx: Dict[str, Any] = {"running": False, "trail": "off", "click_fx": "off", "pet": False}
        self.preset_catalog: List[Dict[str, Any]] = [
            {
                "id": p.id,
                "name": p.name,
                "category": p.category,
                "accent": p.accent,
                "pixel_art": p.pixel_art,
                "outline": p.outline,
                "thumb_uri": _img_to_uri(p.render(256), 72),
            }
            for p in PRESETS
        ]
        self._load_initial_demo()

    def _load_initial_demo(self) -> None:
        preset = PRESETS_BY_ID["orange-cat"]
        try:
            self.generate_from_image(
                preset.render(256),
                name=preset.name,
                out_dir=DEFAULT_OUT_ROOT / preset.id,
                accent_color=preset.accent,
                pixel_art=preset.pixel_art,
                outline=preset.outline,
                preset_id=preset.id,
            )
        except Exception:
            pass

    def generate_from_image(
        self,
        img: Image.Image,
        *,
        name: str = "Custom Cursor",
        out_dir: Optional[Path] = None,
        pixel_art: bool = False,
        outline: int = 5,
        outline_color: str = "#FFFFFF",
        accent_color: str = "#FF6B9D",
        with_tip: bool = False,
        remove_bg: str = "auto",
        bg_tolerance: int = 38,
        preset_id: str = "",
    ) -> Dict[str, Any]:
        slug = _slugify(name)
        target_dir = out_dir or (DEFAULT_OUT_ROOT / slug)
        target_dir.mkdir(parents=True, exist_ok=True)

        specs: List[CursorSpec] = build_cursor_pack(
            img,
            remove_bg_mode=remove_bg,
            bg_tolerance=bg_tolerance,
            outline_px=outline,
            outline_color=outline_color,
            accent_color=accent_color,
            with_tip=with_tip,
            pixel_art=pixel_art,
        )

        png_dir = target_dir / "png"
        png_dir.mkdir(exist_ok=True)
        for spec in specs:
            spec.frames[0].save(png_dir / f"{spec.role}.png", format="PNG")

        pure_pet = render_sticker_canvas(
            remove_background(img, mode=remove_bg, tolerance=bg_tolerance),
            canvas_size=128,
            content_scale=0.80,
            offset_xy=(0, 0),
            outline_px=outline,
            outline_color=_parse_hex_color(outline_color),
            dark_rim=True,
            shadow=True,
            pixel_art=pixel_art,
        )
        pure_pet.save(png_dir / "pet.png", format="PNG")

        export_windows_pack(specs, target_dir / "windows", scheme_name=name)
        mac_dir = target_dir / "macos"
        mac_dir.mkdir(exist_ok=True)
        (mac_dir / f"{slug}.cape").write_bytes(encode_mousecape(specs, cape_name=name))
        generate_preview_html(specs, pack_name=name, out_path=target_dir / "preview.html", pet_image=pure_pet)

        css_size = 36
        payload: Dict[str, Any] = {}
        for spec in specs:
            zh_name, en_name = ROLE_LABELS.get(spec.role, (spec.role, spec.role))
            payload[spec.role] = {
                "zh": zh_name,
                "en": en_name,
                "animated": spec.is_animated,
                "frames": [_img_to_uri(f, css_size) for f in spec.frames],
                "previewFrames": [_img_to_uri(f, 96) for f in spec.frames],
                "hx": int(round(spec.hotspot[0] * (css_size - 1))),
                "hy": int(round(spec.hotspot[1] * (css_size - 1))),
                "duration": spec.frame_duration_ms,
            }

        self.pack_dir = target_dir
        self.pack_name = name
        self.active_preset = preset_id
        self.cursors_payload = payload
        self.pet_uri = _img_to_uri(pure_pet, 96)
        return self.snapshot()

    def os_info(self) -> Dict[str, Any]:
        host = platform.system().lower()
        return {"os": host}

    def snapshot(self) -> Dict[str, Any]:
        return {
            "pack_name": self.pack_name,
            "pack_dir": str(self.pack_dir) if self.pack_dir else "",
            "active_preset": self.active_preset,
            "presets": self.preset_catalog,
            "cursors": self.cursors_payload,
            "pet_uri": self.pet_uri,
            "fx": self.fx,
            "system": self.os_info(),
        }


STUDIO = StudioState()


STUDIO_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>✨ Cursor Magic Studio — 专属鼠标指针制作台</title>
<style>
  :root {
    --bg: #f4f6fb;
    --card: #ffffff;
    --card-glass: rgba(255, 255, 255, 0.86);
    --surface: #f7f8fc;
    --text: #161822;
    --muted: #6c7388;
    --border: rgba(22, 24, 34, 0.085);
    --accent: #ff5588;
    --accent-2: #ff7a9f;
    --accent-soft: rgba(255, 85, 136, 0.12);
    --ok: #16a34a;
    --ok-soft: rgba(22, 163, 74, 0.13);
    --dot: rgba(100, 116, 139, 0.22);
    --shadow-sm: 0 2px 8px rgba(15, 23, 42, 0.04);
    --shadow-md: 0 12px 32px rgba(15, 23, 42, 0.07);
  }
  body.dark {
    --bg: #0f1118;
    --card: #171a24;
    --card-glass: rgba(23, 26, 36, 0.86);
    --surface: #1e2230;
    --text: #f3f5fa;
    --muted: #949cb4;
    --border: rgba(255, 255, 255, 0.09);
    --accent: #ff6996;
    --accent-2: #ff8aad;
    --accent-soft: rgba(255, 105, 150, 0.18);
    --dot: rgba(148, 163, 184, 0.18);
    --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.25);
    --shadow-md: 0 14px 36px rgba(0, 0, 0, 0.35);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    transition: background 0.2s, color 0.2s;
  }

  /* Top Frosted Action Bar */
  .topbar {
    position: sticky; top: 0; z-index: 30;
    backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
    background: var(--card-glass);
    border-bottom: 1px solid var(--border);
    padding: 10px 20px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }
  .brand { display: flex; align-items: center; gap: 10px; }
  .logo {
    width: 32px; height: 32px; border-radius: 10px;
    background: linear-gradient(135deg, var(--accent), #ff8fa8);
    color: #fff; display: grid; place-items: center; font-size: 16px;
    box-shadow: 0 4px 12px rgba(255, 85, 136, 0.28);
  }
  .brand-title { font-weight: 750; font-size: 15px; letter-spacing: -0.02em; }
  .pill-ok {
    font-size: 11px; font-weight: 600; padding: 3px 9px; border-radius: 999px;
    background: var(--ok-soft); color: var(--ok);
  }

  .vibes { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .vibe-label { font-size: 12px; color: var(--muted); margin-right: 2px; }
  .vibe-pill {
    border: 1px solid var(--border); background: var(--surface); color: var(--text);
    padding: 6px 11px; border-radius: 999px; font-size: 12px; font-weight: 600;
    transition: all 0.14s;
  }
  .vibe-pill:hover { border-color: var(--accent); transform: translateY(-1px); }
  .vibe-pill.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }

  .top-actions { display: flex; align-items: center; gap: 8px; }
  .btn {
    border: 1px solid var(--border); background: var(--surface); color: var(--text);
    padding: 7px 13px; border-radius: 10px; font-size: 12px; font-weight: 600;
    transition: all 0.14s;
  }
  .btn:hover { border-color: var(--accent); }
  .btn-cta {
    border: none;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    color: #fff; padding: 8px 15px; border-radius: 10px; font-size: 12px; font-weight: 700;
    box-shadow: 0 4px 14px rgba(255, 85, 136, 0.30); transition: all 0.14s;
  }
  .btn-cta:hover { transform: translateY(-1px); filter: brightness(1.04); }
  .btn-icon { width: 32px; height: 32px; padding: 0; display: grid; place-items: center; }

  /* 3-Column Studio Workspace */
  .workspace {
    flex: 1;
    max-width: 1440px; width: 100%; margin: 0 auto;
    padding: 16px 20px 24px;
    display: grid;
    grid-template-columns: 274px 1fr 286px;
    gap: 16px;
    align-items: stretch;
  }
  @media (max-width: 1024px) {
    .workspace { grid-template-columns: 1fr; }
  }

  .panel {
    background: var(--card); border: 1px solid var(--border); border-radius: 18px;
    padding: 14px; box-shadow: var(--shadow-sm);
    display: flex; flex-direction: column; gap: 12px;
  }

  /* Left Sidebar */
  .seg-tabs {
    display: grid; grid-template-columns: 1fr 1fr; gap: 4px;
    background: var(--surface); border: 1px solid var(--border);
    padding: 4px; border-radius: 12px;
  }
  .seg-tabs button {
    border: none; background: transparent; color: var(--muted);
    padding: 7px 8px; border-radius: 9px; font-size: 12px; font-weight: 700;
    transition: all 0.14s;
  }
  .seg-tabs button.active {
    background: var(--card); color: var(--text); box-shadow: var(--shadow-sm);
  }

  .cat-strip { display: flex; flex-wrap: wrap; gap: 5px; }
  .cat-pill {
    border: 1px solid transparent; background: var(--surface); color: var(--muted);
    padding: 4px 9px; border-radius: 999px; font-size: 11px; font-weight: 600;
  }
  .cat-pill.active { background: var(--accent-soft); color: var(--accent); border-color: rgba(255, 85, 136, 0.28); }

  .preset-grid {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
    max-height: 410px; overflow-y: auto; padding-right: 2px;
  }
  .preset-card {
    border: 1.5px solid var(--border); background: var(--surface); color: var(--text);
    border-radius: 12px; padding: 8px 4px 7px;
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    transition: all 0.14s;
  }
  .preset-card:hover { border-color: var(--accent); transform: translateY(-1px); }
  .preset-card.active { border-color: var(--accent); background: var(--accent-soft); }
  .preset-card img { width: 42px; height: 42px; object-fit: contain; pointer-events: none; }
  .preset-card span { font-size: 11px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }

  .dropzone {
    border: 2px dashed var(--border); border-radius: 14px; padding: 22px 12px;
    text-align: center; background: var(--surface); position: relative; transition: border-color 0.15s;
  }
  .dropzone:hover { border-color: var(--accent); }
  .dropzone img { width: 68px; height: 68px; object-fit: contain; margin-bottom: 6px; border-radius: 10px; }
  .dropzone input[type=file] { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
  .input-text {
    width: 100%; padding: 9px 11px; border-radius: 10px;
    border: 1px solid var(--border); background: var(--surface); color: var(--text); font-size: 12px;
  }

  .panel-footer {
    margin-top: auto; padding-top: 10px; border-top: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; font-size: 12px; color: var(--muted);
  }
  .link-btn { border: none; background: none; color: var(--accent); font-size: 12px; font-weight: 600; padding: 0; }
  .link-btn:hover { text-decoration: underline; }

  /* Center Stage */
  .stage {
    background: var(--card); border: 1px solid var(--border); border-radius: 20px;
    padding: 16px; box-shadow: var(--shadow-sm);
    display: flex; flex-direction: column; justify-content: space-between; gap: 16px;
    min-height: 540px; position: relative; overflow: hidden;
    background-image: radial-gradient(circle, var(--dot) 1.25px, transparent 1.25px);
    background-size: 20px 20px;
  }
  .stage.bg-mesh {
    background-image:
      radial-gradient(at 15% 18%, rgba(255, 92, 138, 0.15) 0px, transparent 52%),
      radial-gradient(at 85% 82%, rgba(96, 165, 250, 0.18) 0px, transparent 52%),
      radial-gradient(circle, var(--dot) 1.25px, transparent 1.25px);
    background-size: 100% 100%, 100% 100%, 20px 20px;
  }
  .stage.bg-dark {
    background-color: #111420; color: #f3f5fa;
    background-image: radial-gradient(circle, rgba(255, 255, 255, 0.14) 1.2px, transparent 1.2px);
    background-size: 20px 20px;
  }
  .stage-bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .stage-pill {
    background: var(--card-glass); backdrop-filter: blur(10px);
    border: 1px solid var(--border); border-radius: 999px;
    padding: 5px 12px; font-size: 12px; font-weight: 600; color: var(--text);
    box-shadow: var(--shadow-sm);
  }
  .stage-switch {
    display: inline-flex; gap: 3px; padding: 3px; border-radius: 999px;
    background: var(--card-glass); backdrop-filter: blur(10px);
    border: 1px solid var(--border);
  }
  .stage-switch button {
    border: none; background: transparent; color: var(--muted);
    padding: 4px 10px; border-radius: 999px; font-size: 11px; font-weight: 600;
  }
  .stage-switch button.active { background: var(--accent-soft); color: var(--accent); }

  /* Mock Desktop Window inside Stage */
  .mock-win {
    width: 100%; max-width: 480px; margin: auto;
    background: var(--card-glass); backdrop-filter: blur(14px);
    border: 1px solid var(--border); border-radius: 18px;
    padding: 18px; box-shadow: var(--shadow-md);
    display: flex; flex-direction: column; gap: 14px; color: var(--text);
  }
  .mock-win-head { display: flex; align-items: center; justify-content: space-between; }
  .dots { display: flex; gap: 6px; }
  .dots i { width: 10px; height: 10px; border-radius: 50%; display: block; }
  .mock-row { display: flex; gap: 8px; flex-wrap: wrap; }
  .mock-cta {
    border: none; background: linear-gradient(135deg, var(--accent), var(--accent-2));
    color: #fff; padding: 9px 16px; border-radius: 11px; font-size: 13px; font-weight: 700;
    box-shadow: 0 4px 12px rgba(255, 85, 136, 0.25);
  }
  .mock-chip {
    background: var(--surface); border: 1px solid var(--border); color: var(--text);
    padding: 9px 13px; border-radius: 11px; font-size: 12px; font-weight: 600;
  }
  .mock-chip:hover { border-color: var(--accent); }

  /* Floating 8-State Dock */
  .dock {
    background: var(--card-glass); backdrop-filter: blur(12px);
    border: 1px solid var(--border); border-radius: 16px;
    padding: 8px; box-shadow: var(--shadow-sm);
    display: grid; grid-template-columns: repeat(8, minmax(54px, 1fr)); gap: 6px;
    overflow-x: auto;
  }
  .dock-item {
    background: var(--surface); border: 1px solid var(--border); border-radius: 11px;
    padding: 6px 4px; text-align: center;
    display: flex; flex-direction: column; align-items: center; gap: 3px;
    transition: border-color 0.14s;
  }
  .dock-item:hover { border-color: var(--accent); }
  .dock-item img { width: 32px; height: 32px; object-fit: contain; pointer-events: none; }
  .dock-item span { font-size: 10px; font-weight: 600; color: var(--muted); white-space: nowrap; }

  /* Right Inspector */
  .sec-head {
    display: flex; align-items: center; justify-content: space-between;
    font-size: 11px; font-weight: 750; letter-spacing: 0.04em; color: var(--muted);
    text-transform: uppercase;
  }
  .fx-badge {
    font-size: 10px; font-weight: 700; padding: 2px 7px; border-radius: 999px;
    background: var(--surface); color: var(--muted);
  }
  .fx-badge.on { background: var(--ok-soft); color: var(--ok); }
  .prop-label { font-size: 12px; font-weight: 600; margin-bottom: 6px; display: block; }
  .chip-group { display: flex; flex-wrap: wrap; gap: 5px; }
  .fx-chip {
    border: 1px solid var(--border); background: var(--surface); color: var(--muted);
    padding: 5px 9px; border-radius: 9px; font-size: 11px; font-weight: 600; transition: all 0.12s;
  }
  .fx-chip:hover { border-color: var(--accent); color: var(--text); }
  .fx-chip.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }

  .prop-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; font-weight: 500; }
  .divider { border: none; border-top: 1px solid var(--border); margin: 4px 0; }

  .swatches { display: flex; align-items: center; gap: 6px; }
  .swatch {
    width: 18px; height: 18px; border-radius: 50%; border: 2px solid transparent; padding: 0;
  }
  .swatch.active { border-color: var(--text); transform: scale(1.12); }

  .switch { position: relative; display: inline-block; width: 38px; height: 22px; }
  .switch input { opacity: 0; width: 0; height: 0; }
  .slider {
    position: absolute; inset: 0; background: #cbd2e1; border-radius: 999px; transition: 0.2s;
  }
  .slider:before {
    content: ""; position: absolute; height: 16px; width: 16px; left: 3px; top: 3px;
    background: #fff; border-radius: 50%; transition: 0.2s;
  }
  input:checked + .slider { background: var(--accent); }
  input:checked + .slider:before { transform: translateX(16px); }

  .hidden { display: none !important; }
  .toast {
    position: fixed; bottom: 20px; right: 20px; z-index: 99;
    background: var(--text); color: var(--bg);
    padding: 10px 16px; border-radius: 12px; font-size: 12px; font-weight: 600;
    opacity: 0; transform: translateY(8px); transition: all 0.2s; pointer-events: none;
    box-shadow: var(--shadow-md);
  }
  .toast.show { opacity: 1; transform: translateY(0); }
</style>
</head>
<body data-cursor-role="normal">

  <!-- Top Frosted Action Bar -->
  <header class="topbar">
    <div class="brand">
      <div class="logo">✨</div>
      <span class="brand-title">Cursor Magic</span>
      <span class="pill-ok" id="osBadge">macOS 原生直换</span>
    </div>

    <div class="vibes">
      <span class="vibe-label">一键氛围：</span>
      <button class="vibe-pill" data-cursor-role="link" data-vibe="approval">🟥 批阅奏折</button>
      <button class="vibe-pill" data-cursor-role="link" data-vibe="astro">🔮 占星塔罗</button>
      <button class="vibe-pill" data-cursor-role="link" data-vibe="sword">🗡️ 剑修飞升</button>
      <button class="vibe-pill" data-cursor-role="link" data-vibe="thunder">⛈️ 渡劫道友</button>
      <button class="vibe-pill" data-cursor-role="link" data-vibe="cyber">⚡ 赛博极客</button>
      <button class="vibe-pill" data-cursor-role="link" data-vibe="muyu">🪵 功德打工</button>
    </div>

    <div class="top-actions">
      <button class="btn btn-icon" data-cursor-role="link" id="themeBtn" title="切换深浅色">🌙</button>
      <button class="btn" data-cursor-role="link" id="restoreOsBtn">↩️ 恢复默认</button>
      <button class="btn-cta" data-cursor-role="link" id="applyOsBtn">🌍 一键应用到系统</button>
    </div>
  </header>

  <!-- 3-Column Studio Workspace -->
  <main class="workspace">

    <!-- Left Sidebar -->
    <aside class="panel">
      <div class="seg-tabs">
        <button id="tabLib" class="active" data-cursor-role="link">🎨 精选库 (35)</button>
        <button id="tabUpload" data-cursor-role="link">📷 传图制作</button>
      </div>

      <div id="paneLib" style="display:flex;flex-direction:column;gap:10px;flex:1;">
        <div class="cat-strip" id="catTabs">
          <button class="cat-pill active" data-cat="all">全部</button>
          <button class="cat-pill" data-cat="office">🏢 批阅</button>
          <button class="cat-pill" data-cat="tarot">🔮 占星</button>
          <button class="cat-pill" data-cat="xianxia">🗡️ 修仙</button>
          <button class="cat-pill" data-cat="cool">⚡ 酷炫</button>
          <button class="cat-pill" data-cat="pets">🐾 萌宠</button>
          <button class="cat-pill" data-cat="food">☕ 美食</button>
          <button class="cat-pill" data-cat="tech">✨ 科技</button>
          <button class="cat-pill" data-cat="season">🎄 节日</button>
        </div>
        <div class="preset-grid" id="presetGrid"></div>
      </div>

      <div id="paneUpload" class="hidden" style="display:flex;flex-direction:column;gap:10px;">
        <div class="dropzone" data-cursor-role="link">
          <img id="thumbImg" src="" alt="preview" />
          <div style="font-size:12px;font-weight:700;">点击或拖入宠物照 / 头像</div>
          <div style="font-size:11px;color:var(--muted);margin-top:3px;">自动去底 · 生成全套 8 状态</div>
          <input type="file" id="fileInput" accept="image/*" />
        </div>
        <input class="input-text" id="packName" data-cursor-role="text" value="橘猫大王" placeholder="给你的指针起个名字" />
        <button class="btn-cta" style="width:100%;" data-cursor-role="link" id="genBtn">✨ 生成专属指针</button>
      </div>

      <div class="panel-footer">
        <span>已选：<b id="curPackLabel" style="color:var(--text);">橘猫大王</b></span>
        <button class="link-btn" data-cursor-role="link" id="openFolderBtn">📂 导出目录</button>
      </div>
    </aside>

    <!-- Center Main Stage -->
    <section class="stage bg-mesh" id="stageBox" data-cursor-role="normal">
      <div class="stage-bar">
        <span class="stage-pill" id="stageStatus">🎮 实时试玩大舞台 · 移入测试手感</span>
        <div class="stage-switch" id="stageBgSwitch">
          <button class="active" data-bg="mesh">柔光</button>
          <button data-bg="dot">点阵</button>
          <button data-bg="dark">暗黑</button>
        </div>
      </div>

      <div class="mock-win">
        <div class="mock-win-head">
          <div class="dots">
            <i style="background:#ff5f56;"></i>
            <i style="background:#ffbd2e;"></i>
            <i style="background:#27c93f;"></i>
          </div>
          <span style="font-size:11px;color:var(--muted);font-weight:600;">桌面交互模拟区</span>
        </div>

        <div class="mock-row">
          <button class="mock-cta" data-cursor-role="link" id="likeBtn">❤️ 点我测试 (0)</button>
          <div class="mock-chip" data-cursor-role="busy">⏳ 动态加载</div>
          <div class="mock-chip" data-cursor-role="working">⚡ 后台运行</div>
        </div>

        <div class="mock-row">
          <div class="mock-chip" data-cursor-role="unavailable">🚫 禁止点击</div>
          <div class="mock-chip" data-cursor-role="precision">🎯 精准定位</div>
          <div class="mock-chip" data-cursor-role="move">✋ 拖动移动</div>
        </div>

        <input class="input-text" data-cursor-role="text" type="text" value="移到这里测试文字选择指针 (I-Beam)..." />
      </div>

      <div class="dock" id="specDock"></div>
    </section>

    <!-- Right Inspector Panel -->
    <aside class="panel">
      <div class="sec-head">
        <span>全局桌面特效</span>
        <div style="display:flex;align-items:center;gap:6px;">
          <span class="fx-badge" id="fxStatusBadge">已关闭</span>
          <button class="link-btn" style="font-size:11px;" id="stopFxBtn">全关</button>
        </div>
      </div>

      <div>
        <span class="prop-label">鼠标拖尾</span>
        <div class="chip-group" id="trailSeg">
          <button class="fx-chip active" data-val="off">关</button>
          <button class="fx-chip" data-val="constellation">✨ 星座连线</button>
          <button class="fx-chip" data-val="sword">⚔️ 剑气</button>
          <button class="fx-chip" data-val="ink">🖌️ 水墨</button>
          <button class="fx-chip" data-val="lightning">⚡ 闪电</button>
          <button class="fx-chip" data-val="ember">🔥 火星</button>
          <button class="fx-chip" data-val="matrix">🟩 代码雨</button>
          <button class="fx-chip" data-val="star">⭐ 星光</button>
          <button class="fx-chip" data-val="sakura">🌸 樱花</button>
          <button class="fx-chip" data-val="ribbon">🌈 丝带</button>
          <button class="fx-chip" data-val="bubble">🫧 泡泡</button>
          <button class="fx-chip" data-val="snow">❄️ 雪花</button>
          <button class="fx-chip" data-val="coin">🪙 金币</button>
        </div>
      </div>

      <div>
        <span class="prop-label">点击特效</span>
        <div class="chip-group" id="clickSeg">
          <button class="fx-chip active" data-val="off">关</button>
          <button class="fx-chip" data-val="stamp">🟥 盖红章</button>
          <button class="fx-chip" data-val="tarot">🔮 塔罗星阵</button>
          <button class="fx-chip" data-val="bagua">☯️ 八卦阵</button>
          <button class="fx-chip" data-val="tribulation">⛈️ 天雷劫</button>
          <button class="fx-chip" data-val="target">🎯 战术锁定</button>
          <button class="fx-chip" data-val="firework">🎆 烟花</button>
          <button class="fx-chip" data-val="ripple">💧 水波纹</button>
          <button class="fx-chip" data-val="merit">🪵 功德+1</button>
        </div>
      </div>

      <div class="prop-row">
        <span>🐾 跟屁虫宠物（停下打盹）</span>
        <label class="switch"><input type="checkbox" id="fxPet" /><span class="slider"></span></label>
      </div>

      <hr class="divider" />

      <div class="sec-head"><span>贴纸细节微调</span></div>

      <div>
        <div class="prop-row" style="margin-bottom:4px;">
          <span>白边宽度</span>
          <span style="color:var(--muted);"><b id="outlineVal">5</b> px</span>
        </div>
        <input type="range" id="outlineRange" min="0" max="8" value="5" style="width:100%;accent-color:var(--accent);" />
      </div>

      <div class="prop-row">
        <span>点缀色</span>
        <div class="swatches" id="swatchBar">
          <button class="swatch active" data-color="#ff6b9d" style="background:#ff6b9d;"></button>
          <button class="swatch" data-color="#fb923c" style="background:#fb923c;"></button>
          <button class="swatch" data-color="#38bdf8" style="background:#38bdf8;"></button>
          <button class="swatch" data-color="#4ade80" style="background:#4ade80;"></button>
          <button class="swatch" data-color="#a78bfa" style="background:#a78bfa;"></button>
          <input type="color" id="accentColor" value="#ff6b9d" style="width:20px;height:20px;border:none;background:none;padding:0;" />
        </div>
      </div>

      <div class="prop-row">
        <span>复古像素风</span>
        <label class="switch"><input type="checkbox" id="pixelArt" /><span class="slider"></span></label>
      </div>

      <div class="prop-row">
        <span>左上角叠加小箭头</span>
        <label class="switch"><input type="checkbox" id="withTip" /><span class="slider"></span></label>
      </div>
    </aside>
  </main>

  <div class="toast" id="toast"></div>

<script>
const VIBE_PRESETS = {
  approval:{ preset: 'imperial-seal',    trail: 'ink',           click_fx: 'stamp',       pet: false, label: '🟥 批阅奏折' },
  astro:   { preset: 'astrolabe',        trail: 'constellation', click_fx: 'tarot',       pet: false, label: '🔮 占星塔罗' },
  sword:   { preset: 'flying-sword',     trail: 'sword',         click_fx: 'bagua',       pet: false, label: '🗡️ 剑修飞升' },
  thunder: { preset: 'talisman',         trail: 'ink',           click_fx: 'tribulation', pet: false, label: '⛈️ 渡劫道友' },
  cyber:   { preset: 'mecha-arrow',      trail: 'lightning',     click_fx: 'target',      pet: false, label: '⚡ 赛博极客' },
  muyu:    { preset: 'muyu',             trail: 'off',           click_fx: 'merit',       pet: false, label: '🪵 功德打工' },
};

let state = null;
let uploadedBase64 = null;
let animTimers = [];
let selectedTrail = 'off';
let selectedClickFx = 'off';
let activeCat = 'all';
let likeCount = 0;

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(t._timer);
  t._timer = setTimeout(() => t.classList.remove('show'), 2200);
}

async function api(path, body) {
  const res = await fetch(path, body ? {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  } : undefined);
  return await res.json();
}

function applyPreviewCursors(cursors) {
  animTimers.forEach(clearInterval);
  animTimers = [];
  if (!cursors) return;
  const setRole = (role, idx) => {
    const c = cursors[role];
    if (!c || !c.frames.length) return;
    const url = c.frames[idx % c.frames.length];
    document.querySelectorAll(`[data-cursor-role="${role}"]`).forEach((el) => {
      el.style.cursor = `url("${url}") ${c.hx} ${c.hy}, auto`;
    });
    document.querySelectorAll(`img[data-preview-role="${role}"]`).forEach((img) => {
      img.src = c.previewFrames[idx % c.previewFrames.length];
    });
  };
  Object.keys(cursors).forEach((role) => setRole(role, 0));
  Object.entries(cursors).forEach(([role, c]) => {
    if (c.frames.length > 1) {
      let i = 0;
      animTimers.push(setInterval(() => {
        i = (i + 1) % c.frames.length;
        setRole(role, i);
      }, c.duration || 100));
    }
  });
}

function renderState(s) {
  state = s;
  if (s.pet_uri && !uploadedBase64) {
    document.getElementById('thumbImg').src = s.pet_uri;
  }
  document.getElementById('packName').value = s.pack_name || 'Custom Cursor';
  document.getElementById('curPackLabel').textContent = s.pack_name || 'Custom Cursor';

  const os = s.system?.os || '';
  document.getElementById('osBadge').textContent = os === 'darwin' ? 'macOS 原生直换' : (os === 'windows' ? 'Windows 原生直换' : os);

  // Preset grid
  const pGrid = document.getElementById('presetGrid');
  pGrid.innerHTML = '';
  (s.presets || [])
    .filter((p) => activeCat === 'all' || p.category === activeCat)
    .forEach((p) => {
      const btn = document.createElement('button');
      btn.className = 'preset-card' + (s.active_preset === p.id ? ' active' : '');
      btn.dataset.cursorRole = 'link';
      btn.innerHTML = `<img src="${p.thumb_uri}" alt="${p.name}" /><span>${p.name}</span>`;
      btn.addEventListener('click', () => selectPreset(p));
      pGrid.appendChild(btn);
    });

  // FX sync
  const fx = s.fx || { running: false, trail: 'off', click_fx: 'off', pet: false };
  selectedTrail = fx.trail || 'off';
  selectedClickFx = fx.click_fx || 'off';
  document.querySelectorAll('#trailSeg button').forEach((b) => b.classList.toggle('active', b.dataset.val === selectedTrail));
  document.querySelectorAll('#clickSeg button').forEach((b) => b.classList.toggle('active', b.dataset.val === selectedClickFx));
  document.getElementById('fxPet').checked = !!fx.pet;
  const fxBadge = document.getElementById('fxStatusBadge');
  fxBadge.textContent = fx.running ? '运行中' : '已关闭';
  fxBadge.classList.toggle('on', !!fx.running);

  // 8-State Dock
  const dock = document.getElementById('specDock');
  dock.innerHTML = '';
  const shortNames = { normal: '默认', link: '链接', busy: '加载', working: '后台', text: '文字', unavailable: '禁止', precision: '精准', move: '拖动' };
  Object.entries(s.cursors || {}).forEach(([role, c]) => {
    const div = document.createElement('div');
    div.className = 'dock-item';
    div.dataset.cursorRole = role;
    div.innerHTML = `<img data-preview-role="${role}" src="${c.previewFrames[0]}" /><span>${shortNames[role] || c.zh}</span>`;
    dock.appendChild(div);
  });

  applyPreviewCursors(s.cursors);
}

async function regenerateCurrent() {
  const res = await api('/api/generate', {
    image_base64: uploadedBase64,
    preset_id: uploadedBase64 ? '' : (state?.active_preset || 'orange-cat'),
    name: document.getElementById('packName').value.trim() || 'Custom Cursor',
    outline: Number(document.getElementById('outlineRange').value),
    pixel_art: document.getElementById('pixelArt').checked,
    with_tip: document.getElementById('withTip').checked,
    accent_color: document.getElementById('accentColor').value,
  });
  if (res.state) renderState(res.state);
}

async function selectPreset(p) {
  uploadedBase64 = null;
  document.getElementById('packName').value = p.name;
  document.getElementById('outlineRange').value = p.outline;
  document.getElementById('outlineVal').textContent = p.outline;
  document.getElementById('pixelArt').checked = !!p.pixel_art;
  document.getElementById('accentColor').value = p.accent;
  const res = await api('/api/generate', {
    preset_id: p.id,
    name: p.name,
    outline: p.outline,
    pixel_art: p.pixel_art,
    with_tip: document.getElementById('withTip').checked,
    accent_color: p.accent,
  });
  if (res.state) {
    renderState(res.state);
    showToast(`✨ 已切换到「${p.name}」`);
  }
}

async function pushFxUpdate(silent = false) {
  const pet = document.getElementById('fxPet').checked;
  const enabled = (selectedTrail !== 'off') || (selectedClickFx !== 'off') || pet;
  const res = await api('/api/fx', { enabled, trail: selectedTrail, click_fx: selectedClickFx, pet });
  if (res.state) renderState(res.state);
  if (!silent) showToast(res.message || (enabled ? '已更新全桌面特效' : '已关闭桌面特效'));
}

// Left sidebar tabs
document.getElementById('tabLib').addEventListener('click', () => {
  document.getElementById('paneLib').classList.remove('hidden');
  document.getElementById('paneUpload').classList.add('hidden');
  document.getElementById('tabLib').classList.add('active');
  document.getElementById('tabUpload').classList.remove('active');
});
document.getElementById('tabUpload').addEventListener('click', () => {
  document.getElementById('paneLib').classList.add('hidden');
  document.getElementById('paneUpload').classList.remove('hidden');
  document.getElementById('tabUpload').classList.add('active');
  document.getElementById('tabLib').classList.remove('active');
});

// Category filter tabs
document.querySelectorAll('#catTabs button').forEach((btn) => {
  btn.addEventListener('click', () => {
    activeCat = btn.dataset.cat;
    document.querySelectorAll('#catTabs button').forEach((b) => b.classList.toggle('active', b === btn));
    if (state) renderState(state);
  });
});

// One-click Vibe Presets
document.querySelectorAll('.vibe-pill').forEach((btn) => {
  btn.addEventListener('click', async () => {
    const v = VIBE_PRESETS[btn.dataset.vibe];
    if (!v || !state) return;
    document.querySelectorAll('.vibe-pill').forEach((b) => b.classList.toggle('active', b === btn));
    const p = (state.presets || []).find((x) => x.id === v.preset);
    if (p) await selectPreset(p);
    selectedTrail = v.trail;
    selectedClickFx = v.click_fx;
    document.getElementById('fxPet').checked = v.pet;
    await pushFxUpdate(true);
    document.getElementById('stageStatus').textContent = `✨ 已激活氛围套装：${v.label}`;
    showToast(`✨ 已开启「${v.label}」套装`);
  });
});

// Stage background switcher
document.querySelectorAll('#stageBgSwitch button').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#stageBgSwitch button').forEach((b) => b.classList.toggle('active', b === btn));
    const stage = document.getElementById('stageBox');
    stage.classList.remove('bg-mesh', 'bg-dark');
    if (btn.dataset.bg === 'mesh') stage.classList.add('bg-mesh');
    if (btn.dataset.bg === 'dark') stage.classList.add('bg-dark');
  });
});

// FX controls
document.querySelectorAll('#trailSeg button').forEach((btn) => {
  btn.addEventListener('click', () => {
    selectedTrail = btn.dataset.val;
    document.querySelectorAll('#trailSeg button').forEach((b) => b.classList.toggle('active', b === btn));
    pushFxUpdate();
  });
});
document.querySelectorAll('#clickSeg button').forEach((btn) => {
  btn.addEventListener('click', () => {
    selectedClickFx = btn.dataset.val;
    document.querySelectorAll('#clickSeg button').forEach((b) => b.classList.toggle('active', b === btn));
    pushFxUpdate();
  });
});
document.getElementById('fxPet').addEventListener('change', () => pushFxUpdate());
document.getElementById('stopFxBtn').addEventListener('click', () => {
  selectedTrail = 'off';
  selectedClickFx = 'off';
  document.getElementById('fxPet').checked = false;
  document.querySelectorAll('.vibe-pill').forEach((b) => b.classList.remove('active'));
  pushFxUpdate();
});

// Sticker fine-tune live updates
document.getElementById('outlineRange').addEventListener('input', (e) => {
  document.getElementById('outlineVal').textContent = e.target.value;
});
document.getElementById('outlineRange').addEventListener('change', regenerateCurrent);
document.getElementById('pixelArt').addEventListener('change', regenerateCurrent);
document.getElementById('withTip').addEventListener('change', regenerateCurrent);
document.getElementById('accentColor').addEventListener('change', regenerateCurrent);
document.querySelectorAll('#swatchBar .swatch').forEach((s) => {
  s.addEventListener('click', () => {
    document.querySelectorAll('#swatchBar .swatch').forEach((x) => x.classList.toggle('active', x === s));
    document.getElementById('accentColor').value = s.dataset.color;
    regenerateCurrent();
  });
});

// Upload & generate
document.getElementById('fileInput').addEventListener('change', (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    uploadedBase64 = reader.result;
    document.getElementById('thumbImg').src = uploadedBase64;
    const baseName = file.name.replace(/\.[^.]+$/, '');
    if (baseName) document.getElementById('packName').value = baseName;
  };
  reader.readAsDataURL(file);
});
document.getElementById('genBtn').addEventListener('click', async () => {
  await regenerateCurrent();
  showToast('✨ 专属指针已生成！');
});

// Global OS actions
document.getElementById('applyOsBtn').addEventListener('click', async () => {
  const res = await api('/api/install', {});
  showToast(res.message || (res.ok ? '✅ 已全局生效！' : '应用失败'));
});
document.getElementById('restoreOsBtn').addEventListener('click', async () => {
  const res = await api('/api/restore', {});
  if (res.state) renderState(res.state);
  document.querySelectorAll('.vibe-pill').forEach((b) => b.classList.remove('active'));
  showToast(res.message || '↩️ 已恢复默认鼠标并关闭所有特效');
});
document.getElementById('openFolderBtn').addEventListener('click', async () => {
  await api('/api/open-folder', {});
  showToast('📂 已打开导出目录');
});
document.getElementById('themeBtn').addEventListener('click', () => {
  document.body.classList.toggle('dark');
});
document.getElementById('likeBtn').addEventListener('click', () => {
  likeCount++;
  document.getElementById('likeBtn').textContent = `❤️ 点我测试 (${likeCount})`;
});

api('/api/state').then(renderState);
</script>
</body>
</html>
"""


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, data: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            raw = STUDIO_HTML.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if self.path == "/api/state":
            self._send_json(STUDIO.snapshot())
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        try:
            body = self._read_json()
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON: {exc}"}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/generate":
            try:
                b64 = body.get("image_base64")
                preset_id = str(body.get("preset_id") or "").strip()
                if b64:
                    if "," in b64:
                        b64 = b64.split(",", 1)[1]
                    img = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
                    preset_id = ""
                elif preset_id in PRESETS_BY_ID:
                    img = PRESETS_BY_ID[preset_id].render(256)
                else:
                    preset_id = "orange-cat"
                    img = PRESETS_BY_ID[preset_id].render(256)

                snap = STUDIO.generate_from_image(
                    img,
                    name=str(body.get("name") or "Custom Cursor"),
                    pixel_art=bool(body.get("pixel_art", False)),
                    outline=int(body.get("outline", 5)),
                    outline_color=str(body.get("outline_color") or "#FFFFFF"),
                    accent_color=str(body.get("accent_color") or "#FF6B9D"),
                    with_tip=bool(body.get("with_tip", False)),
                    preset_id=preset_id,
                )
                self._send_json({"ok": True, "state": snap})
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        if self.path == "/api/fx":
            enabled = bool(body.get("enabled", False))
            trail = str(body.get("trail", "off"))
            click_fx = str(body.get("click_fx", "off"))
            pet = bool(body.get("pet", False))

            fx_script = SCRIPT_DIR / "cursor_fx.py"
            if not enabled or (trail == "off" and click_fx == "off" and not pet):
                subprocess.run([sys.executable, str(fx_script), "stop"], check=False)
                STUDIO.fx = {"running": False, "trail": "off", "click_fx": "off", "pet": False}
                self._send_json({"ok": True, "message": "已关闭全桌面特效", "state": STUDIO.snapshot()})
                return

            cmd = [
                sys.executable,
                str(fx_script),
                "start",
                "--trail",
                trail,
                "--click-fx",
                click_fx,
                "--background",
            ]
            if STUDIO.pack_dir:
                cmd.extend(["--pack-dir", str(STUDIO.pack_dir)])
            if pet:
                cmd.append("--pet")

            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            ok = proc.returncode == 0
            STUDIO.fx = {"running": ok, "trail": trail, "click_fx": click_fx, "pet": pet}
            suffix = "（顶部菜单栏 ✨ 随时开关）" if platform.system().lower() == "darwin" else ""
            msg = f"✨ 全桌面特效已开启{suffix}" if ok else (proc.stderr.strip() or "启动失败")
            self._send_json({"ok": ok, "message": msg, "state": STUDIO.snapshot()})
            return

        if self.path == "/api/install":
            if not STUDIO.pack_dir:
                self._send_json({"ok": False, "message": "请先生成一套指针。"})
                return
            installer = SCRIPT_DIR / "install_cursor.py"
            proc = subprocess.run(
                [sys.executable, str(installer), "apply", "--pack-dir", str(STUDIO.pack_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            out = (proc.stdout or proc.stderr or "").strip()
            self._send_json({"ok": proc.returncode == 0, "message": out})
            return

        if self.path == "/api/restore":
            # Stop any running desktop FX overlay on all screens + restore OS cursors
            fx_script = SCRIPT_DIR / "cursor_fx.py"
            subprocess.run([sys.executable, str(fx_script), "stop"], check=False)
            STUDIO.fx = {"running": False, "trail": "off", "click_fx": "off", "pet": False}

            installer = SCRIPT_DIR / "install_cursor.py"
            proc = subprocess.run(
                [sys.executable, str(installer), "restore"],
                capture_output=True,
                text=True,
                check=False,
            )
            out = (proc.stdout or proc.stderr or "").strip()
            self._send_json({"ok": proc.returncode == 0, "message": out, "state": STUDIO.snapshot()})
            return

        if self.path == "/api/open-folder":
            if STUDIO.pack_dir and STUDIO.pack_dir.exists():
                host = platform.system().lower()
                if host == "darwin":
                    subprocess.Popen(["open", str(STUDIO.pack_dir)])
                elif host == "windows":
                    subprocess.Popen(["explorer", str(STUDIO.pack_dir)])
            self._send_json({"ok": True})
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)


def _find_free_port(preferred: int) -> int:
    for port in (preferred, preferred + 1, preferred + 2, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
            except OSError:
                continue
    return 8765


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the local Custom Cursor Web Studio.")
    parser.add_argument("--port", type=int, default=8765, help="Port to bind on 127.0.0.1 (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()

    port = _find_free_port(args.port)
    url = f"http://127.0.0.1:{port}"
    server = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    print(f"Custom Cursor Studio running at: {url}", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
