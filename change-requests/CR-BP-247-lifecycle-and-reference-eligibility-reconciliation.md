# CR-BP-247: Lifecycle and Cross-Catalogue Reference Eligibility Reconciliation

**Status**: Accepted
**Implementation status**: Reconciliation accepted; implementation governed by CR-BP-248
**Admission authority**: no
**Layer**: Cross-cutting
**Owner**: Emmanuel A. Otchere
**Date**: 2026-12-26
**Depends on**: CR-BP-34c (legacy lifecycle validator); CR-BP-115 (admission-authority marker); CR-BP-122..125 (Entity System); CR-BP-238 (canonical inventory and lifecycle reconciliation); CR-024 Business Processes consumer declaration (dea-governance register)

## 1. Purpose

Resolve the mismatch between the Business Process catalogue's implemented legacy lifecycle representation and the later Entity System lifecycle contract, and define how existing cross-catalogue relationships become eligible for the CR-024 production-reference contract.

This CR is a **governance reconciliation proposal**, not an admission tranche. It does not authorize lifecycle promotion, relationship rewriting, bulk backfill, or production qualification. Those actions remain prohibited until an explicit implementation CR is approved.

## 2. Evidence and current condition

### 2.1 Lifecycle model drift

The repository contains two lifecycle representations:

- CR-BP-34c and `scripts/check_lifecycle_state.py` validate the flat `lifecycle_status` field and retain `candidate` as a legacy-compatibility value. CR-BP-34c explicitly deferred migration of the candidate population to a follow-on CR (identified there as CR-BP-34c.1).
- CR-BP-122 establishes the later five-state Entity Lifecycle Standard: `proposed`, `admitted`, `deprecated`, `retired`, and `superseded`, represented by `lifecycle.status`. CR-BP-123 implements ES-004 against this model. The entity-system registry's per-type profiles and comments also document the legacy flat `lifecycle_status` population, so the implementation and normative model require explicit reconciliation.
- CR-BP-124 records class-level `accept-residual` dispositions for pre-standard Process records. Those dispositions preserve known envelope drift; they do not constitute a per-record lifecycle transition or an admission decision.
- CR-BP-125 institutionalises the Entity System for new admissions and promotes the entity-system gate. It does not silently migrate the historical population.

The CR-024 source audit reports 145 canonical L2 Business Processes and zero records with `lifecycle_status: admitted`. The canonical inventory is not itself evidence of admission into the later five-state lifecycle model.

### 2.2 Admission evidence

CR-BP-115 makes admission authority data-driven through the `Admission authority: yes` marker on the carrier CR. A record's `metadata.change_history[]` may cite an admission-authority CR, but the presence of a historical citation, a canonical file, a catalogue-index entry, or a legacy `candidate` value must not be treated as a substitute for the lifecycle transition required by CR-BP-122.

The CR-024 consumer declaration also names `metadata.established_by` and `metadata.change_history` as admission evidence. Existing records must be audited against that exact contract; missing evidence must not be inferred or manufactured.

### 2.3 Legacy capability relationship

The current production-scan audit identifies one legacy `realizes` relationship on `processes:process-pr-operate-bbe384` (Manage Customer Relationship):

- target: `capabilities:capability-customer-management-f3n8wb`
- target identity scope: `dea-catalog-business-capabilities`
- source record shape: `source_id`, `target_id`, `relationship_type`
- current target catalogue state: `lifecycle_status: active`

The source relationship carries the correct identity-scope value and the target currently resolves. The Business Process schema nevertheless requires the legacy `source_id` / `target_id` shape, while the CR-024 consumer declaration uses `target` and requires its `catalog_ref` envelope. This is a contract-migration issue, not evidence that the existing relationship may be silently rewritten.

## 3. Decisions required

### D1 — Authoritative lifecycle representation

Confirm the five-state CR-BP-122 model as the target lifecycle contract for existing L2 records, and specify how the legacy `lifecycle_status` and `status` fields relate to `lifecycle.status` during and after migration.

**Recommended rule:** `candidate` is not automatically equivalent to `admitted`. In the absence of a record-specific, evidence-backed transition, it remains non-production-eligible. The migration must preserve identity and record an approved transition with the required carrier CR, date, actor and change history.

### D2 — Record-level admission test

Define a deterministic per-record decision using:

1. canonical L2 identity and `type: Process`;
2. the establishing/admission-authority CR and its ratified status;
3. required admission-gate evidence and provenance;
4. the source record's lifecycle history and any applicable exception/disposition;
5. the exact lifecycle state required for the intended consumer use.

The audit must reconcile all 145 canonical L2 identities to the inventory baseline. It must not infer admission from `CATALOG.yaml` state, filesystem containment, ownership confirmation, or a legacy `candidate` value.

### D3 — CR-024 evidence contract

Resolve whether `metadata.established_by` is a mandatory source field, a derived projection from the first applicable `metadata.change_history[].cr`, or a field to be introduced by a separately governed schema migration. The consumer adapter and the owner-approved declaration must use the same explicit rule.

### D4 — Legacy relationship handling

Determine whether the CR-024 consumer adapter should project the existing `source_id` / `target_id` relationship into the consumer envelope without mutating the canonical source record, or whether a separately governed source-schema migration is required.

Any accepted disposition must preserve:
- source identity `processes:process-pr-operate-bbe384`;
- target identity `capabilities:capability-customer-management-f3n8wb`;
- target identity scope `dea-catalog-business-capabilities`;
- the historical relationship provenance and rationale;
- an immutable source and target snapshot for qualification.

No target-side back-reference is introduced.

## 4. Scope and exclusions

In scope:
- reconcile the lifecycle specifications, registry, validator and source-schema contracts;
- produce a record-level L2 admission evidence inventory for the 145 canonical identities;
- resolve the CR-024 `metadata.established_by` evidence rule;
- decide the accepted, migrated or excluded disposition for the single legacy `realizes` relationship;
- define the implementation and test requirements for a subsequent, separately approved migration CR.

Out of scope:
- changing any canonical entity, lifecycle state, identifier or relationship;
- admitting or promoting any of the 145 L2 records;
- creating new production references;
- changing the Business Capability target;
- bulk relationship migration or target-side back-references;
- declaring production qualification complete.

## 5. Required verification

The follow-on implementation must test:

- each lifecycle mapping and prohibited implicit mapping;
- admission-authority marker presence and carrier-CR status;
- missing or malformed provenance and missing `established_by` evidence;
- source lifecycle eligibility and target lifecycle eligibility;
- exact `identity_scope`, target resolution and immutable snapshot pins;
- legacy relationship preservation until an approved migration is applied;
- positive and negative CR-024 envelope cases.

The final source audit must reconcile to the 145-record canonical inventory and report implementation conformance separately from production-reference qualification.

## 6. Acceptance criteria

1. The normative lifecycle model and the implemented source-field mapping are explicitly reconciled.
2. The 145-record inventory has one evidence-backed admission disposition per canonical L2 identity.
3. No record is promoted solely because it is canonical, indexed, owned, or carries a legacy `candidate` state.
4. The CR-024 `metadata.established_by` contract is explicit and implemented consistently.
5. The legacy `realizes` relationship has an explicit accepted, migrated, or excluded disposition; its identities and provenance are preserved.
6. Any lifecycle or relationship mutation is carried by a separate approved implementation CR.
7. Positive and negative tests pass, and the resulting evidence distinguishes a clean zero-reference scan from actual production-reference adoption.

## 6.1 Proposed resolution for ratification — 2026-12-28 evidence

The record-level snapshot is filed at [reconciliation/cr024-business-processes-l2-evidence-inventory-2026-12-28.csv](../reconciliation/cr024-business-processes-l2-evidence-inventory-2026-12-28.csv). It is a read-only inventory of the 145 canonical L2 Process records at source commit `6c5b3df78f2c7013eedcc47c5317f57ed1d1b17a`; it does not alter canonical records.

| Evidence dimension | Observed result |
|---|---:|
| Canonical L2 Process records | 145 |
| Legacy `lifecycle_status: candidate` | 144 |
| Legacy `lifecycle_status: deprecated` | 1 |
| Legacy `lifecycle_status: admitted` | 0 |
| Top-level `status` matches `lifecycle_status` | 145/145 |
| `metadata.change_history[]` present | 145/145 |
| `metadata.established_by` present | 144/145 |
| `established_by` matches a cited, marked admission-authority CR | 119/145 |
| At least one cited CR has `Admission authority: yes` and Accepted status | 120/145 |
| No cited admission-authority CR | 25/145 |
| Nested `lifecycle.status` present | 0/145 |
| Nested `provenance.change_history[]` present | 0/145 |
| Existing legacy `realizes` relationships | 1 |

The one record without `metadata.established_by` is `processes:process-pr-operate-bbe384` (Manage Customer Relationship). It is also the source of the single legacy `realizes` assertion. The one record with `lifecycle_status: deprecated` is `processes:process-ge-conceive-e6jx6s`.

### D1 — Lifecycle representation

**Proposed resolution:** CR-BP-122 remains normative: the lifecycle state is represented by `lifecycle.status`. The current L2 `lifecycle_status` and duplicate top-level `status` fields are legacy compatibility fields, not an alternative implementation of LS-001. Their agreement across the 145-record snapshot does not establish conformance to the nested lifecycle contract.

No mechanical mapping is permitted from legacy `candidate` to either `proposed` or `admitted`. The one legacy `deprecated` value is not automatically migrated either: the transition evidence and required lifecycle fields must be verified before a nested state can be asserted. The current Entity System implementation also has a gap: the Process profile configures the flat `lifecycle_status` path, while `_check_es_004_lifecycle` returns without evaluating a path that has no nested parent block. A follow-on implementation must explicitly reconcile the compatibility gate and the normative nested representation.

### D2 — Admission authority and per-record outcomes

**Proposed resolution:** historical admission-authority evidence is established only where a record's `metadata.change_history[].cr` cites a carrier CR whose header contains `Admission authority: yes` under CR-BP-115 and whose status is Accepted. The audit verified the 23 marked carrier CRs cited by this population; each is Accepted and marked `yes`.

This evidence exists for 120 records. The remaining 25 records have no cited marked admission-authority CR and must remain unresolved/non-eligible until an authoritative carrier CR or other explicitly approved evidence is established. The presence of a canonical file, a non-empty change history, an `established_by` value, or a legacy `candidate` state does not replace this test.

For all 145 records the inventory assigns a record-level disposition. Historical authority evidence is kept distinct from current lifecycle eligibility: none of the 145 records is currently in the CR-BP-122 `admitted` state.

### D3 — CR-024 `metadata.established_by` and provenance paths

**Proposed resolution:** retain `metadata.established_by` as a required source field because it is part of the owner-confirmed CR-024 declaration. Its value must identify the original establishment/admission-authority carrier CR and match the corresponding `metadata.change_history[]` entry; it must not be inferred from a later change-history entry. On this snapshot, 119 records satisfy that cross-check. Twenty-five records have an `established_by` value but no cited marked authority CR; one record has no `established_by` value.

The existing `metadata.change_history[]` remains the historical source record used by CR-BP-115 and the CR-024 declaration. It is not to be copied wholesale into `provenance.change_history[]`: the historical list includes ordinary content revisions as well as admission evidence, whereas LS-005 requires provenance for each actual lifecycle transition. A future authorized transition must add its own `provenance.change_history[]` entry with the carrier CR, date and change. No historical provenance is to be fabricated, inferred or backfilled by this proposal.

### D4 — Legacy `realizes` relationship

**Proposed resolution:** preserve the existing source-owned assertion and its `source_id` / `target_id` identity and provenance. A read-only CR-024 adapter may project it into the consumer envelope only after the source and target independently pass lifecycle, evidence, immutable-pin and identity-scope checks. Projection must not write back to the canonical Process record or introduce a target-side back-reference.

The current source is still legacy `candidate` and lacks `metadata.established_by`; therefore the existing relationship remains unqualified and must not be exposed as a production reference. The target's resolvability alone is insufficient.

### Owner ratification — 2026-12-29

**Ratification decision:** The catalogue owner, Emmanuel A. Otchere, explicitly ratified the complete D1–D4 decision set in this CR on 2026-12-29.

The ratification accepts the four resolutions exactly as stated in §6.1:

- **D1:** CR-BP-122 `lifecycle.status` remains the normative lifecycle representation; legacy flat fields remain compatibility evidence only, and no mechanical `candidate` mapping is permitted.
- **D2:** historical admission authority is evidenced only by a cited carrier CR marked `Admission authority: yes` with `Status: Accepted`; that evidence is distinct from current lifecycle eligibility.
- **D3:** `metadata.established_by` remains required and must identify the original establishment/admission-authority carrier CR consistently with `metadata.change_history[]`; no inferred or fabricated provenance is permitted.
- **D4:** preserve the source-owned legacy `realizes` assertion; read-only projection is permitted only after independent source/target eligibility, immutable snapshot and identity-scope checks; no writeback or target-side back-reference.

**Ratification scope:** D1–D4 are accepted as the governing reconciliation decisions and implementation requirements. This does not itself approve an implementation, perform a lifecycle transition, admit a record, backfill provenance, rewrite a relationship, or qualify a production reference. Those implementation actions are separately specified in CR-BP-248 and require its own approval and implementation controls.

### Ratification boundary

CR-BP-247 is **Accepted** as a governance reconciliation decision. It continues to carry **no admission authority**. No entity schema, Entity System registry, validator, lifecycle state, provenance value, canonical relationship, or production reference is changed by this ratification. No bulk promotion or relationship migration is authorized here.

## 7. Governance status

**Status: Accepted — owner-ratified D1–D4.**  
**Admission authority: no.**  
**Implementation status: separate implementation CR required; see CR-BP-248.**

Issue [#267](https://github.com/technehub-labs/dea-catalog-business-processes/issues/267) continues to track production qualification. Production qualification remains blocked pending the separately approved implementation and evidence gates.

