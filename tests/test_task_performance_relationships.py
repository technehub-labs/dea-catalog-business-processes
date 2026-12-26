from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest
from jsonschema import Draft7Validator

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "check_task_performance_relationships",
    ROOT / "scripts" / "check_task_performance_relationships.py",
)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def test_pinned_snapshots_are_complete_and_namespaced():
    actors, roles = module.verify_reference_pins()
    assert len(actors) == 9
    assert len(roles) == 1252
    assert all(key.startswith("actors:actor-") for key in actors)
    assert all(key.startswith("roles:role-") for key in roles)


def test_actor_and_role_performance_are_valid():
    actors = {"actors:actor-test": {"type": "Actor", "lifecycle_status": "active"}}
    roles = {"roles:role-test": {"lifecycle_status": "active"}}
    task = {"id": "processes:task-test", "lifecycle_status": "candidate"}
    for source in ("actors:actor-test", "roles:role-test"):
        rel = {"relationship_type": "performs", "source_id": source, "target_id": task["id"], "status": "proposed"}
        assert module.validate_relationship(task, rel, actors, roles) == []


@pytest.mark.parametrize("field", ["actor_refs", "role_refs", "owner", "stakeholders"])
def test_task_schema_rejects_performer_or_ownership_shortcuts(field):
    schema = json.loads((ROOT / "schemas/entities/task.schema.json").read_text(encoding="utf-8"))
    schema["properties"]["test_required"] = {"type": "string"}
    record = {"test_required": "ok", field: ["actors:actor-test"] if field.endswith("_refs") or field == "stakeholders" else "actors:actor-test"}
    errors = list(Draft7Validator(schema).iter_errors(record))
    assert any(field in error.message or "Additional properties" in error.message for error in errors)


def test_responsibility_text_is_not_a_performer_assertion():
    task = {"id": "processes:task-test", "lifecycle_status": "candidate", "responsibility": "intake custodian"}
    actors = {"actors:actor-test": {"type": "Actor", "lifecycle_status": "active"}}
    findings, count = module.evaluate([(Path("fixture.yaml"), task)], actors, {})
    assert findings == []
    assert count == 0


def test_active_relationship_requires_active_task_and_source():
    task = {"id": "processes:task-test", "lifecycle_status": "candidate"}
    rel = {"relationship_type": "performs", "source_id": "actors:actor-test", "target_id": task["id"], "status": "active"}
    actors = {"actors:actor-test": {"type": "Actor", "lifecycle_status": "active"}}
    assert any("active Task endpoint" in f for f in module.validate_relationship(task, rel, actors, {}))

def test_task_schema_embeds_the_vendored_metamodel_relationship_contract():
    task_schema = json.loads((ROOT / "schemas/entities/task.schema.json").read_text(encoding="utf-8"))
    vendored = json.loads((ROOT / "schemas/relationships/relationship-instance.json").read_text(encoding="utf-8"))
    for key in ("$schema", "$id", "metamodel_version"):
        vendored.pop(key, None)
    assert task_schema["definitions"]["relationshipInstance"] == vendored
    pins = json.loads((ROOT / "governance/task-performance-reference-pins.json").read_text(encoding="utf-8"))
    assert pins["metamodel"]["commit"] == "184912d2a083cadc4f0e6acd18b10097cf5435f5"
