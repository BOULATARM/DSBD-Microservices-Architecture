# Catalog Service - Collective Integration Contract

## 1. Identification

- Owner: HAMROUDI Ayoub.
- Repository: https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Catalog
- Image: `hamroudi/catalog-service:2.1.0`.
- Verified2.1.0 public manifest: `sha256:4b0bcff38596cb26832d7d7049c66ba1edf93c5e435c7389d0192186c3d6b1c0`.
- Historical 2.0.0 public manifest: `sha256:2da2e66b0f39530d6b8dc7baa60d9bada99fc6ec207ef4d751c1165c6a02d33a`.
- Baseline: LAB9 application source, collective commit `ec42a8e`; independent repository is authoritative.
- Internal REST: `http://catalog-service:8082`; Gateway prefix `/catalog` is stripped.
- Status: owner/source-audited; focused Catalog-only runtime evidence in the integration report, not a full-system certification.

## 2. Responsibilities and authoritative references

Products and product events, private PostgreSQL persistence, public consultation,
ADMIN mutations and optional supplier ownership. No stock, payment or order state
is owned here. [Source](https://github.com/ayoub-hamroudi/MSOA-E-Commerce-Catalog/tree/main/src)
and the independent repository's API/EVENTS/LAB9 documents are authoritative.
No cross-service database access is permitted.

## 3. REST interfaces

| Method | Path | Access | Success |
|---|---|---|---|
| GET | /products | Public | 200, array |
| GET | /products/{id} | Public | 200, object |
| POST | /products | Valid HS256 ADMIN JWT | 201, object |
| PUT | /products/{id} | Valid HS256 ADMIN JWT | 200, object |
| DELETE | /products/{id} | Valid HS256 ADMIN JWT | 204, no body |
| POST | /supplier/products | Opaque Auth token + products:write | 201 |
| PUT | /supplier/products/{id} | Opaque Auth token + products:write + ownership | 200 |

Supplier routes require `supplier-oauth`; no supplier DELETE is provided.
GET supports optional `search` (literal substring of name/description),
`category` (exact), `minPrice`, `maxPrice`, `sort=name|price`, `direction=asc|desc`.
Prices are nonnegative, min≤max, direction requires sort. Filters combine.
No parameters retains the existing product array, ordered by id. SQL parameters
are bound; sort fragments are allowlisted, LIKE metacharacters escaped.

Example request and response:

```json
{"name":"Keyboard","category":"Accessories","price":49.90,"image":"","description":"USB keyboard"}
```

```json
{"id":7,"name":"Keyboard","category":"Accessories","price":49.90,"image":"","description":"USB keyboard"}
```

The database generates id. The six product fields are unchanged; price is
BigDecimal/NUMERIC, without a currency contract. Name/category: NotBlank;
price: required and≥0; optional image/description null become empty strings.
PUT is a full request, not PATCH. Missing product404; invalid DTO/query400;
absent, malformed, expired or invalidly signed bearer401; insufficient authority403.
Error JSON is framework-generated: no bespoke error-body schema is promised.

## 4. User JWT integration

HS256 is verified independently inside Catalog, including requests bypassing
the Gateway. `MSOA_JWT_SECRET` is **standard Base64 of the raw signing bytes**,
at least32bytes. To interoperate with Auth, decode(Catalog key) must equal
UTF8(Auth `DJANGO_SECRET_KEY` / `AUTH_SECRET_KEY` mapping); do not use the Base64
text itself as Auth's raw key. Tokens use `sub,role,iat,exp`; `exp` is mandatory,
time/not-before validation has standard clock tolerance. Auth lifespan3600s.
Catalog accepts only text ADMIN ignoring case, never a role array/default ADMIN.
Legacy issuer/audience checks are optional (`MSOA_JWT_ISSUER`, `MSOA_JWT_AUDIENCE`)
because Auth does not emit these claims; coordinate before requiring them.
Role claim name is `MSOA_JWT_ROLE_CLAIM`, default `role`.

GET is public without a token; supplying an invalid bearer can still cause401.
Security is stateless. CORS remains only localhost5173/5174, methods
GET/POST/PUT/DELETE/OPTIONS, headersAuthorization/Content-Type/Accept.

## 5. Supplier OAuth2: Auth opaque tokens since2.1.0

The supplier-oauth profile now validates Auth client_credentials opaque tokens by
POST HTTPS introspection, HTTP Basic catalog-resource-server credentials and a
single form token parameter. TLS trust/hostname verification is mandatory; no
redirect, positive cache, JWT fallback or implicit ADMIN authority is provided.
Require active=true, future exp, Bearer type and approved client_id; both supplier
routes require products:write. The authenticated client_id is stored unchanged
in supplier_product_ownership.supplier_id. It is a technical client identity,
not a user claim. Default supplier-client is the single currently provisioned
supplier; multiple distinct suppliers require Auth owner provisioning.

Keep ownership check, row lock, transaction and ON DELETE CASCADE. Historical
unowned products cannot be claimed; old owner strings are never reassigned
automatically. No supplier DELETE. Invalid/inactive tokens401; insufficient
authority/ownership403; verification unavailable503 without business writes.
POST/PUT/DELETE legacy products routes still require an HS256 ADMIN JWT.

Required CATALOG_OAUTH_INTROSPECTION_URI, CATALOG_OAUTH_CLIENT_ID,
CATALOG_OAUTH_CLIENT_SECRET_FILE (or injected secret), CATALOG_OAUTH_CA_FILE;
CATALOG_OAUTH_ALLOWED_CLIENTS default supplier-client; TIMEOUT_MS default3000.
Keycloak/RS256/two-scope LAB9 evidence remains historical, superseded for the
active supplier path. Real test Auth compatibility does not establish matching
production secrets or certificate provisioning in another cluster.

## 6. Kafka producer contract

Topic `catalog-events`; version1; source`catalog-service`; aggregateType`Product`;
eventsProductCreated/ProductUpdated/ProductDeleted; string key=aggregateId.

```json
{"schemaVersion":1,"eventId":"11111111-1111-4111-8111-111111111111","eventType":"ProductCreated","occurredAt":"2026-12-31T10:00:00Z","source":"catalog-service","aggregateType":"Product","aggregateId":"7","data":{"before":null,"after":{"id":7,"name":"Keyboard","category":"Accessories","price":49.9,"image":"","description":"USB keyboard"}}}
```

Created: before=null/after=product. Updated: full before/after. Deleted:
before=product/after=null. eventId is UUID, occurredAt UTC/ISO Instant. No
supplier identity is added to the six-field snapshot or v1 envelope.
Publication is AFTER_COMMIT, no event for rollback/refused mutations. Bounded
async executor; keyaggregateId, acksall, producer idempotence, observable errors.
Kafka failure after SQL commit preserves historical HTTP success. Best effort,
no Outbox, no SQL/Kafka exactly-once or guaranteed global commit ordering across
replicas. Topic must already exist; retained history is not a full database backfill.
Defaults max.block.ms10000/request.timeout.ms5000/delivery.timeout.ms20000,
externalized by corresponding CATALOG_KAFKA_* variables. The historical first
event defect was not conclusively reproduced; improved timeouts do not prove its cause.

## 7. Database, initialization and migration

Private PostgreSQL17: `catalog_db`, schema`catalog`, app role`catalog_app`
(no superuser/create-db/create-role). `products`: BIGINT identityPK,
name/categoryTEXT NOTNULL, priceNUMERIC NOTNULL CHECK≥0,
image/descriptionTEXT NOTNULL DEFAULT''. No new business columns.
`supplier_product_ownership`: product_idPK/FK ON DELETE CASCADE,
supplier_idVARCHAR128 NOTNULL/nonempty, owner index.

`docker/final/catalog-postgres/` provisions a **new empty volume only**, six
pedagogical products and identitynext7; it never imports a historical database.
Existing volumes are not reseeded. The additive ownership migration can be
run explicitly using the Compose profile/KubernetesJob before enabling suppliers.
The deployment asset sets rolecatalog_app so ownership tables do not accidentally
belong to the bootstrap administrator. Back up and review existing data first.
PostgreSQL is the only active Catalog database since2.1.0. The driver, runtime
CLI/library, entrypoint initialization and test fixtures no longer use SQLite.
Historical data/archives are retained; Analytics storage is unchanged.

## 8. Configuration, secrets and dependencies

Required: SPRING_PROFILES_ACTIVE=postgresql, CATALOG_DATABASE_URL/USER,
CATALOG_DATABASE_PASSWORD_FILE, MSOA_JWT_SECRET, KAFKA_BOOTSTRAP_SERVERS,
CATALOG_EVENTS_TOPIC. Admin/app password files are separate, bootstrap admin
is mounted only in PostgreSQL. Supplier profile requires the Auth introspection/TLS/credentials configuration
above; no Keycloak issuer/JWKS setting remains active.
No actual credentials, certificates or database dumps are supplied.
PostgreSQL, Kafka and Auth are external services.

## 9. Deployment and health

Compose targets public2.1.0, private PG volume and loopback host18092 default mapping.
Kubernetes: Deployment/ClusterIPService, PG/PVC and HPA min1/max6,
ContainerResourceCPU70% of catalog request200m, memory384/512MiB.
Startup/livenessTCP; readinessGET/products. No image rebuild is required.
Optional mTLS uses Spring Boot SSL properties and mounted PKCS12 stores,
client-auth=need, verifiedCA/SAN and adjustedHTTPS probes/healthcheck.
The baseline is ordinary internal HTTP with JWT authorization; it is not claimed
to activate mTLS on every interservice hop. Never disable TLS verification.

## 10. Validation and limits

Initial2.0.0 integration reused historical78test/LAB9 evidence. CAT01 now runs
85adapted Maven tests (0failures/errors/skips),32Docker and15Kubernetes checks.
Current evidence, production boundaries and HPA metrics limits are in
[the CAT01 report](../CATALOG_CAT01_VALIDATION.md).
Known limits:11historical HPA client errors, standalone/lab PKI/Keycloak scope,
production Auth secret/certificate alignment still requires operator verification; untested frontend,
single-instance PostgreSQL in this configuration, best-effort Kafka.
