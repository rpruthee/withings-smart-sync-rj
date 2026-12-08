---
name: debug-triage
description: Systematic bug triage (reproduce, isolate, hypothesize, fix, verify). Use when the user reports a bug, a failing test, an error message or a stack trace, or says something "doesn't work". Not for new features.
---
# Debug triage

1. **Reproduce.** Find or write the smallest command or test that shows the failure. Run it and quote the real output. No repro means you ask for one; don't guess.
2. **Isolate.** Narrow to the smallest code path: read the stack trace, bisect with logs or `git log -p` / `git bisect` on the suspect files. Delegate noisy test runs to the `test-runner` agent.
3. **Hypothesize.** State one or two causes, each with the evidence for it. Pick the most likely and say what would disprove it.
4. **Fix.** First turn the repro into a failing test, then make the smallest change that makes it pass. Fix the cause, not the symptom.
5. **Verify.** Run the repro, the new test, and the surrounding suite. Report the real results.
6. **Close the loop.** If this bug class could recur, suggest where the guard belongs: a rule, a test, or a hook.
