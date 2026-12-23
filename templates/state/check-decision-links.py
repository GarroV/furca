#!/usr/bin/env python3
"""Read-only decision cancellation integrity; explicit markers, no prose inference."""
import argparse
from pathlib import Path
import re

ID = r"(?:D[0-9]+|D-[0-9a-f]{32})"
REF = re.compile(r"(?<![\w-])" + ID + r"(?![\w-])")
DECL = re.compile(r"^(?:\|\s*(" + ID + r")\s*\||#{1,6}\s+(" + ID + r")(?=[\s:.]|$))")
CANCEL = re.compile(r"\[cancels:(" + ID + r")\]")
HISTORY = re.compile(r"\[historical:(" + ID + r"):([^\]\n]*)\]")
PLACEHOLDERS = {"", "false", "true", "none", "null", "n/a", "todo", "tbd", "—", "-", "нет", "ложь"}


def clean(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def errors(tasks, decisions):
    records = {}
    current = None
    for line in clean(decisions).splitlines():
        declaration = DECL.match(line)
        if declaration:
            current = declaration[1] or declaration[2]
            if current in records:
                return [f"duplicate decision {current}"]
            records[current] = ""
        elif line.startswith("|") or re.match(r"^#{1,6} ", line):
            current = None
        if current:
            records[current] += line + "\n"
    cancelled = {}
    failures = []
    for did, text in records.items():
        targets = CANCEL.findall(text)
        if text.count("[cancels:") != len(targets):
            failures.append(f"{did}: malformed cancels marker")
        for target in targets:
            if target not in records or target == did or target in cancelled:
                failures.append(f"{did}: invalid cancellation target {target}")
            else:
                cancelled[target] = did
    for target, by in cancelled.items():
        if target in {source for source in cancelled.values()}:
            failures.append(f"{by}: cannot cancel cancellation {target}; append a new substantive decision")
    for line in clean(tasks).splitlines():
        task = re.match(r"^\|\s*(T[0-9]{3})\s*\|", line)
        if not task:
            continue
        tid = task[1]
        def historical(match):
            did, reason = match.groups()
            reason = reason.strip()
            if did not in cancelled or reason.casefold() in PLACEHOLDERS or not any(c.isalpha() for c in reason):
                failures.append(f"{tid}: invalid historical exception for {did}: substantive reason and cancelled target required")
            return ""  # Covers this occurrence only, never other active references.
        remainder = HISTORY.sub(historical, line)
        if "[historical:" in remainder:
            failures.append(f"{tid}: malformed historical exception")
        for did in sorted(set(REF.findall(remainder)) & cancelled.keys()):
            failures.append(f"{tid} cites {did}, cancelled by {cancelled[did]}; remove/update active reference or use [historical:{did}:reason]")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("decisions", type=Path)
    args = parser.parse_args()
    failures = errors(args.tasks.read_text(), args.decisions.read_text())
    for failure in failures:
        print("FAIL: " + failure)
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
