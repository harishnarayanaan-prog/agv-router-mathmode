"""1D. Scaling experiment: planning time for N in {2,6,10,14,18,20}, 20 seeds, K=1 and K=10."""
import csv
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import common

TIME_BUDGET = 240.0


def main():
    t0 = time.time()
    os.makedirs("results", exist_ok=True)
    os.makedirs("docs", exist_ok=True)
    common.setP()

    Ns = [2, 6, 10, 14, 18, 20]
    Ks = [1, 10]
    seeds = [7000 + s for s in range(20)]
    blocked = {(5, 5), (5, 6), (6, 5), (6, 6)}

    partial_path = "results/scaling_v2_partial.json"
    runs = []
    done = set()
    if os.path.exists(partial_path):
        with open(partial_path, "r", encoding="utf-8") as f:
            runs = json.load(f)
            done = {(r["N"], r["K"], r["seed"]) for r in runs}

    for N in Ns:
        for seed in seeds:
            if all((N, K, seed) in done for K in Ks):
                continue
            grid, agents = common.make_instance(12, N, seed, blocked)
            for K in Ks:
                if (N, K, seed) in done:
                    continue
                if time.time() - t0 > TIME_BUDGET:
                    with open(partial_path, "w", encoding="utf-8") as f:
                        json.dump(runs, f, indent=2)
                    print("Time budget reached in scaling; saved partial.")
                    return
                ts = time.perf_counter()
                paths = common.best_of_k(grid, agents, K=K, mode="full", seed=seed)
                dt = time.perf_counter() - ts
                runs.append(dict(N=N, K=K, seed=seed, solved=(paths is not None), time_s=dt))
                done.add((N, K, seed))
        with open(partial_path, "w", encoding="utf-8") as f:
            json.dump(runs, f, indent=2)

    summary = []
    for N in Ns:
        for K in Ks:
            sub = [r for r in runs if r["N"] == N and r["K"] == K]
            times = [r["time_s"] for r in sub]
            solved = sum(1 for r in sub if r["solved"])
            summary.append(dict(
                N=N, K=K, solved=solved, total=len(sub),
                mean_time_s=sum(times) / len(times),
                max_time_s=max(times),
            ))

    with open("results/scaling.json", "w", encoding="utf-8") as f:
        json.dump(dict(summary=summary, runs=runs), f, indent=2)

    with open("results/scaling.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    for K, color, ls, label in [(1, "#0f766e", "-", "Mean time (K = 1)"), (10, "#1e3a5f", "--", "Mean time (K = 10)")]:
        sub = [r for r in summary if r["K"] == K]
        ax.plot([r["N"] for r in sub], [r["mean_time_s"] for r in sub], marker="o", linestyle=ls, color=color, label=label, linewidth=2)
    ax.set_xticks(Ns)
    ax.set_xlabel("Number of AGVs (N)")
    ax.set_ylabel("Planning time (s)")
    ax.set_title("Fleet Planning Time vs Fleet Size (12x12 grid, 20 seeds)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig("docs/scaling.png", dpi=150)
    plt.close(fig)

    for r in summary:
        print(f"N={r['N']:2d} K={r['K']:2d}: mean={r['mean_time_s']:.3f}s, max={r['max_time_s']:.3f}s, solved={r['solved']}/{r['total']}")


if __name__ == "__main__":
    main()
