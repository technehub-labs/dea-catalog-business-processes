from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "build_task_performer_context_review",
    ROOT / "scripts" / "build_task_performer_context_review.py",
)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def write_yaml(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def build_sample_tree(root: Path):
    """One Process, one Activity, two Tasks mirroring the CR-BP-102 pattern."""
    write_yaml(root / "process.yaml", {
        "id": "processes:process-test", "type": "Process", "name": "Test Process",
        "lifecycle_status": "candidate",
    })
    write_yaml(root / "activity.yaml", {
        "id": "processes:activity-test", "type": "Activity", "name": "Test Activity",
        "belongs_to_business_process": "processes:process-test",
        "lifecycle_status": "candidate",
    })
    write_yaml(root / "task-intake.yaml", {
        "id": "processes:task-test-intake", "type": "Task",
        "belongs_to_activity": "processes:activity-test",
        "lifecycle_status": "candidate",
        "responsibility": "intake custodian",
        "evidence": [
            {"source": "processes:activity-test", "claim": "Parent Activity cohesion rationale", "strength": "E3"},
            {"source": "CR-BP-102", "claim": "Generated decomposition pattern", "strength": "E2"},
        ],
        "worked_example": {"agent_type": "human", "narrative": "Illustrative only"},
    })
    write_yaml(root / "task-record.yaml", {
        "id": "processes:task-test-record", "type": "Task",
        "belongs_to_activity": "processes:activity-test",
        "lifecycle_status": "candidate",
        "responsibility": "records custodian",
        "evidence": [
            {"source": "processes:activity-test", "claim": "Parent Activity cohesion rationale", "strength": "E3"},
            {"source": "CR-BP-102", "claim": "Generated decomposition pattern", "strength": "E2"},
            {"source": "UK Companies Act 2006 Part 2", "claim": "Statutory context for the task.", "strength": "E1"},
        ],
        "worked_example": {"agent_type": "human", "narrative": "Illustrative only"},
    })


def test_activity_rollup_aggregates_context_without_inferring_performers(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    build_sample_tree(root)

    register = module.build_context_review(root, source_commit="test-commit")

    assert register["source_commit"] == "test-commit"
    assert register["summary"]["task_count"] == 2
    assert register["summary"]["activity_count"] == 1
    assert register["summary"]["process_count"] == 1
    assert register["summary"]["existing_performs_relationship_count"] == 0
    assert register["summary"]["tasks_with_unresolved_activity_reference"] == 0
    assert register["summary"]["tasks_with_unresolved_process_reference"] == 0

    activity = register["activities"][0]
    assert activity["activity_id"] == "processes:activity-test"
    assert activity["activity_name"] == "Test Activity"
    assert activity["process_id"] == "processes:process-test"
    assert activity["process_name"] == "Test Process"
    assert activity["task_count"] == 2
    assert activity["task_ids"] == ["processes:task-test-intake", "processes:task-test-record"]
    assert activity["responsibility_label_counts"] == {
        "intake custodian": 1, "records custodian": 1,
    }
    assert activity["evidence_classification_counts"] == {
        "parent_activity_context_not_performer_evidence": 2,
        "generated_decomposition_not_performer_evidence": 2,
        "non_catalogue_source_requires_human_adjudication": 1,
    }
    # The statutory reference is surfaced for provenance review, not treated
    # as performer evidence.
    assert activity["non_catalogue_sources"] == [
        {"source": "UK Companies Act 2006 Part 2", "task_count": 1},
    ]
    assert activity["worked_example_agent_type_counts"] == {"human": 2}
    assert activity["existing_performs_relationship_count"] == 0
    assert activity["task_disposition_counts"] == {"deferred_no_performer_assertion": 2}
    assert activity["review_disposition"] == "deferred_missing_execution_evidence"

    process = register["processes"][0]
    assert process["process_id"] == "processes:process-test"
    assert process["activity_count"] == 1
    assert process["task_count"] == 2
    assert process["review_disposition"] == "deferred_missing_execution_evidence"

    assert register["summary"]["activities_with_non_catalogue_sources"] == 1
    assert register["summary"]["processes_with_non_catalogue_sources"] == 1
    assert register["summary"]["distinct_non_catalogue_source_count"] == 1


def test_no_actor_or_role_identifiers_are_inferred(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    build_sample_tree(root)

    register = module.build_context_review(root)
    payload = json.dumps(register)
    assert "actors:" not in payload
    assert "roles:" not in payload
    # Every context keeps the initial deferred disposition; the generator
    # never emits qualified/rejected/blocked outcomes.
    emitted = {
        record["review_disposition"]
        for record in register["activities"] + register["processes"]
    }
    assert emitted == {"deferred_missing_execution_evidence"}


def test_existing_performs_relationship_surfaces_for_adjudication(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    build_sample_tree(root)
    write_yaml(root / "task-performs.yaml", {
        "id": "processes:task-test-performs", "type": "Task",
        "belongs_to_activity": "processes:activity-test",
        "lifecycle_status": "candidate",
        "relationships": [{
            "relationship_type": "performs",
            "source_id": "actors:actor-example",
            "target_id": "processes:task-test-performs",
            "direction": "source-to-target",
        }],
    })

    register = module.build_context_review(root)
    activity = register["activities"][0]
    assert activity["task_count"] == 3
    assert activity["existing_performs_relationship_count"] == 1
    assert activity["task_disposition_counts"] == {
        "deferred_no_performer_assertion": 2,
        "manual_adjudication_required": 1,
    }
    # An existing assertion flags human adjudication; it does not qualify the
    # context and the generator still emits only the deferred disposition.
    assert activity["review_disposition"] == "deferred_missing_execution_evidence"
    assert register["summary"]["existing_performs_relationship_count"] == 1


def test_zero_task_activity_and_zero_activity_process_are_listed(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    write_yaml(root / "process.yaml", {
        "id": "processes:process-empty", "type": "Process",
        "lifecycle_status": "candidate",
    })
    write_yaml(root / "activity.yaml", {
        "id": "processes:activity-empty", "type": "Activity",
        "belongs_to_business_process": "processes:process-empty",
        "lifecycle_status": "candidate",
    })

    register = module.build_context_review(root)
    assert register["summary"]["task_count"] == 0
    assert register["summary"]["activities_without_tasks"] == 1
    activity = register["activities"][0]
    assert activity["task_count"] == 0
    assert activity["task_ids"] == []
    process = register["processes"][0]
    assert process["activity_count"] == 0
    assert process["task_count"] == 0


def test_unresolved_activity_reference_is_flagged_not_dropped(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    write_yaml(root / "task.yaml", {
        "id": "processes:task-orphan", "type": "Task",
        "belongs_to_activity": "processes:activity-missing",
        "lifecycle_status": "candidate",
    })

    register = module.build_context_review(root)
    assert register["summary"]["tasks_with_unresolved_activity_reference"] == 1
    flagged = [r for r in register["activities"] if r.get("activity_reference_unresolved")]
    assert len(flagged) == 1
    assert flagged[0]["activity_id"] == "processes:activity-missing"
    assert flagged[0]["task_count"] == 1
    assert flagged[0]["task_ids"] == ["processes:task-orphan"]


def test_process_rollup_groups_multiple_activities(tmp_path):
    root = tmp_path / "entities" / "v1-alpha"
    write_yaml(root / "process.yaml", {
        "id": "processes:process-multi", "type": "Process",
        "lifecycle_status": "candidate",
    })
    for suffix in ("a", "b"):
        write_yaml(root / f"activity-{suffix}.yaml", {
            "id": f"processes:activity-{suffix}", "type": "Activity",
            "belongs_to_business_process": "processes:process-multi",
            "lifecycle_status": "candidate",
        })
        write_yaml(root / f"task-{suffix}.yaml", {
            "id": f"processes:task-{suffix}", "type": "Task",
            "belongs_to_activity": f"processes:activity-{suffix}",
            "lifecycle_status": "candidate",
        })

    register = module.build_context_review(root)
    assert register["summary"]["activity_count"] == 2
    assert register["summary"]["process_count"] == 1
    process = register["processes"][0]
    assert process["activity_count"] == 2
    assert process["activity_ids"] == ["processes:activity-a", "processes:activity-b"]
    assert process["task_count"] == 2
