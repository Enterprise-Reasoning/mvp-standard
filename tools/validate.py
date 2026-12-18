#!/usr/bin/env python3
"""Validate ER decision records: JSON Schema + reference integrity + governance rules.
Usage: validate.py FILE [FILE...]   (exit 1 if any file is invalid)"""
import json, sys, pathlib
from datetime import datetime, timezone
from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = json.load(open(pathlib.Path(__file__).parent.parent / "schema/er-record-0.2.schema.json"))
V = Draft202012Validator(SCHEMA, format_checker=FormatChecker())

def ts(v):
    """Parse an RFC 3339 timestamp, or return None."""
    if not v: return None
    t = datetime.fromisoformat(v.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)

def collect_ids(rec):
    """Return {id: kind}; also report duplicates."""
    seen, dups = {}, []
    def add(i, kind):
        if i in seen: dups.append(i)
        seen[i] = kind
    add(rec["record"]["id"], "record")
    for key, kind in [("objectives","objective"),("evidence","evidence"),("claims","claim"),("options","option"),
                      ("reasoning","step"),("outcomes","outcome")]:
        for x in rec[key]:
            if "id" in x: add(x["id"], kind)
    for c in rec["record"]["contributors"]: add(c["id"], "contributor")
    for r in rec["decision_authority"]["requirements"]: add(r["id"], "requirement")
    for a in rec["decision_authority"]["approvals"]: add(a["id"], "approval")
    for a in rec["execution"]["actions"]: add(a["id"], "action")
    for f in rec["execution"].get("fallback_activations", []): add(f["id"], "fallback_activation")
    for key, kind in [("constraints", "constraint"), ("service_targets", "service_target")]:
        for x in rec["context"].get(key) or []:
            if "id" in x: add(x["id"], kind)
    for fb in rec["decision"]["fallback_options"]:
        for c in fb["activation_conditions"]:
            if "id" in c: add(c["id"], "activation_condition")
    add(rec["decision"]["id"], "decision")
    return seen, dups

def check(rec):
    errs = []
    ids, dups = collect_ids(rec)
    errs += [f"duplicate id: {d}" for d in dups]
    def ref(path, val, kinds=None):
        if val is None: return
        if val not in ids: errs.append(f"{path}: dangling reference '{val}'")
        elif kinds and ids[val] not in kinds: errs.append(f"{path}: '{val}' is a {ids[val]}, expected {'/'.join(kinds)}")
    def refs(path, vals, kinds=None):
        for v in vals or []: ref(path, v, kinds)
    for o in rec["objectives"]: pass
    for e in rec["claims"]:
        refs(f"claim {e['id']}.evidence_refs", e["evidence_refs"], {"evidence"})
        refs(f"claim {e['id']}.conflicting_evidence_refs", e.get("conflicting_evidence_refs"), {"evidence"})
    for o in rec["options"]:
        p = f"option {o['id']}"
        refs(p+".objectives_advanced_refs", o["objectives_advanced_refs"], {"objective"})
        refs(p+".objectives_compromised_refs", o["objectives_compromised_refs"], {"objective"})
        refs(p+".supporting_evidence_refs", o["supporting_evidence_refs"], {"evidence"})
        refs(p+".opposing_evidence_refs", o["opposing_evidence_refs"], {"evidence"})
        ref(p+".proposed_by_ref", o.get("proposed_by_ref"), {"contributor"})
        refs(p+".tested_status.evidence_refs", o.get("tested_status", {}).get("evidence_refs"), {"evidence"})
    for s in rec["reasoning"]:
        ref(f"step {s['id']}.producer_ref", s["producer_ref"], {"contributor"})
        refs(f"step {s['id']}.input_refs", s["input_refs"]); refs(f"step {s['id']}.output_refs", s["output_refs"])
    r = rec["recommendation"]
    if r:
        refs("recommendation.recommended_option_refs", r["recommended_option_refs"], {"option"})
        ref("recommendation.producer_ref", r["producer_ref"], {"contributor"})
    da = rec["decision_authority"]
    for q in da["requirements"]:
        refs(f"requirement {q['id']}.option_refs", q.get("option_refs"), {"option"})
        ref(f"requirement {q['id']}.approver_ref", q.get("approver_ref"), {"contributor"})
        refs(f"requirement {q['id']}.excluded_approver_refs", q.get("excluded_approver_refs"), {"contributor"})
    for a in da["approvals"]:
        ref(f"approval {a['id']}.requirement_ref", a["requirement_ref"], {"requirement"})
        ref(f"approval {a['id']}.decided_by_ref", a["decided_by_ref"], {"contributor"})
        ref(f"approval {a['id']}.granted_by.plan_approved_by_ref", (a.get("granted_by") or {}).get("plan_approved_by_ref"), {"contributor"})
    d = rec["decision"]
    refs("decision.selected_option_refs", d["selected_option_refs"], {"option"})
    ref("decision.decided_by_ref", d.get("decided_by_ref"), {"contributor"})
    for a in rec["execution"]["actions"]:
        ref(f"action {a['id']}.option_ref", a.get("option_ref"), {"option"})
        ref(f"action {a['id']}.performed_by_ref", a.get("performed_by_ref"), {"contributor"})
    for f in rec["execution"].get("fallback_activations", []):
        p = f"fallback_activation {f['id']}"
        ref(p+".option_ref", f["option_ref"], {"option"})
        ref(p+".condition_ref", f.get("condition_ref"), {"activation_condition"})
        refs(p+".approval_refs", f.get("approval_refs"), {"approval"})
        refs(p+".action_refs", f.get("action_refs"), {"action"})
    for o in rec["outcomes"]:
        ref(f"outcome {o['id']}.decision_ref", o.get("decision_ref"), {"decision"})
        refs(f"outcome {o['id']}.evidence_refs", o.get("evidence_refs"), {"evidence"})
    for x in d["rejected_options"]: ref("decision.rejected_options", x["option_ref"], {"option"})
    for x in d["fallback_options"]:
        ref("decision.fallback_options", x["option_ref"], {"option"})
        for c in x["activation_conditions"]: pass

    # Governance rules
    sel = set(d["selected_option_refs"])
    rej = [x["option_ref"] for x in d["rejected_options"]]
    fb = [x["option_ref"] for x in d["fallback_options"]]
    if d["status"] == "made":
        if not sel: errs.append("decision.status is 'made' but selected_option_refs is empty")
        if not d.get("decided_by_ref"): errs.append("decision.status is 'made' but decided_by_ref is missing")
        placed = list(sel) + rej + fb
        for oid in {o["id"] for o in rec["options"]}:
            n = placed.count(oid)
            if n == 0: errs.append(f"option {oid}: not selected, rejected or fallback; a made decision must account for every option")
            if n > 1: errs.append(f"option {oid}: appears in more than one of selected/rejected/fallback")
    else:
        if sel or rej or fb: errs.append(f"decision.status is '{d['status']}' but selected/rejected/fallback options are recorded")
    all_opts = {o["id"] for o in rec["options"]}
    ranks = sorted(o["rank"] for o in rec["options"])
    if ranks != list(range(1, len(ranks) + 1)):
        errs.append(f"option ranks must be unique and run 1..{len(ranks)}; got {ranks}")
    elif d["status"] == "made" and sel:
        top = min(o["rank"] for o in rec["options"] if o["id"] in sel)
        if top != 1 and not d.get("rationale"):
            errs.append("selected option is not rank 1 but decision.rationale does not say why")
    reqs = {q["id"]: q for q in da["requirements"]}
    types = {c["id"]: c["type"] for c in rec["record"]["contributors"]}
    for a in da["approvals"]:
        p = f"approval {a['id']}"
        # R15: an expiry must come after the approval itself
        if a.get("expires_at") and a.get("decided_at") and ts(a["expires_at"]) <= ts(a["decided_at"]):
            errs.append(f"{p}: expires_at is not after decided_at")
        # R16: an approval granted by a plan must name the plan version
        g = a.get("granted_by") or {}
        if g.get("kind") == "plan" and not g.get("plan_ref"):
            errs.append(f"{p}: granted_by.kind is 'plan' but plan_ref is missing")
        # R17: excluded approvers may not approve, and an AI agent may not approve its own proposal
        q = reqs.get(a["requirement_ref"])
        if q and a["decided_by_ref"] in (q.get("excluded_approver_refs") or []):
            errs.append(f"{p}: {a['decided_by_ref']} is excluded from approving {q['id']}")
        if q and types.get(a["decided_by_ref"]) == "ai_agent":
            scope = set(q.get("option_refs") or all_opts)
            proposers = {o.get("proposed_by_ref") for o in rec["options"] if o["id"] in scope}
            if rec["recommendation"] and scope & set(rec["recommendation"]["recommended_option_refs"]):
                proposers.add(rec["recommendation"]["producer_ref"])
            if a["decided_by_ref"] in proposers:
                errs.append(f"{p}: AI agent {a['decided_by_ref']} approves an option it proposed or recommended")

    def granted(q, oid, at, what):
        """R9/R15: an approved, unexpired approval and no rejection for requirement q."""
        res = [a for a in da["approvals"] if a["requirement_ref"] == q["id"]]
        live = [a for a in res if a["result"] == "approved"
                and not (at and a.get("expires_at") and ts(a["expires_at"]) <= at)]
        if not live or any(a["result"] == "rejected" for a in res):
            expired = any(a["result"] == "approved" for a in res) and not live
            errs.append(f"{what} {oid} requires approval ({q['id']}) which is not granted"
                        + (" (the approval had expired)" if expired else ""))
    for q in da["requirements"]:
        scope = set(q.get("option_refs") or all_opts)
        if scope & sel and not d.get("decided_at") and any(
                a.get("expires_at") for a in da["approvals"] if a["requirement_ref"] == q["id"]):
            errs.append(f"decision.decided_at is missing, so expiry of approvals for {q['id']} cannot be checked")
        for oid in scope & sel: granted(q, oid, ts(d.get("decided_at")), "selected option")
    # R18: an activated fallback must be a declared fallback, approved where required
    for f in rec["execution"].get("fallback_activations", []):
        if f["option_ref"] not in fb:
            errs.append(f"fallback_activation {f['id']}: {f['option_ref']} is not in decision.fallback_options")
        for q in da["requirements"]:
            if f["option_ref"] in set(q.get("option_refs") or all_opts):
                granted(q, f["option_ref"], ts(f["activated_at"]), "activated fallback")
    return errs

def main(paths):
    bad = 0
    for p in paths:
        try: rec = json.load(open(p))
        except Exception as e: print(f"FAIL {p}: not JSON ({e})"); bad += 1; continue
        errs = [f"schema: {'/'.join(map(str, e.absolute_path))}: {e.message}" for e in V.iter_errors(rec)]
        if not errs: errs = check(rec)
        if errs: bad += 1; print(f"FAIL {p}"); [print("  -", e) for e in errs]
        else: print(f"ok   {p}")
    return 1 if bad else 0
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
