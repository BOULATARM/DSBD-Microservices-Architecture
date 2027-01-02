# Inventory on a dedicated local cluster

This contribution uses the [Inventory contract](../../docs/contracts/INVENTORY_CONTRACT.md)
and [published implementation](https://github.com/ghazlio00o/inventory-service/tree/5645373c9e88787b8ec54724d11e7013d7e50c8b).
Use a disposable Linux amd64 kind cluster with dynamic `standard` storage, CoreDNS
(`cluster.local`), an enforcing NetworkPolicy implementation and permission for
the provisioning containers to run as root. Keep the cluster private.

## Components

The manifests pin [Docker Hub](https://hub.docker.com/r/ghazlio00o/inventory-service)
images by digest. Tags at publication were `writer-5645373c9e88`,
`python-5645373c9e88` and `bootstrap-5645373c9e88`.
No Gateway, registration worker, public listener or shared infrastructure is installed.

| Endpoint | Purpose |
|---|---|
| `inventory-service:8083` | REST writer, health and dashboard relay |
| `grpc:50051` | Plaintext CheckAvailability adapter |
| `dashboard:58114` | Internal bearer-protected read API |
| `db:5432` | Dedicated PostgreSQL 17.12, write and read databases |
| `kafka:9092` | Dedicated Kafka 4.4.0, internal KRaft controller on 9093 |

The writer uses `PORT` and `INVENTORY_DASHBOARD_PORT`. Container mode uses
`INVENTORY_DOCKER`, `LAB8_DB_PORT` and `LAB8_KAFKA_PORT`. Keep service names,
ports and advertised listeners unchanged. A single publisher drains the transactional
outbox into `inventory.events.v1.history`. The `dashboard_history_v1` consumer
projects committed records into `inventory_dashboard_history`.

## First installation

Run from the collective repository root in Bash with kubectl and Python 3.
Use a fresh cluster named `inventory-final09` and a dedicated kubeconfig.
Stop on any error. Apply the **phases in order**. Applying the entire base or
overlay at once can race credential provisioning. Never target an existing namespace.

```bash
set -eu
ctx=kind-inventory-final09
ns=inventory-final09
overlay=kubernetes/inventory-final
k() { kubectl --context "$ctx" -n "$ns" "$`"; }
kubectl --context "$ctx" create -f "$overlay/namespace.yaml"
kubectl kustomize "$overlay" >/dev/null
k apply --dry-run=client -k "$overlay"
k apply --dry-run=server -k "$overlay"
k apply -k "$overlay" -l inventory.dsbd/phase=storage
k rollout status sts/db --timeout=5m
k rollout status sts/kafka --timeout=5m
k exec kafka-0 -c kafka -- /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list
k apply -k "$overlay" -l inventory.dsbd/phase=bootstrap
k wait --for=condition=complete job/bootstrap --timeout=10m
k apply -k "$overlay" -l inventory.dsbd/phase=apps
k wait --for=condition=available deployment --all --timeout=5m
k get pods,svc,pvc,jobs
```

The owner key is generated on the owner PVC and referenced by `POSTGRES_PASSWORD_FILE`.
Bootstrap applies both migrations to `lab8_history`, creates the topic, read schema,
role files and installation marker. No pre-existing Kubernetes Secret is required.
Only the writer mounts its `DATABASE_URL`, the publisher its `PUBLISH_PASSWORD`,
and the consumer and dashboard their distinct `READ_CONFIG` files. The dashboard
also receives `READ_TOKEN`. Runtime mounts are read-only. Restrict exec, logs,
volume access and backups. Never print the files. Keep all seven PVCs together.
A failed installation needs inspection before retry. Never reset or rerun provisioning
against shared stores. Preserve the completed Job.

## Caller connectivity

Use [the optional link](../inventory-gateway-link/service.yaml) in each approved caller
namespace without an existing `inventory-service`. Check for name collisions first.
For a new local test namespace only:

```bash
kubectl --context "$ctx" create namespace callers-final09
kubectl --context "$ctx" label namespace callers-final09 inventory.dsbd/access=client
kubectl --context "$ctx" -n callers-final09 create -k kubernetes/inventory-gateway-link
```

Ingress allows labeled caller namespaces with `app=gateway` or `app=order` for REST
and only `app=order` for gRPC. Keep control of those labels. Test blocked connections
to db, Kafka and dashboard from callers. These policies require CNI enforcement
and do not restrict egress. ClusterIP and namespaces alone provide no security boundary.

The Gateway owner must append `"inventory-service":"http://inventory-service:8083"`
to `GATEWAY_STATIC_SERVICES`, preserve existing entries and keep
`GATEWAY_ALLOW_DYNAMIC_REGISTRATION=false`. From the caller namespace, check
`http://gateway-service:8080/registry/services` and `/inventory/health/ready`.
Order 2.2 uses `STANDALONE=0`, `USE_GRPC=0` and `INVENTORY_URL=http://inventory-service:8083`.
Use `grpc.inventory-final09.svc.cluster.local:50051` for an explicit adapter test.
Coordinate positive int32 product IDs and stock loading with Catalog. The full Saga
also needs real authentication, Order storage and Shipping mTLS for cancellation.

## Verification and recovery

The database starts empty. On disposable data only, create a fresh synthetic product:

```bash
k exec db-0 -c db -- psql -X -v ON_ERROR_STOP=1 -U lab8_owner -d lab8_history -c \
  "INSERT INTO inventory(id,product_id,quantity,updated_at) VALUES(gen_random_uuid(),1900000001,10,now())"
k exec deploy/grpc -- python docs/lab4_grpc_demo.py --probe 1900000001 10 true
```

Use the [REST examples](../../docs/contracts/INVENTORY_CONTRACT.md) with that product ID.
Replay reserve and release with the same order ID and basket. Confirm one movement per
transition. Race three distinct seven-unit reservations against ten units and expect one
success and two conflicts. Release the winner. After convergence run
`python kubernetes/inventory/verify.py`. This read-only check requires kubectl exec,
a small quiescent installation and full Kafka retention. It compares event IDs,
payloads, stock and versions without advancing application offsets.

Restart one workload at a time with `k rollout restart deployment/inventory-service`
and `k rollout status deployment/inventory-service`. For storage use `sts/db` or
`sts/kafka` and wait for recovery before the next restart. Recheck the dashboard and
run verification again. Worker readiness checks role access only. Monitor outbox age,
consumer progress and projection freshness separately.

Single replicas and Recreate updates suit this RWO lab setup. Kafka has a 512 MiB heap
and a 1 GiB limit. The writer requests 100m CPU with burst capacity for Prisma.
Measure CPU, PostgreSQL connection budgets and storage access before adding writer replicas
or HPA. Keep one publisher and broker until fencing and replication are reviewed.
Shared infrastructure requires a separate provisioning design. Protected writes still
require HTTPS introspection and `inventory:read` / `inventory:write` scope enforcement.
Keep business endpoints private pending OAuth2 integration.
