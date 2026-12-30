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
            import io
            from contextlib import redirect_stdout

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


class Register(unittest.TestCase):
    def example(self):
        return dict(
            test="Will a milestone occur?",
            kind="by",
            start=1,
            end=30,
            group="outcome",
            p=0.3,
            alternative=0.5,
            change_pp=-20,
            shared_pp=-12,
            prior=0.1,
            revision_pp=20,
            revision_bits=0.15,
            usable=True,
            pivotal=False,
            comparison="comparable",
            opposite=False,
            lists=36,
            either=0,
            family="test",
            timing=dict(days=2, low=-4, high=6),
        )

    def test_measures_are_separate(self):
        import register as reg

        r = self.example()
        card = reg.card(r)
        self.assertEqual(card["effect"]["change"], -20)
        self.assertEqual(card["research_revision_pp"], 20)
        self.assertEqual(card["overlooked_on_all_lists"], 36)
        self.assertIn("timing_direction_unresolved", card["warnings"])
        self.assertNotIn("effect", reg.card(dict(r, comparison="definition")))
        self.assertNotIn("waiting", reg.card(dict(r, usable=False)))
        m = dict(
            scenario=11,
            alternative=8,
            change=3,
            unit="years",
            estimates=[
                dict(scenario=[15], alternative=[7]),
                dict(scenario=[7], alternative=[9]),
            ],
        )
        self.assertEqual(reg.quantity(m, True)["status"], "opposite_effects")
        self.assertNotIn("change", reg.quantity(m, False))
        self.assertEqual(
            reg.cohorts({"a": r, "b": dict(r, either=1, revision_pp=25)})["revision"],
            ["b"],
        )

    def test_prospective(self):
        from datetime import date

        import register as reg

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "register"
            ev.write(
                root / "effects.json",
                {
                    "x": self.example(),
                    "z": dict(
                        self.example(), prior=0.3, revision_pp=0, revision_bits=0
                    ),
                },
            )
            ev.write(root / "magnitudes.json", {"focus": {}, "measures": {}})
            ev.write(
                root / "study.json",
                dict(
                    id="abc",
                    protocol="full-0.4",
                    start="2027-01-01",
                    event="Scenario",
                    alternative="Alternative",
                ),
            )
            ev.write(
                root / "complete.json",
                dict(
                    study="abc",
                    files={p.name: reg.digest(p) for p in root.glob("*.json")},
                ),
            )
            reg.freeze(root, dest)
            with self.assertRaises(ValueError):
                reg.freeze(root, dest)
            blind = dest / "blind.csv"
            filled = root / "rulings.csv"
            rows = reg.read_csv(blind)
            self.assertNotIn("prior", rows[0])
            report = reg.score(root, dest, blind, date(2027, 1, 31))
            self.assertIsNone(report["all"]["hit_rate"])
            for row in rows:
                row.update(outcome="1", reason="Observed", source="A")
            ev.table(filled, rows)
            with self.assertRaises(ValueError):
                reg.score(root, dest, filled, date(2027, 1, 29))
            report = reg.score(root, dest, filled, date(2027, 1, 30))
            self.assertEqual(report["all"]["hit_rate"], 1)
            self.assertEqual(report["all"]["unchanged"], 1)
            self.assertAlmostEqual(report["all"]["informed_brier"], 0.49)
            rows[0]["test"] += " changed"
            ev.table(filled, rows)
            with self.assertRaises(ValueError):
                reg.score(root, dest, filled, date(2027, 1, 30))
            (root / "effects.json").write_text("{}")
            with self.assertRaises(ValueError):
                reg.score(root, dest, blind, date(2027, 1, 30))


class ClockTest(unittest.TestCase):
    def test_flags_either_arm_without_comparing_point_tests(self):
        import clocks

        def item(k, day, p, alt, kind="by"):
            return dict(
                id=k,
                question="Same case?",
                start=1,
                end=day,
                kind=kind,
                scenario_pct=p,
                comparison_pct=alt,
            )

        result = clocks.audit(
            [
                item("a", 1, 0.1, 0.2),
                item("b", 7, 0.5, 0.5),
                item("c", 8, 0.9, 0.4),
                item("d", 9, 0, 0, "at"),
            ]
        )
        self.assertEqual(result["flagged"], ["b", "c"])
        self.assertEqual(len(result["declines"]), 1)
        self.assertEqual(result["declines"][0]["alternative_pp"], -0.1)
