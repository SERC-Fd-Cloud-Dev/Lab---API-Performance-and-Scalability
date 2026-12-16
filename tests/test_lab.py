"""Offline checks, using only the standard library and local exercise files."""
import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.inventory import CacheUnavailable, lookup, TTL
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import commands as lab
from lab import parse


class Memory:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def put(self, key, value, ttl):
        self.data[key] = value
        self.ttl = ttl


class LabChecks(unittest.TestCase):
    def test_cache(self):
        cache = Memory()
        reads = []
        def read(i):
            reads.append(i)
            return {"id": i, "name": f"Kit {i:03}", "stock": 10 + i % 17}
        for item in range(1, 101):
            plain, a = lookup(item, read)
            first, b = lookup(item, read, cache)
            second, c = lookup(item, read, cache)
            self.assertEqual((a, b, c), ("off", "miss", "hit"))
            self.assertEqual(first, plain)
            self.assertEqual(second, plain)
        self.assertEqual(len(reads), 200)
        self.assertEqual(cache.ttl, TTL)
        self.assertGreater(TTL, 40)

    def test_unavailable(self):
        cache = Memory()
        with patch.object(cache, "get", side_effect=CacheUnavailable):
            self.assertEqual(lookup(7, lambda i: i, cache), (7, "fallback"))
        with patch.object(cache, "put", side_effect=CacheUnavailable):
            self.assertEqual(lookup(7, lambda i: i, cache), (7, "fill-error"))
        self.assertEqual(lookup(101, lambda i: None, cache), (None, "miss"))
        self.assertFalse(cache.data)

    def test_rejects_unbounded_inputs(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for command in ["up 5 off", "burst 999", "run hot 80", "run https://example.org 5"]:
                with self.assertRaises(SystemExit):
                    parse(command.split())

    def test_workload_contract(self):
        with patch.object(lab, "smoke", return_value="on"), patch.object(lab, "dc") as dc:
            lab.measure("wide", 10, True)
            reset, warm, run = [call.args for call in dc.call_args_list]
        self.assertIn("DEL", reset)
        self.assertEqual(sum(s.startswith("kit13:item:") for s in reset), 100)
        for command, duration in ((warm, "10s"), (run, "30s")):
            self.assertIn("http://proxy:8000", command)
            self.assertIn("MIX=wide", command)
            self.assertIn(duration, command)
        self.assertIn("--headless", warm)
        self.assertIn("--autoquit", run)

    def test_safe_drain(self):
        for queues in ({}, {"reports": (0, 1, 1)}, {"reports": (2, 0, 1)}):
            with patch.object(lab, "queue_counts", return_value=queues):
                with self.assertRaises(RuntimeError):
                    lab.ensure_empty()

    def test_three_required_for_stop(self):
        with patch.dict(lab.ENV), patch.object(lab, "dc", return_value="one\ntwo\n"), patch.object(lab.shutil, "which", return_value=True), patch.object(lab, "keyfile", return_value=Path(__file__)):
            with self.assertRaisesRegex(RuntimeError, "three replicas"):
                lab.dispatch(parse(["stop-one"]))


if __name__ == "__main__":
    unittest.main()
