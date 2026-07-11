# -*- coding: utf-8 -*-
"""SessionStart hook — one-line Design Hub status.

Prints a short status line when the current working directory looks like a
Design Hub (has DESIGN/design-tokens.json). Never fails: any error exits 0
silently so a broken hook can never block a session.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass
    try:
        hub = Path.cwd()
        tokens = hub / "DESIGN" / "design-tokens.json"
        if not tokens.exists():
            return 0  # not a Design Hub — stay silent
        css = hub / "DESIGN" / "tokens.css"
        meta = {}
        try:
            meta = json.loads(tokens.read_text(encoding="utf-8")).get("$meta", {})
        except Exception:
            pass
        name = meta.get("name", hub.name)
        version = meta.get("version", "?")
        stale = ""
        if not css.exists():
            stale = " — tokens.css missing: run /ds-gen"
        elif css.stat().st_mtime < tokens.stat().st_mtime:
            stale = " — tokens.css older than the SSoT: run /ds-gen --check"
        print(f"[lime-design] Design Hub: {name} v{version}{stale}")
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
