#!/usr/bin/env python3
"""Build a reproducible evidence inventory for all Business Process Task records.

This is an inventory aid, not a performer adjudicator. It never infers an
Actor or Role from responsibility prose, parent relationships, or examples.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
ENTITY_ROOT = ROOT / "entities" / "v1-alpha"
EXCLUDED_PARTS = {"research", "candidates", "retired"}


def iter_entity_files(root: Path):
    for path in sorted(root.rglob("*.yaml")):
        if EXCLUDED_PARTS.intersection(path.parts) or path.name == "manifest.yaml":
            continue
        yield path


def load_entities(root: Path, entity_type: str) -> dict[str, tuple[Path, dict[str, Any]]]:
    found: dict[str, tuple[Path, dict[str, Any]]] = {}
    for path in iter_entity_files(root):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"{path}: YAML parse failed: {exc}") from exc
        if not isinstance(data, dict) or data.get("type") != entity_type:
            continue
        entity_id = data.get("id")
        if not isinstance(entity_id, str) or not entity_id:
            raise ValueError(f"{path}: {entity_type} record has no string id")
        if entity_id in found:
            raise ValueError(f"duplicate {entity_type} id {entity_id}: {found[entity_id][0]} and {path}")
        found[entity_id] = (path, data)
    return found


def classify_source(source: Any, claim: Any) -> str:
    source_text = str(source or "")
    claim_text = str(claim or "").lower()
    if source_text.startswith("processes:activity-"):
        return "parent_activity_context_not_performer_evidence"
    if source_text == "CR-BP-102" or "decomposition pattern" in claim_text or "decompose_l4.py" in claim_text:
        return "generated_decomposition_not_performer_evidence"
    return "non_catalogue_source_requires_human_adjudication"


def build_inventory(root: Path = ENTITY_ROOT, source_commit: str | None = None) -> dict[str, Any]:
    tasks = load_entities(root, "Task")
    activities = load_entities(root, "Activity")
    processes = load_entities(root, "Process")
    rows: list[dict[str, Any]] = []
    relationship_count = 0
    evidence_classes: Counter[str] = Counter()
    responsibility_counts: Counter[str] = Counter()
    lifecycle_counts: Counter[str] = Counter()
    worked_examples = 0
    orphan_activity_refs = 0
    unresolved_process_refs = 0

    for task_id, (path, task) in sorted(tasks.items()):
        activity_id = task.get("belongs_to_activity")
        activity_entry = activities.get(activity_id) if isinstance(activity_id, str) else None
        if activity_id and activity_entry is None:
            orphan_activity_refs += 1
        activity = activity_entry[1] if activity_entry else {}
        process_id = activity.get("belongs_to_business_process")
        if process_id and process_id not in processes:
            unresolved_process_refs += 1

        evidence = task.get("evidence") or []
        if not isinstance(evidence, list):
            raise ValueError(f"{path}: evidence must be an array when present")
        evidence_rows = []
        for item in evidence:
            if not isinstance(item, dict):
                raise ValueError(f"{path}: evidence entries must be objects")
            classification = classify_source(item.get("source"), item.get("claim"))
            evidence_classes[classification] += 1
            evidence_rows.append({
                "source": item.get("source"),
                "strength": item.get("strength"),
                "classification": classification,
            })

        relationships = task.get("relationships") or []
        if not isinstance(relationships, list):
            raise ValueError(f"{path}: relationships must be an array when present")
        performs = [rel for rel in relationships
                    if isinstance(rel, dict) and rel.get("relationship_type") == "performs"]
        relationship_count += len(performs)
        responsibility = task.get("responsibility")
        if isinstance(responsibility, str) and responsibility.strip():
            responsibility_counts[responsibility.strip()] += 1
        lifecycle = str(task.get("lifecycle_status", "unspecified"))
        lifecycle_counts[lifecycle] += 1
        example = task.get("worked_example")
        if isinstance(example, dict):
            worked_examples += 1

        rows.append({
            "task_id": task_id,
            "task_path": path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix(),
            "task_name": task.get("name"),
            "task_lifecycle_status": lifecycle,
            "activity_id": activity_id,
            "activity_path": activity_entry[0].relative_to(ROOT).as_posix() if activity_entry and activity_entry[0].is_relative_to(ROOT) else None,
            "process_id": process_id,
            "responsibility": responsibility,
            "evidence": evidence_rows,
            "worked_example_present": isinstance(example, dict),
            "worked_example_agent_type": example.get("agent_type") if isinstance(example, dict) else None,
            "existing_performs_relationship_count": len(performs),
            "performer_disposition": "manual_adjudication_required" if performs else "deferred_no_performer_assertion",
        })

    summary = {
        "task_count": len(rows),
        "tasks_by_lifecycle_status": dict(sorted(lifecycle_counts.items())),
        "tasks_with_worked_example": worked_examples,
        "tasks_with_existing_performs_relationship": sum(
            row["existing_performs_relationship_count"] > 0 for row in rows
        ),
        "performs_relationship_count": relationship_count,
        "tasks_with_missing_activity_reference": orphan_activity_refs,
        "tasks_with_unresolved_parent_process_reference": unresolved_process_refs,
        "responsibility_label_counts": dict(sorted(responsibility_counts.items())),
        "evidence_source_classification_counts": dict(sorted(evidence_classes.items())),
    }
    return {
        "inventory_version": "1.0.0",
        "source_commit": source_commit or os.environ.get("TASK_INVENTORY_SOURCE_COMMIT") or os.environ.get("GITHUB_SHA", "unspecified"),
        "source_root": "entities/v1-alpha/",
        "summary": summary,
        "limitations": [
            "This inventory is a discovery aid, not an adjudication or performer qualification.",
            "Responsibility labels, parent Activity context, generated decomposition evidence and worked examples do not establish actual execution.",
            "Non-catalogue source references require human review of their provenance and scope; their presence or E1 strength does not establish actual execution or qualify a performer assertion.",
            "No Actor or Role identifiers are inferred or generated.",
            "No Task, Activity, Process, Actor or Role lifecycle is changed.",
        ],
        "records": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, required=True, help="Output JSON inventory path")
    parser.add_argument("--csv", type=Path, required=True, help="Output flattened CSV path")
    args = parser.parse_args()

    inventory = build_inventory()
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fields = [
        "task_id", "task_path", "task_name", "task_lifecycle_status",
        "activity_id", "activity_path", "process_id", "responsibility",
        "evidence", "worked_example_present", "worked_example_agent_type",
        "existing_performs_relationship_count", "performer_disposition",
    ]
    with args.csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in inventory["records"]:
            flat = dict(row)
            flat["evidence"] = json.dumps(row["evidence"], ensure_ascii=False, separators=(",", ":"))
            writer.writerow(flat)

    print("Task performer evidence inventory")
    print(json.dumps(inventory["summary"], indent=2, sort_keys=True))
    print(f"JSON: {args.json}")
    print(f"CSV: {args.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
