#!/usr/bin/env python3
"""Conservative Steam binary KeyValues editing; Python standard library only.

No Steam writes while its processes are running. Unknown VDF types, ambiguous
accounts, symlinks and concurrent changes fail closed. Backups precede writes.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import os
from pathlib import Path
import struct
import sys
import tempfile
import zlib


@dataclass
class Node:
    kind: int
    key: str
    value: object


def cstring(value: str) -> bytes:
    raw = value.encode("utf-8", "surrogateescape")
    if b"\0" in raw:
        raise ValueError("NUL in KeyValues string")
    return raw + b"\0"


def encode(nodes: list[Node]) -> bytes:
    result = bytearray()
    for node in nodes:
        result += bytes([node.kind]) + cstring(node.key)
        if node.kind == 0:
            result += encode(node.value)
        elif node.kind == 1:
            result += cstring(node.value)
        else:
            result += node.value
    return bytes(result) + b"\x08"


def decode(raw: bytes) -> list[Node]:
    pos = 0

    def string() -> str:
        nonlocal pos
        end = raw.index(b"\0", pos)
        value = raw[pos:end].decode("utf-8", "surrogateescape")
        pos = end + 1
        return value

    def section(depth=0) -> list[Node]:
        nonlocal pos
        if depth > 32:
            raise ValueError("KeyValues nesting too deep")
        nodes = []
        while pos < len(raw):
            kind = raw[pos]
            pos += 1
            if kind == 8:
                return nodes
            key = string()
            if kind == 0:
                value = section(depth + 1)
            elif kind == 1:
                value = string()
            elif kind in (2, 3, 4, 6, 7, 10):
                size = 8 if kind in (7, 10) else 4
                value = raw[pos:pos + size]
                if len(value) != size:
                    raise ValueError("Truncated KeyValues number")
                pos += size
            else:
                raise ValueError(f"Unsupported KeyValues type {kind}; file left untouched")
            nodes.append(Node(kind, key, value))
        raise ValueError("Missing KeyValues terminator")

    result = section()
    if pos != len(raw):
        raise ValueError("Trailing data in shortcuts.vdf")
    return result


def field(nodes: list[Node], key: str):
    found = [n for n in nodes if n.key.casefold() == key.casefold()]
    if len(found) > 1:
        raise ValueError(f"Duplicate field {key}")
    return found[0].value if found else None


def steam_running() -> bool:
    # Includes helpers so a partially closed Steam client is treated as active.
    for path in Path("/proc").glob("[0-9]*/comm"):
        try:
            name = path.read_text().strip().lower()
            if name in {"steam", "steam.sh", "steamwebhelper", "steam-runtime-l", "steam.exe"}:
                return True
        except FileNotFoundError:
            continue
        except PermissionError as exc:
            raise ValueError("Cannot verify that Steam is closed") from exc
    return False


def steam_accounts(home: Path) -> list[Path]:
    roots = [home / ".local/share/Steam", home / ".steam/steam",
             home / ".steam/root", home / ".var/app/com.valvesoftware.Steam/.local/share/Steam"]
    accounts = set()
    for root in roots:
        userdata = root / "userdata"
        if userdata.is_dir():
            accounts.update(p.resolve() for p in userdata.iterdir()
                            if p.is_dir() and p.name.isdecimal() and int(p.name) > 0)
    return sorted(accounts)


def shortcut(launcher: Path) -> Node:
    exe = f'"{launcher}"'
    name = "Xbox Cloud Gaming"
    appid = zlib.crc32((exe + name).encode()) | 0x80000000

    def text(key, value):
        return Node(1, key, value)

    def integer(key, value):
        return Node(2, key, struct.pack("<I", value))

    return Node(0, "0", [integer("appid", appid), text("AppName", name),
                         text("Exe", exe), text("StartDir", f'"{launcher.parent}"'),
                         text("icon", ""), text("ShortcutPath", ""), text("LaunchOptions", ""),
                         integer("IsHidden", 0), integer("AllowDesktopConfig", 1),
                         integer("AllowOverlay", 1), integer("OpenVR", 0),
                         integer("Devkit", 0), text("DevkitGameID", ""),
                         integer("DevkitOverrideAppID", 0), integer("LastPlayTime", 0),
                         text("FlatpakAppID", ""), Node(0, "tags", [text("0", "Cloud Gaming")])])


def updated(raw: bytes | None, launcher: Path, action: str) -> bytes | None:
    root = decode(raw) if raw is not None else [Node(0, "shortcuts", [])]
    if len(root) != 1 or root[0].kind != 0 or root[0].key != "shortcuts":
        raise ValueError("Unexpected shortcuts.vdf root")
    entries = root[0].value
    if any(n.kind != 0 or not n.key.isdecimal() for n in entries):
        raise ValueError("Unexpected shortcut entry")
    if len({n.key for n in entries}) != len(entries):
        raise ValueError("Duplicate shortcut entry keys")
    owned = [n for n in entries if field(n.value, "Exe") == f'"{launcher}"']
    if action == "add":
        if len(owned) == 1:
            # Migrate only the old default label, keeping its appid and all other
            # fields so existing Steam Input mappings and user edits survive.
            if field(owned[0].value, "AppName") == "Better xCloud":
                for item in owned[0].value:
                    if item.kind == 1 and item.key.casefold() == "appname":
                        item.value = "Xbox Cloud Gaming"
                return encode(root)
            return raw
        if len(owned) > 1:
            raise ValueError("Multiple managed shortcuts found; remove duplicates in Steam")
        new_entry = shortcut(launcher)
        if any(field(n.value, "appid") == field(new_entry.value, "appid") for n in entries):
            raise ValueError("Shortcut appid collision; use Steam's manual Add a Game dialog")
        entries.append(new_entry)
    else:
        if not owned:
            return raw
        entries[:] = [n for n in entries if n not in owned]
    for index, entry in enumerate(entries):
        entry.key = str(index)
    result = encode(root)
    if encode(decode(result)) != result:
        raise ValueError("KeyValues roundtrip validation failed")
    return result


def atomic_write(path: Path, content: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def edit_file(path: Path, launcher: Path, action: str, backups: Path):
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError(f"Refusing symlink: {path}")
    if path.exists() and path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("Unexpectedly large shortcuts file")
    original = path.read_bytes() if path.exists() else None
    result = updated(original, launcher, action)
    if result == original:
        print(f"Steam shortcuts already up to date: {path}")
        return
    if steam_running():
        raise ValueError("Fully exit Steam via Steam > Exit, then rerun this command")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    backup = backups / f"{path.parent.parent.name}-{stamp}"
    backup.mkdir(parents=True, mode=0o700)
    if original is not None:
        # Back up exactly the bytes read, before replacing the live file.
        atomic_write(backup / "shortcuts.vdf", original)
    else:
        atomic_write(backup / "NO_PREVIOUS_SHORTCUTS", b"No shortcuts.vdf existed.\n")
    atomic_write(backup / "location.txt", (str(path) + "\n").encode())
    # A second check catches common races. Never write with Steam open.
    current = path.read_bytes() if path.exists() else None
    if steam_running() or current != original:
        raise ValueError("Steam started or shortcuts changed; retry with Steam fully closed")
    atomic_write(path, result)
    print(f"Steam shortcut {action}: {path}\nBackup: {backup}")


def desktop_files(home: Path, launcher: Path):
    # Exec uses the desktop-entry grammar, not shell quoting. Escape % field codes too.
    def quote(value: str) -> str:
        if any(ord(c) < 32 for c in value) or '"' in value:
            raise ValueError("Unsupported control character or quote in home path")
        value = value.replace("%", "%%")
        for char in ("\\", "`", "$", '"'):
            value = value.replace(char, "\\" + char)
        return '"' + value + '"'

    # Keep legacy desktop IDs and runtime paths for seamless installed upgrades.
    for suffix, title, option in [("", "Xbox Cloud Gaming", ""),
                                   ("-setup", "Xbox Cloud Gaming Setup", " --setup")]:
        # Backslashes in the Exec value must also survive the desktop string layer.
        exe = (quote(str(launcher)) + option).replace("\\", "\\\\")
        content = ("[Desktop Entry]\nType=Application\nVersion=1.0\n"
                   f"Name={title}\nExec={exe}\n"
                   "Icon=com.google.Chrome\nTerminal=false\nCategories=Game;\n")
        atomic_write(home / f".local/share/applications/better-xcloud-steamos{suffix}.desktop",
                     content.encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["add", "remove", "desktop"])
    parser.add_argument("--steam-user", help="Numeric Steam userdata directory ID (not SteamID64)")
    args = parser.parse_args()
    os.umask(0o077)
    home = Path.home()
    data = home / ".local/share/better-xcloud-steamos"
    launcher = data / "launch.sh"
    if any(c in str(home) for c in ('"', "\n", "\r")):
        raise ValueError("Unsupported quote or newline in home path")
    if args.action == "desktop":
        desktop_files(home, launcher)
        return
    accounts = steam_accounts(home)
    if args.steam_user:
        if not args.steam_user.isdecimal():
            raise ValueError("Steam userdata ID must be numeric")
        accounts = [p for p in accounts if p.name == args.steam_user]
        if not accounts:
            raise ValueError("Requested Steam userdata ID not found")
    if not accounts:
        if args.action == "remove":
            print("No Steam account directories found; nothing to remove.")
            return
        raise ValueError("Open Steam and sign in once; then exit Steam and rerun install.sh")
    if len(accounts) > 1 and args.action == "add":
        ids = ", ".join(p.name for p in accounts)
        raise ValueError(f"Multiple Steam accounts/installs ({ids}). Use --steam-user ID")
    for account in accounts:
        edit_file(account / "config/shortcuts.vdf", launcher, args.action, data / "backups")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Steam integration: {exc}", file=sys.stderr)
        sys.exit(1)
