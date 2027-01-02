# Collective Microservices - Shared Integration Contract

## 1. Purpose

This contract defines shared integration conventions
for the DSBD microservices architecture.

It distinguishes implemented and previously tested
interfaces from proposed collective requirements.

## 2. Service registry

| Service | Gateway prefix | Internal address | Status |
|---|---|---|---|
| Auth | /auth | http://auth-service:8081 | Configured |
| Shipping | /shipping | http://shipping-service:9192 | Configured |
| Catalog | /catalog | http://catalog-service:8082 | Owner/source confirmed; focused path |
| Analytics | None (not exposed) | http://analytics-service:8087 | Catalog read model only |
| Order | /orders | http://orders-service:8084 | Historical |
| Inventory | /inventory | http://inventory-service:8083 | Owner/source confirmed; collective E2E pending. |
| Payment | /payments | To be confirmed | Pending |

The Kubernetes static registry now contains Auth, Shipping and Catalog.
Analytics is intentionally absent from the public Gateway.

Other service addresses must be confirmed and added
by their responsible developers.

## 3. Gateway contract

The FastAPI Gateway listens on port 8080.

It forwards supported HTTP methods to the selected
registered service.

The service prefix is removed before forwarding.

Example:

/auth/api/auth/login/

is forwarded to:

http://auth-service:8081/api/auth/login/

The Gateway preserves upstream response status codes
and forwards request bodies, query parameters and
appropriate headers.

| Condition | Status |
|---|---|
| Unknown microservice prefix | 404 |
| Unavailable service | 503 |
| Disabled dynamic registration | 403 |

The upstream HTTP client uses a 15-second timeout
configuration.

The current Kubernetes deployment disables dynamic
service registration.

Configuration variables:

- GATEWAY_STATIC_SERVICES
- GATEWAY_ALLOW_DYNAMIC_REGISTRATION

## 4. Security boundaries

Three distinct mechanisms are used:

| Mechanism | Purpose |
|---|---|
| User JWT | User authentication and role authorization |
| OAuth2 | Scoped machine-to-machine authorization |
| mTLS and technical JWT | Order-to-Shipping read access |

These mechanisms are not interchangeable.

User JWT verification must enforce service-specific
authorization rules.

OAuth2 scopes must be checked by the Resource Server.

The technical Order JWT must remain read-only.

## 5. Dedicated security interfaces

| Interface | Address |
|---|---|
| OAuth2 token issuance | https://auth-oauth-service:9443/oauth/token/ |
| OAuth2 introspection | https://auth-oauth-service:9443/oauth/introspect/ |
| Order shipment lookup | https://shipping-mtls-service:9443/api/shipments/order/{order_id} |

These dedicated interfaces are not intended to be
accessed through the ordinary HTTP Gateway routes.

## 6. Kubernetes proxy architecture

Auth and Shipping Django applications listen on
loopback addresses inside their respective pods.

NGINX sidecars expose the ordinary HTTP interfaces
and dedicated secure interfaces.

The Gateway routes ordinary requests to the
Kubernetes services.

OAuth2 and mTLS clients use their dedicated
HTTPS services.

The shared historical NGINX access path is separate
from the FastAPI Gateway implementation.

## 7. Database ownership

Each microservice owns its business data.

Known database names:

- auth_db
- shipping_db

Catalog, Order, Inventory and Payment owners must
confirm their final database configurations.

Direct cross-service table modifications are prohibited
by the collective architectural convention.

## 8. Shared Kafka event envelope

```json
{
  "schemaVersion": 1,
  "eventId": "<event-uuid>",
  "eventType": "<event-type>",
  "occurredAt": "<ISO-8601-timestamp>",
  "source": "<service-name>",
  "aggregateType": "<aggregate-type>",
  "aggregateId": "<aggregate-id>",
  "data": {
    "before": null,
    "after": {}
  }
}
```

The agreed partition key is aggregateId.

Event identifiers should be used for consumer
deduplication.

## 9. Kafka topic registry

| Topic | Events | Status |
|---|---|---|
| auth-events | UserCreated | Source-audited |
| shipping-events | ShipmentCreated, ShipmentUpdated | Source-audited |
| catalog-events | ProductCreated, ProductUpdated, ProductDeleted | Catalog/Analytics source-confirmed |

Additional topics require owner confirmation.

Auth and Shipping publish after database commit.

Producer idempotence does not provide end-to-end
exactly-once delivery.

Transactional Outbox is not implemented in the
audited Auth and Shipping services.

## 10. RabbitMQ integration

The current Shipping consumer expects PaymentCompleted
messages through shipping.payment_completed.

Invalid messages are preserved in:

shipping.payment_completed.dlq

The actual Payment producer must be integrated and tested.

The final deployment must run the Shipping consumer
separately from the Shipping REST application.

## 11. Proposed distributed Saga

```mermaid
flowchart LR
    O[Order coordinator] --> I[Inventory reservation]
    I --> P[Payment processing]
    P --> R[RabbitMQ]
    R --> S[Shipping consumer]
```

This diagram represents a proposed integration flow,
not a fully validated distributed Saga.

Compensation operations, authorization, retries and
failure recovery must be agreed collectively.

Shipping local cancellation is implemented.

The technical Order identity cannot currently
perform Shipping cancellation.

## 12. Proposed CQRS integration

The historical architecture proposes event-driven
read models based on Kafka.

A projection consumer should:

- Validate schemaVersion.
- Deduplicate eventId.
- Update projections transactionally.
- Commit offsets after successful persistence.
- Handle duplicate and out-of-order events.
- Maintain its own read-model database.

The proposed dashboard interface and projection
service are not confirmed as implemented.

## 13. Secret management

Actual secrets must never be committed to Git.

This includes:

- Database passwords.
- Django application secrets.
- JWT signing keys.
- OAuth2 client secrets.
- RabbitMQ credentials.
- TLS and mTLS private keys.
- Live authentication tokens.

Use Kubernetes Secrets or appropriate runtime
secret injection.

Example files must contain placeholders only.

## 14. Deployment responsibilities

Each service owner provides:

- Independent source repository.
- Versioned Docker image.
- Deployment and Service manifests.
- Required environment variable names.
- Database migration instructions.
- Required infrastructure dependencies.
- Health and readiness behavior.
- Integration test evidence.

Historical Compose and Kubernetes artifacts are
preserved as semester deliverables.

They are not guaranteed to form a standalone final
deployment without further collective configuration.

## 15. Validation evidence

| Campaign | Previous result |
|---|---|
| Auth automated regression | 54/54 |
| Shipping automated regression | 40/40 |
| Auth and Shipping Postman integration | 17/17 |

Total: 111 successful test executions across these
campaigns, not necessarily 111 distinct test cases.

Historical LAB9 security and HPA evidence remains
available in the project documentation.

No new runtime tests were executed during this
contract documentation phase.

## 16. Collective acceptance criteria

- [ ] All six service repositories confirmed.
- [ ] All required Docker images published.
- [ ] All service addresses confirmed.
- [ ] Final Gateway registry configured.
- [ ] All database migrations verified.
- [ ] User JWT authorization verified across services.
- [ ] Actual Order mTLS integration verified.
- [ ] Actual Payment RabbitMQ integration verified.
- [ ] Payment OAuth2 scope enforcement verified.
- [ ] Inventory OAuth2 scope enforcement verified.
- [ ] Catalog supplier authorization verified.
- [ ] Distributed Saga behavior verified if required.
- [ ] CQRS projections verified if implemented.
- [ ] Final collective deployment validated.
- [ ] Shared documentation reviewed by service owners.

## 17. Known limitations

- Full collective integration remains pending.
- Docker Hub publication must be verified.
- Historical configuration may require adaptation.
- Kafka publication remains best effort in Auth
  and Shipping.
- Exactly-once delivery is not guaranteed.
- Production-grade secret rotation and high
  availability require additional work.

## 18. Catalog / Analytics final contribution and boundaries

See [Catalog](CATALOG_CONTRACT.md), [Analytics](ANALYTICS_CONTRACT.md) and
[targeted deployment evidence](../CATALOG_ANALYTICS_INTEGRATION.md).
Catalog owns catalog_db/catalog; Analytics2.0.0 owns an independent MySQL8.4.13 read model (SQLite1.0 archived).
Their code remains outside this collective repository. Published version tags
are Catalog2.1.0 and Analytics2.0.0, with public digests recorded in the contracts.

Analytics2.0.0 preserves Catalog/Auth/Order/Shipping history and adds Payment
observations, common journal/deduplication and secured multidomain reports.
UserCreated and real ShipmentUpdated shapes are now supported; the earlier
consumer mismatch is resolved in Analytics without rewriting partner contracts.
Only Catalog/Auth actual producer paths were exercised in isolation. Shipping/
Payment contract tests are not a collective business E2E; Order Kafka and Inventory
remain blocked. This is not a globally validated Saga/dashboard or financial truth.
See the updated Analytics contract and ANA03 delivery for exact activation gates.

CAT01 Catalog2.1.0 implements Auth opaque token introspection over verified HTTPS,
products:write and ownership using authenticated client_id. Legacy user JWT remains
HS256, with Catalog Base64(UTF8(Auth raw key)). Test-environment compatibility is
verified separately from production secret/certificate provisioning. No scopes
are converted into ADMIN. See Catalog contract and CAT01 delivery evidence.

Historical LAB6/LAB8 Compose and all partner deployment assets remain unchanged,
except the explicit Catalog entry added to the Gateway's static service map.
The dedicated Compose file does not rebuild microservice images. Kubernetes
bases may be placed in the same new collective namespace as its broker/Gateway;
the isolated overlay does not silently connect a differently advertised broker.
No historical namespace is modified by validation.


## CAT01 namespace routing

Catalog2.1.0 uses PostgreSQL exclusively. Deploy Catalog alone with
kubernetes/catalog-final and, after checking for a name conflict, apply
kubernetes/catalog-gateway-link in default. Its ExternalName catalog-service
points to Catalog's namespace while preserving the Gateway's fixed hostname
allowlist and unmodified code/config. Catalog has a local ExternalName kafka
pointing to kafka.default.svc.cluster.local, covering metadata-advertised kafka.
The Auth HTTPS FQDN must be covered by its certificate SAN, with trusted CA and
Resource Server credentials projected into the Catalog namespace. No Secrets
are shared implicitly across namespaces. No Analytics manifests are changed.

## ANA03 Analytics MySQL / authorization boundary

Kafka ingestion is independent of Gateway. Runtime is MySQL-only, private TLS DB,
DDL migration identity separate from CRUD runtime, one replica and persistent PVC.
Reports require valid HS256 ADMIN directly and through any future Gateway route;
health/status only are public, raw invalid reports denied by default. Do not map
OAuth scopes or Catalog supplier opaque tokens into ADMIN. New Gateway analytics
prefix/host allowlist and exposure policy require collective review; Gateway
source/config remains unchanged in this contribution. The targeted isolated
Gateway200/401/403 proof does not authorize a public collective route.

Historical LAB4/LAB8/LAB9 assets are preserved. Use the dedicated new Analytics
Compose/namespace; no automatic migration of an old SQLite volume or existing
consumer group is performed. No private history, dump, secret or complete service
source is included. Analytics2.0.0 digest and independent commit are recorded in
its contract and the ANA03 delivery note. Collective merge requires review.
