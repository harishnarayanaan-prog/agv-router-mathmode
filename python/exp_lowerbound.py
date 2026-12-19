"""1B. Certified lower-bound gap experiment with K=1 vs K=10 paired comparison."""
import csv
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import algo
import common
import stats_common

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
            if all((N, K, seed) in done_keys for K in Ks):
                continue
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

    by_key = {(r["N"], r["K"], r["seed"]): r for r in runs}
    summary = []
    paired_rows = []
    pvals = []

    for N in Ns:
        for K in Ks:
            sub = [by_key[(N, K, s)] for s in seeds]
            solved = [r["gap_pct"] for r in sub if r["solved"]]
            st = common.paired_stats(solved)
            summary.append(dict(
                N=N, K=K, solved=len(solved), total=len(sub),
                mean_gap_pct=st["mean"], ci_low_pct=st["ci_low"], ci_high_pct=st["ci_high"],
                max_gap_pct=max(solved) if solved else None,
                min_gap_pct=min(solved) if solved else None,
            ))

        both_seeds = [s for s in seeds if by_key[(N, 1, s)]["solved"] and by_key[(N, 10, s)]["solved"]]
        k1_vals = [by_key[(N, 1, s)]["gap_pct"] for s in both_seeds]
        k10_vals = [by_key[(N, 10, s)]["gap_pct"] for s in both_seeds]
        pd = stats_common.paired_diff_summary(k1_vals, k10_vals, compute_rel=False)
        pvals.append(pd["p"])
        paired_rows.append(dict(
            N=N, n_both=pd["n"],
            k1_mean_paired=pd["var_mean"], k10_mean_paired=pd["ref_mean"],
            diff_k1_minus_k10=pd["diff_mean"],
            ci_low=pd["ci_low"], ci_high=pd["ci_high"],
            p_raw=pd["p"],
        ))

    holm_ps = stats_common.holm_adjust(pvals)
    for row, hp in zip(paired_rows, holm_ps):
        row["p_holm"] = hp

    with open("results/lowerbound.json", "w", encoding="utf-8") as f:
        json.dump(dict(has_scipy=stats_common.HAS_SCIPY, summary=summary, paired_k1_vs_k10=paired_rows, runs=runs), f, indent=2)

    with open("results/lowerbound.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    with open("results/lowerbound_paired.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(paired_rows[0].keys()))
        w.writeheader()
        w.writerows(paired_rows)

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

    print("=== All solved per (N, K) ===")
    for row in summary:
        print(f"N={row['N']:2d} K={row['K']:2d}: solved={row['solved']}/{row['total']} "
              f"mean={row['mean_gap_pct']:.2f}% [{row['ci_low_pct']:.2f}, {row['ci_high_pct']:.2f}] max={row['max_gap_pct']:.2f}%")
    print("\n=== Paired K=1 minus K=10 (positive = K=1 worse) ===")
    for row in paired_rows:
        print(f"N={row['N']:2d} (n={row['n_both']}): K1={row['k1_mean_paired']:.2f}%, K10={row['k10_mean_paired']:.2f}%, "
              f"diff={row['diff_k1_minus_k10']:+.2f} pp [{row['ci_low']:+.2f}, {row['ci_high']:+.2f}], p_holm={row['p_holm']:.3g}")


if __name__ == "__main__":
    main()
