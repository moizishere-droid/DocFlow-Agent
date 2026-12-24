# Implementation and feature development

**Status:** Phase 01 local acceptance passed; Phase 02 offline preparation implemented, with final holdout selection, privacy and cost gates deferred. See the [foundation report](reports/01_foundation_and_baseline.md) and [dataset preparation report](reports/02_dataset_preparation.md). Phase 03 is complete locally and its hosted CI passed. Phase 04 core schema, pinned currency parsing, contextual evidence and deterministic validation are implemented locally; hosted CI for Phase 04 awaits push. Later phases and milestone acceptance remain pending. Follow [AGENTS.md](../AGENTS.md) and [proposal](../docflow-agent-proposal.md), Sections 14–16. This guide does not replace their approval gates.

## Sequence and deliverables

| Checkpoint | Milestone | Work to complete |
|---|---|---|
| 00 | Preparation | Project research, scope, trace a receipt and exception in the notebook |
| 01 | Weeks 1-2 | Environment, repository and quality checks |
| 02 | Weeks 1-2 | Verify dataset terms, independent registry seed and early dev vendor eligibility audit; prepare cohort/group manifests, controlled cases and reproducible manifests |
| 03 | Weeks 1-2 | Complete locally: matched OCR comparison, local quality gate, selected PaddleOCR mobile and bounded resize retry; paid model pilot remains deferred |
| 04 | Weeks 1-2 | Complete local core: typed adjustment/tax statuses, reference-driven currency/locale parsing, contextual hints and tested source-evidence/financial validators; LLM, vendor/duplicate and routing integration later |
| 05 | Weeks 1-2 and 5-6 | B1 dev baseline and deterministic replay; B2 in Milestone 3 |
| 06 | Weeks 3-4 | Seven MCP tools and real-client tests |
| 07 | Weeks 3-4 | One LangGraph state machine with guarded adaptive tool selection, bounded recovery and evidence verification |
| 08 | Weeks 3-4 | Durable PostgreSQL job lifecycle/checkpoint, idempotency and human-review resume |
| 09 | Weeks 3-4 | FastAPI and Streamlit review interface; authenticated intake quality/re-upload messages; source evidence highlighting, reason/priority filters and recorded processing timeline |
| 10 | Weeks 5-6 | Four workflows: webhook, email review, Sheets/completion, email failure; pre-transmission trace redaction |
| 11 | Weeks 5-6 | Budgeted matched LLM pilot (if not done earlier), dev tuning, cached golden, frozen cohort/trajectory evaluation |
| 12 | Weeks 7-8 | EC2/Compose deploy, restart/replay and smoke checks, packaging |

Use matching NN_title files in notebooks, docs/phases and docs/reports. Phase 00 is preparatory project selection; 01-12 are the twelve sequential implementation phases. Milestones remain schedule groupings only, never file names. Future phase files are pending templates until implementation and verification. The proposal contains the corresponding learning resources.

## Feature workflow

1. Identify the approved requirement and milestone. Confirm prerequisites and review the relevant documentation. If a decision is ambiguous or changes scope, ask the owner and log the answer in `docs/decisions.md`.
2. Record research sources, hypotheses, planned methods and comparable dev experiments in the corresponding numbered notebook. Verify current official library APIs before selecting/pinning dependencies.
3. Implement the smallest reusable, readable change. Write deterministic validator/routing tests first. Use mock/cached LLM results for routine tests and limit live calls to explicit budgeted evaluation.
4. Run lint, formatting checks and relevant tests. Confirm behavior against the milestone acceptance criteria, check for secrets/raw data, and record failed or unrun checks honestly.
5. Update the affected engineering guide, README command if changed, and decision log. Write methods, measured results and evidence paths in `docs/reports/`; record concise rationale, alternatives, trade-offs and limitations in `docs/phases/`. Only generated evaluation reports may supply evaluation metrics.
6. Make small focused commits when version control is initialized and the owner authorizes the workflow. Do not start the next milestone before the current acceptance gate passes.

## Milestone acceptance gates (pending)

| Milestone (planned weeks) | Required demonstration |
|---|---|
| 1 (1-2) | Early vendor coverage audit before paid pilot, adjustment-aware validator tests, green pytest and B1 dev results file; save B1 dev output and deterministic reproduction instructions |
| 2 (3-4) | Mocked graph tests reach every route and recovery branch; source evidence, guardrails, restart/resume and review replay verified locally; seven stdio MCP calls via real client |
| 3 (5-6) | Preflight expanded real-receipt cohort within cap; generated B1/B2/B3 cohort results and trajectory/recovery analysis; golden regression, remote MCP, emails/Sheets and redacted tracing verified |
| 4 (7-8) | Another developer can run via README/Compose; demo or recorded demo works; AWS smoke and restart recovery, backup/stop procedure; five mandatory deliverables verified |

## Change boundaries

One graph, seven tools, four workflows, approved public/synthetic data only. No fine-tuning, RAG, vector DB, multi-agent or accounting/payment features. The US$6 LLM ceiling and separate AWS cost/provisioning approval are hard gates. Additional workers/ECS/RDS only after evidence and owner review. Never tune on test or use test vendor labels in the master.

Read [Testing](testing.md), [Evaluation](evaluation.md), [Deployment](deployment.md) and the [Decision log](decisions.md) before relevant work.

## Later hardening (not MVP blockers)
DVC pipeline and clean replay, synthetic backup restore and rollback rehearsal, load testing separately for intake/processing. No independent workers or additional cloud services without measured need and owner approval. 6-8 weeks is an estimate (8-week planning schedule); complete core safety gates before deployment.
