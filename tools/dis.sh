#!/bin/sh
exec "$(dirname "$0")/../.venv/bin/python" -X utf8 "$HOME/.claude/skills/translate-retro-game/scripts/disasm.py" "$@"
