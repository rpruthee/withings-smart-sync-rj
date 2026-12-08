
# My Claude Code OS — Repo Playbook

> [!abstract] What this is
> A **drop-in operating system** for any personal Git repo, distilled from *The Claude Code Operating Model*. It does two jobs:
> 1. **As a reference:** a one-page guide to how I set up and run Claude Code, and why.
> 2. **As instructions:** this repo already contains the files from Part 4 as templates. Run `/bootstrap` in Claude Code, or say:
>    `Read docs/claude-code-os.md and bootstrap the Claude Code OS for this repo at L1 + L2.`
>
> Claude then follows **Part 3: Bootstrap Instructions** and fills in the Part 4 templates already in this repo.
>
> For how the pieces behave at runtime (load order, hook pipeline, agent contracts, security model), see [`harness-architecture.md`](harness-architecture.md).

---

## Part 1 — The Model in One Picture

**Agent = Model + Harness.** The model is fixed. The harness is mine to engineer: what Claude *knows*, what it *can do*, what it is *never allowed* to do, and *where* it runs.

```mermaid
flowchart TB
    subgraph REPO["My Git repo"]
        direction TB
        subgraph CTX["1 · Context (what Claude knows)"]
            CM["CLAUDE.md<br/>WHY · WHAT · HOW"]:::ctx
            RU[".claude/rules/*.md<br/>path-scoped rules"]:::ctx
            SK[".claude/skills/*<br/>on-demand know-how"]:::ctx
        end
        subgraph CAP["2 · Capability (who does the work)"]
            AG[".claude/agents/*<br/>sub-agents"]:::cap
            MC[".mcp.json<br/>external tools"]:::cap
        end
        subgraph GOV["3 · Governance (what is allowed)"]
            ST[".claude/settings.json<br/>permissions"]:::gov
            HK[".claude/hooks/*<br/>deterministic gates"]:::gov
        end
        subgraph EXE["4 · Execution (where it runs)"]
            CI[".github/workflows<br/>headless review"]:::exe
        end
    end
    LOC["CLAUDE.local.md<br/>.claude/settings.local.json<br/>(gitignored, mine only)"]:::loc
    CTX --> CAP --> GOV --> EXE
    LOC -.-> CTX
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

### The eight rules I live by

1. **Context is a budget.** Anything that loads every session must earn its place. Anthropic's guidance is to keep each `CLAUDE.md` under 200 lines; I hold myself to about 150. Detail goes into rules, skills and referenced docs that load only when needed.
2. **Route, don't store.** `CLAUDE.md` and `SKILL.md` *point to* knowledge (`see docs/architecture.md`) instead of copying it in.
3. **Should → must.** If breaking a rule causes real damage (secrets, destructive commands, broken tests), it becomes a **hook** or a **deny permission**, not a sentence in `CLAUDE.md`. Don't shout in `CLAUDE.md` either: Anthropic warns that IMPORTANT and ALL CAPS make Claude over-apply a rule. A rule that can't bend belongs in a hook.
4. **Verification is the biggest lever.** Give Claude a way to check its own work (a test, a build, an expected output, a screenshot) and ask it to run the check. Anthropic calls this the single highest-leverage habit.
5. **Isolate noise.** Searches, test runs and log reading go to **sub-agents**, which return a summary. The main thread stays focused.
6. **One job per component.** Each skill, agent and hook does one thing. Their descriptions say exactly when to use them and when not to.
7. **Least privilege.** Grant tools explicitly, deny secrets explicitly, and give read-only agents read-only tools. Treat permission rules as best-effort and hooks as the backstop (see 4.4).
8. **Grow in levels.** Don't automate before the guardrails exist. Climb the maturity ladder one level at a time.

---

## Part 2 — The Maturity Ladder for a Personal Repo

```mermaid
flowchart LR
    L1["L1 · Memory<br/>CLAUDE.md + rules<br/>+ gitignore"]:::l1 --> L2["L2 · Guardrails<br/>permissions + hooks"]:::l2
    L2 --> L3["L3 · Know-how<br/>skills + commands"]:::l3
    L3 --> L4["L4 · Delegation<br/>sub-agents"]:::l4
    L4 --> L5["L5 · Integration<br/>MCP servers"]:::l5
    L5 --> L6["L6 · Automation<br/>headless CI review"]:::l6
    classDef l1 fill:#e0f2fe,stroke:#0284c7
    classDef l2 fill:#fee2e2,stroke:#dc2626
    classDef l3 fill:#ede9fe,stroke:#7c3aed
    classDef l4 fill:#fae8ff,stroke:#a21caf
    classDef l5 fill:#fef3c7,stroke:#d97706
    classDef l6 fill:#dcfce7,stroke:#16a34a
```

| Level | Goal | Files | Done when |
|---|---|---|---|
| **L1 Memory** | Claude stops guessing my stack | `CLAUDE.md`, `.claude/rules/`, `.gitignore` entries | A fresh session uses the right tooling without being told |
| **L2 Guardrails** | Mistakes are blocked, not just discouraged | `.claude/settings.json`, `.claude/hooks/` | `rm -rf`, reading `.env`, and force-push are blocked; edits are auto-formatted |
| **L3 Know-how** | Repeated workflows become one word | `.claude/skills/` | `/commit` and `/plan-feature` work, and the skills trigger at the right moments |
| **L4 Delegation** | Big tasks don't flood the context | `.claude/agents/` | Review and test runs happen in sub-agents and come back as summaries |
| **L5 Integration** | Claude sees live data it needs | `.mcp.json` | Only vetted servers, only the tools I need |
| **L6 Automation** | Reviews happen without me | `.github/workflows/claude-review.yml` | PRs get an automatic review with turn and spend caps |

> [!tip] For a personal project, **L1 + L2 + `/commit` from L3** gives about 80% of the value. Add the rest when the pain shows up.

---

## Part 3 — Bootstrap Instructions (for Claude Code)

> [!important] Claude, when you are given this file in a repo, follow these steps.

**Step 0 — Inspect before writing.** If the repo has no `CLAUDE.md` yet, start from what `/init` would generate, then prune it to the template in 4.1. Read the repo root, the package manifests (`package.json`, `pyproject.toml`, `*.csproj`, `go.mod`, `Cargo.toml`, …), the lockfiles, the CI configs, the README, and any existing `CLAUDE.md` or `.claude/`. Work out:
- the language(s), framework(s), package manager, test runner, linter and formatter, with their **exact commands**;
- the directory layout and its conventions (naming, where tests live);
- anything that already exists. **Merge with existing files; never overwrite them silently.**

**Step 1 — Ask at most 3 questions,** and only about things you can't detect. Good examples: the project's purpose in one line, off-limits areas, and preferred commit style.

**Step 2 — Build the requested level** (default **L1 + L2**) using the Part 4 templates. Replace every `<<placeholder>>` with real values from Step 0. Delete template sections that don't apply. Never leave a command you haven't verified exists.

**Step 3 — Verify:**
- Run the build, test and lint commands you wrote into `CLAUDE.md` to prove they work.
- Pipe a sample JSON payload into each hook script to prove it exits 0 for an allowed action and 2 for a blocked one.
- Confirm `CLAUDE.local.md` and `.claude/settings.local.json` are gitignored.
- Count the lines in `CLAUDE.md`. If it's over 150, move detail into `.claude/rules/` or `docs/`.

**Step 4 — Report.** List every file you created or changed, what each one is for, and which ladder level comes next. Don't commit unless I ask you to.

```mermaid
sequenceDiagram
    autonumber
    participant Me
    participant CC as Claude Code
    participant Repo
    Me->>CC: "Read claude-code-os.md, bootstrap L1+L2"
    CC->>Repo: Inspect manifests, layout, existing config
    CC->>Me: Up to 3 questions it can't answer itself
    Me-->>CC: Answers
    CC->>Repo: Write CLAUDE.md, rules, settings, hooks
    CC->>Repo: Run build/test/lint and hook self-tests
    CC->>Me: File list + what each does + next level
```

---

## Part 4 — Templates

### 4.1 `CLAUDE.md` (L1) — the onboarding manual

Answer **WHY, WHAT and HOW**. Quantify, give examples, state boundaries. Keep it under 150 lines (Anthropic's ceiling is 200). For each line, ask: would Claude make a mistake without it? If not, cut it.

Two ways to keep it short without losing anything:
- **Import instead of inlining.** A line like `See @docs/architecture.md` pulls that file in. Use this for docs Claude needs every session; plain pointers ("read `docs/x.md` when …") are better for docs it needs only sometimes, since imports load every time.
- **Put personal preferences in `~/.claude/CLAUDE.md`**, which applies to all your projects, and machine-specific notes in `CLAUDE.local.md`. The project file holds only what's true for this repo.

```markdown
# <<Project name>>

## Why
<<One or two sentences: what this project does and who it is for.>>
Priorities, in order: correctness > readability > performance.

## Stack (do not substitute)
- Language: <<e.g. TypeScript 5, strict mode>>
- Framework: <<e.g. Fastify 4 — NOT Express>>
- Package manager: <<e.g. pnpm — NEVER npm or yarn>>
- Tests: <<e.g. Vitest>>  ·  Lint/format: <<e.g. ESLint + Prettier>>

## Commands
- Install: `<<pnpm install>>`
- Build: `<<pnpm build>>`
- Test all: `<<pnpm test>>`  ·  Single test: `<<pnpm test -- path/to/file>>`
- Lint: `<<pnpm lint>>`  ·  Format: `<<pnpm format>>`

## Layout
- `<<src/>>` — <<app code>>
- `<<tests/>>` — <<tests mirror src/ structure>>
- `docs/` — deeper docs; read on demand (see Pointers)

## Conventions
- <<Functions under ~40 lines; one exported concept per file.>>
- <<Errors: never swallow; use the Result helper in src/lib/result.ts.>>
- Commit messages: Conventional Commits (`feat(scope): summary`).

## Workflow
1. For any change touching more than 2 files, propose a short plan first and wait for OK.
2. Write or update tests with every behavior change.
3. Verify before saying a task is done: run test + lint (and, for UI, check the page). Report real output.

## Boundaries
- Never read or print `.env*`, secrets, or credentials.
- Never edit generated files: <<dist/, *.gen.ts, migrations already applied>>.
- Ask before adding a dependency.

## Pointers (read only when relevant)
- Architecture: `docs/architecture.md`
- Domain glossary: `docs/glossary.md`
- Path-specific rules live in `.claude/rules/`.
```

### 4.2 `.claude/rules/*.md` (L1) — conditional rules

A rule loads only when Claude touches files that match its `paths` (globs, relative to the project root). A rule file **without** `paths` loads every session, like `CLAUDE.md`. Create one file per topic.

```markdown
---
paths:
  - "<<tests/**>>"
---
# Testing rules
- One behavior per test; name tests "does X when Y".
- No network or real clock in unit tests; use the fakes in <<tests/fakes/>>.
- Prefer table-driven cases over copy-pasted tests.
```

Good candidates for separate rule files: `testing.md`, `api.md` (routes and handlers), `db.md` (migrations and queries), `frontend.md` (components and styles).

### 4.3 `.gitignore` additions (L1)

```gitignore
# Claude Code — personal, never commit
CLAUDE.local.md
.claude/settings.local.json
.claude/logs/
```

`CLAUDE.local.md` is for private notes: local ports, test accounts, debugging tips. Never put real secrets there either.

### 4.4 `.claude/settings.json` (L2) — permissions and hooks

```json
{
  "permissions": {
    "allow": [
      "Bash(<<pnpm>> test:*)",
      "Bash(<<pnpm>> lint:*)",
      "Bash(<<pnpm>> build:*)",
      "Bash(git status:*)",
      "Bash(git diff:*)",
      "Bash(git log:*)",
      "Bash(git add:*)",
      "Bash(git commit:*)"
    ],
    "ask": [
      "Bash(git push:*)",
      "Bash(<<pnpm>> add:*)"
    ],
    "deny": [
      "Read(./.env)",
      "Read(./.env.*)",
      "Read(./**/*.pem)",
      "Read(./**/*.key)",
      "Read(./secrets/**)",
      "Bash(git push --force:*)",
      "Bash(git push -f:*)",
      "Bash(rm -rf:*)"
    ]
  },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/guard_bash.py\"", "timeout": 10 }]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [{ "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/format_file.py\"", "timeout": 60 }]
      },
      {
        "matcher": "*",
        "hooks": [{ "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/audit_log.py\"", "timeout": 5 }]
      }
    ],
    "Stop": [
      {
        "hooks": [{ "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/tests_must_pass.py\"", "timeout": 300 }]
      }
    ]
  }
}
```

How the rules are evaluated: **deny beats ask, and ask beats allow.** Use `settings.local.json` for personal overrides that you don't commit. `Bash(git push:*)` and `Bash(git push *)` mean the same thing.

Three details that matter:
- **Hook paths use `$CLAUDE_PROJECT_DIR`.** A relative path like `python .claude/hooks/x.py` breaks as soon as Claude `cd`s into a subfolder.
- **Bash deny rules match the start of a command, so they can be sidestepped.** `Bash(git push --force:*)` doesn't catch `git -C . push --force`, and a `curl` deny doesn't catch `sh -c 'curl …'`. That's why the guard hook in 4.5 checks the whole command line. Treat Bash deny rules as a first filter, not a wall. `Read(...)` denies are stronger: they also stop Claude reading the file through shell commands like `cat`.
- **For real network control, use the sandbox** (`/sandbox`). It confines Bash to the project and an allowlist of domains, which a deny list can't do. It's the better tool for "no unexpected downloads" than denying `curl` and `wget`.

```mermaid
flowchart LR
    T["Tool call"]:::n --> H{"PreToolUse hook<br/>exit 2?"}:::q
    H -->|yes| X["Blocked"]:::bad
    H -->|no| D{"Matches deny?"}:::q
    D -->|yes| X
    D -->|no| A{"Matches ask?"}:::q
    A -->|yes| P["Prompt me"]:::warn
    A -->|no| L{"Matches allow?"}:::q
    L -->|yes| E["Execute"]:::ok
    L -->|no| P
    P -->|approved| E
    classDef n fill:#f8fafc,stroke:#0f172a
    classDef q fill:#e0f2fe,stroke:#0284c7
    classDef ok fill:#dcfce7,stroke:#16a34a
    classDef warn fill:#fef3c7,stroke:#d97706
    classDef bad fill:#fee2e2,stroke:#dc2626
```

### 4.5 Hook scripts (L2) — `.claude/hooks/`

> [!note] The scripts in this repo's `.claude/hooks/` are slightly hardened versions of the ones below: they tolerate bad JSON, skip formatters that aren't installed, keep the Stop gate off until `TEST_CMD` is set, and add `protect_files.py` (blocks edits to `.env`, keys, `.git/` and `secrets/`). `test_hooks.py` checks them all.

Hooks receive the event as JSON on stdin. **Exit 0** allows the action. **Exit 2** from a `PreToolUse` or `Stop` hook blocks it and sends stderr back to Claude so it can correct course. A `PostToolUse` hook runs after the tool already ran, so exit 2 there can't undo anything; it only shows stderr to Claude. Keep each script small and fast.

The scripts use Python. On Windows machines without Python on the PATH, install Python 3 (python.org or `winget install Python.Python.3.13`) or port the scripts to Node. Run `python .claude/hooks/test_hooks.py` after any change to a hook.

**`guard_bash.py`** blocks dangerous shell commands before they run. It backs up the deny list, which can be bypassed by rephrasing a command. Its patterns look anywhere in the command line, so `cd x && rm -rf y` and `git -C . push --force` are caught too. It's still best-effort: a determined rewrite (for example, a script file) can get past any pattern list, which is what the sandbox is for.

```python
import json, re, sys
cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "")
BLOCK = [  # (pattern, reason, case_sensitive)
    (r"\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)", "recursive force delete", False),
    (r"\bgit\b.*\bpush\b.*(\s--force\b|\s-f\b|\s--force-with-lease\b|\s\+\S)", "force push", False),
    (r"\bgit\b.*\breset\s+--hard\b", "hard reset", False),
    (r"\bgit\b.*\bclean\s+-[a-z]*f", "git clean -f", False),
    (r"\b(cat|type|less|more|head|tail)\b[^|;&]*\.env(\.|\b)", "reading .env", False),
    (r"\b(curl|wget)\b.*\|\s*(sh|bash|zsh)\b", "pipe-to-shell install", False),
    (r"--no-verify\b", "skipping git hooks", False),
    # Upper-case only, so a commit message mentioning "drop table" isn't blocked.
    (r"\b(DROP|TRUNCATE)\s+(TABLE|DATABASE|SCHEMA)\b", "destructive SQL", True),
]
for pattern, why, case_sensitive in BLOCK:
    if re.search(pattern, cmd, 0 if case_sensitive else re.IGNORECASE):
        print(f"Blocked by guard_bash: {why}. Ask the user to run it manually if intended.", file=sys.stderr)
        sys.exit(2)
sys.exit(0)
```

**`format_file.py`** formats any file Claude edits, so formatting stays consistent without relying on Claude to remember.

```python
import json, subprocess, sys, os
path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
FORMATTERS = {  # <<adjust to the repo's formatters>>
    (".ts", ".tsx", ".js", ".jsx", ".json", ".md", ".css"): ["npx", "prettier", "--write"],
    (".py",): ["ruff", "format"],
    (".cs",): ["dotnet", "format", "whitespace", "--include"],
}
for exts, cmd in FORMATTERS.items():
    if path.endswith(exts) and os.path.exists(path):
        subprocess.run(cmd + [path], capture_output=True, shell=(os.name == "nt"))
        break
sys.exit(0)
```

**`audit_log.py`** appends every tool call to a gitignored log, which helps when debugging what Claude did.

```python
import json, sys, datetime, os
e = json.load(sys.stdin)
logs = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR", "."), ".claude", "logs")
os.makedirs(logs, exist_ok=True)
with open(os.path.join(logs, "audit.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps({"ts": datetime.datetime.now().isoformat(),
                        "tool": e.get("tool_name"),
                        "input": str(e.get("tool_input"))[:500]}) + "\n")
sys.exit(0)
```

**`tests_must_pass.py`** stops Claude from declaring "done" while tests fail. It checks `stop_hook_active` so it can't loop forever.

```python
import json, subprocess, sys, os
e = json.load(sys.stdin)
if e.get("stop_hook_active"):
    sys.exit(0)  # already retried once; don't loop
r = subprocess.run("<<pnpm test --silent>>", shell=True, capture_output=True, text=True)
if r.returncode != 0:
    print("Tests are failing. Fix them before finishing:\n" + (r.stdout + r.stderr)[-3000:], file=sys.stderr)
    sys.exit(2)
sys.exit(0)
```

> [!warning] The Stop hook can be slow on big test suites, and a suite that needs a database or running services can never pass on some machines. Point it at a fast unit subset (`test:unit`), or move it to `settings.local.json`. Claude Code also caps how many times in a row a Stop hook can send Claude back to work (8 by default), as a second guard against loops.

### 4.6 Skills (L3) — `.claude/skills/<name>/SKILL.md`

Skills are know-how that Claude loads **on demand**. Only the `description` is always in context, so it has to say *what* the skill does and *when* to use it, including trigger phrases. The body acts as a **router**: steps plus pointers to reference files. Keep it under 500 lines.

```mermaid
flowchart LR
    M["description<br/>(always loaded, ~100 tokens)"]:::a --> B["SKILL.md body<br/>(loaded on trigger)"]:::b --> R["references/*.md, scripts/<br/>(loaded only if needed)"]:::c
    classDef a fill:#e0f2fe,stroke:#0284c7
    classDef b fill:#ede9fe,stroke:#7c3aed
    classDef c fill:#f1f5f9,stroke:#64748b
```

**Task skill: `commit`.** I invoke this one myself; the model never triggers it.

```markdown
---
name: commit
description: Create a Conventional Commit from staged changes. Use when the user says "commit", "/commit", or "write a commit message".
disable-model-invocation: true
allowed-tools: Bash(git status:*), Bash(git diff:*), Bash(git add:*), Bash(git commit:*), Bash(git log:*)
---
# Commit
Context: !`git status --short` and !`git diff --cached --stat`

1. If nothing is staged, show `git status` and ask what to stage. Never `git add -A` blindly.
2. Read the staged diff. Group by intent; if there are unrelated changes, propose separate commits.
3. Write `type(scope): summary` (≤ 72 chars, imperative). Body: why, not what.
4. Show the message, then commit. Never push. Never use --no-verify.
Extra notes from the user: $ARGUMENTS
```

**Reference skill: `<<domain>>-conventions`.** The model loads this automatically when the task matches the description.

```markdown
---
name: <<api>>-conventions
description: Conventions for adding or changing <<HTTP API endpoints>> in this repo. Use when creating routes, handlers, request validation, or error responses. Not for frontend work.
---
# <<API>> conventions
- Route files: <<src/routes/<resource>.ts>>; one resource per file.
- Validate input with <<zod schemas in src/schemas/>>.
- Error shape and status codes: see `references/errors.md`.
- Full worked example: see `references/example-endpoint.md`.
```

Other skills worth adding to a personal repo: `release-notes` and `debug-triage` (reproduce, isolate, hypothesize, then fix). `plan-feature` is in 4.8.

### 4.7 Sub-agents (L4) — `.claude/agents/<name>.md`

Sub-agents give **context isolation**. Each one runs in its own window and returns only a summary. Pick the mode by the job.

Claude Code already ships built-in **Explore** and **Plan** sub-agents for searching and planning, so don't write your own versions of those. Write custom agents only for jobs the built-ins don't cover, like the two below. `/agents` lists and edits them. Sub-agents cost tokens too (each starts a fresh context), so use them for noisy or parallel work, not for every small lookup.

| Mode | Use for | Tools |
|---|---|---|
| **Read-only** | Code review, codebase exploration | Read, Grep, Glob |
| **Execution** | Noisy work: running tests, reading logs | + Bash |
| **Parallel** | Several experts looking at once (security + perf + tests) | Read-only each |
| **Pipeline** | Plan → implement → review, each step handing off to the next | Varies |

**`code-reviewer.md`** (read-only)

```markdown
---
name: code-reviewer
description: Reviews the current diff for bugs, missing tests, and convention violations. Use proactively after a feature is implemented and before committing.
tools: Read, Grep, Glob, Bash
model: sonnet
---
You are a strict but practical reviewer for this repo. Read CLAUDE.md first.
Use Bash only for read-only git commands (`git diff`, `git log`, `git show`).
Review `git diff` (staged + unstaged). Report, ranked by severity:
1. Correctness bugs (with file:line and a concrete failing scenario)
2. Missing or weak tests for changed behavior
3. Convention violations from CLAUDE.md / .claude/rules
Do not edit files. Return at most 10 findings; say "No blocking issues" if none.
```

**`test-runner.md`** (execution, absorbs noisy output)

```markdown
---
name: test-runner
description: Runs the test suite, investigates failures, and returns a short diagnosis. Use when tests need running or are failing.
tools: Read, Grep, Glob, Bash
model: haiku
---
Run `<<pnpm test>>`. If all pass, reply "All N tests pass" and stop.
If any fail: for each failure give test name, the assertion, the likely cause (file:line), and a suggested fix.
Never paste full logs. Never modify source files.
```

> [!note] The agent `tools` field takes plain tool names. A pattern like `Bash(git diff:*)` isn't supported there, so the reviewer gets `Bash` plus an instruction to stay read-only. The permission rules in `settings.json` and the guard hook still apply inside sub-agents.

### 4.8 Explicit rituals (L3) — user-invoked skills

Some workflows should run only when **I** ask for them. Claude Code has merged custom slash commands into skills: a skill with `disable-model-invocation: true` behaves like a command (`/plan-feature`), and it can also carry reference files. Old `.claude/commands/*.md` files still work, but write new ones as skills.

`.claude/skills/plan-feature/SKILL.md`:

```markdown
---
name: plan-feature
description: Plan a feature before writing any code. Writes plans/<slug>.md and stops for approval.
disable-model-invocation: true
argument-hint: "<feature description>"
---
Plan the feature: $ARGUMENTS
1. Read CLAUDE.md and the relevant code (use the Explore approach: search, don't read everything).
2. Write plans/<short-slug>.md with: goal, files to change, test plan (how we'll verify it works), risks, open questions.
3. Stop and wait for my approval. Do not edit source code.
```

For small changes, Claude Code's built-in **plan mode** does the same job without a file: press Shift+Tab until the mode shows "plan", or start with `claude --permission-mode plan`. Claude can read and propose but not edit until you approve.

### 4.9 MCP servers (L5) — `.mcp.json`

Only connect servers I trust, and only for data Claude actually needs. Each server's tool descriptions consume context, so fewer servers is better.

```json
{
  "mcpServers": {
    "<<github>>": {
      "type": "http",
      "url": "<<https://api.githubcopilot.com/mcp/>>",
      "headers": { "Authorization": "Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}" }
    }
  }
}
```

`${VAR}` (or `${VAR:-default}`) is expanded from each developer's environment, so the token never sits in the file.

> [!warning] Treat MCP servers like dependencies. Check who publishes the server, pin its version, keep secrets in environment variables rather than in `.mcp.json`, and treat any data a server returns as untrusted input.

### 4.10 Headless CI review (L6) — `.github/workflows/claude-review.yml`

This runs the same harness (CLAUDE.md, rules, agents) unattended, with hard limits on turns and spend.

```yaml
name: claude-review
on:
  pull_request:
    types: [opened, synchronize]
permissions:
  contents: read
  pull-requests: write
  id-token: write        # required by the action's default GitHub App authentication
jobs:
  review:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: |
            Use the code-reviewer agent to review this PR's diff against CLAUDE.md.
            Post one summary comment. Do not push commits.
          claude_args: "--max-turns 10 --max-budget-usd 2 --model claude-sonnet-5-5"
```

`--max-turns` caps the number of steps; `--max-budget-usd` caps the spend. Use both. The docs use full model IDs in CI, so a release of a new model doesn't silently change what your workflow runs.

For local headless runs:

```bash
claude -p "Review the staged diff for bugs; output JSON {findings:[...]}" --output-format json --max-turns 5 --max-budget-usd 1
```

Don't add `--bare` to headless runs that should follow the repo's rules: it skips `CLAUDE.md`, hooks and MCP servers.

> [!warning] Code and text in a PR or issue are untrusted input. A crafted PR description can try to instruct Claude. Give CI runs read-only tools where you can, never use `--dangerously-skip-permissions`, and let a separate step (not Claude) hold write tokens.

---

## Part 5 — Daily Operating Rhythm

```mermaid
flowchart LR
    S["Start session"]:::a --> P["/plan-feature<br/>(plan mode)"]:::b
    P --> I["Implement<br/>(hooks format + guard)"]:::c
    I --> T["test-runner agent"]:::d
    T --> R["code-reviewer agent"]:::d
    R --> C["/commit"]:::b
    C --> N{"Learned something<br/>repeatable?"}:::q
    N -->|"fact"| CM["Update CLAUDE.md or rule"]:::a
    N -->|"workflow"| SK["New skill/command"]:::b
    N -->|"must never happen"| HK["New hook / deny"]:::e
    N -->|no| S
    classDef a fill:#e0f2fe,stroke:#0284c7
    classDef b fill:#ede9fe,stroke:#7c3aed
    classDef c fill:#f1f5f9,stroke:#64748b
    classDef d fill:#fae8ff,stroke:#a21caf
    classDef e fill:#fee2e2,stroke:#dc2626
    classDef q fill:#fef3c7,stroke:#d97706
```

**Habits**
- **Explore → Plan → Code → Verify → Commit.** For anything non-trivial, use plan mode or `/plan-feature` before writing code.
- **Be specific.** Name the files, the constraint and what "done" looks like: "add a test in `tests/orders.test.ts` for an empty cart; don't use mocks" beats "add tests".
- **Give Claude the check.** Say how to verify: the test to run, the expected output, or a screenshot of the target UI. Claude iterates against a check far better than against a description.
- **Course-correct early.** Press **Esc** to stop Claude mid-step and redirect. Press **Esc twice** (or `/rewind`) to restore earlier code and/or conversation from a checkpoint. If you've corrected the same thing twice, `/clear` and restate the task with what you learned; a clean session beats a polluted one.
- **`/clear` between unrelated tasks.** A stale context costs money and confuses Claude.
- **`/compact` with a focus hint** when a long task gets heavy, for example `/compact keep the API decisions and failing test names`.
- **Match the model to the task:** Haiku for search and test runs, Sonnet as the everyday default, Opus for hard design and debugging.
- **Close the loop.** Each time Claude gets something wrong twice, decide where the fix belongs: a fact goes in CLAUDE.md or a rule, a workflow becomes a skill, and a must-never becomes a hook.

**When Claude misbehaves, check in this order:**
1. Is the instruction actually in context? Use `/memory` to see which memory files are loaded, then look at your rules' `paths`.
2. Do two instructions conflict, for example CLAUDE.md against a rule or a skill?
3. Did a skill trigger when it shouldn't have, or fail to trigger? Sharpen its `description`.
4. Is the context bloated? `/clear` and restate the task.
5. Still stuck? Run `claude --debug`, or read `.claude/logs/audit.jsonl`.

### Anthropic's recommended practices I also use

Checked against Anthropic's Claude Code documentation in November 2026. These are built into Claude Code, so they need no files in the repo.

| Practice | How | Why |
|---|---|---|
| **Start with `/init`** | Run `/init` in a new repo, then prune the result to the 4.1 template | Claude drafts `CLAUDE.md` from the code; you cut what isn't needed |
| **Pick a permission mode** | Shift+Tab cycles modes; or `claude --permission-mode plan` / `acceptEdits` / `auto` | Plan mode for exploring, auto-accept edits for trusted work, default when in doubt |
| **Sandbox Bash** | `/sandbox` | Confines shell commands to the project and allowed domains. Stronger than any deny list |
| **Fewer prompts, safely** | Add allow rules for commands you approve every time (the `/permissions` view lists them) | Fewer interruptions without loosening the deny list |
| **Parallel work in worktrees** | `claude -w <name>` | Each session gets its own git worktree, so two tasks never edit the same files |
| **Name and resume sessions** | `claude -n <name>`, later `claude --resume` | Pick up long tasks where you left off |
| **Auto memory** | Claude can save learnings across sessions; review them with `/memory` | Useful for personal preferences; keep repo facts in `CLAUDE.md` where the team sees them |
| **Brainstorm before planning** | Ask Claude to interview you about the feature before writing a plan | Surfaces requirements you hadn't stated |
| **Headless fan-out** | Loop `claude -p` over a file list for bulk migrations, with an allow list and a budget cap | Large mechanical changes without a long interactive session |

---

## Part 6 — Target Repo Layout

```text
my-project/
├── CLAUDE.md                     # L1  WHY/WHAT/HOW, <150 lines (Anthropic: <200)
├── CLAUDE.local.md               # L1  private notes (gitignored)
├── .mcp.json                     # L5  vetted MCP servers
├── docs/
│   ├── claude-code-os.md         # this playbook
│   └── architecture.md           # referenced, not inlined
├── plans/                        # output of /plan-feature
├── .claude/
│   ├── settings.json             # L2  permissions + hooks (committed)
│   ├── settings.local.json       # L2  personal overrides (gitignored)
│   ├── rules/                    # L1  path-scoped rules
│   │   ├── testing.md
│   │   └── api.md
│   ├── hooks/                    # L2  deterministic gates
│   │   ├── guard_bash.py
│   │   ├── format_file.py
│   │   ├── audit_log.py
│   │   └── tests_must_pass.py
│   ├── skills/                   # L3  know-how and explicit rituals
│   │   ├── commit/SKILL.md       #     /commit (user-invoked)
│   │   ├── plan-feature/SKILL.md #     /plan-feature (user-invoked)
│   │   └── api-conventions/      #     model-invoked when relevant
│   │       ├── SKILL.md
│   │       └── references/
│   ├── agents/                   # L4  isolated workers
│   │   ├── code-reviewer.md
│   │   └── test-runner.md
│   └── logs/                     # audit log (gitignored)
└── .github/workflows/
    └── claude-review.yml         # L6  headless PR review
```

> [!example] One-line kickoff
> `Read docs/claude-code-os.md and bootstrap the Claude Code OS for this repo at L1 + L2. Inspect first, ask at most 3 questions, verify the hooks, don't commit.`

