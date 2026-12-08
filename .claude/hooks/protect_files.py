"""PreToolUse(Write|Edit): refuse edits to secrets, keys and protected directories.

Exit 0 = allow. Exit 2 = block; stderr is sent back to Claude.
Note: this stops Claude *writing* these files. It does not stop an existing secret
being committed; pair it with secret scanning on commit and in CI.
"""
import json
import os
import sys

try:
    path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "") or ""
except (json.JSONDecodeError, AttributeError):
    sys.exit(0)

norm = path.replace("\\", "/")
parts = [p for p in norm.split("/") if p]
name = parts[-1] if parts else ""

PROTECTED_DIRS = {".git", ".ssh", "node_modules", "secrets"}
PROTECTED_NAMES = {
    ".env", "credentials.json", "secrets.json", "secrets.yaml", "secrets.yml",
    "id_rsa", "id_ed25519",
}
PROTECTED_EXTS = {".pem", ".key", ".p12", ".pfx"}
ALLOWED_NAMES = {".env.example", ".env.sample", ".env.template"}

reason = None
if name in ALLOWED_NAMES:
    reason = None
elif any(p in PROTECTED_DIRS for p in parts[:-1]):
    reason = "protected directory"
elif name in PROTECTED_NAMES or name.startswith(".env."):
    reason = "secrets file"
elif os.path.splitext(name)[1].lower() in PROTECTED_EXTS:
    reason = "key/certificate file"

if reason:
    print(f"Blocked by protect_files: {path} is a {reason}. Ask the user to edit it manually.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
