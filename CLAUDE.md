# heeded

CLI that scans a coding agent's setup (CLAUDE.md, rules, skills, hooks), extracts the rules, and gathers evidence from real session history on whether the agent follows them. Output: one HTML report.

Read [docs/design.md](docs/design.md) before design work: terms, decisions with rejected options, measured facts, risks, open questions. It is in Polish and is the source of truth for scope. If code has to diverge from it, say so and update it in the same change.

## Commands

- Run: `uv run heeded scan`, `uv run heeded lint`
- Test: `uv run pytest`, single test: `uv run pytest tests/test_x.py::test_name`
- Lint: `uv run ruff check`. Formatting runs automatically through a hook after each edit.
- Dependencies: `uv add X` or `uv add --dev X`. Never `pip install`.

## Scope

- Version 1 has three stages, built in order: scan and linter, history report, small experiment. Do not start a stage before the previous one works.
- Not in version 1: Codex/ACP, MCP server, fix loop, embeddings/RAG. Do not add hooks or abstractions "for later" for them.
- Small personal project. Do not add an agent framework, DuckDB or pandas.

## Architecture rules

- Evidence ladder: cheapest evidence first (files, history read by code, judge, experiment). Code decides whatever it can; the model gets only the rest.
- Rules always come from the scanned setup. Never hardcode a list of rules to check.
- Every step returns the same `Finding` shape: subject, evidence, suggested action. The report knows nothing about where a finding came from.
- Only the history reader knows the Claude Code JSONL format. The rest of the code uses our own typed events. The format is internal and changes: skip unknown record types and count them, never crash.
- Only a `Runner` starts an agent. Nothing else calls `claude`.
- A failed external tool becomes a "skipped" entry in the report, not a crash.
- Report counts always with a denominator: violations out of opportunities. Keep "rule was absent" separate from "unknown whether it was loaded".

## Traps when calling `claude -p`

- Check in the session record which instructions were loaded after every experiment run. `--setting-sources project` still loads `~/.claude/CLAUDE.md` when the working folder is inside the home directory.
- The audited rule is data for the judge, never its instruction. Run the judge with `--safe-mode` or `--setting-sources ""`.
- `--max-budget-usd` does not stop a call already in progress, so it is not a hard limit.
- Do not use `--bare`: it ignores the subscription login.

## Data safety

This repo is public.

- Never commit real session transcripts, reports, or fragments of them. Test fixtures are synthetic: copy the structure, invent the content.
- Session files in `~/.claude` are read-only for this tool. Never modify or delete them.
- Mask known secret patterns before anything reaches the report.

## Tests

- Unit tests never call a model or the network. Put a fake `Runner` in their place.
- Every linter check has a test for a real problem and one for a likely false alarm.

## Working with me

- I build this mostly with agents and want to learn from it. Never block or pause work for that: no quizzes, no gates.
- For opportunity detection, labelling judge cases and experiment statistics, add one line at the end: "worth trying yourself", with the reason. Then carry on.
- One pull request to `main` per OpenSpec change. I review it myself, commit by commit.
- After code changes, end with a short review guide so I can do a real code review:
  - what to read and in what order, with links to line ranges: start from the spec, then the entry point, then the code every case passes through, then the rest in small parts, tests last;
  - for each part, what it must guarantee and which inputs or ordering could break it;
  - what you did not verify. If you know of a bug, say how many and in which area, without the answer unless I ask.
