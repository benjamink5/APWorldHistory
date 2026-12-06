#!/usr/bin/env bash
# PreToolUse hook (matcher "Read") for mcq-blind-reviewer.
# The blind review only means something if the reviewer never sees the key (brief 4, section 4).
# It blocks reading any answer key or explanation file, and the MCQ generator data, which
# holds the keys:
#   *Answers*, *AnswerKey*, *Explanations* (Unit 1-2 "_MCQ_Answers_", Unit 4 "_Explanations",
#   Unit 5 "_AnswerKey"), and anything under tools/mcq/.
# Unit 4's "AP_WH_Unit4_MCQ_Explanations.md" is the KR explanations file, so it is caught by
# *Explanations*. Fails closed.
root="${CLAUDE_PROJECT_DIR:-$PWD}"
python3 -I -c '
import json, os, re, sys
root = os.path.realpath(sys.argv[1])
try:
    path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
except Exception:
    path = ""
if not path:
    sys.exit("Blocked: could not read file_path from hook input")
target = os.path.realpath(os.path.join(root, path))
name = os.path.basename(target)
if re.search(r"answer|explanation", name, re.I):
    sys.exit(f"Blocked: blind review may not read answer or explanation files ({name})")
mcq = os.path.join(root, "tools", "mcq")
if target == mcq or target.startswith(mcq + os.sep):
    sys.exit("Blocked: blind review may not read tools/mcq/ (it holds the answer keys)")
sys.exit(0)
' "$root" || exit 2
