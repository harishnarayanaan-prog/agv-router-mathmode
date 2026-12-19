"""2E. Scaling experiment: planning time for N = 2..20 on 12x12 grid."""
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

    Ns = list(range(2, 21, 2))
    seeds = [7000 + s for s in range(6)]
    blocked = {(5, 5), (5, 6), (6, 5), (6, 6)}

    runs = []
    for N in Ns:
        for seed in seeds:
            if time.time() - t0 > TIME_BUDGET:
                print("Time budget reached in scaling.")
                break
            grid, agents = common.make_instance(12, N, seed, blocked)
            ts = time.perf_counter()
            paths = common.best_of_k(grid, agents, K=1, mode="full", seed=seed)
            dt = time.perf_counter() - ts
            runs.append(dict(N=N, seed=seed, solved=(paths is not None), time_s=dt))

    summary = []
    for N in Ns:
        sub = [r for r in runs if r["N"] == N]
        times = [r["time_s"] for r in sub]
        solved = sum(1 for r in sub if r["solved"])
        summary.append(dict(
            N=N,
            solved=solved,
            total=len(sub),
            mean_time_s=sum(times) / len(times),
            max_time_s=max(times),
        ))

    with open("results/scaling.json", "w", encoding="utf-8") as f:
        json.dump(dict(summary=summary, runs=runs), f, indent=2)

    with open("results/scaling.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot([r["N"] for r in summary], [r["mean_time_s"] for r in summary], "o-", color="#0f766e", label="Mean planning time (K=1)", linewidth=2)
    ax.plot([r["N"] for r in summary], [r["max_time_s"] for r in summary], "s--", color="#d97706", label="Max planning time (6 seeds)", linewidth=1.8)
    ax.set_xticks(Ns)
    ax.set_xlabel("Number of AGVs (N)")
    ax.set_ylabel("Planning time (s)")
    ax.set_title("Fleet Planning Time vs Fleet Size (12x12 grid, K=1)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig("docs/scaling.png", dpi=150)
    plt.close(fig)

    for r in summary:
        print(f"N={r['N']:2d}: mean={r['mean_time_s']:.3f}s, max={r['max_time_s']:.3f}s, solved={r['solved']}/{r['total']}")


if __name__ == "__main__":
    main()
