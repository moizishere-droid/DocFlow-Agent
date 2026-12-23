# Deployment and release engineering

**Status:** Planned Milestone 4 (Weeks 7-8) deployment. No AWS infrastructure, image, CI release or recovery test has been created or verified by this documentation. The initial topology is owner-approved in [decisions.md](decisions.md); see [proposal](../docflow-agent-proposal.md), Section 12.

## Initial deployment topology

Start with one EC2 instance running Docker Compose for FastAPI, MCP (Streamable HTTP), Streamlit, PostgreSQL and n8n. Use a reverse proxy with HTTPS for permitted public endpoints, private S3 for original documents, and restricted internal network access for services. Use the instance role with least-privilege S3 permissions. The actual instance type, region, proxy technology, storage sizes, domain and any service endpoints remain pending and must be selected within owner-approved budget/security constraints.

Single-instance Compose is deliberately simpler and lower-operational-overhead for a portfolio demo. It is not highly available; an instance outage can interrupt all components. ECS/Fargate and managed PostgreSQL/RDS are candidates only after an evidence-based review. Introduce queued workers only if load testing shows processing is the bottleneck.

## Release checklist (pending)

1. Complete the local acceptance gates and verify clean environment setup, Docker image builds, pinned dependencies, tests and secret scanning. Record release revision and actual image identifiers; promotion of the same tested image by digest is a release-review check, not an implemented pipeline claim.
2. Confirm approved AWS budget and create a billing alert/budget **before** provisioning. Confirm permissions, region, expected resources and teardown plan. Do not use root credentials.
3. Prepare reproducible deployment steps under `deploy/aws/` and complete `docker-compose.yml` and `Dockerfile` through their relevant milestones. Configure private bucket, access restrictions, role and security groups; expose only necessary ports, use HTTPS, and store secrets in SSM Parameter Store or Secrets Manager.
4. Provision the approved architecture and deploy the selected release. Run migration against the intended DB, configure persistence volumes and S3, health check/restart behavior, redacted tracing and selected n8n credentials/endpoints. Do not expose internal DB services publicly.
5. Smoke-test authenticated intake, status, human review, approved record retrieval, downstream delivery and failure handling with synthetic fixtures. Verify health and access controls. Record evidence in the Milestone 4 report.
6. Test restart/replay and document backups/stop procedure; update the runbook with actual commands and limitations. Defer formal restore, rollback and load testing to later hardening.

The actual AWS commands, environment names, URLs and deployment automation will be written under `deploy/aws/` after verification. No region-specific costs or runtime settings are assumed here.

## Backup and rollback (rehearsal deferred)

Before release, create an authorized backup of persistent synthetic data/checkpoints and document the relation between database file references and S3 objects. Record release version, migration version and recovery prerequisites. In later hardening test restoration in a controlled environment and verify retrieval, review resumption and file access. Do not perform destructive migration or recovery on demo data.

If deployment or smoke checks fail, stop promoting the release; identify whether the issue is application/config or migration. Roll back to the previously tested compatible image/config. Do not assume database downgrade is safe: use a verified migration/restore plan and owner approval before destructive recovery. Verify after rollback, including no duplicate approvals and safe notification handling.

## Load and production-readiness review (later hardening)

Define a documented synthetic workload and separate intake acceptance from processing completion. Record throughput, latency distribution, backlog/oldest pending work, failures, resource use and cost when available. Compare against deployment constraints; add queued workers only if evidence shows processing is limiting throughput. Test worker crash/retry and idempotency if scaling is later approved.

Review liveness vs readiness, monitoring, release/image and dependency scanning, migrations, access/retention, restore and rollback. Advanced staging, infrastructure as code or managed services may be proposed based on evidence; approval required for expansion. Do not describe unverified capacity or security as production-ready.

## Cost control and teardown (pending verified runbook)

Keep a resource inventory and billing visibility. Stop or terminate demo compute when no longer needed per owner authorization; account for retained volumes/snapshots, S3 objects, public addresses and logging resources. Before an irreversible teardown, confirm the resource IDs, backup requirements and owner's approval. Verify remaining billable resources and record teardown outcome. Never automatically delete data or provision resources from these docs.

See [Setup](setup.md), [Security](security.md), [Testing](testing.md) and [Runbook](runbook.md).
