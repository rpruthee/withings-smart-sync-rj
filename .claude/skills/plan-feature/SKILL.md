---
name: plan-feature
description: Plan a feature before writing any code. Writes plans/<slug>.md and stops for approval.
disable-model-invocation: true
argument-hint: "<feature description>"
---
Plan the feature: $ARGUMENTS

1. Read CLAUDE.md and the relevant code. Search, don't read everything; delegate wide searches to the Explore agent.
2. If requirements are unclear, interview me first: at most 5 short questions.
3. Write `plans/<short-slug>.md` with:
   - **Goal**: one paragraph, including what is out of scope.
   - **Files to change**: path and a one-line reason each.
   - **Test plan**: the exact commands or checks that will prove it works.
   - **Risks** and **open questions**.
4. Stop and wait for my approval. Do not edit source code.
