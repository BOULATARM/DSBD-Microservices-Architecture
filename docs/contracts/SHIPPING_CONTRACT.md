# Shipping Service - Collective Integration Contract

## 1. Identification

- Owner: Mouad Boulatar
- Service: shipping-service
- Contract version: 1.0.0
- Audited implementation: 8edb566
- Repository: https://github.com/BOULATARM/Shipping-Service
- Target image: mouadboulatar/dsbd-shipping:1.0.0
- Status: source-audited and previously tested

Docker Hub publication must be verified separately.

## 2. Authoritative contracts

- [REST API](https://github.com/BOULATARM/Shipping-Service/blob/main/docs/API_CONTRACT.md)
- [Security](https://github.com/BOULATARM/Shipping-Service/blob/main/docs/SECURITY_CONTRACT.md)
- [RabbitMQ](https://github.com/BOULATARM/Shipping-Service/blob/main/docs/RABBITMQ_CONTRACT.md)
- [Kafka events](https://github.com/BOULATARM/Shipping-Service/blob/main/docs/EVENTS.md)

New documentation links become available remotely
after the individual documentation commit is pushed.

## 3. Network interfaces

| Interface | Address |
|---|---|
| Internal REST | http://shipping-service:9192 |
| Gateway prefix | /shipping |
| Technical Order interface | https://shipping-mtls-service:9443 |

## 4. REST endpoints

| Method | Path | Access | Success |
|---|---|---|---|
| GET | /api/shipments | ADMIN | 200 |
| POST | /api/shipments | ADMIN | 201 |
| GET | /api/shipments/order/{order_id} | ADMIN or authorized Order | 200 |
| PATCH | /api/shipments/{shipment_id}/status | ADMIN | 200 |

Creation requires orderId and an address object
containing name, address and city.

One shipment is allowed per order.

Duplicate REST creation returns HTTP 409.

## 5. Shipment lifecycle

```mermaid
stateDiagram-v2
    [*] --> PREPARING
    PREPARING --> SHIPPED
    SHIPPED --> IN_TRANSIT
    IN_TRANSIT --> DELIVERED
    PREPARING --> CANCELLED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

Invalid transitions return HTTP 409.

Repeated cancellation is idempotent and returns
HTTP 200 without another update event.

## 6. Order-to-Shipping security

Order must use the dedicated mTLS endpoint.

| Property | Value |
|---|---|
| Certificate identity | CN=order-service |
| JWT algorithm | HS256 |
| JWT header typ | service+jwt |
| Issuer | order-service |
| Subject | order-service |
| Audience | shipping-service |
| Scope | shipping:status:read |
| Maximum lifetime | 60 seconds |
| Dedicated key | ORDER_SERVICE_JWT_SECRET |

The technical identity is read-only.

Response:

```json
{
  "orderId": "ORDER-001",
  "status": "SHIPPED"
}
```

The technical Order identity cannot cancel shipments.

## 7. Payment-to-Shipping integration

RabbitMQ main queue:

shipping.payment_completed

Invalid message queue:

shipping.payment_completed.dlq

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

The consumer uses durable quorum queues and manual ACK.

Duplicate payment messages do not create duplicates.

Invalid messages are sent to the DLQ before ACK.

Technical failures leave the message unacknowledged.

Consumer startup:

```bash
python manage.py consume_payments
```

A separate consumer process is required.

## 8. Kafka integration

- Topic: shipping-events.
- Events: ShipmentCreated, ShipmentUpdated.
- Schema version: 1.
- Partition key: aggregateId.
- Source: shipping-service.
- Aggregate type: Shipment.

Snapshots contain id, orderId, status, createdAt
and updatedAt.

Personal delivery information is excluded.

Publication is best effort after database commit.

## 9. Database ownership

Database: shipping_db.

Other services must not directly modify Shipping tables.

## 10. Validation status

Previous automated tests: 40/40.

Auth and Shipping were also tested through the Gateway
with PostgreSQL.

The actual Order and Payment integrations remain pending.

Distributed Saga compensation requires an agreed
authorization and coordination protocol.
