# My experiment record

Keep one copy per person. Mark each row **live** or **synthetic**. Use a dash for missing data. Type observations in your own words. Never paste login details or personal data.

**Environment** (Codespace or local, available CPU and memory, other work running)  
**Run conditions** (date, image versions if changed, warm-up, measurement, waits, spawn rate)  
**Prediction before each comparison** (direction, reason, what would change my mind)

## Exercise 1

Each load run uses the same delay and one read per task. Record the second LAB_RESULT only. Write a new row for each repeat and mark any errors or invalid comparison. Validated reads count items with the expected JSON. A cache hit percentage applies only to successful cache lookups.

| Run / source | Users / mix | API count / cache | Requests / failures | p50 / p95 ms | RPS / error % | DB reads / hits / misses / hit % | Fallbacks or anomalies |
|---|---|---|---|---|---|---|---|
| A | | | | | | | |
| B | | | | | | | |
| C | | | | | | | |
| D | | | | | | | |

- Which two rows isolate caching? Which item did you verify and what was its stock?
- Which of the three targets did each run meet? What is the highest qualifying load you tried, if any?
- Calculate DB reads per 100 successful items. Did hit rate, response time and errors support the same judgement?
- My distribution choice, result, limitation and next test (2–3 sentences)

## Exercise 2

**Prediction and fixed controls**  
**Instance IDs before the stop, stopped ID and IDs after recovery**

| Run / source | Users / mix / cache | Replicas / responding IDs | p50 / p95 ms | RPS / failures / error % | DB reads / hit % | Service response or transition |
|---|---|---|---|---|---|---|
| One | | | | | | |
| Three | | | | | | |
| During stop | | | | | | |
| My variation | | | | | | |
| Back to one | | | | | | |

- What remained reachable during the stop? Which transient failure might a retry hide?
- Sketch the host boundary. Which shared point could still interrupt all lookups?
- My test choice, result and performance versus reliability trade-off (2–3 sentences)

## Exercise 3 (optional)

**Prediction, burst and worker count**

| Source / elapsed s | Submitted / HTTP 202 IDs | Workers | Ready / unacked | Completed IDs / acknowledgements per second |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |

- Match one accepted job to a completion. Record the stock event ID separately against each subscriber.
- What would a duplicate mean? How would you recognise it?
- My chosen comparison, evidence and explanation of the queue bindings (2–3 sentences)

## Exit check

Make one claim. Give one measured value and its conditions, or name a synthetic row. State one limitation and the next measurement you need.
