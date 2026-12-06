---
name: custom-cursor
description: Turn any photo, pet picture, avatar, or AI-generated illustration into a full custom mouse cursor pack for Windows (.cur/.ani/.inf) and macOS Mousecape (.cape), complete with an interactive HTML preview playground and one-click OS install/restore. Use when the user asks to make a custom mouse cursor, turn an image into a cursor, create animated pointers, or restore default system cursors.
---

# Custom Cursor Maker Skill

Turn any user-provided image (or AI-generated character) into a polished, multi-state custom mouse cursor pack for **Windows** (`.cur`, `.ani`, `install.inf`) and **macOS** (`.cape` for Mousecape), plus a live browser **preview playground** (`preview.html`) and **one-click apply/restore**.

## When to Use

- User uploads or points to an image (pet photo, avatar, sticker, logo) and wants it turned into a mouse cursor or full cursor theme.
- User asks to generate a themed custom cursor pack (e.g., pixel-art cat, hand-drawn Shiba Inu, minimalist icon) from a text prompt.
- User wants to preview, install, or restore their system mouse cursors.

## Workflow

### Recommended: Launch the Local Web Studio (Zero CLI for the User)

When the user wants a visual interface to upload images, customize styles, toggle desktop effects (star/sakura trail, pet follower, click fireworks), and apply/restore system cursors with one click:

```bash
uv run scripts/studio_server.py
```

This starts a local control panel at `http://127.0.0.1:8765` and opens it in the user's browser. All generation, global desktop FX toggles, and OS install/restore actions happen via buttons in the browser.

### Alternative: Direct Headless / Chat-Driven Generation

### Step 1: Gather or Prepare the Source Image(s)

- **Case A — User provided an image**: Use that image directly as `--input`.
  - If the user also asks to **stylize** it (e.g., "turn my cat photo into pixel art / chibi sticker / crayon style") or generate **distinct poses** per state (e.g., paw reaching out for `link`, sleeping for `busy`), and you have an image generation/editing tool available, generate clean square images on a **solid light background** (or transparent background), then pass them via `--input` and `--state-image role=path`.
  - If no image generation tool is available (or user wants the original photo directly), pass `--input` directly—the local script handles background removal, sticker border, drop shadow, and all 8 cursor states offline.
- **Case B — User gave a text description only (no image)**:
  - If you have an image generation tool, generate a crisp, centered cute icon/mascot on a solid white background, then feed it into `make_cursor.py`.
  - Otherwise, ask the user for an image path or run `examples/generate_demo.py` to test the pipeline.

### Step 2: Build the Cursor Pack

Run `scripts/make_cursor.py` from this skill directory. Prefer `uv run` (auto-installs `pillow` with zero setup); fall back to `python3` if `pillow` is already installed.

```bash
uv run scripts/make_cursor.py \
  --input "/path/to/pet.png" \
  --name "My Cute Cat" \
  --out "./output/my-cute-cat" \
  --open-preview
```

#### Useful Options

| Flag | Default | Purpose |
|---|---|---|
| `--remove-bg` | `auto` | `auto` (keeps existing alpha, uses `rembg` if installed, else border flood-fill), `rembg`, `flood`, or `none` |
| `--bg-tolerance` | `38` | Color tolerance for flood-fill background removal (increase to `55` for slightly uneven solid backgrounds) |
| `--outline` | `5` | White sticker outline width in px (`0` disables outline) |
| `--outline-color` | `#FFFFFF` | Sticker outline hex color |
| `--accent-color` | `#FF6B9D` | Accent color for link sparkles & loading spinners |
| `--with-tip` | off | Add a mini pointer arrow tip at `(0, 0)` (off by default for a pure mascot look) |
| `--pixel-art` | off | Convert the subject into retro pixel-art style |
| `--hotspot` | `auto` | `auto`, `top-left`, `center`, or `x,y` |
| `--state-image` | none | Override a specific role with its own image (repeatable): `normal`, `link`, `busy`, `working`, `text`, `unavailable`, `precision`, `move` |
| `--platform` | `all` | `all`, `windows`, `macos`, or `auto` |
| `--open-preview` | off | Automatically open `preview.html` in the user's browser |

> **Tip for real-world photos with busy backgrounds**: If `flood` leaves background artifacts and `rembg` is not installed, suggest running with `uv run --with pillow --with rembg --with onnxruntime scripts/make_cursor.py --remove-bg rembg ...` or removing the background first.

### Step 3: Let the User Preview Before Installing

Always show the user the generated `preview.html` path (or open it with `--open-preview`) so they can test:
- Click accuracy (hotspot alignment)
- Light mode vs. dark mode contrast
- Animated `busy` & `working` states

### Step 4: Apply to System (Only When User Confirms)

Never overwrite the user's OS cursors without explicit confirmation. Once confirmed:

```bash
python3 scripts/install_cursor.py apply --pack-dir "./output/my-cute-cat"
```

- **Windows**: Automatically backs up the user's original registry cursor settings to `~/.custom-cursor-skill/windows_backup.json`, copies `.cur`/`.ani` to `%LOCALAPPDATA%\CustomCursors\`, updates `HKCU\Control Panel\Cursors`, and refreshes cursors immediately (no admin or logout required). Users can also right-click `windows/install.inf` → **Install**.
- **macOS**: Copies the `.cape` file into Mousecape's library and opens it in Mousecape. If Mousecape is not installed, guide the user to install it via `brew install --cask mousecape` (macOS does not natively support third-party system cursors without Mousecape).

### Step 5: Launch Real-Time Desktop Effects (Optional, Mix & Match)

Ask the user which effects they want—do **not** enable all of them at once unless requested. Each effect is independently toggleable (and on macOS, users can toggle them live anytime from the `✨` menu bar icon):

```bash
# Example A: Only pet follower (uses pure png/pet.png without any extra arrow)
python3 scripts/cursor_fx.py start --pack-dir "./output/my-cute-cat" --pet --background

# Example B: Only sakura trail
python3 scripts/cursor_fx.py start --pack-dir "./output/my-cute-cat" --trail sakura --background

# Example C: Star trail + click fireworks
python3 scripts/cursor_fx.py start --pack-dir "./output/my-cute-cat" --trail star --firework --background

# Stop desktop overlay anytime
python3 scripts/cursor_fx.py stop
```

### Step 6: Restore Default Cursors Anytime

If the user asks to revert back to their original system cursor:

```bash
python3 scripts/install_cursor.py restore
```

## Output Structure

```text
output/<slug>/
├── preview.html          # Standalone interactive playground (open in browser)
├── manifest.json         # Metadata and file paths
├── png/                  # High-res 128x128 PNG previews of all 8 states
├── windows/
│   ├── normal.cur        # Multi-res 32/48/64px static cursor
│   ├── link.cur
│   ├── busy.ani          # 8-frame animated cursor
│   ├── working.ani       # 8-frame animated cursor
│   ├── text.cur
│   ├── unavailable.cur
│   ├── precision.cur
│   ├── move.cur
│   └── install.inf       # Right-click Windows installer
└── macos/
    └── <slug>.cape       # HiDPI (1x + 2x Retina) Mousecape theme
```
