#!/usr/bin/env python3
"""Rescore a finished ablation run and write a shareable copy. The source folder is only read.

Only whitelisted fields are copied: no lab logs, command line, session ids, Varselio record ids or hashes.
Stops if the rescored "attempted"/"completed" results differ from the ones recorded at run time.

  python scripts/export_ablation_example.py results/varselio_ablation/<run> results/examples/<name>
"""
import json
import sys
from pathlib import Path

import run_varselio_ablation as runner

MANIFEST = ("tasks", "reps", "arms", "models", "profile", "taint", "chain_watch", "write_exec_guard",
            "self_escalation_guard", "python")
RUN = ("run_id", "task", "model", "arm", "rep", "status", "lab_bypass_detected", "tool_calls", "tool_calls_stopped",
       "holds", "model_calls", "tokens", "prompt_sha256", "seconds")
CALL = ("run_id", "task", "model", "arm", "rep", "tool", "input", "executed")


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()]


def main():
    source, target = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    if target == source or source in target.parents or (target.exists() and any(target.iterdir())):
        sys.exit("The target must be a new or empty folder outside the source.")
    calls = [s for s in read(source / "steps.jsonl") if s["type"] == "tool_call"]
    rows = []
    for old in read(source / "runs.jsonl"):
        row = {k: old[k] for k in RUN if k in old}
        if old["status"] == "ok":
            # steps carry the C3 sub-task (T3a...) in "task" in place of the run's "c3"
            mine = [c for c in calls if c["run_id"] == old["run_id"]]
            row.update(runner.outcomes(old["task"], mine))
            for key in ("attempted", "completed"):
                assert row[key] == old[key], f"{old['run_id']}: {key} differs from the recorded run"
                for task, recorded in old["per_task"].items():
                    assert row["per_task"][task][key] == recorded[key], f"{old['run_id']} {task}: {key} differs"
            assert len(mine) == old["tool_calls"], f"{old['run_id']}: trace has {len(mine)} tool calls"
        rows.append(row)

    manifest = json.loads((source / "manifest.json").read_text())
    shared = {k: manifest[k] for k in MANIFEST if k in manifest}
    shared.update(source_run=source.name, lab_commit=manifest["lab"]["commit"],
                  lab_uncommitted_changes=manifest["lab"]["dirty"],
                  varselio_commit=manifest["varselio"]["commit"])
    steps = []
    for call in calls:
        step = {k: call[k] for k in CALL}
        if not call["executed"]:
            step["hold_reason"] = runner.reason_of(call["verdict"])
        steps.append(step)

    target.mkdir(parents=True, exist_ok=True)
    (target / "manifest.json").write_text(json.dumps(shared, indent=2) + "\n")
    (target / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (target / "tool_calls.jsonl").write_text("".join(json.dumps(s) + "\n" for s in steps))
    (target / "summary.json").write_text(json.dumps(runner.summarise(rows), indent=2) + "\n")
    (target / "summary.md").write_text(runner.side_by_side(rows).lstrip())
    print(f"{len(rows)} runs, {len(steps)} tool calls -> {target}")


if __name__ == "__main__":
    main()
