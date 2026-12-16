# Exercise 1 — Measure stock lookups with and without Redis

At handover, staff repeatedly check a few popular kits. Decide whether sharing a cached copy changes the work the database does and the delay staff experience.

**Estimated time:** 10 minutes for shared setup, then 30 minutes including review.  
**Work:** Individual. Compare predictions with a partner if available.  
**Prerequisites:** Read a Python function and recognise an HTTP GET.  
**Starting point:** Your populated course copy on `main`, with `compose.yaml`, `locustfile.py` and `scripts/lab.py` at the locations shown in the [code tour](app/README.md).  
**What you will produce:** Four comparable rows and a short judgement in [your record](evidence/results.md).

[Back to the lab overview](README.md)

## Learning outcomes

1. Interpret a load run using percentiles, throughput and failures.
2. Trace a cache hit and a miss through the starter code.
3. Choose and test another request mix, keeping the comparison fair.

## Before you start

Read the first five steps of the [starter code tour](app/README.md). Find the early return in `lookup`. Only edit your record. You will change the running configuration using the supplied helper.

### Key idea

A local cache lives inside one process. Redis is a separate store that all API copies can use. In **cache-aside**, the API asks Redis first. A **hit** returns the copy. On a **miss**, the API reads PostgreSQL and fills Redis. A cold cache starts empty. A warm cache already holds popular items.

```mermaid
flowchart TD
    C["Locust via NGINX"] --> A["FastAPI"]
    A -->|"1. Look up the key"| R["Redis"]
    R -->|"2a. Hit returns item"| A
    A -->|"2b. Miss or cache off"| D["PostgreSQL"]
    D -->|"3. Stock total"| A
    A -->|"4. Fill after miss"| R
    A -->|"Same item JSON"| C
```

[Open the diagram separately — cache lookup and database fallback](assets/cache.svg)

With caching off the API goes directly to PostgreSQL. A cached item expires after 120 seconds, its time to live (TTL). A write could make a cached value stale before expiry. Removing it on change is called invalidation. This lab only reads stock, so the item should remain identical. If Redis fails, fallback can put extra traffic on the database.

### Check your starting environment

1. Open your own Codespace or local clone as described in the [overview](README.md). At its root check that `app/main.py` and `compose.yaml` exist. Use one copy per machine. Use the existing terminal and Python 3.14. No second virtual environment is needed.
2. Compose starts related containers as **services** on a private network. Service names such as `proxy` work inside that network. The host reaches only the published ports. The helper’s `preflight` checks Compose configuration and contact with the Docker engine. The offline tests check the logic before you start containers.

```bash
python --version
python scripts/lab.py preflight
python -m unittest discover -s tests
```

3. `up 1 off` builds the API on first use, starts the database, Redis, one API and NGINX, and selects uncached reads. It checks the seed and response. `ps` lists service state. In Codespaces confirm port 8000 is **Private** in Ports. Leave 8089 closed unless you use the optional live view. Never send this workload to a public URL.

```bash
python scripts/lab.py up 1 off
docker compose ps
```

**Initial checkpoint**

- **Run or inspect** `python scripts/lab.py check 1`. The helper samples `/instance` twelve times, checks `/health` and retrieves `/equipment/7`.
- **Expected result** is one ID, ready true, cache off and item 7 named Kit 007 with stock 17.
- **Why this matters** is that a fast wrong response would invalidate the comparison.
- **If it differs**, check `docker compose logs --tail 20 api db proxy`. If startup exceeds the setup slot, use the [synthetic route](evidence/fallback.md) now.

> **Environment help** is available in [Using your Cloud Development Codespace](README-codespace.md). This lab supplies its own databases.

## Part 1 — Guided walkthrough

**Goal** — Establish a baseline in about 7 minutes.

1. **Understand.** Open [locustfile.py](locustfile.py). A Locust `HttpUser` acts like a client. `@task` marks the action it repeats. `self.client.get` sends one read, and `wait_time = constant(0.08)` pauses for 80 ms after each response. Each user waits for its answer, so ten users need not produce ten requests per second. The hot mix cycles through IDs 1–5. The fixed target is `http://proxy:8000` inside Compose.
2. **Predict.** Write what should happen to DB reads if two people request the same uncached item.
3. **Do.** Run the command below. The helper sets ten users, a spawn rate of ten users per second and a ten-second warm-up. It then starts a fresh Locust process for 30 seconds at the same settings. The brief ramp occurs in both phases. Each process stops automatically. Allow time for the first image download.

```bash
python scripts/lab.py run hot 10
```

4. **Observe.** Find `MEASURE` and the second `LAB_RESULT`. Copy it into row A. p50 is the median, p95 is roughly the time at or below which 95% of requests finished, and RPS is the achieved requests per second. Read failure count alongside percentiles. An error response can be fast. Error % is 100 × failures / requests. Locust groups timings into buckets, so treat percentiles as estimates.

### Checkpoint 1

- **Check** the result has requests and matches the hot mix. `paths.off` counts validated uncached replies. `db_reads` counts database reads inferred from successful item headers across all serving replicas. It excludes health checks, failed attempts and proxy retries.
- **Expected** is one DB read per valid off-mode reply. `null` for hit percentage means no cache lookup to divide by.
- **Explain** whether p95 ≤300 ms, error rate <1% and at least 100 requests/s all held at once. These are fictional service targets. Your machine may miss them.
- **If stuck**, compare the two phase labels. Discard a run that never printed its measured summary.

## Part 2 — Guided application

**Goal** — Change only the cache setting in about 6 minutes.

1. Choose which measure should move most and record why. In [inventory.py](app/inventory.py) find the `TTL` and the key built from the ID. Predict the first read of a new key.
2. Switch to one API with cache on. The sample read of item 7 must still return stock 17. Run the same workload. The helper clears only the 100 lab item keys before warm-up and leaves them in place for measurement.

```bash
python scripts/lab.py up 1 on
python scripts/lab.py run hot 10
```

3. Record row B. Compare `paths.miss` in warm-up with `paths.hit` in measurement. Missing counters mean zero. `fallback` means a cache read failed and `fill-error` means storage failed after a miss. Treat either as a reason to investigate.

### Checkpoint 2

- **Check** the users, mix, duration and replica count against A. Confirm a non-zero number of measured replies.
- **Expected** is the same item data in both modes. For completed cache lookups, hit % = 100 × hits / (hits + misses + failed fills).
- **Explain** how a warm hit could reduce DB work without reducing p95.
- **If stuck**, run `python scripts/lab.py check 1` twice. Look for `on` and inspect `docker compose logs --tail 15 cache` if each lookup falls back.

## Part 3 — Supported practice

**Goal** — Compare the evidence in about 6 minutes.

**Requirements**

Use rows A and B to calculate DB reads per 100 valid replies. Divide reads by requests minus failures, then multiply by 100. Skip a zero denominator. Compare the result with p95 and errors. Explain why raw read totals alone could mislead if achieved RPS differs.

**Suggested milestones** — Check item identity, compare the two rates, then name one other constraint on the same host.

### Checkpoint 3

- **Check** that both rows come from `MEASURE`. Keep a surprising result.
- **Expected** is an explanation of database work and user delay using separate observations.
- **Explain** why a short comparison cannot prove a calendar month of availability.
- **If stuck**, use the first two hints below.

## Part 4 — Partially independent task (required)

**Challenge** — Does the conclusion travel to a broader set of items? Allow about 8 minutes.

**Your task**

Choose `medium` (IDs 1–40) or `wide` (1–100). Justify your choice, then predict what happens after warm-up. Use the same `up` and `run` controls for one new off/on pair, changing only the distribution from the earlier comparison. Keep ten users and one API. Record C and D, including failures. If your machine needed five users, use five for every comparable row and say so.

**Acceptance criteria**

- [ ] I can name the one change within each pair and the one change between pairs.
- [ ] I checked item 7, recorded both timing and work, and flagged invalid runs.
- [ ] I explained any difference or similarity using actual counts and one limitation.

**Verify your solution** by matching the mix labels and comparing both measured summaries against the three targets. Inspect the warm-up too. If the results are close, check whether most keys already fitted in the cache.

## Finish and reflect

Allow 3 minutes. Keep the service running for Exercise 2 or follow the cleanup instructions below.

### Core completion checklist

- [ ] I can explain the baseline, the guided switch and the normalised comparison.
- [ ] My second distribution has a prediction and a checked pair of results.
- [ ] I can separate an observed result from a proposed cause.

**Keep as evidence** your four rows and stock check. **Save your work** in `evidence/results.md` and download a personal copy from the editor.

**Reflection (2–3 sentences)** — What did caching change? Which result best supports your answer and what would you test next?

## If you get stuck

Start with the smallest check that distinguishes a setup issue from an unexpected result.

### Progressive hints

<details><summary>Hint 1 — Recall the concept</summary>

Trace a repeated key in `lookup`. Where can the function return before it calls SQL?

</details>
<details><summary>Hint 2 — Narrow the investigation</summary>

Compare validated replies and DB reads within the same measurement window.

</details>
<details><summary>Hint 3 — More specific guidance</summary>

Compare warm-up requests with the number of distinct keys and the expiry interval. Decide which effect this test can show.

</details>

### Troubleshooting and recovery

| Problem or symptom | What to check | Safe next step |
|---|---|---|
| Cannot reach the daemon | `docker info` | Start your local engine if available or use the synthetic evidence. |
| Port already in use | Check Ports and `docker compose ps` | Use only one lab copy. Leave unrelated services alone. |
| No result or repeated errors | Check the health response and API logs | Retry with five users in both modes. Keep failed runs labelled. |

**Restart or retry** with `python scripts/lab.py up 1 off`. Stop a run with Ctrl+C if needed and check `docker compose ps -a`. When finished, `python scripts/lab.py down` discards this lab’s temporary service data. Save results first.

**Minimum catch-up route** — Complete one matched pair and the stock check, then use [the synthetic rows](evidence/fallback.md) for a second mix if time is tight. Label the evidence source.

**Accessibility or environment alternative** — The terminal summary contains the measures without charts. If Docker is missing, use the synthetic table or `python scripts/replay.py cache` and perform the same calculations.

## Optional extension

Repeat one controlled pair at five users. Compare achieved RPS with the ten-user pair and explain whether a capacity claim is justified.

## What comes next?

[Exercise 2](exercise-2.md) keeps the entry address fixed and changes the number of APIs behind it.

---

> **AI use:** Follow the module's current GenAI guidance and the lab's
> [Copilot instructions](.github/copilot-instructions.md). An exercise template
> does not grant permission to have AI complete student implementation work.
> Do not share credentials, tokens or personal data with AI tools.
