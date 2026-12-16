"""One direct route for reports and a fanout exchange for stock changes."""
from contextlib import closing
import json
import os
import uuid
import pika

DELIVERY_ERRORS = (pika.exceptions.AMQPError, OSError)


def connect():
    return pika.BlockingConnection(pika.ConnectionParameters(
        host="broker", credentials=pika.PlainCredentials("lab", os.environ["LAB_KEY"]),
        connection_attempts=1, socket_timeout=2, stack_timeout=4, blocked_connection_timeout=3,
    ))


def topology(ch):
    ch.exchange_declare(exchange="jobs", exchange_type="direct", durable=True)
    ch.queue_declare(queue="reports", durable=True)
    ch.queue_bind(queue="reports", exchange="jobs", routing_key="report")
    ch.exchange_declare(exchange="stock", exchange_type="fanout", durable=True)
    for queue in ("audit", "notify"):
        ch.queue_declare(queue=queue, durable=True)
        ch.queue_bind(queue=queue, exchange="stock", routing_key="")


def publish(kind):
    if kind not in ("report", "stock"):
        raise ValueError("Unknown message type")
    message_id = uuid.uuid4().hex
    with closing(connect()) as conn:
        ch = conn.channel()
        topology(ch)
        ch.confirm_delivery()
        # In Pika blocking mode, a nack or unroutable mandatory publish raises.
        ch.basic_publish(
            exchange="jobs" if kind == "report" else "stock", routing_key=kind,
            mandatory=True, properties=pika.BasicProperties(delivery_mode=2, message_id=message_id),
            body=json.dumps({"id": message_id, "kind": kind, "item": 7}).encode(),
        )
    return message_id


if __name__ == "__main__":
    print("Stock event", publish("stock"))
