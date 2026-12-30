# CR-BP-248: Entity Lifecycle, Admission Evidence and CR-024 Reference Eligibility Implementation

**Status**: Proposed  
**Implementation status**: Not started; implementation is gated on acceptance of this CR  
**Layer**: Cross-cutting  
**Owner**: Emmanuel A. Otchere  
**Depends on**: CR-BP-247; CR-BP-115; CR-BP-122; CR-BP-123; CR-BP-124; CR-BP-125; CR-BP-238; CR-024 Business Processes consumer declaration  
**Companion to**: CR-BP-247

## 1. Objective

Implement the owner-ratified D1–D4 decisions in CR-BP-247 as a deterministic, testable lifecycle/evidence contract for the 145 canonical L2 Business Process records and the single legacy `realizes` assertion.

This CR is an implementation specification. It is **not** itself an admission decision and, while Proposed, authorizes no source-record mutation, schema migration, lifecycle transition, provenance backfill, relationship rewrite, or production-reference adoption. Implementation work may begin only after this CR is accepted through the repository's change-control process.

## 2. Governing decisions

CR-BP-247 is Accepted and owner-ratified for D1–D4. Its decisions are normative inputs to this implementation:

- **D1 — Lifecycle representation:** `lifecycle.status` under CR-BP-122 is authoritative. Flat `lifecycle_status` and duplicate top-level `status` are legacy compatibility fields. No automatic mapping of `candidate` to `proposed` or `admitted`; no automatic assertion of `deprecated` without transition evidence.
- **D2 — Admission test:** historical admission authority requires a record-level `metadata.change_history[].cr` citation to a carrier CR with `Admission authority: yes` and `Status: Accepted`. This is historical authority evidence, not proof of a current `admitted` lifecycle state or production eligibility.
- **D3 — Evidence contract:** `metadata.established_by` remains required for the CR-024 source contract and must identify the original establishment/admission-authority carrier CR, matching the corresponding `metadata.change_history[]` entry. Do not infer it from a later entry or fabricate provenance.
- **D4 — Relationship handling:** preserve the canonical source-owned `source_id`/`target_id` assertion. A read-only consumer projection may expose the CR-024 envelope only after all source and target eligibility, immutable-pin, and identity-scope checks pass. No writeback or target-side back-reference.

## 3. Scope

### 3.1 Lifecycle contract and validator reconciliation

1. Reconcile `reconciliation/entity-system-registry.yaml`, `scripts/check_entity_system.py`, and `scripts/check_lifecycle_state.py` so the Process profile evaluates the normative nested `lifecycle.status` path.
2. Retain explicit detection/reporting of legacy flat fields for compatibility and migration visibility; do not silently treat a flat field as satisfying the nested contract.
3. Add deterministic findings for missing/malformed nested lifecycle blocks, unsupported states, disagreement between nested and legacy values, and invalid or absent transition provenance where a transition is claimed.
4. Ensure a legacy `candidate` value is reported as unresolved/non-eligible, not mapped to `proposed` or `admitted`.
5. Ensure the legacy `deprecated` record is not converted to nested `deprecated` unless the transition evidence satisfies CR-BP-122/LS-005 and the applicable record-level decision.

### 3.2 Record-level evidence reconciliation

1. Consume and reconcile the 145-row baseline at `reconciliation/cr024-business-processes-l2-evidence-inventory-2026-12-28.csv`, pinned to source commit `6c5b3df78f2c7013eedcc47c5317f57ed1d1b17a`.
2. Produce a refreshed, deterministic disposition report for all 145 canonical L2 identities, retaining identity and baseline traceability.
3. Distinguish at least: (a) historical authority evidenced; (b) no cited authority; (c) established_by mismatch/missing; (d) nested lifecycle state valid; (e) lifecycle transition provenance valid; and (f) eligible/not eligible for CR-024 production use.
4. Preserve the current observed cohort counts as baseline evidence, not as hard-coded expected outcomes: 120 with cited Accepted marked authority, 25 without; 119 established_by matches, 25 with a value but no qualifying cited authority, and one missing established_by.
5. Do not manufacture, infer, or bulk-copy `metadata.established_by`, `metadata.change_history[]`, or `provenance.change_history[]`. Records with missing or conflicting evidence remain explicitly unresolved and ineligible until an authoritative, record-specific disposition is approved.
6. A historical authority marker does not automatically cause a lifecycle transition. Any transition requires a valid carrier CR, actor, date, change description and transition-specific provenance as required by CR-BP-122.

### 3.3 CR-024 relationship eligibility and read-only projection

1. Preserve the one legacy `realizes` relationship on `processes:process-pr-operate-bbe384` with source identity, target identity `capabilities:capability-customer-management-f3n8wb`, identity scope `dea-catalog-business-capabilities`, and all historical rationale/provenance unchanged.
2. Implement or refine a read-only adapter that recognizes legacy `source_id`/`target_id` input and can construct the CR-024 consumer envelope in memory only.
3. Projection is denied unless the source has a valid nested `lifecycle.status: admitted`, qualifying `metadata.established_by` and `metadata.change_history[]`, valid transition provenance, and the target independently passes pinned snapshot, resolution, active lifecycle and exact identity-scope checks.
4. The adapter must not write projected fields into source YAML, create target-side back-references, or count a legacy assertion as a production reference merely because it resolves.
5. For the current source record, projection must remain denied while it is legacy `candidate` and lacks `metadata.established_by`. Do not change it as part of this CR absent a later record-specific approved transition/migration decision.

## 4. Explicit exclusions and safety invariants

- No bulk admission or promotion of the 145 L2 records.
- No automatic `candidate` → `proposed` or `candidate` → `admitted` mapping.
- No automatic lifecycle conversion of the legacy `deprecated` record.
- No fabricated, inferred, or wholesale copied provenance.
- No source or target identity changes.
- No canonical relationship rewrite, target-side back-reference, or writeback from the adapter.
- No new production references and no claim of production qualification until a clean, evidence-backed production scan confirms eligible references.
- No mutation of the Business Capability target catalogue.
- Any record-specific transition or relationship migration outside the strictly read-only adapter requires a separate record-scoped authority/CR.

## 5. Verification requirements

### Positive tests

- Nested lifecycle states accepted only when the state and transition evidence conform to CR-BP-122.
- Historical admission authority accepted only when the cited carrier CR is marked `Admission authority: yes` and `Status: Accepted`.
- `established_by` accepted only when it matches the original qualifying carrier CR in `metadata.change_history[]`.
- Read-only projection succeeds for a synthetic eligible source and eligible pinned target without modifying either source document.

### Negative tests

- Flat-only lifecycle record does not satisfy the normative nested lifecycle contract.
- `candidate` is never mapped to `proposed` or `admitted`.
- A carrier CR without the authority marker, or not Accepted, does not qualify.
- Missing/mismatched `established_by`, missing transition provenance, malformed lifecycle, wrong target scope, unresolved target, inactive target, or unpinned target denies projection.
- The existing legacy `realizes` assertion remains unchanged and unqualified under the current evidence.
- Projection does not mutate source content or create a target-side relationship.

### Repository and production gates

- Run focused unit/self-tests for lifecycle, evidence and adapter behavior.
- Run the full repository validation, Entity System conformance, CR-024 source audit, ECF conformance and allocation validation.
- Reconcile the refreshed report to exactly 145 canonical L2 identities and compare it with the pinned baseline.
- Report implementation conformance separately from production-reference qualification; zero references is not adoption.
- Attach workflow/run evidence and the resulting source/target snapshot pins to the implementation PR and update issue #267.

## 6. Acceptance criteria

1. The Process lifecycle registry and validators consistently enforce CR-BP-122's nested lifecycle contract while retaining explicit legacy compatibility reporting.
2. All 145 canonical L2 identities receive deterministic evidence and eligibility dispositions with no identity drift.
3. Historical authority, current lifecycle state, transition provenance and CR-024 eligibility are separate machine-verifiable dimensions.
4. `metadata.established_by` is validated against the original qualifying authority carrier CR; missing or conflicting values remain unresolved rather than backfilled by inference.
5. The legacy `realizes` assertion remains source-owned and unchanged; read-only projection is blocked for its current ineligible source.
6. Positive and negative tests prove the rules above, including non-mutation and no-back-reference invariants.
7. Full validation passes and evidence is recorded in issue #267.
8. Production qualification is not declared complete until an independently verified eligible production reference exists and the production scan passes.

## 7. Implementation sequence

1. **Gate A — CR acceptance:** owner/reviewer acceptance of this implementation CR. No implementation mutation before this gate.
2. **Gate B — validator and registry contract:** implement lifecycle and evidence checks plus focused positive/negative tests; do not edit canonical entities.
3. **Gate C — 145-record reconciliation:** regenerate and review the record-level disposition report; resolve discrepancies without inferred data.
4. **Gate D — read-only relationship adapter:** implement and test projection behavior; current legacy relationship must remain blocked.
5. **Gate E — full validation:** run all repository and consumer gates; attach immutable evidence and update issue #267.
6. **Gate F — any record-level transition/adoption:** separately authorised, record-scoped change only. This CR does not pre-authorise a bulk transition or production adoption.

## 8. Governance status

CR-BP-248 is **Proposed** and carries **no admission authority**. It implements the accepted decisions in CR-BP-247 only after its own acceptance. Until then, all canonical records, lifecycle values, provenance and relationships remain unchanged. Issue [#267](https://github.com/technehub-labs/dea-catalog-business-processes/issues/267) remains the controlling production-qualification tracker.
