"""Choose a lab action. The commands module handles Docker and HTTP details."""
import argparse
import subprocess as sp
import sys

from commands import dispatch


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ["preflight", "stop-one", "queues", "login", "event", "down"]:
        sub.add_parser(name)
    for name in ["up", "check", "mq"]:
        p = sub.add_parser(name)
        p.add_argument("number", type=int, choices=[1, 2, 3])
        if name == "up":
            p.add_argument("mode", choices=["on", "off"])
    p = sub.add_parser("burst")
    p.add_argument("jobs", type=int, choices=[1, 6, 12, 18])
    p = sub.add_parser("run")
    p.add_argument("mix", choices=["hot", "medium", "wide"])
    p.add_argument("users", type=int, choices=[5, 10, 25])
    p.add_argument("--ui", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    try:
        dispatch(parse())
    except (RuntimeError, OSError, sp.SubprocessError, ValueError) as exc:
        sys.exit(f"Lab check stopped. {exc}")
