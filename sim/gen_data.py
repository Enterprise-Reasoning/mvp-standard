#!/usr/bin/env python3
"""Generate the synthetic metric series. Minute 0 = 2026-10-28T09:00:00Z. Deterministic (seeded)."""
import json, random, pathlib
OUT = pathlib.Path(__file__).parent / "data"
N = 60

def ramp(m, start, end, lo, hi):
    return lo if m <= start else hi if m >= end else lo + (hi - lo) * (m - start) / (end - start)

def noisy(rng, v, pct=0.02):
    return round(v * (1 + rng.uniform(-pct, pct)), 2)

def scenario_a():
    """Promo starts at m20; recommendation prefetch traffic floods the shared backend; checkout 5xx follows pool saturation."""
    rng = random.Random(1)
    s = {k: [] for k in ["edge_request_rate", "reco_request_rate", "checkout_request_rate", "shared_backend_cpu_pct",
                         "backend_conn_pool_util_pct", "checkout_p95_ms", "checkout_5xx_pct", "checkout_api_cpu_pct"]}
    for m in range(N):
        reco = ramp(m, 20, 30, 300, 1400)
        chk = ramp(m, 20, 30, 400, 520)
        s["reco_request_rate"].append(noisy(rng, reco))
        s["checkout_request_rate"].append(noisy(rng, chk))
        s["edge_request_rate"].append(noisy(rng, reco + chk + 300))
        s["shared_backend_cpu_pct"].append(min(99, noisy(rng, ramp(m, 20, 29, 35, 97))))
        pool = min(100, noisy(rng, ramp(m, 20, 28, 40, 102)))
        s["backend_conn_pool_util_pct"].append(pool)
        s["checkout_p95_ms"].append(noisy(rng, ramp(m, 24, 31, 300, 2500), 0.04))
        s["checkout_5xx_pct"].append(round(max(0.1, noisy(rng, ramp(m, 25, 31, 0.2, 6.0), 0.05)), 2))
        s["checkout_api_cpu_pct"].append(noisy(rng, ramp(m, 20, 30, 45, 58)))
    events = [{"minute": 20, "type": "business", "description": "Promotion started (banner live)"},
              {"minute": 31, "type": "alarm", "description": "ALARM checkout_5xx_pct > 1% for 5 min"}]
    return {"now": 32, "series": s, "events": events}

def scenario_b():
    """No traffic change. checkout-api v412 deployed at m22 with feature flag new_payment_flow=on; 5xx starts immediately."""
    rng = random.Random(2)
    s = {k: [] for k in ["edge_request_rate", "reco_request_rate", "checkout_request_rate", "shared_backend_cpu_pct",
                         "backend_conn_pool_util_pct", "checkout_p95_ms", "checkout_5xx_pct", "checkout_api_cpu_pct",
                         "payment_gateway_timeouts_per_min"]}
    for m in range(N):
        s["reco_request_rate"].append(noisy(rng, ramp(m, 20, 30, 300, 360)))
        s["checkout_request_rate"].append(noisy(rng, ramp(m, 20, 30, 400, 470)))
        s["edge_request_rate"].append(noisy(rng, ramp(m, 20, 30, 1000, 1150)))
        s["shared_backend_cpu_pct"].append(noisy(rng, ramp(m, 20, 30, 35, 41)))
        s["backend_conn_pool_util_pct"].append(noisy(rng, ramp(m, 20, 30, 40, 46)))
        s["checkout_api_cpu_pct"].append(noisy(rng, ramp(m, 20, 30, 45, 49)))
        s["checkout_p95_ms"].append(noisy(rng, ramp(m, 22, 24, 300, 340), 0.04))
        s["checkout_5xx_pct"].append(round(max(0.1, noisy(rng, ramp(m, 22, 26, 0.2, 5.5), 0.05)), 2))
        s["payment_gateway_timeouts_per_min"].append(round(noisy(rng, ramp(m, 22, 25, 2, 180), 0.05)))
    events = [{"minute": 20, "type": "business", "description": "Promotion started (banner live)"},
              {"minute": 22, "type": "deploy", "description": "checkout-api v411 -> v412 (new payment client; flag new_payment_flow=on)"},
              {"minute": 28, "type": "alarm", "description": "ALARM checkout_5xx_pct > 1% for 3 min"}]
    return {"now": 30, "series": s, "events": events}

if __name__ == "__main__":
    for name, fn in [("scenario_a", scenario_a), ("scenario_b", scenario_b)]:
        d = fn()
        d["base_time"] = "2026-10-28T09:00:00Z"
        (OUT / f"{name}.json").write_text(json.dumps(d, indent=1))
        print("wrote", name)
