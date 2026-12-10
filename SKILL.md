---
name: custom-cursor
description: Launch a local Custom Cursor Studio with 44 curated cursor presets, 60fps global desktop trails and click effects, and zero-third-party-app one-click apply/restore for macOS and Windows. Use when the user asks to customize their mouse cursor, apply themed pointer packs, toggle desktop mouse trails or click effects, or restore default system cursors.
---

# Custom Cursor Magic Skill

Customize system mouse cursors and full-desktop 60fps effects on **macOS** and **Windows** using 44 built-in curated presets, one-click vibe themes, a local Web Studio, and native OS apply/restore (zero third-party apps required).

## When to Use

- User wants to open the visual Custom Cursor Studio to browse presets, tweak sticker outlines/colors, and preview all 8 cursor states.
- User wants to apply a themed custom cursor pack or toggle global desktop mouse trails, click effects, or pet follower.
- User wants to restore their default system mouse cursors and stop all desktop effects.

## Workflow

### Recommended: Launch the Local Web Studio (Zero CLI for the User)

When the user wants a visual interface to browse the 44 built-in cursor presets, switch vibe themes, toggle desktop effects (trails, click FX, pet follower), and apply/restore system cursors with one click:

```bash
uv run scripts/studio_server.py
```

This starts a local control panel at `http://127.0.0.1:8765` and opens it in the user's browser. All preset selection, style fine-tuning, global desktop FX toggles, and OS install/restore actions happen via buttons in the browser.

### Alternative: Direct CLI Commands

#### 1. Apply a Built-in Preset Pack to the System (Only When User Confirms)

Never overwrite the user's OS cursors without explicit confirmation. Once confirmed:

```bash
python3 scripts/install_cursor.py apply --pack-dir "./output/<slug>"
```

- **macOS**: Uses the built-in native Swift CoreGraphics engine (**no Mousecape required**) and installs a lightweight `~/Library/LaunchAgents/com.cursormagic.apply.plist` so custom cursors persist across reboots.
- **Windows**: Automatically backs up the user's original registry cursor settings to `.runtime/windows_backup.json`, copies `.cur`/`.ani` to `%LOCALAPPDATA%\CustomCursors\`, updates `HKCU\Control Panel\Cursors`, and refreshes cursors immediately (no admin or logout required). Users can also right-click `windows/install.inf` → **Install**.

#### 2. Launch Real-Time Desktop Effects (Optional, Mix & Match)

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

#### 3. Restore Default Cursors Anytime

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
