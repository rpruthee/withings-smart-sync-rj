"""PreToolUse(Bash): block dangerous shell commands before they run.

Backs up the deny list in settings.json, which matches only the start of a command.
These patterns search the whole command line, so `cd x && rm -rf y` and
`git -C . push --force` are caught too. Still best-effort: use /sandbox for real isolation.

Exit 0 = allow. Exit 2 = block; stderr is sent back to Claude.
"""
import json
import re
import sys

try:
    cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "") or ""
except (json.JSONDecodeError, AttributeError):
    sys.exit(0)

BLOCK = [  # (pattern, reason, case_sensitive)
    (r"\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)\b", "recursive force delete", False),
    (r"\brm\s+(-r\s+-f|-f\s+-r)\b", "recursive force delete", False),
    (r"\bgit\b.*\bpush\b.*(\s--force\b|\s-f\b|\s--force-with-lease\b|\s\+\S)", "force push", False),
    (r"\bgit\b.*\breset\s+--hard\b", "hard reset", False),
    (r"\bgit\b.*\bclean\s+-[a-z]*f", "git clean -f", False),
    (r"\b(cat|type|less|more|head|tail|bat|Get-Content)\b[^|;&]*\.env(?!\.(example|sample|template)\b)(\.|\b)", "reading .env", False),
    (r"\b(curl|wget|iwr|Invoke-WebRequest)\b.*\|\s*(sh|bash|zsh|iex|Invoke-Expression)\b", "pipe-to-shell install", False),
    (r"--no-verify\b", "skipping git hooks", False),
    # Upper-case only, so a commit message mentioning "drop table" isn't blocked.
    (r"\b(DROP|TRUNCATE)\s+(TABLE|DATABASE|SCHEMA)\b", "destructive SQL", True),
]

for pattern, why, case_sensitive in BLOCK:
    if re.search(pattern, cmd, 0 if case_sensitive else re.IGNORECASE):
        print(f"Blocked by guard_bash: {why}. Ask the user to run it manually if intended.", file=sys.stderr)
        sys.exit(2)
sys.exit(0)
