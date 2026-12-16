"""A bounded, read-only workload. Each process measures one run."""
from collections import Counter
from itertools import cycle
import json
import os
from locust import HttpUser, constant, events, task

TARGET = "http://proxy:8000"
MIX = os.environ.get("MIX", "hot")
ids = cycle(range(1, {"hot": 5, "medium": 40, "wide": 100}[MIX] + 1))
paths, instances = Counter(), Counter()


class Reader(HttpUser):
    host = TARGET
    wait_time = constant(0.08)

    @task
    def read_item(self):
        item = next(ids)
        expected = {"id": item, "name": f"Kit {item:03}", "stock": 10 + item % 17}
        # A fixed absolute address and no redirects keep the workload inside the lab.
        with self.client.get(f"{TARGET}/equipment/{item}", name="/equipment/{id}",
                             timeout=4, allow_redirects=False, catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code or 'connection failure'}")
                return
            try:
                valid = response.json() == expected
            except ValueError:
                valid = False
            if not valid:
                response.failure("Unexpected item")
                return
            paths[response.headers.get("X-Lab-Path", "unknown")] += 1
            instances[response.headers.get("X-Lab-Instance", "unknown")] += 1


@events.quitting.add_listener
def summary(environment, **kwargs):
    stats = environment.stats.total
    n = stats.num_requests
    lookups = paths["hit"] + paths["miss"] + paths["fill-error"]
    print("LAB_RESULT", json.dumps({
        "mix": MIX, "requests": n, "failures": stats.num_failures,
        "error_pct": round(100 * stats.num_failures / n, 3) if n else None,
        "rps": round(stats.total_rps, 2),
        "p50_ms": stats.get_response_time_percentile(0.5) if n else None,
        "p95_ms": stats.get_response_time_percentile(0.95) if n else None,
        "db_reads": sum(paths[k] for k in ("off", "miss", "fill-error", "fallback")),
        "hit_pct": round(100 * paths["hit"] / lookups, 2) if lookups else None,
        "paths": dict(paths), "instances": dict(instances),
    }), flush=True)
