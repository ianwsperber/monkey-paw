import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "plugins/monkey-paw/skills/monkey-paw/engine"
    ),
)
from core import dump
from deliver import staged_report


class Briefs(unittest.TestCase):
    def test_report_coverage_and_citations(self):
        tests = {str(i): ["a long test " * 50] for i in range(20)}
        packet = dict(
            tests=tests,
            background={"facts": {"f0": "evidence"}},
            counterfactual=dict(
                effects={k: {} for k in tests},
                magnitudes={"m" + k: dict(id=k) for k in tests},
            ),
        )
        seen = []
        saved = {}

        def wave(jobs):
            for name, seat, task, part, check in jobs:
                self.assertLessEqual(len(dump(part)), 5000)
                keys = set(part["tests"])
                seen.extend(keys)
                self.assertEqual(keys, set(part["counterfactual"]["effects"]))
                self.assertEqual(
                    keys,
                    {m["id"] for m in part["counterfactual"]["magnitudes"].values()},
                )
                answer = dict(
                    brief="a supported finding", tests=[min(keys)], sources=["f0"]
                )
                check(answer)
                with self.assertRaises(ValueError):
                    check(dict(answer, tests=[next(iter(tests.keys() - keys))]))
                with self.assertRaises(ValueError):
                    check(dict(answer, sources=["fake"]))
                yield answer

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            t = SimpleNamespace(
                root=root, wave=lambda jobs: list(wave(jobs)), save=saved.__setitem__
            )
            self.assertIs(staged_report(t, packet), packet)
            result = staged_report(t, packet, 5000)
            self.assertCountEqual(seen, list(tests))
            self.assertEqual(len(saved["briefs"]), len(result["briefs"]))
            self.assertEqual(
                set(result["tests"]), {b["tests"][0] for b in result["briefs"]}
            )
            self.assertLessEqual(len(dump(result)), 5000)
            with self.assertRaises(ValueError):
                staged_report(t, packet, 25)
            (root / "calls").mkdir()
            (root / "calls" / "synthesis-a.json").touch()
            self.assertIs(staged_report(t, packet, 5000), packet)

    def test_all_cited_keeps_numeric_index(self):
        tests = {
            str(i): ["a long test " * 100, 20, 0.51324567, 0.3, 0.1, True, None]
            for i in range(20)
        }
        effects = {
            k: dict(
                change_pp=21.324567,
                recall_hits=0,
                lists=36,
                revision_pp=8,
                comparison="comparable",
                opposite=False,
                wait_days=None,
            )
            for k in tests
        }
        packet = dict(
            tests=tests,
            background={"facts": {"f0": "evidence"}},
            counterfactual=dict(
                effects=effects,
                magnitudes={
                    "m" + k: dict(
                        id=k, unit="days", scenario=20, alternative=18, change=2
                    )
                    for k in tests
                },
            ),
        )

        def wave(jobs):
            return [
                dict(
                    brief="all results reviewed",
                    tests=list(part["tests"]),
                    sources=["f0"],
                )
                for _, _, _, part, _ in jobs
            ]

        with TemporaryDirectory() as tmp:
            t = SimpleNamespace(root=Path(tmp), wave=wave, save=lambda *_: None)
            result = staged_report(t, packet, 8000)
            self.assertEqual(set(result["tests"]), set(tests))
            self.assertEqual(result["tests"]["1"][2], 0.513246)
            self.assertEqual(
                result["counterfactual"]["magnitudes"]["m1"], ["1", "days", 20, 18, 2]
            )
            self.assertEqual(len(result["counterfactual"]["effects"]), 20)
            self.assertEqual(packet["tests"]["1"][2], 0.51324567)
