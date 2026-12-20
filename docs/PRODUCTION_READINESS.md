# Production readiness and release guide

## Understand the environments
| Stage | Purpose | Evidence needed |
|---|---|---|
| Local learning | Run notebooks and synthetic examples | All cells execute and assertions pass |
| Automated test | CI on every change | Independent clean runner succeeds |
| Staging | Production-like isolated dependencies, controlled data | Integration, authorization, recovery, load and user acceptance |
| Production | Authorized users and real approved data | Signed release decision, verified deployment, monitoring and rollback |

A green test is necessary, not sufficient. Production requires real infrastructure, owners, permission, privacy and security checks, documented service limits and a rollback. The notebook neither deploys nor grants production access. Never put secrets or private data into source control. The application owner sets and records concrete acceptance thresholds; without measurements or authorization the gate remains open.

## Current boundary
Local Docker and previous logged end-to-end checks, no cloud provisioning verification.

## Project-specific promotion steps
1. Use private Docker Compose staging with the repository ports; run `docker compose config --quiet`, then `docker compose up -d`. Wait for both services and apply `cassandra_schema.cql` as described in README.
2. Run `python test_api.py`, `python test_mongodb.py`, `python test_cassandra.py`. Retrieve a bounded test location; compare raw API payload to queried Cassandra rows and timestamp counts. Repeat an overlapping period; assert no duplicate logical observations.
3. For cloud deployment, provision authenticated private MongoDB/Cassandra, TLS, encryption, backups and least privilege. Use environment variables MONGO_URL, CASSANDRA_HOST and CASSANDRA_PORT; do not expose DB ports publicly. Confirm API usage limits.
4. Schedule bounded retrieval with retries, timeouts, per-location locks and reconciliation after partial writes. Retain immutable raw versions/checksums and consider time-bucketed partitions. Validate dashboard behind HTTPS.
5. Test restoration in an independent database, confirm actual deployment and then enable monitoring.

## Monitoring and rollback
Hourly data freshness, gaps, API response latency/errors, storage growth, raw-to-serving row count, upsert overlap, database health. Pause schedule on invalid data and replay approved payloads; restore copy, not by deleting live records.

## Release sign-off (not yet granted by this guide)
- [ ] Data owner and use authorization
- [ ] Dependency and deployment review
- [ ] Isolated integration and failure-path acceptance
- [ ] Security and privacy assessment proportional to system risk
- [ ] Backup and restoration tested
- [ ] Monitoring, alert owner and rollback instructions tested
- [ ] Staging evidence recorded, production owner approves exact version
