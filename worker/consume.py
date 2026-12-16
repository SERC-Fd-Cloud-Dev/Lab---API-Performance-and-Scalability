"""Run a single consumer per process. Only report jobs take simulated time."""
import json
import socket
import sys
import time
from contextlib import closing
from app.broker import connect, topology


def handle(channel, method, properties, body):
    message = json.loads(body)
    if message["kind"] == "report":
        time.sleep(2)
    print(message["kind"], socket.gethostname(), "completed", message["id"],
          "redelivered", method.redelivered, flush=True)
    channel.basic_ack(delivery_tag=method.delivery_tag)


if __name__ == "__main__":
    with closing(connect()) as conn:
        ch = conn.channel()
        topology(ch)
        ch.basic_qos(prefetch_count=1)
        ch.basic_consume(queue=sys.argv[1], on_message_callback=handle, auto_ack=False)
        ch.start_consuming()
