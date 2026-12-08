# Claude Code OS: repo template

A drop-in Claude Code setup for any Git repo.

> **Source.** The concepts in this template are taken from the book ***The Claude Code Operating Model: Build scalable AI coding systems with Skills, MCP, Hooks, agent orchestration, and SDK patterns*** by **Jia Huang** (Packt, August 2026). The templates, scripts and wording in this repo are my own implementation of those ideas; they are not copied from the book, and this repo isn't affiliated with the author or publisher.

**Agent = Model + Harness.** The model is fixed; this repo is the harness: what Claude *knows*, what it *can do*, what it is *never allowed* to do, and *where* it runs.

## Quick start

1. Copy everything except this README into your project (or click **Use this template** on GitHub).
2. Install **Python 3** and make sure `python` is on your PATH. The hooks need it, and the two security hooks **fail closed**: without Python, Claude can't run shell commands or edit files in the repo. Check with `python .claude/hooks/test_hooks.py`.
3. In the project, start Claude Code and run:
   ```
   /bootstrap L1+L2
   ```
   Claude inspects the repo, asks at most 3 questions, fills in every `<<placeholder>>`, and verifies the commands and hooks.
4. Optional: `cp CLAUDE.local.md.example CLAUDE.local.md` for private notes, and `cp .mcp.json.example .mcp.json` when you reach L5.

## What's inside

| Level | Goal | Files |
|---|---|---|
| **L1 Memory** | Claude stops guessing your stack | `CLAUDE.md`, `.claude/rules/`, `.gitignore`, `docs/architecture.md` |
| **L2 Guardrails** | Mistakes are blocked, not just discouraged | `.claude/settings.json`, `.claude/hooks/` |
| **L3 Know-how** | Repeated workflows become one word | `.claude/skills/` (`/commit`, `/plan-feature`, `/bootstrap`, `debug-triage`, `api-conventions`) |
| **L4 Delegation** | Big tasks don't flood the context | `.claude/agents/` (`code-reviewer`, `test-runner`) |
| **L5 Integration** | Claude sees the live data it needs | `.mcp.json.example` |
| **L6 Automation** | Reviews happen without you | `.github/workflows/claude-review.yml` |

For a personal project, **L1 + L2 + `/commit`** gives about 80% of the value. Climb a level when the pain shows up, and don't automate before the guardrails exist.

```text
.
├── CLAUDE.md                     # L1  WHY/WHAT/HOW, <150 lines
├── CLAUDE.local.md.example       # L1  private notes template (real file is gitignored)
├── .mcp.json.example             # L5  vetted MCP servers (rename to enable)
├── docs/
│   ├── claude-code-os.md         # the full playbook: rationale, templates, habits
│   ├── harness-architecture.md   # runtime architecture, agents, hooks, security (diagrams)
│   └── architecture.md           # referenced from CLAUDE.md, not inlined
├── plans/                        # output of /plan-feature
├── .claude/
│   ├── settings.json             # L2  permissions + hook wiring (committed)
│   ├── rules/                    # L1  path-scoped rules (testing.md, api.md)
│   ├── hooks/                    # L2  deterministic gates
│   │   ├── guard_bash.py         #     blocks rm -rf, force-push, reading .env, curl|sh, ...
│   │   ├── protect_files.py      #     blocks edits to .env, keys, .git/, secrets/
│   │   ├── format_file.py        #     formats every edited file (skips missing formatters)
│   │   ├── audit_log.py          #     logs every tool call to .claude/logs/audit.jsonl
│   │   ├── tests_must_pass.py    #     Stop gate: no "done" while tests fail (off until configured)
│   │   └── test_hooks.py         #     self-test: python .claude/hooks/test_hooks.py
│   ├── skills/                   # L3  know-how and explicit rituals
│   └── agents/                   # L4  isolated workers
└── .github/workflows/
    └── claude-review.yml         # L6  headless PR review with turn + spend caps
```

## The eight rules

1. **Context is a budget.** Anything that loads every session must earn its place.
2. **Route, don't store.** `CLAUDE.md` and `SKILL.md` point to knowledge instead of copying it in.
3. **Should → must.** If breaking a rule causes real damage, it becomes a hook or a deny rule, not a sentence.
4. **Verification is the biggest lever.** Give Claude a check (test, build, expected output) and ask it to run it.
5. **Isolate noise.** Searches, test runs and logs go to sub-agents that return a summary.
6. **One job per component.** Descriptions say exactly when to use it and when not to.
7. **Least privilege.** Explicit allows, explicit denies on secrets, read-only agents get read-only tools.
8. **Grow in levels.** Climb the ladder one level at a time.

## Daily rhythm

Explore → `/plan-feature` (or plan mode, Shift+Tab) → implement (hooks guard + format) → `test-runner` → `code-reviewer` → `/commit`.
When Claude gets the same thing wrong twice, put the fix where it belongs: **a fact** goes in `CLAUDE.md` or a rule, **a workflow** becomes a skill, and **a must-never** becomes a hook.

See [`docs/harness-architecture.md`](docs/harness-architecture.md) (§5 explains who runs hooks and what each one is for) for how every component works at runtime (32 diagrams: context loading, tool-call pipeline, each hook, skill and agent, CI, security model), and [`docs/claude-code-os.md`](docs/claude-code-os.md) for the full rationale, troubleshooting order and built-in practices (`/sandbox`, worktrees, `/rewind`, `/compact`).

## Caveats

- Permission deny rules for Bash match only the **start** of a command; `guard_bash.py` checks the whole line, but no pattern list is a wall. Use `/sandbox` for real isolation.
- `protect_files.py` stops Claude *writing* secrets; it doesn't stop an existing secret being committed. Add secret scanning on commit and in CI.
- Treat PR text, issue text and MCP results as untrusted input. Never run CI with `--dangerously-skip-permissions`.
