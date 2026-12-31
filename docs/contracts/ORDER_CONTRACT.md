# Order Service - Collective Integration Contract

## 1. Identification

- Responsible developer: Rachida
- Service: orders-service
- Status: owner confirmation required
- Independent repository: to be provided
- Final Docker image: to be confirmed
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
