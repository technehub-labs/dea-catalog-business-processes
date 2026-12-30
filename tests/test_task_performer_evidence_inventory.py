from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "build_task_performer_evidence_inventory",
    ROOT / "scripts" / "build_task_performer_evidence_inventory.py",
)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def write_yaml(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def test_inventory_preserves_hierarchy_and_does_not_infer_performers(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    write_yaml(root / "process.yaml", {
        "id": "processes:process-test", "type": "Process", "lifecycle_status": "candidate"
    })
    # Catalogue manifests may carry an entity-like type/id but are not entity records.
    write_yaml(root / "domain" / "manifest.yaml", {
        "id": "processes:process-test", "type": "Process", "lifecycle_status": "candidate"
    })
    write_yaml(root / "activity.yaml", {
        "id": "processes:activity-test", "type": "Activity",
        "belongs_to_business_process": "processes:process-test",
        "lifecycle_status": "candidate",
    })
    write_yaml(root / "task.yaml", {
        "id": "processes:task-test", "type": "Task",
        "belongs_to_activity": "processes:activity-test",
        "lifecycle_status": "candidate",
        "responsibility": "intake custodian",
        "evidence": [
            {"source": "processes:activity-test", "claim": "Parent Activity cohesion rationale", "strength": "E3"},
            {"source": "CR-BP-102", "claim": "Generated decomposition pattern", "strength": "E2"},
        ],
        "worked_example": {"agent_type": "human", "narrative": "Illustrative only"},
    })

    report = module.build_inventory(root, source_commit="test-commit")
    row = report["records"][0]
    assert report["source_commit"] == "test-commit"
    assert report["summary"]["task_count"] == 1
    assert report["summary"]["tasks_by_lifecycle_status"] == {"candidate": 1}
    assert report["summary"]["performs_relationship_count"] == 0
    assert row["activity_id"] == "processes:activity-test"
    assert row["process_id"] == "processes:process-test"
    assert row["responsibility"] == "intake custodian"
    assert row["worked_example_present"] is True
    assert row["performer_disposition"] == "deferred_no_performer_assertion"
    assert [item["classification"] for item in row["evidence"]] == [
        "parent_activity_context_not_performer_evidence",
        "generated_decomposition_not_performer_evidence",
    ]


def test_inventory_marks_unknown_sources_for_human_review(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    write_yaml(root / "task.yaml", {
        "id": "processes:task-independent", "type": "Task",
        "evidence": [{"source": "evidence:record-1", "claim": "Operational execution log", "strength": "E1"}],
    })
    report = module.build_inventory(root)
    assert report["records"][0]["evidence"][0]["classification"] == "non_catalogue_source_requires_human_adjudication"
    assert report["records"][0]["performer_disposition"] == "deferred_no_performer_assertion"


def test_inventory_rejects_malformed_yaml_and_duplicate_ids(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    write_yaml(root / "one.yaml", {"id": "processes:task-dup", "type": "Task"})
    write_yaml(root / "two.yaml", {"id": "processes:task-dup", "type": "Task"})
    try:
        module.build_inventory(root)
    except ValueError as exc:
        assert "duplicate Task id" in str(exc)
    else:
        raise AssertionError("duplicate Task IDs must fail the inventory")


def test_normative_reference_is_not_labelled_as_independent_performer_evidence(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    write_yaml(root / "task.yaml", {
        "id": "processes:task-normative-reference", "type": "Task",
        "evidence": [{
            "source": "UK Companies Act 2006 Part 2",
            "claim": "Statutory formation and commencement provisions grounding the task.",
            "strength": "E1",
        }],
    })
    report = module.build_inventory(root)
    evidence = report["records"][0]["evidence"][0]
    assert evidence["classification"] == "non_catalogue_source_requires_human_adjudication"
    assert report["records"][0]["performer_disposition"] == "deferred_no_performer_assertion"
    assert "actual execution" in report["limitations"][2]
