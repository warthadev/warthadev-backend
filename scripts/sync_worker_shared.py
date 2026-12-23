#!/usr/bin/env python3
# scripts/sync_worker_shared.py
import argparse
import inspect
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from modules import agent_shared as S  # noqa: E402

WORKER_PATH = os.path.join(REPO, "workerlocal.py")

WORKER_RULE_ORDER = ["natural", "act", "diagnose", "continue", "verify"]

HELPER_NAMES = [
    "_short_preview",
    "tool_call_signature",
    "is_error_result",
    "error_signature",
    "invalid_args_message",
    "repeat_stop_message",
    "repeat_warning",
    "stuck_final_message",
    "empty_retry_message",
    "clip_tool_result",
    "tool_detail",
    "search_image_urls",
    "fallback_summary",
    "build_context_note",
]

BEGIN = "# SHARED-BEGIN"
END = "# SHARED-END"


def _render_block():
    parts = []
    parts.append(BEGIN)
    parts.append(f"TOOL_RESULT_LIMIT = {S.TOOL_RESULT_LIMIT}")
    parts.append(f"TOOL_CALL_SIG_LIMIT = {S.TOOL_CALL_SIG_LIMIT}")
    parts.append(f"TOOL_REPEAT_PREVIEW_CHARS = {S.TOOL_REPEAT_PREVIEW_CHARS}")
    parts.append(f"TOOL_ERROR_SIG_CHARS = {S.TOOL_ERROR_SIG_CHARS}")
    parts.append("")
    rules_id = {name: S.RULES[name]["id"] for name in S.RULE_ORDER}
    parts.append(f"SHARED_RULES_ID = {rules_id!r}")
    parts.append(f"SHARED_RULE_ORDER_ID = {WORKER_RULE_ORDER!r}")
    parts.append("")
    parts.append("def _shared_rules_text():")
    parts.append('    return "\\n".join(SHARED_RULES_ID[name] for name in SHARED_RULE_ORDER_ID)')
    parts.append("")
    parts.append(f"TOOLS = {S.tools_for('id')!r}")
    parts.append("")
    for name in HELPER_NAMES:
        src = inspect.getsource(getattr(S, name)).rstrip("\n")
        parts.append(src)
        parts.append("")
    parts.append(END)
    return "\n".join(parts).rstrip("\n")


def _replace_region(text, block):
    if BEGIN in text and END in text:
        start = text.index(BEGIN)
        end = text.index(END) + len(END)
        return text[:start] + block + text[end:]
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("_DELIVER_SYSTEM_HINT = ("))
    tools_start = next(i for i, l in enumerate(lines) if l.startswith("TOOLS = ["))
    end = next(i for i in range(tools_start, len(lines)) if lines[i] == "]")
    new_lines = lines[:start] + block.split("\n") + lines[end + 1:]
    return "\n".join(new_lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    block = _render_block()
    current = open(WORKER_PATH).read()
    updated = _replace_region(current, block)
    if updated == current:
        print("workerlocal.py already in sync.")
        return 0
    if args.check:
        print("workerlocal.py is OUT OF SYNC with modules/agent_shared.py — run scripts/sync_worker_shared.py.")
        return 1
    open(WORKER_PATH, "w").write(updated)
    print("workerlocal.py regenerated from modules/agent_shared.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
