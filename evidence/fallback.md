# Evidence route when Docker is unavailable

**All figures, identifiers and events here are synthetic.** They describe a fictional test. Label your [record](results.md) “synthetic interpretation”. You can practise reasoning with these observations. They cannot verify your machine, containers or completed live experiments.

For each comparison, cover the later row, write a prediction, uncover the row and explain any difference. Use these data with the corresponding exercise. Work individually if you have no partner. To revisit a live check later, return to that exercise’s initial checkpoint.

## 1. Stock reads

Five or ten users read cycling IDs. Hot uses 1–5, medium 1–40 and wide 1–100. Each user waits 80 ms after the reply. Spawn the whole group over about one second. Clear the lab’s item keys before each cached pair of phases, warm up for 10 seconds, then use a separate 30-second sample. The one-host API returns Kit 007 with stock 17 for item 7 in every mode. The fictional read targets are at least 100 requests/s, p95 at most 300 ms and errors below 1%, together.

| Run | Users | Mix | Cache | Requests | Failures | p50 ms | p95 ms | RPS | DB reads | Hits | Misses |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 10 | hot | off | 3000 | 0 | 18 | 45 | 100 | 3000 | 0 | 0 |
| B | 10 | hot | on | 3450 | 0 | 6 | 18 | 115 | 0 | 3450 | 0 |
| C | 10 | medium | off | 2970 | 0 | 19 | 47 | 99 | 2970 | 0 | 0 |
| D | 10 | medium | on | 3420 | 0 | 7 | 19 | 114 | 0 | 3420 | 0 |
| E | 10 | wide | off | 2940 | 0 | 20 | 50 | 98 | 2940 | 0 | 0 |
| F | 10 | wide | on | 3390 | 0 | 8 | 20 | 113 | 0 | 3390 | 0 |

The warm-up for B began with five misses. During F’s warm-up, 100 distinct items entered Redis. Its 120-second expiry starts on insertion. Choose a second distribution and explain what a warm measurement can hide. Calculate hits divided by hits plus misses where defined.

## 2. Traffic through NGINX

The same host runs the generator, proxy, APIs, Redis and PostgreSQL. Cache stays off. Each successful read reaches the database. All runs use hot IDs, with the same times and waits as above. Choose either two replicas at ten users or the pair at five users for your own comparison.

| Users | API state | IDs seen | Requests | Failures | p50 / p95 ms | RPS |
|---:|---|---|---:|---:|---|---:|
| 10 | one | a | 3000 | 0 | 18 / 45 | 100 |
| 10 | three | a, b, c | 3150 | 0 | 14 / 41 | 105 |
| 10 | c stopped at 10 s | a, b, c then a, b | 3060 | 3 | 16 / 60 | 102 |
| 10 | two | a, b | 3120 | 0 | 15 / 43 | 104 |
| 5 | one | a | 1500 | 0 | 18 / 42 | 50 |
| 5 | three | a, b, c | 1530 | 0 | 17 / 39 | 51 |

After restoration twelve probes reached a, b and c. After scale-in twelve reached only a. Both health checks returned ready. Draw a boundary around this host. Cross out c, then the host. Which requests could succeed in each case? Explain the difference between stopping a process and testing an entire host outage.

## 3. Optional reports and events

Treat submission as instantaneous and ignore startup overhead in this simplified model. One worker takes two seconds per report and reserves one at a time. At 0 s, 12 reports each receive HTTP 202 with a unique ID. At 4 s, jobs 01 and 02 have completed, one job is unacknowledged and nine are ready. Two more workers start then. At 8 s, eight jobs in total have completed, three are unacknowledged and one is ready. At 12 s, every job has completed. In a separate event test, the audit log and the notification log each record stock event S7 once.

Choose a burst of six or eighteen and one or two workers. Predict the state at four seconds. Model it with one paper slip per job, moving one slip per free worker every two seconds. Compare your count with the replay command below. Why do you need two queues for S7?

## Check your reasoning

Check each eligible row against all three targets. For valid reads, compare database work per successful item. For reports, ready + unacknowledged + complete should match accepted jobs in this no-loss model. If a conclusion claims the same result on every host, rewrite it with the conditions and one further test.

Use the optional offline commands below from the repository root. The first two step through the same synthetic comparisons. The last models a new burst with six jobs and two workers. Change those last two numbers within the permitted choices.

```bash
python scripts/replay.py cache
python scripts/replay.py replicas
python scripts/replay.py reports 6 2
```
