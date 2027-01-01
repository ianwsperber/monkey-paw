import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "plugins/monkey-paw/skills/monkey-paw/engine"
    ),
)
import core as team


class Isolation(unittest.TestCase):
    @patch("workers.shutil.which", return_value=True)
    @patch("workers.subprocess.run")
    def test_isolated_worker_processes(self, runner, _):
        from subprocess import CompletedProcess

        import workers

        seen = []

        def launch(argv, cwd, **opts):
            self.assertEqual(list(Path(cwd).iterdir()), [])
            self.assertEqual(opts["input"], "packet")
            seen.append(cwd)
            self.assertEqual(argv[argv.index("--model") + 1], "host")
            self.assertEqual(argv[argv.index("--effort") + 1], "high")
            if argv[0] == "codex":
                self.assertIn("--ephemeral", argv)
                self.assertIn("--no-read-memories", argv)
                self.assertIn("--ignore-user-config", argv)
                self.assertEqual(argv[argv.index("--sandbox") + 1], "read-only")
                self.assertEqual(argv[argv.index("--web-search") + 1], "disabled")
                Path(argv[argv.index("-o") + 1]).write_text('{"value":1}')
                return CompletedProcess(
                    argv, 0, "", "model: host\nreasoning effort: high\n"
                )
            self.assertIn("--no-session-persistence", argv)
            self.assertEqual(argv[argv.index("--tools") + 1], "")
            return CompletedProcess(
                argv,
                0,
                json.dumps(dict(result='{"value":1}', modelUsage={"host": {}})),
                "",
            )

        runner.side_effect = launch
        for provider in ["codex", "codex", "claude"]:
            answer = workers.invoke(provider, "host", "high", False, "packet")
            self.assertEqual(answer["reply"], {"value": 1})
        self.assertEqual(len(set(seen)), 3)
        self.assertFalse(any(Path(p).exists() for p in seen))

    @patch("workers.shutil.which", return_value=True)
    @patch("workers.subprocess.run")
    def test_claude_events_after_result(self, runner, _):
        from subprocess import CompletedProcess

        import workers

        def message(kind, **content):
            return dict(type=kind, message=dict(content=[content]))

        search = [
            dict(type="system", subtype="init"),
            message("assistant", type="tool_use", id="s1", name="WebSearch"),
            message("user", type="tool_result", tool_use_id="s1"),
        ]
        final = dict(type="result", result='{"value":1}', modelUsage={"host": {}})
        status = dict(type="system", subtype="task_summary")

        def invoke(*events):
            out = "\n".join(map(json.dumps, events))
            runner.return_value = CompletedProcess([], 0, out, "")
            return workers.invoke("claude", "host", "high", True, "packet")

        for tail in ([], [status], [status, status]):
            answer = invoke(*search, final, *tail)
            self.assertEqual(answer["reply"], {"value": 1})
            self.assertEqual(answer["searches"], 1)
        failed = dict(type="result", subtype="error_during_execution")
        for events in ([*search, status], [*search, failed, status]):
            with self.assertRaisesRegex(ValueError, "no final answer"):
                invoke(*events)

    def test_temporal_order(self):
        import worlds

        q = {"start": 1, "kind": "by", "end": 10, "ends": [10], "mass": [0.5], "p": 0.5}
        edge = dict(source="a", target="b", lag=1, factor=2)
        source = dict(q, ends=[3], end=3)
        _, stats, _ = worlds.simulate(
            {"a": source, "b": q}, [edge], "strict", {}, n=100
        )
        self.assertEqual(stats[0]["uses"], 0)
        _, stats, _ = worlds.simulate(
            {"a": source, "b": dict(q, ends=[3, 10], mass=[0, 0.5])},
            [edge],
            "strict",
            {},
            n=100,
        )
        self.assertEqual(stats[0]["uses"], 50)
        self.assertEqual(stats[0]["premature"], 0)

    def test_signal_pooling(self):
        panels = [{"s": {"t": {"ratio": r}}} for r in (2, 0.5)]
        r = team.reconcile_signals({"s": [0.1, 0.4], "t": [0.2, 0.6]}, panels)["s"]["t"]
        self.assertAlmostEqual(r["prior"], 0.4)
        self.assertAlmostEqual(
            r["chance"] * r["yes"] + (1 - r["chance"]) * r["no"], r["prior"]
        )

    def test_nested_projection(self):
        import worlds

        raw = {
            "a": dict(p=0.5, mass=[0.5], end=10, ends=[10]),
            "b": dict(p=0.3, mass=[0.3], end=10, ends=[10]),
        }
        reviewed, edits = worlds.project(
            raw, dict(same=[], requires=[["a", "b"]], earliest={})
        )
        self.assertEqual(raw["a"]["p"], 0.5)
        self.assertEqual([v["p"] for v in reviewed.values()], [0.4, 0.4])
        self.assertEqual(len(edits), 2)
