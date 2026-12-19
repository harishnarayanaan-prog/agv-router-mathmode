"""2G. Parity check between index.html JS planner and python/algo.py."""
import json
import os
import subprocess
import tempfile

import algo
import common


def main():
    os.makedirs("results", exist_ok=True)
    common.setP()
    instances = []
    py_results = []
    seeds = [101, 102, 103, 104, 105, 106]
    blocked = sorted(common.DEFAULT_BLOCKED)

    for seed in seeds:
        grid, agents = common.make_instance(8, 4, seed, common.DEFAULT_BLOCKED)
        order = list(range(len(agents)))
        paths = algo.prioritized(grid, agents, order, mode="full")
        instances.append(dict(
            seed=seed,
            size=8,
            blocked=[list(b) for b in blocked],
            agents=[[list(s), h0, list(g)] for s, h0, g in agents],
        ))
        if paths is None:
            py_results.append(dict(seed=seed, solved=False))
        else:
            cost = algo.fleet_cost(paths, "full")
            routes = [[[f"{v[0]},{v[1]}", h, t] for v, h, t, _ in paths[i]] for i in order]
            py_results.append(dict(seed=seed, solved=True, cost=cost, routes=routes))

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(dict(instances=instances), tf)
        tf_path = tf.name

    try:
        proc = subprocess.run(["node", "tools/parity.js", tf_path], capture_output=True, text=True, check=True)
        js_results = json.loads(proc.stdout)
    finally:
        os.unlink(tf_path)

    report = []
    all_pass = True
    for py_r, js_r in zip(py_results, js_results):
        ok = (
            py_r["solved"] == js_r["solved"]
            and (
                not py_r["solved"]
                or (abs(py_r["cost"] - js_r["cost"]) < 1e-6 and py_r["routes"] == js_r["routes"])
            )
        )
        if not ok:
            all_pass = False
        status = "PASS" if ok else "FAIL"
        print(f"Seed {py_r['seed']}: {status} (py_cost={py_r.get('cost'):.4f}, js_cost={js_r.get('cost'):.4f})")
        report.append(dict(seed=py_r["seed"], status=status, py_cost=py_r.get("cost"), js_cost=js_r.get("cost")))

    with open("results/parity.json", "w", encoding="utf-8") as f:
        json.dump(dict(all_pass=all_pass, cases=report), f, indent=2)


if __name__ == "__main__":
    main()
