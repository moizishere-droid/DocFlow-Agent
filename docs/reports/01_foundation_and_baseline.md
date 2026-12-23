# Foundation and baseline

**Status:** Milestone 1 in progress. Phase 01 local acceptance passed; hosted CI execution remains pending. Phases 02-05 not started.

## Phase 01 - Environment setup and repository configuration (22 December 2026)

### Research and methods

The owner completed the four prerequisite videos and approved Phase 01. The actual environment probe and research rationale are recorded in [notebook 01](../../notebooks/01_foundation_and_baseline.ipynb). The preflight was executed as a Python script, not via a registered Jupyter kernel. Observed Python 3.11.9, pip 24.0, Git 2.53.0.windows.1, Docker 29.10.2, Compose v5.8.1. Git is not initialized in this folder; Docker daemon access was denied in the assistant session. The owner verified Docker Desktop in their normal VS Code terminal.

### Implementation

| File or path | Purpose |
|---|---|
| pyproject.toml | Editable package metadata; direct dev pins ipykernel 7.2.0, pytest 8.4.2, Ruff 0.14.10; build backend setuptools 80.9.0; Python 3.11 CI baseline; test/lint configuration |
| .gitignore | Ignore local environments, secrets, raw datasets/evaluation outputs; allow selected split metadata |
| .env.example | Local PostgreSQL settings, blank password (required at startup); no secrets |
| docker-compose.yml | PostgreSQL 17.12-bookworm, named volume, localhost binding, health check/restart |
| .github/workflows/ci.yml | Read-only permissions, editable install, lint, format, pytest, Compose config and ephemeral DB SQL smoke |
| tests/unit/test_foundation.py | Three package/configuration contract tests, collectible by pytest and unittest |
| .venv/ | Created isolated Python 3.11.9 environment; ignored by Git |

Runtime OCR, schema/validator, LLM, MCP, API, migrations, n8n and application Dockerfile are deliberately deferred to their approved phases. Direct pins are not a full transitive dependency lock.

### Verification evidence

| Check | Observed result |
|---|---|
| python -m venv .venv | Created successfully |
| Isolated editable install: .venv/Scripts/python.exe -m pip install -e ".[dev]" | Initial attempt stalled and was cancelled; subsequent local installation confirmed ipykernel 7.2.0, pytest 8.4.2, Ruff 0.14.10. |
| .venv/Scripts/python.exe -m unittest discover -s tests/unit -p "test_*.py" -v | 3 tests passed |
| python -m compileall -q app tests | Passed |
| CI YAML parse with installed system PyYAML and read-only contents permission | Passed static parsing/check; not hosted execution |
| docker compose --env-file .env.example config --quiet, temporary non-secret process environment password | Exit 0 (static config) |
| Same Compose command with blank password | Exit 1 as expected; rejects unset/empty password |
| .venv/Scripts/python.exe -m ruff check . | Exit 0; all checks passed |
| .venv/Scripts/python.exe -m pytest -q | Exit 0; 3 passed in 0.04s |
| Ruff format, pip check after successful install | Both exit 0; 42 files already formatted; no broken requirements |
| docker info --format '{{.ServerVersion}}' | Exit 1; permission denied to docker_engine named pipe; Dockerfile itself is accessible and empty |
| Local PostgreSQL startup and SELECT 1 | Owner reported success after host port 5432 failed to bind; local .env port 15432 verified without inspecting password. Container port remains 5432. |
| Hosted GitHub Actions CI | Configured, static check passed; no remote run (Git not initialized). |

Local .env exists and remains ignored; its password was not inspected. No secrets disclosed, test dataset results, LLM calls, AWS charges or remote Git actions. The reported test count relates only to foundation checks, not application accuracy.

### Acceptance and next actions

Phase 01 local acceptance passed: dependencies, lint, formatting, three tests, Compose static validation and owner-reported SQL smoke. Hosted CI execution is still required at the Milestone 1 gate; initialize/push Git only with owner approval. No data was deleted or volumes removed. Phase 02 may begin following owner approval; this does not complete Milestone 1.

## Phase 02

See [Phase 02 dataset preparation](02_dataset_preparation.md). OCR comparison, schemas/validators and B1 baseline remain pending. No benchmark metrics have been produced.
