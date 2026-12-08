---
name: bootstrap
description: Fill in this Claude Code template for the current repo (CLAUDE.md, rules, permissions, hooks) from what the code actually uses. Run once after copying the template into a project.
disable-model-invocation: true
argument-hint: "[level, e.g. L1+L2 (default) or L3]"
---
Bootstrap the Claude Code OS for this repo at level: $ARGUMENTS (if empty, use L1+L2).
The full playbook is `docs/claude-code-os.md`; follow its Part 3.

**Step 0: Inspect before writing.** Read the repo root, package manifests (`package.json`, `pyproject.toml`, `*.csproj`, `go.mod`, `Cargo.toml`, …), lockfiles, CI configs, README and anything already in `.claude/`. Work out:
- language(s), framework(s), package manager, test runner, linter and formatter, with their **exact commands**;
- directory layout and conventions (naming, where tests live);
- what already exists. **Merge with existing files; never overwrite silently.**

**Step 1: Ask at most 3 questions,** only about what you can't detect (for example the project's one-line purpose, off-limits areas, commit style).

**Step 2: Build the level.**
- L1: replace every `<<placeholder>>` in `CLAUDE.md`, `.claude/rules/*.md`, `docs/architecture.md`. Delete sections and rule files that don't apply.
- L2: add the repo's real build/test/lint commands to `permissions.allow` in `.claude/settings.json`, and its dependency-add command (for example `pnpm add`) to `ask`. Set `FORMATTERS` in `.claude/hooks/format_file.py` and a **fast** `TEST_CMD` in `.claude/hooks/tests_must_pass.py`.
- L3+: adapt `.claude/skills/api-conventions` to this repo's domain (or delete it), fill in the agents' test command.
Never leave a command you haven't verified exists.

**Step 3: Verify.**
- Run the build, test and lint commands you wrote into CLAUDE.md.
- Run `python .claude/hooks/test_hooks.py`; all cases must pass.
- Confirm `CLAUDE.local.md` and `.claude/settings.local.json` are gitignored (`git check-ignore -v`).
- `grep -rn "<<" CLAUDE.md .claude docs` must find no placeholders left in files you kept.
- If `CLAUDE.md` is over 150 lines, move detail into `.claude/rules/` or `docs/`.

**Step 4: Report** every file created or changed, what each is for, and which ladder level comes next. Don't commit unless asked.
