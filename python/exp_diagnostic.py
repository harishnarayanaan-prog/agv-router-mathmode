"""1E. Diagnostic: for K=1 failures at N=10 on 8x8, check if failing AGV's start cell was crossed earlier."""
import json
import os
import random

import algo
import common


def main():
    os.makedirs("results", exist_ok=True)
    common.setP()
    N = 10
    seeds = [1000 + s for s in range(30)]
    total_failures = 0
    start_on_earlier_path = 0
    details = []

    for seed in seeds:
        grid, agents = common.make_instance(common.DEFAULT_MAP_SIZE, N, seed, common.DEFAULT_BLOCKED)
        rng = random.Random(seed)
        order = list(range(N))
        rng.shuffle(order)

        res = algo.Reservations()
        earlier_cells = set()
        h_cache = {(a[2], "full"): algo.cost_to_go(grid, a[2], "full") for a in agents}
        for i in order:
            start, h0, goal = agents[i]
            path = algo.plan(grid, start, h0, goal, res, h_cache[(goal, "full")], mode="full")
            if path is None:
                total_failures += 1
                hit = start in earlier_cells
                if hit:
                    start_on_earlier_path += 1
                details.append(dict(seed=seed, failing_agent=i, start=list(start), start_crossed_by_earlier=hit))
                break
            res.add(path)
            for v, _, _, _ in path:
                earlier_cells.add(v)

    frac = (start_on_earlier_path / total_failures) if total_failures else 0.0
    out = dict(
        note="Diagnostic only, not a proof",
        N=N,
        seeds=len(seeds),
        total_k1_failures=total_failures,
        start_crossed_by_earlier=start_on_earlier_path,
        fraction=frac,
        details=details,
    )
    with open("results/diagnostic_k1.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"Diagnostic (not a proof): N=10 K=1 failures={total_failures}/30, "
          f"start cell crossed by earlier AGV={start_on_earlier_path}/{total_failures} ({100*frac:.1f}%)")


if __name__ == "__main__":
    main()
