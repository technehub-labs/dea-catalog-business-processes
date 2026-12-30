#!/usr/bin/env python3
"""Build the Activity/Process-level evidence review register for issue #271.

This is the next adjudication-tranche aid on top of the Task-level inventory
produced by ``scripts/build_task_performer_evidence_inventory.py`` (PR #273).
It rolls the 2,900-Task discovery baseline up to the 580 parent Activity and
144 parent Process context level so reviewers can establish source provenance
and hunt for attributable operational execution evidence per context.

It is a review register generator, not a performer adjudicator. It never
infers an Actor or Role from responsibility prose, owner labels, parent
relationships, normative/domain sources, or worked examples, and it never
qualifies a ``dea:performs`` assertion.

Review disposition vocabulary (human-owned; this generator only ever emits
the initial deferred value):

- ``deferred_missing_execution_evidence``: initial value for every context;
  no attributable operational execution evidence reviewed yet.
- ``qualified``: reserved for the governed adjudication tranche; never
  emitted by this script.
- ``rejected_non_performance``: reserved; never emitted by this script.
- ``blocked_actor_role_admission``: reserved; never emitted by this script.
- ``blocked_endpoint_lifecycle``: reserved; never emitted by this script.

Qualification decisions are recorded through the governed adjudication
process (evidence register, decision record, accountable approval), not by
editing this generator's output.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ENTITY_ROOT = ROOT / "entities" / "v1-alpha"
INVENTORY_MODULE_PATH = ROOT / "scripts" / "build_task_performer_evidence_inventory.py"

SPEC = importlib.util.spec_from_file_location(
    "build_task_performer_evidence_inventory", INVENTORY_MODULE_PATH
)
inventory_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(inventory_module)

INITIAL_REVIEW_DISPOSITION = "deferred_missing_execution_evidence"
REVIEW_DISPOSITION_BASIS = (
    "Initial generator-assigned disposition. No attributable operational "
    "execution evidence (approved operating procedures with accountable role "
    "assignments, execution/audit records, case records or system logs) has "
    "been traced to the specific Tasks in this context. Normative/domain "
    "sources, parent-Activity rationale, generated decomposition evidence, "
    "responsibility labels, owner labels and worked examples are context, "
    "not performer evidence."
)

NON_CATALOGUE_CLASS = "non_catalogue_source_requires_human_adjudication"


def _relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()


def _json_blob(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def build_context_review(
    root: Path = ENTITY_ROOT, source_commit: str | None = None
) -> dict[str, Any]:
    inventory = inventory_module.build_inventory(root, source_commit)
    activities = inventory_module.load_entities(root, "Activity")
    processes = inventory_module.load_entities(root, "Process")

    # ------------------------------------------------------------------
    # Activity-level rollup
    # ------------------------------------------------------------------
    activity_buckets: dict[str, list[dict[str, Any]]] = {}
    unresolved_activity_tasks = 0
    for row in inventory["records"]:
        activity_id = row["activity_id"]
        if not isinstance(activity_id, str) or activity_id not in activities:
            unresolved_activity_tasks += 1
        key = activity_id if isinstance(activity_id, str) and activity_id else "(missing-activity-reference)"
        activity_buckets.setdefault(key, []).append(row)

    activity_records: list[dict[str, Any]] = []
    for activity_id, (path, activity) in sorted(activities.items()):
        rows = activity_buckets.get(activity_id, [])
        activity_records.append(_build_activity_record(activity_id, path, activity, rows, processes))

    # Tasks pointing at Activity ids that do not resolve get an explicit
    # flagged group so no Task silently disappears from the register.
    for key, rows in sorted(activity_buckets.items()):
        if key in activities:
            continue
        activity_records.append({
            "activity_id": None if key == "(missing-activity-reference)" else key,
            "activity_path": None,
            "activity_name": None,
            "activity_lifecycle_status": None,
            "activity_reference_unresolved": True,
            "process_id": None,
            "process_name": None,
            "process_lifecycle_status": None,
            "process_reference_unresolved": True,
            "task_count": len(rows),
            "task_ids": [row["task_id"] for row in rows],
            "responsibility_label_counts": dict(sorted(Counter(
                row["responsibility"] for row in rows if row["responsibility"]
            ).items())),
            "evidence_classification_counts": _classification_counts(rows),
            "non_catalogue_sources": _non_catalogue_sources(rows),
            "worked_example_agent_type_counts": _agent_type_counts(rows),
            "existing_performs_relationship_count": sum(
                row["existing_performs_relationship_count"] for row in rows
            ),
            "task_disposition_counts": dict(sorted(Counter(
                row["performer_disposition"] for row in rows
            ).items())),
            "review_disposition": INITIAL_REVIEW_DISPOSITION,
            "review_disposition_basis": REVIEW_DISPOSITION_BASIS,
        })

    # ------------------------------------------------------------------
    # Process-level rollup
    # ------------------------------------------------------------------
    process_buckets: dict[str, list[dict[str, Any]]] = {}
    unresolved_process_tasks = 0
    for row in inventory["records"]:
        process_id = row["process_id"]
        if not isinstance(process_id, str) or process_id not in processes:
            unresolved_process_tasks += 1
        key = process_id if isinstance(process_id, str) and process_id else "(missing-process-reference)"
        process_buckets.setdefault(key, []).append(row)

    process_records: list[dict[str, Any]] = []
    for process_id, (path, process) in sorted(processes.items()):
        rows = process_buckets.get(process_id, [])
        activity_ids = sorted({row["activity_id"] for row in rows if row["activity_id"] in activities})
        process_records.append({
            "process_id": process_id,
            "process_path": _relative(path),
            "process_name": process.get("name"),
            "process_lifecycle_status": str(process.get("lifecycle_status", "unspecified")),
            "process_reference_unresolved": False,
            "activity_count": len(activity_ids),
            "activity_ids": activity_ids,
            "task_count": len(rows),
            "evidence_classification_counts": _classification_counts(rows),
            "non_catalogue_sources": _non_catalogue_sources(rows),
            "existing_performs_relationship_count": sum(
                row["existing_performs_relationship_count"] for row in rows
            ),
            "task_disposition_counts": dict(sorted(Counter(
                row["performer_disposition"] for row in rows
            ).items())),
            "review_disposition": INITIAL_REVIEW_DISPOSITION,
            "review_disposition_basis": REVIEW_DISPOSITION_BASIS,
        })

    for key, rows in sorted(process_buckets.items()):
        if key in processes:
            continue
        process_records.append({
            "process_id": None if key == "(missing-process-reference)" else key,
            "process_path": None,
            "process_name": None,
            "process_lifecycle_status": None,
            "process_reference_unresolved": True,
            "activity_count": 0,
            "activity_ids": [],
            "task_count": len(rows),
            "evidence_classification_counts": _classification_counts(rows),
            "non_catalogue_sources": _non_catalogue_sources(rows),
            "existing_performs_relationship_count": sum(
                row["existing_performs_relationship_count"] for row in rows
            ),
            "task_disposition_counts": dict(sorted(Counter(
                row["performer_disposition"] for row in rows
            ).items())),
            "review_disposition": INITIAL_REVIEW_DISPOSITION,
            "review_disposition_basis": REVIEW_DISPOSITION_BASIS,
        })

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    all_rows = inventory["records"]
    distinct_non_catalogue = {
        item["source"]
        for record in activity_records
        for item in record["non_catalogue_sources"]
    }
    summary = {
        "task_count": len(all_rows),
        "activity_count": len(activity_records),
        "process_count": len(process_records),
        "activities_with_tasks": sum(1 for r in activity_records if r["task_count"] > 0),
        "activities_without_tasks": sum(1 for r in activity_records if r["task_count"] == 0),
        "activities_with_unresolved_reference": sum(
            1 for r in activity_records if r.get("activity_reference_unresolved")
        ),
        "processes_with_unresolved_reference": sum(
            1 for r in process_records if r.get("process_reference_unresolved")
        ),
        "tasks_with_unresolved_activity_reference": unresolved_activity_tasks,
        "tasks_with_unresolved_process_reference": unresolved_process_tasks,
        "activities_with_non_catalogue_sources": sum(
            1 for r in activity_records if r["non_catalogue_sources"]
        ),
        "processes_with_non_catalogue_sources": sum(
            1 for r in process_records if r["non_catalogue_sources"]
        ),
        "distinct_non_catalogue_source_count": len(distinct_non_catalogue),
        "evidence_classification_counts": dict(sorted(Counter(
            item["classification"]
            for row in all_rows
            for item in row["evidence"]
        ).items())),
        "existing_performs_relationship_count": sum(
            row["existing_performs_relationship_count"] for row in all_rows
        ),
        "activity_review_disposition_counts": dict(sorted(Counter(
            r["review_disposition"] for r in activity_records
        ).items())),
        "process_review_disposition_counts": dict(sorted(Counter(
            r["review_disposition"] for r in process_records
        ).items())),
        "task_disposition_counts": dict(sorted(Counter(
            row["performer_disposition"] for row in all_rows
        ).items())),
    }

    return {
        "register_version": "1.0.0",
        "generated_from_inventory_version": inventory["inventory_version"],
        "source_commit": inventory["source_commit"],
        "source_root": inventory["source_root"],
        "summary": summary,
        "limitations": [
            "This register is a discovery and review aid, not an adjudication or performer qualification.",
            "Responsibility labels, owner labels, parent Activity context, generated decomposition evidence, normative/domain sources and worked examples do not establish actual execution.",
            "Non-catalogue source references (legislation, governance codes, standards, frameworks, methodologies, benchmarks) require human review of provenance and scope; their presence or E1 strength does not establish actual execution or qualify a performer assertion.",
            "Only independently attributable operational evidence (approved operating procedures with accountable role assignments, execution/audit records, case records, system logs) traced to the specific Task can advance a candidate assertion, subject to canonical Actor/Role identity resolution, endpoint lifecycle eligibility and accountable approval.",
            "No Actor or Role identifiers are inferred or generated; Actor and Role remain distinct (Actor-to-Role fulfilment is dea:fulfills).",
            "No Task, Activity, Process, Actor or Role lifecycle is changed, and no Task-to-Activity-to-Process-to-ValueStream performer propagation is performed or implied.",
            "Every context carries the initial disposition deferred_missing_execution_evidence; qualified, rejected and blocked dispositions are human-owned and are never emitted by this generator.",
        ],
        "activities": activity_records,
        "processes": process_records,
    }


def _classification_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return dict(sorted(Counter(
        item["classification"] for row in rows for item in row["evidence"]
    ).items()))


def _non_catalogue_sources(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: Counter[str] = Counter()
    for row in rows:
        seen_in_row = {
            item["source"] for item in row["evidence"]
            if item["classification"] == NON_CATALOGUE_CLASS and item["source"]
        }
        for source in seen_in_row:
            counts[str(source)] += 1
    return [
        {"source": source, "task_count": count}
        for source, count in sorted(counts.items())
    ]


def _agent_type_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    return dict(sorted(Counter(
        str(row["worked_example_agent_type"])
        for row in rows
        if row["worked_example_present"] and row["worked_example_agent_type"]
    ).items()))


def _build_activity_record(
    activity_id: str,
    path: Path,
    activity: dict[str, Any],
    rows: list[dict[str, Any]],
    processes: dict[str, tuple[Path, dict[str, Any]]],
) -> dict[str, Any]:
    process_id = activity.get("belongs_to_business_process")
    process_entry = processes.get(process_id) if isinstance(process_id, str) else None
    process = process_entry[1] if process_entry else {}
    return {
        "activity_id": activity_id,
        "activity_path": _relative(path),
        "activity_name": activity.get("name"),
        "activity_lifecycle_status": str(activity.get("lifecycle_status", "unspecified")),
        "activity_reference_unresolved": False,
        "process_id": process_id if isinstance(process_id, str) else None,
        "process_name": process.get("name"),
        "process_lifecycle_status": (
            str(process.get("lifecycle_status", "unspecified")) if process_entry else None
        ),
        "process_reference_unresolved": process_entry is None,
        "task_count": len(rows),
        "task_ids": [row["task_id"] for row in rows],
        "responsibility_label_counts": dict(sorted(Counter(
            row["responsibility"] for row in rows if row["responsibility"]
        ).items())),
        "evidence_classification_counts": _classification_counts(rows),
        "non_catalogue_sources": _non_catalogue_sources(rows),
        "worked_example_agent_type_counts": _agent_type_counts(rows),
        "existing_performs_relationship_count": sum(
            row["existing_performs_relationship_count"] for row in rows
        ),
        "task_disposition_counts": dict(sorted(Counter(
            row["performer_disposition"] for row in rows
        ).items())),
        "review_disposition": INITIAL_REVIEW_DISPOSITION,
        "review_disposition_basis": REVIEW_DISPOSITION_BASIS,
    }


ACTIVITY_CSV_FIELDS = [
    "activity_id", "activity_path", "activity_name", "activity_lifecycle_status",
    "activity_reference_unresolved", "process_id", "process_name",
    "process_lifecycle_status", "process_reference_unresolved", "task_count",
    "responsibility_label_counts", "evidence_classification_counts",
    "non_catalogue_source_count", "non_catalogue_sources",
    "worked_example_agent_type_counts", "existing_performs_relationship_count",
    "task_disposition_counts", "review_disposition",
]

PROCESS_CSV_FIELDS = [
    "process_id", "process_path", "process_name", "process_lifecycle_status",
    "process_reference_unresolved", "activity_count", "task_count",
    "evidence_classification_counts", "non_catalogue_source_count",
    "non_catalogue_sources", "existing_performs_relationship_count",
    "task_disposition_counts", "review_disposition",
]


def _flatten_activity(record: dict[str, Any]) -> dict[str, Any]:
    flat = {key: record.get(key) for key in ACTIVITY_CSV_FIELDS}
    for key in ("responsibility_label_counts", "evidence_classification_counts",
                "non_catalogue_sources", "worked_example_agent_type_counts",
                "task_disposition_counts"):
        flat[key] = _json_blob(flat[key])
    flat["non_catalogue_source_count"] = len(record["non_catalogue_sources"])
    return flat


def _flatten_process(record: dict[str, Any]) -> dict[str, Any]:
    flat = {key: record.get(key) for key in PROCESS_CSV_FIELDS}
    for key in ("evidence_classification_counts", "non_catalogue_sources",
                "task_disposition_counts"):
        flat[key] = _json_blob(flat[key])
    flat["non_catalogue_source_count"] = len(record["non_catalogue_sources"])
    return flat


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, required=True, help="Output JSON register path")
    parser.add_argument("--csv", type=Path, required=True, help="Output Activity-level CSV path")
    parser.add_argument("--process-csv", type=Path, default=None,
                        help="Optional Process-level CSV path")
    args = parser.parse_args()

    register = build_context_review()
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(
        json.dumps(register, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    with args.csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=ACTIVITY_CSV_FIELDS)
        writer.writeheader()
        for record in register["activities"]:
            writer.writerow(_flatten_activity(record))

    if args.process_csv is not None:
        args.process_csv.parent.mkdir(parents=True, exist_ok=True)
        with args.process_csv.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=PROCESS_CSV_FIELDS)
            writer.writeheader()
            for record in register["processes"]:
                writer.writerow(_flatten_process(record))

    print("Task performer context review register (issue #271)")
    print(json.dumps(register["summary"], indent=2, sort_keys=True))
    print(f"JSON: {args.json}")
    print(f"Activity CSV: {args.csv}")
    if args.process_csv is not None:
        print(f"Process CSV: {args.process_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
