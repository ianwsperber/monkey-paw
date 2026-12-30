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


class Diagnostics(unittest.TestCase):
    def test_retries_use_only_matching_packet_and_hide_internal_names(self):
        import json
        from tempfile import TemporaryDirectory

        from retry_diagnostics import diagnostic

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "invalid").mkdir()
            (root / "study.json").write_text(json.dumps(dict(id="sample")))
            (root / "initial-prices.json").write_text(json.dumps({"private-key": {}}))
            data = {
                "proposals": {"r0": ["requires", ["x1", "x0"]]},
                "clocks": {"x1": [0.1, [1]], "x0": [0.2, [2]]},
            }
            key = "initial-rules-a"
            p = root / "invalid" / (key + "-0.json")
            p.write_text(
                json.dumps(
                    dict(
                        request=dict(prompt="prompt\n" + json.dumps(data)),
                        error="Invalid quota private-key(1, 2, 0)",
                    )
                )
            )
            before = p.read_bytes()
            self.assertEqual(diagnostic(root, key, {}), "")
            msg = diagnostic(root, key, data)
            self.assertIn("r0", msg)
            self.assertIn("x0", msg)
            self.assertNotIn("private-key", msg)
            self.assertLessEqual(len(msg), 400)
            self.assertEqual(before, p.read_bytes())

    def test_diagnostic_accounts_for_earliest_dates(self):
        import json
        from tempfile import TemporaryDirectory

        from retry_diagnostics import diagnostic

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "invalid").mkdir()
            (root / "study.json").write_text(json.dumps(dict(id="sample")))
            (root / "initial-prices.json").write_text(
                json.dumps(
                    {k: dict(ends=[1, 7, 31], mass=[0, 0.2, 0.3]) for k in ["a", "b"]}
                )
            )
            packet = dict(
                proposals={
                    "r4": ["requires", ["x1", "x0"]],
                    "r5": ["earliest", ["x0", 31]],
                },
                clocks={k: [0.5, [1, 7, 31]] for k in ["x0", "x1"]},
            )

            def feedback():
                error = dict(
                    request=dict(prompt=json.dumps(packet)),
                    error="Unresolved consistency violation",
                )
                (root / "invalid/initial-rules-a-1.json").write_text(json.dumps(error))
                return diagnostic(root, "initial-rules-a", packet)

            self.assertIn("r4", feedback())
            packet["proposals"]["r5"][1][1] = 7
            self.assertNotIn("r4", feedback())
