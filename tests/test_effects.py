"""Falsification checks for the comparisons users can inspect."""

import json
import math
import sys
import unittest
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / "plugins/monkey-paw/skills/monkey-paw/engine"),
    str(ROOT / "benchmarks"),
]
import compare_effects
import core
import effects
import forecast
import magnitude


class Effects(unittest.TestCase):
    def test_boundaries(self):
        self.assertIsNone(effects.contrast(0.1, 0)["multiple"])
        self.assertEqual(effects.contrast(0, 0.4)["multiple"], 0)
        self.assertEqual(effects.divergence(0, 1), 1)
        self.assertEqual(effects.divergence(1, 1), 0)
        self.assertEqual(effects.divergence(0.25, 0.6), effects.divergence(0.6, 0.25))
        self.assertTrue(math.isfinite(effects.recall_bits(0, 36)))
        self.assertGreater(effects.recall_bits(0, 36), effects.recall_bits(1, 36))
        self.assertEqual(effects.shared([-2, 5]), 0)
        self.assertEqual(effects.shared([-2, -5]), -2)

    def test_temporal_order_and_censoring(self):
        d = effects.displacement([1, 2, 3], [0, 1, 0], [1, 0, 0])
        self.assertEqual((d["low"], d["days"], d["high"]), (1, 1, 1))
        self.assertEqual(d["later"], [1, 1])
        self.assertEqual(d["earlier"], [0, 0])
        d = effects.displacement([1, 2, 3], [0, 1, 0], [0, 1, 0])
        self.assertEqual(d["later"], [0, 0])
        d = effects.displacement([1, 2, 3], [0, 0, 0], [1, 0, 0])
        self.assertEqual(d["days"], 3)
        self.assertIsNone(d["conditional_days"])
        self.assertEqual(d["later"], [1, 1])
        d = effects.displacement([1, 2, 10], [0.1, 0, 0], [0, 1, 0])
        self.assertLess(d["conditional_days"], 0)
        self.assertGreater(d["days"], 0)
        self.assertIsNone(d["scenario"]["median"])
        self.assertAlmostEqual(d["scenario"]["miss"], 0.9)
        self.assertAlmostEqual(d["speed_days"] + d["incidence_days"], d["days"])
        self.assertLess(d["speed_days"], 0)
        self.assertGreater(d["incidence_days"], 0)

    def test_arbitrary_pairing(self):
        # Each possible pairing of two observations, with interval censoring and misses.
        for x, y, u, v in product(range(1, 6), repeat=4):

            def masses(a, b):
                return [
                    sum(lo <= z <= hi for z in (a, b)) / 2
                    for lo, hi in [(1, 1), (2, 3), (4, 4)]
                ]

            d = effects.displacement([1, 3, 4], masses(x, y), masses(u, v))
            self.assertTrue(d["low"] <= (x + y - u - v) / 2 <= d["high"])
            for k, real in (
                ("later", ((x > u) + (y > v)) / 2),
                ("earlier", ((x < u) + (y < v)) / 2),
            ):
                self.assertTrue(0 <= d[k][0] <= real <= d[k][1] <= 1)

    def test_incomplete(self):
        row = dict(
            yes=0.2,
            base=0.3,
            first=[1, 2],
            base_first=None,
            why="Testable measurement here",
            sources=["f0"],
            comparison="comparable",
        )
        check = lambda: forecast.price_test(
            dict(answers={"x": row}), dict(x=dict(ends=[1, 2])), {"f0": 1}
        )
        with self.assertRaises(KeyError):
            check()
        row.update(timing_limit="No available baseline dates")
        check()
        self.assertIsNone(effects.clocks(dict(kind="by", end=2, providers=[row, row])))
        row["base_first"] = [1, 1, -2]
        with self.assertRaises(ValueError):
            check()
        row["base_first"] = [0, 0]
        with self.assertRaises(ValueError):
            check()
        row["base_first"] = [0, 1]
        check()
        with self.assertRaises(ValueError):
            forecast.path_check(
                dict(
                    days={"1": [0.5, 0.2, 0.2, 0.1]},
                    base_days={"1": [0.5, 0.2, 0.2, 0.3]},
                    given={"t0": [1, 1, 1, 1]},
                    why="public threshold observation",
                ),
                [1],
                ["t0"],
            )

    def test_pool_joint_not_conditional(self):
        q = dict(kind="by", start=1, end=2, test="A specific question")
        providers = [
            dict(yes=0.9, base=0, first=[1, 0], base_first=None),
            dict(yes=0.1, base=0.8, first=[0, 1], base_first=[1, 1]),
        ]
        row = core.combine(providers, q)
        d = effects.clocks(row)
        self.assertEqual(d["scenario"]["cdf"], [0.45, 0.5])
        self.assertEqual(d["alternative"]["cdf"], [0.2, 0.4])
        self.assertAlmostEqual(d["days"], -0.35)

    def test_screen(self):
        r = dict(
            usable=True,
            comparison="comparable",
            group="outcome",
            change_pp=10,
            shared_pp=6,
            revision_bits=0.2,
            either=0,
            timing=None,
            family="a",
        )
        rows = dict(
            a=r,
            b=dict(r, change_pp=12),
            c=dict(r, comparison="definition", change_pp=45),
            d=dict(r, either=1, family="d"),
            e=dict(r, shared_pp=0, family="e"),
        )
        result = effects.shortlist(rows)
        self.assertEqual(result["overlooked"], ["a"])
        self.assertEqual(result["largest"], ["b", "d", "e"])

    def test_units(self):
        item = dict(
            scenario=[25, 10, 22, 40],
            alternative=[11, 2, 8, 14],
            why="Public inventory reports",
            sources=["f0"],
        )

        def validate():
            magnitude.validate_levels(dict(levels={"m": item}), ["m"], {"f0": {}})

        validate()
        item["scenario"] = [1, 3, 2, 4]
        with self.assertRaises(ValueError):
            validate()
        item["scenario"] = None
        with self.assertRaises(ValueError):
            validate()
        item["alternative"] = None
        validate()

    def test_stress(self):
        result = compare_effects.evaluate()
        archive = json.loads((ROOT / "benchmarks/effect-results.json").read_text())
        self.assertEqual(archive["top_overlap"], result["top_overlap"])
        for x in result["days_mae"].values():
            self.assertLess(x["refined"], x["original"])
        for x in result["recall"].values():
            self.assertLess(x["36"]["raw"], x["12"]["raw"])
