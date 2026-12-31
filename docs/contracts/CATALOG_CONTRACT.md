# Catalog Service - Collective Integration Contract

## 1. Identification

- Responsible developer: Ayoub
- Service: catalog-service
- Status: historical contract, owner confirmation required
- Independent repository: to be provided
- Final Docker image: to be confirmed
- Historical internal address: http://catalog-service:8082
- Gateway prefix: /catalog

The following interfaces are based on historical LAB8
integration evidence, not a new Catalog source audit.

## 2. Responsibilities

- Product catalog management.
- Product creation, retrieval, update and deletion.
- Product event publication.
- Supplier authorization where applicable.

## 3. Historical REST interfaces

| Method | Path | Historical access | Success |
|---|---|---|---|
| GET | /products | Public | 200 |
| POST | /products | ADMIN | 201 |
| PUT | /products/{id} | ADMIN | 200 |
| DELETE | /products/{id} | ADMIN | 204 |

The owner must confirm the current endpoints, schemas,
validation rules and error responses.

## 4. User JWT integration

Historical Catalog interoperability used HS256
tokens issued by Auth.

The MSOA_JWT_SECRET configuration used the Base64
representation of the raw Auth signing key.

Historical authorization tests distinguished:

- Missing or invalid JWT: HTTP 401.
- CUSTOMER attempting administrative creation: HTTP 403.
- ADMIN performing authorized creation: HTTP 201.

The current implementation must be confirmed.

## 5. Supplier OAuth2 integration requirements

Auth issues supplier-client tokens with:

products:write

Catalog must authenticate to Auth introspection using
its dedicated Resource Server credentials.

The service must enforce both the scope and ownership
of the affected supplier products.

The existing ADMIN JWT path must not be confused
with the proposed supplier OAuth2 path.

Actual supplier integration is not yet confirmed.

## 6. Historical Kafka contract

- Topic: catalog-events.
- Events: ProductCreated, ProductUpdated, ProductDeleted.
- Schema version: 1.
- Source: catalog-service.
- Aggregate type: Product.
- Partition key: aggregateId.

Historical snapshots contain:

id, name, category, price, image, description.

The owner must confirm the final event schema and
delivery guarantees.

Historical Kafka cold-start publication failures
require confirmation against the final implementation.

## 7. Database ownership

Catalog must own its product data.

The historical LAB8 configuration included a
dedicated PostgreSQL setup.

Final database configuration must be provided by
the service owner.

## 8. Owner completion checklist

- [ ] Confirm independent GitHub repository.
- [ ] Confirm final Docker Hub image.
- [ ] Confirm current REST interfaces.
- [ ] Confirm JWT interoperability.
- [ ] Confirm supplier OAuth2 integration.
- [ ] Confirm product ownership authorization.
- [ ] Confirm Kafka event schema.
- [ ] Provide final deployment manifests.
- [ ] Provide integration test evidence.

No final Catalog validation is claimed by this document.
