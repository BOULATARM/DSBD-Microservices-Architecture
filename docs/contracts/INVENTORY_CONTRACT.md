# Inventory Service - Collective Integration Contract

## 1. Identification

- Responsible developer: to be confirmed
- Service: inventory-service
- Status: draft integration requirements
- Independent repository: to be provided
- Final Docker image: to be provided
- Internal service port: to be confirmed
- Gateway prefix: /inventory

This document defines proposed requirements.

It does not describe a verified Inventory implementation.

## 2. Expected responsibilities

- Maintain inventory availability.
- Manage stock reservations.
- Confirm or release reservations.
- Prevent inconsistent stock updates.
- Support the agreed Order Saga workflow.

## 3. REST contract

The service owner must define:

- Stock retrieval endpoints.
- Reservation endpoints.
- Reservation confirmation and release endpoints.
- Request and response schemas.
- Error codes.
- Concurrency and idempotence behavior.

No endpoint paths are assumed.

## 4. OAuth2 integration

The Auth Service supports inventory-client tokens
with the following scopes:

| Scope | Intended permission |
|---|---|
| inventory:read | Read inventory information |
| inventory:write | Authorized inventory modifications |

Inventory must authenticate to the Auth introspection
endpoint using dedicated Resource Server credentials.

Endpoint:

POST https://auth-oauth-service:9443/oauth/introspect/

Inactive tokens must be rejected.

Write operations must require the appropriate scope.

The actual Inventory implementation and its scope
enforcement remain to be validated.

## 5. Proposed Saga requirements

The Inventory owner and Order owner must agree on:

- Reservation identifier.
- Order correlation identifier.
- Reservation quantity.
- Reservation expiration policy.
- Confirmation behavior.
- Release and compensation behavior.
- Duplicate request handling.
- Concurrent reservation handling.

## 6. Database ownership

Inventory must own its stock and reservation data.

Other services must not directly modify Inventory tables.

The database engine and configuration remain
to be confirmed.

## 7. Event integration

Any Kafka or RabbitMQ topics, queues and event schemas
must be explicitly documented and agreed.

No existing Inventory event producer is assumed.

## 8. Owner completion checklist

- [ ] Identify responsible developer.
- [ ] Provide independent GitHub repository.
- [ ] Provide Docker Hub image.
- [ ] Document REST interfaces.
- [ ] Confirm service address and port.
- [ ] Validate OAuth2 introspection.
- [ ] Validate read/write scope enforcement.
- [ ] Confirm reservation and compensation rules.
- [ ] Document database and events.
- [ ] Provide deployment manifests and test evidence.
