"""2A. Heuristic consistency, exactness, and turn formula verification."""
import csv
import itertools
import json
import os
import random

import algo
import common


def check_consistency():
    common.setP()
    grid = algo.build_grid(common.DEFAULT_MAP_SIZE, common.DEFAULT_MAP_SIZE, common.DEFAULT_BLOCKED)
    rng = random.Random(2026)
    goals = rng.sample(list(grid), 6)
    checked = 0
    violations = 0
    max_violation = 0.0
    for goal in goals:
        h_tab = algo.cost_to_go(grid, goal, "full")
        for v, outs in grid.items():
            for hv in range(4):
                hv_cost = h_tab[(v, hv)]
                for u, k in outs:
                    for sp in algo.P["speeds"]:
                        T, E = algo.move_cost(hv, k, sp)
                        c0 = algo.P["w_t"] * T + algo.P["w_e"] * E
                        rhs = c0 + h_tab[(u, k)]
                        checked += 1
                        if hv_cost > rhs + 1e-9:
                            violations += 1
                            max_violation = max(max_violation, hv_cost - rhs)
    return dict(goals=goals, checked=checked, violations=violations, max_violation=max_violation)


def check_exactness():
    common.setP()
    grid = algo.build_grid(common.DEFAULT_MAP_SIZE, common.DEFAULT_MAP_SIZE, common.DEFAULT_BLOCKED)
    rng = random.Random(3026)
    cells = list(grid)
    max_diff = 0.0
    queries = 200
    for _ in range(queries):
        start, goal = rng.sample(cells, 2)
        h0 = rng.randrange(4)
        h_tab = algo.cost_to_go(grid, goal, "full")
        path = algo.plan(grid, start, h0, goal, algo.Reservations(), h_tab, mode="full")
        assert path is not None, f"Failed single-AGV query {start}->{goal}"
        plan_cost = 0.0
        for (v, h, t, _), (w, h2, t2, sp) in zip(path, path[1:]):
            if v == w:
                plan_cost += algo.wait_cost("full")
            else:
                T, E = algo.move_cost(h, h2, sp)
                plan_cost += algo.P["w_t"] * T + algo.P["w_e"] * E
        diff = abs(plan_cost - h_tab[(start, h0)])
        max_diff = max(max_diff, diff)
    assert max_diff < 1e-9, f"Exactness failed: max_diff={max_diff}"
    return dict(queries=queries, max_diff=max_diff)


def check_turn_formula():
    pairs = [(1, 1), (2, 2), (3, 2), (3, 3), (4, 3), (5, 5), (6, 4), (8, 8)]
    rows = []
    for a, b in pairs:
        n = a + b
        tot = 0
        cnt = 0
        for pos in itertools.combinations(range(n), a):
            s = ["U"] * n
            for p in pos:
                s[p] = "R"
            tot += sum(s[i] != s[i + 1] for i in range(n - 1))
            cnt += 1
        bf = tot / cnt
        formula = (2 * a * b) / (a + b)
        diff = abs(bf - formula)
        assert diff < 1e-12
        rows.append(dict(a=a, b=b, paths=cnt, brute_force=bf, formula=formula, diff=diff))
    return rows


def main():
    os.makedirs("results", exist_ok=True)
    cons = check_consistency()
    ex = check_exactness()
    turns = check_turn_formula()

    out = dict(consistency=cons, exactness=ex, turn_formula=turns)
    with open("results/lemmas.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    with open("results/turn_formula.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["a", "b", "paths", "brute_force", "formula", "diff"])
        w.writeheader()
        w.writerows(turns)

    print(f"Consistency: checked={cons['checked']}, violations={cons['violations']}")
    print(f"Exactness: queries={ex['queries']}, max_diff={ex['max_diff']:.3e}")
    print("Turn formula: all 8 pairs matched 2ab/(a+b) exactly.")


if __name__ == "__main__":
    main()
