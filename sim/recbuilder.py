"""Compact builder for valid v0.2 Decision Records (used to generate history and stub agents)."""
import copy

PRODUCER, CONSUMER, COMMANDER = "actor-producer", "actor-consumer", "actor-commander"
CONTRIBUTORS = [
    {"id": PRODUCER, "type": "ai_agent", "name": "Diagnosis agent", "role": "producer"},
    {"id": CONSUMER, "type": "ai_agent", "name": "Decision agent", "role": "consumer"},
    {"id": COMMANDER, "type": "human", "name": "Incident commander", "role": "decision_owner"},
]

def pending_record(rid, ts, question, event, event_at, context, evidence, claims, steps, options,
                   recommended, rec_rationale, requirements, oversight_mode="approval", policy_refs=(),
                   objectives=None, extensions=None):
    """evidence: (id, desc, source, observed_at); claims: (id, statement, evidence_refs, uncertainty, would_change_if);
    steps: (id, type, desc, inputs, outputs); options: dicts with id, rank, desc, adv, comp, outcomes, [for, against]."""
    return {
        "schema_version": "0.2",
        "record": {"id": rid, "version": "1", "status": "draft", "created_at": ts, "updated_at": ts,
                   "previous_version_ref": None, "plan_ref": None, "contributors": copy.deepcopy(CONTRIBUTORS)},
        "objectives": objectives or [
            {"id": "obj-checkout", "description": "Preserve successful customer checkout during the promotion",
             "priority": 1, "success_criteria": [{"description": "Checkout 5xx rate returns toward baseline (0.2%)"}]},
            {"id": "obj-reliability", "description": "Maintain overall service reliability", "priority": 2,
             "success_criteria": []}],
        "question": question,
        "event": {"description": event, "occurred_at": event_at, "scope": "checkout API"},
        "context": {"description": context, "baseline": {"description": "p95 latency 300 ms; 5xx rate 0.2%"},
                    "constraints": [], "definition_refs": []},
        "evidence": [{"id": i, "kind": "observation", "description": d, "source_ref": s, "observed_at": t,
                      "limitations": []} for i, d, s, t in evidence],
        "claims": [{"id": i, "about": "situation", "statement": st, "evidence_refs": list(er),
                    "uncertainty": {"description": u, "assessment": None, "would_change_if": w}}
                   for i, st, er, u, w in claims],
        "options": [{"id": o["id"], "rank": o["rank"], "description": o["desc"], "proposed_by_ref": PRODUCER,
                     "supporting_evidence_refs": o.get("for", []), "opposing_evidence_refs": o.get("against", []),
                     "objectives_advanced_refs": o["adv"], "objectives_compromised_refs": o["comp"],
                     "possible_outcomes": [{"description": x} for x in o["outcomes"]],
                     "uncertainties": [{"description": x} for x in o.get("unc", [])]} for o in options],
        "reasoning": [{"id": i, "producer_ref": PRODUCER, "type": t, "description": d, "input_refs": list(a),
                       "output_refs": list(b), "rationale": None} for i, t, d, a, b in steps],
        "recommendation": {"recommended_option_refs": list(recommended), "rationale": rec_rationale,
                           "producer_ref": PRODUCER},
        "decision_authority": {"oversight_mode": oversight_mode, "policy_refs": list(policy_refs),
                               "requirements": [{"id": r["id"], "description": r["desc"],
                                                 "option_refs": r["options"], "approver_role": "incident_commander"}
                                                for r in requirements],
                               "approvals": [], "escalation_conditions": []},
        "decision": {"id": "dec-1", "status": "pending", "selected_option_refs": [], "rejected_options": [],
                     "fallback_options": []},
        "execution": {"status": "not_recorded", "actions": []},
        "outcomes": [],
        "extensions": extensions or {},
    }

def decide(rec, ts, selected, decided_by, rationale, approvals=(), rejected=(), fallbacks=(),
           action=None, outcome=None, status="approved"):
    """approvals: (requirement_ref, result, by, rationale); rejected: (opt, why); fallbacks: (opt, condition);
    action: description of the executed action; outcome: (description, evidence_id) or None."""
    r = copy.deepcopy(rec)
    r["record"].update({"status": status, "updated_at": ts})
    r["decision_authority"]["approvals"] = [
        {"id": f"appr-{n+1}", "requirement_ref": q, "result": res, "decided_by_ref": by, "decided_at": ts,
         "rationale": why} for n, (q, res, by, why) in enumerate(approvals)]
    r["decision"].update({
        "status": "made", "selected_option_refs": [selected], "decided_by_ref": decided_by, "decided_at": ts,
        "rationale": rationale,
        "rejected_options": [{"option_ref": o, "rationale": w} for o, w in rejected],
        "fallback_options": [{"option_ref": o, "activation_conditions": [{"description": c}], "rationale": None}
                             for o, c in fallbacks]})
    if action:
        r["execution"] = {"status": "completed" if outcome else "planned",
                          "actions": [{"id": "act-1", "description": action, "option_ref": selected,
                                       "performed_by_ref": decided_by if decided_by == CONSUMER else CONSUMER,
                                       "performed_at": ts}]}
    if outcome:
        desc, ev = outcome
        r["outcomes"] = [{"id": "out-1", "description": desc, "observed_at": ts, "decision_ref": "dec-1",
                          "evidence_refs": [ev]}]
    return r
