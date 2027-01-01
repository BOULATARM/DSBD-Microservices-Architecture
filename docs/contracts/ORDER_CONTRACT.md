# Order Service - Collective Integration Contract

## 1. Identification

- Responsible developer: Rachida
- Service: orders-service
- Status: confirmed by owner (standalone mode validated, see section 9)
- Independent repository: https://github.com/Rachida-aitsiali/msoa-order-service
- Final Docker image: rachidaaitsiali/orders-service:2.2
- Historical internal address: http://orders-service:8084
- Gateway prefix: /orders

## 2. Responsibilities

- Order creation and lifecycle management.
- Coordination with Catalog, Inventory and Payment.
- Shipment status retrieval.
- Distributed Saga coordination if implemented.

The current business implementation must be confirmed
by the Order Service owner.

## 3. REST contract

The owner must provide the final:

- Order endpoints.
- Request and response schemas.
- Order status values.
- Authorization requirements.
- Error codes.
- Idempotence rules.

No unverified Order endpoints are specified here.

## 4. Shipping status integration

The validated Shipping-side contract requires:

GET https://shipping-mtls-service:9443/api/shipments/order/{order_id}

The Order client must provide:

- Trusted client certificate with CN=order-service.
- Technical HS256 JWT.
- Header typ=service+jwt.
- Issuer and subject: order-service.
- Audience: shipping-service.
- Scope: shipping:status:read.
- Integer iat and exp claims.
- Lifetime between 1 and 60 seconds.
- Dedicated technical signing key.

Successful response:

```json
{
  "orderId": "ORDER-001",
  "status": "SHIPPED"
}
```

The actual Order implementation must be tested
against this interface.

## 5. Proposed distributed Saga

The historical integration design proposes:

1. Reserve inventory.
2. Persist the order.
3. Process payment.
4. Confirm the order.
5. Trigger shipment through PaymentCompleted.

Failure handling should compensate completed steps
where applicable.

The exact sequence, state transitions and retry
policies must be agreed with the service owners.

## 6. Compensation limitation

Shipping supports local cancellation only while
a shipment is PREPARING.

The existing Order technical JWT is read-only.

A separate authorized compensation mechanism must
be designed if distributed cancellation is required.

The current technical JWT must not be expanded
implicitly to grant administrative permissions.

## 7. Database and event contracts

The owner must confirm:

- Order database ownership.
- Final database configuration.
- Kafka producer or consumer requirements.
- Event schemas and topics.
- Transaction and recovery behavior.

## 8. Owner completion checklist

- [ ] Confirm independent GitHub repository.
- [ ] Confirm final Docker Hub image.
- [ ] Document REST interfaces.
- [ ] Confirm JWT authorization.
- [ ] Implement or confirm mTLS Shipping client.
- [ ] Validate technical JWT integration.
- [ ] Confirm Saga coordination.
- [ ] Confirm compensation authorization.
- [ ] Provide deployment manifests.
- [ ] Provide integration test evidence.

No final Order validation is claimed by this document.

## 9. Owner confirmation (Order service)

Confirmed by the Order owner on 2026-12-31. Manifests: `kubernetes/order/`.

### 9.1 REST interface (port 8084)

| Method | Path | Authorization |
|---|---|---|
| GET | /health | public |
| GET | /api/orders | JWT; a customer sees only their own orders, ADMIN sees all |
| POST | /api/orders | JWT; the user id is taken from the token (claim sub) |
| GET | /api/orders/{id} | JWT; owner or ADMIN |
| POST | /api/orders/{id}/cancel | JWT; owner or ADMIN |
| PATCH | /api/orders/{id}/status | JWT with role ADMIN only |

Order statuses: PENDING_PAYMENT, PAID, SHIPPED, DELIVERED, CANCELLED.
Allowed transitions: PENDING_PAYMENT to PAID or CANCELLED; PAID to SHIPPED or CANCELLED; SHIPPED to DELIVERED.
Cancellation is refused once the order is SHIPPED or DELIVERED.

Error codes: 400 invalid data or invalid transition, 401 missing, invalid or expired JWT, 403 not the owner or not ADMIN, 404 order not found, 409 stock conflict, 503 dependent service unavailable, 500 save error.
Idempotence: not implemented; POST /api/orders creates a new order on each call.

### 9.2 JWT authorization

HS256 token issued by Auth (claims sub, role, exp). Order checks the signature with the shared Auth signing key, read from the Kubernetes Secret `auth-secret` (key DJANGO_SECRET_KEY). No issuer check.

### 9.3 Configuration variable names (no values)

DATABASE_URL (built from Secret `postgres-secret`, key POSTGRES_PASSWORD), JWT_SECRET, JWT_ALGORITHM, JWT_USER_CLAIM, JWT_ROLE_CLAIM, JWT_ADMIN_ROLE, STANDALONE, USE_GRPC, CATALOG_URL, INVENTORY_URL, INVENTORY_RETRIES, INVENTORY_BACKOFF, SHIPPING_URL, SHIPPING_MTLS_URL, SHIPPING_CLIENT_CERT, SHIPPING_CLIENT_KEY, SHIPPING_CA_CERT, ORDER_SERVICE_JWT_SECRET (Secret `order-shipping-jwt-secret`, optional), client certificate Secret `order-mtls-client` (keys tls.crt and tls.key) and CA Secret `lab9-mtls-ca` (key ca.crt) (optional).

### 9.4 Database initialization

Order owns the PostgreSQL database `orders_db`. Create it with the Job `kubernetes/order/orders-db-init-job.yaml` (idempotent: it creates the database only if it is missing). The tables are created automatically by the service at startup.

### 9.5 Validation evidence and known limitations

- Validated: JWT authorization and order lifecycle in standalone mode (10/10 smoke tests with Docker Compose); HPA scale-up to 4 Pods and scale-down on Docker Desktop Kubernetes; mTLS client against a local mock Shipping (valid certificate accepted, missing or untrusted certificate refused).
- Not validated: deployment of these manifests in the full team cluster; calls to Catalog and Inventory (STANDALONE=0); a real Auth-issued token; the real Shipping mTLS endpoint (needs the team CA and an order client certificate).
- The mTLS client (`shipping_client.py`, image 2.1) is used by the cancel route to read the shipment status over HTTPS with a client certificate and the technical JWT (read-only scope). Cancelling a shipment at Shipping is not possible with this token.
- Distributed Saga and Kafka events are not implemented in Order.
- Gateway routing for `/orders` has not been tested.

### 9.6 Inventory integration (image 2.2)

Order follows the Inventory TEAM-CONTRACT (REST):

- `POST /api/inventory/reserve` and `POST /api/inventory/release` receive `{"orderId": "...", "items": [{"productId": int, "quantity": int}]}` and nothing else.
- The `orderId` is created before the reservation and is the order id returned to the client. The same value is reused for retries, for the compensation (database failure after a reservation) and for the cancellation.
- Retries: 3 attempts with a short growing delay on network errors, HTTP 5xx and the codes RESERVATION_RETRY / RELEASE_RETRY.
- Errors: a 4xx answer on reserve (for example insufficient stock) gives HTTP 409 to the client and no order is created. A 404 on release means nothing was reserved for this order: the cancellation continues.
- Integration configuration (`kubernetes/order/deployment.yaml`): STANDALONE=0, USE_GRPC=0 (the gRPC availability check is advisory; the reservation itself refuses when stock is missing), INVENTORY_URL=http://inventory-service:8083, CATALOG_URL=http://catalog-service:8082.
- With STANDALONE=0 the cancel route also reads the shipment status through the mTLS client, so the Secrets `order-mtls-client`, `lab9-mtls-ca` and `order-shipping-jwt-secret` must exist.

Evidence: `test_inventory.py` (10/10) runs Order against a fake Inventory and Catalog that follow the contract, with PostgreSQL. A test against the real Inventory service is still to be done once it is attached to the shared network. Order sends no token to Inventory because the TEAM-CONTRACT defines no authentication for these routes; the draft OAuth2 scope `inventory:write` must be confirmed by the Inventory owner.