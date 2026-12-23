#!/usr/bin/env python3
"""Explicit tracker routing shared by mirroring, identity checks and summaries."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote


class Unconfirmed(ValueError):
    def __init__(self, code, **context):
        self.result = dict(status="unconfirmed", code=code, **context)


def gh(*args):
    try:
        return subprocess.run(["gh", *args], check=True, capture_output=True,
                              text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        raise Unconfirmed("tracker_unavailable") from None


def visibility(repo):
    output = gh("repo", "view", repo, "--json", "visibility")
    try:
        value = json.loads(output)["visibility"]
    except (ValueError, KeyError, TypeError):
        raise Unconfirmed("visibility_unknown") from None
    if value not in ("PUBLIC", "PRIVATE"):
        raise Unconfirmed("visibility_unknown")
    return value


def resolve(project, expected=None):
    try:
        config = json.loads((project / ".furca/tracker.json").read_text())
        repo, tracker, label = (config[k] for k in ("repository", "tracker", "project_label"))
        if any(not isinstance(v, str) or not re.fullmatch(r"[\w.-]+/[\w.-]+", v)
               for v in (repo, tracker)):
            raise ValueError()
        if label is not None and (not isinstance(label, str) or not re.fullmatch(r"project:[\w.-]+", label)):
            raise ValueError()
    except (OSError, ValueError, KeyError, TypeError):
        raise Unconfirmed("invalid_tracker_config") from None
    if expected is not None and expected.lower() != tracker.lower():
        raise Unconfirmed("tracker_mismatch")
    public = visibility(repo) == "PUBLIC"
    if public:
        if repo.lower() == tracker.lower() or not label:
            raise Unconfirmed("unsafe_tracker")
        if visibility(tracker) != "PRIVATE":
            raise Unconfirmed("unsafe_tracker")
    elif tracker.lower() != repo.lower():
        raise Unconfirmed("tracker_mismatch")
    return dict(repository=repo, tracker=tracker, project_label=label)


def fetch_issues(route, state="all"):
    endpoint = f'repos/{route["tracker"]}/issues?state={state}&per_page=100'
    label = route["project_label"]
    if label:
        endpoint += "&labels=" + quote(label, safe="")
    output = gh("api", "--paginate", "--jq",
                '[.[] | select(has("pull_request") | not) | {number,title,labels}]', endpoint)
    try:
        remaining, issues = output.strip(), []
        if not remaining:
            raise ValueError()
        while remaining:
            page, end = json.JSONDecoder().raw_decode(remaining)
            if not isinstance(page, list):
                raise ValueError()
            issues.extend(page)
            remaining = remaining[end:].lstrip()
        if any(not isinstance(i, dict) or type(i.get("number")) is not int or i["number"] <= 0
               or not isinstance(i.get("title"), str) for i in issues):
            raise ValueError()
        if label:
            if any(not isinstance(i.get("labels"), list) or
                   any(not isinstance(v, dict) or not isinstance(v.get("name"), str)
                       for v in i["labels"]) for i in issues):
                raise ValueError()
            issues = [i for i in issues if label in [v["name"] for v in i["labels"]]]
        return issues
    except (ValueError, TypeError):
        raise Unconfirmed("invalid_tracker_response") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("action", choices=("resolve", "list", "create", "summary"))
    parser.add_argument("--state", choices=("all", "open", "closed"), default="all")
    parser.add_argument("--title")
    parser.add_argument("--body-file", type=Path)
    args = parser.parse_args()
    try:
        route = resolve(args.project)
        result = dict(status="verified", **route)
        if args.action in ("list", "summary"):
            issues = fetch_issues(route, "open" if args.action == "summary" else args.state)
            result.update(issues=issues) if args.action == "list" else result.update(open_issues=len(issues))
        elif args.action == "create":
            if not args.title or args.body_file is None or not args.body_file.is_file():
                raise Unconfirmed("missing_issue_content")
            command = ["issue", "create", "--repo", route["tracker"], "--title", args.title,
                       "--body-file", str(args.body_file)]
            if route["project_label"]:
                command += ["--label", route["project_label"]]
            result["issue"] = gh(*command).strip()
        print(json.dumps(result))
        return 0
    except Unconfirmed as error:
        print(json.dumps(error.result))
        return 1


if __name__ == "__main__":
    sys.exit(main())
