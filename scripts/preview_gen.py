"""Generate a self-contained interactive HTML playground for previewing & recording custom cursors."""

from __future__ import annotations

import base64
import html
import io
import json
from pathlib import Path
from typing import Dict, List, Sequence

from PIL import Image

from cursor_formats import CursorSpec

ROLE_LABELS = {
    "normal": ("默认指针", "Normal / Arrow"),
    "link": ("链接悬停", "Link / Pointer"),
    "busy": ("加载中 (动态)", "Busy / Animated"),
    "working": ("后台运行 (动态)", "Working / Animated"),
    "text": ("文字选择", "Text / I-Beam"),
    "unavailable": ("禁止点击", "Unavailable"),
    "precision": ("精准定位", "Precision / Crosshair"),
    "move": ("拖动移动", "Move / Grab"),
}


def _img_to_data_uri(img: Image.Image, size: int) -> str:
    resized = img.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    resized.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def generate_preview_html(
    specs: Sequence[CursorSpec],
    pack_name: str,
    out_path: Path,
    cursor_css_size: int = 36,
    pet_image: Image.Image | None = None,
) -> Path:
    """Write a standalone HTML playground file with live CSS cursor zones & animated preview."""
    cursor_payload: Dict[str, dict] = {}
    cards_html: List[str] = []

    for spec in specs:
        css_frames = [_img_to_data_uri(f, cursor_css_size) for f in spec.frames]
        preview_frames = [_img_to_data_uri(f, 96) for f in spec.frames]
        hx = int(round(spec.hotspot[0] * (cursor_css_size - 1)))
        hy = int(round(spec.hotspot[1] * (cursor_css_size - 1)))
        hx_pct = round(spec.hotspot[0] * 100, 1)
        hy_pct = round(spec.hotspot[1] * 100, 1)

        cursor_payload[spec.role] = {
            "frames": css_frames,
            "previewFrames": preview_frames,
            "hx": hx,
            "hy": hy,
            "duration": spec.frame_duration_ms,
        }

        zh_name, en_name = ROLE_LABELS.get(spec.role, (spec.role, spec.role))
        badge = '<span class="pill anim">ANI 动态</span>' if spec.is_animated else '<span class="pill">CUR 静态</span>'
        cards_html.append(
            f"""
            <div class="spec-card" data-cursor-role="{spec.role}">
              <div class="spec-stage">
                <img class="spec-img" data-preview-role="{spec.role}" src="{preview_frames[0]}" alt="{html.escape(spec.role)}" />
                <span class="hotspot-dot" style="left:{hx_pct}%;top:{hy_pct}%;" title="热点 ({hx}, {hy})"></span>
              </div>
              <div class="spec-meta">
                <div class="spec-title">{html.escape(zh_name)} {badge}</div>
                <div class="spec-sub">{html.escape(en_name)} · 热点 ({hx},{hy})</div>
              </div>
            </div>
            """
        )

    safe_name = html.escape(pack_name)
    data_json = json.dumps(cursor_payload)
    pet_src = pet_image if pet_image is not None else (specs[0].frames[0] if specs else None)
    pet_img_uri = _img_to_data_uri(pet_src, 96) if pet_src is not None else ""

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{safe_name} — 自定义鼠标指针试玩台</title>
<style>
  :root {{
    --bg: #f6f7fb;
    --card: #ffffff;
    --text: #181a24;
    --muted: #666c7e;
    --border: rgba(24, 26, 36, 0.09);
    --accent: #ff5c8a;
    --accent-soft: rgba(255, 92, 138, 0.12);
    --checker-a: #f0f2f7;
    --checker-b: #e4e8f0;
  }}
  body.dark {{
    --bg: #11131a;
    --card: #1a1d28;
    --text: #f3f5fa;
    --muted: #98a0b5;
    --border: rgba(255, 255, 255, 0.10);
    --accent: #ff7098;
    --accent-soft: rgba(255, 112, 152, 0.16);
    --checker-a: #222634;
    --checker-b: #2b3042;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    transition: background 0.2s, color 0.2s;
    min-height: 100vh;
    padding: 32px 24px 56px;
  }}
  .wrap {{ max-width: 980px; margin: 0 auto; }}
  header {{
    display: flex; align-items: center; justify-content: space-between; gap: 16px;
    margin-bottom: 24px; flex-wrap: wrap;
  }}
  h1 {{ margin: 0; font-size: 24px; letter-spacing: -0.02em; }}
  .subtitle {{ margin: 6px 0 0; color: var(--muted); font-size: 14px; }}
  .controls {{ display: flex; gap: 10px; align-items: center; }}
  button.ctrl-btn {{
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    padding: 9px 14px; border-radius: 999px; font-size: 13px; font-weight: 600;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04); transition: transform 0.12s;
  }}
  button.ctrl-btn:active {{ transform: scale(0.96); }}

  .playground {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px; margin-bottom: 30px;
  }}
  .zone {{
    background: var(--card); border: 1px solid var(--border); border-radius: 18px;
    padding: 20px; min-height: 132px; display: flex; flex-direction: column;
    justify-content: space-between; gap: 12px;
    box-shadow: 0 6px 20px rgba(0,0,0,0.04);
    transition: border-color 0.15s, transform 0.15s;
  }}
  .zone:hover {{ border-color: var(--accent); }}
  .zone-title {{ font-size: 14px; font-weight: 700; }}
  .zone-desc {{ font-size: 12px; color: var(--muted); }}
  .demo-cta {{
    display: inline-flex; align-items: center; justify-content: center;
    padding: 10px 16px; border-radius: 12px; border: none;
    background: var(--accent); color: #fff; font-weight: 700; font-size: 13px;
  }}
  .demo-input {{
    width: 100%; padding: 10px 12px; border-radius: 10px;
    border: 1px solid var(--border); background: var(--bg); color: var(--text);
    font-size: 13px; outline: none;
  }}
  .demo-disabled {{
    padding: 10px 14px; border-radius: 12px; border: 1px dashed var(--border);
    color: var(--muted); font-size: 13px; text-align: center;
  }}
  .section-label {{
    font-size: 15px; font-weight: 700; margin: 0 0 14px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .grid {{
    display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 14px;
  }}
  .spec-card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 16px;
    padding: 14px; display: flex; align-items: center; gap: 14px;
  }}
  .spec-stage {{
    position: relative; width: 64px; height: 64px; flex: 0 0 64px;
    border-radius: 12px; overflow: hidden;
    background-image: linear-gradient(45deg, var(--checker-a) 25%, transparent 25%),
      linear-gradient(-45deg, var(--checker-a) 25%, transparent 25%),
      linear-gradient(45deg, transparent 75%, var(--checker-a) 75%),
      linear-gradient(-45deg, transparent 75%, var(--checker-a) 75%);
    background-size: 16px 16px;
    background-position: 0 0, 0 8px, 8px -8px, -8px 0;
    background-color: var(--checker-b);
    display: grid; place-items: center;
  }}
  .spec-img {{ width: 56px; height: 56px; object-fit: contain; pointer-events: none; }}
  .hotspot-dot {{
    position: absolute; width: 8px; height: 8px; border-radius: 50%;
    background: #ff3b6b; border: 2px solid #fff; transform: translate(-50%, -50%);
    box-shadow: 0 0 0 1px rgba(0,0,0,0.35); pointer-events: none;
    transition: opacity 0.15s;
  }}
  body.hide-hotspots .hotspot-dot {{ opacity: 0; }}
  .spec-title {{ font-size: 13px; font-weight: 700; display: flex; align-items: center; gap: 6px; }}
  .spec-sub {{ font-size: 11px; color: var(--muted); margin-top: 4px; }}
  .pill {{
    font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 999px;
    background: var(--accent-soft); color: var(--accent);
  }}
  .pill.anim {{ background: rgba(76, 175, 255, 0.16); color: #2b8eff; }}
  .toast {{
    position: fixed; bottom: 24px; right: 24px; background: var(--text); color: var(--bg);
    padding: 10px 16px; border-radius: 12px; font-size: 13px; font-weight: 600;
    opacity: 0; transform: translateY(8px); transition: all 0.2s; pointer-events: none;
  }}
  .toast.show {{ opacity: 1; transform: translateY(0); }}
  #fxCanvas {{
    position: fixed; inset: 0; width: 100vw; height: 100vh;
    pointer-events: none; z-index: 9999;
  }}
  button.ctrl-btn.active {{
    border-color: var(--accent); background: var(--accent-soft); color: var(--accent);
  }}
</style>
</head>
<body data-cursor-role="normal">
  <canvas id="fxCanvas"></canvas>
  <div class="wrap">
    <header>
      <div>
        <h1>✨ {safe_name} — 鼠标指针实时试玩台</h1>
        <p class="subtitle">移动和点击鼠标，实时体验指针贴图 + 星光/樱花拖尾 + 跟屁虫宠物 + 点击烟花</p>
      </div>
      <div class="controls">
        <button class="ctrl-btn" data-cursor-role="link" id="toggleTrail">✨ 拖尾：关</button>
        <button class="ctrl-btn" data-cursor-role="link" id="togglePet">🐾 跟屁虫：关</button>
        <button class="ctrl-btn" data-cursor-role="link" id="toggleFirework">🎆 烟花：关</button>
        <button class="ctrl-btn" data-cursor-role="link" id="toggleTheme">🌙 深色/浅色</button>
        <button class="ctrl-btn" data-cursor-role="link" id="toggleHotspot">🎯 热点红点</button>
      </div>
    </header>

    <div class="playground">
      <div class="zone" data-cursor-role="link">
        <div>
          <div class="zone-title">👆 按钮 / 链接悬停</div>
          <div class="zone-desc">移上来测试 Link 状态点击手感</div>
        </div>
        <button class="demo-cta" data-cursor-role="link" id="likeBtn">❤️ 点我试一试 (0)</button>
      </div>

      <div class="zone" data-cursor-role="busy">
        <div>
          <div class="zone-title">⏳ 加载中 (动态 .ani)</div>
          <div class="zone-desc">悬停在此区域查看动态旋转/摇晃效果</div>
        </div>
        <div class="demo-disabled" data-cursor-role="busy">Loading 动效预览区...</div>
      </div>

      <div class="zone" data-cursor-role="working">
        <div>
          <div class="zone-title">⚡ 后台运行 (动态 .ani)</div>
          <div class="zone-desc">保留主指针 + 右下角迷你加载环</div>
        </div>
        <div class="demo-disabled" data-cursor-role="working">后台任务处理中...</div>
      </div>

      <div class="zone" data-cursor-role="text">
        <div>
          <div class="zone-title">✍️ 文字输入 (I-Beam)</div>
          <div class="zone-desc">移到输入框试试文本选择指针</div>
        </div>
        <input class="demo-input" data-cursor-role="text" type="text" value="这是我用 AI Skill 做的指针！" />
      </div>

      <div class="zone" data-cursor-role="unavailable">
        <div>
          <div class="zone-title">🚫 不可点击状态</div>
          <div class="zone-desc">悬停查看禁止角标效果</div>
        </div>
        <div class="demo-disabled" data-cursor-role="unavailable">已禁用按钮</div>
      </div>

      <div class="zone" data-cursor-role="precision">
        <div>
          <div class="zone-title">🎯 精准定位 / 截图</div>
          <div class="zone-desc">十字准星中心对齐热点</div>
        </div>
        <div class="demo-disabled" data-cursor-role="precision">瞄准中心点 +</div>
      </div>

      <div class="zone" data-cursor-role="move">
        <div>
          <div class="zone-title">✋ 拖动 / 移动</div>
          <div class="zone-desc">适合窗口或画布拖拽场景</div>
        </div>
        <div class="demo-disabled" data-cursor-role="move">可拖动元素区域</div>
      </div>
    </div>

    <div class="section-label">
      <span>📦 全套 8 个指针状态总览（红点代表实际点击热点）</span>
    </div>
    <div class="grid">
      {"".join(cards_html)}
    </div>
  </div>

  <div class="toast" id="toast">✨ 点击精准命中！</div>

<script>
const CURSORS = {data_json};
const frameIdx = {{}};

function applyCursor(el, role, idx) {{
  const c = CURSORS[role];
  if (!c || !c.frames.length) return;
  const url = c.frames[idx % c.frames.length];
  el.style.cursor = `url("${{url}}") ${{c.hx}} ${{c.hy}}, auto`;
}}

// Initialize all static & animated cursor zones
document.querySelectorAll('[data-cursor-role]').forEach((el) => {{
  applyCursor(el, el.dataset.cursorRole, 0);
}});

// Animate multi-frame roles (busy, working)
Object.entries(CURSORS).forEach(([role, c]) => {{
  if (c.frames.length <= 1) return;
  frameIdx[role] = 0;
  setInterval(() => {{
    frameIdx[role] = (frameIdx[role] + 1) % c.frames.length;
    const idx = frameIdx[role];
    document.querySelectorAll(`[data-cursor-role="${{role}}"]`).forEach((el) => {{
      applyCursor(el, role, idx);
    }});
    document.querySelectorAll(`img[data-preview-role="${{role}}"]`).forEach((img) => {{
      img.src = c.previewFrames[idx % c.previewFrames.length];
    }});
  }}, c.duration || 100);
}});

// UI controls
let clicks = 0;
const likeBtn = document.getElementById('likeBtn');
const toast = document.getElementById('toast');
let toastTimer;
likeBtn.addEventListener('click', () => {{
  clicks++;
  likeBtn.textContent = `❤️ 点我试一试 (${{clicks}})`;
  toast.textContent = `✨ 第 ${{clicks}} 次点击精准命中！`;
  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 1400);
}});

document.getElementById('toggleTheme').addEventListener('click', () => {{
  document.body.classList.toggle('dark');
}});

document.getElementById('toggleHotspot').addEventListener('click', () => {{
  document.body.classList.toggle('hide-hotspots');
}});

// === Real-time Code Effects: Trail (Star / Sakura) + Pet Follower + Click Fireworks ===
const fxCanvas = document.getElementById('fxCanvas');
const ctx = fxCanvas.getContext('2d');
let dpr = Math.min(window.devicePixelRatio || 1, 2);

function resizeFx() {{
  dpr = Math.min(window.devicePixelRatio || 1, 2);
  fxCanvas.width = Math.floor(window.innerWidth * dpr);
  fxCanvas.height = Math.floor(window.innerHeight * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
resizeFx();
window.addEventListener('resize', resizeFx);

const fxState = {{
  trail: 'off', // 'off' | 'star' | 'sakura'
  pet: false,
  firework: false,
}};

const trailBtn = document.getElementById('toggleTrail');
const petBtn = document.getElementById('togglePet');
const fwBtn = document.getElementById('toggleFirework');

trailBtn.addEventListener('click', () => {{
  const order = ['off', 'star', 'sakura'];
  fxState.trail = order[(order.indexOf(fxState.trail) + 1) % order.length];
  const labels = {{ off: '✨ 拖尾：关', star: '✨ 拖尾：星光', sakura: '🌸 拖尾：樱花' }};
  trailBtn.textContent = labels[fxState.trail];
  trailBtn.classList.toggle('active', fxState.trail !== 'off');
}});

petBtn.addEventListener('click', () => {{
  fxState.pet = !fxState.pet;
  petBtn.textContent = fxState.pet ? '🐾 跟屁虫：开' : '🐾 跟屁虫：关';
  petBtn.classList.toggle('active', fxState.pet);
}});

fwBtn.addEventListener('click', () => {{
  fxState.firework = !fxState.firework;
  fwBtn.textContent = fxState.firework ? '🎆 烟花：开' : '🎆 烟花：关';
  fwBtn.classList.toggle('active', fxState.firework);
}});

const petImg = new Image();
petImg.src = "{pet_img_uri}";

const mouse = {{ x: window.innerWidth * 0.5, y: window.innerHeight * 0.5, lastMove: performance.now(), active: false }};
const pet = {{ x: mouse.x + 42, y: mouse.y + 42, vx: 0, vy: 0, zzzTimer: 0 }};
const particles = [];
const zzzList = [];

const STAR_COLORS = ['#FFD166', '#FF6B9D', '#7BDFF2', '#C77DFF', '#FFFFFF'];
const SAKURA_COLORS = ['#FFB7C5', '#FF8FAB', '#FFD6E0', '#FFF0F3'];
const FW_COLORS = ['#FF5C8A', '#FFD166', '#4CC9F0', '#A8E6CF', '#C77DFF', '#FF9F1C'];

function spawnTrail(x, y) {{
  if (fxState.trail === 'off') return;
  const isSakura = fxState.trail === 'sakura';
  const count = isSakura ? 1 : 2;
  for (let i = 0; i < count; i++) {{
    const palette = isSakura ? SAKURA_COLORS : STAR_COLORS;
    particles.push({{
      kind: fxState.trail,
      x: x + (Math.random() - 0.5) * 8,
      y: y + (Math.random() - 0.5) * 8,
      vx: (Math.random() - 0.5) * (isSakura ? 1.4 : 1.1),
      vy: isSakura ? (0.6 + Math.random() * 1.1) : ((Math.random() - 0.5) * 1.1 - 0.2),
      size: isSakura ? (5 + Math.random() * 4.5) : (3 + Math.random() * 4.5),
      rot: Math.random() * Math.PI * 2,
      vrot: (Math.random() - 0.5) * 0.14,
      life: 1.0,
      decay: isSakura ? 0.016 : 0.028,
      color: palette[Math.floor(Math.random() * palette.length)],
    }});
  }}
}}

function spawnFirework(x, y) {{
  if (!fxState.firework) return;
  const n = 22;
  for (let i = 0; i < n; i++) {{
    const angle = (Math.PI * 2 * i) / n + (Math.random() - 0.5) * 0.25;
    const speed = 2.2 + Math.random() * 4.5;
    particles.push({{
      kind: 'spark',
      x, y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      size: 2.5 + Math.random() * 3.0,
      rot: 0,
      vrot: 0,
      life: 1.0,
      decay: 0.022 + Math.random() * 0.014,
      color: FW_COLORS[Math.floor(Math.random() * FW_COLORS.length)],
    }});
  }}
}}

let lastSpawnX = 0, lastSpawnY = 0;
window.addEventListener('pointermove', (e) => {{
  mouse.x = e.clientX;
  mouse.y = e.clientY;
  mouse.lastMove = performance.now();
  mouse.active = true;
  const dist = Math.hypot(mouse.x - lastSpawnX, mouse.y - lastSpawnY);
  if (dist >= 7) {{
    spawnTrail(mouse.x, mouse.y);
    lastSpawnX = mouse.x;
    lastSpawnY = mouse.y;
  }}
}});

window.addEventListener('pointerdown', (e) => {{
  spawnFirework(e.clientX, e.clientY);
}});

function drawStar(c, x, y, r, rot, color, alpha) {{
  c.save();
  c.translate(x, y);
  c.rotate(rot);
  c.globalAlpha = alpha;
  c.fillStyle = color;
  c.beginPath();
  for (let i = 0; i < 4; i++) {{
    const a1 = (i * Math.PI) / 2;
    const a2 = a1 + Math.PI / 4;
    if (i === 0) c.moveTo(Math.cos(a1) * r, Math.sin(a1) * r);
    else c.lineTo(Math.cos(a1) * r, Math.sin(a1) * r);
    c.lineTo(Math.cos(a2) * (r * 0.34), Math.sin(a2) * (r * 0.34));
  }}
  c.closePath();
  c.fill();
  c.restore();
}}

function drawPetal(c, x, y, r, rot, color, alpha) {{
  c.save();
  c.translate(x, y);
  c.rotate(rot);
  c.globalAlpha = alpha;
  c.fillStyle = color;
  c.beginPath();
  c.ellipse(0, 0, r, r * 0.55, 0, 0, Math.PI * 2);
  c.fill();
  c.restore();
}}

function tick(now) {{
  ctx.clearRect(0, 0, window.innerWidth, window.innerHeight);

  // 1. Update & draw particles
  for (let i = particles.length - 1; i >= 0; i--) {{
    const p = particles[i];
    p.x += p.vx;
    p.y += p.vy;
    p.rot += p.vrot;
    if (p.kind === 'spark') {{
      p.vx *= 0.94;
      p.vy = p.vy * 0.94 + 0.09;
    }} else if (p.kind === 'sakura') {{
      p.vx += Math.sin(now * 0.005 + i) * 0.03;
    }}
    p.life -= p.decay;
    if (p.life <= 0) {{
      particles.splice(i, 1);
      continue;
    }}
    if (p.kind === 'star') {{
      drawStar(ctx, p.x, p.y, p.size * (0.4 + p.life * 0.6), p.rot, p.color, p.life);
    }} else if (p.kind === 'sakura') {{
      drawPetal(ctx, p.x, p.y, p.size, p.rot, p.color, p.life);
    }} else {{
      ctx.save();
      ctx.globalAlpha = p.life;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size * p.life, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }}
  }}

  // 2. Update & draw spring-physics pet follower
  if (fxState.pet && mouse.active && petImg.complete) {{
    const targetX = mouse.x + 34;
    const targetY = mouse.y + 34;
    const dx = targetX - pet.x;
    const dy = targetY - pet.y;
    pet.vx = (pet.vx + dx * 0.09) * 0.78;
    pet.vy = (pet.vy + dy * 0.09) * 0.78;
    pet.x += pet.vx;
    pet.y += pet.vy;

    const speed = Math.hypot(pet.vx, pet.vy);
    const isIdle = (now - mouse.lastMove) > 1500 && speed < 0.4;
    const bob = isIdle ? Math.sin(now * 0.004) * 1.8 : Math.sin(now * 0.02) * Math.min(4, speed * 0.5);
    const tilt = Math.max(-0.22, Math.min(0.22, pet.vx * 0.025));
    const scaleY = isIdle ? (1.0 + Math.sin(now * 0.004) * 0.035) : 1.0;

    ctx.save();
    ctx.translate(pet.x, pet.y + bob);
    ctx.rotate(tilt);
    ctx.scale(1.0, scaleY);
    ctx.drawImage(petImg, -26, -26, 52, 52);
    ctx.restore();

    if (isIdle && now - pet.zzzTimer > 900) {{
      pet.zzzTimer = now;
      zzzList.push({{ x: pet.x + 16, y: pet.y - 22, life: 1.0 }});
    }}
  }}

  // 3. Draw floating Zzz when pet sleeps
  for (let i = zzzList.length - 1; i >= 0; i--) {{
    const z = zzzList[i];
    z.y -= 0.45;
    z.x += 0.2;
    z.life -= 0.012;
    if (z.life <= 0) {{
      zzzList.splice(i, 1);
      continue;
    }}
    ctx.save();
    ctx.globalAlpha = z.life;
    ctx.font = 'bold 13px -apple-system, sans-serif';
    ctx.fillStyle = '#ff6b9d';
    ctx.fillText('z', z.x, z.y);
    ctx.restore();
  }}

  requestAnimationFrame(tick);
}}
requestAnimationFrame(tick);
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    return out_path
