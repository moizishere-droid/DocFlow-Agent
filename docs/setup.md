# Developer setup

**Status:** Phase 01 local acceptance passed. The isolated environment, quality checks and owner-confirmed PostgreSQL smoke test are documented in the [foundation report](reports/01_foundation_and_baseline.md). Migrations and application entry points remain empty scaffolds.

## Prerequisites

- Python 3.11 (development and CI baseline) and an isolated virtual environment; Git for future versioning and tagged evaluations.
- Docker Engine/Compose or Docker Desktop, with a working daemon.
- Sufficient local storage for the licensed public dataset and synthetic fixtures outside tracked files. Place the six pinned downloads in the Git-ignored `data/raw/` folder; the verifier checks their SHA-256 hashes. Keep SROIE quarantined and real-receipt external processing blocked until clearance.
- Network/provider access only when explicitly needed for dataset download or budgeted evaluation. AWS access is not required for local development.
- Pin the compatible package versions in `pyproject.toml` and record decisions before using changing LangGraph, MCP, n8n and LangSmith APIs.

## Windows PowerShell (Phase 01)

Run from the repository root in your local terminal, with Docker Desktop running:

```powershell
python --version
docker compose version
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pip check
if (-not (Test-Path .env)) {
    $dbPassword = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(24))"
    (Get-Content .env.example) -replace '^POSTGRES_PASSWORD=$', "POSTGRES_PASSWORD=$dbPassword" |
        Set-Content -Encoding ascii .env
    Remove-Variable dbPassword
}
docker compose config --quiet
docker compose up -d --wait postgres
docker compose exec -T postgres psql -U docflow -d docflow -v ON_ERROR_STOP=1 -c "SELECT 1;"
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pytest -q
```

If activation is blocked, use the virtual environment's Python with `.\.venv\Scripts\python.exe` for Python commands rather than weakening machine-wide execution policy. Do not overwrite an existing `.env`; copy the template only for initial setup and fill values locally. The initialization block preserves any existing .env. If it already exists, check privately that the password is nonempty and proper before starting Compose. A named PostgreSQL volume persists data; changing the .env password does not automatically change credentials in an initialized database. Never remove an existing volume for troubleshooting. Verify ignore rules before initializing/staging any files.

## Linux/macOS (Phase 01)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
test -e .env || cp .env.example .env
# Set a strong unique POSTGRES_PASSWORD in .env locally first.
docker compose config --quiet
docker compose up -d --wait postgres
docker compose exec -T postgres psql -U docflow -d docflow -v ON_ERROR_STOP=1 -c 'SELECT 1;'
```

Declared Phase 01 direct development dependencies are specified in pyproject.toml: ipykernel for notebook execution, pytest for tests and Ruff for lint/format. These are direct pins, not a complete transitive dependency lock. Phase 03 optional OCR dependencies are pinned; later runtime dependencies remain pending. Tesseract is needed for benchmark reproduction only, not the selected runtime.

## Configuration checklist

Phase 01 implements POSTGRES_DB, POSTGRES_USER, POSTGRES_PORT and required POSTGRES_PASSWORD in .env.example and Compose. The port is bound to 127.0.0.1, the database uses a named volume, and pg_isready checks readiness. The remaining categories below are not implemented variable names; add them to .env.example and app/core/config.py in their phases.

| Category | Required when |
|---|---|
| PostgreSQL connection and checkpoint storage | Persistence is implemented |
| API service key and shared-secret/login review configuration | API and reviewer UI are implemented |
| OCR and model provider/model settings; provider key | Chosen OCR/LLM integration is enabled; mocked tests need no live key |
| Evaluation budget, token/retry ceilings and selected model snapshot | Live paid run is explicitly authorized within US$6 total; preflight and ledger required |
| n8n webhook authentication, callback URLs, SMTP/email and Google Sheets credentials | Automation is enabled; protected target sheet and authorized recipients |
| LangSmith configuration | Pre-transmission redaction is verified |
| Local file location; AWS bucket/region and role-based access | Local storage or AWS deployment respectively |
| Upload, page/time limits, OCR profile, evidence and recovery policy | Relevant approved security/routing controls are implemented; max two recovery attempts, one OCR retry |

Do not paste secrets into documentation, source files, screenshots, notebooks or logs. Use synthetic fixtures.

## Start the components (after implementation)

```bash
docker compose up -d postgres
alembic upgrade head
uvicorn app.api.main:app --reload
```

Start `python -m app.mcp_server.stdio` for local MCP development/testing using an MCP client; it is not a standalone HTTP web service. Launch `streamlit run review_ui/app.py` in another terminal. Follow the final Compose configuration for n8n and remote MCP. Exact service URLs/ports are pending; verify against the actual configuration instead of assuming defaults.

## Verification

Run the local Phase 01 commands above before starting Phase 02. To stop the local service without deleting data, use `docker compose stop postgres`. CI configuration exists but has not run; Git initialization/remote setup is owner-controlled. If packages cannot be downloaded or Docker engine access is denied, repeat in your normal VS Code terminal with network and Docker Desktop access. Do not bypass system security.

Later evaluation and regression checks:

```bash
ruff check . && ruff format --check .
pytest -q
pytest -q tests/regression
python eval/run_eval.py --system b1 --split dev
```

The later regression and evaluation commands are established targets, not evidence of successful runs. Milestone 1 (Weeks 1-2) will add deterministic dev reproduction steps (DVC in later hardening); Milestone 3 (Weeks 5-6) will verify remote MCP and n8n configuration; Milestone 4 (Weeks 7-8) will verify clean-clone Docker Compose setup. Troubleshoot via [Runbook](runbook.md) and see [Deployment](deployment.md) for AWS. Never invoke test-split evaluation as an ordinary setup check.

If the default host port 5432 fails to bind on Windows, set an available local port in the existing .env (the owner verified 15432), preserving credentials and the named volume. PostgreSQL inside the container still listens on port 5432.

## Phase 03 local OCR prerequisites (verified locally)

Follow the [Phase 03 detailed report](reports/03_ocr_engine_comparison.md) for verified PowerShell commands and benchmark evidence. Install `.[dev,datasets,quality,ocr-paddle,ocr-profile]` in the venv and run `pip check`. PaddleOCR/PaddleX 3.0.3 and PaddlePaddle 3.0.0 are pinned. Restore official PP-OCRv5 mobile detector and recognizer weights under `data/ocr_cache/paddlex/official_models` or set `DOCFLOW_OCR_MODEL_DIR`; exact SHA-256 values are pinned in `app/core/ocr.py`. No implicit downloads on startup. Tesseract 5.4.0 with `eng` is required only to reproduce its benchmark. Use `python -m eval.ocr_preflight --engine both` to smoke-test and `python -m eval.ocr_selected_check` for the selected local quality/retry verification.

## Phase 04 schema and currency reference

In the project venv, `python -m pip install -e ".[dev,quality]"` installs the pinned Pydantic 2.14.4 core along with local test/image dependencies. `pip check` detects incompatible installed requirements. To reproduce the full local Phase 04 experiment, use the [official SIX List One XML](https://www.six-group.com/dam/download/financial-information/data-center/iso-currrency/lists/list-one.xml) dated **2026-09-17**, fetched locally on 2026-12-24, placed at `data/reference/list-one.xml`. Restore the exact pinned version from the owner's local backup if the current download changes. The pin in `app/core/currency_reference.json` records the source, SHA-256 and counts. The application fails closed when the file or fingerprint is missing/mismatched; no network fallback. The official XML is ignored by Git, not redistributed. Unit tests use explicit fictional reference fixtures and do not require the official XML, OCR weights or raw datasets.

```powershell
.\.venv\Scripts\python.exe -m eval.phase04_experiment
.\.venv\Scripts\python.exe -m eval.phase04_ocr_probe
.\.venv\Scripts\python.exe eval/make_report.py --validation
.\.venv\Scripts\python.exe -m pytest -q
```

The live probe uses the same existing golden/controlled dev images, cached PaddleOCR weights and no external model service.
