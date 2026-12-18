# Records Request Agent

An agent that drafts HIPAA right-of-access requests, tracks the deadline, and prepares pushbacks for one patient. The patient approves every outbound message. Legal wording comes from the rule table, not from the model.

This checkout is the project setup only. There is no agent loop yet.

## Toolchain

This project uses its own uv **0.13.17** and Python **3.14.11**. Both live under `.tools/`, which git ignores.

Do not run the `uv` on your PATH for this repo. That binary is 0.10.4 and is what Compliance Copilot uses. `scripts/uv` refuses to run any other version, and it keeps this project's Python and cache out of `~/.local`.

## Setup

From this directory:

```bash
scripts/bootstrap.sh
```

The script checks the uv 0.13.17 checksum, installs Python 3.14.11, syncs the lockfile, and runs pytest, Ruff, and mypy.

Then:

```bash
cp .env.example .env
```

`LOG_LEVEL` sets log verbosity. `OPENROUTER_API_KEY` stays blank until model comparison on synthetic data. Real records never go through OpenRouter.

## Day-to-day commands

```bash
scripts/uv run pytest
scripts/uv run ruff check
scripts/uv run mypy
```

## Layout

- `rules/hipaa_access.yaml` — one row per clause, validated by `records_agent.rules.models.RuleRow`. Empty until rule extraction.
- `src/records_agent/` — settings, JSON logging, and the rule-row schema. `adapter/`, `tools/`, `state/`, `agent/`, `simulator/`, and `dashboard/` are empty packages.
- `docs/` — PRD and diagrams copied in on 2026-12-18. The PRD wins if a note elsewhere disagrees.
- `data/` and `traces/` are gitignored. Real patient data does not go in the repo.
