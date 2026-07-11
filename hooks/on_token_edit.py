# -*- coding: utf-8 -*-
"""PostToolUse hook — nudge after token SSoT edits.

Reads the PostToolUse payload from stdin; if the edited file is a token SSoT
(*.tokens.json or design-tokens.json), prints a reminder to regenerate and
re-gate. Advisory only — never blocks, never fails (always exit 0).
"""
from __future__ import annotations

import json
import sys


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass
    try:
        payload = json.load(sys.stdin)
        file_path = str(
            (payload.get("tool_input") or {}).get("file_path", "")
        ).replace("\\", "/")
        name = file_path.rsplit("/", 1)[-1]
        if name == "design-tokens.json" or name.endswith(".tokens.json"):
            print(
                "[lime-design] Token SSoT edited — tokens.css is now stale. "
                "Run /ds-gen to rebuild and /ds-gate to re-audit before publishing."
            )
        elif name == "tokens.css":
            print(
                "[lime-design] tokens.css is a generated artifact — hand edits "
                "will be overwritten and fail /ds-gen --check. Edit "
                "DESIGN/design-tokens.json instead."
            )
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
