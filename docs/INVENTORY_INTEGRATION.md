# Inventory integration

[Source](https://github.com/ghazlio00o/inventory-service/tree/5645373c9e88787b8ec54724d11e7013d7e50c8b)
and [service contract](contracts/INVENTORY_CONTRACT.md). Both deployments pin the
[public images](https://hub.docker.com/r/ghazlio00o/inventory-service) by digest
using tags `writer-5645373c9e88`, `python-5645373c9e88` and `bootstrap-5645373c9e88`
on Linux amd64. No source build or additional Gateway is required.

**Private labs only.** This release lacks HTTPS OAuth2 introspection, active-token
validation and `inventory:read` / `inventory:write` enforcement. Keep the Gateway
private too. Do not route public traffic here. The dashboard requires its separate
static bearer. Order 2.2 uses REST without a token. A secure rollout requires a
published, tested writer that denies on Auth failure, trusted CA and dedicated resource
credentials, authorized Order grants and a protected gRPC path.

## Data and credentials

The REST writer on `inventory-service:8083` serializes holds by order ID in PostgreSQL
17.12 (`db:5432`, `lab8_history`). `grpc:50051` delegates CheckAvailability to REST.
Triggers populate the outbox. One publisher sends product snapshots to
`inventory.events.v1.history`. One `dashboard_history_v1` consumer deduplicates by UUID
and projects newer versions into `inventory_dashboard_history` for `dashboard:58114`.

Use **fresh dedicated stores**. Bootstrap checks database identity, requires an absent
topic on first install and creates three partitions. The client fixes the broker DNS
to `kafka:9092`. Lab 8 also uses Kafka 4.4.0, but ownership, topic lifecycle, advertised
DNS and transactional producer identity on a shared broker are unresolved.
Keep the private single-broker KRaft deployment until those are agreed.

Generate a different owner key for each installation outside Git (Bash):

```bash
umask 077
export INVENTORY_OWNER_FILE="$(mktemp)"
python3 -c 'import secrets,sys; sys.stdout.write(secrets.token_hex(32))' > "$INVENTORY_OWNER_FILE"
```

Retain exactly 64 lowercase hex bytes without a newline. Protect this file, the
installation marker and all seven volumes together. Bootstrap runs Prisma migrations
and generates separate role files for writer, publisher, consumer and API. Runtime
pods mount only their own files. Restrict volume and exec access. Never dump credentials.
After a partial install, investigate before retrying. Never reset an existing installation.

## Docker Compose

Use a separate Compose project and an existing trusted Gateway network with unique
`inventory-service` and `grpc` aliases. Only REST, gRPC and optional registration
join this edge. The internal backend publishes no ports. Use dedicated network
subnets in a local override if Docker has exhausted its address pools.

```bash
export INVENTORY_EDGE_NETWORK=dsbd-lab8_default
docker network inspect "$INVENTORY_EDGE_NETWORK" --format '{{.Name}}'
inv() { docker compose -f compose.inventory.yaml --profile registration "$`"; }
inv config -q
inv up -d --wait --wait-timeout 300
inv ps -a
curl -fsS http://127.0.0.1:18091/registry/services
curl -fsS http://127.0.0.1:18091/inventory/health/ready
```

The registration profile requires a dynamic Lab 8 Gateway at `gateway:8080`.
It checks every five seconds and restores a missing entry without overwriting conflicts.
For a static Gateway omit `--profile registration` and use the entry below.
Use `inv stop` and the same up command to resume.

## Kubernetes

Use a fresh dedicated namespace, CoreDNS, an enforcing CNI and dynamic `standard`
storage. Run from the repository root with the intended private context selected.
Use a new owner file. Apply phases in order to avoid racing bootstrap.

```bash
set -eu
ns=dsbd-inventory-final
k() { kubectl -n "$ns" "$`"; }
kubectl create -f kubernetes/inventory-final/namespace.yaml
k create secret generic inventory-owner --from-file=inventory_owner="$INVENTORY_OWNER_FILE"
kubectl kustomize kubernetes/inventory-final >/dev/null
k apply -k kubernetes/inventory-final -l inventory.dsbd/phase=storage
k rollout status sts/db --timeout=5m
k rollout status sts/kafka --timeout=5m
k exec kafka-0 -c kafka -- /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list
k apply -k kubernetes/inventory-final -l inventory.dsbd/phase=bootstrap
k wait --for=condition=complete job/bootstrap --timeout=10m
k apply -k kubernetes/inventory-final -l inventory.dsbd/phase=apps
k rollout status deployment/inventory-service --timeout=5m
k get pods,svc,pvc,jobs
```

In each approved private caller namespace, check that the name is available first.
The optional ExternalName uses the `cluster.local` suffix. Only trust namespaces
where operators control workload labels. Policies restrict ingress, not egress.

```bash
kubectl label namespace "$CALLER_NAMESPACE" inventory.dsbd/access=client
kubectl -n "$CALLER_NAMESPACE" create -k kubernetes/inventory-gateway-link
```

Gateway (`app=gateway`) and Order (`app=order`) resolve `http://inventory-service:8083`.
Order can also reach `grpc.dsbd-inventory-final.svc.cluster.local:50051`.
The collective Gateway disables dynamic registration. Its owner must append
`"inventory-service":"http://inventory-service:8083"` to `GATEWAY_STATIC_SERVICES`
while preserving existing entries. Check `gateway-service:8080/registry/services`,
`/inventory/health` and `/inventory/health/ready`. Set Order `STANDALONE=0`,
`USE_GRPC=0` and `INVENTORY_URL=http://inventory-service:8083`. Coordinate matching
positive int32 IDs with Catalog before testing actual orders.

## Writer scaling and checks

Start three writers with 200m CPU requests. All share the read-only writer role file
on a ReadWriteOnce claim, so use a single schedulable node for this lab. Before scaling,
verify volume placement, CPU capacity and PostgreSQL connection headroom for six pods.
Only enable the optional HPA with working resource metrics:

```bash
k top pods
k apply -f kubernetes/inventory/hpa.yaml
k get hpa
```

The CPU target is 70%, range 1–6. Avoid reapplying the initial replica count during
autoscaling. Keep PostgreSQL, broker, workers and bootstrap singletons. Check worker
progress separately from probes. This setup has no HA.

On a disposable installation insert a new fixture once:

```bash
k exec db-0 -c db -- psql -X -U lab8_owner -d lab8_history -v ON_ERROR_STOP=1 -c \
  "INSERT INTO inventory(id,product_id,quantity,updated_at) VALUES(gen_random_uuid(),1900000001,10,now())"
```

Use the contract request bodies with this ID. Replay identical reserve and release
requests, then race three distinct orders for seven units each. Expect one success,
two conflicts and three available units. Release the winner. Compare SQL stock, published
outbox IDs and processed events with the authenticated dashboard after convergence.
Restart one StatefulSet at a time and recheck stock and versions.

## Local validation scope

On a dedicated kind test namespace with the pinned images, both Prisma migrations
completed and all seven claims bound. Three writers shared one claim. Simultaneous
requests to distinct pod IPs produced one success and two insufficient-stock conflicts.
All three reported three available units and accepted identical compensation retries.
The isolated official Gateway with the static entry passed health, readiness, checks,
reservation, replay, release and authenticated dashboard tests. The real Order 2.2
client functions exercised REST and gRPC with standalone disabled. This does not
certify an authenticated multi-service order lifecycle. SQL recorded eight movements
and ten published events across two products with stock restored. The HPA was
accepted by the API. CPU scaling was not measured because Metrics Server was absent.
Replaying all ten Kafka records through the real projection logic returned ten duplicates.
After a PostgreSQL restart both products still had ten physical and zero reserved units,
with eight movements and all ten published outbox rows intact.

Compose was exercised with the Lab 8 Gateway service alone on loopback port 18091.
After a broker timeout during parallel stack startup, a clean installation run
separately completed bootstrap, automatic registration, health checks and initial
dashboard projection. Preserve partially provisioned volumes for diagnosis and use
a different project, network and key for a fresh run.
