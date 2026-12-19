"""1G. Extended parity check (16x10 demo grid, B1/B2/Proposed, replanning, and certified gap)."""
import csv
import json
import os
import subprocess
import tempfile

import algo
import common

DEMO_W, DEMO_H = 16, 10
DEMO_BLOCKED = {(x, y) for x in (3, 4, 7, 8, 11, 12) for y in (2, 3, 6, 7)}


def run_case(cid, agents, blocked, mode):
    grid = algo.build_grid(DEMO_W, DEMO_H, blocked)
    order = list(range(len(agents)))
    h_cache = {(a[2], mode): algo.cost_to_go(grid, a[2], mode) for a in agents}
    paths = algo.prioritized(grid, agents, order, mode=mode, h_cache=h_cache)
    inst = dict(
        id=cid,
        width=DEMO_W,
        height=DEMO_H,
        mode=mode,
        blocked=[list(b) for b in sorted(blocked)],
        agents=[[list(s), h0, list(g)] for s, h0, g in agents],
    )
    if paths is None:
        return inst, dict(id=cid, solved=False)
    cost = algo.fleet_cost(paths, mode)
    lb = sum(h_cache[(g, mode)][(s, h0)] for s, h0, g in agents)
    gap = (cost - lb) / lb if lb > 0 else 0.0
    routes = [[[f"{v[0]},{v[1]}", h, t] for v, h, t, _ in paths[i]] for i in order]
    return inst, dict(id=cid, solved=True, cost=cost, lb=lb, gap=gap, routes=routes)


def main():
    os.makedirs("results", exist_ok=True)
    common.setP()

    instances = []
    py_results = []

    # 12 seeds across N in {2, 4, 6} (4 seeds each) and all 3 modes = 36 cases
    seeds = [200 + s for s in range(12)]
    for idx, seed in enumerate(seeds):
        N = [2, 4, 6][idx % 3]
        _, agents = common.make_rect_instance(DEMO_W, DEMO_H, N, seed, blocked=DEMO_BLOCKED)
        for mode in ["dist", "turn", "full"]:
            cid = f"N{N}_s{seed}_{mode}"
            inst, py_r = run_case(cid, agents, DEMO_BLOCKED, mode)
            instances.append(inst)
            py_results.append((N, seed, mode, py_r))

    # +1 replanning scenario: take seed 201 (N=4), block an extra free cell on AGV 0's path and replan
    _, agents_rep = common.make_rect_instance(DEMO_W, DEMO_H, 4, 201, blocked=DEMO_BLOCKED)
    extra_block = (5, 4)
    if any(a[0] == extra_block or a[2] == extra_block for a in agents_rep):
        extra_block = (6, 4)
    blocked_rep = set(DEMO_BLOCKED) | {extra_block}
    for mode in ["dist", "turn", "full"]:
        cid = f"replan_s201_{mode}"
        inst, py_r = run_case(cid, agents_rep, blocked_rep, mode)
        instances.append(inst)
        py_results.append((4, 201, f"{mode}_replan", py_r))

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(dict(instances=instances), tf)
        tf_path = tf.name

    try:
        proc = subprocess.run(["node", "tools/parity.js", tf_path], capture_output=True, text=True, check=True)
        js_results = json.loads(proc.stdout)
    finally:
        os.unlink(tf_path)

    rows = []
    all_pass = True
    gap_checks = 0
    for (N, seed, mode, py_r), js_r in zip(py_results, js_results):
        if py_r["solved"] != js_r["solved"]:
            ok = False
            route_note = "solved mismatch"
            cost_diff = None
            gap_diff = None
        elif not py_r["solved"]:
            ok = True
            route_note = "both unsolved"
            cost_diff = 0.0
            gap_diff = 0.0
        else:
            cost_diff = abs(py_r["cost"] - js_r["cost"])
            gap_diff = abs(py_r["gap"] - js_r["gap"])
            ok = cost_diff < 1e-6 and gap_diff < 1e-6
            route_eq = (py_r["routes"] == js_r["routes"])
            route_note = "exact route match" if route_eq else "equal cost, different route"
            if mode == "full" and gap_checks < 6:
                gap_checks += 1
        if not ok:
            all_pass = False
        rows.append(dict(
            id=py_r["id"], N=N, seed=seed, mode=mode,
            status="PASS" if ok else "FAIL",
            py_cost=py_r.get("cost"), js_cost=js_r.get("cost"),
            cost_diff=cost_diff,
            py_gap_pct=(100 * py_r["gap"]) if py_r["solved"] else None,
            js_gap_pct=(100 * js_r["gap"]) if js_r["solved"] else None,
            gap_diff=gap_diff,
            route_note=route_note,
        ))

    with open("results/parity.json", "w", encoding="utf-8") as f:
        json.dump(dict(all_pass=all_pass, total=len(rows), cases=rows), f, indent=2)

    with open("results/parity.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    passed = sum(1 for r in rows if r["status"] == "PASS")
    diff_routes = sum(1 for r in rows if r["route_note"] == "equal cost, different route")
    print(f"Parity summary: {passed}/{len(rows)} PASS (tol=1e-6), equal-cost-different-route notes={diff_routes}")
    for r in rows[:9]:
        print(f"  {r['id']:18s}: {r['status']} cost_diff={r['cost_diff']:.2e} gap_diff={r['gap_diff']:.2e} ({r['route_note']})")


if __name__ == "__main__":
    main()
