---
name: production-ready-documentation
description: Audit, create, or update evidence-based README files, architecture and API docs, decision logs, evaluation reports, deployment guides, and operational runbooks in existing software or AI/ML projects. Use for documentation and release-readiness documentation reviews, not to implement application features or deploy infrastructure.
---

# Production-ready project documentation

Make the project understandable, reproducible, and maintainable without expanding its scope or implying unverified production readiness.

## Start with the repository

- Read applicable project instructions, the proposal/specification, README, and existing documentation before proposing additions. Inspect actual source, configuration examples, tests, CI and result artifacts as needed to verify claims.
- Identify intended audience, existing naming conventions, current scope, and what is implemented versus planned.
- For a documentation audit or a new documentation set, use [the documentation map](references/documentation-map.md) to select only missing, useful documents. Reuse existing files and preserve their history rather than creating duplicate guides.
- If asked to recommend files first, present a prioritized inventory and wait for approval before writing. Do not require reapproval for a clearly authorized documentation-only edit.

## Write and verify

1. Trace consequential claims to specific repository paths, measured reports, test output, or authoritative external documentation where necessary. Do not substitute proposed values, invented metrics, or example output for observed evidence.
2. Keep README as the entry point: purpose, supported scope, architecture, setup, configuration, test/evaluation commands, verified results, limitations, and links to detailed docs, as applicable.
3. Put component contracts and data flow in architecture/API docs; rationale and alternatives in decision records; measured results and limitations in evaluation reports; recovery and deployment procedures in operational docs. Avoid duplicating the same facts across files.
4. Use copyable commands consistent with actual files and scripts. Identify prerequisites, configuration variable names, and expected outcomes without revealing secret values. Distinguish documented commands from executed and verified ones.
5. Label unfinished work, missing evidence, and hypothetical improvements explicitly. Explain deployment or production limitations without overstating security, availability, compliance, accuracy, or scalability.
6. Maintain a documentation-only diff unless the user separately authorizes application or infrastructure changes. If a broken command requires a code change, report it instead of silently modifying the application.

## Completion check

- Verify links, paths, command names, and consistency between documents and source.
- Check that each metric has its source, scope, denominator or units where relevant, and the limitations necessary to interpret it.
- Run available documentation or repository checks appropriate to the authorized change; report what passed, what was not run, and why.
- Summarize created/updated files, outstanding evidence gaps, and any decisions requiring owner confirmation.
