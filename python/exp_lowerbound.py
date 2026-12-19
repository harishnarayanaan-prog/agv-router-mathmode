"""2B. Certified lower-bound gap experiment."""
import csv
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import algo
import common

TIME_BUDGET = 240.0


def main():
    t0 = time.time()
    os.makedirs("results", exist_ok=True)
    os.makedirs("docs", exist_ok=True)
    common.setP()

    Ns = [4, 6, 8, 10]
    Ks = [1, 10]
    seeds = [1000 + s for s in range(30)]

    partial_path = "results/lowerbound_partial.json"
    runs = []
    done_keys = set()
    if os.path.exists(partial_path):
        with open(partial_path, "r", encoding="utf-8") as f:
            runs = json.load(f)
            done_keys = {(r["N"], r["K"], r["seed"]) for r in runs}

    for N in Ns:
        for seed in seeds:
            grid, agents = common.make_instance(common.DEFAULT_MAP_SIZE, N, seed, common.DEFAULT_BLOCKED)
            h_cache = {(a[2], "full"): algo.cost_to_go(grid, a[2], "full") for a in agents}
            lb = sum(h_cache[(goal, "full")][(start, h0)] for start, h0, goal in agents)
            for K in Ks:
                if (N, K, seed) in done_keys:
                    continue
                if time.time() - t0 > TIME_BUDGET:
                    with open(partial_path, "w", encoding="utf-8") as f:
                        json.dump(runs, f, indent=2)
                    print("Time budget reached; saved partial results.")
                    return
                paths = common.best_of_k(grid, agents, K=K, mode="full", seed=seed)
                if paths is None:
                    runs.append(dict(N=N, K=K, seed=seed, solved=False, lb=lb, cost=None, gap_pct=None))
                else:
                    C = algo.fleet_cost(paths, "full")
                    gap = (C - lb) / lb
                    assert gap >= -1e-9, f"Gap bound negative: {gap} at N={N}, K={K}, seed={seed}"
                    runs.append(dict(N=N, K=K, seed=seed, solved=True, lb=lb, cost=C, gap_pct=100.0 * gap))
                done_keys.add((N, K, seed))
        with open(partial_path, "w", encoding="utf-8") as f:
            json.dump(runs, f, indent=2)

    summary = []
    for N in Ns:
        for K in Ks:
            sub = [r for r in runs if r["N"] == N and r["K"] == K]
            solved = [r["gap_pct"] for r in sub if r["solved"]]
            st = common.paired_stats(solved)
            summary.append(dict(
                N=N,
                K=K,
                solved=len(solved),
                total=len(sub),
                mean_gap_pct=st["mean"],
                ci_low_pct=st["ci_low"],
                ci_high_pct=st["ci_high"],
                max_gap_pct=max(solved) if solved else None,
                min_gap_pct=min(solved) if solved else None,
            ))

    with open("results/lowerbound.json", "w", encoding="utf-8") as f:
        json.dump(dict(has_scipy=common.HAS_SCIPY, summary=summary, runs=runs), f, indent=2)

    with open("results/lowerbound.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    # Plot docs/lb_gap.png
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for K, color, offset, label in [(1, "#d97706", -0.12, "One random order (K = 1)"), (10, "#0f766e", 0.12, "Best of 10 orders (K = 10)")]:
        xs = [s["N"] + offset for s in summary if s["K"] == K]
        ys = [s["mean_gap_pct"] for s in summary if s["K"] == K]
        yerr_low = [s["mean_gap_pct"] - s["ci_low_pct"] for s in summary if s["K"] == K]
        yerr_high = [s["ci_high_pct"] - s["mean_gap_pct"] for s in summary if s["K"] == K]
        ax.errorbar(xs, ys, yerr=[yerr_low, yerr_high], fmt="o-", capsize=4, color=color, label=label, linewidth=2)
    ax.set_xticks(Ns)
    ax.set_xlabel("Number of AGVs (N)")
    ax.set_ylabel("Certified upper bound on gap (%)")
    ax.set_title("Certified Upper Bound on Optimality Gap (8x8 map, 95% CI)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig("docs/lb_gap.png", dpi=150)
    plt.close(fig)

    for row in summary:
        print(f"N={row['N']:2d} K={row['K']:2d}: solved={row['solved']}/{row['total']} "
              f"mean={row['mean_gap_pct']:.2f}% [{row['ci_low_pct']:.2f}, {row['ci_high_pct']:.2f}] "
              f"max={row['max_gap_pct']:.2f}%")


if __name__ == "__main__":
    main()
