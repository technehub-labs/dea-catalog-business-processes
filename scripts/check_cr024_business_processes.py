#!/usr/bin/env python3
"""Audit the owner-confirmed CR-024 Business Processes consumer boundary.

This audit deliberately does not rewrite canonical process records. Existing
realizes relationships without a CR-024 catalog_ref envelope are reported as
legacy/unqualified and remain outside CR-024 production-adoption evidence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

import yaml

SOURCE_GLOB = "entities/v1-alpha/**/processes-process-*.yaml"
TARGET_SCOPE = "dea-catalog-business-capabilities"
CATALOG_REF_KEYS = {"catalog", "pinned_version", "entity_id", "lifecycle_status", "role"}
ALLOWED_LIFECYCLES = {"candidate", "admitted", "deprecated", "retired", "superseded"}


def audit(root: Path) -> dict:
    files = sorted(root.glob(SOURCE_GLOB))
    if not files:
        raise ValueError(f"owner-confirmed selector matched no files: {SOURCE_GLOB}")

    counts = {
        "canonical_l2_records": 0,
        "admitted_l2_records": 0,
        "realizes_relationships": 0,
        "cr024_catalog_refs": 0,
        "legacy_unqualified_relationships": 0,
        "ineligible_sources_with_catalog_ref": 0,
    }
    errors: list[str] = []
    legacy: list[dict] = []

    for path in files:
        rel = path.relative_to(root).as_posix()
        try:
            doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            errors.append(f"{rel}: YAML parse error: {exc}")
            continue
        if not isinstance(doc, dict):
            errors.append(f"{rel}: record must be a YAML mapping")
            continue
        if doc.get("type") != "Process":
            errors.append(f"{rel}: selector matched a record whose type is not Process")
            continue
        entity_id = doc.get("id")
        if not isinstance(entity_id, str) or not re.fullmatch(r"processes:[a-z0-9-]+", entity_id):
            errors.append(f"{rel}: id must be a canonical processes: identifier")
            continue
        lifecycle = str(doc.get("lifecycle_status", "")).strip().lower()
        if lifecycle not in ALLOWED_LIFECYCLES:
            errors.append(f"{rel}: missing or unsupported lifecycle_status {lifecycle!r}")
            continue
        counts["canonical_l2_records"] += 1
        if lifecycle == "admitted":
            counts["admitted_l2_records"] += 1

        metadata = doc.get("metadata") if isinstance(doc.get("metadata"), dict) else {}
        has_admission_provenance = (
            isinstance(metadata.get("established_by"), str)
            and bool(metadata["established_by"].strip())
            and isinstance(metadata.get("change_history"), list)
            and any(isinstance(item, dict) and isinstance(item.get("cr"), str) and item["cr"].strip()
                    for item in metadata["change_history"])
        )
        relationships = doc.get("relationships", [])
        if relationships is None:
            relationships = []
        if not isinstance(relationships, list):
            errors.append(f"{rel}: relationships must be a list")
            continue

        for index, relationship in enumerate(relationships):
            if not isinstance(relationship, dict):
                errors.append(f"{rel}: relationships[{index}] must be a mapping")
                continue
            if relationship.get("relationship_type") != "realizes":
                if "catalog_ref" in relationship:
                    errors.append(f"{rel}: catalog_ref is only admitted on a realizes relationship")
                continue

            counts["realizes_relationships"] += 1
            target = relationship.get("target")
            scope = relationship.get("identity_scope")
            catalog_ref = relationship.get("catalog_ref")

            # Existing catalogue records predate the CR-024 relationship
            # envelope and may use target_id rather than target. Preserve
            # those source records as legacy/unqualified evidence; do not
            # silently migrate them or count them as production adoption.
            if catalog_ref is None:
                if scope != TARGET_SCOPE:
                    errors.append(f"{rel}: legacy realizes identity_scope must be {TARGET_SCOPE}")
                    continue
                legacy_target = target if isinstance(target, str) and target.strip() else relationship.get("target_id")
                if not isinstance(legacy_target, str) or not legacy_target.strip():
                    errors.append(f"{rel}: legacy realizes relationship requires target or target_id")
                    continue
                counts["legacy_unqualified_relationships"] += 1
                legacy.append({"source": rel, "source_id": entity_id, "target": legacy_target,
                               "representation": "target" if target else "target_id",
                               "lifecycle_status": lifecycle,
                               "reason": "legacy relationship representation has no CR-024 catalog_ref envelope"})
                continue

            if not isinstance(target, str) or not target.strip():
                errors.append(f"{rel}: CR-024 realizes relationship requires target")
                continue
            if scope != TARGET_SCOPE:
                errors.append(f"{rel}: realizes identity_scope must be {TARGET_SCOPE}")
                continue

            if not isinstance(catalog_ref, dict) or set(catalog_ref) != CATALOG_REF_KEYS:
                errors.append(f"{rel}: realizes catalog_ref must contain exactly {sorted(CATALOG_REF_KEYS)}")
                continue
            if (catalog_ref.get("catalog") != "urn:opendea:catalog:business-capabilities"
                    or catalog_ref.get("entity_id") != target
                    or catalog_ref.get("role") != "capability"):
                errors.append(f"{rel}: catalog_ref identity/scope/role does not match realizes relationship")
                continue
            if lifecycle != "admitted" or not has_admission_provenance:
                counts["ineligible_sources_with_catalog_ref"] += 1
                errors.append(f"{rel}: CR-024 production reference source must be admitted with established_by and change_history provenance")
                continue
            if catalog_ref.get("lifecycle_status") != "active":
                errors.append(f"{rel}: new production Business Capability references require active target lifecycle")
                continue
            counts["cr024_catalog_refs"] += 1

    return {
        "schema_version": "1.0.0",
        "consumer": "technehub-labs/dea-catalog-business-processes",
        "selector": SOURCE_GLOB,
        "target_scope": TARGET_SCOPE,
        "summary": counts,
        "legacy_unqualified_relationships": legacy,
        "errors": errors,
        "result": "passed" if not errors else "failed",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--report", type=Path, default=Path("cr024-business-processes-source-audit.json"))
    args = parser.parse_args()
    report = audit(args.root.resolve())
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    if report["legacy_unqualified_relationships"]:
        print("Legacy realizes relationships are reported but are not accepted as CR-024 production references.")
    if report["errors"]:
        for error in report["errors"]:
            print(f"ERROR: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
