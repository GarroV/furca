#!/usr/bin/env python3
"""Read-only issue identity gate. Stdout is a machine-readable JSON result."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


class Unconfirmed(ValueError):
    def __init__(self, code, **context):
        self.result = dict(status="unconfirmed", code=code, **context)


def cells(line):
    # Match the state validator's escaped/inline-code pipe contract.
    masked = line.replace("\\|", "\x01")
    masked = re.sub(r"`[^`]*`", lambda m: m[0].replace("|", "\x01"), masked)
    return [v.strip() for v in masked.strip().strip("|").split("|")]


def task_links(text, selected=None):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    header, tasks = None, {}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        row = cells(line)
        if row[0] == "id":
            if header is not None or row.count("issue") != 1:
                raise Unconfirmed("invalid_header")
            header = row
        elif re.fullmatch(r"T[0-9]+", row[0]):
            tid = row[0]
            if header is None or len(row) != len(header) or tid in tasks:
                raise Unconfirmed("invalid_task_row", task=tid)
            tasks[tid] = row[header.index("issue")]
    if header is None or "issue" not in header or not tasks:
        raise Unconfirmed("missing_task_table")
    if selected is not None:
        if not selected or selected - tasks.keys():
            raise Unconfirmed("unknown_task_selection")
        tasks = {tid: ref for tid, ref in tasks.items() if tid in selected}
    return tasks


def issue_number(ref, repo, tid):
    match = re.fullmatch(r"(?:(?P<repo>[\w.-]+/[\w.-]+))?#(?P<number>[1-9][0-9]*)", ref)
    if not match:
        match = re.fullmatch(r"https://github\.com/(?P<repo>[\w.-]+/[\w.-]+)/issues/(?P<number>[1-9][0-9]*)/?", ref)
    if not match or (match['repo'] and match['repo'].lower() != repo.lower()):
        raise Unconfirmed("missing_or_foreign_issue", task=tid)
    return int(match['number'])


def fetch_issues(repo):
    try:
        response = subprocess.run([
            "gh", "api", "--paginate", "--jq",
            '[.[] | select(has("pull_request") | not) | {number,title}]',
            f"repos/{repo}/issues?state=all&per_page=100",
        ], check=True, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        raise Unconfirmed("tracker_unavailable") from None
    try:
        # gh emits one filtered JSON array per page (slurp cannot be used with jq).
        remaining, issues = response.stdout.strip(), []
        if not remaining:
            raise ValueError()
        while remaining:
            page, end = json.JSONDecoder().raw_decode(remaining)
            if not isinstance(page, list):
                raise ValueError()
            issues.extend(page)
            remaining = remaining[end:].lstrip()
        if any(
            not isinstance(i, dict) or type(i.get("number")) is not int or i["number"] <= 0
            or not isinstance(i.get("title"), str) for i in issues
        ):
            raise ValueError()
        return issues
    except (ValueError, TypeError):
        raise Unconfirmed("invalid_tracker_response") from None


def verify(tasks, issues, repo):
    verified = {}
    for tid, ref in tasks.items():
        number = issue_number(ref, repo, tid)
        matches = [i for i in issues if re.match(re.escape(tid) + r":(?:\s|$)", i["title"])]
        if len(matches) != 1:
            raise Unconfirmed("missing_issue" if not matches else "ambiguous_issue", task=tid)
        own = matches[0]["number"]
        if number != own:
            raise Unconfirmed("wrong_issue", task=tid, recorded=number, expected=own)
        verified[tid] = number
    return dict(status="verified", repository=repo, tasks=verified)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--tasks")
    args = parser.parse_args()
    try:
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", args.repo):
            raise Unconfirmed("invalid_repository")
        selected = set(args.tasks.split(",")) if args.tasks is not None else None
        tasks = task_links((args.project / "tasks.md").read_text(), selected)
        result = verify(tasks, fetch_issues(args.repo), args.repo)
    except Unconfirmed as error:
        print(json.dumps(error.result))
        return 1
    except (OSError, UnicodeError):
        print(json.dumps(dict(status="unconfirmed", code="unreadable_tasks")))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
