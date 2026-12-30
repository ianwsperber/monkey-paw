import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import compare_studies as cs


class Review:
    """Record what the two anonymous reviewers see."""

    def __init__(self):
        self.log = {}
        self.payloads = []

    def blind(self, rows, salt):
        return {f"x{i}": k for i, k in enumerate(rows)}

    def wave(self, jobs):
        result = []
        for name, seat, task, payload, check in jobs:
            self.payloads.append(payload)
            r = dict(pairs={i: list(payload["candidates"]) for i in payload["queries"]})
            check(r)
            result.append(r)
        return result


class Comparison(unittest.TestCase):
    def test_time_and_blinding(self):
        def row(q, day, price):
            return dict(
                kind="by",
                start="1",
                end=str(day),
                question=q,
                scenario_pct=str(price),
                comparison_pct="25",
                change_pp=str(price - 25),
                usable="True",
            )

        a = {
            "left": row("A?", 2, 34),
            "other": row("B?", 2, 95),
            "late": row("C?", 3, 66),
        }
        b = {
            "right": row("A?", 2, 31),
            "different": row("B in other words?", 2, 97),
            "early": row("C?", 1, 10),
        }
        team = Review()
        aligned = cs.match(team, a, b)
        self.assertEqual(aligned["exact"], {"left": "right"})
        self.assertEqual(aligned["compared_pairs"], 1)
        self.assertEqual(len(team.payloads), 2)
        self.assertNotIn("95", str(team.payloads))
        self.assertNotIn("other'", str(team.payloads))
        self.assertEqual(cs.accept(aligned), {"left": "right", "other": "different"})
        self.assertEqual(cs.report(a, b, aligned)["median_abs_gap_pp"], 2.5)

    def test_reject_disagreement_and_many_to_one(self):
        v = {"x": [["a"], ["a"]], "y": [["b"], []], "z": [["c"], ["a"]]}
        self.assertEqual(cs.accept(dict(exact={}, votes=v)), {})
