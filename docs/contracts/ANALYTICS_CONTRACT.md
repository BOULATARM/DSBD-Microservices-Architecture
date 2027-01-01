# Analytics Service — collective integration contract (2.0.0)

## 1. Identification and ownership

Owner: **HAMROUDI Ayoub**. Source: https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Analytics . Docker Hub: https://hub.docker.com/r/hamroudi/analytics-service . Version 2.0.0, tag v2.0.0, source commit `4b56a67ad8709bcc76d2fa2e8305fdcc5a793d64`. Pinned image: `hamroudi/analytics-service:2.0.0@sha256:eaede178e4d79975aae4b336096f095e64bf8dc90e6d70caa511ef250e7898c6`. `latest` is an alias; version1.0.0 is preserved. Java17 / Spring Boot4.1.2 / Kafka / JDBC / MySQL8.4.13. SQLite is absent from the runtime, retained only in offline transfer/archive tests.

Internal HTTP `http://analytics-service:8087`, API prefix `/analytics`. Compose publishes only loopback18097 by default; Kubernetes ClusterIP, one replica, no Ingress/NodePort/HPA. No complete microservice sources or historical datasets in this repository.

## 2. Responsibilities and architecture

Event flow: business producers → Kafka → domain validation → common SQL transaction → event journal/deduplication/projections in private MySQL. Query flow: client → reviewed API Gateway route → Analytics JWT authorization → MySQL. Ingestion does not depend on Gateway. No direct access to partner databases and no business writes to partners. Controller/service/repository layers expose observation reports, not a Saga coordinator, revenue authority or inventory truth.

## 3. HTTP API and security

All reports require `Authorization: Bearer <valid ADMIN JWT>`, even through direct Service access. HS256 only, standard Base64 signing key ≥32 decoded bytes, required exp/sub, textual ADMIN case-insensitive; no default role. Missing/invalid/expired token401, non-ADMIN403. `/analytics/status` and `/analytics/health` are public; `/analytics/invalid-events` is denied by default including ADMIN (raw reports require separate review). No invented OAuth scope or implicit acceptance of Catalog supplier opaque tokens.

| GET | Meaning / parameters |
|---|---|
| /analytics/status | Listener lifecycle; not proof of broker connectivity/zero lag |
| /analytics/health | Authenticated database readiness/listeners, 200 or503 |
| /analytics/stats, /event-types | Catalog observation counts, receipt statuses, scope |
| /analytics/events | Unique accepted Catalog events, limit1..200 (default50), offset≥0 |
| /analytics/products/{id}/prices | Observed decimal price history, same pagination; empty200 if absent |
| /analytics/auth/stats | Optional report flag; UserCreated and supported historical auth observations |
| /analytics/orders/stats, /events, /{uuid}/history | Optional flag, historical observations; cursor pagination |
| /analytics/shipping/stats, /events, /{uuid}/history | Optional flag, observed states; origin may be NOT_OBSERVED |
| /analytics/payments/stats, /events, /orders/{id}/history | Optional flag; SUCCESS/REFUNDED filter, limit1..100, positive beforeReceiptId |
| /analytics/overview | Per-domain coverage; unavailable differs from zero |
| /analytics/platform/events | domain/eventType/aggregateId/from/to/category/status, limit1..200, beforeReceiptId |
| /analytics/platform/timeline | Required from/to, [from,to), maximum366 days, UTC buckets |
| /analytics/platform/metrics | Durable receipt counters; lagAvailable=false |
| /analytics/correlations/orders/{id} | Latest observed Order/Shipping/Payment or null; no financial truth |

Invalid parameters400; disabled optional routes404 after authorization; unknown GET may404; unhandled SQL errors may500. Non-GET methods are denied by Security, no mutation/reset API. No custom uniform error body is promised. Optional reports require their REPORTS_ENABLED flags. Platform timestamps compare exact epoch second+nano, receipt DESC is not causal order. Category applies to Catalog snapshots, status to supported Order/Shipping/Payment states only. No raw client SQL sort.

Example **illustrative**, not a claim of complete business data:
```json
{"uniqueEventsObserved":2,"failedPayments":null,"currency":null,"financialSettlementVerified":false}
```
The detailed response includes further fields; this is an excerpt, not the full schema. See authoritative independent source and docs.

## 4. Kafka contract and domains

Default enabled domain: catalog only. Existing broker/topic must exist. Bootstrap and every advertised broker address must resolve from the consumer namespace/network. String key/value, earliest for new groups, auto-commit=false, RECORD acknowledgement after SQL commit, concurrency1, missing-topics-fatal=true, no automatic topic creation. Separate topics/groups per enabled domain. No historical group resets.

Versioned envelope: schemaVersion, UUID eventId, eventType, occurredAt Instant, source, aggregateType, aggregateId, data. Key must agree with aggregateId. Source/type/snapshot consistency and canonical fingerprints are validated. Coordinates unique(topic,partition,offset); same UUID/canonical payload on a new offset is DUPLICATE, contradictory content is REJECTED. Persistent SQL errors stop consumption without skipping the failed record; recover storage then explicitly restart. Upstream best effort, no distributed exactly-once.

| Domain | Contract / actual validation | Collective status |
|---|---|---|
| Catalog | ProductCreated/Updated/Deleted, source catalog-service, Product; before/after six-field Product snapshots; key=id | Real image2.1.0 CRUD→Kafka→MySQL validated in ANA02 |
| Auth | UserCreated, source auth-service, User, after id/role/createdAt; old UserRegistered/LoginSucceeded/LoginFailed still supported | Real registration and ADMIN/CUSTOMER tokens validated; real producer does not emit login events |
| Shipping | ShipmentCreated/ShipmentUpdated, source shipping-service, Shipment, real before/after; no fabricated changeOrigin | Contract-adapted Kafka tests; full business producer path unconfirmed |
| Payment | payments-events, source payments-service, PaymentCompleted/SUCCESS and PaymentRefunded/REFUNDED; key/aggregateId=orderId; data.after orderId/amount/status only | Kafka contract tests; Payment→Order remains Authorization-limited; no paymentId/currency/before invented |
| Order | Historical OrderCreated/StatusChanged/Cancelled projections retained | BLOCKED: current collective Order contract still states no Kafka producer |
| Inventory | No confirmed event contract | BLOCKED; no fake consumer |

Production opt-in requires responsible owner confirmation, matching topic and distinct group; test mode enforces isolated topic/group prefixes. Enabling an env flag alone does not certify a producer.

## 5. MySQL, migration and persistence

MySQL8.4.13, private `analytics_db`, InnoDB/utf8mb4 binary comparisons, persistent volume. Runtime `analytics_runtime` has SELECT/INSERT/UPDATE/DELETE; `analytics_migrator` owns DDL for Analytics only. TLS VERIFY_IDENTITY with private server certificate and PKCS12 trusted CA. No DB host port in these configs. Root is bootstrap only.

Migrations V1–V3 in the image, separate Job/Compose service. Application verifies schema/checksums/FKs and refuses fallback. Journal, receipt dedup, Catalog/Auth/Order/Shipping/Payment projections, serialized ingestion guard and import provenance; 12 tables/11 FKs. Exact decimal strings, original JSON/UUID/Instants retained; derived epoch/nanos for time filters.

ANA02 approved Livraison V4 was migrated without loss: 10 unique events,13 receipts,49 rows across8 data tables; old4 migration records preserved in import provenance. Payment starts empty. **No private source/dump/backup is included**. Use an owner-approved consistent copy and the independent repository's transactional `tools/migration/sqlite_to_mysql.py`; it refuses unrecognized nonempty targets, verifies all columns, rolls back errors and checks repeat imports without duplication. Source history is not regenerated from expired topics.

## 6. Variables and secrets

Common: SPRING_PROFILES_ACTIVE=mysql, ANALYTICS_MYSQL_URL/USER, ANALYTICS_MYSQL_MIGRATE=false, KAFKA_BOOTSTRAP_SERVERS, ANALYTICS_TOPIC/GROUP_ID, ANALYTICS_CONSUMER_ENABLED, ANALYTICS_ENABLED_DOMAINS.

Private configtree files: ANALYTICS_MYSQL_PASSWORD, ANALYTICS_MYSQL_TRUSTSTORE_PASSWORD, ANALYTICS_JWT_SECRET_BASE64. Match the actual Auth signing bytes (`Base64(UTF8(raw Auth key))` for the audited Auth configuration), never a different randomly generated cross-service key. No real secret in Git or image. Truststore URL file:/run/mysql-trust/truststore.p12. DDL identity/password file is separate.

Domain env prefixes ANALYTICS_AUTH_*, ANALYTICS_SHIPPING_*, ANALYTICS_PAYMENTS_* include TOPIC/GROUP_ID/MODE/PRODUCER_READY/TOPIC_CONFIRMED/REPORTS_ENABLED. Orders uses singular ANALYTICS_ORDER_TOPIC/GROUP_ID but plural ANALYTICS_ORDERS_MODE/PRODUCER_READY/TOPIC_CONFIRMED/REPORTS_ENABLED. Optional reports do not require pretending a live producer exists.

## 7. Deployment and Gateway

Use `compose.analytics-mysql.yaml` for Analytics alone. Combined final Compose changes only Analytics and its new MySQL services/network/secrets; Catalog2.1.0/PostgreSQL and Gateway/partners retain their settings. Historical LAB4/LAB8/LAB9 configs remain unchanged. New Kubernetes base `kubernetes/analytics`, isolated overlay `kubernetes/analytics-final` namespace dsbd-analytics-final. Provision namespace-local Secrets and successful migration before application readiness; DNS alias handles default broker metadata advertised as kafka. If metadata advertises a different name, configure it explicitly rather than assuming bootstrap is enough.

No public Gateway route enabled. Current collective discovery has no analytics prefix/host in allowlists. Proposed reviewed route: prefix analytics → analytics-service, backend base `http://analytics-service:8087/analytics` because proxy strips the first segment. Add both logical prefix and host allowlist only after owner approval; preserve other mappings and Authorization header. Backend JWT remains mandatory. Isolated Gateway forwarding200/401/403 was validated in ANA02, not in the collective runtime.

## 8. Validation and limitations

228 consolidated tests passed in ANA02,0 failures/errors/skips; real MySQL/Kafka, real Compose and isolated Kubernetes; actual Catalog/Auth producers, Shipping/Payment contract fixtures. New publication/template checks are in [ANA03 delivery](../ANALYTICS_ANA03_DELIVERY.md), distinguished from historical tests. No full collective acceptance claimed.

Replay requires retained Kafka records/new DB+groups or a frozen journal copy and bounded source-matching topics. Multi-topics for one domain in one journal pass is unsupported. No operational historical cutover, offsets reset, financial settlement assertion or Saga completion. Production Gateway/secret/PKI and full partner flows need collective acceptance.
