"""One isolated provider process per packet. Only evidence workers get web tools."""

import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from core import require


def invoke(provider, model, effort, web, prompt):
    require(
        provider in ("codex", "claude") and shutil.which(provider),
        f"Missing {provider} CLI",
    )
    with tempfile.TemporaryDirectory() as wd:
        result = Path(wd) / "answer.json"
        if provider == "codex":
            argv = [
                "codex",
                "exec",
                "--ephemeral",
                "--no-read-memories",
                "--no-subagents",
                "--ignore-user-config",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                "--web-search",
                "live" if web else "disabled",
                "--model",
                model,
                "--effort",
                effort,
                "-o",
                str(result),
                "-",
            ]
        else:
            tools = "WebSearch,WebFetch" if web else ""
            argv = [
                "claude",
                "-p",
                "--tools",
                tools,
                "--strict-mcp-config",
                "--disable-slash-commands",
                "--setting-sources",
                "",
                "--no-session-persistence",
                "--model",
                model,
                "--effort",
                effort,
                "--output-format",
                "stream-json" if web else "json",
            ]
            if web:
                argv += ["--verbose", "--allowedTools", tools]
        start = time.monotonic()
        proc = subprocess.run(
            argv, cwd=wd, capture_output=True, text=True, input=prompt
        )
        if proc.returncode:
            raise RuntimeError(
                f"{provider} failed ({proc.returncode}): {proc.stderr[-350:]}"
            )
        reported = None
        if provider == "codex":
            raw = result.read_text()
            models = re.findall(r"(?im)^model: (\S+)", proc.stderr)
            match = re.search(r"(?im)^reasoning effort: (\S+)", proc.stderr)
            if match:
                reported = match[1]
            searches = (
                len(
                    re.findall(
                        r"(?im)^.*(?:searched (?:the )?web|web search:|searched for |🌐).*",
                        proc.stderr,
                    )
                )
                or None
            )
        else:
            events = (
                [json.loads(x) for x in proc.stdout.splitlines()]
                if web
                else [json.loads(proc.stdout)]
            )
            # Claude can print status events after its final result.
            last = next((e for e in reversed(events) if "result" in e), None)
            require(last, "Claude returned no final answer")
            raw = last["result"]
            models = list(last.get("modelUsage", {}))
            searches = None
            if web:
                calls = {
                    x["id"]
                    for e in events
                    if e["type"] == "assistant"
                    for x in e["message"]["content"]
                    if x.get("name") in ["WebSearch", "WebFetch"]
                }
                ok = {
                    x.get("tool_use_id")
                    for e in events
                    if e["type"] == "user"
                    for x in e["message"]["content"]
                    if isinstance(x, dict) and not x.get("is_error")
                }
                searches = len(calls & ok)
                require(searches, "No successful Claude searches")
        require(model in models, f"Expected {model}, received {models}")
        require(reported in (None, effort), "Reported effort mismatch")
        raw = raw.strip()
        reply = json.loads(raw[raw.index("{") : raw.rindex("}") + 1])
        return dict(
            models=models,
            reportedEffort=reported,
            seconds=round(time.monotonic() - start, 1),
            searches=searches,
            reply=reply,
        )
