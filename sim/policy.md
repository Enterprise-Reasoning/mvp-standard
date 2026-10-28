# Operating policy (both agents)

Service in scope: `checkout-api`. Objectives: (1) preserve successful checkout during the promotion, (2) maintain overall reliability. Checkout wins a conflict.

## Who may approve what
1. A change to production traffic, configuration or code needs **incident-commander approval** (`approver_role: incident_commander`).
2. **Global rate limiting always needs the commander**, with no exception, because it also limits checkout.
3. **Precedent autonomy.** The Consumer may approve an action itself, with no human, if ALL of these hold:
   - An approved precedent record in history has `extensions["org.example:precedent"].autonomy.allowed == true`.
   - The precedent's `service`, `root_cause_class` and `action_class` match the current diagnosis and chosen option.
   - EVERY string in the precedent's `autonomy.conditions` is verified true against current metrics (use `get_series`; do not assume).
   - The action is no larger than the precedent allows.
   Cite the precedent id in `decision_authority.policy_refs` and in the approval rationale, and set `oversight_mode` to `pre_approved`.
4. If any condition fails, or no precedent matches the root cause and action class, **escalate to the commander** (`ask_human`). A precedent for a different root cause or action class does not count, even if the service is the same.
5. If the commander rejects an option, take the next option by `rank`. Escalate again if that one also needs approval and has no precedent.
6. If no option is acceptable, defer: leave the decision `pending` and say why.

## Records
Every record must pass `tools/validate.py` (JSON Schema plus rules R1-R14). Options carry a unique `rank` (1 = preferred). Every option in a made decision is selected, rejected (with a rationale) or a fallback (with an activation condition).
