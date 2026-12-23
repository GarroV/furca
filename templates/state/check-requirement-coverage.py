#!/usr/bin/env python3
"""Check opt-in FURCA requirement links; never infer semantic completeness."""
import argparse
import json
from pathlib import Path
import re
import sys

START = "<!-- furca:acceptance-coverage:v1 -->"
END = "<!-- /furca:acceptance-coverage -->"
EVIDENCE_START = "<!-- furca:acceptance-evidence:v1 -->"
EVIDENCE_END = "<!-- /furca:acceptance-evidence -->"


def table(text, start, end, columns):
    if start not in text and end not in text:
        return None
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"expected one {start} and one {end}")
    body = text.split(start, 1)[1]
    if end not in body:
        raise ValueError(f"{end} must follow {start}")
    body = body.split(end, 1)[0]
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    rows = [line.strip() for line in body.splitlines() if line.strip().startswith("|")]
    if len(rows) < 3:
        raise ValueError(f"{start}: fill at least one data row")
    parsed = []
    for line in rows:
        cells = [v.strip() for v in line.strip("|").split("|")]
        if len(cells) != columns or not all(cells):
            raise ValueError(f"expected {columns} nonempty cells: {line}")
        parsed.append(cells)
    if not all(re.fullmatch(r":?-{3,}:?", v) for v in parsed[1]):
        raise ValueError("missing table separator")
    return parsed[2:]


def local_file(root, ref):
    if not isinstance(ref, str):
        raise ValueError("expected a project-relative file reference")
    path, _, anchor = ref.partition("#")
    selected = (root / path).resolve()
    if not path or Path(path).is_absolute() or root not in selected.parents:
        raise ValueError(f"expected a project-relative file: {ref}")
    if not selected.is_file() or not selected.read_text().strip():
        raise ValueError(f"missing or empty file: {ref}")
    if re.fullmatch(r"D(?:\d+|-[0-9a-f]{32})", anchor):
        text = selected.read_text()
        if not re.search(r"(?m)^(?:\|\s*|#{1,6}\s+)" + re.escape(anchor) + r"(?=\s*[|:]|\s|$)", text):
            raise ValueError(f"unknown decision: {ref}")
    return selected


def consumer_check(root, manifest):
    """Compare recorded discovery with receipts; metadata is never executed."""
    root = root.resolve()
    data = json.loads(local_file(root, manifest).read_text())
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("direct consumers: expected version 1 object")

    def text(value):
        return isinstance(value, str) and value.strip() and value.strip().lower() not in {"todo", "tbd", "—", "-"}

    revision = data.get("revision")
    if not text(revision):
        raise ValueError("direct consumers: missing revision")
    apis, receipts = data.get("apis"), data.get("receipts")
    if not isinstance(apis, list) or not apis or not isinstance(receipts, list):
        raise ValueError("direct consumers: apis and receipts must be lists; apis must be nonempty")
    runs = {}
    for run in receipts:
        if not isinstance(run, dict) or not text(run.get("id")) or run["id"] in runs:
            raise ValueError("direct consumers: invalid/duplicate receipt id")
        runs[run["id"]] = run
    seen = set()
    for api in apis:
        if not isinstance(api, dict) or not text(api.get("entry")) or api["entry"] in seen:
            raise ValueError("direct consumers: invalid/duplicate public entry")
        seen.add(api["entry"])
        local_file(root, api["entry"])
        if "#" in api["entry"]:
            raise ValueError("public entry must be a file path without anchor")
        search = api.get("search", {})
        if not isinstance(search, dict) or not text(search.get("command")):
            raise ValueError(f"{api['entry']}: missing reproducible search command (data only)")
        local_file(root, search.get("evidence", ""))
        consumers = api.get("consumers")
        if not isinstance(consumers, list):
            raise ValueError(f"{api['entry']}: missing discovered consumers")
        found = set()
        for consumer in consumers:
            if not isinstance(consumer, dict) or not text(consumer.get("path")):
                raise ValueError("direct consumers: invalid consumer")
            path = consumer["path"]
            if "#" in path:
                raise ValueError(f"{path}: consumer must be a file path without anchor")
            if path in found or consumer.get("kind") not in {"production", "test"}:
                raise ValueError(f"{path}: duplicate consumer or missing production/test kind")
            found.add(path)
            local_file(root, path)
            resolution = consumer.get("resolution", {})
            if not isinstance(resolution, dict):
                raise ValueError(f"{path}: invalid resolution")
            status = resolution.get("status")
            if status == "non-applicable":
                reason = resolution.get("reason")
                if (resolution.get("basis") not in {"unchanged-contract", "removed-import", "documentation-only"}
                        or not text(reason) or re.search(r"environment|unconfirmed|not.run|not.execut|не запуск|окружени", reason, re.I)):
                    raise ValueError(f"{path}: non-applicable needs concrete contract basis; environment/unexecuted is incomplete")
                local_file(root, resolution.get("evidence", ""))
                continue
            run_ids = resolution.get("receipts", [])
            if status != "checked" or not isinstance(run_ids, list) or not run_ids:
                raise ValueError(f"{path}: run a narrow targeted check and link its passing receipt, or provide justified non-applicable basis")
            for rid in run_ids:
                run = runs.get(rid) if isinstance(rid, str) else None
                if (not run or run.get("status") != "pass" or run.get("executed") is not True
                        or type(run.get("exit_code")) is not int or run["exit_code"] != 0
                        or type(run.get("checks")) is not int or run["checks"] < 1
                        or run.get("revision") != revision or not text(run.get("command"))
                        or not isinstance(run.get("consumers"), list) or path not in run["consumers"]):
                    raise ValueError(f"{path}: receipt {rid} must record successful executed targeted checks at {revision}; reason is not execution")
                local_file(root, run.get("evidence", ""))
    return "PASS: discovered production/test consumers reconciled with targeted receipts (search/evidence content requires review)"


def check(root, accept=False, block=None, tasks=None):
    root = root.resolve()
    spec = root / "docs/furca/spec.md"
    rows = table(spec.read_text(), START, END, 6)
    if rows is None:
        return "SKIP: legacy package has no acceptance coverage map"
    task_text = (root / "tasks.md").read_text()
    known_tasks = set(re.findall(r"(?m)^\|\s*(T\d+)\s*\|", task_text))
    selected_tasks = set(tasks.split(",")) if tasks else None
    if selected_tasks is not None and (not selected_tasks or selected_tasks - known_tasks):
        raise ValueError("--tasks must list existing task IDs separated by commas")
    ids, due, blocks = set(), [], set()
    for cid, sources, criterion, owner, task_ids, verification in rows:
        if not re.fullmatch(r"AC\d+", cid) or cid in ids:
            raise ValueError(f"invalid or duplicate criterion ID: {cid}")
        ids.add(cid)
        for value in (criterion, verification):
            if value in ("—", "-", "TODO", "TBD"):
                raise ValueError(f"{cid}: criterion and verification must be concrete")
        for ref in sources.split(";"):
            local_file(root, ref.strip())
        if not re.fullmatch(r"[A-Za-z0-9_-]+", owner):
            raise ValueError(f"{cid}: invalid block: {owner}")
        local_file(root, f"docs/furca/blocks/{owner}.md")
        blocks.add(owner)
        linked_tasks = {v.strip() for v in task_ids.split(",")}
        if not linked_tasks or linked_tasks - known_tasks:
            raise ValueError(f"{cid}: unknown task IDs: {task_ids}")
        for tid in linked_tasks:
            if not re.search(r"(?m)^\|\s*" + re.escape(tid) + r"\s*\|\s*" + re.escape(owner) + r"\s*\|", task_text):
                raise ValueError(f"{cid}: {tid} does not belong to block {owner}")
        if (block is None or block == owner) and (selected_tasks is None or linked_tasks <= selected_tasks):
            due.append((cid, owner))
    if block and block not in blocks:
        raise ValueError(f"block has no criteria: {block}")
    if not accept:
        return f"PASS: {len(ids)} criteria have sources, blocks, tasks and verification methods"
    if not due:
        raise ValueError("no criteria selected for acceptance; check block/tasks scope")
    evidence = {}
    for owner in {owner for _, owner in due}:
        text = (root / f"docs/furca/blocks/{owner}.md").read_text()
        entries = table(text, EVIDENCE_START, EVIDENCE_END, 3)
        if entries is None:
            raise ValueError(f"{owner}: missing acceptance evidence table")
        for cid, result, ref in entries:
            if (cid, owner) in evidence or cid not in ids:
                raise ValueError(f"{owner}: duplicate or unknown evidence criterion: {cid}")
            evidence[cid, owner] = (result, ref)
    for cid, owner in due:
        result, ref = evidence.get((cid, owner), (None, None))
        if result != "pass":
            raise ValueError(f"{cid}: no passing evidence in block {owner}")
        for item in ref.split(";"):
            local_file(root, item.strip())
    return f"PASS: {len(due)} criteria have recorded passing evidence (content requires review)"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--accept", action="store_true")
    parser.add_argument("--block")
    parser.add_argument("--tasks", help="cumulative task IDs due in this stage, comma-separated")
    parser.add_argument("--consumers", help="project-relative v1 direct-consumer manifest; checked before requirement gate")
    args = parser.parse_args()
    try:
        if args.consumers:
            print(consumer_check(args.project, args.consumers))
        print(check(args.project.resolve(), args.accept, args.block, args.tasks))
    except (ValueError, OSError, UnicodeError, TypeError, KeyError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
