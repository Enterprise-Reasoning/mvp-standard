# Open issues for committee review

Where the sample record fits the use cases, and where this draft added things. Each item should become a public issue.

## Changes in this revision (from the glossary and brainstorm)
- `relationships` removed.
- Option fields renamed: `evidence_refs` -> `supporting_evidence_refs` (+ new `opposing_evidence_refs`); `objective_refs` -> `objectives_advanced_refs` (+ new `objectives_compromised_refs`); `expected_effects` -> `possible_outcomes`; `risks_and_uncertainties` -> `uncertainties`.
- `recommendation.option_refs` -> `recommended_option_refs`.
- `decision.rejected_options` and `decision.fallback_options` added. **`options[].disposition`, `disposition_rationale` and `activation_conditions` were removed** so the decision is the single place that says what happened to each option. This changes the original sample; confirm it is intended.
- **`options[].rank` added (required)**: preference order so an agent knows what to try next when the preferred option is unavailable or not approved (R13, R14). `fallback_options` now carries only the reserve status and activation conditions, not ordering.
- Added from the glossary: `context.service_targets`, `execution.deviations`, evidence kind `history`.
- **Added from the DevSecOps gaps (all optional, PROPOSED; rules R15–R18):** `approvals[].expires_at` and `decision.due_by` (DS-3); `approvals[].granted_by` and `requirements[].excluded_approver_refs` (DS-6, DS-9); `decision.subject_refs`, `actions[].external_refs` and `approvals[].external_refs` (DS-2, DS-10); `execution.fallback_activations` (DS-4); constraints, service targets and activation conditions with an `id` are referenceable (DS-5); `record.handling` (DS-7). Existing records stay valid.

## Added beyond the original sample (all optional fields)
1. `objectives[].priority` — ranks conflicting objectives.
2. `options[].tested_status`, `time_to_effect`, `proposed_by_ref`.
3. `claims[].about` and `uncertainty.would_change_if`.
4. `decision_authority.requirements[].option_refs` — authority is option-dependent (checkout: approval needed for global rate limiting only).
5. `evidence[].kind`, `measurement_window`; `reasoning[].type`, `performed_at`; `event.scope`.

## Decisions I made where the source was silent (please confirm or change)
6. List items (`constraints`, `success_criteria`, `possible_outcomes`, `uncertainties`, `limitations`) are objects `{id?, description}`, not strings.
7. `context.baseline` is `null` or `{description}`; SLOs go in `service_targets`.
8. `previous_version_ref` format; example uses `rr-checkout-001@1`. Unspecified.
9. `recommendation` may be `null`.
10. Enumerations in spec section 4 are mine, except `oversight_mode: collaboration` from the sample.
11. `fallback_options[].activation_conditions` may be empty (the original sample had it empty), though a fallback with no trigger is of little use. Should it be required?
12. A `made` decision must account for every option (R6). This forces producers to say what happened to each option; it is stricter than the sample.

## Genuinely open
13. `oversight_mode` vocabulary (`approval` in the checkout example is my invention).
14. Plans vs records (`plan_ref`); white-paper reusable plans vs one execution.
15. What invalidates an earlier approval when a new record version is issued?
16. Multiple recommendations or staged decisions per record? Currently one each; staging is via fallbacks.
17. With `relationships` gone, links between steps, claims and options rely on the `*_refs` fields only. Is that enough?
18. Core vs SRE profile. The glossary is domain-neutral; the MVP model's "Objective" is reliability-specific.
19. Identifier scheme and scope (record-local vs global).
20. Live governance vs later reconstruction: which fields each consumer needs.
21. Licence/patent policy for the schema (see `standard/GOVERNANCE.md`).

## From the DevSecOps use case (`use-cases/devsecops/library-vulnerability.md`)
Gaps found by worked example 1. Details are in that file, grouped into four concepts (plans: DS-1; time limits: DS-3; authority: DS-6, DS-9; external references: DS-2, DS-10) plus small fixes. CR = `core-enterprise-reasoning-requirements.pdf`. Items marked **drafted** now have PROPOSED fields in the schema (see "Changes in this revision"); the next examples should test them before adoption. DS-1 is deferred as sufficient for now; DS-11 is left open until the security of records (angle B) is worked through.
22. (DS-1) Reusable plans cannot be represented; `plan_ref` is an opaque string. Extends 14; CR 2. **Sufficient for now.** `plan_ref` names the governing plan and `approvals[].granted_by` names the plan version behind each approval, which covers the audit need. Step-level links (`plan_step_ref`) were considered and deferred: they mainly serve per-step metrics and checks that a plan was followed, which the core cannot validate without defining a plan format, and they would require plans to give steps stable IDs. Plan formats stay outside the core (for example a CACAO playbook, an SSVC tree or an agent skill file). Revisit if a later example, such as incident response under a CACAO playbook, needs them.
23. (DS-2) One decision per record, but one finding needs a decision per asset group. Extends 16. **Drafted:** `decision.subject_refs`; per-asset status stays outside the record.
24. (DS-3) No expiry: remediation deadlines and time-limited approvals or risk acceptances. Extends 15. **Drafted:** `approvals[].expires_at` (R15), `decision.due_by`.
25. (DS-4) Activating a fallback during execution is free text in `execution.deviations`. **Drafted:** `execution.fallback_activations` (R18).
26. (DS-5) Reasoning steps cannot reference `context.constraints` or `service_targets` (R2 rejects the reference). CR 4. **Drafted:** items with an `id` are referenceable (R2).
27. (DS-6) Roles and privileges: a record cannot say which role or permission an actor used, and separation of duties ("the producer may not approve") cannot be expressed or checked. **Drafted:** `requirements[].excluded_approver_refs` (R17). Still open: the role or privilege an actor used.
28. (DS-7) No handling classification for records that are themselves sensitive. CR 6. **Drafted:** `record.handling`.
29. (DS-8) Domain identifiers (vulnerability ID, package URL, scores) and references to VEX and SSVC: a DevSecOps profile, not core. **Drafted:** `use-cases/devsecops/profile.md`.
30. (DS-9) An approval granted by a plan or policy (an agent guardrail), rather than a person, has no proper form. **Drafted:** `approvals[].granted_by` (R16).
31. (DS-10) Actions cannot link to external change, deployment or pull-request IDs; evidence has `source_ref`, actions have nothing. **Drafted:** `actions[].external_refs`, and `approvals[].external_refs` to tie an approval to the exact build.
32. (DS-11) Records used as audit evidence have no tamper evidence (hash or signature). Pulled forward from the DevSecOps angle B (security of records). **Open.** Smaller version: an optional digest over the record in canonical JSON (RFC 8785), with signatures left to existing formats such as in-toto/DSSE or JWS.
