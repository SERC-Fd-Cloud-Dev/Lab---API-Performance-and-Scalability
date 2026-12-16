# Lab - API Performance and Scalability

Staff look up equipment and request stock reports. Can the same service keep up at a busy handover? Test one change at a time on your own machine, then defend a choice using the results.

Start with the [starter code tour](app/README.md). You will run a supplied service and change experimental conditions. Keep the code intact and write your own predictions and explanations in [your record](evidence/results.md).

**Time**: 10 minutes for setup, 30 minutes for Exercise 1 and 35 minutes for Exercise 2. Exercise 3 is optional (30–40 minutes).  
**Prerequisites**: Read a Python function, recognise an HTTP response and recall what a container does. Each exercise introduces its own tools.

[skip to exercises](#exercises)

---

### Learning Objectives
- Compare the achieved request rate, latency and failures with a service objective.
- Test a shared cache and changes to API replica count under controlled conditions.
- Explain which failures the design can tolerate and where it can still fail.
- Optionally, distinguish a queue of jobs from an event delivered to two subscribers.

---

## Getting Started

<details>
<summary>Option if starting from the template repo</summary>

Use the populated lab supplied by your tutor. If it offers **Use this template**, make your own private copy from that lab and open the copy. If you already have a course repository with the exercise files, use it directly. A generic template alone lacks the application.

</details>

### Option 1: GitHub Codespace (Recommended)
1. Open your lab repository on GitHub.
2. Click Code → Codespaces → Create codespace on main.
3. Wait for the environment to start.
4. Verify you are at the repository root.
5. Follow the exercise instructions in this README.

### Option 2: Local Setup (Clone)
<details>
<summary>Before starting, ensure you have the required tools installed.</summary>

- Runtime(s): Python 3.14 and a running Docker Engine with current Compose v2.
- Database(s): Compose supplies disposable PostgreSQL and Redis containers.
- Other tools: Git, VS Code and a terminal. On Windows use the Python launcher if needed.
- Environment variables: the supplied helper generates a local random credential outside the repository. No cloud account keys or extra local services are needed.

</details>

1. Clone your student repository.
2. Confirm you are at the repository root.
3. Open the folder in VS Code.
4. Follow the exercise instructions in this README.

---

## Exercises

1. [Exercise 1](exercise-1.md) — Compare stock lookups with and without Redis.
2. [Exercise 2](exercise-2.md) — Change replica count and investigate a failed API.
3. [Exercise 3](exercise-3.md) — Explore report workers and stock events (optional).

---

## General Tips

- Use one copy of this project at a time. Work only against the supplied local target. Keep forwarded ports private. Do not expose the service or load-test other systems.
- In a Codespace use its Python terminal directly. Compose runs the dependencies. Leave Services Manager databases stopped. Check [Codespace help](README-codespace.md) if needed.
- The [evidence route](evidence/fallback.md) has labelled synthetic results and a local replay if Docker or a private port is unavailable. Record which route you used.
- At the end, let work finish, save your evidence and run `python scripts/lab.py down`. This removes this lab’s containers and temporary stock, cache and broker data. Your files stay in place. Stop the Codespace when finished.

## Submitting Your Work

Keep your own [experiment record](evidence/results.md) for discussion. Save a copy to your device or private course repository. Be ready to explain one choice, one result and one limitation. There is no homework or separate submission for this lab.

---

> **AI use notice**: Follow the module guidance and the [lab rules](.github/copilot-instructions.md). Make your own predictions and judgements. Keep login details and personal data private.

Spot any issues? Please [submit an issue](https://github.com/SERC-Fd-Cloud-Dev/Lab---API-Performance-and-Scalability/issues) or [pull request](https://github.com/SERC-Fd-Cloud-Dev/Lab---API-Performance-and-Scalability/pulls).
