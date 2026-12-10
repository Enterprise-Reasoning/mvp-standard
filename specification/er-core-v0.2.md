# Enterprise Reasoning Decision Record — v0.2 (WORKING DRAFT)

Status: community discussion draft. Not an adopted standard. Normative keywords below mark **candidate** requirements for committee review. Fields tagged **PROPOSED** are not in the original sample record and need a decision (see `open-issues.md`).

## 1. Purpose
A Decision Record is a JSON document exchanged primarily between agents so that an independent **Consumer** can process the event it describes without access to the **Producer's** internal reasoning implementation. Success is interoperability without losing decision meaning.

Humans enter the exchange when a decision of this kind has not yet been made for the service, feature or stack in question: the record is then routed to a human for approval (`decision_authority`). Once such a decision has been established in that context, later records of the same kind MAY be exchanged between agents alone, as data.

A Consumer MUST be able to answer from the record alone:
1. What was the enterprise intent, and which objective wins in a conflict? (`objectives`, `priority`)
2. What was observed, versus what is believed? (`evidence` vs `claims`)
3. What options were considered, which was chosen, and why were the others not? (`options`)
4. Who or what must approve, and has that happened? (`decision_authority`)
5. What was decided, what was done, and what resulted? (`decision`, `execution`, `outcomes`)

## 2. Structure
Top-level keys are all REQUIRED (use `null` or `[]` when unknown): `schema_version`, `record`, `objectives`, `question`, `event`, `context`, `evidence`, `claims`, `options`, `reasoning`, `recommendation`, `decision_authority`, `decision`, `execution`, `outcomes`, `extensions`.

Plain-English meaning of each part: see `glossary.md`.

| Section | Serves primarily | Notes |
|---|---|---|
| `record` | both | id, version, status, lineage (`previous_version_ref`, `plan_ref`), `handling` (PROPOSED; how the record itself must be protected), `contributors` |
| `objectives` | governing | `priority` (PROPOSED) ranks conflicting objectives |
| `question`, `event`, `context` | both | baseline/constraints in `context` |
| `evidence` | both | Observations. MUST have source and time when known; `limitations` for caveats |
| `claims` | both | Beliefs. MUST reference supporting `evidence_refs`; uncertainty is explicit |
| `options` | reviewer | Every serious option: `rank` (PROPOSED; preference order), supporting/opposing evidence, objectives advanced/compromised, possible outcomes, uncertainties |
| `reasoning` | reviewer | Reviewable steps; each has a producer (a contributor) |
| `recommendation` | governing | A proposal. MUST NOT be read as an approved decision |
| `decision_authority` | governing | Requirements and approvals, per option (PROPOSED `option_refs`). PROPOSED: `excluded_approver_refs` on requirements; `expires_at`, `granted_by` (a person, or a named plan version) and `external_refs` (what exactly was approved) on approvals |
| `decision` | both | Selected option(s); `rejected_options` with reasons; `fallback_options` with activation conditions (order comes from `options[].rank`). PROPOSED: `due_by` (deadline) and `subject_refs` (what the decision applies to, outside the record) |
| `execution`, `outcomes` | reviewer | Lifecycle information, filled as it becomes available; `execution.deviations` records departures from the decision. PROPOSED: `fallback_activations` (which fallback, when, which condition, which approval) and `actions[].external_refs` (change, deployment or pull-request IDs) |

## 3. Candidate requirements
**Identity and references**
- R1. Every `id` MUST be unique within the record.
- R2. Every `*_ref` / `*_refs` field naming a record-internal object MUST resolve to an object of the expected kind. Constraints, service targets and activation conditions that carry an `id` can be referenced. (`previous_version_ref`, `plan_ref`, `source_ref`, `definition_refs`, `policy_refs`, `subject_refs` and `external_refs` point outside the record and are not checked.)
- R3. Producers/actors referenced (`producer_ref`, `decided_by_ref`, …) MUST be listed in `record.contributors`.

**Facts vs claims**
- R4. Observations MUST be recorded as `evidence`; interpretations MUST be recorded as `claims`. A claim MUST NOT be the only support for another claim without a `reasoning` step linking them.

**Options and decisions**
- R5. Every `decision.rejected_options` entry MUST carry a `rationale`.
- R6. When `decision.status` is `made`, every option MUST appear in exactly one of `selected_option_refs`, `rejected_options` or `fallback_options`. When not `made`, all three MUST be empty.
- R7. A decision with status `made` MUST name `decided_by_ref`.
- R8. The decision MAY differ from the recommendation (`recommended_option_refs` vs `selected_option_refs`). The record MUST preserve both.
- R13. Every option MUST carry a `rank`. Ranks are unique integers running 1..n (1 = most preferred). A Consumer that cannot use the selected option (for example, approval was not granted) SHOULD move to the next available option in rank order, applying any `activation_conditions` of a fallback.
- R14. If the selected option is not rank 1, `decision.rationale` MUST say why.

**Authority**
- R9. If a selected option falls under a requirement (its `option_refs`, or any option if absent), an `approved` approval for that requirement MUST exist and no `rejected` one.
- R10. Approvals reference a `requirement`; an approver SHOULD satisfy `approver_role` / `approver_ref`.
- R15. (PROPOSED) An approval with `expires_at` MUST NOT count after that time: not for R9 at `decision.decided_at`, not for R18 at `activated_at`, and not when a Consumer later reuses the record as precedent. `expires_at` MUST be after `decided_at`. If an approval the decision relies on has `expires_at`, `decision.decided_at` MUST be present.
- R16. (PROPOSED) An approval whose `granted_by.kind` is `plan` MUST name the plan version in `granted_by.plan_ref`. `decided_by_ref` is then the actor that applied the plan, and `plan_approved_by_ref` SHOULD name who approved that plan version.
- R17. (PROPOSED) An AI agent MUST NOT approve an option it proposed (`proposed_by_ref`) or recommended (`recommendation.producer_ref`). No approval may be decided by a contributor in its requirement's `excluded_approver_refs`, which extends the rule to people where the organization requires it.

**Execution**
- R18. (PROPOSED) A `fallback_activations` entry MUST name an option listed in `decision.fallback_options`. If that option falls under a requirement, an approval satisfying R9 and R15 at `activated_at` MUST exist.

**Extensibility**
- R11. Unknown fields are not permitted in core objects. Vendor data goes in `extensions`, with namespaced keys (`org.example:key`).
- R12. Consumers MUST ignore `extensions` they do not understand and MUST NOT fail on them.

R1–R3, R5–R7, R9, R11 and R13–R18 are checked by `tools/validate.py`. R4, R8, R10 and R12 need human or Consumer-side judgement.

## 4. Enumerations (proposed, open for review)
- `record.status`: draft, in_review, approved, superseded, withdrawn
- `contributor.type`: human, ai_agent, software, organization
- `decision.status`: pending, made, deferred
- `execution.status`: not_recorded, planned, in_progress, completed, failed, rolled_back
- `tested_status.status`: production, load_test, never, unknown
- `approval.result`: approved, rejected
- `approval.granted_by.kind`: person, plan (PROPOSED)

## 5. Mapping to the MVP 11-element model
| MVP v0.1 element | v0.2 location |
|---|---|
| Reasoning Record | `record` |
| Objective | `objectives` |
| Question | `question` |
| Event | `event` |
| Evidence | `evidence` |
| Context | `context` |
| Reasoning | `reasoning` |
| Claims and uncertainty | `claims` (+ `options[].risks_and_uncertainties`) |
| Recommendation | `recommendation` + `options` (with `decision.rejected_options` / `fallback_options`) |
| Decision authority | `decision_authority` |
| Decision and outcome | `decision`, `execution`, `outcomes` |

## 6. Conformance (sketch)
A document is a *valid v0.2 record* if it passes `schema/er-record-0.2.schema.json` and `tools/validate.py`. `examples/` are positive fixtures; `examples/invalid/` are negative fixtures that MUST be rejected. Interoperability evidence needs a separate Producer/Consumer test (not yet defined).
