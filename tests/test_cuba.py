"""Oracle hashes come from the saved study arrays, never from the implementation."""

import hashlib
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugins/monkey-paw/skills/monkey-paw/engine"))
import core
import worlds


class Regression(unittest.TestCase):
    def test_cuba(self):
        data = json.loads((HERE / "cuba.json").read_text())
        self.assertEqual(set(data), {"original", "fresh", "matched"})
        for label, d in data.items():
            with self.subTest(label=label):
                _, hits, audit = worlds.calculate(d["rows"], d["edges"], d["book"])
                self.assertEqual((len(hits), audit["n"]), (76, 100000))
                self.assertEqual(
                    {
                        i: hashlib.sha256(v.astype("<i2").tobytes()).hexdigest()
                        for i, v in hits.items()
                    },
                    d["expected"],
                )
                self.assertEqual(audit["edges"], d["stats"])
                panels = [
                    {
                        s: {t: dict(ratio=v["ratios"][n]) for t, v in r.items()}
                        for s, r in d["updates"].items()
                    }
                    for n in (0, 1)
                ]
                got = core.reconcile_signals(d["prior"], panels)
                for s, r in d["updates"].items():
                    for t, x in r.items():
                        for key in ("yes", "no"):
                            self.assertAlmostEqual(x[key], got[s][t][key], places=13)
                for k, expected in d["conditional"].items():
                    _, actual = core.pool_paths(
                        [[p / 100 for p in m["month"]] for m in d["paths"]],
                        [[p / 100 for p in m["tests"][k]] for m in d["paths"]],
                    )
                    for a, b in zip(actual, expected):
                        self.assertAlmostEqual(100 * a, b, places=11)
