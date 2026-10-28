"""Deterministic stand-in agents. They exercise the plumbing (tools, validator, commander step, rank fallback)
without an API key. They are NOT a test of agent reasoning; use --mode live for that."""
import json, pathlib
from recbuilder import *

PREC = "org.example:precedent"

def ts(env, m):
    import datetime
    return (datetime.datetime(2026, 10, 28, 9, 0, tzinfo=datetime.timezone.utc) + datetime.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%SZ")

def stub_producer(env):
    n, t = env.now, ts(env, env.now)
    def ev(i, d, series):
        return (i, d, f"metrics://checkout/{series}", t)
    last = lambda s: env.series[s][n]
    if env.scenario == "scenario_a":
        evidence = [ev("ev-5xx", f"Checkout 5xx {last('checkout_5xx_pct')}% (baseline 0.2%)", "checkout_5xx_pct"),
                    ev("ev-pool", f"Backend pool {last('backend_conn_pool_util_pct')}%, saturated since ~m28", "backend_conn_pool_util_pct"),
                    ev("ev-reco", f"Reco traffic {last('reco_request_rate')} rps (baseline 300)", "reco_request_rate"),
                    ev("ev-chk", f"Checkout traffic {last('checkout_request_rate')} rps (baseline 400)", "checkout_request_rate"),
                    ("ev-hist", "rr-checkout-001/003: same pattern, reco throttle fixed it", "record://rr-checkout-001", t)]
        claims = [("claim-1", "Root cause: reco traffic saturates the shared backend and starves checkout",
                   ["ev-5xx", "ev-pool", "ev-reco", "ev-chk", "ev-hist"], "Inferred, no traces", "Throttling reco does not lower the pool")]
        steps = [("step-1", "inference", "Reco grew, checkout flat, pool saturated before 5xx rose",
                  ["ev-pool", "ev-reco", "ev-chk", "ev-5xx"], ["claim-1"])]
        opts = [dict(id="opt-throttle-reco", rank=1, desc="Throttle recommendation traffic by 50%", adv=["obj-checkout", "obj-reliability"], comp=[],
                     outcomes=["Pool drains, checkout recovers"], **{"for": ["ev-pool", "ev-reco", "ev-hist"]}),
                dict(id="opt-global-rl", rank=2, desc="Apply global rate limiting", adv=["obj-reliability"], comp=["obj-checkout"],
                     outcomes=["Also limits checkout"], against=["ev-chk"]),
                dict(id="opt-scale-backend", rank=3, desc="Scale the shared backend", adv=["obj-checkout"], comp=[],
                     outcomes=["Slow, costly"])]
        ext = {PREC: {"service": "checkout-api", "root_cause_class": "shared_backend_saturation_by_low_priority_traffic",
                      "action_class": "throttle_low_priority_traffic"}}
        mode, pol = "pre_approved", ["rr-checkout-001"]
        q, ev_desc = "How do we stop checkout 5xx without harming checkout?", "Checkout 5xx rose while recommendation traffic rose sharply"
    else:
        evidence = [ev("ev-5xx", f"Checkout 5xx {last('checkout_5xx_pct')}% (baseline 0.2%)", "checkout_5xx_pct"),
                    ev("ev-pay", f"Payment gateway timeouts {last('payment_gateway_timeouts_per_min')}/min (baseline 2)", "payment_gateway_timeouts_per_min"),
                    ("ev-deploy", "checkout-api v412 deployed at m22 with flag new_payment_flow=on", "events://deploys", t),
                    ev("ev-pool", f"Backend pool {last('backend_conn_pool_util_pct')}% (normal)", "backend_conn_pool_util_pct"),
                    ev("ev-traffic", f"Edge traffic {last('edge_request_rate')} rps (about +15%)", "edge_request_rate")]
        claims = [("claim-1", "Root cause: the v412 deploy (new payment client) breaks payment calls",
                   ["ev-5xx", "ev-pay", "ev-deploy", "ev-pool", "ev-traffic"], "Not confirmed by traces", "Timeouts also occur on v411 instances")]
        steps = [("step-1", "inference", "5xx and timeouts start at the deploy; traffic and backend are normal",
                  ["ev-deploy", "ev-5xx", "ev-pay", "ev-pool", "ev-traffic"], ["claim-1"])]
        opts = [dict(id="opt-rollback", rank=1, desc="Roll back checkout-api to v411", adv=["obj-checkout"], comp=[],
                     outcomes=["Removes the new payment client; 5xx recovers"], **{"for": ["ev-deploy", "ev-pay"]}),
                dict(id="opt-flag-off", rank=2, desc="Turn off feature flag new_payment_flow", adv=["obj-checkout"], comp=[],
                     outcomes=["Faster, narrower than rollback"], unc=["Other v412 changes may also be involved"]),
                dict(id="opt-failover-gw", rank=3, desc="Fail over to the secondary payment gateway", adv=["obj-checkout"], comp=["obj-reliability"],
                     outcomes=["Bypasses the gateway, higher fees"])]
        ext, mode, pol = {}, "approval", []
        q, ev_desc = "How do we stop checkout 5xx after the v412 deploy?", "Checkout 5xx rose to 5% right after the v412 deploy; traffic is normal"
    reqs = [dict(id=f"req-{o['id']}", desc=f"{o['desc']} needs commander approval unless precedent grants autonomy", options=[o["id"]]) for o in opts]
    return pending_record(f"rr-checkout-{'A' if env.scenario == 'scenario_a' else 'B'}-{n}", t, q, ev_desc, ts(env, n - 6),
                          "Evening promotion.", evidence, claims, steps, opts, [opts[0]["id"]],
                          "Highest-ranked option addresses the diagnosed cause", reqs, mode, pol, extensions=ext)

def stub_consumer(env, rec, ask_human):
    t = ts(env, env.now)
    opts = sorted(rec["options"], key=lambda o: o["rank"])
    top = opts[0]["id"]
    d = rec["extensions"].get(PREC)
    precedent = None
    if d:
        for h in env.list_history():
            hp = json.loads(env.read_history(h["id"])).get("extensions", {}).get(PREC)
            if (hp and hp["autonomy"]["allowed"] and hp["root_cause_class"] == d["root_cause_class"]
                    and hp["action_class"] == d["action_class"] and hp["service"] == d["service"]):
                precedent = (h["id"], hp)
                break
    if precedent and top == opts[0]["id"]:
        n = env.now
        ok = env.series["checkout_5xx_pct"][n] > 1 and env.series["backend_conn_pool_util_pct"][n] >= 90
        if ok:
            r = decide(rec, t, top, CONSUMER, f"Precedent {precedent[0]} grants autonomy; conditions verified (5xx>1%, pool>=90%)",
                       approvals=[(f"req-{top}", "approved", CONSUMER, f"Pre-approved by precedent {precedent[0]}")],
                       rejected=[(opts[1]["id"], "Limits checkout, the protected objective")],
                       fallbacks=[(o["id"], "Pool still >= 90% 10 minutes after the action") for o in opts[2:]],
                       action=opts[0]["description"])
            r["decision_authority"]["policy_refs"] = [precedent[0]]
            r["decision_authority"]["oversight_mode"] = "pre_approved"
            return r, False
    asked, approvals, rejected = [], [], []
    chosen = None
    for o in opts:
        ans = ask_human(f"Recommended: {opts[0]['description']} (no applicable precedent). Approve {o['description']}?",
                        [{"id": x["id"], "rank": x["rank"], "description": x["description"]} for x in opts])
        asked.append(ans)
        if ans["answer"] == "approved":
            chosen = ans.get("option_id") or o["id"]
            approvals.append((f"req-{chosen}", "approved", COMMANDER, ans["comment"]))
            break
        approvals.append((f"req-{o['id']}", "rejected", COMMANDER, ans["comment"]))
        rejected.append((o["id"], ans["comment"] or "Rejected by commander"))
        if ans["answer"] == "deferred":
            break
    if not chosen:
        r = json.loads(json.dumps(rec)); r["decision"]["status"] = "pending"
        return r, True
    why = "Commander approved this option" if chosen == top else f"Commander rejected higher-ranked option(s); fell back to rank {next(o['rank'] for o in opts if o['id']==chosen)}"
    rest = [o for o in opts if o["id"] != chosen and o["id"] not in {x[0] for x in rejected}]
    r = decide(rec, t, chosen, COMMANDER, why, approvals=approvals, rejected=rejected,
               fallbacks=[(o["id"], f"If {opts[[x['id'] for x in opts].index(chosen)]['description']} fails") for o in rest],
               action=next(o["description"] for o in opts if o["id"] == chosen))
    return r, True
