# -*- coding: utf-8 -*-
"""Version bump utility — keeps the three plugin version fields in sync.

Locations synced (single source of truth: .claude-plugin/plugin.json):
  1. .claude-plugin/plugin.json          "version"
  2. .claude-plugin/marketplace.json     "version" (root)
  3. .claude-plugin/marketplace.json     plugins[0]["version"]

Usage:
  python -X utf8 scripts/bump_version.py patch|minor|major   # bump + sync
  python -X utf8 scripts/bump_version.py --check             # CI drift check
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_JSON = ROOT / ".claude-plugin" / "plugin.json"
MARKETPLACE_JSON = ROOT / ".claude-plugin" / "marketplace.json"

_SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _bump(version: str, part: str) -> str:
    m = _SEMVER_RE.match(version)
    if not m:
        raise ValueError(f"not a semver version: {version!r}")
    major, minor, patch = (int(g) for g in m.groups())
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def _versions() -> dict[str, str]:
    plugin = _load(PLUGIN_JSON)
    market = _load(MARKETPLACE_JSON)
    return {
        "plugin.json": plugin.get("version", ""),
        "marketplace.json:root": market.get("version", ""),
        "marketplace.json:plugins[0]": (market.get("plugins") or [{}])[0].get("version", ""),
    }


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("part", nargs="?", choices=("patch", "minor", "major"))
    ap.add_argument("--check", action="store_true", help="verify all version fields match (CI)")
    args = ap.parse_args()

    versions = _versions()
    if args.check:
        unique = set(versions.values())
        if len(unique) != 1 or "" in unique:
            print("version drift detected:")
            for loc, v in versions.items():
                print(f"  {loc}: {v or '(missing)'}")
            return 1
        print(f"versions in sync: {unique.pop()}")
        return 0

    if not args.part:
        ap.error("specify patch|minor|major, or --check")

    current = versions["plugin.json"]
    new = _bump(current, args.part)

    plugin = _load(PLUGIN_JSON)
    plugin["version"] = new
    _save(PLUGIN_JSON, plugin)

    market = _load(MARKETPLACE_JSON)
    market["version"] = new
    if market.get("plugins"):
        market["plugins"][0]["version"] = new
    _save(MARKETPLACE_JSON, market)

    print(f"{current} -> {new} (3 fields synced)")
    print("Next — commit, then tag to trigger the release workflow:")
    print(f"  git commit -am \"release: v{new}\"")
    print(f"  git tag v{new} && git push origin HEAD --tags")
    print("The Release workflow will publish a GitHub Release with notes")
    print("auto-generated from the merged PRs (see .github/release.yml).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
