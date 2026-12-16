# Exercise 2 — Scale the API and stop one replica

Three copies of the same API can share traffic. Investigate whether the copies actually receive requests and what a user sees when one stops.

**Estimated time:** 35 minutes including checks and reflection.  
**Work:** Individual. A partner can watch the second terminal. Keep your own record.  
**Prerequisites:** Recognise GET responses and read the load summary explained below.  
**Starting point:** Your populated `main` copy with `compose.yaml`, `nginx/nginx.conf` and `scripts/lab.py`.  
**What you will produce:** A controlled comparison, a failure timeline and a claim with a limitation in [your record](evidence/results.md).

[Back to the lab overview](README.md)

## Learning outcomes

1. Demonstrate traffic reaching distinct replicas through one address.
2. Trace an instance failure and recovery without claiming host redundancy.
3. Choose a further comparison and defend a scaling decision.

## Before you start

In [the starter tour](app/README.md) inspect `instance` and the NGINX configuration. Only edit your record. The helper changes the running service count.

### Key idea

Scaling **up** gives one instance more resources. Scaling **out** adds instances. Each stateless API can handle a fresh request because the client supplies the item ID and PostgreSQL owns stock. NGINX is the load balancer. It normally takes turns among available upstream addresses, called round robin. A sample may be uneven.

```mermaid
flowchart LR
    subgraph H["One Docker host"]
    L["Locust"] --> P["NGINX"]
    P --> A["API A"]
    P --> B["API B"]
    P --> C["API C"]
    A --> D["Shared PostgreSQL"]
    B --> D
    C --> D
    A -.-> R["Shared Redis"]
    B -.-> R
    C -.-> R
    end
```

[Open the diagram separately — three api replicas on one host](assets/replicas.svg)

The dotted cache paths are available to every replica but disabled for this comparison. All components compete for the same host. Three live processes do not guarantee three times the throughput.

[NGINX](nginx/nginx.conf) uses Docker’s internal DNS to find the current IP addresses for `api`. `resolve` refreshes the group, with a two-second DNS validity setting. A shared memory `zone` holds the upstream state. Addresses take time to change. Successful startup checks and live traffic tell you different things.

### Check your starting environment

1. In your own Codespace or local clone, open two terminals at the repository root. Use Python 3.14 and current Docker Compose v2. Check that the Docker server responds. Compose groups the services on a private network. Keep port 8000 private. Use the supplied target only.
2. `up 1 off` sets one replica, disables cache reads and checks the sample stock. `ps` shows running containers. If this is your first run, allow time to pull the images before timing your comparisons.

```bash
python scripts/lab.py preflight
python scripts/lab.py up 1 off
docker compose ps
```

**Initial checkpoint**

- **Run or inspect** `python scripts/lab.py check 1`. It samples twelve GET requests to `/instance` via NGINX, then checks database readiness and item 7.
- **Expected result** is one responding hostname, ready true, cache off and stock 17.
- **Why this matters** is that a container count alone says nothing about which copies answered.
- **If it differs**, inspect `docker compose ps -a` and `docker compose logs --tail 20 proxy api`. Wait for startup before repeating the check.

> **Environment help** is available in [Using your Cloud Development Codespace](README-codespace.md). The helper supplies the project configuration.

## Part 1 — Guided walkthrough

**Goal** — Record a one-replica reference in about 6 minutes.

1. **Understand.** In [locustfile.py](locustfile.py), a simulated user requests one hot item (IDs 1–5 in turn), waits 80 ms after the response and repeats. Ten users start at ten per second. The fixed address `http://proxy:8000` goes through NGINX. Each valid response carries its serving hostname.
2. **Predict.** How many different names should appear in `instances`? Does the number of users set the request rate?
3. **Do.** Run a ten-second warm-up and a fresh 30-second sample. The helper stops each automatically.

```bash
python scripts/lab.py run hot 10
```

4. **Observe.** Record the second `LAB_RESULT` under `MEASURE`. Read p50 (median) and p95 (roughly 95% finish within this time), requests per second, failures, error percentage and instance counts. The DB read count covers validated replies only. Compare with p95 ≤300 ms, errors <1% and at least 100 requests/s together.

### Checkpoint 1

- **Check** that the single responding ID matches the startup sample and that you have measured requests.
- **Expected** is a single API behind the common address. Accept an honestly recorded target miss.
- **Explain** which component a client actually contacts.
- **If stuck**, check for an old run or a cache setting left on. Repeat after restoring the initial state.

## Part 2 — Guided application

**Goal** — Add two more APIs in about 7 minutes.

1. Decide whether p95 or RPS will be your primary comparison. Predict its direction before scaling. The helper supplies the lab environment and uses `docker compose up -d --wait --scale api=3` with the core services. Here `-d` runs containers in the background, `--wait` allows startup checks and `--scale` sets the desired total. Use the helper below to retain the project settings.
2. After startup, inspect service state and sample hostnames. Wait for DNS to converge. Record all names before repeating exactly the same workload.

```bash
python scripts/lab.py up 3 off
docker compose ps
python scripts/lab.py check 3
python scripts/lab.py run hot 10
```

3. Compare with the reference. Each API can borrow up to six database connections. What is the potential combined demand now?

### Checkpoint 2

- **Check** the twelve-probe sample against `instances` from the measured run.
- **Expected** is evidence of three serving IDs after convergence, with no requirement for equal counts or higher throughput.
- **Explain** one constraint on the database or load generator that could mask a benefit.
- **If stuck**, compare `docker compose ps` with `docker compose logs --tail 15 proxy`. Recheck before accepting an incomplete sample.

## Part 3 — Supported practice

**Goal** — Observe a controlled failure, restore three replicas and scale in. Allow 11 minutes.

**Requirements**

Use only the three-API state above. Docker’s active health check calls `/health` periodically. NGINX here passively notices errors during real traffic. For an eligible failed GET it can try a second upstream. It can temporarily avoid a failed address for three seconds when alternatives exist. It does not poll `/health`. New addresses and removed addresses take time to propagate.

**Suggested milestones**

1. In terminal A rerun `python scripts/lab.py run hot 10`. In B prepare `python scripts/lab.py stop-one`. Execute it once, about ten seconds after A prints `MEASURE`. The helper selects an actual running API ID in this project, prints it, stops that container and checks for two responding IDs. Never target the host, proxy or database.
2. Let A finish. Record the stopped ID, availability of stock, failures and any transient responses. An aggregate for the whole run can include a hostname that stopped halfway through.
3. Restore three with `python scripts/lab.py up 3 off`. Confirm three IDs, then use `python scripts/lab.py up 1 off` and verify the single remaining responder. These are deliberate scale choices. An automatic policy would need a signal, bounds and time for changes to take effect.

### Checkpoint 3

- **Check** the live sequence with `python scripts/lab.py check 2` after the stop, `check 3` after restoration and `check 1` after scale-in, using the same command prefix.
- **Expected** is eventual convergence and stock 17 on the remaining path. Record errors even if they disappear.
- **Explain** why zero observed failures would still leave the host and the database as shared risks.
- **If stuck**, if B ran too late, restore three before repeating. Do not label a missed stop as a successful failure test.

## Part 4 — Partially independent task (required)

**Challenge** — Choose an additional fair test in about 8 minutes.

**Your task**

Use two APIs at the original load, or compare one and three at five users. Explain why you chose that variation. Use the `up`, `check` and `run` controls from earlier, keeping hot IDs and the cache off. Make a prediction. Record the new data and compare like with like. Draw the host boundary and identify one shared dependency.

**Acceptance criteria**

- [ ] I recorded the responding IDs and the conditions for each comparable run.
- [ ] I checked the error rate and p95 alongside RPS and addressed any missing samples.
- [ ] I can defend one choice and explain the cost of extra processes or the limit of my failure test.

**Verify your solution** using `check` with the intended count. Compare the names against measured replies and reconcile any discrepancy before drawing a conclusion. Return to one healthy API with cache off.

## Finish and reflect

Allow 3 minutes to save the record and decide whether the optional messaging exercise is relevant.

### Core completion checklist

- [ ] I verified the guided baseline and the three-replica run.
- [ ] I traced one stopped instance through recovery and scale-in.
- [ ] I explained an additional comparison and the remaining shared risk.

**Keep as evidence** the conditions, summary rows, host boundary and timeline. **Save your work** by downloading `evidence/results.md` from the editor.

**Reflection (2–3 sentences)** — What did adding replicas change for an individual request? Which failure could still affect every request?

## If you get stuck

Use service state and response evidence together.

### Progressive hints

<details><summary>Hint 1 — Recall the concept</summary>

A running container can still receive no requests. Which route identifies the responder?

</details>
<details><summary>Hint 2 — Narrow the investigation</summary>

Check that the proxy is still the target. Compare cache mode and ID count before comparing p95.

</details>
<details><summary>Hint 3 — More specific guidance</summary>

Run the short ID check again after DNS refresh. Separate observations made before, during and after a stop.

</details>

### Troubleshooting and recovery

| Problem or symptom | What to check | Safe next step |
|---|---|---|
| Only one ID | API count in `docker compose ps` | Wait a few seconds. Check the upstream name and proxy logs. |
| Stop refused | Exactly three running APIs required | Restore three first and record a new attempt. |
| HTTP 502 or 503 | Proxy or DB readiness | Check logs, wait for a healthy sample and label the interruption. |

**Restart or retry** with `python scripts/lab.py up 1 off`. When finished save your work and run `python scripts/lab.py down` to remove just this lab’s temporary containers and data.

**Minimum catch-up route** — Check one and three IDs if possible, then use the [synthetic timeline](evidence/fallback.md) for the failure and additional comparison. Mark each source.

**Accessibility or environment alternative** — Use `python scripts/replay.py replicas` or the same text table. Mark who still answers after losing one API and after losing the host. Keep the interpretation separate from live tests.

## Optional extension

Measure one and three replicas with the cache on, keeping everything else fixed. Combine these rows with the two cache-off rows and explain which comparison isolates each change.

## What comes next?

In [optional Exercise 3](exercise-3.md), change the number of background workers without changing the API count.

---

> **AI use:** Follow the module's current GenAI guidance and the lab's
> [Copilot instructions](.github/copilot-instructions.md). An exercise template
> does not grant permission to have AI complete student implementation work.
> Do not share credentials, tokens or personal data with AI tools.
