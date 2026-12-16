# Starter code tour

Start with one question. When a member of staff asks for item 7 twice, which lines of Python run twice and which might run only once?

## Where to start

For Exercise 1, open [main.py](main.py) and [inventory.py](inventory.py) side by side. The first file handles HTTP. The second decides where to get an answer. Keeping those jobs separate lets us test the lookup without a running web server.

- **Follow a request** in `app/`. The cache and database files each handle communication with a different service.
- **Run the experiment** from the repository root with `scripts/lab.py`. It uses `compose.yaml` to start the services and `locustfile.py` to send the same kind of request repeatedly.
- **Record what happened** in [evidence/results.md](../evidence/results.md). Each experiment needs a prediction before the run and an explanation afterwards.
- Leave `worker/` until the optional messaging exercise. The stock lookup does not require a broker.

## Follow one request

```mermaid
flowchart TD
    C["Client"] -->|"GET /equipment/7"| N["NGINX"]
    N --> A["main.py • equipment"]
    A --> L["inventory.py • lookup"]
    L -->|"cache on"| R["cache.py • Redis"]
    L -->|"off, miss or unavailable"| D["database.py • PostgreSQL"]
```

[Open the diagram separately — request path through the python files](../assets/lookup.svg)

The proxy forwards the request to one API instance. Its route calls the lookup function. The lookup returns a cached item or reads stock from PostgreSQL. The API sends the item back to the client through the same proxy.

1. In [main.py](main.py) find `@app.get("/equipment/{id}")`. FastAPI converts the path value to an integer. The route rejects numbers outside 1–100 with HTTP 404. A non-integer produces a validation error (422). Read `lookup(id, read_stock, cache)` aloud. Passing `read_stock` without brackets gives the lookup a function it can call later.
2. In [inventory.py](inventory.py) follow `lookup`. With no cache it calls `read_stock(7)`. With a cache it looks up `kit13:item:7` first. A hit returns immediately. A miss reads the database and saves a JSON copy for 120 seconds. `None` means there is no item. The function never stores that as stock.
3. In [database.py](database.py), `with pool.connection()` borrows a connection and returns it afterwards. The SQL joins one item to its movements and adds the changes. The `%s` stands for a value supplied separately to the driver. [The seed](../data/seed.sql) gives each of 100 items 500 movements. For item 7, the opening 17 plus cancelling movements leaves 17. The query does real work on every uncached read.
4. In [cache.py](cache.py), `get` reads a key and `setex` saves a value with an expiry. The adapter translates a Redis error into `CacheUnavailable`. Return to `inventory.py`. Find the different outcomes when a read fails (`fallback`) and when a write fails (`fill-error`). Both can still return the database result. Database failure can produce HTTP 503.
5. Back in [main.py](main.py), the route adds the path and the container hostname as HTTP headers. These are lab diagnostics. They leave the stock JSON unchanged.

```json
{"id": 7, "name": "Kit 007", "stock": 17}
```

### Why does the lookup receive a function?

```python
item, path = lookup(id, read_stock, cache)
```

The two values on the left are the answer and the route used to find it. The caller passes `read_stock` as a possible action. If the item is already in Redis, `lookup` can return it immediately. Passing `read_stock(id)` would run the query before the cache check, wasting the work you hoped to avoid. Read the line above in [main.py](main.py), then find the line that actually calls `read_stock(item_id)` in [inventory.py](inventory.py).

**Trace it yourself.** With caching enabled and an empty cache, mark where the first request returns. Now start again before expiry. Point to the line that can skip SQL. What would make that shortcut unsafe after a stock change?

## Which files matter for each experiment?

| Open this file | What to look for |
|---|---|
| [compose.yaml](../compose.yaml) and [Dockerfile](../Dockerfile) | Compose names services and their network. The image installs [the Python packages](../requirements.txt) and starts FastAPI with Uvicorn. Replicas use the same code. |
| [locustfile.py](../locustfile.py) | `Reader` repeats one GET. A shared cycle chooses the next ID. A check rejects incorrect JSON, then two counters group valid replies by path and instance. |
| [nginx.conf](../nginx/nginx.conf) | `proxy_pass` forwards traffic to the upstream group. `resolve` refreshes the addresses for `api`. `proxy_next_upstream` allows a limited second attempt for certain failed reads. |
| [broker.py](broker.py) and [consume.py](../worker/consume.py) | For Exercise 3 only. `topology` declares exchanges, queues and bindings. `publish` waits for broker confirmation. A consumer receives one message, does its work and then acknowledges it. |
| [lab.py](../scripts/lab.py) and [commands.py](../scripts/commands.py) | The first file accepts a short list of safe choices. The second starts containers, samples IDs and runs Locust. You can use these controls without learning the orchestration code. |
| [Offline checks](../tests/test_lab.py) and [replay](../scripts/replay.py) | Checks use stand-ins for services. Replay prints synthetic evidence. Neither measures live performance. |

**Other requests.** `GET /health` verifies an uncached seeded read and reports the configured mode. `GET /instance` reports the responding hostname even if the database is slow. `POST /reports` needs the optional broker. It can return HTTP 202 and a job ID after acceptance or 503 if the API cannot confirm delivery.

**Your changes.** Edit [your record](../evidence/results.md) only. Choose settings via the helper. You do not need to modify Python, SQL, NGINX or Docker configuration. [Return to the lab](../README.md).
