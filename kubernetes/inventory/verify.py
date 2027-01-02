"""Read-only consistency check for a small, quiescent local Inventory installation."""
import json
import subprocess

CONTEXT = "kind-inventory-final09"
NAMESPACE = "inventory-final09"


def kube(*args, stdin=None):
    return subprocess.check_output(
        ["kubectl", "--context", CONTEXT, "-n", NAMESPACE, *args],
        input=stdin, text=True, timeout=90,
    ).strip()


def sql(query, database="lab8_history"):
    return kube("exec", "db-0", "-c", "db", "--", "psql", "-XAt", "-v",
                "ON_ERROR_STOP=1", "-U", "lab8_owner", "-d", database, "-c", query)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


# Read committed records from the beginning without changing application offsets.
AUDIT = """
import json, time
from confluent_kafka import Consumer, TopicPartition, KafkaError

topic = 'inventory.events.v1.history'
c = Consumer({'bootstrap.servers': 'kafka:9092', 'group.id': 'inventory-local-audit',
              'enable.auto.commit': False, 'enable.partition.eof': True,
              'isolation.level': 'read_committed'})
try:
    partitions = set(c.list_topics(timeout=10).topics[topic].partitions)
    c.assign([TopicPartition(topic, p, 0) for p in partitions])
    records = {}
    deadline = time.monotonic() + 30
    while partitions:
        if time.monotonic() > deadline:
            raise TimeoutError('Kafka snapshot incomplete')
        m = c.poll(1)
        if m is None:
            continue
        if m.error():
            if m.error().code() == KafkaError._PARTITION_EOF:
                partitions.discard(m.partition())
                continue
            raise RuntimeError('Kafka read failed')
        e = json.loads(m.value())
        row = [e['aggregateId'], e['aggregateVersion'], e['eventType'], e['payload']]
        if m.key() != str(row[0]).encode() or records.setdefault(e['eventId'], row) != row:
            raise ValueError('Bad key or conflicting replay')
    print(json.dumps(records))
finally:
    c.close()
"""


def main():
    ns = json.loads(kube("get", "namespace", NAMESPACE, "-o", "json"))
    require(ns["metadata"]["labels"].get("inventory.dsbd/managed") == "final09", "Wrong namespace")
    require(kube("get", "job/bootstrap", "-o", "jsonpath={.status.succeeded}") == "1", "Bootstrap")
    claims = json.loads(kube("get", "pvc", "-o", "json"))["items"]
    require(len(claims) == 7 and all(x["status"]["phase"] == "Bound" for x in claims), "Storage")
    require(sql("select count(*) from _prisma_migrations where finished_at is not null") == "2", "Migrations")
    require(sql("select count(*) from inventory_outbox where published_at is null") == "0", "Pending events")
    rows = json.loads(sql("""
        select json_object_agg(event_id, json_build_array(aggregate_id, aggregate_version,
                               event_type, payload)) from inventory_outbox
    """))
    require(rows, "Supply synthetic stock first")
    records = json.loads(kube("exec", "-i", "deploy/consumer", "--", "python", "-", stdin=AUDIT))
    read_db = "inventory_dashboard_history"
    ids = sql("select event_id from processed_events", read_db).splitlines()
    require(rows == records and set(ids) == set(rows), "Outbox, Kafka or processed IDs differ")
    stock = sql("""
        select product_id, quantity, reserved_quantity, max(aggregate_version)
        from inventory left join inventory_outbox on product_id = aggregate_id
        group by product_id, quantity, reserved_quantity order by product_id
    """)
    projection = sql("""
        select product_id, quantity, reserved_quantity, aggregate_version
        from inventory_projection where not is_deleted order by product_id
    """, read_db)
    require(stock == projection, "Projection differs from stock")
    print(f"Verified {len(rows)} distinct events and {len(stock.splitlines())} products")


if __name__ == "__main__":
    main()
