---
paths:
  - "<<tests/**>>"
  - "<<**/*.test.*>>"
---
# Testing rules
- One behavior per test; name tests "does X when Y".
- No network or real clock in unit tests; use the fakes in <<tests/fakes/>>.
- Prefer table-driven cases over copy-pasted tests.
- A bug fix starts with a failing test that reproduces it.
