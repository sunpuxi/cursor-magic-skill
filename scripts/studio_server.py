#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = [
#   "pillow>=10.0.0",
# ]
# ///
"""Local Web Studio for custom-cursor-skill: upload, style, preview, toggle desktop FX, and apply/restore."""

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

        # Save PNGs + pure pet.png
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

        # Export Windows + macOS + standalone preview.html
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
        mousecape = (
            Path("/Applications/Mousecape.app").exists()
            or (Path.home() / "Applications" / "Mousecape.app").exists()
        ) if host == "darwin" else False
        return {"os": host, "mousecape_installed": mousecape}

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
<title>✨ Custom Cursor Studio — 专属鼠标指针制作台</title>
<style>
  :root {
    --bg: #f5f6fb;
    --card: #ffffff;
    --text: #181a24;
    --muted: #666c7e;
    --border: rgba(24, 26, 36, 0.09);
    --accent: #ff5c8a;
    --accent-soft: rgba(255, 92, 138, 0.12);
    --ok: #16a34a;
    --ok-soft: rgba(22, 163, 74, 0.12);
    --checker-a: #f0f2f7;
    --checker-b: #e4e8f0;
  }
  body.dark {
    --bg: #11131a;
    --card: #1a1d28;
    --text: #f3f5fa;
    --muted: #98a0b5;
    --border: rgba(255, 255, 255, 0.10);
    --accent: #ff7098;
    --accent-soft: rgba(255, 112, 152, 0.18);
    --checker-a: #222634;
    --checker-b: #2b3042;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 24px 20px 56px;
    transition: background 0.2s, color 0.2s;
  }
  .wrap { max-width: 1120px; margin: 0 auto; }
  header {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 20px; gap: 12px; flex-wrap: wrap;
  }
  h1 { margin: 0; font-size: 22px; letter-spacing: -0.02em; }
  .sub { margin: 4px 0 0; font-size: 13px; color: var(--muted); }
  .layout {
    display: grid; grid-template-columns: 340px 1fr; gap: 18px; align-items: start;
  }
  @media (max-width: 860px) { .layout { grid-template-columns: 1fr; } }

  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 18px;
    padding: 18px; box-shadow: 0 6px 20px rgba(0,0,0,0.035);
    margin-bottom: 16px;
  }
  .card-title {
    font-size: 15px; font-weight: 700; margin: 0 0 12px;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
  }
  .badge {
    font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 999px;
    background: var(--accent-soft); color: var(--accent);
  }
  .badge.ok { background: var(--ok-soft); color: var(--ok); }

  .dropzone {
    border: 2px dashed var(--border); border-radius: 14px; padding: 18px 12px;
    text-align: center; background: var(--bg); transition: border-color 0.15s;
    position: relative;
  }
  .dropzone.drag { border-color: var(--accent); }
  .dropzone img.thumb {
    width: 72px; height: 72px; object-fit: contain; border-radius: 10px;
    margin-bottom: 6px;
  }
  .dropzone p { margin: 4px 0 0; font-size: 12px; color: var(--muted); }
  .dropzone input[type=file] {
    position: absolute; inset: 0; opacity: 0; cursor: pointer;
  }

  .preset-grid {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px;
  }
  .preset-btn {
    border: 1.5px solid var(--border); background: var(--bg); color: var(--text);
    border-radius: 12px; padding: 8px 4px 7px; text-align: center;
    display: flex; flex-direction: column; align-items: center; gap: 4px;
    transition: all 0.14s;
  }
  .preset-btn:hover { border-color: var(--accent); transform: translateY(-1px); }
  .preset-btn.active { border-color: var(--accent); background: var(--accent-soft); }
  .preset-btn img { width: 42px; height: 42px; object-fit: contain; pointer-events: none; }
  .preset-btn span { font-size: 11px; font-weight: 600; line-height: 1.1; }

  .field { margin-top: 12px; }
  .field label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 6px; }
  .input-text {
    width: 100%; padding: 9px 11px; border-radius: 10px;
    border: 1px solid var(--border); background: var(--bg); color: var(--text); font-size: 13px;
  }
  .row { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 10px; }
  .row span { font-size: 13px; }
  .btn {
    border: 1px solid var(--border); background: var(--card); color: var(--text);
    padding: 9px 14px; border-radius: 11px; font-size: 13px; font-weight: 600;
    transition: all 0.12s;
  }
  .btn:hover { border-color: var(--accent); }
  .btn.primary {
    width: 100%; background: var(--accent); color: #fff; border-color: transparent;
    padding: 11px 16px; font-size: 14px; margin-top: 14px;
  }
  .btn.primary:disabled { opacity: 0.55; }
  .btn.active { background: var(--accent-soft); color: var(--accent); border-color: var(--accent); }
  .btn-group { display: flex; gap: 8px; flex-wrap: wrap; }

  .seg {
    display: flex; flex-wrap: wrap; background: var(--bg); padding: 4px; border-radius: 10px;
    border: 1px solid var(--border); gap: 4px;
  }
  .seg button {
    border: none; background: transparent; color: var(--muted);
    padding: 6px 10px; border-radius: 8px; font-size: 12px; font-weight: 600;
  }
  .seg button.active { background: var(--card); color: var(--accent); box-shadow: 0 2px 6px rgba(0,0,0,0.06); }
  .cat-tabs { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 10px; }
  .cat-tab {
    border: 1px solid var(--border); background: var(--bg); color: var(--muted);
    padding: 4px 10px; border-radius: 999px; font-size: 11px; font-weight: 600;
  }
  .cat-tab.active { background: var(--accent-soft); color: var(--accent); border-color: var(--accent); }

  .switch {
    position: relative; display: inline-block; width: 42px; height: 24px;
  }
  .switch input { opacity: 0; width: 0; height: 0; }
  .slider {
    position: absolute; inset: 0; background: #cbd2e1; border-radius: 999px; transition: 0.2s;
  }
  .slider:before {
    content: ""; position: absolute; height: 18px; width: 18px; left: 3px; top: 3px;
    background: #fff; border-radius: 50%; transition: 0.2s;
  }
  input:checked + .slider { background: var(--accent); }
  input:checked + .slider:before { transform: translateX(18px); }

  .test-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px;
    margin-bottom: 14px;
  }
  .test-chip {
    background: var(--bg); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px 12px; text-align: center; font-size: 13px; font-weight: 600;
  }
  .test-chip:hover { border-color: var(--accent); }

  .spec-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px;
  }
  .spec-item {
    background: var(--bg); border: 1px solid var(--border); border-radius: 12px;
    padding: 10px; display: flex; align-items: center; gap: 10px;
  }
  .spec-box {
    width: 46px; height: 46px; border-radius: 9px; flex: 0 0 46px;
    display: grid; place-items: center;
    background-image: linear-gradient(45deg, var(--checker-a) 25%, transparent 25%),
      linear-gradient(-45deg, var(--checker-a) 25%, transparent 25%),
      linear-gradient(45deg, transparent 75%, var(--checker-a) 75%),
      linear-gradient(-45deg, transparent 75%, var(--checker-a) 75%);
    background-size: 12px 12px; background-position: 0 0, 0 6px, 6px -6px, -6px 0;
    background-color: var(--checker-b);
  }
  .spec-box img { width: 40px; height: 40px; object-fit: contain; pointer-events: none; }
  .spec-name { font-size: 12px; font-weight: 700; }
  .spec-sub { font-size: 10px; color: var(--muted); margin-top: 2px; }

  .hint-box {
    margin-top: 10px; padding: 10px 12px; border-radius: 10px;
    background: var(--bg); font-size: 12px; color: var(--muted); line-height: 1.5;
    display: none;
  }
  .hint-box.show { display: block; }
  .toast {
    position: fixed; bottom: 22px; right: 22px; background: var(--text); color: var(--bg);
    padding: 10px 16px; border-radius: 12px; font-size: 13px; font-weight: 600;
    opacity: 0; transform: translateY(8px); transition: all 0.2s; pointer-events: none; z-index: 999;
  }
  .toast.show { opacity: 1; transform: translateY(0); }
</style>
</head>
<body data-cursor-role="normal">
<div class="wrap">
  <header>
    <div>
      <h1>✨ Custom Cursor Studio</h1>
      <p class="sub">上传图片 → 一键生成全套指针 → 在这里直接开关「全桌面特效」或「应用到系统」</p>
    </div>
    <div class="btn-group">
      <button class="btn" data-cursor-role="link" id="themeBtn">🌙 深浅背景</button>
    </div>
  </header>

  <div class="layout">
    <!-- Left: Presets + Custom Upload -->
    <div>
      <div class="card">
        <div class="card-title">
          <span>🎨 精选指针库（20 套，点即用）</span>
          <span class="badge">免传图</span>
        </div>
        <div class="cat-tabs" id="catTabs">
          <button class="cat-tab active" data-cat="all">全部</button>
          <button class="cat-tab" data-cat="pets">🐾 萌宠</button>
          <button class="cat-tab" data-cat="food">☕ 美食打工</button>
          <button class="cat-tab" data-cat="tech">✨ 科技魔法</button>
          <button class="cat-tab" data-cat="season">🎄 氛围节日</button>
        </div>
        <div class="preset-grid" id="presetGrid"></div>
      </div>

      <div class="card">
        <div class="card-title">📷 或上传自己的图片 & 微调</div>
        <div class="dropzone" id="dropzone" data-cursor-role="link">
          <img class="thumb" id="thumbImg" src="" alt="preview" />
          <div><strong>点击或拖入宠物照 / 头像</strong></div>
          <p>支持 PNG / JPG / WEBP，自动去底加贴纸白边</p>
          <input type="file" id="fileInput" accept="image/*" />
        </div>

        <div class="field">
          <label>指针套装名称</label>
          <input class="input-text" id="packName" data-cursor-role="text" value="Orange Cat" />
        </div>

        <div class="row">
          <span>贴纸白边宽度 (<b id="outlineVal">5</b>px)</span>
          <input type="range" id="outlineRange" min="0" max="8" value="5" />
        </div>

        <div class="row">
          <span>复古像素风</span>
          <label class="switch"><input type="checkbox" id="pixelArt" /><span class="slider"></span></label>
        </div>

        <div class="row">
          <span>左上角叠加小箭头</span>
          <label class="switch"><input type="checkbox" id="withTip" /><span class="slider"></span></label>
        </div>

        <div class="row">
          <span>点缀色（闪烁 / 加载环）</span>
          <input type="color" id="accentColor" value="#ff6b9d" />
        </div>

        <button class="btn primary" data-cursor-role="link" id="genBtn">✨ 生成 / 更新全套指针</button>
      </div>
    </div>

    <!-- Right: Global Controls + Live Preview -->
    <div>
      <div class="card">
        <div class="card-title">
          <span>2. 全局桌面特效（跨软件生效，按需勾选）</span>
          <span class="badge" id="fxStatusBadge">已关闭</span>
        </div>

        <div class="field" style="margin-top:4px;">
          <label>✨ 鼠标拖尾（6 种风格任选）</label>
          <div class="seg" id="trailSeg">
            <button data-val="off" class="active">关闭</button>
            <button data-val="star">✨ 星光</button>
            <button data-val="sakura">🌸 樱花</button>
            <button data-val="ribbon">🌈 流光丝带</button>
            <button data-val="bubble">🫧 肥皂泡</button>
            <button data-val="snow">❄️ 雪花</button>
            <button data-val="coin">🪙 金币</button>
          </div>
        </div>

        <div class="field">
          <label>💥 鼠标点击特效（3 种任选）</label>
          <div class="seg" id="clickSeg">
            <button data-val="off" class="active">关闭</button>
            <button data-val="firework">🎆 烟花</button>
            <button data-val="ripple">💧 水波纹</button>
            <button data-val="merit">🪵 功德+1</button>
          </div>
        </div>

        <div class="row" style="margin-top:12px;">
          <span>🐾 跟屁虫宠物（停下自动打盹）</span>
          <label class="switch"><input type="checkbox" id="fxPet" /><span class="slider"></span></label>
        </div>

        <div class="btn-group" style="margin-top:14px;">
          <button class="btn" data-cursor-role="link" id="stopFxBtn">关闭全部桌面特效</button>
        </div>
      </div>

      <div class="card">
        <div class="card-title">
          <span>3. 全局替换系统鼠标指针</span>
          <span class="badge" id="osBadge">检测系统中...</span>
        </div>
        <div class="btn-group">
          <button class="btn active" data-cursor-role="link" id="applyOsBtn">🌍 一键应用到系统</button>
          <button class="btn" data-cursor-role="link" id="restoreOsBtn">↩️ 恢复默认鼠标</button>
          <button class="btn" data-cursor-role="link" id="openFolderBtn">📂 打开导出文件夹</button>
        </div>
        <div class="hint-box" id="osHint"></div>
      </div>

      <div class="card">
        <div class="card-title">4. 悬停试玩 & 全套 8 状态预览</div>
        <div class="test-grid">
          <div class="test-chip" data-cursor-role="link">👆 悬停链接</div>
          <div class="test-chip" data-cursor-role="busy">⏳ 动态加载</div>
          <div class="test-chip" data-cursor-role="working">⚡ 后台运行</div>
          <div class="test-chip" data-cursor-role="text">✍️ 文字选择</div>
          <div class="test-chip" data-cursor-role="unavailable">🚫 禁止点击</div>
          <div class="test-chip" data-cursor-role="precision">🎯 精准定位</div>
        </div>
        <div class="spec-grid" id="specGrid"></div>
      </div>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
let state = null;
let uploadedBase64 = null;
let animTimers = [];
let selectedTrail = 'off';
let selectedClickFx = 'off';
let activeCat = 'all';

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

  // Render built-in preset gallery filtered by category
  const pGrid = document.getElementById('presetGrid');
  if (pGrid && s.presets) {
    pGrid.innerHTML = '';
    s.presets
      .filter((p) => activeCat === 'all' || p.category === activeCat)
      .forEach((p) => {
        const btn = document.createElement('button');
        btn.className = 'preset-btn' + (s.active_preset === p.id ? ' active' : '');
        btn.dataset.cursorRole = 'link';
        btn.innerHTML = `<img src="${p.thumb_uri}" alt="${p.name}" /><span>${p.name}</span>`;
        btn.addEventListener('click', () => selectPreset(p));
        pGrid.appendChild(btn);
      });
  }

  // OS badge
  const os = s.system?.os || '';
  const osBadge = document.getElementById('osBadge');
  if (os === 'darwin') {
    osBadge.textContent = 'macOS · 原生免装一键生效';
    osBadge.classList.add('ok');
  } else if (os === 'windows') {
    osBadge.textContent = 'Windows · 原生一键生效';
    osBadge.classList.add('ok');
  } else {
    osBadge.textContent = os || '未知系统';
  }

  // FX UI sync
  const fx = s.fx || { running: false, trail: 'off', click_fx: 'off', pet: false };
  selectedTrail = fx.trail || 'off';
  selectedClickFx = fx.click_fx || 'off';
  document.querySelectorAll('#trailSeg button').forEach((b) => {
    b.classList.toggle('active', b.dataset.val === selectedTrail);
  });
  document.querySelectorAll('#clickSeg button').forEach((b) => {
    b.classList.toggle('active', b.dataset.val === selectedClickFx);
  });
  document.getElementById('fxPet').checked = !!fx.pet;
  const fxBadge = document.getElementById('fxStatusBadge');
  fxBadge.textContent = fx.running ? '桌面特效运行中' : '已关闭';
  fxBadge.classList.toggle('ok', !!fx.running);

  // Spec cards
  const grid = document.getElementById('specGrid');
  grid.innerHTML = '';
  Object.entries(s.cursors || {}).forEach(([role, c]) => {
    const div = document.createElement('div');
    div.className = 'spec-item';
    div.dataset.cursorRole = role;
    div.innerHTML = `
      <div class="spec-box"><img data-preview-role="${role}" src="${c.previewFrames[0]}" /></div>
      <div>
        <div class="spec-name">${c.zh}</div>
        <div class="spec-sub">${c.animated ? '动态 ANI' : '静态 CUR'}</div>
      </div>`;
    grid.appendChild(div);
  });

  applyPreviewCursors(s.cursors);
}

async function pushFxUpdate() {
  const pet = document.getElementById('fxPet').checked;
  const enabled = (selectedTrail !== 'off') || (selectedClickFx !== 'off') || pet;
  const res = await api('/api/fx', { enabled, trail: selectedTrail, click_fx: selectedClickFx, pet });
  if (res.state) renderState(res.state);
  showToast(res.message || (enabled ? '已更新全桌面特效' : '已关闭桌面特效'));
}

document.querySelectorAll('#catTabs button').forEach((btn) => {
  btn.addEventListener('click', () => {
    activeCat = btn.dataset.cat;
    document.querySelectorAll('#catTabs button').forEach((b) => b.classList.toggle('active', b === btn));
    if (state) renderState(state);
  });
});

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
document.getElementById('fxPet').addEventListener('change', pushFxUpdate);
document.getElementById('stopFxBtn').addEventListener('click', async () => {
  selectedTrail = 'off';
  selectedClickFx = 'off';
  document.getElementById('fxPet').checked = false;
  await pushFxUpdate();
});

document.getElementById('outlineRange').addEventListener('input', (e) => {
  document.getElementById('outlineVal').textContent = e.target.value;
});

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

async function selectPreset(p) {
  uploadedBase64 = null;
  document.getElementById('packName').value = p.name;
  document.getElementById('outlineRange').value = p.outline;
  document.getElementById('outlineVal').textContent = p.outline;
  document.getElementById('pixelArt').checked = !!p.pixel_art;
  document.getElementById('accentColor').value = p.accent;
  showToast(`正在切换「${p.name}」...`);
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

document.getElementById('genBtn').addEventListener('click', async () => {
  const btn = document.getElementById('genBtn');
  btn.disabled = true;
  btn.textContent = '正在生成中...';
  try {
    const res = await api('/api/generate', {
      image_base64: uploadedBase64,
      preset_id: uploadedBase64 ? '' : (state?.active_preset || 'orange-cat'),
      name: document.getElementById('packName').value.trim() || 'Custom Cursor',
      outline: Number(document.getElementById('outlineRange').value),
      pixel_art: document.getElementById('pixelArt').checked,
      with_tip: document.getElementById('withTip').checked,
      accent_color: document.getElementById('accentColor').value,
    });
    if (res.error) {
      showToast('生成失败：' + res.error);
    } else {
      renderState(res.state);
      showToast('✨ 全套鼠标指针已生成！');
    }
  } finally {
    btn.disabled = false;
    btn.textContent = '✨ 生成 / 更新全套指针';
  }
});

document.getElementById('applyOsBtn').addEventListener('click', async () => {
  const res = await api('/api/install', {});
  const box = document.getElementById('osHint');
  box.textContent = res.message || '';
  box.classList.toggle('show', !!res.message);
  showToast(res.ok ? '✅ 已触发系统应用' : '⚠️ 需要完成一步安装');
});

document.getElementById('restoreOsBtn').addEventListener('click', async () => {
  const res = await api('/api/restore', {});
  showToast(res.message || '已恢复默认鼠标');
});

document.getElementById('openFolderBtn').addEventListener('click', async () => {
  await api('/api/open-folder', {});
  showToast('📂 已打开导出文件夹');
});

document.getElementById('themeBtn').addEventListener('click', () => {
  document.body.classList.toggle('dark');
});

// Boot
api('/api/state').then(renderState);
</script>
</body>
</html>
"""


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep terminal output clean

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
            msg = "✨ 全桌面特效已开启（可在顶部菜单栏 ✨ 随时开关）" if ok else (proc.stderr.strip() or "启动失败")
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
            installer = SCRIPT_DIR / "install_cursor.py"
            proc = subprocess.run(
                [sys.executable, str(installer), "restore"],
                capture_output=True,
                text=True,
                check=False,
            )
            out = (proc.stdout or proc.stderr or "").strip()
            self._send_json({"ok": proc.returncode == 0, "message": out})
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
