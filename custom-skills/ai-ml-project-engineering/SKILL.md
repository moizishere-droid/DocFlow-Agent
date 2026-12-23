---
name: ai-ml-project-engineering
description: Plan and execute evidence-driven AI/ML engineering milestones covering research, data preparation, model or agent experiments, evaluation, implementation, verification, reproducibility, and release preparation. Use for meaningful AI/ML project work, following repository-specific instructions rather than imposing a new stack or scope.
---

# AI/ML project engineering

Help the owner build an end-to-end, explainable AI/ML project that is evaluated honestly, reproducible, and straightforward to maintain.

## Establish the working contract

- Read the repository's instructions, project specification, previous decisions, current phase artifacts, and acceptance criteria. Inspect the working tree before editing. Preserve existing versions, user changes, and project structure.
- For a new milestone, identify the problem, deliverable, success checks, dependencies, relevant baselines, constraints, and expected time/cost. Use the established phase numbering if present.
- Ask about consequential ambiguity, scope expansion, budget changes, or irreversible actions before proceeding. Follow existing approval gates; a local implementation task is not authorization to deploy, spend money, push changes, or delete records.
- Prefer simple, maintainable solutions the owner can explain. Verify current official library documentation when adding or changing integration APIs; preserve compatible dependency versions and record changes.

## Research and implementation

For experimental phases, follow this sequence unless the repository specifies an alternative:

1. Start with a reproducible experiment (a numbered notebook when the project uses notebook-first research). Record the hypothesis, source references, dataset/model revisions, environment, configuration, and planned comparison.
2. Establish a baseline; compare candidates under equivalent data, scoring, conditions, and budget. Record unsuccessful runs and explain limitations.
3. Select the approach using development/validation evidence and explicit trade-offs. Log material decisions in the repository's decision record.
4. Move reusable behavior into the existing application modules; keep experiments separate from production code. Write tests first for deterministic logic where practical.
5. Run the phase acceptance checks, review the diff, and document the observed results before starting a dependent phase.

For maintenance tasks that do not require experimentation, use the existing tests and focused source changes rather than generating unnecessary notebooks.

## Evaluation integrity

- Freeze the evaluation protocol before measuring final held-out performance: split manifest, dataset/version, scoring and metric definitions, commit/config, model identifier and settings, and intended repeat count. Tune only on train/dev/validation data; do not inspect held-out test examples or outputs to choose improvements. If results have influenced changes, disclose this and reserve fresh untouched evaluation data for new held-out claims.
- Report comparable baseline and candidate metrics, coverage, denominators/units, relevant cost or latency, failures and limitations. Keep raw or permitted evaluation artifacts and generate published numbers from results rather than guessing.
- Version permitted metadata and reproducible commands. Keep private data, raw restricted datasets, credentials, and unauthorized model artifacts outside Git. Check dataset/model licenses.
- Use mocks or cached responses for deterministic tests, especially expensive external model calls. Distinguish fresh calls from cached replay. Budget live experiments and stop when the approved limit is reached; report partial results and their coverage rather than concealing incomplete runs.

## Verification and release

- Run project-appropriate lint, format, unit, integration and regression checks. Include targeted failure cases. Report exact commands, failures, and checks not executed; do not claim an unverified deployment or passing CI.
- Keep changes focused and compatible with existing interfaces. For a release, check dependency locks, secret handling, container build, migrations where relevant, health/smoke tests, monitoring, rollback and backup/recovery where applicable.
- Do not add infrastructure, scale resources, or choose a more complex architecture unless measured need or the approved specification justifies it. Obtain approval before any externally mutating or paid operation.
- Update project documentation to reflect verified behavior and limitations, plus a concise decision rationale when the project maintains interview notes or phase reports. Use existing report paths, not new parallel documentation trees.

## Deliverable summary

Report completed scope, evidence paths, measured results or pending evaluations, acceptance criteria, remaining risks, and the next recommended step. Preserve uncertainty and explain consequential trade-offs. In a milestone-gated project, stop at the current acceptance gate if it remains unmet.
