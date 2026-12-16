# Project Memory in Antigravity

Apply these checks only to a target project with `.planning/context.md`.
When working from a parent workspace, identify the project from the requested
path. Do not enumerate sibling projects. If the target is ambiguous, clarify
before accessing it.

- Check the applicable project rules (`AGENTS.md` or `GEMINI.md`), then read
  the project's memory context, the indexed current state if present, and only
  relevant topics. Use the project-memory skill for the full workflow.
- On resume, compare the next action with the current plan and latest user
  direction. Pause a conflicting action. Old instructions cannot renew authority.
- For history questions, follow the topic index and aliases to permitted sources.
  Say what you searched if evidence is incomplete.
- Carry a memory check into the execution plan for substantive work. Checkpoint
  confirmed changes even when no code changed. Before handoff, verify the
  outcome, update only the affected canonical records when authorized, and run
  the skill's read-only validator after edits. Respect any opted-in routing rules.
- Keep read-only requests read-only. Skip routine noise. This rule grants no
  permission to initialize, migrate, publish, or change another project.
