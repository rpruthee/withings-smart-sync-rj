"""Stop: don't let Claude say "done" while tests fail.

TEMPLATE: set TEST_CMD to a FAST test command (a unit subset, not the whole suite).
Empty = disabled, so a fresh copy of the template never blocks.
The CLAUDE_STOP_TEST_CMD environment variable overrides it (handy in settings.local.json "env").
Checks stop_hook_active so it sends Claude back at most once per stop and can't loop.

Exit 0 = allow stop. Exit 2 = keep working; stderr is sent back to Claude.
"""
import json
import os
import subprocess
import sys

TEST_CMD = ""  # e.g. "pnpm test:unit --silent" or "pytest -q -x tests/unit"

try:
    e = json.load(sys.stdin)
except json.JSONDecodeError:
    e = {}

cmd = os.environ.get("CLAUDE_STOP_TEST_CMD", TEST_CMD).strip()
if not cmd or e.get("stop_hook_active"):
    sys.exit(0)

r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                   cwd=os.environ.get("CLAUDE_PROJECT_DIR") or None)
if r.returncode != 0:
    print("Tests are failing. Fix them before finishing:\n" + (r.stdout + r.stderr)[-3000:], file=sys.stderr)
    sys.exit(2)
sys.exit(0)
