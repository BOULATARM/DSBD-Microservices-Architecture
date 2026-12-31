# Collective Microservices - Contract Registry

## 1. Purpose

This directory defines the integration contracts for
the collective DSBD microservices architecture.

Each microservice maintains its own independent source
repository and Docker image.

The individual repositories are the authoritative
references for implementation-specific contracts.

This collective repository documents shared interfaces,
integration requirements and validation responsibilities.

## 2. Service contract registry

| Service | Responsible developer | Contract | Status |
|---|---|---|---|
| Auth | Mouad Boulatar | [Auth](AUTH_CONTRACT.md) | Source-audited |
| Shipping | Mouad Boulatar | [Shipping](SHIPPING_CONTRACT.md) | Source-audited |
| Catalog | Ayoub | [Catalog](CATALOG_CONTRACT.md) | Owner confirmation required |
| Order | Rachida | [Order](ORDER_CONTRACT.md) | Owner confirmation required |
| Inventory | To be confirmed | [Inventory](INVENTORY_CONTRACT.md) | Draft |
| Payment | To be confirmed | [Payment](PAYMENT_CONTRACT.md) | Draft |

Shared rules:

[INTEGRATION_CONTRACT.md](INTEGRATION_CONTRACT.md)

## 3. Contract status definitions

- Source-audited: checked against the implementation.
- Previously tested: supported by historical test results.
- Owner confirmation required: historical information
  must be confirmed against the current implementation.
- Draft: proposed integration requirements, not a
  validated implementation.
- Integrated: successfully tested with actual services.

Individual validation does not imply complete collective
integration.

## 4. Contribution requirements

Each service owner must provide:

- Independent GitHub repository URL.
- Docker Hub image and version.
- REST endpoints and request/response schemas.
- Authentication and authorization requirements.
- Event producer and consumer contracts.
- Database ownership.
- Environment variable names.
- Deployment configuration.
- Error handling and idempotence rules.
- Test results and known limitations.

Actual credentials must not be included.

## 5. Contract change management

Breaking changes must be communicated to affected
service owners before integration.

Changes should be submitted through feature branches
and reviewed pull requests.

The individual implementation contract and collective
integration contract must remain consistent.

## 6. Historical documentation

The previous LAB8 integration contracts remain available:

[LAB8 integration contracts](../LAB8_INTEGRATION_CONTRACTS.md)

Historical contracts are preserved as project evidence.

They must not be interpreted as proof that every
proposed integration is currently implemented.

## 7. Current validation scope

Auth and Shipping contracts were audited against their
individual implementation baselines.

Previous automated regression results:

- Auth: 54/54.
- Shipping: 40/40.
- Integrated Auth/Shipping Postman campaign: 17/17.

No new runtime tests were executed during this
documentation phase.

Full collective integration remains pending.
