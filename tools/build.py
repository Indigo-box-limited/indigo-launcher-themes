#!/usr/bin/env python3
"""Build theme ZIPs and index.json for Indigo Launcher.

For every folder themes/<id>/ that has src/theme.json and info.json:
  - converts "#AARRGGBB" color strings in theme.json to the signed 32-bit
    integers the launcher reads (and fails on any other text that starts with
    "#", such as "#RRGGBB"),
  - packs theme.json (and src/assets/*, src/system_wallpaper.png if present)
    into themes/<id>/<id>.zip with fixed timestamps, so the same source
    always gives the same bytes,
  - writes index.json at the repository root with the size and SHA-256 of
    every ZIP.

Usage: python3 tools/build.py            (build)
       python3 tools/build.py --check    (fail if the built files are stale)
"""
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = ROOT / "themes"
INDEX = ROOT / "index.json"
COLOR = re.compile(r"#[0-9A-Fa-f]{8}")
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


def to_signed(value: str) -> int:
    n = int(value[1:], 16)
    return n - (1 << 32) if n >= (1 << 31) else n


def convert(node, theme_id: str, path: str = ""):
    """node with its colors as integers. Text that starts with "#" but is not a color fails: the
    launcher would silently ignore it. path is the place of node in theme.json, for the message."""
    if isinstance(node, dict):
        return {k: convert(v, theme_id, f"{path}.{k}" if path else k) for k, v in node.items()}
    if isinstance(node, list):
        return [convert(v, theme_id, f"{path}[{i}]") for i, v in enumerate(node)]
    if isinstance(node, str) and node.startswith("#"):
        if not COLOR.fullmatch(node):
            raise SystemExit(f"{theme_id}: {path}: bad color {node!r} (write it as #AARRGGBB)")
        return to_signed(node)
    return node


def add(zf: zipfile.ZipFile, name: str, data: bytes) -> None:
    info = zipfile.ZipInfo(name, FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def build_zip(src: Path) -> bytes:
    theme = convert(json.loads((src / "theme.json").read_text(encoding="utf-8")), src.parent.name)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        add(zf, "theme.json", json.dumps(theme, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        wallpaper = src / "system_wallpaper.png"
        if wallpaper.is_file():
            add(zf, "system_wallpaper.png", wallpaper.read_bytes())
        assets = src / "assets"
        if assets.is_dir():
            for f in sorted(assets.iterdir()):
                if f.is_file():
                    add(zf, f"assets/{f.name}", f.read_bytes())
    return buf.getvalue()


def main() -> int:
    check = "--check" in sys.argv[1:]
    entries = []
    outputs = {}
    for folder in sorted(p for p in THEMES.iterdir() if p.is_dir()):
        theme_id = folder.name
        if not ID.match(theme_id):
            raise SystemExit(f"bad theme id: {theme_id}")
        info = json.loads((folder / "info.json").read_text(encoding="utf-8"))
        data = build_zip(folder / "src")
        zip_path = folder / f"{theme_id}.zip"
        outputs[zip_path] = data
        entry = {
            "id": theme_id,
            "name": info["name"],
            "description": info.get("description", {}),
            "author": info.get("author", ""),
            "version": int(info["version"]),
            "default": bool(info.get("default", False)),
            "zip": zip_path.relative_to(ROOT).as_posix(),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        preview = folder / "preview.png"
        if preview.is_file():
            entry["preview"] = preview.relative_to(ROOT).as_posix()
        entries.append(entry)
    index = json.dumps({"format": 1, "themes": entries}, ensure_ascii=False, indent=2) + "\n"
    outputs[INDEX] = index.encode("utf-8")

    stale = [p for p, data in outputs.items() if not p.is_file() or p.read_bytes() != data]
    if check:
        for p in stale:
            print(f"stale: {p.relative_to(ROOT)}")
        return 1 if stale else 0
    for p in stale:
        p.write_bytes(outputs[p])
        print(f"wrote {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
