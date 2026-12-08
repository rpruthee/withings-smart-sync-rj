# Harness Architecture

How this template works: every component, when it loads, what it is allowed to do, how the agents hand work to each other, and where the trust boundaries are.

> **Who this is for.** Anyone adopting, extending or debugging this Claude Code setup. Read [`claude-code-os.md`](claude-code-os.md) for the *why* and the templates. This document covers the *how*: the runtime architecture.
>
> **Conventions.** Diagrams are Mermaid; they render on GitHub, in Obsidian and in VS Code. Colours are consistent throughout: 🟦 context, 🟪 capability, 🟥 governance, 🟩 execution, ⬜ local or external.

## Contents

1. [System overview](#1-system-overview)
2. [Component inventory](#2-component-inventory)
3. [Context architecture](#3-context-architecture)
4. [Tool-call pipeline](#4-tool-call-pipeline)
5. [Hooks in detail](#5-hooks-in-detail)
6. [Skills in detail](#6-skills-in-detail)
7. [Sub-agents in detail](#7-sub-agents-in-detail)
8. [Orchestration: how the pieces work together](#8-orchestration-how-the-pieces-work-together)
9. [External integration (MCP)](#9-external-integration-mcp)
10. [Headless CI review](#10-headless-ci-review)
11. [Security model](#11-security-model)
12. [Maturity ladder and bootstrap](#12-maturity-ladder-and-bootstrap)
13. [Extending the harness](#13-extending-the-harness)
14. [Troubleshooting](#14-troubleshooting)
15. [Known limitations](#15-known-limitations)

---

## 1. System overview

**Agent = Model + Harness.** The model (Claude) is fixed. The harness is everything in this repo: it decides what Claude *knows*, *who* does the work, what is *allowed*, and *where* it runs. Each layer maps to concrete files.

```mermaid
flowchart TB
    USER(["👤 Developer"]):::ext
    MODEL(["🧠 Claude model"]):::ext

    subgraph HARNESS["Harness: this repository"]
        direction TB
        subgraph CTX["1 · Context: what Claude knows"]
            direction LR
            CM["CLAUDE.md<br/><i>always loaded</i>"]:::ctx
            RU[".claude/rules/*.md<br/><i>loaded by path match</i>"]:::ctx
            SK[".claude/skills/*/SKILL.md<br/><i>loaded on trigger</i>"]:::ctx
            DOCS["docs/*.md<br/><i>read on demand</i>"]:::ctx
        end
        subgraph CAP["2 · Capability: who does the work"]
            direction LR
            MAIN["Main agent<br/><i>your session</i>"]:::cap
            AG[".claude/agents/*.md<br/><i>code-reviewer, test-runner</i>"]:::cap
            BI["Built-in agents<br/><i>Explore, Plan</i>"]:::cap
            MCP[".mcp.json<br/><i>external tools (L5)</i>"]:::cap
        end
        subgraph GOV["3 · Governance: what is allowed"]
            direction LR
            PERM["settings.json<br/><i>allow · ask · deny</i>"]:::gov
            HK[".claude/hooks/*.py<br/><i>deterministic gates</i>"]:::gov
        end
        subgraph EXE["4 · Execution: where it runs"]
            direction LR
            CLI["Interactive CLI / IDE"]:::exe
            CI[".github/workflows/<br/>claude-review.yml"]:::exe
        end
    end

    LOCAL["CLAUDE.local.md<br/>settings.local.json<br/><i>gitignored, per developer</i>"]:::loc

    USER --> CLI
    CLI --> MAIN
    MAIN <--> MODEL
    CTX --> MAIN
    MAIN --> AG
    MAIN --> BI
    MAIN --> MCP
    MAIN -. every tool call .-> GOV
    AG -. every tool call .-> GOV
    CI --> MAIN
    LOCAL -.-> CTX
    LOCAL -.-> GOV

    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
    classDef ext fill:#ffffff,stroke:#0f172a,color:#0f172a
```

### Design principles behind the layout

| Principle | How the architecture applies it |
|---|---|
| **Context is a budget** | Only `CLAUDE.md`, unscoped rules and skill *descriptions* load every session. Everything else loads lazily. |
| **Route, don't store** | `CLAUDE.md` and `SKILL.md` point to `docs/` and `references/` instead of inlining them. |
| **Should → must** | Anything whose violation does damage lives in a hook or deny rule, not in prose. |
| **Isolate noise** | Test runs and reviews happen in sub-agents with their own context windows. |
| **One job per component** | Each hook, skill and agent has one responsibility and a precise description. |
| **Least privilege** | Agents get an explicit tool list; secrets are denied at two independent layers. |
| **Determinism where it matters** | Model-driven components advise; harness-driven components enforce (see the table below). |

```mermaid
flowchart LR
    subgraph ADV["Advisory: the model decides"]
        direction TB
        A1["CLAUDE.md"]:::ctx
        A2["Rules"]:::ctx
        A3["Model-invoked skills"]:::ctx
        A4["Sub-agent delegation"]:::cap
    end
    subgraph EXP["Explicit: you decide"]
        direction TB
        E1["/commit · /plan-feature · /bootstrap"]:::cap
        E2["Permission prompts (ask)"]:::gov
    end
    subgraph DET["Deterministic: the harness decides"]
        direction TB
        D1["Hooks"]:::gov
        D2["deny / allow rules"]:::gov
        D3["Agent tool allowlists"]:::gov
        D4["CI turn and spend caps"]:::exe
    end
    ADV -->|"if a violation hurts,<br/>promote it"| DET
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
```

---

## 2. Component inventory

```mermaid
mindmap
  root((Claude Code OS))
    Context
      CLAUDE.md
      CLAUDE.local.md
      rules
        testing.md
        api.md
      docs
        architecture.md
        claude-code-os.md
        harness-architecture.md
    Capability
      Skills
        bootstrap
        commit
        plan-feature
        debug-triage
        api-conventions
      Agents
        code-reviewer
        test-runner
        Explore built-in
        Plan built-in
      MCP
        .mcp.json.example
    Governance
      settings.json
        allow
        ask
        deny
      Hooks
        guard_bash
        protect_files
        format_file
        audit_log
        tests_must_pass
        test_hooks
    Execution
      CLI and IDE
      claude-review.yml
```

| Path | Layer | Level | Loaded / runs when | Determinism | Committed |
|---|---|---|---|---|---|
| `CLAUDE.md` | Context | L1 | Every session, at start | Advisory | ✅ |
| `CLAUDE.local.md` | Context | L1 | Every session, at start | Advisory | ❌ gitignored |
| `.claude/rules/testing.md` | Context | L1 | When Claude touches a file matching its `paths` | Advisory | ✅ |
| `.claude/rules/api.md` | Context | L1 | When Claude touches a file matching its `paths` | Advisory | ✅ |
| `docs/architecture.md` | Context | L1 | Only when Claude chooses to read it | Advisory | ✅ |
| `.claude/settings.json` | Governance | L2 | Every tool call | Deterministic | ✅ |
| `.claude/settings.local.json` | Governance | L2 | Every tool call (merged) | Deterministic | ❌ gitignored |
| `.claude/hooks/guard_bash.py` | Governance | L2 | `PreToolUse` · `Bash` | Deterministic | ✅ |
| `.claude/hooks/protect_files.py` | Governance | L2 | `PreToolUse` · `Write\|Edit` | Deterministic | ✅ |
| `.claude/hooks/format_file.py` | Governance | L2 | `PostToolUse` · `Write\|Edit` | Deterministic | ✅ |
| `.claude/hooks/audit_log.py` | Governance | L2 | `PostToolUse` · every tool | Deterministic | ✅ |
| `.claude/hooks/tests_must_pass.py` | Governance | L2 | `Stop` | Deterministic | ✅ |
| `.claude/hooks/test_hooks.py` | Governance | L2 | Manually / in CI | n/a (test) | ✅ |
| `.claude/skills/bootstrap/` | Capability | L3 | You type `/bootstrap` | Explicit | ✅ |
| `.claude/skills/commit/` | Capability | L3 | You type `/commit` | Explicit | ✅ |
| `.claude/skills/plan-feature/` | Capability | L3 | You type `/plan-feature` | Explicit | ✅ |
| `.claude/skills/debug-triage/` | Capability | L3 | Model matches description (bug reports) | Probabilistic | ✅ |
| `.claude/skills/api-conventions/` | Capability | L3 | Model matches description (API work) | Probabilistic | ✅ |
| `.claude/agents/code-reviewer.md` | Capability | L4 | Delegated by main agent or CI | Probabilistic | ✅ |
| `.claude/agents/test-runner.md` | Capability | L4 | Delegated by main agent | Probabilistic | ✅ |
| `.mcp.json.example` | Capability | L5 | Never, until renamed to `.mcp.json` | Explicit | ✅ |
| `.github/workflows/claude-review.yml` | Execution | L6 | Every same-repo PR open/update | Scripted | ✅ |
| `.claude/logs/audit.jsonl` | Output | L2 | Written by `audit_log.py` | n/a | ❌ gitignored |
| `plans/*.md` | Output | L3 | Written by `/plan-feature` | n/a | ✅ (your choice) |

---

## 3. Context architecture

### 3.1 What loads, and when

Claude's context window is the scarcest resource. The harness loads knowledge in tiers, from "always" to "only if needed".

```mermaid
flowchart TB
    subgraph T0["Tier 0 · Session start (always, every turn pays for it)"]
        direction LR
        C1["System prompt<br/>+ built-in tools"]:::loc
        C2["~/.claude/CLAUDE.md<br/>(your personal memory)"]:::ctx
        C3["CLAUDE.md<br/>(~50 lines)"]:::ctx
        C4["CLAUDE.local.md"]:::ctx
        C5["Rules without <code>paths</code>"]:::ctx
        C6["Skill & agent<br/><b>descriptions only</b>"]:::ctx
        C7["MCP tool schemas<br/>(L5, if enabled)"]:::cap
    end
    subgraph T1["Tier 1 · On file access"]
        direction LR
        R1["rules/testing.md<br/>when touching tests/**"]:::ctx
        R2["rules/api.md<br/>when touching src/routes/**"]:::ctx
    end
    subgraph T2["Tier 2 · On trigger"]
        direction LR
        S1["SKILL.md body<br/>(user /command or<br/>description match)"]:::ctx
    end
    subgraph T3["Tier 3 · Only if the task needs it"]
        direction LR
        F1["skills/*/references/*.md"]:::ctx
        F2["docs/architecture.md"]:::ctx
        F3["Source files via<br/>Grep / Glob / Read"]:::loc
    end
    subgraph ISO["Separate windows (never enter main context)"]
        direction LR
        A1["code-reviewer context"]:::cap
        A2["test-runner context"]:::cap
        A3["Explore context"]:::cap
    end
    T0 --> T1 --> T2 --> T3
    T3 -. "noisy work delegated" .-> ISO
    ISO -. "summary only" .-> T0
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

| Tier | Cost model | Rule of thumb |
|---|---|---|
| 0 | Paid on **every** turn of **every** session | Keep `CLAUDE.md` under 150 lines. Ask: "would Claude make a mistake without this line?" |
| 1 | Paid only in sessions that touch matching files | Put area-specific conventions here, scoped with `paths`. |
| 2 | Paid when a skill fires | Keep `SKILL.md` under 500 lines; it routes to references. |
| 3 | Paid only when Claude decides it needs it | Unlimited size; this is where depth lives. |
| Isolated | Paid in a separate window; only the summary returns | Use for anything whose output is long and short-lived. |

### 3.2 Context assembly across a session

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant CC as Claude Code
    participant Ctx as Main context window
    participant FS as Repository
    participant Sub as Sub-agent window

    Dev->>CC: claude (start session)
    CC->>FS: Read CLAUDE.md, CLAUDE.local.md, unscoped rules
    CC->>FS: Read skill + agent frontmatter (name, description)
    CC->>Ctx: Load tier 0
    Dev->>CC: "Add an endpoint for order refunds"
    CC->>Ctx: Model matches api-conventions description
    CC->>FS: Read skills/api-conventions/SKILL.md
    CC->>Ctx: Load tier 2 (skill body)
    CC->>FS: Edit src/routes/refunds.ts
    CC->>FS: Path matches rules/api.md
    CC->>Ctx: Load tier 1 (api rule)
    CC->>FS: Read references/errors.md (body pointed to it)
    CC->>Ctx: Load tier 3
    CC->>Sub: Delegate "run tests" to test-runner
    Sub->>FS: pnpm test (thousands of lines of output)
    Sub-->>Ctx: "All 214 tests pass" (one line)
    Note over Ctx,Sub: The test log never enters the main window
```

### 3.3 Precedence of instructions

When two instructions conflict, the more specific and more enforced one wins. Avoid conflicts rather than relying on this.

```mermaid
flowchart LR
    P1["Hooks & deny rules<br/><b>enforced, always win</b>"]:::gov
    P2["Your prompt<br/>in this turn"]:::exe
    P3["Skill body<br/>(task-specific)"]:::ctx
    P4["Path-scoped rule"]:::ctx
    P5["Project CLAUDE.md"]:::ctx
    P6["~/.claude/CLAUDE.md<br/>(personal defaults)"]:::loc
    P1 --- P2 --- P3 --- P4 --- P5 --- P6
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

Left is strongest. Everything right of the hooks is advisory: the model weighs it and usually follows it, but nothing forces it.

---

## 4. Tool-call pipeline

Every tool call Claude makes (Bash, Read, Write, Edit, an MCP tool, a sub-agent's tool) passes through the same pipeline. **PreToolUse hooks run before the permission rules**, and a hook's exit 2 blocks the call even if an allow rule matches. A hook cannot loosen a deny or ask rule.

```mermaid
flowchart TB
    START(["Model proposes a tool call<br/>e.g. Bash: git push --force"]):::n
    PRE{"PreToolUse hooks<br/>matching the tool"}:::gov
    PRE -->|"exit 2"| BLOCK1["❌ Blocked<br/>stderr returned to Claude"]:::bad
    PRE -->|"exit 0"| DENY
    PRE -->|"hook fails<br/>(e.g. python missing)"| FAIL{"onFailure: block?<br/>(guard_bash, protect_files)"}:::gov
    FAIL -->|"yes: fail closed"| BLOCK1
    FAIL -->|"no: fail open"| WARN["⚠️ Non-blocking error<br/>call continues"]:::warn
    WARN --> DENY
    DENY{"Matches a<br/>deny rule?"}:::gov
    DENY -->|yes| BLOCK2["❌ Blocked"]:::bad
    DENY -->|no| ASK{"Matches an<br/>ask rule?"}:::gov
    ASK -->|yes| PROMPT["🙋 Prompt developer"]:::warn
    ASK -->|no| ALLOW{"Matches an<br/>allow rule?"}:::gov
    ALLOW -->|yes| RUN
    ALLOW -->|no| MODE{"Permission mode<br/>default / acceptEdits / plan"}:::gov
    MODE -->|"needs approval"| PROMPT
    MODE -->|"auto-approved"| RUN
    PROMPT -->|approve| RUN
    PROMPT -->|reject| BLOCK3["❌ Rejected<br/>Claude is told why"]:::bad
    RUN["▶️ Tool executes"]:::ok
    RUN --> POST["PostToolUse hooks<br/>format_file · audit_log"]:::gov
    POST --> RESULT(["Result returned to model"]):::n

    START --> PRE

    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef warn fill:#fef3c7,stroke:#d97706,color:#451a03
    classDef bad fill:#fecaca,stroke:#991b1b,color:#450a0a
```

### 4.1 Permission rules in this template

| Bucket | Rules | Rationale |
|---|---|---|
| **allow** | `git status`, `git diff`, `git log`, `git show`, `git add`, `git commit` | Read-only or locally reversible; prompting for these only trains you to click "yes". `/bootstrap` adds the repo's build/test/lint commands. |
| **ask** | `git push` | Leaves your machine; needs a human. `/bootstrap` adds the dependency-install command. |
| **deny** | `Read(./.env)`, `Read(./.env.*)`, `Read(./**/*.pem)`, `Read(./**/*.key)`, `Read(./secrets/**)` | Secrets never enter the context. `Read` denies also cover shell reads like `cat`. |
| **deny** | `Bash(git push --force:*)`, `Bash(git push -f:*)`, `Bash(rm -rf:*)` | First filter for destructive commands. Prefix match only; `guard_bash.py` is the backstop. |

**Evaluation order:** deny → ask → allow. Rules from every settings level (managed, user, project, local) are combined, and a deny at any level cannot be overridden by an allow elsewhere.

### 4.2 Settings layering

```mermaid
flowchart TB
    M["Managed policy<br/><i>org-wide, cannot be overridden</i>"]:::gov
    U["~/.claude/settings.json<br/><i>user: all your projects</i>"]:::loc
    P[".claude/settings.json<br/><i>project: committed, shared</i>"]:::gov
    L[".claude/settings.local.json<br/><i>local: gitignored, yours</i>"]:::loc
    CLIF["CLI flags<br/><i>--permission-mode, --model …</i>"]:::exe
    EFF(["Effective configuration"]):::n
    M --> EFF
    U --> EFF
    P --> EFF
    L --> EFF
    CLIF --> EFF
    NOTE["Permission rules: combined, deny wins<br/>Hooks: merged, all levels run<br/>(an identical handler runs once)<br/>Scalar settings: most specific wins"]:::n
    EFF --- NOTE
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
```

> **Consequence:** you cannot *disable* a project hook from `settings.local.json`; hooks merge. To soften a hook for your machine, make the script read an environment variable (as `tests_must_pass.py` does with `CLAUDE_STOP_TEST_CMD`) and set it in the local file's `env` block.

---

## 5. Hooks in detail

Hooks turn "Claude should…" into "Claude can't not…". `CLAUDE.md` can *ask* Claude to avoid `rm -rf`. A hook runs on every matching tool call, whatever the model decides, so the outcome is guaranteed. This template ships five hooks plus a test suite for them. Each one does exactly one job.

### 5.1 Who runs hooks?

> [!IMPORTANT]
> Hooks are run by **Claude Code**, the harness program on your machine, not by **Claude**, the model. That difference is why hooks can be trusted.

```mermaid
sequenceDiagram
    autonumber
    actor You
    participant CC as Claude Code<br/>(harness, on your machine)
    participant M as Claude<br/>(model, in the cloud)
    participant H as Hook script<br/>(e.g. guard_bash.py)
    participant T as Tool<br/>(shell, file system)

    You->>CC: "Clean the build folder"
    CC->>M: prompt + context
    M-->>CC: proposal: run Bash "rm -rf build"
    Note over M: The model only proposes.<br/>It never executes anything itself.
    CC->>H: runs the hook itself, proposed command on stdin
    H-->>CC: exit 2 + reason
    Note over CC,H: The model has no say in this step
    CC--xT: command is never run
    CC->>M: "Blocked by guard_bash: recursive force delete"
    M-->>CC: new proposal, or asks you to run it manually
```

- **The model only proposes actions.** It says "I'd like to run this command" or "I'd like to edit this file". It never runs anything directly.
- **Claude Code runs every proposed action, and before doing so it runs the hooks.** It starts `python .claude/hooks/guard_bash.py` as a normal process on your computer and passes it the proposed command. If the script exits with 2, Claude Code refuses to run the command and passes the script's message back to the model.
- **The model can't skip, change or switch off a hook.** It doesn't decide whether hooks run, and it only learns about a hook after it has fired.

> [!TIP]
> **Seen in practice.** While this template was being built, Claude twice sent shell commands that merely *contained* the text of a recursive force delete (a test payload, then a script with that text inside a string). Both times Claude Code ran `guard_bash.py` on the command and blocked it. Claude could only read the error and send a different command: it saved the script to a file and ran that instead. That is also a reminder that pattern matching can block harmless commands.

This is the "should → must" rule in practice:

| | Who acts on it | Can the model ignore it? |
|---|---|---|
| `CLAUDE.md`, rules, skills | The model reads them and chooses to follow them | Yes: they're advice |
| Hooks, permission rules | Claude Code enforces them | No: they're enforced |

> [!NOTE]
> `test_hooks.py` isn't a hook. It's an ordinary script that **you** run, or CI runs, to check that the hooks behave correctly.

### 5.2 Each hook and its purpose

```mermaid
flowchart LR
    subgraph BEFORE["Before a tool runs · PreToolUse · can block"]
        direction TB
        GB["🛡️ guard_bash<br/>dangerous shell commands"]:::gov
        PF["🔒 protect_files<br/>secrets and protected paths"]:::gov
    end
    subgraph AFTER["After a tool runs · PostToolUse · can't undo"]
        direction TB
        FF["✨ format_file<br/>consistent formatting"]:::cap
        AL["📝 audit_log<br/>record of every action"]:::cap
    end
    subgraph FINISH["When Claude wants to finish · Stop"]
        direction TB
        TP["✅ tests_must_pass<br/>no 'done' with red tests"]:::exe
    end
    subgraph DEV["Run by you, not Claude Code"]
        direction TB
        TH["🧪 test_hooks<br/>proves the hooks work"]:::loc
    end
    BEFORE --> AFTER --> FINISH
    TH -. tests .-> BEFORE
    TH -. tests .-> AFTER
    TH -. tests .-> FINISH
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

| Hook | Event · matcher | Purpose in one line | Blocks? | If the hook itself fails |
|---|---|---|---|---|
| `guard_bash.py` | `PreToolUse` · `Bash` | Stop destructive or risky shell commands before they run | Yes (exit 2) | Fails closed |
| `protect_files.py` | `PreToolUse` · `Write\|Edit` | Stop Claude writing secrets, keys or protected directories | Yes (exit 2) | Fails closed |
| `format_file.py` | `PostToolUse` · `Write\|Edit` | Format every file Claude edits with the repo's formatter | No | Fails open |
| `audit_log.py` | `PostToolUse` · `*` | Keep a local record of every tool call | No | Fails open |
| `tests_must_pass.py` | `Stop` | Stop Claude declaring "done" while tests fail | Sends Claude back once | Fails open |
| `test_hooks.py` | none (run manually or in CI) | Prove all of the above behave as documented | n/a | n/a |

#### 🛡️ `guard_bash.py`: the shell bouncer

- **Purpose.** Catch shell commands that destroy work, leak secrets or bypass safety checks, *before* they run.
- **Why it exists.** The `deny` rules in `settings.json` only match the **start** of a command, so `Bash(rm -rf:*)` misses `cd build && rm -rf .` or `git -C . push --force`. This hook searches the **whole** command line.
- **What it blocks:** recursive force deletes (`rm -rf`, `-fr`, `-r -f`) · force pushes (`--force`, `-f`, `--force-with-lease`, `+branch`) · `git reset --hard` · `git clean -f` · reading `.env` files with `cat`/`head`/`tail`/`less`/`Get-Content` (`.env.example` is allowed) · `curl`/`wget` piped into a shell · `--no-verify` · upper-case `DROP`/`TRUNCATE TABLE|DATABASE|SCHEMA`.
- **What Claude sees when blocked:** `Blocked by guard_bash: <reason>. Ask the user to run it manually if intended.` Claude then asks you, and you can run the command yourself if you meant it.
- **Customise:** add a `(pattern, reason, case_sensitive)` tuple to `BLOCK`, plus allow and block cases in `test_hooks.py`.
- **Limits:** pattern matching isn't parsing. It can be fooled by a script file or another language, and it can block harmless commands that merely *contain* a pattern (for example an `echo` of the text "rm -rf"). Use `/sandbox` for real isolation.

#### 🔒 `protect_files.py`: the secrets lock

- **Purpose.** Stop Claude creating or changing files that hold secrets or that should never be hand-edited.
- **Why it exists.** The `Read(...)` deny rules stop Claude *seeing* secrets. Nothing stops it *writing* them (overwriting `.env`, pasting a key into `credentials.json`, editing inside `.git/`). Together the two layers cover both directions.
- **What it blocks:** anything under `.git/`, `.ssh/`, `node_modules/`, `secrets/` · `.env` and `.env.*` · `credentials.json`, `secrets.json/.yaml/.yml`, `id_rsa`, `id_ed25519` · `*.pem`, `*.key`, `*.p12`, `*.pfx`. Template files `.env.example`, `.env.sample` and `.env.template` are allowed.
- **What Claude sees when blocked:** `Blocked by protect_files: <path> is a <reason>. Ask the user to edit it manually.`
- **Customise:** edit `PROTECTED_DIRS`, `PROTECTED_NAMES`, `PROTECTED_EXTS` and `ALLOWED_NAMES`.
- **Limits:** covers Claude's Write and Edit tools only. A shell redirect (`echo x > .env`) goes through Bash instead; pair it with the sandbox and with secret scanning on commit and in CI.

#### ✨ `format_file.py`: the auto-formatter

- **Purpose.** Run the repo's formatter on every file Claude writes or edits, so diffs stay clean and style never depends on Claude remembering.
- **Why it exists.** "Always run prettier" in `CLAUDE.md` is advisory and costs context every session. A hook does it every time, for free.
- **What it does:** picks a formatter by file extension (Prettier for JS/TS/JSON/CSS/HTML/YAML, `ruff format` for Python, `gofmt`, `rustfmt`, `dotnet format`) and runs it on that one file. If the formatter isn't installed, it skips silently. Prettier runs with `npx --no-install`, so it never downloads anything.
- **Never blocks:** it always exits 0. Formatting is a convenience, not a gate.
- **Customise:** edit `FORMATTERS` to match the repo (`/bootstrap` does this for you).

#### 📝 `audit_log.py`: the flight recorder

- **Purpose.** Write one line to `.claude/logs/audit.jsonl` for every tool call Claude makes, including those made by sub-agents.
- **Why it exists.** When something goes wrong you need to know what Claude *actually* ran, not what it said it ran. The log answers "which command deleted that file?" or "did the reviewer run the tests?".
- **What it records:** timestamp, session id, tool name, and the tool input (truncated to 500 characters). The log is gitignored and never leaves your machine.
- **Using it:** `tail -20 .claude/logs/audit.jsonl`, or `grep '"Bash"' .claude/logs/audit.jsonl` to see only shell commands.
- **Never blocks:** it always exits 0.

#### ✅ `tests_must_pass.py`: the finish-line gate

- **Purpose.** When Claude tries to end its turn, run a fast test command; if it fails, send Claude back to fix it instead of reporting "done".
- **Why it exists.** "Verify before saying done" is the highest-leverage habit, and the easiest for a model to skip. This makes it automatic.
- **How it works:** runs `TEST_CMD` (or the `CLAUDE_STOP_TEST_CMD` environment variable). On failure it exits 2 with the last 3,000 characters of output, so Claude sees exactly what broke. It checks `stop_hook_active` so it sends Claude back **at most once** per stop and can never loop forever.
- **Off by default:** `TEST_CMD` is empty in the template, so a fresh copy never blocks. `/bootstrap` sets it to a **fast** subset (seconds, not minutes).
- **Turning it off on one machine:** set `"env": { "CLAUDE_STOP_TEST_CMD": "" }` in `.claude/settings.local.json`. You can't remove the hook itself from the local file, because hooks merge across settings files.

#### 🧪 `test_hooks.py`: the hooks' own tests

- **Purpose.** Prove that every hook allows what it should and blocks what it should, on *this* machine.
- **Why it exists.** A hook that silently does nothing is worse than no hook, because you trust it. Run this after installing Python, after changing any hook, and in CI.
- **What it checks:** 33 cases: 18 for `guard_bash`, 9 for `protect_files`, 4 for `tests_must_pass` (disabled, failing, passing, no-loop), plus `audit_log` writing its file and `format_file` ignoring a missing file. It exits 1 if any case fails.
- **Run:** `python .claude/hooks/test_hooks.py`

### 5.3 Hook contract

Every hook is a small Python script that the harness runs as a subprocess.

```mermaid
flowchart LR
    EV["Lifecycle event<br/>PreToolUse · PostToolUse · Stop"]:::gov
    subgraph IN["Input"]
        direction TB
        STDIN["stdin JSON<br/>session_id · cwd · hook_event_name<br/>tool_name · tool_input<br/>tool_response (Post) · stop_hook_active (Stop)"]:::n
        ENV["env<br/>CLAUDE_PROJECT_DIR"]:::n
    end
    SCRIPT["python .claude/hooks/x.py"]:::gov
    subgraph OUT["Output"]
        direction TB
        E0["exit 0 → proceed"]:::ok
        E2["exit 2 → block / continue working<br/>stderr shown to Claude"]:::bad
        EX["hook fails → non-blocking error, action proceeds<br/>unless the hook sets onFailure: block"]:::warn
    end
    EV --> IN --> SCRIPT --> OUT
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef warn fill:#fef3c7,stroke:#d97706,color:#451a03
    classDef bad fill:#fecaca,stroke:#991b1b,color:#450a0a
```

What `exit 2` means depends on the event:

| Event | Exit 2 effect | Used by |
|---|---|---|
| `PreToolUse` | Tool call is **blocked**; stderr explains why to Claude | `guard_bash.py`, `protect_files.py` |
| `PostToolUse` | Tool **already ran**; stderr is only shown to Claude | (none; `format_file` and `audit_log` always exit 0) |
| `Stop` | Claude is **sent back to work** instead of finishing | `tests_must_pass.py` |

All commands are written as `python "$CLAUDE_PROJECT_DIR/.claude/hooks/x.py"` so they keep working after Claude `cd`s into a subfolder.

**Fail closed vs fail open.** If a hook itself fails (Python missing, the script crashes, the timeout expires), Claude Code by default logs a non-blocking error and lets the action proceed. The two security gates, `guard_bash` and `protect_files`, set `"onFailure": "block"` (Claude Code 2.1.295+), so a broken gate blocks the call instead of silently waving it through. The convenience hooks (`format_file`, `audit_log`, `tests_must_pass`) keep the default: a formatter or logger failure shouldn't stop work.

| Hook | `onFailure` | If the hook itself fails |
|---|---|---|
| `guard_bash.py` | `block` | Every Bash call is blocked until it's fixed |
| `protect_files.py` | `block` | Every Write/Edit is blocked until it's fixed |
| `format_file.py`, `audit_log.py`, `tests_must_pass.py` | default | Error is logged; work continues |

### 5.4 Where each hook fires in a turn

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant M as Model
    participant H as Harness
    participant G as guard_bash / protect_files
    participant T as Tool
    participant F as format_file
    participant A as audit_log
    participant S as tests_must_pass

    Dev->>M: "Fix the null check in cart.ts"
    M->>H: Edit src/cart.ts
    H->>G: PreToolUse (Write|Edit) → protect_files
    G-->>H: exit 0
    H->>H: permission rules → allowed
    H->>T: apply edit
    T-->>H: ok
    H->>F: PostToolUse → format_file (prettier)
    H->>A: PostToolUse → audit_log (append JSONL)
    M->>H: Bash: rm -rf node_modules && pnpm i
    H->>G: PreToolUse (Bash) → guard_bash
    G-->>H: exit 2 "recursive force delete"
    H-->>M: blocked + reason
    M->>Dev: rm -rf was blocked, asks you to run it yourself
    M->>H: Turn complete, wants to stop
    H->>S: Stop → tests_must_pass
    alt tests fail and stop_hook_active is false
        S-->>H: exit 2 + failing output
        H-->>M: keep working, fix tests
    else tests pass, disabled, or already retried
        S-->>H: exit 0
        H-->>Dev: turn ends
    end
```

### 5.5 `guard_bash.py` (PreToolUse · Bash)

Searches the **whole** command line, unlike deny rules (which match the start), so chained and re-ordered commands are caught.

```mermaid
flowchart TB
    IN(["stdin JSON"]):::n --> PARSE{"Valid JSON with<br/>tool_input.command?"}:::q
    PARSE -->|no| OK0["exit 0<br/>(fail open: malformed input<br/>isn't a command)"]:::ok
    PARSE -->|yes| LOOP["For each pattern"]:::n
    LOOP --> P1{"rm with -r and -f<br/>(-rf, -fr, -r -f)"}:::q
    P1 -->|match| B
    P1 -->|no| P2{"git … push with<br/>--force, -f, --force-with-lease, +ref"}:::q
    P2 -->|match| B
    P2 -->|no| P3{"git reset --hard<br/>git clean -f"}:::q
    P3 -->|match| B
    P3 -->|no| P4{"cat / head / tail / less /<br/>Get-Content … .env<br/>(not .env.example)"}:::q
    P4 -->|match| B
    P4 -->|no| P5{"curl / wget / iwr piped to<br/>sh / bash / iex"}:::q
    P5 -->|match| B
    P5 -->|no| P6{"--no-verify"}:::q
    P6 -->|match| B
    P6 -->|no| P7{"DROP / TRUNCATE TABLE,<br/>DATABASE, SCHEMA<br/>(upper-case only)"}:::q
    P7 -->|match| B
    P7 -->|no| OK["exit 0 → continue to<br/>permission rules"]:::ok
    B["exit 2<br/>'Blocked by guard_bash: reason.<br/>Ask the user to run it manually.'"]:::bad
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef bad fill:#fecaca,stroke:#991b1b,color:#450a0a
```

The SQL pattern is case-sensitive on purpose: a commit message saying "drop table rows" must not be blocked. The deny-list overlap is deliberate defence in depth: `Bash(rm -rf:*)` catches the obvious form cheaply, and the hook catches `cd x && rm -fr y`.

### 5.6 `protect_files.py` (PreToolUse · Write|Edit)

```mermaid
flowchart TB
    IN(["tool_input.file_path"]):::n --> NORM["Normalise \ → /<br/>split into parts, take basename"]:::n
    NORM --> A{"basename is .env.example,<br/>.env.sample or .env.template?"}:::q
    A -->|yes| OK["exit 0 · allowed"]:::ok
    A -->|no| D{"any parent dir is<br/>.git · .ssh · node_modules · secrets?"}:::q
    D -->|yes| B1["exit 2 · protected directory"]:::bad
    D -->|no| N{"basename is .env, .env.*,<br/>credentials.json, secrets.json/yaml,<br/>id_rsa, id_ed25519?"}:::q
    N -->|yes| B2["exit 2 · secrets file"]:::bad
    N -->|no| X{"extension is<br/>.pem · .key · .p12 · .pfx?"}:::q
    X -->|yes| B3["exit 2 · key/certificate file"]:::bad
    X -->|no| OK
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef bad fill:#fecaca,stroke:#991b1b,color:#450a0a
```

This complements the `Read(...)` denies: together, Claude can neither **see** nor **write** secrets through its file tools.

### 5.7 `format_file.py` (PostToolUse · Write|Edit)

```mermaid
flowchart LR
    IN(["file_path"]):::n --> E{"file exists?"}:::q
    E -->|no| Z["exit 0"]:::ok
    E -->|yes| M{"extension in<br/>FORMATTERS?"}:::q
    M -->|no| Z
    M -->|yes| W{"formatter binary<br/>on PATH?"}:::q
    W -->|no| Z
    W -->|yes| RUN["run formatter on the file<br/>prettier · ruff · gofmt · rustfmt · dotnet format"]:::gov
    RUN --> Z
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
```

Always exits 0: formatting is a convenience, never a gate. Prettier runs via `npx --no-install`, so it never downloads a package on the fly.

### 5.8 `audit_log.py` (PostToolUse · `*`)

Appends one JSON line per tool call to `.claude/logs/audit.jsonl` (gitignored):

```json
{"ts": "2026-12-03T18:42:07", "session": "6f1c…", "tool": "Bash", "input": "{'command': 'pnpm test'}"}
```

Inputs are truncated to 500 characters. Use it to answer "what did Claude actually run?" after the fact, e.g. `grep '"Bash"' .claude/logs/audit.jsonl | tail`.

### 5.9 `tests_must_pass.py` (Stop)

```mermaid
stateDiagram-v2
    [*] --> CheckConfig: Claude tries to stop
    CheckConfig --> Allow: no test command set (template default)
    CheckConfig --> CheckRetry: test command configured
    CheckRetry --> Allow: stop_hook_active is true
    CheckRetry --> RunTests: first stop attempt
    RunTests --> Allow: exit code 0
    RunTests --> Block: exit code ≠ 0
    Block --> Working: exit 2 with test output
    Working --> CheckConfig: Claude tries to stop again
    Allow --> [*]: turn ends
```

The `stop_hook_active` check means Claude is sent back **at most once** per stop, so a suite that can't pass on this machine never traps the session in a loop. Point `TEST_CMD` at a **fast** subset (seconds, not minutes); the hook timeout is 300 s.

### 5.10 `test_hooks.py`: the hooks' own test suite

```mermaid
flowchart LR
    T["test_hooks.py"]:::n --> G["18 guard_bash cases<br/>5 allow · 13 block"]:::gov
    T --> P["9 protect_files cases<br/>3 allow · 6 block"]:::gov
    T --> S["4 tests_must_pass cases<br/>disabled · fail · pass · no-loop"]:::gov
    T --> A["audit_log writes JSONL"]:::gov
    T --> F["format_file no-op on missing file"]:::gov
    G & P & S & A & F --> R{"any failure?"}:::q
    R -->|yes| X["exit 1"]:::bad
    R -->|no| O["exit 0"]:::ok
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef bad fill:#fecaca,stroke:#991b1b,color:#450a0a
```

Run `python .claude/hooks/test_hooks.py` after every hook change. Every new pattern gets at least one "should block" and one "should allow" case.

---

## 6. Skills in detail

### 6.1 Progressive disclosure and invocation

```mermaid
flowchart LR
    subgraph ALWAYS["Always in context (~100 tokens each)"]
        D["name + description<br/>from frontmatter"]:::ctx
    end
    subgraph TRIG["Trigger"]
        direction TB
        U["👤 User types /name<br/><i>disable-model-invocation: true</i>"]:::cap
        MM["🧠 Model matches description<br/><i>default</i>"]:::cap
    end
    subgraph BODY["Loaded on trigger"]
        B["SKILL.md body<br/>steps + pointers<br/>ARGUMENTS and injected shell context"]:::ctx
    end
    subgraph DEEP["Loaded only if the body points there"]
        R["references/*.md<br/>scripts/*"]:::loc
    end
    D --> U
    D --> MM
    U --> B
    MM --> B
    B --> R
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

| Skill | Invocation | `allowed-tools` | Arguments | Output |
|---|---|---|---|---|
| `bootstrap` | `/bootstrap` only | (none: normal prompts) | level, default `L1+L2` | Filled-in templates + verification report |
| `commit` | `/commit` only | `git status/diff/add/commit/log` | optional notes | One or more Conventional Commits; never pushes |
| `plan-feature` | `/plan-feature` only | (none) | feature description | `plans/<slug>.md`, then stops |
| `debug-triage` | Model, on bug reports | (none) | n/a | Repro → failing test → fix → verified result |
| `api-conventions` | Model, on API work | (none) | n/a | Conventions applied; loads `references/` on demand |

> `allowed-tools` **pre-approves** those tools while the skill is active (no prompt); it does not restrict other tools. Deny rules and hooks still apply.

### 6.2 `/bootstrap`: adapting the template to a repo

```mermaid
flowchart TB
    S(["/bootstrap L1+L2"]):::cap --> I["Step 0 · Inspect<br/>manifests, lockfiles, CI,<br/>README, existing .claude/"]:::n
    I --> Q{"Anything it<br/>can't detect?"}:::q
    Q -->|yes| ASK["Step 1 · Ask ≤ 3 questions<br/>purpose · off-limits · commit style"]:::warn
    Q -->|no| BUILD
    ASK --> BUILD
    subgraph BUILD["Step 2 · Build"]
        direction TB
        L1["L1: fill CLAUDE.md, rules,<br/>architecture.md, delete unused"]:::ctx
        L2["L2: real commands → allow/ask,<br/>FORMATTERS, fast TEST_CMD"]:::gov
        L3["L3+: adapt api-conventions,<br/>agents' test command"]:::cap
        L1 --> L2 --> L3
    end
    BUILD --> V["Step 3 · Verify"]:::n
    V --> V1{"build/test/lint<br/>commands run?"}:::q
    V1 -->|no| BUILD
    V1 -->|yes| V2{"test_hooks.py<br/>all pass?"}:::q
    V2 -->|no| BUILD
    V2 -->|yes| V3{"no placeholders left<br/>CLAUDE.md ≤ 150 lines<br/>local files gitignored?"}:::q
    V3 -->|no| BUILD
    V3 -->|yes| REP(["Step 4 · Report files + next level<br/>(no commit)"]):::ok
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef warn fill:#fef3c7,stroke:#d97706,color:#451a03
```

### 6.3 `/plan-feature` and `/commit`

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant M as Main agent
    participant E as Explore (built-in)
    participant R as Repo
    participant G as git

    rect rgb(237, 233, 254)
    Note over Dev,R: /plan-feature: think before code
    Dev->>M: /plan-feature refunds for partial orders
    M->>E: find order, payment and refund code
    E-->>M: relevant files + summary
    opt requirements unclear
        M->>Dev: ≤ 5 clarifying questions
        Dev-->>M: answers
    end
    M->>R: write plans/partial-refunds.md<br/>goal · files · test plan · risks
    M-->>Dev: plan ready, waiting for approval
    end

    Dev->>M: approved, implement it
    Note over M,R: implementation (hooks guard + format every edit)

    rect rgb(224, 242, 254)
    Note over Dev,G: /commit: one ritual, no surprises
    Dev->>M: /commit
    M->>G: git status --short, git diff --cached --stat (injected context)
    alt nothing staged
        M->>Dev: what should I stage?
    else staged changes
        M->>G: git diff --cached
        M->>M: group by intent, draft type(scope): summary
        M-->>Dev: show message
        M->>G: git commit (never --no-verify, never push)
    end
    end
```

### 6.4 `debug-triage`

```mermaid
flowchart LR
    R["1 · Reproduce<br/>smallest failing command,<br/>quote real output"]:::n --> I["2 · Isolate<br/>stack trace, git log -p,<br/>bisect, test-runner for noise"]:::cap
    I --> H["3 · Hypothesize<br/>1–2 causes with evidence,<br/>what would disprove it"]:::ctx
    H --> F["4 · Fix<br/>repro → failing test first,<br/>then smallest change"]:::exe
    F --> V["5 · Verify<br/>repro + new test + suite"]:::ok
    V -->|still failing| H
    V --> C["6 · Close the loop<br/>rule? test? hook?"]:::gov
    R -->|"no repro"| ASK["ask for one,<br/>don't guess"]:::warn
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef warn fill:#fef3c7,stroke:#d97706,color:#451a03
```

---

## 7. Sub-agents in detail

### 7.1 Context isolation

A sub-agent is a fresh Claude instance with its own context window, its own system prompt (the agent file's body) and a restricted tool list. It receives a task from the main agent and returns **only its final message**.

```mermaid
flowchart LR
    subgraph MAIN["Main context window"]
        direction TB
        MC["CLAUDE.md · conversation ·<br/>plan · edits so far"]:::ctx
        TASK["Task tool call:<br/>'run tests, diagnose failures'"]:::cap
        SUM["← 'All 214 pass' or<br/>3 diagnosed failures"]:::ok
    end
    subgraph SUB["test-runner context window (discarded after)"]
        direction TB
        SP["System prompt =<br/>agent body"]:::cap
        CMD2["CLAUDE.md<br/>(project memory)"]:::ctx
        WORK["pnpm test output<br/>(5,000 lines)<br/>Read/Grep of failing files"]:::loc
        FINAL["Final message"]:::ok
        SP --> WORK
        CMD2 --> WORK
        WORK --> FINAL
    end
    TASK --> SUB
    FINAL --> SUM
    GOVN["Hooks + permission rules<br/>apply to every sub-agent tool call"]:::gov
    GOVN -.-> SUB
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
```

### 7.2 Agent specifications

| | `code-reviewer` | `test-runner` | `Explore` (built-in) | `Plan` (built-in) |
|---|---|---|---|---|
| **Purpose** | Review the diff before commit | Run tests, diagnose failures | Search the codebase | Design an implementation plan |
| **Mode** | Read-only | Execution | Read-only | Read-only |
| **Tools** | Read, Grep, Glob, Bash | Read, Grep, Glob, Bash | Read-only set | Read-only set |
| **Bash use** | Read-only git only (by instruction) | Test command only (by instruction) | n/a | n/a |
| **Model** | `sonnet` (judgement) | `haiku` (cheap, fast) | managed by Claude Code | managed by Claude Code |
| **Triggered** | "Use proactively after a feature is implemented and before committing" | "Use when tests need running or are failing" | Wide searches | Plan mode |
| **Input** | The working-tree diff | The test command from CLAUDE.md | A search question | A feature goal |
| **Output contract** | ≤ 10 findings ranked: bugs (file:line + failing scenario) → missing tests → convention violations; or "No blocking issues" | "All N tests pass", or per failure: name, assertion, likely cause (file:line), suggested fix | Files + summary | Step-by-step plan |
| **Must never** | Edit files | Paste full logs; modify source | Edit | Edit |
| **Also used by** | CI (`claude-review.yml`) | `debug-triage` skill | `/plan-feature` | n/a |

> The `tools` field takes plain tool names; patterns like `Bash(git diff:*)` aren't supported there. That's why both custom agents have `Bash` plus a behavioural instruction, and why the **guard hook is what actually enforces** the read-only intent for destructive commands.

### 7.3 Agent topologies

```mermaid
flowchart TB
    subgraph SINGLE["Single delegation"]
        direction LR
        M1["Main"]:::cap --> TR1["test-runner"]:::cap --> M1b["Main"]:::cap
    end
    subgraph PIPE["Pipeline (daily rhythm)"]
        direction LR
        PL["Plan / Explore"]:::cap --> IM["Main implements"]:::cap --> TR2["test-runner"]:::cap --> CR2["code-reviewer"]:::cap --> CO["/commit"]:::cap
    end
    subgraph PAR["Parallel experts (extension)"]
        direction LR
        M3["Main"]:::cap --> S1["security-reviewer"]:::loc
        M3 --> S2["perf-reviewer"]:::loc
        M3 --> S3["code-reviewer"]:::cap
        S1 & S2 & S3 --> AGG["Main aggregates"]:::cap
    end
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef loc fill:#f1f5f9,stroke:#64748b,stroke-dasharray: 4 3,color:#0f172a
```

Dashed boxes are agents you might add; they aren't in the template. Sub-agents cost tokens (each starts with a fresh context), so use them for noisy or parallel work, not every small lookup.

---

## 8. Orchestration: how the pieces work together

A complete feature, from idea to commit, with every component involved:

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant Main as Main agent
    participant Ctx as Context (CLAUDE.md, rules, skills)
    participant Hooks as Hooks + permissions
    participant Exp as Explore
    participant TR as test-runner
    participant CR as code-reviewer
    participant Git as git

    Dev->>Main: /plan-feature export orders as CSV
    Ctx-->>Main: plan-feature body + CLAUDE.md
    Main->>Exp: where are orders serialised?
    Exp-->>Main: src/orders/*, tests/orders/*
    Main-->>Dev: plans/orders-csv.md (wait)
    Dev->>Main: approved

    loop each change
        Main->>Hooks: Edit src/orders/csv.ts
        Hooks-->>Main: protect_files ✓ · permitted ✓
        Note right of Hooks: PostToolUse: format_file, audit_log
        Ctx-->>Main: rules/testing.md loads on tests/**
    end

    Main->>TR: run the suite
    TR->>Hooks: Bash pnpm test (guard ✓, allow ✓)
    TR-->>Main: 1 failure: csv.test.ts:42 quoting
    Main->>Hooks: Edit fix
    Main->>TR: run again
    TR-->>Main: All 220 tests pass

    Main->>CR: review the diff
    CR->>Hooks: Bash git diff (guard ✓, allow ✓)
    CR-->>Main: No blocking issues

    Main->>Hooks: Stop → tests_must_pass
    Hooks-->>Main: exit 0
    Main-->>Dev: done, with test + review evidence
    Dev->>Main: /commit
    Main->>Git: feat(orders): export orders as CSV
```

### 8.1 The improvement loop

The harness is meant to grow from real mistakes. Every repeated correction gets a permanent home:

```mermaid
flowchart LR
    MIS(["Claude gets something<br/>wrong twice"]):::warn --> KIND{"What kind<br/>of fix?"}:::q
    KIND -->|"a fact it didn't know"| F1["CLAUDE.md<br/>or a path-scoped rule"]:::ctx
    KIND -->|"a workflow it fumbled"| F2["New skill<br/>(model- or user-invoked)"]:::cap
    KIND -->|"noisy work polluting context"| F3["New sub-agent"]:::cap
    KIND -->|"something that must never happen"| F4["Hook or deny rule<br/>+ test_hooks case"]:::gov
    KIND -->|"data it couldn't see"| F5["MCP server (vetted)"]:::cap
    F1 & F2 & F3 & F4 & F5 --> PR(["Commit → whole team inherits it"]):::ok
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef warn fill:#fef3c7,stroke:#d97706,color:#451a03
```

---

## 9. External integration (MCP)

MCP servers are disabled until you rename `.mcp.json.example` to `.mcp.json`. Each enabled server adds its tool schemas to tier-0 context, so fewer is better.

```mermaid
flowchart LR
    subgraph LOCAL["Your machine"]
        direction TB
        ENV["Environment<br/>GITHUB_PERSONAL_ACCESS_TOKEN"]:::loc
        CFG[".mcp.json<br/>Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}"]:::cap
        CC["Claude Code"]:::cap
        GOVM["Hooks + permissions<br/>(MCP tools match as mcp__server__tool)"]:::gov
        ENV -->|"expanded at runtime,<br/>never stored in the file"| CFG
        CFG --> CC
        CC --> GOVM
    end
    subgraph REMOTE["External"]
        SRV["MCP server<br/>e.g. GitHub"]:::ext
    end
    GOVM -->|"tool call"| SRV
    SRV -->|"⚠️ untrusted data"| CC
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef ext fill:#ffffff,stroke:#0f172a,color:#0f172a
```

**Vetting checklist before enabling a server:** who publishes it · pinned version · least-scoped token · secrets only in env vars · only the tools you need (deny the rest with `mcp__server__tool` rules) · treat everything it returns as data, never instructions.

---

## 10. Headless CI review

`claude-review.yml` runs the same harness (CLAUDE.md, rules, `code-reviewer`, hooks) unattended on every PR from the same repository.

```mermaid
sequenceDiagram
    autonumber
    actor Author as PR author
    participant GH as GitHub
    participant Run as Actions runner
    participant Act as claude-code-action
    participant CC as Claude Code (headless)
    participant CR as code-reviewer

    Author->>GH: open / push to PR
    GH->>Run: pull_request event
    Run->>Run: same-repo check<br/>(fork PRs skipped)
    Run->>Run: checkout, fetch-depth 0
    Run->>Act: prompt + ANTHROPIC_API_KEY secret
    Act->>CC: --max-turns 10 --max-budget-usd 2<br/>--model claude-sonnet-5-5
    CC->>CC: load CLAUDE.md, rules, hooks
    CC->>CR: review this PR's diff
    CR-->>CC: ranked findings
    CC->>GH: one summary comment
    Note over Run,CC: hard stop at 15 min, 10 turns or $2,<br/>whichever comes first
```

```mermaid
flowchart TB
    subgraph TRUST["Trusted"]
        WF["Workflow file<br/>(main branch)"]:::exe
        SEC["ANTHROPIC_API_KEY<br/>repo secret"]:::gov
        HAR["Harness config<br/>CLAUDE.md, hooks"]:::ctx
    end
    subgraph UNTRUSTED["Untrusted input"]
        PRT["PR title & description"]:::bad
        CODE["Changed code & comments"]:::bad
    end
    subgraph LIMITS["Blast-radius limits"]
        L1["permissions: contents read,<br/>pull-requests write"]:::gov
        L2["fork PRs skipped"]:::gov
        L3["turn, budget, timeout caps"]:::gov
        L4["prompt: treat PR text as data,<br/>never push"]:::gov
        L5["no --dangerously-skip-permissions"]:::gov
    end
    UNTRUSTED -->|"may contain prompt injection"| LIMITS
    TRUST --> LIMITS
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef bad fill:#fecaca,stroke:#991b1b,color:#450a0a
```

Local headless equivalent:

```bash
claude -p "Review the staged diff for bugs; output JSON {findings:[...]}" \
  --output-format json --max-turns 5 --max-budget-usd 1
```

Don't add `--bare`: it skips `CLAUDE.md`, hooks and MCP, i.e. the whole harness.

---

## 11. Security model

### 11.1 Defence in depth

No single layer is a wall. Each one catches what the previous one misses.

```mermaid
flowchart TB
    THREAT(["Risky action proposed"]):::bad
    L1["① CLAUDE.md Boundaries<br/><i>advisory: the model usually doesn't try</i>"]:::ctx
    L2["② PreToolUse hooks<br/><i>whole-command-line patterns,<br/>file-path protection</i>"]:::gov
    L3["③ deny rules<br/><i>prefix match, Read denies cover cat etc.</i>"]:::gov
    L4["④ ask rules + permission mode<br/><i>a human approves</i>"]:::warn
    L5["⑤ /sandbox<br/><i>OS-level filesystem + network confinement</i>"]:::exe
    L6["⑥ Outside Claude<br/><i>git hooks, secret scanning,<br/>branch protection, CI</i>"]:::loc
    THREAT --> L1 --> L2 --> L3 --> L4 --> L5 --> L6
    classDef bad fill:#fecaca,stroke:#991b1b,color:#450a0a
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef warn fill:#fef3c7,stroke:#d97706,color:#451a03
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

### 11.2 Threat → control matrix

| Threat | Primary control | Backup control | Residual risk |
|---|---|---|---|
| Claude reads `.env` / keys | `Read(...)` deny rules | `guard_bash` `.env` pattern | Secrets in other file names; use a `secrets/` dir |
| Claude writes or overwrites secrets | `protect_files.py` | n/a | Shell writes (`echo > .env`); use sandbox |
| `rm -rf` | `guard_bash.py` | `Bash(rm -rf:*)` deny | Script files, `find -delete`, other languages |
| Force push / history rewrite | `guard_bash.py` | deny rules + `ask` on all pushes | Branch protection on the remote |
| Skipping git hooks | `guard_bash` `--no-verify` | `/commit` instructions | `git -c core.hooksPath=…` |
| `curl … \| sh` supply chain | `guard_bash.py` | `/sandbox` network allowlist | Download-then-run in two steps |
| Destructive SQL | `guard_bash` (upper-case) | n/a | Lower-case SQL, ORM calls; use a read-only DB user |
| "Done" with failing tests | `tests_must_pass.py` | `test-runner` + `code-reviewer` | Only the configured fast subset is checked |
| Prompt injection via PR / MCP data | CI prompt + read-only permissions | Fork PRs skipped, no write token for pushes | Comment spam within the PR |
| Runaway CI spend | `--max-budget-usd 2` | `--max-turns 10`, 15-min timeout | n/a |
| Security hooks silently not running | `"onFailure": "block"` on `guard_bash` and `protect_files` | `test_hooks.py`, `audit_log` gaps | Claude Code older than 2.1.295 ignores `onFailure` and fails open |

---

## 12. Maturity ladder and bootstrap

```mermaid
flowchart LR
    L1["<b>L1 · Memory</b><br/>CLAUDE.md · rules ·<br/>.gitignore · docs/"]:::l1
    L2["<b>L2 · Guardrails</b><br/>settings.json ·<br/>5 hooks + self-test"]:::l2
    L3["<b>L3 · Know-how</b><br/>/commit · /plan-feature ·<br/>/bootstrap · debug-triage ·<br/>api-conventions"]:::l3
    L4["<b>L4 · Delegation</b><br/>code-reviewer ·<br/>test-runner"]:::l4
    L5["<b>L5 · Integration</b><br/>.mcp.json"]:::l5
    L6["<b>L6 · Automation</b><br/>claude-review.yml"]:::l6
    L1 --> L2 --> L3 --> L4 --> L5 --> L6
    L1 -.- D1["Done when: a fresh session uses<br/>the right tooling unprompted"]:::n
    L2 -.- D2["Done when: rm -rf, .env reads,<br/>force-push blocked, edits formatted"]:::n
    L3 -.- D3["Done when: skills fire at the<br/>right moments and only then"]:::n
    L4 -.- D4["Done when: tests and reviews<br/>come back as summaries"]:::n
    L5 -.- D5["Done when: only vetted servers,<br/>only needed tools"]:::n
    L6 -.- D6["Done when: PRs reviewed<br/>automatically within caps"]:::n
    classDef l1 fill:#e0f2fe,stroke:#0284c7
    classDef l2 fill:#fee2e2,stroke:#dc2626
    classDef l3 fill:#ede9fe,stroke:#7c3aed
    classDef l4 fill:#fae8ff,stroke:#a21caf
    classDef l5 fill:#fef3c7,stroke:#d97706
    classDef l6 fill:#dcfce7,stroke:#16a34a
    classDef n fill:#f8fafc,stroke:#94a3b8,color:#334155
```

The template ships **all six levels**, but in a safe state: L1 has placeholders, the Stop gate is off, MCP is an `.example`, and CI needs a secret before it does anything. `/bootstrap` activates L1 + L2 by default; activate the rest as the need appears. **L1 + L2 + `/commit`** delivers about 80% of the value.

---

## 13. Extending the harness

### 13.1 Choosing the right mechanism

```mermaid
flowchart TD
    Q{"What do you need?"}:::q
    Q -->|"Project facts every session"| A["CLAUDE.md<br/>(keep ≤ 150 lines)"]:::ctx
    Q -->|"Conventions for one area of the code"| R["Rule with paths:<br/>.claude/rules/x.md"]:::ctx
    Q -->|"Expertise Claude should pick up itself"| B["Skill (model-invoked)<br/>.claude/skills/x/SKILL.md"]:::ctx
    Q -->|"A ritual only I start"| C["Skill with<br/>disable-model-invocation: true"]:::cap
    Q -->|"Big, noisy or parallel work"| D["Sub-agent<br/>.claude/agents/x.md"]:::cap
    Q -->|"Must always / never happen"| E["Hook + test_hooks case,<br/>or deny rule"]:::gov
    Q -->|"Live external data"| F["MCP server in .mcp.json"]:::cap
    Q -->|"Run with no human"| G["Headless -p / CI workflow"]:::exe
    Q -->|"Share across repos"| H["Package as a plugin"]:::loc
    classDef q fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef ctx fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef cap fill:#ede9fe,stroke:#7c3aed,color:#2e1065
    classDef gov fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef exe fill:#dcfce7,stroke:#16a34a,color:#052e16
    classDef loc fill:#f1f5f9,stroke:#64748b,color:#0f172a
```

### 13.2 Recipes

**Add a hook**
1. Write `.claude/hooks/<name>.py`: read stdin JSON, exit 0 to allow, exit 2 with a stderr reason to block. Tolerate malformed input.
2. Register it in `.claude/settings.json` under the right event and `matcher`, with `$CLAUDE_PROJECT_DIR` in the path and a `timeout`.
3. Add allow *and* block cases to `test_hooks.py`; run it.
4. Restart Claude Code (or open `/hooks`) so the new configuration is picked up.

**Add a skill**
1. Create `.claude/skills/<name>/SKILL.md` with `name` and a `description` that states *what*, *when* (trigger phrases) and *when not*.
2. Add `disable-model-invocation: true` if only you should start it.
3. Keep the body a router: steps plus pointers to `references/`. Under 500 lines.
4. Test triggering: ask for the task in three different phrasings; adjust the description until it fires on all of them and not on near-misses.

**Add a sub-agent**
1. Check that `Explore` or `Plan` doesn't already do it.
2. Create `.claude/agents/<name>.md` with `name`, `description` ("Use when…"), a minimal `tools` list and the cheapest `model` that does the job.
3. In the body, define the **output contract** (format, maximum length) and the "never" list.

---

## 14. Troubleshooting

```mermaid
flowchart TD
    S(["Claude misbehaves"]):::warn --> Q1{"Is the instruction<br/>actually loaded?"}:::q
    Q1 -->|"not sure"| A1["/memory: which files are loaded?<br/>Check the rule's paths globs"]:::n
    Q1 -->|yes| Q2{"Do two instructions<br/>conflict?"}:::q
    Q2 -->|yes| A2["Make one authoritative,<br/>delete the other"]:::n
    Q2 -->|no| Q3{"Skill fired wrongly,<br/>or not at all?"}:::q
    Q3 -->|yes| A3["Sharpen its description:<br/>triggers + 'not for…'"]:::n
    Q3 -->|no| Q4{"Long, polluted<br/>session?"}:::q
    Q4 -->|yes| A4["/clear and restate,<br/>or /compact with a focus hint"]:::n
    Q4 -->|no| Q5{"A hook didn't<br/>fire or misfired?"}:::q
    Q5 -->|yes| A5["/hooks to list them,<br/>python test_hooks.py,<br/>is python on PATH?"]:::n
    Q5 -->|no| A6["claude --debug,<br/>read .claude/logs/audit.jsonl"]:::n
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#082f49
    classDef n fill:#f8fafc,stroke:#0f172a,color:#0f172a
    classDef warn fill:#fef3c7,stroke:#d97706,color:#451a03
```

| Symptom | Likely cause | Fix |
|---|---|---|
| Every Bash call and every edit is blocked | `python` not on PATH (or a guard script crashes), and the guards fail closed | Install Python 3; run `python .claude/hooks/test_hooks.py`; `claude --debug` shows the hook error |
| Hooks never block anything | Claude Code older than 2.1.295 with no Python: guards fail open | Update Claude Code (`claude update`) and install Python 3 |
| Hook works at repo root, fails in subfolders | Relative script path | Use `"$CLAUDE_PROJECT_DIR/.claude/hooks/…"` |
| Session keeps refusing to finish | Stop gate's test command is slow or can't pass locally | Use a fast unit subset, or set `CLAUDE_STOP_TEST_CMD=""` in `settings.local.json` `env` |
| Edits reformat unexpectedly | `format_file.py` ran a formatter you didn't expect | Edit `FORMATTERS` |
| Rule never applies | `paths` globs don't match (still `<<placeholders>>`?) | Run `/bootstrap`, or fix the globs |
| Too many permission prompts | Repo commands missing from `allow` | Add exact command prefixes to `permissions.allow` |
| CI review never runs | PR from a fork, or no `ANTHROPIC_API_KEY` secret | Expected for forks; add the secret |

---

## 15. Known limitations

- **Python is a hard requirement.** `guard_bash` and `protect_files` fail closed (`"onFailure": "block"`), so on a machine without `python` on PATH Claude can't run any shell command or edit any file in this repo. That's deliberate: a missing guard should be loud. The other hooks still fail open, and Claude Code older than 2.1.295 ignores `onFailure`, so the guards fail open there too.
- **Pattern matching isn't parsing.** `guard_bash.py` catches common phrasings, not every possible one (script files, other languages, `find -delete`). Use `/sandbox` for real confinement.
- **Agent tool lists are coarse.** `Bash` can't be restricted to specific commands in an agent's `tools`; read-only intent relies on instructions plus the guard hook.
- **`protect_files.py` covers Claude's file tools only.** A shell redirect (`echo x > .env`) bypasses it; pair with the sandbox and with secret scanning on commit and in CI.
- **The Stop gate checks only what `TEST_CMD` runs.** It is a fast smoke check, not a replacement for CI.
- **Model-invoked components are probabilistic.** Skills and sub-agent delegation depend on description matching; anything that must happen belongs in a hook.
