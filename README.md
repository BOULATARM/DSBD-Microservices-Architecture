# DSBD - Microservices Architecture

## Overview

Collective repository for the distributed microservices
architecture developed throughout the semester.

This repository contains the API Gateway, shared deployment
manifests, infrastructure configurations, integration scripts,
and technical documentation from the previous labs.

Each microservice maintains its own independent source-code
repository and Docker image.

## Architecture

- API Gateway: FastAPI
- Containerization: Docker
- Orchestration: Kubernetes
- Databases: PostgreSQL and MySQL 8.4.13 (Analytics read model)
- Event streaming: Apache Kafka
- Messaging: RabbitMQ
- Reverse proxy and TLS: NGINX
- Security: JWT, OAuth2 and mutual TLS
- Scaling: Kubernetes Horizontal Pod Autoscaler

## Microservices

| Service | Source repository | Docker image |
|---|---|---|
| Auth | https://github.com/BOULATARM/Auth-Service | mouadboulatar/dsbd-auth:1.0.0 |
| Shipping | https://github.com/BOULATARM/Shipping-Service | mouadboulatar/dsbd-shipping:1.0.0 |
| Catalog | https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Catalog | hamroudi/catalog-service:2.1.0 |
| Analytics | https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Analytics | hamroudi/analytics-service:2.0.0 |
| Order | https://github.com/Rachida-aitsiali/msoa-order-service | rachidaaitsiali/orders-service:2.2 |
| Inventory | https://github.com/ghazlio00o/inventory-service | ghazlio00o/inventory-service:writer-5645373c9e88 |
| Payment | https://github.com/Jadevlpr/microservice-payment-service-jee | jadevlpr/payment-service:2.0-labs |

Auth and Shipping release images are built locally.
Docker Hub publication must be confirmed.

## Repository structure

- api-gateway/: API Gateway implementation
- kubernetes/: Shared Kubernetes deployment manifests
- docker/: Infrastructure initialization files
- scripts/: Deployment and security scripts
- docs/: Technical documentation and validation reports
- LAB8_CATALOG/: Historical Catalog integration deliverables
- compose.yaml: Historical LAB6 configuration
- compose.lab8.yaml: Historical LAB8 configuration
- .env.example: Environment configuration template
- CONTRIBUTING.md: Team contribution guidelines

## Build the API Gateway

From the repository root:

    docker build -t dsbd-gateway:lab9-v2 ./api-gateway

For Minikube:

    minikube image load dsbd-gateway:lab9-v2

These commands require Docker and, for the second command,
a running Minikube cluster.

## Current integration status

Auth and Shipping have been independently tested.

A release validation campaign covering Auth, Shipping,
API Gateway and PostgreSQL passed 17 out of 17 Postman tests.

Historical validation reports document JWT, OAuth2, mTLS,
Kafka integration and HPA experiments.

The complete multi-service architecture still requires
integration and validation by all team members.

## Historical configurations

The LAB6 and LAB8 Compose configurations are retained as
historical deliverables.

Some historical configurations reference local services/
directories and older Docker image tags.

They are not standalone deployment configurations in this
collective repository.

A final integrated deployment configuration must be completed
and validated collaboratively.

## Security

Never commit real credentials, JWT tokens, private keys,
database dumps or local environment files.

Use environment variables, Kubernetes Secrets and local
secret files.

## Collaboration

Each member contributes deployment manifests, integration
configuration, scripts and documentation for their services.

Individual microservice source code must remain in its own
repository.

See CONTRIBUTING.md for the collaboration workflow.

## Documentation

Historical project documentation:

- docs/PROJECT_HISTORY_LAB5_LAB9.md
- docs/LAB8_INTEGRATION_CONTRACTS.md
- docs/LAB8_INTEGRATION_GUIDE.md
- docs/LAB9_JWT_VALIDATION.md
- docs/LAB9_MTLS_VALIDATION.md
- docs/LAB9_OAUTH2_VALIDATION.md
- docs/LAB9_HPA_VALIDATION.md

## Collective Integration Contracts

The [Contract Registry](docs/contracts/README.md)
defines the shared integration interfaces and
service-owner responsibilities.

| Service | Contract | Validation status |
|---|---|---|
| Auth | [Auth Contract](docs/contracts/AUTH_CONTRACT.md) | Source-audited |
| Shipping | [Shipping Contract](docs/contracts/SHIPPING_CONTRACT.md) | Source-audited |
| Catalog | [Catalog Contract](docs/contracts/CATALOG_CONTRACT.md) | Source-audited; Catalog-only integration |
| Analytics | [Analytics Contract](docs/contracts/ANALYTICS_CONTRACT.md) | Source-audited; Catalog projection path |
| Order | [Order Contract](docs/contracts/ORDER_CONTRACT.md) | Owner confirmed (standalone mode validated) |
| Inventory | [Inventory Contract](docs/contracts/INVENTORY_CONTRACT.md) | Owner-confirmed contract with documented integration limitations |
| Payment | [Payment Contract](docs/contracts/PAYMENT_CONTRACT.md) | Draft |

Shared architectural conventions are documented in the
[Integration Contract](docs/contracts/INTEGRATION_CONTRACT.md).

Historical semester documentation remains preserved.

Full collective integration requires confirmation
and validation by the participating service owners.

## Catalog and Analytics final integration

Owner: **HAMROUDI Ayoub**. Published Docker Hub repositories:
[Catalog](https://hub.docker.com/r/hamroudi/catalog-service) and
[Analytics](https://hub.docker.com/r/hamroudi/analytics-service).
Version tags and verified manifest digests are recorded in the contracts.
No microservice application sources are added here.

`compose.catalog-analytics.yaml` is a dedicated deployment; it does not amend
the historical LAB6/LAB8 Compose files. It expects an existing reachable Kafka
network/broker, creates private Catalog PostgreSQL and Analytics MySQL volumes,
and enables **Catalog observations only**. Optional Gateway configuration keeps
Auth/Shipping entries and adds Catalog. Analytics has no public Gateway route.

Kubernetes bases: `kubernetes/catalog/` and `kubernetes/analytics/`.
The isolated namespace overlay is `kubernetes/final-catalog-analytics/`.
It does not deploy partner services or create Kafka. Since CAT01, Catalog uses
Kafka in default with an explicit local DNS alias for its advertised hostname.
Apply kubernetes/catalog-gateway-link separately to keep the Gateway allowed
short hostname while reaching Catalog across namespaces.

See [deployment, targeted validation and remaining blockers](docs/CATALOG_ANALYTICS_INTEGRATION.md).
**Do not describe this as full collective integration:** Catalog2.1.0 supports
Auth opaque OAuth2 through verified HTTPS introspection. Production secrets and
CA provisioning still require operator checks. Auth/Shipping discrepancies documented during CAT01 are addressed by Analytics 2.0.0;
production activation still requires owner-confirmed topics and coordinated acceptance.
Historical validation counts are not new collective tests.


## CAT01 â€” Catalog PostgreSQL / Auth finalization

Catalog2.1.0 removes SQLite from its active implementation/image, uses real Auth
opaque supplier introspection and preserves HS256 ADMIN CRUD and Kafka v1.
Use `kubernetes/catalog-final` to deploy Catalog alone, with its namespace,
private PostgreSQL/PVC, HPA and Kafka DNS alias. Provision the namespace-local
OAuth CA and credentials first; never deploy Analytics as part of this update.
See [Catalog CAT01 delivery](docs/CATALOG_CAT01_VALIDATION.md) for actual tests,
digests, commands and limits. The combined baseline Compose requires Auth TLS
credentials now; partner services and their source/configurations are preserved.

## ANA03 — Analytics 2.0.0 / MySQL / secured reports

Owner HAMROUDI Ayoub. Independent source and Docker Hub links above remain unchanged.
Use `compose.analytics-mysql.yaml` for Analytics alone, or the final combined Compose
for both owned services. Historical LAB4/LAB8/LAB9 files and partner services are preserved.
MySQL is private, TLS-required, persistent; DDL migration uses a separate account.
The runtime is MySQL-only; no historical DB or source-code directory is included.

Kubernetes: `kubernetes/analytics-final` deploys into a **new** isolated namespace,
with MySQL/PVC, Secrets references, migration Job, one Analytics replica and probes.
Provision secrets/CA first; Kafka must be reachable, including advertised metadata DNS.
Do not apply the old combined overlay into a historical namespace as a migration shortcut.
The old Analytics SQLite PVC definition is retained as an archive and is not mounted.

[Analytics contract](docs/contracts/ANALYTICS_CONTRACT.md) and
[deployment, validation and limits](docs/ANALYTICS_ANA03_DELIVERY.md).
228 consolidated tests and real Compose/Kubernetes proofs are reused from ANA02;
new ANA03 checks are distinguished explicitly. Reports require JWT ADMIN even when
accessed directly. No public Analytics Gateway route is enabled: its prefix and
host allowlist changes still require collective owner agreement. Order/Inventory
remain blocked, Shipping/Payment collective paths unconfirmed. No full-platform
acceptance or automatic PR merge is claimed.
