# Analytics Service - Collective Integration Contract

## 1. Identification

- Owner: HAMROUDI Ayoub.
- Repository: https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Analytics
- Image: `hamroudi/analytics-service:1.0.0`.
- Verified public manifest: `sha256:b1be3dd8638c1b12a0332fffb34ce9644d9ccdce81eefdc159f31dc46dfb9363`.
- Java17 / Spring Boot4.1.2 / Spring Kafka / JDBC / SQLite JDBC3.54.1.0.
- Internal HTTP: `http://analytics-service:8087`; **no Gateway prefix**.
- Status: source-audited, historical207passed/1ignored; focused new Catalog path only.

## 2. Responsibilities and source of truth

Independent event journal, durable read models/CQRS projections, observed event
statistics and price history. No direct access to Catalog or partner databases,
no writes to their business data, no transactional Saga coordinator. REST is
read-only; projections are populated from accepted Kafka events.
The independent repository's `src/` and docs are authoritative.

## 3. REST and errors

| GET path | Shape / condition |
|---|---|
| /analytics/status | consumerRunning boolean and lifecycle-only explanation |
| /analytics/stats | Catalog acceptedEvents/created/updated/deleted, receivedRecords by status, scope |
| /analytics/event-types | ProductCreated/ProductUpdated/ProductDeleted counts |
| /analytics/events | items of accepted unique events, limit/offset |
| /analytics/invalid-events | rejected/legacy receipts and rawPayload under payload policy |
| /analytics/products/{id}/prices | productId string, items(eventId,occurredAt,oldPrice,newPrice), limit/offset |
| /analytics/auth/stats | Optional flag, loopback only |
| /analytics/orders/stats, /events, /{uuid}/history | Optional flag, loopback only |
| /analytics/shipping/stats, /events, /{uuid}/history | Optional flag, loopback only |

Default200; collectionslimit50(1..200),offset0(≥0). Orders/Shipping pagination:
limit50(1..100), optional positivebeforeReceiptId cursor and canonicalUUID path.
Invalid paging/types400; absent price history200 with emptyitems; unknown/disabled
route404; unsupported method405; unhandled SQL error can be500. No uniform custom
error JSON is promised. No REST mutation, reset endpoint, auth or CORS added.

Example Catalog-only statistics after one full observed lifecycle:

```json
{"acceptedEvents":3,"created":1,"updated":1,"deleted":1,"receivedRecords":{"ACCEPTED":3,"DUPLICATE":0,"LEGACY_DEMO":0,"REJECTED":0},"scope":"Observed Catalog events only; not current catalog size, stock or revenue"}
```

The health endpoint is **not** a broker-reachability/lag guarantee. Readiness and
Compose health require HTTP plus consumerRunning=true; liveness isTCP to avoid
restart loops on a temporary Kafka failure. Offset/receipt checks are separate.

## 4. Kafka ingestion, database and delivery

Default topiccatalog-events, groupcatalog-analytics-final-v1 in these new manifests;
stable group must remain paired with its own volume. String key/value,
auto.offset.reset=earliest, auto-commitfalse, ackRECORD, concurrency1,
missing-topics-fataltrue and no automatic topic creation. Invalid records are
classified, not silently converted into business events.

Catalog accepts the v1 envelope and unchanged six-field snapshots above. UUID
eventId, source/type/key/identity and before/after coherence are validated.
BigDecimal prices are stored as decimalTEXT for price history. DuplicateeventId
with same normalized content does not reapply effects; conflicting content is
rejected. Topic/partition/offset coordinates prevent replaying the same receipt
into the same DB. New group+new DB is required for an independent fresh replay.

SQLite path`/app/data/analytics.db`, private named volume/PVC, Hikari pool1;
foreign_keysON. Atomic migrationsV1global journal/V2Auth/V3Orders/V4Shipping run
before listeners. Empty databases initialize automatically; legacy migrations
require explicit authorized-copy opt-in. Checksums/schema/integrity are checked;
manual migration-file changes or unexpected schema fail startup, never reset data.
SQLite commit precedes Kafka offset commit; re-reading is possible and handled by
deduplication. No distributed exactly-once, no Outbox recovery for events never
published, no HA. Kafka receipt order is not authoritative business chronology.

## 5. Domain compatibility matrix

| Domain | Released Analytics expects | Current collective contract | Status |
|---|---|---|---|
| Catalog | ProductCreated/Updated/Deleted, Product, sourcecatalog-service | Same v1 envelope/snapshots/key | Compatible; focused runtime test |
| Auth | UserRegistered with exactly{id,role}; LoginSucceeded/Failed | UserCreated with{id,role,createdAt}; no login events | **Incompatible** |
| Orders | OrderCreated, OrderStatusChanged, OrderCancelled; exactdata.before/after/changeOrigin; id/status/total/standalone | Producer/event contract not confirmed by owner | Unverified |
| Shipping | ShipmentCreated/ShipmentStatusChanged; exactdata includeschangeOrigin | ShipmentCreated/ShipmentUpdated; data lackschangeOrigin | **Incompatible**, including creation shape |

Enabling incompatible sources would quarantine/reject them, not produce correct
statistics. No adapter or partner schema change is hidden in this PR. The baseline
therefore enables **catalog only**. Coordinated producer/consumer versioning and
new isolated tests are required before enabling the other domains.
Auth and Shipping examples in their source-owned docs were read for this audit;
historical fixtures passing tests do not prove current producer interoperability.

## 6. Security and opt-in gates

No coordinated JWT/OAuth authorization is implemented in Analytics. Do not expose
this API publicly or through the Gateway. Local Compose ports bind127.0.0.1;
Kubernetes service is ClusterIP, with no Ingress/NodePort here. This alone is not
an authorization boundary against untrusted in-cluster clients.

Catalog-only image runsSERVER_ADDRESS=0.0.0.0 for container reachability. Optional
Auth/Orders/Shipping report flags require a loopbackserver address; mode=test also
requires isolated topic/group prefixes. These guards remain unchanged. Production
mode confirmations are operator assertions, not automatic producer detection.
Payload policies redact Auth/Order/Shipping quarantines; Catalog invalid payloads
can be returned by the API. Logs/DB access still need a confidentiality policy.

## 7. Configuration and dependencies

Required reachable broker/topic. Variables: KAFKA_BOOTSTRAP_SERVERS,
ANALYTICS_TOPIC, ANALYTICS_GROUP_ID, ANALYTICS_DATABASE_URL,
ANALYTICS_CONSUMER_ENABLED, ANALYTICS_ENABLED_DOMAINS, SERVER_ADDRESS, ANALYTICS_PORT.
The new deployment fixesenabledDomains=catalog; adding domains requires an explicit
reviewed override and compatible contracts, not merely a boolean env change.

Auth optional: ANALYTICS_AUTH_TOPIC/GROUP_ID/MODE/PRODUCER_READY/TOPIC_CONFIRMED/REPORTS_ENABLED.
Orders topic/group variables are ANALYTICS_ORDER_TOPIC/GROUP_ID, while settings
use ANALYTICS_ORDERS_MODE/PRODUCER_READY/TOPIC_CONFIRMED/REPORTS_ENABLED.
Shipping uses ANALYTICS_SHIPPING_* equivalents. Never share groups between domains.

## 8. Deployment and persistence

Public1.0.0, UID10001, port8087, persistent volume/app/data. Kubernetes **one replica**,
Recreate strategy, RWO PVC; no HPA. Even RWO can permit multiple same-node mounts:
it does not make multi-instance SQLite validated. No source code or historical DB
is bundled into this collective repository; only image/deployment contracts.

## 9. Validation and limitations

Historical207tests passed, one authorized historical-backup test ignored; real
isolated Kafka suites covered all four domains with synthetic producers. Those
results do not validate new Auth/Shipping contracts. New focused runtime evidence
and Docker/Kubernetes validation scope: [integration report](../CATALOG_ANALYTICS_INTEGRATION.md).
Metrics count observed accepted events, never full current Catalog, stock,
collected revenue or completeness beyond Kafka retention. No public dashboard,
collective authentication, provider alignment or Saga completion is claimed.
