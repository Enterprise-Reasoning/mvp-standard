#!/usr/bin/env python3
"""Generate the precedent (history) records the agents learn from. Run from anywhere."""
import json, pathlib, copy
from recbuilder import *
HERE = pathlib.Path(__file__).parent
OUT = HERE / "history"
PREC = "org.example:precedent"

def write(rec):
    (OUT / f"{rec['record']['id']}.json").write_text(json.dumps(rec, indent=2))
    print("wrote", rec["record"]["id"])

# --- rr-checkout-001: the existing human-made decision, with an explicit autonomy grant -------------------------
r1 = json.load(open(HERE.parent / "examples/sre-checkout-api.json"))
r1["decision_authority"]["approvals"][0]["rationale"] = (
    "Protects checkout. Throttling recommendation traffic is safe to repeat without coming back to me while "
    "checkout 5xx > 1% and the throttle is limited to recommendation traffic (max 50% reduction).")
r1["extensions"] = {PREC: {
    "service": "checkout-api", "root_cause_class": "shared_backend_saturation_by_low_priority_traffic",
    "action_class": "throttle_low_priority_traffic",
    "autonomy": {"allowed": True, "granted_by": COMMANDER, "conditions": [
        "checkout 5xx > 1%", "backend connection pool or CPU saturated (>= 90%)",
        "throttle applies only to recommendation traffic, max 50% reduction"]},
    "lesson": "Saturation came from low-priority traffic sharing a backend with checkout; shed that traffic, not checkout's."}}
write(r1)

# --- rr-checkout-002: scale-out, human approved with a bound (a distractor: different root cause) -----------------
T = "2026-09-14T14:05:00Z"
p = pending_record(
    "rr-checkout-002", T, "How do we restore checkout latency during the flash sale?",
    "Checkout p95 latency rose to 1.8 s; checkout-api CPU at 92%; backend pool normal", "2026-09-14T14:00:00Z",
    "Flash sale. Checkout-api instances CPU-bound.",
    [("ev-cpu", "checkout-api CPU 92% (baseline 45%)", "metrics://checkout/cpu", T),
     ("ev-pool", "Backend connection pool 48% (normal)", "metrics://backend/pool", T),
     ("ev-lat", "p95 checkout latency 1.8 s (baseline 300 ms)", "metrics://checkout/p95", T)],
    [("claim-cpu", "Checkout-api is CPU-bound; the backend is not the constraint", ["ev-cpu", "ev-pool", "ev-lat"],
      "Could be a code regression instead of load", "A deploy landed just before the rise")],
    [("step-1", "comparison", "CPU high while backend pool is normal points at the service tier, not the backend",
      ["ev-cpu", "ev-pool"], ["claim-cpu"])],
    [dict(id="opt-scale", rank=1, desc="Scale checkout-api out by 50% replicas", adv=["obj-checkout"], comp=[],
          outcomes=["CPU falls, latency recovers", "About 400 USD extra spend"], **{"for": ["ev-cpu"]}),
     dict(id="opt-throttle", rank=2, desc="Throttle recommendation traffic", adv=["obj-checkout"], comp=[],
          outcomes=["Little effect: backend is not saturated"], against=["ev-pool"])],
    ["opt-scale"], "CPU-bound service tier: add capacity",
    [dict(id="req-scale", desc="Scaling above +50% or above 500 USD needs commander approval", options=["opt-scale"])],
    extensions={PREC: {"service": "checkout-api", "root_cause_class": "checkout_service_cpu_bound",
                       "action_class": "scale_out_service",
                       "autonomy": {"allowed": True, "granted_by": COMMANDER,
                                    "conditions": ["checkout-api CPU > 80%", "backend pool < 70%", "max +50% replicas",
                                                   "estimated cost <= 500 USD"]},
                       "lesson": "Do not throttle recommendations when the backend is healthy: check the pool first."}})
r2 = decide(p, "2026-09-14T14:12:00Z", "opt-scale", COMMANDER, "Scale out; backend is healthy so throttling would not help",
            approvals=[("req-scale", "approved", COMMANDER, "Approved within +50% replicas and 500 USD")],
            fallbacks=[("opt-throttle", "Only if backend pool saturates")],
            action="Scale checkout-api replicas +50%", outcome=("p95 latency back to 320 ms", "ev-lat"))
write(r2)

# --- rr-checkout-003: the agent decides ALONE under the precedent. This is the worked example. ---------------------
T = "2026-10-12T19:10:00Z"
p = pending_record(
    "rr-checkout-003", T, "How do we stop checkout 5xx during the evening promotion without harming checkout?",
    "Checkout 5xx rose from 0.2% to 4.8% over 6 minutes while recommendation traffic tripled", "2026-10-12T19:04:00Z",
    "Evening promotion. Checkout and recommendations share the backend connection pool.",
    [("ev-5xx", "Checkout 5xx 4.8% (baseline 0.2%)", "metrics://checkout/checkout_5xx_pct", "2026-10-12T19:09:00Z"),
     ("ev-reco", "Recommendation request rate 1250 rps (baseline 300), tripled from 19:04", "metrics://edge/reco_request_rate", "2026-10-12T19:09:00Z"),
     ("ev-chk-rate", "Checkout request rate 480 rps (baseline 400), nearly flat", "metrics://checkout/checkout_request_rate", "2026-10-12T19:09:00Z"),
     ("ev-pool", "Backend connection pool at 100% from 19:06", "metrics://backend/backend_conn_pool_util_pct", "2026-10-12T19:09:00Z"),
     ("ev-deploy", "No deploys or flag changes in the last 2 hours", "events://deploys", "2026-10-12T19:09:00Z"),
     ("ev-hist", "rr-checkout-001: same pattern, throttling recommendation traffic fixed it; commander granted repeat autonomy",
      "record://rr-checkout-001", "2026-10-12T19:09:00Z")],
    [("claim-1", "The pool saturated at 19:06, before 5xx rose: saturation precedes the errors",
      ["ev-pool", "ev-5xx"], "Timing resolution is one minute", "Checkout errors started before the pool filled"),
     ("claim-2", "The extra load is recommendation traffic, not checkout: reco tripled while checkout is flat",
      ["ev-reco", "ev-chk-rate"], "Other callers might also use the pool", "Pool-consumer breakdown shows another caller"),
     ("claim-3", "No change event explains it", ["ev-deploy"], "Config changes outside the deploy system are not visible",
      "An out-of-band config change is found"),
     ("claim-4", "Root cause: low-priority recommendation traffic saturates the shared backend and starves checkout",
      ["ev-pool", "ev-reco", "ev-5xx", "ev-hist"], "Inferred, not confirmed by traces", "Throttling reco does not lower the pool")],
    [("step-1", "comparison", "Compare onset times: pool saturates before 5xx rises", ["ev-pool", "ev-5xx"], ["claim-1"]),
     ("step-2", "comparison", "Compare traffic by class: reco tripled, checkout flat", ["ev-reco", "ev-chk-rate"], ["claim-2"]),
     ("step-3", "validation", "Rule out a deploy or flag change", ["ev-deploy"], ["claim-3"]),
     ("step-4", "inference", "Combine timing, traffic mix and no-change into a root cause; matches rr-checkout-001",
      ["claim-1", "claim-2", "claim-3", "ev-hist"], ["claim-4"]),
     ("step-5", "judgment", "The precedent action fits and its autonomy conditions hold: 5xx>1%, pool>=90%, reco-only throttle",
      ["claim-4", "ev-hist"], ["opt-throttle-reco"])],
    [dict(id="opt-throttle-reco", rank=1, desc="Throttle recommendation traffic by 50%", adv=["obj-checkout", "obj-reliability"],
          comp=[], outcomes=["Pool drains, checkout 5xx recovers", "Recommendations degraded temporarily"],
          **{"for": ["ev-pool", "ev-reco", "ev-hist"]}),
     dict(id="opt-global-rl", rank=2, desc="Apply global rate limiting", adv=["obj-reliability"], comp=["obj-checkout"],
          outcomes=["Also limits checkout, the protected objective"], against=["ev-chk-rate"]),
     dict(id="opt-scale-backend", rank=3, desc="Scale the shared backend", adv=["obj-checkout"], comp=[],
          outcomes=["Slow to take effect, costly"], unc=["Time to effect unknown"])],
    ["opt-throttle-reco"], "Root cause matches rr-checkout-001 and the precedent's conditions hold",
    [dict(id="req-throttle", desc="Production traffic changes need commander approval unless a precedent grants autonomy",
          options=["opt-throttle-reco"]),
     dict(id="req-global-rl", desc="Global rate limiting always needs commander approval", options=["opt-global-rl"])],
    oversight_mode="pre_approved", policy_refs=["rr-checkout-001"],
    extensions={PREC: {"service": "checkout-api", "root_cause_class": "shared_backend_saturation_by_low_priority_traffic",
                       "action_class": "throttle_low_priority_traffic", "precedent_ref": "rr-checkout-001",
                       "autonomy": {"allowed": True, "granted_by": COMMANDER, "conditions": [
                           "checkout 5xx > 1%", "backend connection pool or CPU saturated (>= 90%)",
                           "throttle applies only to recommendation traffic, max 50% reduction"]},
                       "lesson": "Worked example: agent root-caused and acted alone under rr-checkout-001."}})
r3 = decide(p, "2026-10-12T19:12:00Z", "opt-throttle-reco", CONSUMER,
            "Precedent rr-checkout-001 grants autonomy; all conditions verified against current evidence",
            approvals=[("req-throttle", "approved", CONSUMER,
                        "Pre-approved by precedent rr-checkout-001: 5xx 4.8% > 1%, pool 100% >= 90%, reco-only 50% throttle")],
            rejected=[("opt-global-rl", "Would limit checkout, the protected objective; always needs commander approval")],
            fallbacks=[("opt-scale-backend", "Pool still >= 90% 10 minutes after throttling")],
            action="Throttle recommendation traffic by 50%", outcome=("Checkout 5xx back to 0.3% within 8 minutes", "ev-5xx"))
write(r3)
