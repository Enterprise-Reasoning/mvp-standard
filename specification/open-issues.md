# Open issues for committee review

Where the sample record fits the use cases, and where this draft added things. Each item should become a public issue.

## Changes in this revision (from the glossary and brainstorm)
- `relationships` removed.
- Option fields renamed: `evidence_refs` -> `supporting_evidence_refs` (+ new `opposing_evidence_refs`); `objective_refs` -> `objectives_advanced_refs` (+ new `objectives_compromised_refs`); `expected_effects` -> `possible_outcomes`; `risks_and_uncertainties` -> `uncertainties`.
- `recommendation.option_refs` -> `recommended_option_refs`.
- `decision.rejected_options` and `decision.fallback_options` added. **`options[].disposition`, `disposition_rationale` and `activation_conditions` were removed** so the decision is the single place that says what happened to each option. This changes the original sample; confirm it is intended.
- **`options[].rank` added (required)**: preference order so an agent knows what to try next when the preferred option is unavailable or not approved (R13, R14). `fallback_options` now carries only the reserve status and activation conditions, not ordering.
- Added from the glossary: `context.service_targets`, `execution.deviations`, evidence kind `history`.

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
