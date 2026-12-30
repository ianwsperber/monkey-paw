import json
import math
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SRC = Path(__file__).resolve().parents[1] / "benchmarks/surprise"
sys.path.insert(0, str(SRC))
import evaluate as ev


class Audit(unittest.TestCase):
    def test_sign_and_misses(self):
        self.assertTrue(ev.flag([{}, {}], 0, 1, 0.5)["strict_miss"])
        row = ev.flag([{"l0": 1}, {"l1": 1}], 1, 0, 0.5)
        self.assertFalse(row["strict_miss"])
        self.assertTrue(row["loose_miss"])
        self.assertEqual(row["bits"], 1)
        self.assertAlmostEqual(ev.score(0, 1)[1], math.log(1000))
        for invalid in [True, -1, 1.3, float("nan")]:
            with self.assertRaises(ValueError):
                ev.flag(None, 0, invalid, 1)

    def test_select_before_ruling(self):
        data = {
            "example": {
                i: dict(family=f, direct=p, closed=0.5, archive=q, outcome=y)
                for i, f, p, q, y in [
                    ("c", "one", 0.1, 0.9, 1),
                    ("b", "one", 0.8, 0, None),
                    ("d", "two", 1, 0.9, 0),
                    ("a", "three", 0.3, 0.4, 1),
                    ("x", "four", 0, 0, 0),
                ]
            }
        }
        rows = ev.assemble(data)["example"]
        chosen = ev.select(rows, "points")
        self.assertEqual([r["id"] for r in chosen], ["b", "a", "d"])
        v = ev.outcomes(chosen)
        self.assertEqual(
            (v["resolved"], v["direction_hits"], v["upward_yes"], v["downward_no"]),
            (2, 2, 1, 1),
        )
        self.assertAlmostEqual(v["informed_direction"], 0.25)
        self.assertEqual(ev.outcomes(chosen[:1])["hit_rate"], None)
        self.assertAlmostEqual(sum(w for _, w in ev.weighted(rows, True)), 1)

    def test_train_without_held_out_labels(self):
        def bank(y):
            return ev.assemble(
                {
                    c: {
                        "a": dict(direct=0, closed=0.1, archive=1, outcome=k),
                        "b": dict(direct=0, closed=0.1, archive=1, outcome=None),
                    }
                    for c, k in zip("abc", [y, 0, 1])
                }
            )

        for y in (0, 1):
            stats = ev.calibration(bank(y))
            self.assertEqual(stats["weights"]["a"], 0.5)
            lo, hi = stats["missing_delta_vs_informed"]["direct"][0]
            self.assertAlmostEqual(lo, (2 * y - 1) / 6 - 0.5)
            self.assertAlmostEqual(hi, lo + 1)

    def test_frozen(self):
        with TemporaryDirectory() as tmp:
            from contextlib import redirect_stdout
            import io

            with redirect_stdout(io.StringIO()):
                ev.run(Path(tmp))
            for p in (SRC / "results").iterdir():
                if p.suffix == ".json":
                    self.assertEqual(
                        json.loads(p.read_text()),
                        json.loads((Path(tmp) / p.name).read_text()),
                    )
                else:
                    self.assertEqual(p.read_text(), (Path(tmp) / p.name).read_text())
