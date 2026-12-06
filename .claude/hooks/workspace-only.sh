#!/usr/bin/env bash
# PreToolUse hook (matcher "Write|Edit") for read-only reviewers: fact-checker, mcq-blind-reviewer.
# It allows writes only under _workspace/, so a reviewer can save its report but can't edit the
# materials. A hook, because a sentence saying "don't edit the notes" is not a guardrail.
# Paths are resolved with realpath, so `_workspace/../Unit1/x.md` and symlinks out of _workspace/
# are blocked. Fails closed: if the input can't be read, the write is blocked.
root="${CLAUDE_PROJECT_DIR:-$PWD}"
python3 -I -c '
import json, os, sys
root = os.path.realpath(sys.argv[1])
try:
    path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
except Exception:
    path = ""
if not path:
    sys.exit("Blocked: could not read file_path from hook input")
target = os.path.realpath(os.path.join(root, path))
allowed = os.path.join(root, "_workspace")
if target == allowed or target.startswith(allowed + os.sep):
    sys.exit(0)
sys.exit(f"Blocked: reviewers may only write under _workspace/ (got: {path})")
' "$root" || exit 2
