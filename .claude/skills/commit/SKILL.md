---
name: commit
description: Create a Conventional Commit from staged changes. Use when the user says "commit", "/commit", or "write a commit message".
disable-model-invocation: true
allowed-tools: Bash(git status:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*), Bash(git log:*)
argument-hint: "[extra notes]"
---
# Commit

Context: !`git status --short` and !`git diff --cached --stat`

1. If nothing is staged, show `git status` and ask what to stage. Never `git add -A` blindly.
2. Read the staged diff. Group by intent; if there are unrelated changes, propose separate commits.
3. Write `type(scope): summary` (≤ 72 chars, imperative). Body: why, not what.
4. Show the message, then commit. Never push. Never use `--no-verify`.

Extra notes from the user: $ARGUMENTS
