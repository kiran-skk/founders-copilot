# Founder's Copilot — Working Rules

These rules govern how work proceeds in this repository from Milestone 1 onward. They override default behavior for this project.

## Architecture Freeze

The architecture defined in `docs/architecture.md` and `docs/ARCHITECTURE_DECISIONS.md` (Phases 1-6) is frozen. Do not redesign, rename, or restructure components unless the user explicitly approves a new Architecture Decision Record. From this point forward, optimize implementation, not architecture.

Implement exactly what exists in the architecture. If implementation reveals an architectural issue, stop and propose an ADR — do not silently redesign or work around it in code.

## Runnable-at-all-times rule

Every completed milestone must leave the repository in a runnable state:
- No partial implementations
- No broken imports
- No placeholder modules that prevent execution

## Definition of Done

Before declaring any milestone or task complete, verify:

- [ ] Code builds successfully
- [ ] `ruff check .` passes
- [ ] `mypy src` passes (strict mode)
- [ ] Unit tests for the milestone pass
- [ ] No TODO placeholders
- [ ] README updated (if behavior changed)
- [ ] Architecture documentation updated (if needed)
- [ ] No dead code introduced

## Commit Discipline

After every completed milestone, before continuing to the next one:

1. Summarize what changed
2. List files created
3. List files modified
4. Explain why
5. Suggest a git commit message

Then stop and wait for explicit approval before continuing.

## Reference docs

- `docs/architecture.md` — system architecture
- `docs/ARCHITECTURE_DECISIONS.md` — ADR-001 through ADR-013
- `docs/roadmap.md` — Milestones 1-12
