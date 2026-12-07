#!/usr/bin/env python3
"""Build the Senrelay MCP Bundle (.mcpb) from packaging/mcpb.

The bundle is a small Node stdio bridge to the Senrelay app's local HTTP MCP
endpoint. Its version follows app/frontend/package.json. The zip is
deterministic (sorted entries, fixed timestamps) so its SHA-256 can be pinned
in server.json for the Official MCP Registry.

Usage: python3 scripts/build_mcpb.py [--output DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "packaging" / "mcpb"
FILES = ("icon.png", "server/index.js")
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
BUNDLE_NAME = "senrelay-contextcore-mcp.mcpb"


def release_version() -> str:
    return json.loads((ROOT / "app/frontend/package.json").read_text())["version"]


def render(version: str) -> dict[str, bytes]:
    manifest = (SOURCE / "manifest.template.json").read_text().replace("@VERSION@", version)
    json.loads(manifest)  # fail early on a broken template
    package = {"name": "senrelay-contextcore-mcpb", "version": version, "type": "module", "license": "MIT"}
    entries = {
        "manifest.json": manifest.encode(),
        "package.json": (json.dumps(package, indent=2) + "\n").encode(),
    }
    for name in FILES:
        entries[name] = (SOURCE / name).read_bytes()
    return entries


def build(output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    target = output / BUNDLE_NAME
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name, data in sorted(render(release_version()).items()):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if name.endswith(".js") else 0o644) << 16
            bundle.writestr(info, data)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "mcpb")
    target = build(parser.parse_args().output.resolve())
    print(f"{target}\nversion {release_version()}\nsha256 {hashlib.sha256(target.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
