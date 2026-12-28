# CR-BP-246: Task Performance Relationship Adoption

**Status**: Accepted  
**Implementation status**: Implemented  
**Layer**: Cross-cutting  
**Owner**: Emmanuel A. Otchere  
**Type**: Canonical relationship adoption and referential-integrity qualification  
**Authority**: CR-MET-026, merged in `dea-metamodel` PR #238 (merge commit `184912d2a083cadc4f0e6acd18b10097cf5435f5`)  
**Scope**: Business Processes catalogue Task (L4) schema, authoring contract and referential-integrity qualification.

## 1. Objective

Adopt the canonical `dea:performs` relationship for Task targets so a Task may carry an explicit, typed assertion that an Actor or Role performs that Task. This is catalogue adoption of the ratified metamodel contract; it does not qualify or populate any existing performer assertion.

## 2. Canonical relationship shape

A Task may carry an optional `relationships[]` array. Each admitted entry is a canonical relationship instance with:

- `relationship_type: performs`;
- `source_id`: a resolvable `actors:actor-*` or `roles:role-*` identifier;
- `target_id`: the containing `processes:task-*` identifier;
- `direction: source-to-target` (the default canonical direction; inverse views are derived, not stored);
- optional relationship lifecycle, temporal fields, rationale, evidence and provenance as defined by the pinned metamodel schema.

The source endpoint remains Actor or Role; the target endpoint is Task. Actor and Role are not interchangeable. Actor → Role fulfilment remains a separate `dea:fulfills` relationship.

## 3. Preserved semantics and exclusions

- `dea:performs` means actual execution of the Task, not assignment, accountability, approval, consultation, ownership, stakeholder participation or provision of a resource.
- The Task's free-text `responsibility` field remains descriptive and is not parsed or promoted into a performer relationship.
- No bespoke `actor_refs` or `role_refs` fields are introduced.
- No inverse/back-reference is written into Actor or Role records.
- No Task → Activity → Process → ValueStream performer propagation occurs.
- Task lifecycle and relationship lifecycle remain separate gates. An active relationship requires active source and Task endpoints; a proposed relationship may reference a candidate Task.
- Provenance remains optional, as ratified in CR-MET-026. If AI provenance names an `agent_id`, the metamodel's `verification_status` requirement is enforced.
- Existing Task records, Actor/Role records, Process records, ValueStream records, served-party mappings and versions are not changed.

## 4. Referential integrity

The validator resolves source IDs against immutable, commit-pinned catalogue snapshots:

| Source | Pinned commit | Snapshot |
|---|---|---|
| Actors | `357bfb5a7b0fedfb909834e8df8f4cf9dd530964` | `snapshots/task-performance/actors.json` |
| Roles | `e4c56e867526423ff949a375b53b37e3ff1be850` | `snapshots/task-performance/roles.json` |

The canonical relationship-instance schema is vendored from `dea-metamodel` merge commit `184912d2a083cadc4f0e6acd18b10097cf5435f5`, with its upstream Git blob SHA recorded in `governance/task-performance-reference-pins.json`.

The blocking qualification validates relationship type, source namespace and existence, source entity type and lifecycle, target identity, direction, relationship lifecycle, active endpoint eligibility, and conditional AI provenance completeness. The snapshots are immutable inputs to this PR; refreshing them requires a separate reviewed change.

## 5. Conformance and qualification

Positive cases cover active Actor and Role endpoints. Negative cases cover unknown or inactive endpoints, wrong namespace/type, wrong relationship type, target mismatch, reverse direction, active relationship to a candidate Task, invalid relationship lifecycle and incomplete AI provenance. Schema tests reject scalar performer shortcuts and ownership/stakeholder substitutions. Free-text responsibility is not treated as a performer assertion.

## 6. Acceptance criteria

- [x] Task schema admits only canonical `performs` relationship instances using the pinned metamodel contract.
- [x] Pinned Actor and Role snapshots are recorded and consumed by the validator.
- [x] Existing Task records remain unchanged.
- [x] No Actor/Role back-reference or ValueStream stage actor assignment is introduced.
- [x] Full schema, focused tests, live Task qualification, conformance, generation and all merge-triggered workflows pass on `main` after merge commit `056b59c00ac4df29ec3dbf655ca020bf02e1a60d`.

## 7. References

- [dea-metamodel CR-MET-026 / PR #238](https://github.com/technehub-labs/dea-metamodel/pull/238)
- [Business Processes issue #268](https://github.com/technehub-labs/dea-catalog-business-processes/issues/268)
- [Value Streams issue #27](https://github.com/technehub-labs/dea-catalog-value-streams/issues/27)
