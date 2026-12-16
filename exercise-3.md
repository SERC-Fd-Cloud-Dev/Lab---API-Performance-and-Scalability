# Exercise 3 — Investigate report queues and stock events

**Optional extension.** Staff can request a report and carry on checking stock. Find out when a report actually finishes and how two different subscribers can both receive one stock event.

**Estimated time:** 30–40 minutes including review.  
**Work:** Individual or paired observation with your own evidence.  
**Prerequisites:** Recognise an HTTP response and a container.  
**Starting point:** Populated `main` copy with `app/broker.py`, `worker/consume.py` and the optional messaging profile in `compose.yaml`.  
**What you will produce:** A job timeline and an explanation of delivery to two queues in [your record](evidence/results.md).

[Back to the lab overview](README.md)

## Learning outcomes

1. Relate an acceptance response to a later worker completion.
2. Compare competing consumers with separate subscribers.
3. Predict and investigate a bounded change to backlog.

## Before you start

Read the messaging row in the [starter code tour](app/README.md). You will choose a burst or worker count. Leave the application and broker configuration unchanged.

### Key idea

A **producer** sends a message to a RabbitMQ **exchange**. A **binding** tells that exchange which queue should receive a message. A **consumer** takes work from its queue. In [broker.py](app/broker.py), the direct exchange `jobs` matches the routing key `report`. The queue holds work while a worker is busy. This levels a short burst, but a sustained arrival rate above the completion rate still grows the backlog.

```mermaid
flowchart LR
    A["FastAPI"] -->|"report"| X["jobs exchange"]
    X --> Q["reports queue"]
    Q -->|"one delivery"| W["Worker 1"]
    Q -->|"another delivery"| V["Worker 2"]
```

[Open the diagram separately — report workers sharing one queue](assets/jobs.svg)

Workers compete for jobs from the same queue. One delivery goes to one worker. A publisher confirmation lets the API return HTTP 202 with a job ID. That says the broker accepted the job. In [consume.py](worker/consume.py), `prefetch_count=1` lets each worker reserve one outstanding delivery. It simulates two seconds of report work, logs completion, then calls `basic_ack`. Ready jobs wait in the queue. Unacknowledged jobs have gone to consumers that have yet to acknowledge them.

### Check your starting environment

1. Open a terminal at the root of your own Codespace or local clone. Use Python 3.14 and Docker Compose v2. Keep ports 8000 and 15672 private. The latter is RabbitMQ’s management page. Never forward the broker protocol port.
2. `up 1 off` starts the stock service. `mq 1` starts a separate Compose profile with one broker, a report worker, an audit consumer and a notification consumer. Profiles let you leave unused services stopped. `queues` reads the local broker counts.

```bash
python scripts/lab.py preflight
python scripts/lab.py up 1 off
python scripts/lab.py mq 1
python scripts/lab.py queues
```

3. In the Codespace Ports view, privately forward 15672 or on local Docker visit `http://127.0.0.1:15672`. In a private terminal `python scripts/lab.py login` displays the local credentials. Keep them off shared screens and out of evidence. Open the reports queue in the management page. Compare the ready and unacknowledged counts and the delivery and acknowledgement rates. The terminal offers a text alternative.

**Initial checkpoint**

- **Run or inspect** `python scripts/lab.py queues` and `docker compose ps`.
- **Expected result** is three queues named reports, audit and notify, each with one consumer. Check the starting backlog is empty.
- **Why this matters** is that old work would contaminate a new burst.
- **If it differs**, inspect `docker compose logs --tail 20 broker worker`. Wait for registration or switch to the [synthetic route](evidence/fallback.md).

> **Environment help** is available in [Using your Cloud Development Codespace](README-codespace.md). All messages stay in this lab.

## Part 1 — Guided walkthrough

**Goal** — Trace one job in about 5 minutes after setup.

1. **Understand.** The helper sends one `POST /reports`. A 503 means the API lacks confirmation. Check the logs before resubmitting because a lost confirmation can leave the outcome uncertain.
2. **Predict.** Which will you see first, acceptance or the worker completion?
3. **Do.** Send one job. Wait at least two seconds, then inspect the recent worker log. `--tail 10` limits the output to recent lines and `--timestamps` adds times.

```bash
python scripts/lab.py burst 1
docker compose logs --timestamps --tail 10 worker
python scripts/lab.py queues
```

4. **Observe.** Copy the job ID into your timeline and match it with the completion. The management UI samples over time and may miss one short job.

### Checkpoint 1

- **Check** that the same ID appears after HTTP 202 and in the worker log.
- **Expected** is a completion followed by a drained queue. A log alone cannot establish that the broker received an acknowledgement.
- **Explain** why the API response time cannot measure time to completion.
- **If stuck**, wait and repeat the log check before issuing any new jobs.

## Part 2 — Guided application

**Goal** — Compare drain rates over about 8 minutes.

1. Predict how many jobs one worker could finish in six seconds at two seconds per job. Decide whether you will record the rate graph or count timestamped log entries in equal windows.
2. Start a burst when the queue is empty. Watch ready and unacked immediately. Add workers while work remains. `mq 3` sets three workers in total. It leaves the API and subscriber counts alone.

```bash
python scripts/lab.py burst 18
python scripts/lab.py queues
python scripts/lab.py mq 3
python scripts/lab.py queues
docker compose logs --timestamps --tail 25 worker
```

3. Record when the new consumers actually appear. Count completions in equal periods with work available. If startup takes too long, drain, return to one and compare separate identical bursts with workers already running. Keep the changed method in your notes.

### Checkpoint 2

- **Check** the number of consumers alongside ready and unacked. Repeat `python scripts/lab.py queues` until both work counts reach zero.
- **Expected** is a finite backlog with completions tied to submitted IDs. A small or empty queue may give no useful rate comparison.
- **Explain** why a drop in ready alone cannot show that work finished.
- **If stuck**, look at the worker logs for actual registration and completion times. Avoid scaling in during work.

## Part 3 — Supported practice

**Goal** — Follow one stock event to two subscribers in about 6 minutes.

**Requirements**

A **fanout exchange** sends a copy to every bound queue without matching a routing key. The event is fictional and leaves the seed unchanged. Each subscriber can acknowledge its own copy. The separate routing below already exists in `topology`.

```mermaid
flowchart LR
    P["Stock producer"] --> F["stock fanout"]
    F --> A["audit queue"]
    F --> N["notify queue"]
    A --> X["Audit consumer"]
    N --> Y["Notification consumer"]
```

[Open the diagram separately — independent stock event queues](assets/events.svg)

**Suggested milestones** — Predict the log entries, publish once with `python scripts/lab.py event`, then inspect `docker compose logs --tail 10 audit notify`. Match the printed event ID to the two consumers. Compare their queue names with the report workers’ shared queue.

### Checkpoint 3

- **Check** both subscriber logs for the same stock event ID.
- **Expected** is an independent copy for each queue. Queue depths might already be zero.
- **Explain** what would change if both consumers instead shared the same queue. If a consumer failed after processing and before acknowledgement, RabbitMQ could redeliver. An idempotent handler uses the job ID to prevent duplicate effects. A dead-letter queue can isolate repeatedly failing messages under an appropriate policy. This lab has no such policy or deduplication store.
- **If stuck**, check broker bindings and both consumer counts before sending more events.

## Part 4 — Partially independent task (required)

**Challenge** — If you choose this exercise, finish with your own bounded experiment. Allow about 8 minutes.

**Your task**

Choose one, two or three workers and a burst of six, twelve or eighteen reports. Change one setting against a comparison run. Predict the backlog after a stated time, then collect a matched observation using the controls you have practised. Record actual start times, ready and unacked counts, and completions. Wait for drainage before reducing worker count.

**Acceptance criteria**

- [ ] I justified one changed variable and recorded how long the workers had actually been running.
- [ ] I distinguished accepted jobs from completed jobs and explained a difference from my prediction.
- [ ] I matched one stock event across two queues and identified a remaining single point of failure.

**Verify your solution** with the queues command and timestamped logs. Check whether accepted IDs have corresponding completions and investigate duplicates or missing IDs. Explain any sampling gap.

## Finish and reflect

Allow about 4 minutes for cleanup and reflection. Stop submitting, then wait for both work counts to reach zero. Scale back to one worker before cleanup if you want to confirm safe scale-in.

### Core completion checklist

- [ ] I matched a guided job ID and compared drain rates.
- [ ] I traced the same stock event through both subscriptions.
- [ ] I tested and explained my own burst or worker choice.

**Keep as evidence** the timeline, counts and a short subscriber comparison. **Save your work** by downloading `evidence/results.md` without credentials.

**Reflection (2–3 sentences)** — When would adding another worker help? What would happen if the single broker failed?

## If you get stuck

Inspect consumers and queue state before retrying a send.

### Progressive hints

<details><summary>Hint 1 — Recall the concept</summary>

Which component confirms acceptance, and which one acknowledges processing?

</details>
<details><summary>Hint 2 — Narrow the investigation</summary>

Compare matching IDs and the number of consumers. A delivery can still be in progress.

</details>
<details><summary>Hint 3 — More specific guidance</summary>

Mark two equal intervals with ready jobs throughout. Count distinct completions in each and check when the extra workers joined.

</details>

### Troubleshooting and recovery

| Problem or symptom | What to check | Safe next step |
|---|---|---|
| Jobs stay ready | Consumer count and worker logs | Wait for startup. Restore a missing worker with `mq 1` if none are running. |
| Management page unavailable | Private port and broker health | Use the terminal queues command and timestamped logs. |
| Scale-in or shutdown refused | Ready and unacked counts | Let workers finish. Inspect errors before any retry. |

**Restart or retry** by restoring the missing services with `python scripts/lab.py mq 1` once safe. When all queues are empty, `python scripts/lab.py down` removes this lab’s containers and temporary state, including queued data. Keep your record first.

**Minimum catch-up route** — Match one report and one shared event or use the equivalent synthetic example. Explain the backlog from your own variation.

**Accessibility or environment alternative** — Read [the synthetic case](evidence/fallback.md). Run `python scripts/replay.py reports 12 1` for the simplified one-worker model. Vary the last two numbers as described in Part 4. Record that the model assumes immediate startup and fixed work time.

## Optional extension

Using paper or the replay only, place a crash between processing and acknowledgement. Show where you would check a completed job ID before applying its effect a second time.

## What comes next?

Decide which measurement would show whether staff actually received reports in time. Keep it separate from the response time for accepting a job.

---

> **AI use:** Follow the module's current GenAI guidance and the lab's
> [Copilot instructions](.github/copilot-instructions.md). An exercise template
> does not grant permission to have AI complete student implementation work.
> Do not share credentials, tokens or personal data with AI tools.
