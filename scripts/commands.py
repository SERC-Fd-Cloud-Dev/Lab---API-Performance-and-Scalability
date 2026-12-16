"""Translate the safe lab choices into Compose commands and local checks."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess as sp
import time
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler, Request

ROOT = Path(__file__).resolve().parents[1]
HTTP = build_opener(ProxyHandler({}))
URL = "http://127.0.0.1:8000"
PROJECT = "kitroom13"
ENV = os.environ.copy()
ENV.pop("COMPOSE_PROFILES", None)
ENV["CACHE_MODE"] = "off"
ENV["KITROOM_KEY"] = ""


def keyfile():
    return Path.home() / ".cache" / ("kitroom13-" + sha256(str(ROOT).encode()).hexdigest()[:12])


def dc(*args, capture=False, timeout=240):
    command = ["docker", "compose", "-p", PROJECT, "-f", str(ROOT / "compose.yaml"), *args]
    return sp.run(command, cwd=ROOT, env=ENV, text=True, check=True, timeout=timeout,
                  stdout=sp.PIPE if capture else None).stdout


def request(path, post=False):
    req = Request(URL + path, method="POST" if post else "GET")
    with HTTP.open(req, timeout=9) as response:
        return response.status, json.load(response), response.headers


def smoke():
    _, ready, _ = request("/health")
    _, item, headers = request("/equipment/7")
    if ready.get("ready") is not True or item != {"id": 7, "name": "Kit 007", "stock": 17}:
        raise RuntimeError("Check the seed and the service on port 8000.")
    print(ready, item, headers["X-Lab-Path"])
    return ready["cache"]


def check(expected):
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        counts = Counter()
        try:
            for _ in range(12):
                counts[request("/instance")[1]["instance"]] += 1
            if len(counts) == expected:
                print("Responding instances", dict(counts))
                return smoke()
        except (OSError, URLError) as error:
            print("Waiting for proxy", error)
        print("Recent sample", dict(counts))
        time.sleep(2)
    raise RuntimeError("No matching sample. Check docker compose ps -a and proxy logs.")


def configure(number, mode):
    ENV["CACHE_MODE"] = mode
    dc("up", "-d", "--wait", "--scale", f"api={number}", "db", "cache", "api", "proxy", timeout=600)
    time.sleep(3)
    if check(number) != mode:
        raise RuntimeError("Unexpected cache setting. Check the API containers.")


def queue_counts():
    output = dc("exec", "-T", "broker", "rabbitmqctl", "-q", "list_queues",
                "name", "messages_ready", "messages_unacknowledged", "consumers", capture=True)
    result = {}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[0] in ("reports", "audit", "notify"):
            result[fields[0]] = tuple(map(int, fields[1:]))
    print("Queue       ready  unacked  consumers")
    for name, row in sorted(result.items()):
        print(f"{name:10} {row[0]:5} {row[1]:8} {row[2]:10}")
    return result


def ensure_empty():
    queues = queue_counts()
    if "reports" not in queues or any(r or u for r, u, _ in queues.values()):
        raise RuntimeError("Wait for all queues to drain. Check consumer logs before retrying.")


def measure(mix, users, ui):
    mode = smoke()
    # Only the 100 disposable inventory keys are cleared. No global flush.
    if mode == "on":
        keys = [f"kit13:item:{i}" for i in range(1, 101)]
        dc("exec", "-T", "cache", "redis-cli", "DEL", *keys)
    for seconds, label in [(10, "WARM-UP"), (30, "MEASURE")]:
        show = ui and seconds == 30
        print(label, f"{seconds}s {users} users at {users}/s, {mix}, cache {mode}", flush=True)
        args = ["run", "--rm", "-T", "--no-deps", "-e", f"MIX={mix}"]
        if show:
            args += ["--service-ports"]
        args += ["load", "-f", "/mnt/locust/locustfile.py", "--host", "http://proxy:8000",
                 "-u", str(users), "-r", str(users), "-t", f"{seconds}s",
                 "--exit-code-on-error", "0", "--only-summary", "--stop-timeout", "3"]
        args += ["--autostart", "--autoquit", "5"] if show else ["--headless"]
        dc(*args, timeout=90)


def dispatch(args):
    action = args.action
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI unavailable. Use evidence/fallback.md for interpretation.")
    if action == "preflight":
        dc("version")
        dc("config", "--quiet")
        sp.run(["docker", "info", "--format", "{{.ServerVersion}}"], check=True, timeout=15)
        return
    key = keyfile()
    if action == "up" and not key.exists():
        key.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            f.write(secrets.token_urlsafe(24))
    if key.exists():
        ENV["KITROOM_KEY"] = key.read_text().strip()
    elif action != "down":
        raise RuntimeError("Start with python scripts/lab.py up 1 off in this copy.")
    if action == "up":
        configure(args.number, args.mode)
    elif action == "check":
        check(args.number)
    elif action == "run":
        measure(args.mix, args.users, args.ui)
    elif action == "stop-one":
        ids = dc("ps", "-q", "--status", "running", "api", capture=True).split()
        if len(ids) != 3:
            raise RuntimeError("Start and check three replicas first.")
        victim = ids[-1]
        print("Stopping API", victim[:12], flush=True)
        sp.run(["docker", "stop", "--time", "3", victim], check=True, timeout=20)
        time.sleep(3)
        check(2)
    elif action == "mq":
        current = dc("ps", "-q", "--status", "running", "worker", capture=True).split()
        if len(current) > args.number:
            ensure_empty()
        dc("--profile", "messaging", "up", "-d", "--wait", "--scale", f"worker={args.number}",
           "broker", "worker", "audit", "notify", timeout=600)
        for _ in range(12):
            time.sleep(2)
            values = queue_counts()
            if all(values.get(k, (0, 0, 0))[2] == n for k, n in
                   (("reports", args.number), ("audit", 1), ("notify", 1))):
                return
        raise RuntimeError("Check broker and consumer logs. Wait for registration.")
    elif action == "login":
        print("Private management UI only. User lab. Local password", ENV["KITROOM_KEY"])
    elif action == "burst":
        ensure_empty()
        for _ in range(args.jobs):
            status, body, _ = request("/reports", post=True)
            if status != 202 or not body.get("job_id"):
                raise RuntimeError("Check broker confirmation and job ID.")
            print(status, body["job_id"], flush=True)
    elif action == "queues":
        queue_counts()
    elif action == "event":
        dc("exec", "-T", "api", "python", "-m", "app.broker")
    elif action == "down":
        if dc("ps", "-q", "--status", "running", "broker", capture=True).strip():
            ensure_empty()
        dc("--profile", "messaging", "--profile", "load", "down")
        key.unlink(missing_ok=True)
