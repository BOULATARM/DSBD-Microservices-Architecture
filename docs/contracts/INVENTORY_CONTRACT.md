# Inventory Service - Collective Integration Contract

## 1. Identification

| Field | Value |
|---|---|
| Responsible developer | Mohamed Amine GHAZLI ([ghazlio00o](https://github.com/ghazlio00o)) |
| Service | `inventory-service` |
| Independent repository | [ghazlio00o/inventory-service](https://github.com/ghazlio00o/inventory-service) at [5645373c9e88](https://github.com/ghazlio00o/inventory-service/tree/5645373c9e88787b8ec54724d11e7013d7e50c8b) |
| Internal REST | `http://inventory-service:8083` (port `8083`) |
| Gateway prefix | `/inventory` |
| Internal gRPC | `grpc:50051` in the isolated stack |
| Stack | Node.js 24, Express.js 5, TypeScript, Prisma 7, Python 3.11, gRPC, Apache Kafka and PostgreSQL |
| Delivery | Three versioned [Docker Hub images](https://hub.docker.com/r/ghazlio00o/inventory-service) in section 13 |
| Status | Owner-confirmed source contract. Collective integration pending. |

## 2. Business responsibilities

Inventory owns physical units (`quantity`), held units (`reservedQuantity`), availability,
reservations and movement history. A check is advisory. Only a successful reservation
holds units across the entire basket. Release compensates a hold without increasing physical stock.
The transactional outbox feeds a separate, eventually consistent CQRS projection.

Catalog owns product information. Order owns the order lifecycle, orchestration and recovery.
Payment processes payments. Shipping manages shipments. Inventory neither charges customers
nor decides when an order is cancelled.

## 3. Architecture

```mermaid
flowchart LR
    G[Gateway] --> W[REST writer]
    O[Order 2.2] -. REST pending .-> W
    A[gRPC adapter] --> W
    W --> D[(PostgreSQL write DB and outbox)]
    D --> P[Publisher] --> K[Kafka] --> C[Consumer]
    C --> R[(PostgreSQL read DB)]
    W --> B[Dashboard API] --> R
    S[Registration worker] --> G
```

The solid paths describe the isolated deployment. The collective [Gateway](../../api-gateway/proxy.py)
strips the first segment and forwards Authorization. Its [discovery map](../../api-gateway/discovery.py)
already maps `inventory` to `inventory-service`. The [worker](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/containers/register.py)
checks `GET /registry/services` every five seconds and restores a missing entry after restart
with `POST http://gateway:8080/registry/register`. It retries conflicts without overwriting them.

```json
{"name":"inventory-service","address":"http://inventory-service:8083"}
```

## 4. REST API contract

The internal column gives example requests. GETs have no body. Send POSTs as
`application/json` using section 5. Only the dashboard currently requires credentials.
Keep these routes private until section 12 is enforced. GETs and checks have no business side effects.

| Method | Internal request | Gateway path | Purpose and success | Route-specific failures |
|---|---|---|---|---|
| GET | `/health` | `/inventory/health` | Liveness, 200 `{"status":"ok","service":"inventory"}` | No dependency check |
| GET | `/health/ready` | `/inventory/health/ready` | Write DB query, 200 `{"status":"ready","service":"inventory"}` | 503 `{"status":"unavailable","service":"inventory"}` |
| GET | `/api-docs` | `/inventory/api-docs` | Swagger UI, 301 to trailing slash then 200 HTML internally | Use `/inventory/api-docs/` directly. The proxy does not rewrite Location. |
| GET | `/api/inventory/42` | `/inventory/api/inventory/{productId}` | Current write-side stock, 200 example below | 400 invalid ID, 404 `INVENTORY_NOT_FOUND` |
| POST | `/api/inventory/check` | `/inventory/api/inventory/check` | Whole basket, 200 `{"available":true}` or `{"available":false}` for missing or insufficient stock | 400 invalid input |
| POST | `/api/inventory/reserve` | `/inventory/api/inventory/reserve` | Hold or matching replay, 200 `{"success":true}` | 400, 404, 409 (section 5) |
| POST | `/api/inventory/release` | `/inventory/api/inventory/release` | Compensate or matching replay, 200 `{"success":true}` | 400, 404, 409 (section 5) |
| GET | `/api/dashboard/inventory` | `/inventory/api/dashboard/inventory` | Projection, 200 example below. Send `Authorization: Bearer <READ_TOKEN>` without query parameters. | 400 query, 401 absent/invalid bearer, 404 relay disabled, 503 unavailable, 504 relay timeout (8 s) |

Stock for product 42 after holding two units (`stock` aliases `availableQuantity`) and
the corresponding dashboard after catch-up, assuming one product:

```json
{"productId":42,"stock":8,"quantity":10,"reservedQuantity":2,"availableQuantity":8}
```

```json
{
  "totalProducts": 1, "totalQuantity": 10, "reservedQuantity": 2,
  "availableQuantity": 8, "outOfStockProducts": 0, "lowStockProducts": 1,
  "lowStockThreshold": 10, "lastUpdatedAt": "2026-12-20T12:00:00+00:00",
  "products": [{"productId":42,"quantity":10,"reservedQuantity":2,"availableQuantity":8}]
}
```

Zero availability counts separately from positive values up to the threshold.
An empty projection has a null timestamp. Never authorize a purchase from this snapshot.
The [writer](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/src/app.ts) limits JSON to 100 KB. Common failures include 403
`CORS_ORIGIN_DENIED`, 404 `ROUTE_NOT_FOUND` and 500 `INTERNAL_ERROR`.
Gateway transport failures can return 503 independently. Dashboard errors use `error`,
for example `{"error":"unauthorized"}`.

## 5. Reservation and release contract

Use this exact body for both mutations. For check, `orderId` can be omitted.

```json
{
  "orderId": "order-123",
  "items": [{"productId": 42, "quantity": 2}]
}
```

[Validation](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/src/validators/inventory.validators.ts) requires a stable string
`orderId` (1-200 characters after trimming) for reserve and release. Send 1-100 lines.
IDs and quantities are JSON integers from 1 through 2147483647, including each combined
quantity. Extra body or item fields are rejected. The [service](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/src/services/inventory.service.ts)
sums duplicates and sorts by product ID before comparison. One order identifies one reservation.
Matching retries while RESERVED and matching releases after RELEASED add no movements or events.
Partial release and reopening are unsupported.

| HTTP | Writer code | Caller action |
|---|---|---|
| 400 | `INVALID_JSON`, `VALIDATION_ERROR` | Correct JSON or schema. Validation may include `details`. |
| 404 | `PRODUCT_NOT_FOUND` | Provision missing stock before retrying reserve. |
| 404 | `RESERVATION_NOT_FOUND` | Check the order ID and reconcile the missing hold. |
| 409 | `INSUFFICIENT_STOCK` | Reject the basket. No partial hold remains. |
| 409 | `RESERVATION_CONFLICT` | Check basket mismatch or a reserve after release. |
| 409 | `INVENTORY_INCONSISTENT` | Stop and investigate missing rows or unsafe decrements. |
| 409 | `RESERVATION_RETRY`, `RELEASE_RETRY` | Retry with bounded backoff and identical input. |

```json
{"code":"INSUFFICIENT_STOCK","message":"Insufficient stock for one or more products."}
```

## 6. Order Saga integration

[Order 2.2, section 9.6](ORDER_CONTRACT.md) matches the current REST body and
[deployment settings](../../kubernetes/order/deployment.yaml) (`STANDALONE=0`,
`USE_GRPC=0`, `INVENTORY_URL=http://inventory-service:8083`).

1. Order validates products, generates the final order ID and may check availability.
2. Reserve before persisting the order. A successful check cannot prevent a concurrent sale.
   Order documents a client-facing 409 on definitive reserve rejection.
3. If persistence fails after reservation, release with the same ID and basket.
   On eligible cancellation, reuse both. Order also needs Shipping mTLS and its read-only technical JWT.
4. Order documents three attempts with increasing delay on network failures, 5xx and the
   two retry codes. Replay ambiguous outcomes identically. Order treats release 404 as
   no hold and continues cancellation. It must reconcile uncertain outcomes, including
   a late reserve after a timeout, and escalate exhausted compensation retries.

Order reports tests with substitute Inventory and Catalog services. Historical
[Lab 8 Compose](../../compose.lab8.yaml) sets `STANDALONE=1`. Neither demonstrates
a real collective Saga. Test success, rejection, persistence failure, cancellation and
replay against real services with stock and movement assertions.

## 7. gRPC integration

The [adapter](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/docs/lab4_grpc_demo.py) implements only
`/inventory.order.v1.OrderInventory/CheckAvailability` from the
[proto](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/docs/order_inventory.proto). `CheckAvailabilityRequest.items` (field 1)
contains 1-100 repeated `StockItem` messages with positive int32 `product_id` (1)
and `quantity` (2). The same combined limits apply. `CheckAvailabilityResponse.available`
(bool, field 1) is false for missing or insufficient stock.

Use a private plaintext channel to `grpc:50051` and a finite caller deadline.
The adapter calls REST check with the smaller of five seconds and the remaining budget.
Expect `INVALID_ARGUMENT` for bad input, `DEADLINE_EXCEEDED` on timeout,
`UNAVAILABLE` for connectivity or backend outages and `INTERNAL` for unexpected responses.
`ReserveStock`, `ConfirmReservation` and `ReleaseReservation` are proposals only.
Order 2.2 currently selects REST.

## 8. Catalog integration

[Catalog](CATALOG_CONTRACT.md) assigns a BIGINT identity. Map its product ID unchanged
to `productId` or `product_id` only within the positive int32 range. Reject overflow
before calling Inventory. Never truncate or reuse an ID. A Catalog record does not
guarantee stock exists (sections 4-5). Container bootstrap starts empty. Agree on an
owner-controlled initial load for matching IDs and physical quantities before ordering.
The [development seed](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/prisma/seed.ts) is for disposable data only.
There is no automatic Catalog event subscription, stock creation, manual adjustment or
deletion API. Coordinate discontinuation and outstanding reservations before retiring IDs.

## 9. Database ownership

Inventory alone manages two PostgreSQL databases on a dedicated instance. Other services
must use the API and must never modify Inventory tables directly.

| Store | Tables and constraints | Runtime access |
|---|---|---|
| `lab8_history` | `inventory` keyed by product, `reservation` unique by order, `reservation_item` references reservation, `stock_movement` references stock and optionally reservation, `inventory_outbox` holds versioned snapshots | Prisma `lab8_writer` changes holds and records movements. `lab8_outbox` publishes pending rows. |
| `inventory_dashboard_history` | `inventory_projection` per product and `processed_events` per event UUID | `lab8_consumer` updates both atomically. `lab8_api` reads the projection. |

The [migrations](https://github.com/ghazlio00o/inventory-service/tree/5645373c9e88787b8ec54724d11e7013d7e50c8b/prisma/migrations) enforce `quantity >= 0`,
`reservedQuantity >= 0` and `reservedQuantity <= quantity`. Compute
`availableQuantity = quantity - reservedQuantity`. Each mutation uses a serializable
transaction and [ordered row locks](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/src/repositories/inventory.repository.ts).
Recheck all quantities under lock and roll back the basket on failure. Retry recognized
serialization or uniqueness conflicts up to four total attempts per call.
Movement history and trigger-generated outbox entries commit with the stock change.

## 10. Kafka and transactional outbox

The [publisher](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/dashboard/publisher.py) sends JSON to `inventory.events.v1.history`
with a UTF-8 decimal product key (here `42`). The Kafka value for a reservation is:

```json
{
  "schemaVersion": 1,
  "eventId": "20eb2866-2bbf-4269-9c38-7c044c8ac8de",
  "eventType": "inventory.stock.reserved",
  "occurredAt": "2026-12-20T12:00:00Z",
  "source": "inventory-service",
  "aggregateId": 42,
  "aggregateVersion": 2,
  "correlationId": "order-123",
  "payload": {
    "productId": 42, "quantity": 10, "reservedQuantity": 2,
    "availableQuantity": 8, "orderId": "order-123"
  }
}
```

| Event type | Trigger | Snapshot for this example |
|---|---|---|
| `inventory.stock.created` | Stock insert | Version 1, 10 available. Omit `orderId` and `correlationId`. |
| `inventory.stock.reserved` | RESERVED movement | Version 2, 8 available. Both identifiers match. |
| `inventory.stock.released` | RELEASED movement | Version 3, 10 available. Both identifiers match the original order. |

Each event has a distinct UUID and UTC timestamp. Publish the oldest pending version per
product first, with transactional Kafka writes and `acks=all`. Ordering is per partition,
with no global order across products. Retry failures with backoff. A crash after Kafka
commit but before marking SQL publication can repeat delivery (at least once).

The [consumer](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/dashboard/runtime.py) uses `dashboard_history_v1` and `read_committed`.
It validates the key and payload, checks duplicate UUIDs against a fingerprint and applies
only newer versions to active rows. SQL commits before offset acknowledgement.
Conflicting duplicates fail validation. Investigate persistent failures before replay.

## 11. Analytics integration

[Analytics](ANALYTICS_CONTRACT.md) lists Inventory as blocked with no agreed consumer.
The [shared envelope](INTEGRATION_CONTRACT.md) aligns on UUID, schema version, type,
source, UTC time and aggregate key. Inventory emits a numeric aggregate ID, an explicit
version and a current `payload`. It supplies neither `aggregateType` nor `data.before`
and `data.after`. Agree on ID serialization, event names, aggregate type, snapshot mapping
and treatment of missing prior state. Do not fabricate history. Approve a Kafka broker,
reachable advertised endpoints, topic, separate group and replay test before enabling ingestion.
No Inventory RabbitMQ feed is defined.

## 12. OAuth2 and security

| Status | Boundary |
|---|---|
| Implemented and verified in isolation | Dashboard validates a static bearer with `READ_TOKEN`. Missing or incorrect credentials return 401. |
| Implemented, collective test pending | Writer relays Authorization to the dashboard. Registration and Gateway forwarding need validation in this deployment. |
| Required by [Auth](AUTH_CONTRACT.md) and [Lab 9](../LAB9_OAUTH2_VALIDATION.md) | `inventory-client` requests `inventory:read` and `inventory:write`. Inventory must use separate `inventory-resource-server` credentials for HTTPS Basic-authenticated `POST https://auth-oauth-service:9443/oauth/introspect/` with trusted CA and hostname verification. |
| Pending implementation | Reject missing or inactive tokens, fail closed on introspection errors and require `inventory:read` for protected reads/checks and `inventory:write` for mutations. Test missing scopes and cross-client denial. |

Lab 9 validates Auth infrastructure. The writer currently performs no OAuth2 introspection
or scope checks. Order sends no Inventory token. Agree on caller grants and secure gRPC
access before exposure. CORS and the dashboard bearer cannot enforce these requirements.

## 13. Docker and Kubernetes

Public Linux/amd64 images match the [Dockerfile](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/Dockerfile) targets and source revision.

| Target | Versioned image | Role |
|---|---|---|
| writer | `ghazlio00o/inventory-service:writer-5645373c9e88` | Node REST writer and dashboard relay |
| python | `ghazlio00o/inventory-service:python-5645373c9e88` | Key setup, adapter, publisher, consumer, dashboard and registration via separate commands |
| bootstrap | `ghazlio00o/inventory-service:bootstrap-5645373c9e88` | Database and topic provisioning |

[Compose](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/compose.inventory.yaml) builds locally. Run
`docker compose -f compose.inventory.yaml up -d --build` in the independent repository.
Keep PostgreSQL 17.12 and Kafka 4.4.0 on the private backend. Only attach callers to
the edge network. Use the optional `gateway` profile with `COLLECTIVE_GATEWAY_DIR`
for isolated tests only. Reuse the existing Gateway for collective deployment.

| Configuration | Purpose |
|---|---|
| `INVENTORY_DOCKER`, `PORT`, `FRONTEND_ORIGIN`, `INVENTORY_DASHBOARD_PORT` | Container mode, REST 8083, allowed browser origins and optional dashboard relay to 58114 |
| `REST_HOST_PORT`, `GRPC_HOST_PORT`, `GATEWAY_HOST_PORT` | Loopback bindings default to 8083, 50051 and 8080 |
| `LAB8_DB_PORT`, `LAB8_KAFKA_PORT` | Internal `db:5432` and `kafka:9092` |
| `READ_GROUP`, `READ_PORT`, `LOW_STOCK_THRESHOLD`, `OUTBOX_BATCH`, `OUTBOX_POLL_SECONDS` | Consumer group, dashboard listener, threshold and publisher tuning |
| `POSTGRES_PASSWORD_FILE`, `DATABASE_URL`, `PUBLISH_PASSWORD`, `READ_CONFIG`, `READ_TOKEN`, native `LAB8_PASSWORD` | Private provisioning and role settings. Restrict mounted files and use managed Secrets in shared environments. |

Wait for database and broker health before [bootstrap](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/dashboard/container_setup.py).
On fresh dedicated stores, [provisioning](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/dashboard/provisioning.py) applies Prisma
migrations as `lab8_owner`, initializes the [read schema](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/dashboard/schema.sql),
topic and role files. Preserve the installation marker and volumes across restarts.
Never initialize shared stores with this procedure. Check writer readiness, dashboard TCP,
gRPC channel readiness, registry mapping and projection progress independently.

For isolated [kind deployment](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/kubernetes/README.md), run [build](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/kubernetes/build.ps1)
then [deploy](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/kubernetes/deploy.ps1). [Storage](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/kubernetes/storage.yaml) defines
six Services, PostgreSQL and Kafka StatefulSets and seven PVCs for data, owner and role files.
Wait for the [bootstrap Job](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/kubernetes/bootstrap.yaml) before the seven
[Deployments](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/kubernetes/apps.yaml), including a local Gateway and registration.
Collective manifests, network policies, secrets and broker decisions require a separate contribution.

## 14. Validation evidence

| Scope | Evidence and boundary |
|---|---|
| Automated | Earlier Inventory campaigns reported 90 passing tests across Jest, Windows and Python. This is historical evidence. No full suite rerun for this contract revision. See [tests](https://github.com/ghazlio00o/inventory-service/tree/5645373c9e88787b8ec54724d11e7013d7e50c8b/tests) and [publisher tests](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/dashboard/test_publisher.py). |
| Isolated Compose | Prior PostgreSQL, REST and gRPC checks covered availability, reservation, conflict, release compensation and replay. Three concurrent requests for seven of ten units yielded one success and two conflicts. |
| Local Gateway and CQRS | Prior isolated checks covered registration, authenticated dashboard forwarding and matching Kafka, outbox and projection records. |
| Kubernetes | Prior local kind checks only. The [verification script](https://github.com/ghazlio00o/inventory-service/blob/5645373c9e88787b8ec54724d11e7013d7e50c8b/kubernetes/verify.py) writes fixtures and retains histories. Use disposable stores. |
| Collective | Real Order 2.2, Catalog lifecycle, OAuth2 enforcement, Analytics ingestion and shared cluster acceptance remain unverified. |

## 15. Known limitations

No reservation expiration, confirmation endpoint or post-payment stock consumption exists.
Order and Inventory must agree on expiry, finalization, late payment and reconciliation.
The isolated single-node setup provides no high availability. Resolve the security, provisioning,
event mapping and shared deployment gaps above before collective acceptance.

## 16. Owner completion checklist

- [x] Identify responsible developer.
- [x] Provide independent GitHub repository.
- [x] Provide Docker Hub image.
- [x] Document REST interfaces.
- [x] Confirm service address and port.
- [ ] Validate OAuth2 introspection.
- [ ] Validate read/write scope enforcement.
- [x] Confirm reservation and compensation rules.
- [x] Document database and events.
- [x] Provide deployment manifests and test evidence.
