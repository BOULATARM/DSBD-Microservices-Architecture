# Contribution Guidelines

## Repository scope

This repository contains shared architecture deliverables.

Do not add complete microservice source-code directories.

Each microservice must have its own GitHub repository
and Docker Hub image.

## Contribution workflow

1. Clone the collective repository.
2. Create a dedicated feature branch.
3. Add or update your service deployment manifests.
4. Update the shared integration configuration as needed.
5. Document your service repository and Docker image.
6. Validate your changes.
7. Commit and push your branch.
8. Open a Pull Request targeting main.

## Suggested branches

- feature/catalog-integration
- feature/order-integration
- feature/inventory-integration
- feature/payment-integration
- feature/final-architecture

## Required contribution

Each service maintainer should provide:

- Independent GitHub source repository URL.
- Docker Hub image and version tag.
- Kubernetes Deployment and Service manifests.
- Required configuration and secret variable names.
- Database initialization or migration instructions.
- Gateway routing configuration where applicable.
- Messaging and event integration configuration.
- Integration test results and known limitations.

## Security rules

- Never commit actual credentials.
- Never commit private keys or JWT tokens.
- Never commit local .env files.
- Never commit database dumps or runtime data.
- Use Kubernetes Secrets and environment variables.

## Pull Request review

Do not overwrite another member's contribution without
coordination.

Changes to shared infrastructure must be reviewed before
merging.

Preserve historical lab deliverables and clearly document
changes introduced for the final architecture.

## Final integration

The complete architecture must be tested collaboratively
before being described as fully operational.
