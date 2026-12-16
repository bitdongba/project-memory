# Project Memory

[简体中文](README.zh-CN.md)

Project Memory keeps requirements, decisions, handoffs and history in local Markdown. Codex, Claude Code and Antigravity can share the same `.planning/` records. Recheck changeable facts against primary evidence.

Version `0.3.0` adds Antigravity support, checks for stale next actions
and a read-only search helper. Existing schema 1 projects remain usable.
Upgrading the skill leaves project files and the optional ruleset 1 unchanged.

## What it does

- Creates or migrates a project memory without replacing existing documentation wholesale.
- Separates verified facts, user decisions, assumptions, and open questions.
- Keeps stable context, current handoff state, and chronological history in different documents.
- Offers an opt-in ruleset that routes proposed memory writes through the
  project's typed document index and reports health findings as `ERROR`,
  `REVIEW`, `WARNING`, or `NOTICE`.
- Compares heuristic health debt with an explicitly reviewed baseline without
  auto-writing, refreshing, or weakening that baseline.
- Preserves exact constraints, including negative requirements, ordering guarantees, numerical defaults, and acceptance criteria.
- Uses focused clarification only when ambiguity materially affects scope, risk, cost, workflow, architecture, or acceptance.
- Captures reusable experience only after the user reviews each candidate.
- Supports governed evolution through evidence-backed, reversible trials in the current project; the user decides what is tried and adopted.
- Checks the current plan before resuming and reconciles substantive decisions at handoff, even if no code changed.
- Follows aliases and dated records for historical questions. Reports gaps when only some sources could be searched.

Project Memory treats `.planning/` as the durable authority for human intent. It does not treat documentation as a substitute for code, configuration, tests, command output, data, policies, or other primary evidence.

## Safety and privacy

The skill ships without lifecycle hooks, background services, telemetry, MCP servers or an updater. The Antigravity plugin includes a short rule for projects already using Project Memory. The local validator, router and search helper run on demand. The host may send selected content to a model. Limit access to the necessary files.

Within the authorized scope the skill may read project files and maintain the project's canonical records and applicable `AGENTS.md`, `CLAUDE.md` or `GEMINI.md` entries. A plugin installation grants no additional authority.

Do not store secrets in project memory. Prefer repository-relative paths and redacted references. Review `.planning/` before committing it because requirements, collaboration preferences, commands, and local paths may still be sensitive even when they are not credentials. See [SECURITY.md](SECURITY.md) for reporting and data-handling guidance.

## Repository layout

```text
.
├── .codex-plugin/plugin.json
├── .claude-plugin/plugin.json
├── .antigravity-plugin/plugin.json
├── rules/AGENTS.md                  # portable Antigravity plugin rule
├── docs/                            # detailed human workflow guides
└── skills/
    └── project-memory/
        ├── SKILL.md
        ├── agents/openai.yaml
        ├── references/              # focused templates, migration, entry, and evolution rules
        └── scripts/                 # deterministic validation helpers
```

The repository root is the plugin package. `skills/project-memory/` is also the
standalone skill. Human documentation remains at the repository root or under
`docs/` and is not copied into the standalone skill.

## Installation

Choose either plugin installation or standalone installation for a given host. Installing both can expose the same skill twice.

### Codex plugin

The recommended distribution is the native plugin package at this repository root. For local testing, ask Codex's built-in plugin creator to create a personal marketplace entry for the existing checkout. This is a marketplace operation, not a request to scaffold or rewrite the plugin:

```text
Use $plugin-creator to register the existing plugin checkout at /absolute/path/to/project-memory in my personal marketplace for local testing. Preserve the checkout and do not scaffold or overwrite the plugin.
```

Refresh Codex, install **Project Memory** from that marketplace, and start a new task. When a published repository or organization marketplace contains the plugin listing, add that marketplace and install from the `/plugins` browser:

```bash
codex plugin marketplace add <owner>/<repository>
```

The GitHub shorthand works only for a repository that contains a valid marketplace catalog; the plugin manifest alone is not such a catalog. See the official [Codex plugin documentation](https://developers.openai.com/plugins/) for marketplace and installation behavior.

### Claude Code plugin

To test a local checkout as a plugin:

```bash
claude --plugin-dir /absolute/path/to/project-memory
```

For a persistent managed installation, add the repository through a Claude Code marketplace and install its `project-memory` listing. Start a new Claude Code session after installation. See the official [Claude Code plugin documentation](https://code.claude.com/docs/en/plugins) for marketplace setup.

### Antigravity plugin

Use the **Antigravity plugin ZIP** from a release that includes it, or build
the archives locally. Extract its `project-memory/` directory under
`.agents/plugins/` in the target project or `~/.gemini/config/plugins/` for
your account. The extracted root contains `plugin.json`, `rules/AGENTS.md`,
`skills/project-memory/` and `LICENSE`. Inspect any existing installation or
personal reminder before replacing it.

Start a fresh session. In the CLI, `agy plugin list --json` should show one
enabled skill and one rule for this plugin. Prefer a shared `AGENTS.md`
with Codex. Antigravity-only projects can retain their `GEMINI.md` entry.
A plugin rule helps locate a named subproject from a parent workspace.
It does not create project memory or edit global rules.

### Standalone skill

From the repository root, install only `skills/project-memory/`.

Codex user scope:

```bash
mkdir -p "$HOME/.agents/skills"
cp -R skills/project-memory "$HOME/.agents/skills/"
```

`$HOME/.agents/skills/project-memory/` is the current Codex user-scope location. Codex also discovers repository-scoped skills under `.agents/skills/` from the working directory up to the repository root.

Claude Code user scope:

```bash
mkdir -p "$HOME/.claude/skills"
cp -R skills/project-memory "$HOME/.claude/skills/"
```

For a Claude Code project-scoped installation, copy the folder to `.claude/skills/project-memory/` in that project. Review any existing installation before copying an update so local customizations are not overwritten.

For the standalone Antigravity skill, place `project-memory/` under
`.agents/skills/` or `~/.gemini/config/skills/`. The standalone package
contains no plugin rule. Select the skill explicitly if needed.

Review updates before replacing an installed copy.

## Usage

Ask for the outcome in ordinary language. Codex can also invoke the skill as `$project-memory`; invocation syntax in Claude Code depends on whether it was installed as a plugin or standalone skill.

For the complete human workflow—including the split between genuine new-project initialization and zero-write, item-approved migration—see [New and existing project workflows](docs/workflows.md).

Choose the route before allowing writes:

- A genuinely new long-lived project: read-only preflight, then minimal
  initialization under the explicit request.
- Any project with existing requirements, decisions, handoff, experience,
  equivalent project-memory host rules, or an older/foreign memory convention:
  zero-write audit, numbered proposal, item-by-item approval, then approved
  execution.
- A one-off task that needs no durable context: do not initialize Project Memory.

Initialize a genuinely new long-lived project:

```text
Use Project Memory to initialize durable project context here. Start with a read-only preflight. If existing material already serves project-memory roles, switch to a migration audit and stop before writing; otherwise create only the minimum populated structure.
```

Audit an existing project before migration:

```text
Use Project Memory to audit this project's current documentation without writing. Map canonical documents, conflicts, stale claims, missing entry rules, and the smallest safe migration.
```

Apply an approved migration:

```text
Apply MIG-01 and MIG-03 from Project Memory plan PM-MIG-example revision 1 exactly as approved. Do not apply other items or change other files. Re-check the approved baseline first, then report the actual diff and validation evidence.
```

### Continue work or look up a decision

Ask “What is still open? Check the plan against the last outcome before
continuing.” A current task that links to a checked plan item can produce a
[handoff warning](skills/project-memory/references/health.md#handoff-checks).
Only the user and current evidence can resolve a contradiction.

For “What was approved last spring, and does it still apply?”, follow the
[lookup guide](skills/project-memory/references/recall.md). To try a bounded
search on the synthetic library example from the repository root, run

```bash
python3 -B skills/project-memory/scripts/search_project_memory.py \
  tests/fixtures/continuity/library --file records/h1.txt --file records/h2.txt \
  --term KITE --term 借期 --format json
```

The helper prints locations and coverage, without excerpts. An incomplete
search exits with code 2 even if other files matched. A complete search exits
with 0 for matches or 1 for no matches in the named files.

### Optional ruleset-1 health contract

Schema and ruleset versions are independent. A schema-1 project with no
ruleset remains valid and is not upgraded when the Skill is installed or
updated. Enabling ruleset 1 is an existing-project migration: the context
declaration, typed role index, conflicting maintenance instructions, and every
applicable `AGENTS.md`, `CLAUDE.md` or `GEMINI.md` marker must be reviewed and approved as
one atomic group.

You can run the read-only health check with or without ruleset 1. Legacy
projects also get handoff warnings and a notice that the ruleset is off.

```bash
python3 skills/project-memory/scripts/validate_project_memory.py \
  /path/to/project --health
python3 skills/project-memory/scripts/validate_project_memory.py \
  /path/to/project --health --format json
```

Use a baseline only after its exact candidate was separately reviewed and
approved:

```bash
python3 skills/project-memory/scripts/validate_project_memory.py \
  /path/to/project --health \
  --baseline .planning/<approved-baseline>.json \
  --baseline-sha256 <approved-sha256> --format json
```

The expected digest is a trust anchor only when the caller pins or protects it
independently of the checked change. Updating a baseline and its digest together
in the same unprotected change does not provide independent enforcement.

Before an authorized memory write, the read-only router can resolve an explicit
statement kind through the project's typed index:

```bash
python3 skills/project-memory/scripts/route_project_memory.py \
  /path/to/project --kind historical-event --format json
```

Router success identifies one canonical destination; it never authorizes a
write. A missing or ambiguous route requires human review. The default
enforcement level is `advisory`; pre-commit hooks, CI workflows, and required
checks are separate changes that need their own `MIG-*` item and approval. See
[Health and ruleset 1](skills/project-memory/references/health.md).

Capture reusable experience:

```text
沉淀一下
```

This starts a review. It does not grant blanket approval: each proposed experience can be confirmed, edited, or skipped.

## Governed evolution

Project Memory does not wake itself on a timer. Reviews happen during a skill
invocation, either at the user's request or when an agreed proactive trigger
is due.

For a new or migrated long-lived project, it asks once whether reviews should follow milestones, run monthly, remain manual, or stay off. No answer means `manual`. Proactive reviews occur only at a natural checkpoint, require enough meaningful evidence, and respect the configured cadence and cooldown.

An explicit request starts a one-time review immediately, including during a
cooldown or in `manual` / `off` mode. It preserves the saved mode and still
requires evidence for candidates and approval for changes. Stable preferences
belong in `context.md`; review dates, prompt history, evidence boundaries, and
trial state have one canonical home in `project-retrospective.md`.

Version 1 of this workflow can apply only a reversible trial to the current project's memory protocol. It cannot change the installed skill, another project, this GitHub repository, a marketplace, or a published release.

During an evolution review, the skill should:

1. Show concrete evidence of recurring friction or a missed case.
2. Separate current-project fixes from reusable-skill ideas, and mark the latter out of scope for this workflow.
3. Present options, a recommendation, compatibility impact, migration needs, and a verification plan.
4. Ask the user to confirm, edit, defer, or reject each material change.
5. Apply only the explicitly approved current-project trial and record its rollback path.
6. Validate the result, gather outcome evidence, and ask separately whether to adopt, adjust, stop, or roll back the trial.

Approval to discuss an improvement is not approval to edit, publish, push, release, or update installed copies. Cross-project review and upstream promotion are outside the V1 workflow; they require a separate maintainer task with separately approved inputs, minimization, and redaction.

Example:

```text
Review this project's Project Memory protocol for governed evolution. Present evidence and alternatives, and do not modify the project until I approve a bounded, reversible trial.
```

## Updating an existing project

Updating the installed plugin or skill does not automatically rewrite projects that used an older version. In each project, run a zero-write audit first, review the numbered `MIG-*` proposal, and approve, modify, reject, or defer items individually. Project Memory should preserve existing conventions such as `CONTEXT.md`, `STATE.md`, `docs/adr/`, or an existing experience library instead of creating competing copies. Under ruleset 1, stable intent and protocol settings stay in `.planning/context.md`; a separate legacy `CONTEXT.md` can remain an indexed topic or linked source.

The same rule applies to ruleset 1: availability is only a `NOTICE`, not
permission to opt in. Do not leave context and host entries at mixed ruleset
versions, and do not create or refresh a health baseline as part of an
unapproved documentation fix.

If you want a protective Git commit or backup before a broad migration, create
it yourself or authorize it separately. Approval of `MIG-*` items does not
implicitly authorize a commit or a new backup path.

## Development

Keep short repository-facing documents at the root and detailed human guides
under `docs/`. Keep only files needed by the agent under
`skills/project-memory/`.

Run the repository tests from the root:

```bash
python3 -B -m unittest discover -s tests -p 'test_*.py'
```

When the project validator is present, run it against a fixture or project root:

```bash
python3 skills/project-memory/scripts/validate_project_memory.py /path/to/project
```

Ruleset-aware health and routing checks are also read-only:

```bash
python3 skills/project-memory/scripts/validate_project_memory.py /path/to/project --health --format json
python3 skills/project-memory/scripts/route_project_memory.py /path/to/project --kind stable-intent --format json
```

Build deterministic archives for the standalone skill and all three plugins.

```bash
python3 scripts/build_release.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) before changing behavior or templates.

## License

[MIT](LICENSE)
