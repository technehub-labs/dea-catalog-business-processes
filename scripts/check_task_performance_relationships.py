#!/usr/bin/env python3
"""Task performance relationship qualification (CR-BP-246).

Only canonical dea:performs relationship instances are evaluated. The
relationship is stored once on the Task as a source-to-target assertion:
Actor/Role -> Task. Provenance remains optional under CR-MET-026; when an
AI agent is named, the metamodel's verification_status requirement applies.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TASKS = ROOT / "entities" / "v1-alpha"
ACTOR_SNAPSHOT = ROOT / "snapshots" / "task-performance" / "actors.json"
ROLE_SNAPSHOT = ROOT / "snapshots" / "task-performance" / "roles.json"
PINS_PATH = ROOT / "governance" / "task-performance-reference-pins.json"
VENDORED_RELATIONSHIP_SCHEMA = ROOT / "schemas" / "relationships" / "relationship-instance.json"
ALLOWED_STATUS = {"proposed", "planned", "active", "deprecated", "retired"}


def load_snapshot(path: Path, expected_repo: str, expected_commit: str | None = None, expected_count: int | None = None) -> dict[str, dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("source_repository") != expected_repo:
        raise ValueError(f"{path}: unexpected source_repository")
    if expected_commit and payload.get("source_commit") != expected_commit:
        raise ValueError(f"{path}: source_commit does not match the committed reference pin")
    records = payload.get("records")
    if not isinstance(records, list):
        raise ValueError(f"{path}: records must be an array")
    result: dict[str, dict[str, Any]] = {}
    for item in records:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise ValueError(f"{path}: malformed record entry")
        if item["id"] in result:
            raise ValueError(f"{path}: duplicate id {item['id']}")
        result[item["id"]] = item
    if expected_count is not None and len(result) != expected_count:
        raise ValueError(f"{path}: expected {expected_count} records, found {len(result)}")
    return result


def validate_relationship(task: dict[str, Any], rel: Any,
                          actors: dict[str, dict[str, Any]],
                          roles: dict[str, dict[str, Any]]) -> list[str]:
    findings: list[str] = []
    task_id = str(task.get("id", "<missing>"))
    if not isinstance(rel, dict):
        return [f"{task_id}: relationship entry must be an object"]
    if rel.get("relationship_type") != "performs":
        findings.append(f"{task_id}: only relationship_type 'performs' is admitted on Task")
    source_id = rel.get("source_id")
    target_id = rel.get("target_id")
    if target_id != task_id:
        findings.append(f"{task_id}: performs target_id must equal the containing Task id")
    if rel.get("direction", "source-to-target") != "source-to-target":
        findings.append(f"{task_id}: performs direction must be source-to-target")
    if "status" in rel and rel["status"] not in ALLOWED_STATUS:
        findings.append(f"{task_id}: invalid relationship lifecycle status {rel['status']!r}")

    source = None
    if isinstance(source_id, str) and source_id.startswith("actors:actor-"):
        source = actors.get(source_id)
        if source is None:
            findings.append(f"{task_id}: Actor source {source_id!r} is absent from the pinned Actors snapshot")
    elif isinstance(source_id, str) and source_id.startswith("roles:role-"):
        source = roles.get(source_id)
        if source is None:
            findings.append(f"{task_id}: Role source {source_id!r} is absent from the pinned Roles snapshot")
    else:
        findings.append(f"{task_id}: performs source must use actors:actor-* or roles:role-* namespace")

    if source is not None:
        expected_type = "Actor" if source_id.startswith("actors:") else "Role"
        if source.get("type") not in (None, expected_type):
            findings.append(f"{task_id}: source {source_id!r} resolves to {source.get('type')!r}, not {expected_type}")
        if source.get("lifecycle_status") != "active":
            findings.append(f"{task_id}: source {source_id!r} is not active in its pinned catalogue snapshot")

    if rel.get("status") == "active" and task.get("lifecycle_status") != "active":
        findings.append(f"{task_id}: an active performs relationship requires an active Task endpoint")

    provenance = rel.get("provenance")
    if isinstance(provenance, dict) and provenance.get("agent_id") and not provenance.get("verification_status"):
        findings.append(f"{task_id}: AI-asserted provenance requires verification_status under the metamodel contract")
    return findings


def iter_tasks(root: Path = TASKS):
    if not root.exists():
        return
    for path in sorted(root.rglob("*.yaml")):
        if any(part in path.parts for part in ("research", "candidates", "retired")):
            continue
        try:
            import yaml
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict) and data.get("type") == "Task":
            yield path, data


def evaluate(records, actors, roles):
    findings = []
    relationship_count = 0
    for path, task in records:
        relationships = task.get("relationships", [])
        if relationships is None:
            findings.append(f"{path}: relationships must be an array when present")
            continue
        if not isinstance(relationships, list):
            findings.append(f"{path}: relationships must be an array")
            continue
        for rel in relationships:
            relationship_count += 1
            findings.extend(f"{path}: {message}" for message in validate_relationship(task, rel, actors, roles))
        # Legacy scalar performer fields are intentionally not admitted.
        for field in ("actor_refs", "role_refs"):
            if field in task:
                findings.append(f"{path}: '{field}' is not a canonical relationship representation")
    return findings, relationship_count


def verify_reference_pins() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    actors_pin = pins["actors"]
    roles_pin = pins["roles"]
    metamodel_pin = pins["metamodel"]
    if metamodel_pin.get("commit") != "184912d2a083cadc4f0e6acd18b10097cf5435f5":
        raise ValueError("Metamodel pin is not the merged CR-MET-026 contract commit")
    raw = VENDORED_RELATIONSHIP_SCHEMA.read_bytes()
    git_blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\\0" + raw).hexdigest()
    if git_blob != metamodel_pin.get("upstream_git_blob_sha"):
        raise ValueError("Vendored relationship-instance schema does not match its upstream Git blob pin")
    actors = load_snapshot(ACTOR_SNAPSHOT, actors_pin["repository"], actors_pin["commit"], actors_pin["record_count"])
    roles = load_snapshot(ROLE_SNAPSHOT, roles_pin["repository"], roles_pin["commit"], roles_pin["record_count"])
    return actors, roles


def self_test() -> int:
    actors = {"actors:actor-test": {"id": "actors:actor-test", "type": "Actor", "lifecycle_status": "active"}}
    roles = {"roles:role-test": {"id": "roles:role-test", "lifecycle_status": "active"}}
    task = {"id": "processes:task-test", "lifecycle_status": "candidate"}
    valid_actor = {"relationship_type": "performs", "source_id": "actors:actor-test", "target_id": task["id"], "direction": "source-to-target", "status": "proposed"}
    valid_role = {"relationship_type": "performs", "source_id": "roles:role-test", "target_id": task["id"], "status": "proposed"}
    assert validate_relationship(task, valid_actor, actors, roles) == []
    assert validate_relationship(task, valid_role, actors, roles) == []
    cases = [
        ({**valid_actor, "relationship_type": "responsible-for"}, "only relationship_type"),
        ({**valid_actor, "source_id": "actors:actor-missing"}, "absent from"),
        ({**valid_actor, "source_id": "roles:role-test", "target_id": "processes:task-other"}, "target_id"),
        ({**valid_actor, "direction": "target-to-source"}, "direction"),
        ({**valid_actor, "status": "active"}, "active Task endpoint"),
        ({**valid_actor, "source_id": "roles:role-inactive"}, "absent from"),
        ({**valid_actor, "provenance": {"agent_id": "agent:test"}}, "verification_status"),
    ]
    for candidate, expected in cases:
        assert any(expected in item for item in validate_relationship(task, candidate, actors, roles)), candidate
    inactive = {"actors:actor-inactive": {"id": "actors:actor-inactive", "type": "Actor", "lifecycle_status": "candidate"}}
    assert any("not active" in item for item in validate_relationship(task, {**valid_actor, "source_id": "actors:actor-inactive"}, inactive, roles))
    print("self-test PASS: Actor/Role positive; wrong type, namespace, target, direction, lifecycle, active-endpoint and AI provenance negatives")
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    actors, roles = verify_reference_pins()
    records = list(iter_tasks())
    findings, count = evaluate(records, actors, roles)
    print(f"Task performance relationship qualification: {'CONFORMANT' if not findings else 'NON-CONFORMANT'}")
    print(f"Tasks checked: {len(records)}; relationship instances checked: {count}; findings: {len(findings)}")
    for finding in findings:
        print(f"  - {finding}")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
