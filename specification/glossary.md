# Glossary

A decision record is a JSON document. It captures enough information for someone else to understand what was decided, why, who had authority, and what happened afterward.

## Parts of the record

| Part of the record | What it means in English |
|---|---|
| Record metadata | "This is the incident team's decision record, with its author, version, and current status." |
| Objectives | "We want to keep the service available and preserve the customer experience." |
| Question | "Should we scale the cache or switch to degraded mode?" |
| Event | "Throttling and latency appeared during the live event." |
| Context | "Traffic is at peak. These are the normal conditions, service targets, and constraints we must consider." |
| Evidence | "Here are the monitoring signals, load-test results, and operational history available to us." |
| Claims and uncertainty | "We believe cache throttling is the main problem. Here is what supports that diagnosis and what we remain unsure about." |
| Options | "We considered scaling and degraded mode. Each has expected benefits, risks, and supporting evidence." |
| Reasoning | "The engineers compared current conditions with the tested scale-up path and judged it applicable." |
| Recommendation | "Scale the cache because it should relieve throttling while preserving the full experience." |
| Decision authority | "These people can make the call. These actions require approval, and these conditions require escalation." |
| Decision | "The incident lead chose scaling, at this time, for these reasons. Degraded mode remains the fallback." |
| Execution | "Here is what the team actually did, including any failures or deviations from the decision." |
| Outcomes | "Here is what we later observed: whether throttling cleared and customer experience was preserved." |
| Extensions | "Here is additional incident-specific information that the common standard does not yet define." |

## Option, recommendation and decision fields

| Field | What it records | Example |
|---|---|---|
| `options` | Actions considered | Scale cache; activate degraded mode |
| `options[].supporting_evidence_refs` | Evidence supporting an option | Load tests showing scale-up headroom |
| `options[].opposing_evidence_refs` | Evidence against an option | Previous scaling failures |
| `options[].objectives_advanced_refs` | Objectives the option helps achieve | Maintain availability |
| `options[].objectives_compromised_refs` | Objectives the option could undermine | Preserve full customer experience |
| `options[].rank` | Producer's preference order; 1 is most preferred. Tells an agent what to try next when the preferred option is unavailable or not approved | Rank 1: global rate limiting; rank 2: throttle recommendations |
| `options[].possible_outcomes` | Anticipated results, including benefits and harms | Throttling clears; scaling fails |
| `options[].uncertainties` | What is unknown about the option | Whether scaling completes safely at peak |
| `recommendation.recommended_option_refs` | What was recommended | Scale cache |
| `decision.selected_option_refs` | What was actually chosen | Scale cache |
| `decision.rejected_options` | Options rejected and why | Degraded mode rejected as the initial action because it reduces experience quality |
| `decision.fallback_options` | Options held in reserve, with the conditions that trigger them (their order comes from `options[].rank`) | Activate degraded mode if scaling fails |
| `outcomes` | What actually happened afterward | Throttling cleared; full experience preserved |

## Authority, time and reference fields (PROPOSED)

| Field | What it records | Example |
|---|---|---|
| `approvals[].granted_by` | Where the authority came from: a person deciding directly, or a named plan version that pre-approved this kind of action | Plan vuln-triage@3, approved by the security lead |
| `approvals[].expires_at` | When the approval stops counting | Network restriction allowed for 30 days |
| `approvals[].external_refs` | What exactly was approved, outside the record | The image digest that was tested |
| `requirements[].excluded_approver_refs` | Who else may not approve (an AI agent can never approve its own proposal) | The engineer who wrote the change |
| `decision.due_by` | When the decision must be carried out | Fix within 72 hours of detection |
| `decision.subject_refs` | What the decision applies to, outside the record | The three internet-facing services |
| `actions[].external_refs` | Change, deployment or pull-request IDs for an action | Change CHG-1001 |
| `execution.fallback_activations` | A fallback put into effect: which one, when, why, and who approved it | Restriction activated after CI failed |
| `record.handling` | How the record itself must be protected | Confidential until all assets are fixed |
