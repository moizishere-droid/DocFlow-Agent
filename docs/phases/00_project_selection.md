# Phase 00 — Project selection

Status: project selected and revised design finalized; implementation and experiments pending.

| Decision | Reason | Alternative and trade-off | Limitation |
|----------|--------|---------------------------|------------|
| Retain DocFlow-Agent | Complements ML, fine-tuning and RAG with stateful tools, feedback and human review | Support agent needs a realistic policies/backend; coding agent overlaps CodeMentor | Receipt benchmark does not establish invoice accuracy |
| One bounded LangGraph workflow | Task has known steps and clear checks, making decisions traceable | Free-form agent can adapt more broadly but increases unpredictable behavior and debugging | Unseen document formats may require human review |
| Deterministic checks and independent passes | Concrete feedback supports repair and conservative approval | Single LLM call is cheaper and is a baseline | Both passes may share errors and checks cannot detect every wrong field |
| MCP tools with explicit boundaries | Demonstrates an interoperable tool interface for OCR, validation and persistence | Plain functions are easier locally and should underpin tools | Protocol overhead and integration tests required |
| Human review via durable checkpoint | Uncertain records need a visible correction path | Reject every uncertain document reduces automation | Reviewer effort and resumption reliability |
| Frozen evaluation | Makes accuracy, silent errors and automation coverage defensible | Demo-only evaluation is quicker | Small held-out dataset limits generalization |

Evidence: [research notebook](../../notebooks/00_project_selection.ipynb). Sources: [Anthropic agent patterns](https://www.anthropic.com/research/building-effective-agents), [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

Owner confirmed US$6 LLM cap, US$100 annual AWS credit, email notifications and PostgreSQL + Sheets mirror. Primary synthetic receipt benchmark, separate CORD and SROIE partial-label benchmarks and controlled full-policy fixtures; no training. Prioritize evidence-linked adaptive recovery and safe exception routing. DVC, load and rollback move to later hardening. Dataset revisions/terms, OCR/model choice and exact thresholds require dev evidence. No implementation or benchmark results yet.

**Original Phase 00 refined plan (historical; see revised Phase 02 for expanded sample targets):** 6-8-week MVP (8-week plan); early independent vendor registry coverage audit, typed discount/fee/tip/tax states, 30 CORD + 30 SROIE target plus 60 primary and 20 controlled cases, subject to preflight under the unchanged $6 cap. No measured coverage or evaluation yet.
