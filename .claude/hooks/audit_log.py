"""PostToolUse(*): append every tool call to .claude/logs/audit.jsonl (gitignored).

Useful when you need to see what Claude actually did.
"""
import datetime
import json
import os
import sys

try:
    e = json.load(sys.stdin)
except json.JSONDecodeError:
    sys.exit(0)

logs = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR", "."), ".claude", "logs")
os.makedirs(logs, exist_ok=True)
with open(os.path.join(logs, "audit.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps({
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "session": e.get("session_id"),
        "tool": e.get("tool_name"),
        "input": str(e.get("tool_input"))[:500],
    }) + "\n")
sys.exit(0)
