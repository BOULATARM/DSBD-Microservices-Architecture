# Payment Service - Collective Integration Contract

## 1. Identification

- Responsible developer: Jad Mouslim
- Service: payments-service
- Status: implementation available, collective validation pending
- Independent repository: https://github.com/Jadevlpr/microservice-payment-service-jee
- Final Docker image: jadevlpr/payment-service:2.0-labs
- Internal service port: 8080
- Gateway prefix: /payments


## 2. Expected responsibilities

- Process payments.
- Maintain payment transaction state.
- Provide authorized accounting access.
- Publish successful payment notifications.
- Support agreed Saga compensation operations.

## 3. REST contract

The owner must document:

- Payment processing endpoints.
- Payment status retrieval.
- Accounting read endpoints.
- Refund or compensation endpoints if implemented.
- Request and response schemas.
- Error codes and idempotence guarantees.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/payments` | List payments |
| GET | `/api/payments/order/{orderId}` | Retrieve a payment |
| POST | `/api/payments` | Create a payment |
| POST | `/api/payments/order/{orderId}/refund` | Refund a payment |
| GET | `/health` | Check service and database health |

No unverified endpoint paths are assumed.

## 4. Accounting OAuth2 integration

Auth supports accounting-client tokens with:

payments:read

Payment must authenticate to the introspection endpoint
using its dedicated Resource Server credentials.

Endpoint:

POST https://auth-oauth-service:9443/oauth/introspect/

Accounting tokens must not authorize payment creation,
modification or refund operations.

Actual Payment scope enforcement requires validation.

## 5. Required Shipping notification

The existing Shipping consumer expects a successful
PaymentCompleted event through RabbitMQ.

Queue:

shipping.payment_completed

Queue properties:

- Durable.
- Quorum queue.
- Compatible producer and consumer declarations.

Expected payload:

```json
{
  "event_type": "PaymentCompleted",
  "status": "SUCCESS",
  "order_id": "ORDER-001",
  "address": {
    "name": "Example Customer",
    "address": "Example Street",
    "city": "Casablanca"
  }
}
```

The message must contain a valid order identifier
and non-empty delivery address fields.

The producer must use the agreed order identifier
consistently across all participating services.

## 6. Recommended publication behavior

The final Payment producer should:

- Publish only confirmed successful payments.
- Use persistent messages.
- Use publisher confirmations.
- Handle publication failures.
- Tolerate duplicate delivery.
- Avoid exposing sensitive payment information.

These are integration requirements, not confirmed
features of the actual Payment implementation.

## 7. Shipping consumer guarantees

The Shipping consumer currently provides:

- Atomic shipment creation.
- One shipment per order.
- Duplicate message handling.
- Manual acknowledgement.
- Invalid message handling through the DLQ.

See [Shipping contract](SHIPPING_CONTRACT.md).

## 8. Database ownership

Payment must own its payment transaction data.

Other services must not directly modify Payment tables.

The final database configuration remains to be confirmed.

## 9. Saga and compensation

The Payment and Order owners must agree on:

- Payment transaction identifiers.
- Successful and failed payment states.
- Refund or reversal operations.
- Retry and idempotence rules.
- Delayed or duplicated PaymentCompleted handling.
- Compensation behavior after shipment creation.

## 10. Owner completion checklist

- [ ] Identify responsible developer.
- [ ] Provide independent GitHub repository.
- [ ] Provide Docker Hub image.
- [ ] Document REST interfaces.
- [ ] Validate accounting OAuth2 integration.
- [ ] Implement or confirm PaymentCompleted producer.
- [ ] Validate actual RabbitMQ integration with Shipping.
- [ ] Confirm payment compensation behavior.
- [ ] Document database ownership.
- [ ] Provide deployment manifests and test evidence.

## Payment implementation status

- Runtime: Java 17, Jakarta EE 10, WildFly.
- Database: PostgreSQL, owned by Payment.
- Messaging: RabbitMQ queue `shipping.payment_completed`.
- Kafka topic: `payments-events`.
- Compensation: refund endpoint with local idempotence.
- Security: JWT validation with read, write and refund scopes.
- Kubernetes: Deployment and ClusterIP Service provided.

## Validation status

Local tests cover payment, refund, persistence, JWT permissions,
mTLS with a simulated Orders service, and CPU-based autoscaling.

Collective validation remains pending, including:
- OAuth2 introspection compatibility with Auth.
- PaymentCompleted delivery to the real Shipping consumer.
- Order compensation and distributed Saga.
- PostgreSQL and messaging configuration in the shared environment.
