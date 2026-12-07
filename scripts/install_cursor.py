#!/usr/bin/env python3
"""Cross-platform cursor pack installer and one-click restore helper (Windows & macOS)."""

from __future__ import annotations

import argparse
import json
import os
import platform
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
STATE_DIR = SKILL_ROOT / ".runtime"
WIN_BACKUP_FILE = STATE_DIR / "windows_backup.json"
MAC_APPLY_SRC = SCRIPT_DIR / "macos_apply.swift"
MAC_APPLY_BIN = STATE_DIR / "macos_apply_bin"
MAC_ACTIVE_CAPE = STATE_DIR / "active.cape"
MAC_LAUNCH_AGENT = Path.home() / "Library" / "LaunchAgents" / "com.cursormagic.apply.plist"

WIN_REG_KEYS = {
    "normal": "Arrow",
    "link": "Hand",
    "busy": "Wait",
    "working": "AppStarting",
    "text": "IBeam",
    "unavailable": "No",
    "precision": "Crosshair",
    "move": "SizeAll",
}


def _find_mousecape_app() -> Path | None:
    candidates = [
        Path("/Applications/Mousecape.app"),
        Path.home() / "Applications" / "Mousecape.app",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _apply_windows(pack_dir: Path) -> int:
    import ctypes
    import winreg

    win_dir = pack_dir / "windows"
    if not win_dir.exists():
        print(f"Error: Windows cursor directory not found: {win_dir}", file=sys.stderr)
        return 1

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    reg_path = r"Control Panel\Cursors"

    # 1. Backup existing registry cursor values (preserve original defaults)
    if not WIN_BACKUP_FILE.exists():
        backup: Dict[str, str] = {}
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_READ) as key:
            for reg_name in WIN_REG_KEYS.values():
                try:
                    val, _ = winreg.QueryValueEx(key, reg_name)
                    backup[reg_name] = str(val)
                except FileNotFoundError:
                    backup[reg_name] = ""
        WIN_BACKUP_FILE.write_text(json.dumps(backup, indent=2), encoding="utf-8")
        print(f"Backed up original Windows cursor config to: {WIN_BACKUP_FILE}")

    # 2. Copy cursor files to a stable user-local folder (no admin needed)
    local_app = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
    dest_dir = local_app / "CustomCursors" / pack_dir.name
    dest_dir.mkdir(parents=True, exist_ok=True)

    applied: Dict[str, str] = {}
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
        for role, reg_name in WIN_REG_KEYS.items():
            src_ani = win_dir / f"{role}.ani"
            src_cur = win_dir / f"{role}.cur"
            src = src_ani if src_ani.exists() else (src_cur if src_cur.exists() else None)
            if not src:
                continue
            dst = dest_dir / src.name
            shutil.copy2(src, dst)
            winreg.SetValueEx(key, reg_name, 0, winreg.REG_EXPAND_SZ, str(dst))
            applied[reg_name] = str(dst)

    # 3. Notify Windows to reload system cursors immediately (SPI_SETCURSORS = 0x0057)
    ctypes.windll.user32.SystemParametersInfoW(0x0057, 0, None, 0x0002)
    print(f"Applied {len(applied)} cursors on Windows! Run `install_cursor.py restore` anytime to revert.")
    return 0


def _restore_windows() -> int:
    import ctypes
    import winreg

    reg_path = r"Control Panel\Cursors"
    backup: Dict[str, str] = {}
    if WIN_BACKUP_FILE.exists():
        backup = json.loads(WIN_BACKUP_FILE.read_text(encoding="utf-8"))

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, reg_path, 0, winreg.KEY_SET_VALUE) as key:
        for reg_name in WIN_REG_KEYS.values():
            original = backup.get(reg_name, "")
            winreg.SetValueEx(key, reg_name, 0, winreg.REG_EXPAND_SZ, original)

    ctypes.windll.user32.SystemParametersInfoW(0x0057, 0, None, 0x0002)
    print("Restored original Windows system cursors.")
    return 0


def _ensure_macos_applier() -> Path:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    need_build = (not MAC_APPLY_BIN.exists()) or (MAC_APPLY_SRC.stat().st_mtime > MAC_APPLY_BIN.stat().st_mtime)
    if need_build:
        subprocess.run(
            [
                "swiftc",
                "-O",
                "-module-cache-path",
                "/tmp/swift_mod_cache",
                str(MAC_APPLY_SRC),
                "-o",
                str(MAC_APPLY_BIN),
                "-framework",
                "AppKit",
                "-framework",
                "CoreGraphics",
                "-framework",
                "ImageIO",
            ],
            check=True,
        )
    return MAC_APPLY_BIN


def _write_macos_launch_agent(binary: Path, cape_file: Path) -> None:
    """Persist cursor theme across macOS reboots/logins via a lightweight LaunchAgent (runs once at login)."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(cape_file, MAC_ACTIVE_CAPE)
    MAC_LAUNCH_AGENT.parent.mkdir(parents=True, exist_ok=True)
    plist_obj = {
        "Label": "com.cursormagic.apply",
        "ProgramArguments": [str(binary.resolve()), "apply", str(MAC_ACTIVE_CAPE.resolve())],
        "RunAtLoad": True,
        "KeepAlive": False,
        "StandardOutPath": "/tmp/cursormagic_apply.log",
        "StandardErrorPath": "/tmp/cursormagic_apply.log",
    }
    MAC_LAUNCH_AGENT.write_bytes(plistlib.dumps(plist_obj, fmt=plistlib.FMT_XML))
    subprocess.run(["launchctl", "unload", str(MAC_LAUNCH_AGENT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    subprocess.run(["launchctl", "load", str(MAC_LAUNCH_AGENT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def _remove_macos_launch_agent() -> None:
    if MAC_LAUNCH_AGENT.exists():
        subprocess.run(["launchctl", "unload", str(MAC_LAUNCH_AGENT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        MAC_LAUNCH_AGENT.unlink(missing_ok=True)
    MAC_ACTIVE_CAPE.unlink(missing_ok=True)


def _apply_macos(pack_dir: Path) -> int:
    mac_dir = pack_dir / "macos"
    capes = list(mac_dir.glob("*.cape")) if mac_dir.exists() else []
    if not capes:
        print(f"Error: No .cape file found in {mac_dir}", file=sys.stderr)
        return 1

    cape_file = capes[0]
    binary = _ensure_macos_applier()
    proc = subprocess.run([str(binary), "apply", str(cape_file)], capture_output=True, text=True, check=False)
    if proc.returncode == 0:
        try:
            _write_macos_launch_agent(binary, cape_file)
            print("已全局生效并开启开机自动保持（重启后不再失效，点恢复默认可清除）！")
        except Exception as exc:
            print(f"{proc.stdout.strip()}（开机自启写入跳过: {exc}）")
    else:
        if proc.stdout:
            print(proc.stdout.strip())
        if proc.stderr:
            print(proc.stderr.strip(), file=sys.stderr)
    return proc.returncode


def _restore_macos() -> int:
    _remove_macos_launch_agent()
    binary = _ensure_macos_applier()
    proc = subprocess.run([str(binary), "restore"], capture_output=True, text=True, check=False)
    if proc.stdout:
        print(proc.stdout.strip())
    if proc.stderr:
        print(proc.stderr.strip(), file=sys.stderr)
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply or restore custom cursor packs.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_apply = sub.add_parser("apply", help="Apply a generated cursor pack to the current OS")
    p_apply.add_argument("--pack-dir", required=True, help="Path to generated cursor pack folder")

    sub.add_parser("restore", help="Restore default system cursors")
    sub.add_parser("status", help="Inspect current OS and cursor installer status")

    args = parser.parse_args()
    host = platform.system().lower()

    if args.command == "status":
        info = {
            "os": host,
            "windows_backup_exists": WIN_BACKUP_FILE.exists(),
            "mousecape_installed": bool(_find_mousecape_app()) if host == "darwin" else None,
        }
        print(json.dumps(info, indent=2))
        return 0

    if args.command == "apply":
        pack_dir = Path(args.pack_dir).expanduser().resolve()
        if host == "windows":
            return _apply_windows(pack_dir)
        if host == "darwin":
            return _apply_macos(pack_dir)
        print(f"Unsupported OS for auto-install: {host}. You can still use the preview.html or export files.", file=sys.stderr)
        return 1

    if args.command == "restore":
        if host == "windows":
            return _restore_windows()
        if host == "darwin":
            return _restore_macos()
        print(f"Unsupported OS for auto-restore: {host}.", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
