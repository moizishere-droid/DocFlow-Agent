# DocFlow-Agent

Adaptive intelligent document processing with evidence-backed extraction, failure-specific recovery, guarded approvals, human review and auditable business automation.

**Project owner:** Abdul Moiz · **Portfolio project:** Agentic AI, MCP and AWS deployment

> **Status:** Phases 01-04 are implemented locally: foundation, dataset preparation, matched OCR selection, and typed schema/evidence validation. PaddleOCR mobile selected. Phase 03 hosted CI passed; Phase 04 changes require their own hosted CI run after review and push. Final held-out freeze remains deferred (SROIE terms, CORD privacy and cost preflight); Phase 05 onward, LLM evaluation and deployment remain pending. See [Phase 04 report](docs/reports/04_schemas_and_validation.md).

## What it does

DocFlow-Agent is designed for accounting, accounts payable and business operations teams. It extracts receipt/invoice fields with OCR evidence, diagnoses anomalies, selects permitted recovery actions (OCR retry, targeted re-extraction or validation), rechecks evidence and escalates unresolved cases. PostgreSQL is authoritative; n8n mirrors approved records to Google Sheets and sends review, completion and failure email. Its goal is measurable improvement over simpler baselines, not LLM-reported confidence or autonomous payment decisions.

It is a decision-support portfolio demo, not an accounting product. Only approved public or synthetic documents are permitted. The measured receipt benchmark must not be generalized to invoice or PDF formats without separate evidence.

## Intended architecture

```mermaid
flowchart LR
    N[n8n intake] --> A[FastAPI]
    A --> G[LangGraph: extract / validate / diagnose / recover]
    G <--> M[MCP tools]
    G -->|Needs review| R[Streamlit reviewer]
    R -->|Review decision via API| A
    G -->|Approved record| P[(PostgreSQL)]
    A --> S[(Local files / private S3)]
    G -->|Durable completion event via API| N
    N --> W[Google Sheets approved mirror]
    N --> E[Email notifications]
    G -. Redacted telemetry .-> L[LangSmith]
```

The diagram is a planned logical view, not evidence of a running deployment. See [graph design](docs/architecture.md) and `docs/architecture.mmd`; the final deployment diagram (`docs/architecture.png`) will be verified during packaging.

## Technology and scope

| Layer | Planned technology |
|---|---|
| API and schema | Python 3.11+, FastAPI, Pydantic |
| Agent and tools | One LangGraph graph; seven typed MCP tools |
| Extraction | PaddleOCR 3.0.3 / PP-OCRv5 mobile (selected on dev); one LLM, two independent passes with source references; bounded recovery |
| Storage | PostgreSQL, SQLAlchemy, Alembic; local files in development, private S3 on AWS |
| Review and automation | Streamlit (Phase 09 planned: source evidence highlighting, reason/priority filters, processing timeline); four n8n workflows, email, Google Sheets mirror |
| Evaluation and quality | pytest, ruff, GitHub Actions (DVC in later hardening); frozen held-out benchmark |
| Observability and deployment | LangSmith, structured logs, Docker Compose, AWS EC2 |

The owner confirmed a **US$6 total LLM API cap** and reported **US$100 annual AWS credit**. No paid run/provisioning without separate approval. PaddleOCR was selected over Tesseract on development evidence; compare Gemini 3.5 Flash-Lite vs GPT-5.4 mini on dev evidence, with one selected model for B2/B3. No fine-tuning, RAG, extra agents/vector databases or multi-tenant SaaS. The proposed strict approval policy is in the [proposal](docflow-agent-proposal.md), Section 6.3; tune only numeric tolerances on dev.

## Getting started

Phase 01 uses Python 3.11, an isolated virtual environment and PostgreSQL 17.12. Install development dependencies and configure a unique local database password before starting Compose. No LLM or AWS credentials are needed.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
test -e .env || cp .env.example .env
# Set POSTGRES_PASSWORD locally in .env before starting Docker.
docker compose up -d --wait postgres
docker compose exec -T postgres psql -U docflow -d docflow -v ON_ERROR_STOP=1 -c 'SELECT 1;'
```

The following application commands are planned for later milestones and are not operational yet:

```bash
alembic upgrade head
uvicorn app.api.main:app --reload
python -m app.mcp_server.stdio
streamlit run review_ui/app.py
```

See [Setup](docs/setup.md) for Windows equivalents, prerequisites, and pending configuration. Never commit `.env`, credentials, raw datasets, or real financial documents.

## Prepare the local datasets (Phase 02)

Use the six source files already downloaded from the linked dataset publishers. The verifier fails closed if their locally pinned SHA-256 fingerprints change. All six pinned raw files are now organized in the Git-ignored local directory `data/raw/`; the original Downloads copies remain as backups. Do not commit or upload those raw files.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev,datasets]"
.\.venv\Scripts\python.exe eval/datasets/download.py --source-dir data/raw
.\.venv\Scripts\python.exe eval/datasets/create_splits.py --source-dir data/raw
.\.venv\Scripts\python.exe eval/make_report.py --audit
```

The preparation run was verified using Python 3.11 with the pinned dataset libraries installed in the system interpreter; the optional extra is provided for isolated installation. Its install in the project venv is not yet verified. Dev/golden IDs and a synthetic registry are generated; private fixture data, source provenance, and provisional candidate IDs remain in ignored local directories. Do not access held-out candidates for tuning. `test_ids.txt` remains empty until clearance and approved cost preflight. Open the [executed Phase 02 notebook](notebooks/02_dataset_preparation.ipynb) to see the code, experiments and saved outputs; see the [Phase 02 detailed report](docs/reports/02_dataset_preparation.md) for methodology and the later evaluation prerequisites.

## Quality and evaluation

Phase 01 quality commands (require installed development dependencies):

```bash
ruff check . && ruff format --check .
pytest -q
```

Later commands (not yet implemented):

```bash
pytest -q tests/regression
python eval/run_eval.py --system b1 --split dev
python eval/run_eval.py --system b3 --split dev
```

The evaluation compares **B1** (OCR + rules), **B2** (OCR + single-pass LLM) and **B3** (adaptive evidence-based agent). The primary datasets are Pakistani synthetic PKR receipts and international Synthetic Receipts OCR, with separate CORD v2 (item/amount labels) and SROIE (company/date/address/total labels) real-receipt partial-label benchmarks and controlled synthetic receipt/invoice/PDF cases to test full approval and recovery. Report extraction/evidence quality, coverage, silent error rate, escalation, trajectory/recovery correctness, cost and latency by cohort; N/A for undefined denominators. Prepared 100 primary dev (50 + 50) and 20 golden from dev. Planned holdout: 50 Pakistani + 50 international, 30 CORD, 30 SROIE (quarantined) and 40 controlled cases (200 target; 170 provisional prepared, no final freeze), contingent on license/sample availability and pre-freeze cost preflight under the unchanged $6 total LLM ceiling. Score CORD and SROIE separately; do not claim full-policy accuracy from partial labels. Phase 03 dev-only OCR and physical quality results exist in `eval/results/phase03/summary.md`; no LLM or held-out accuracy metrics yet. The local quality gate rejects clearly unusable images before OCR; Phase 04 implements pinned ISO 4217 currency precision and contextual field/evidence validation; full LLM semantic extraction remains later. International formats are supported incrementally, not universally guaranteed. See [Evaluation](docs/evaluation.md) and [Results](docs/results.md).

## Milestones

| Milestone | Deliverable | Status |
|---|---|---|
| Weeks 1-2 | Foundation configuration, data, manifests, vendor coverage, schemas, validators, OCR and B1 | In progress (Phase 01 passed; Phase 02 prepared, freeze pending) |
| Weeks 3-4 | MCP, guarded adaptive recovery, durable lifecycle, API and human review | Pending |
| Weeks 5-6 | Email/Sheets via n8n, redacted tracing, regression and frozen cohort evaluation | Pending |
| Weeks 7-8 | AWS deployment, restart/replay and smoke verification, packaging | Pending |
| Later hardening | DVC, restore/rollback rehearsal and load testing | Deferred |

Do not proceed to a later milestone until the current acceptance checks in the [proposal](docflow-agent-proposal.md) pass.

## Engineering documentation

| Document | What to find there |
|---|---|
| [Project proposal](docflow-agent-proposal.md) | Authoritative requirements, non-goals, milestone acceptance criteria and open decisions |
| [Agent instructions](AGENTS.md) | Mandatory coding, security, evaluation and research rules |
| [Architecture](docs/architecture.md) | Components, document lifecycle, graph and review design |
| [Database](docs/database.md) | Persistence, audit history and migration design |
| [API](docs/api.md) | Proposed endpoint contracts and error behavior |
| [Implementation](docs/implementation.md) | Phase order, change workflow and acceptance gates |
| [Setup](docs/setup.md) | Local installation and configuration guide |
| [Security](docs/security.md) | Trust boundaries, credentials, upload and injection controls |
| [MCP](docs/mcp.md) | Seven tool contracts, transports and testing |
| [Integrations](docs/integrations.md) | n8n, OCR/LLM, review, storage and tracing |
| [Testing](docs/testing.md) | Unit, tool, graph, API, CI and operational checks |
| [Evaluation](docs/evaluation.md) | Data splits, baseline definitions, scoring targets and later DVC |
| [Deployment](docs/deployment.md) | AWS deployment, release, rollback and teardown |
| [Runbook](docs/runbook.md) | Monitoring, troubleshooting and recovery |
| [Decisions](docs/decisions.md) | Owner-approved decisions and engineering trade-offs |
| [Results](docs/results.md) | Generated evaluation results when available |
| [Phase decisions](docs/phases/) / [Reports](docs/reports/) | Interview rationale and detailed research/verification evidence |

## Limitations

- Synthetic results do not establish production accuracy; CORD lacks reliable header ground truth and SROIE lacks item/tax ground truth. Ground-truth coverage, OCR quality, supported tax formats and vendor registry coverage constrain evaluation and approval.
- Two agreeing extraction passes can both be wrong; deterministic checks and human review reduce, but do not eliminate, this risk.
- The initial single-EC2 design is not high availability. Capacity, recovery and operational limits must be measured before making production-readiness claims.
- Only the Phase 01 checks documented in the foundation report have been run; application behavior, security, integration and performance checks remain pending.

### Core constraints and later hardening

The initial release accepts images and single-page PDFs only; multi-page PDFs are explicitly rejected. Auto-approval requires literal OCR evidence and independent agreement plus every required deterministic check; tax-inclusive and adjusted totals (discounts, fees, tips) route to review. Timeouts and failed repairs never approve. PostgreSQL reconciles interrupted processing; duplicate checks exclude the current document, and Sheets uses a serialized ID-based upsert. Dataset locale normalization is frozen before test (Indonesian 25.000 means 25000). The MVP is a 6-8-week estimate (8-week planning schedule); finish sooner only if gates pass. DVC, load testing, backup/restore and rollback rehearsal are later hardening tasks. Planned targets and limitations are in [Evaluation](docs/evaluation.md); no measured results yet.

Before paid experiments, measure dev vendor-registry coverage using an independent registry seed and distinct dev documents, then report the full candidate/eligibility/approval funnel. Unknown or ambiguous vendors still require review; do not enroll test vendors. Explicit typed fields for discounts, service charges, tips, other fees and tax inclusion distinguish observed, explicit zero, not observed and uncertain evidence. Unsupported or uncertain adjustments remain review-only.

### Phase 03 local OCR research (complete)

Follow the [Phase 03 report](docs/reports/03_ocr_engine_comparison.md). Both candidates completed matched dev benchmarks. Selected PP-OCRv5 mobile with verified local weights, conservative quality screening and at most one optional resize retry for missing required evidence. Original OCR lines are retained. See `eval/results/phase03/summary.md` and the [notebook](notebooks/03_ocr_engine_comparison.ipynb). Reproduce using the [setup guide](docs/setup.md). No paid APIs or AWS resources used; literal evidence recall is not extraction or approval accuracy.

### Phase 04 local schemas and validation

The core uses Pydantic 2.14.4, exact Decimal arithmetic, a dated SHA-256-pinned official SIX ISO 4217 List One, contextual label hints and retained OCR attempt/page/line/offset evidence. No currency conversion or unsupported adjustment approval. Readable missing mandatory evidence is review-only; optional absent fields remain null. A successful local check is **not** auto-approval: vendor, duplicate and independent-extraction guards remain required. Contextual rules do not establish unrestricted semantic or layout coverage.

Restore the official `data/reference/list-one.xml` described in [Setup](docs/setup.md); the raw XML is Git-ignored. Run `python -m eval.phase04_experiment`, optionally `python -m eval.phase04_ocr_probe`, then `python eval/make_report.py --validation`. See [Phase 04 report](docs/reports/04_schemas_and_validation.md) and [executed notebook](notebooks/04_schemas_and_validation.ipynb). No API calls or AWS resources.
