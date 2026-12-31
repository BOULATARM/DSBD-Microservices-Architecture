# Auth Service - Collective Integration Contract

## 1. Identification

- Owner: Mouad Boulatar
- Service: auth-service
- Contract version: 1.0.0
- Audited implementation: 08d4c0e
- Repository: https://github.com/BOULATARM/Auth-Service
- Target image: mouadboulatar/dsbd-auth:1.0.0
- Status: source-audited and previously tested

Docker Hub publication must be verified separately.

## 2. Authoritative contracts

- [REST API](https://github.com/BOULATARM/Auth-Service/blob/main/docs/API_CONTRACT.md)
- [Security](https://github.com/BOULATARM/Auth-Service/blob/main/docs/SECURITY_CONTRACT.md)
- [Kafka events](https://github.com/BOULATARM/Auth-Service/blob/main/docs/EVENTS.md)

The new documentation links become available remotely
after the individual documentation commit is pushed.

## 3. Network interfaces

| Interface | Address |
|---|---|
| Internal REST | http://auth-service:8081 |
| Gateway prefix | /auth |
| OAuth2 | https://auth-oauth-service:9443 |

## 4. User REST contract

| Method | Path | Access | Success |
|---|---|---|---|
| POST | /api/auth/register/ | Public | 201 |
| POST | /api/auth/login/ | Public | 200 |
| GET | /api/auth/me/ | JWT | 200 |
| POST | /api/auth/logout/ | JWT | 200 |

Registration requires name, email and password.

Public registration assigns the CUSTOMER role.

Login returns access_token, token, token_type,
expires_in and user information.

Logout does not revoke previously issued JWTs.

## 5. Shared user JWT

- Algorithm: HS256.
- Lifetime: 3600 seconds.
- Generated claims: sub, role, iat, exp.
- User roles: ADMIN and CUSTOMER.
- Signing configuration: DJANGO_SECRET_KEY.

Shipping must use the same raw signing key in
JWT_SECRET_KEY.

Historical Catalog interoperability uses the agreed
Base64 representation of that raw key.

Downstream services must enforce their own
authorization policies.

## 6. OAuth2 contract

Grant: client_credentials.

Access tokens are opaque and expire after 300 seconds.

| Client | Authorized scopes |
|---|---|
| accounting-client | payments:read |
| inventory-client | inventory:read inventory:write |
| supplier-client | products:write |

Endpoints:

- POST /oauth/token/
- POST /oauth/introspect/

Both use the dedicated HTTPS interface on port 9443
in the LAB9 Kubernetes deployment.

Resource Servers authenticate using their own
confidential credentials.

Inactive tokens must be rejected.

Scope validation does not replace business authorization.

## 7. Kafka integration

| Property | Value |
|---|---|
| Topic | auth-events |
| Event | UserCreated |
| Schema version | 1 |
| Partition key | aggregateId |
| Source | auth-service |
| Aggregate type | User |

UserCreated contains a null before snapshot and
an after snapshot containing id, role and createdAt.

Passwords, email addresses and JWTs are excluded.

Publication occurs after database commit and remains
best effort.

## 8. Database ownership

Database: auth_db.

Other services must not directly modify Auth tables.

## 9. Validation status

Previous automated tests: 54/54.

OAuth2 HTTPS interactions were previously tested with
controlled Resource Server clients.

Actual Payment, Inventory and Catalog OAuth2 business
integration requires collective validation.
