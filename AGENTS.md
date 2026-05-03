# Project Agent Guidance

This project has project-local Superpowers skills installed under `.codex/skills`.

When work involves several independent review or implementation domains, prefer the Superpowers parallel-agent skills:

- `dispatching-parallel-agents`: use when 2+ independent review/debugging tasks can run without shared write state.
- `subagent-driven-development`: use for an implementation plan with mostly independent tasks, with spec-compliance review before code-quality review.
- `requesting-code-review`: use after meaningful implementation or before merging a batch of changes.
- `verification-before-completion`: use before claiming a task is complete.

For Ralph or Codex validation work:

- Split independent stories or independent review dimensions into bounded lanes when the runtime supports subagents.
- Do not run multiple implementation agents against the same files unless a coordinator explicitly owns conflict resolution.
- If subagents are unavailable in the current runtime, perform the same checks sequentially and record that limitation.
- Treat mock-content coverage, user-flow continuity, state persistence, and visual consistency as separate review dimensions when they can be checked independently.

