#!/usr/bin/env python3
"""Validate ER decision records: JSON Schema + reference integrity + governance rules.
Usage: validate.py FILE [FILE...]   (exit 1 if any file is invalid)"""
import json, sys, pathlib
from jsonschema import Draft202012Validator, FormatChecker

SCHEMA = json.load(open(pathlib.Path(__file__).parent.parent / "schema/er-record-0.2.schema.json"))
V = Draft202012Validator(SCHEMA, format_checker=FormatChecker())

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
    for a in da["approvals"]:
        ref(f"approval {a['id']}.requirement_ref", a["requirement_ref"], {"requirement"})
        ref(f"approval {a['id']}.decided_by_ref", a["decided_by_ref"], {"contributor"})
    d = rec["decision"]
    refs("decision.selected_option_refs", d["selected_option_refs"], {"option"})
    ref("decision.decided_by_ref", d.get("decided_by_ref"), {"contributor"})
    for a in rec["execution"]["actions"]:
        ref(f"action {a['id']}.option_ref", a.get("option_ref"), {"option"})
        ref(f"action {a['id']}.performed_by_ref", a.get("performed_by_ref"), {"contributor"})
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
    approvals = {}
    for a in da["approvals"]: approvals.setdefault(a["requirement_ref"], []).append(a["result"])
    for q in da["requirements"]:
        scope = set(q.get("option_refs") or all_opts)
        res = approvals.get(q["id"], [])
        for oid in scope & sel:
            if "approved" not in res or "rejected" in res:
                errs.append(f"selected option {oid} requires approval ({q['id']}) which is not granted")
        if "rejected" in res:
            pass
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
