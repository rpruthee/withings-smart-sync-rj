# <<Project name>>

<!--
  TEMPLATE: replace every <<placeholder>>, delete sections that don't apply,
  and delete this comment. Keep this file under ~150 lines (Anthropic's ceiling is 200).
  For each line ask: "would Claude make a mistake without it?" If not, cut it.
  Fastest path: run /bootstrap in Claude Code and let it fill this in from the repo.
-->

## Why
<<One or two sentences: what this project does and who it is for.>>
Priorities, in order: correctness > readability > performance.

## Stack (do not substitute)
- Language: <<e.g. TypeScript 5, strict mode>>
- Framework: <<e.g. Fastify 4, not Express>>
- Package manager: <<e.g. pnpm; never npm or yarn>>
- Tests: <<e.g. Vitest>> · Lint/format: <<e.g. ESLint + Prettier>>

## Commands
- Install: `<<pnpm install>>`
- Build: `<<pnpm build>>`
- Test all: `<<pnpm test>>` · Single test: `<<pnpm test -- path/to/file>>`
- Lint: `<<pnpm lint>>` · Format: `<<pnpm format>>`

## Layout
- `<<src/>>`: <<app code>>
- `<<tests/>>`: <<tests mirror src/ structure>>
- `docs/`: deeper docs, read on demand (see Pointers)
- `plans/`: feature plans written by `/plan-feature`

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
- How this repo's Claude Code setup works: `docs/claude-code-os.md`
- Path-specific rules live in `.claude/rules/`.
