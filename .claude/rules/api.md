---
paths:
  - "<<src/routes/**>>"
  - "<<src/handlers/**>>"
---
# API rules
- One resource per route file.
- Validate every request body at the boundary; never trust client input.
- Errors use the shared error shape; see `.claude/skills/api-conventions/references/errors.md`.
- Every new endpoint gets a test for the happy path and one failure path.
