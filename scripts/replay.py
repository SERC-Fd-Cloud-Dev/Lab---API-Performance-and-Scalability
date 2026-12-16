"""Offline teaching evidence. No containers, network requests or measured performance."""
import argparse
from pathlib import Path


def state(jobs, workers, elapsed):
    done = min(jobs, workers * (elapsed // 2))
    active = min(workers, jobs - done)
    return jobs - done - active, active, done


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    for name in ["cache", "replicas", "load"]:
        cmd.add_parser(name)
    reports = cmd.add_parser("reports")
    reports.add_argument("jobs", type=int, choices=[1, 6, 12, 18])
    reports.add_argument("workers", type=int, choices=[1, 2, 3])
    args = parser.parse_args()
    print("SYNTHETIC EXAMPLE ONLY. No live test.")
    if args.action == "reports":
        print(f"HTTP 202 for {args.jobs} jobs. First job ID 01.")
        print("second  ready  unacked  completed")
        for t in range(0, 2 * args.jobs + 1, 2):
            r, u, d = state(args.jobs, args.workers, t)
            print(f"{t:6} {r:6} {u:8} {d:10}")
            if d == args.jobs:
                break
        print("Separate stock event S7. audit received S7. notify received S7.")
        return
    if args.action == "load":
        print("Users   RPS   p95 ms  Error %   API CPU %  DB CPU %")
        print("   10    35       80      0          15        10")
        print("   25    82      120      0          30        30")
        return
    data = (Path(__file__).resolve().parents[1] / "evidence" / "fallback.md").read_text()
    part = data.split("\n## ")[1 if args.action == "cache" else 2]
    print(part)


if __name__ == "__main__":
    main()
