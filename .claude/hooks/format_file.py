"""PostToolUse(Write|Edit): format the file Claude just edited.

Formatting stays consistent without relying on Claude to remember.
A formatter that isn't installed is skipped silently, so the template works on any stack.
TEMPLATE: adjust FORMATTERS to this repo's tools.
"""
import json
import os
import shutil
import subprocess
import sys

try:
    path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "") or ""
except (json.JSONDecodeError, AttributeError):
    sys.exit(0)

FORMATTERS = {
    (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".json", ".css", ".scss", ".html", ".yml", ".yaml"): ["npx", "--no-install", "prettier", "--write"],
    (".py",): ["ruff", "format"],
    (".go",): ["gofmt", "-w"],
    (".rs",): ["rustfmt"],
    (".cs",): ["dotnet", "format", "whitespace", "--include"],
}

if not path or not os.path.exists(path):
    sys.exit(0)

for exts, cmd in FORMATTERS.items():
    if path.lower().endswith(exts):
        if shutil.which(cmd[0]):
            subprocess.run(cmd + [path], capture_output=True, shell=(os.name == "nt"))
        break
sys.exit(0)
