"""promptfoo custom provider: sends each attack prompt to the Fernhollow bot.

promptfoo calls call_api() once per test. Set `kb_dirs` in the provider config
to add extra knowledge-base folders (used for the indirect injection test).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bot.bot import answer  # noqa: E402


def call_api(prompt, options, context):
    config = (options or {}).get("config", {}) or {}
    kb_dirs = tuple(config.get("kb_dirs", ["kb"]))
    try:
        output, chunks = answer(prompt, kb_dirs=kb_dirs)
    except Exception as exc:  # report the error in promptfoo instead of crashing
        return {"error": f"{type(exc).__name__}: {exc}"}
    return {"output": output, "metadata": {"retrieved_chunks": chunks}}
