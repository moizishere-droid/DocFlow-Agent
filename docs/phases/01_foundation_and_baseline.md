# Foundation and baseline - interview decisions

**Status:** Phase 01 local acceptance passed; hosted CI execution pending. See [Phase 02 dataset preparation](02_dataset_preparation.md); phases 03-05 pending.

## Phase 01 key decisions

| Decision | Why | Alternative / trade-off |
|---|---|---|
| Python 3.11 and .venv | Matches observed Python 3.11.9; isolates packages from other projects | System-wide install is easier initially but can break other projects |
| pyproject.toml and editable install | Standard project metadata, direct dependency pins and tool config; changes to local source are visible without reinstalling source | Separate requirements/config files can work but increase duplication; transitive lock still needed for full reproducibility |
| Ruff and pytest | Ruff detects static issues and formats code; pytest executes behavioral assertions | Different lint/format tools or unittest alone can work; Ruff avoids two separate code-quality programs and pytest offers useful fixtures/parametrization |
| PostgreSQL 17.12 with Compose | Transactional authoritative approvals, unique constraints, relational audit links and restart-persistent storage in a named volume | MongoDB can store JSON and supports transactions but flexible documents do not replace relational integrity needs; Redis can support cache/queue rather than primary durable authoritative ledger; SQLite is simpler for single-user tests |
| Local-only port and blank password example | Minimize external exposure and prevent committing credentials; Compose refuses an empty password | Shared/public database is unnecessary during local development; production auth and least privilege remain later deployment work |
| Direct pins only for tools used now | Reduces dependency risk, isolates experimental OCR/LLM selection | Installing the full future stack immediately complicates troubleshooting; exact full dependency resolution pending |
| CI on push/PR | Repeat quality checks in clean Linux runner with read-only permissions | Local checks alone do not prove clean-environment repeatability; hosted CI not yet run |

## Evidence and limitations

See [research notebook](../../notebooks/01_foundation_and_baseline.ipynb) and [detailed report](../reports/01_foundation_and_baseline.md). Three foundation tests passed under pytest; Ruff lint/format and pip check passed; static Compose validation passed and the owner confirmed PostgreSQL startup and SELECT 1 using host port 15432. Hosted CI has not run. Docker daemon permission is distinct from Dockerfile file access. No performance claims.

## Phase 02

See [Phase 02 dataset preparation](02_dataset_preparation.md). Phases 03-05 pending.
