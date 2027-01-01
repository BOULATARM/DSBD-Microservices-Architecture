# ANA03 — Analytics 2.0.0 / MySQL collective contribution

## Release references

Owner HAMROUDI Ayoub. [Independent repository](https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Analytics), commit `4b56a67ad8709bcc76d2fa2e8305fdcc5a793d64`, tag v2.0.0. [Docker Hub](https://hub.docker.com/r/hamroudi/analytics-service), pinned image `hamroudi/analytics-service:2.0.0@sha256:eaede178e4d79975aae4b336096f095e64bf8dc90e6d70caa511ef250e7898c6`. Links previously submitted to the professor stay unchanged. Version1.0.0 is preserved; latest aliases2.0.0. Exact publication/public checks are recorded in the final ANA03 report.

## Verified scope and provenance

ANA02 evidence reused: 228 tests passed,0 failures/errors/skips; MySQL8.4.13 and Kafka4.4.0 real; actual Catalog2.1.0/Auth producers; contract fixtures Shipping/Payment. Real Compose persistence after restart/recreation, MySQL/Kafka/Analytics outage recovery, JWT ADMIN/CUSTOMER and isolated Gateway200/401/403. Real Kubernetes Secrets, migrations, TLS, inter-namespace Kafka DNS, internal API security, pod recovery and PVC persistence. No new test campaign is implied by these historical results.

Approved private Livraison V4 migrated losslessly:10 unique events/13 receipts, all four historical projections and deduplication; Payment initially empty. Source/volume identity and backup integrity verified. No private datasets/backups are published. Runtime JAR SHA-256 `9c5a436e5e34130ddaf8b9ce9ef2d7e4d69fe42813b4822617b8a570c8dbe572` unchanged; SQLite absent from runtime, converter tests only. Image OCI revision matches the final source commit; application layers are reused instead of rebuilding Java.

ANA03 checks: source secret scan, clean Git diff, remote main/tag and Docker manifests, image metadata/layers, targeted published-image smoke, Compose config and Kustomize/server validation. See final report for actual result/limits; no historical namespace is deployed or reset.

## Compose deployment

Prefer `compose.analytics-mysql.yaml` to avoid starting Catalog or partners. Requires an existing Docker events network and reachable Kafka (including advertised metadata). Supply privately:

- ANALYTICS_SECRETS_DIR: root-password, migrator-password, runtime-password, trust-password.
- ANALYTICS_RUNTIME_CONFIG_DIR: ANALYTICS_MYSQL_PASSWORD, ANALYTICS_MYSQL_TRUSTSTORE_PASSWORD, ANALYTICS_JWT_SECRET_BASE64.
- ANALYTICS_MYSQL_TLS_DIR: ca.crt, tls.crt, tls.key (certificate SAN analytics-mysql).
- ANALYTICS_MYSQL_TRUST_DIR: truststore.p12 containing trusted CA; password must match.
- MICROSERVICES_NETWORK, KAFKA_BOOTSTRAP_SERVERS, ANALYTICS_TOPIC, ANALYTICS_GROUP_ID and optional loopback HTTP port.

```sh
docker compose -f compose.analytics-mysql.yaml config --quiet
docker compose -f compose.analytics-mysql.yaml up -d analytics-mysql
docker compose -f compose.analytics-mysql.yaml run --rm analytics-migrate
# Optional private history transfer from authorized backup: independent repo tool,
# then complete logical comparison and repeat/verify-only before ingestion.
docker compose -f compose.analytics-mysql.yaml up -d analytics
```

Runtime identity CRUD only, migrator DDL only Analytics. TLS VERIFY_IDENTITY; DB not host-published. Never `down -v` on a retained history. No demo business events fabricated. A new DB/new group replays retained records only; an operational cutover needs coordinated snapshot/offset checks and old consumer shutdown, not a blind first launch.

Combined `compose.catalog-analytics.yaml` now uses the same Analytics MySQL services; partner/Catalog settings are unchanged. Old analytics_data volume declaration is retained but unused. Historical lab Compose files remain untouched. Default enabled source is Catalog; activate others only with confirmed production contracts/topics/groups, not invented readiness flags.

## Kubernetes deployment

`kubectl kustomize kubernetes/analytics-final` renders namespace dsbd-analytics-final,
one Analytics replica, private MySQL StatefulSet/PVC, migration Job, ConfigMap/Secrets
references and local kafka ExternalName→kafka.default.svc.cluster.local. This alias
covers the current broker's short advertised kafka name; other broker metadata
must also be reachable. Do not mutate Kafka to fit this consumer.

Before applying, create the new namespace and namespace-local Secrets:
analytics-runtime-config (three configtree files above), analytics-mysql-bootstrap
(root-password,migrator-password), analytics-mysql-trust (truststore.p12,trust-password),
analytics-mysql-server-tls (ca.crt,tls.crt,tls.key). No secret values are shipped.
Apply MySQL Service/StatefulSet/init config first, await readiness, run the
migration Job and optional approved import, then apply Analytics/Service. Rendering
all manifests at once is not a guarantee of dependency order: application startup
fails closed while schema/secrets are missing; wait for the Job before acceptance.

Image pinned by digest, UID10001, read-only secret mounts, health readiness HTTP,
liveness TCP, no public ingress. Existing SQLite PVC file is retained as historical
content, excluded from current Kustomization and not mounted. Do not apply old
combined overlays into historical namespaces as an automatic storage migration.

## Gateway proposal, not enabled

Current discovery lacks analytics and registry allowlist lacks analytics-service.
After review, propose analytics→analytics-service and base URL
`http://analytics-service:8087/analytics`; proxy strips the first segment and
preserves Authorization. A simple static map without allowlist/prefix support
is insufficient. No code/config change to collective Gateway is included. Until
approval, reports remain JWT ADMIN protected, loopback/ClusterIP only.

## Remaining limits and matrix

Catalog PASS actual producer; Auth PASS actual UserCreated/JWT targeted; Shipping
PARTIAL contract tests; Payment PARTIAL contract tests and Payment→Order Authorization
block; Order BLOCKED no Kafka producer per current contract; Inventory BLOCKED no
contract. No collective OAuth2 Analytics scope certified, no financial truth or
Saga completion. SQL commit before Kafka ack with deduplication, not distributed
exactly-once. Journal replay is bounded and topic-matched; multiple topics per
domain in one pass unsupported. Kafka retention is not a historical backup.

The PR must be reviewed and merged by the team; no automatic collective merge.

## ANA03 checks actually completed before PR

- Individual main and v2.0.0 verified through public GitHub API.
- Docker2.0.0/latest manifests identical,1.0.0 preserved; native **anonymous pull succeeded**.
- Published image healthy on a new isolated MySQL schema, TLS VERIFY_IDENTITY;
  internal API with real Auth-issued JWT: ADMIN200, CUSTOMER403, anonymous401.
  Initial host-port smoke timed out on an internal Docker network; internal
  health/security probes passed. No claim of a public route test.
- Both final Compose models resolve; three Kustomize builds succeed (Analytics-only,
  combined final and unchanged Catalog-only); eight generated resources passed
  server-side dry-run in the existing ANA02 test namespace, with fresh check names
  and no mutation. No deployment into historical namespaces.
- Gitleaks:0 unresolved findings. Catalog/partner Compose objects equal to main;
  Gateway source and historical lab files unchanged. No Java/Maven test rerun,
  since the validated runtime sources and JAR are unchanged.
