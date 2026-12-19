"""2F. Warehouse aisle congestion test (14x9 grid, N=10, K=10)."""
import csv
import json
import os
import time

import common

TIME_BUDGET = 240.0


def main():
    t0 = time.time()
    os.makedirs("results", exist_ok=True)

    blocked = {(x, y) for x in range(2, 12) for y in (2, 3, 5, 6)}
    seeds = [9000 + s for s in range(30)]
    kappas = [0.0, 0.5, 2.0]

    partial_path = "results/warehouse_partial.json"
    runs = {}
    if os.path.exists(partial_path):
        with open(partial_path, "r", encoding="utf-8") as f:
            runs = json.load(f)

    for seed in seeds:
        skey = str(seed)
        if skey not in runs:
            runs[skey] = {}
        grid, agents = common.make_rect_instance(14, 9, 10, seed, blocked=blocked)
        for kap in kappas:
            kkey = str(kap)
            if kkey in runs[skey]:
                continue
            if time.time() - t0 > TIME_BUDGET:
                with open(partial_path, "w", encoding="utf-8") as f:
                    json.dump(runs, f, indent=2)
                print("Time budget reached; saved partial warehouse results.")
                return
            common.setP(kappa=kap)
            paths = common.best_of_k(grid, agents, K=10, mode="full", seed=seed)
            runs[skey][kkey] = None if paths is None else common.eval_default(paths)
        with open(partial_path, "w", encoding="utf-8") as f:
            json.dump(runs, f, indent=2)

    common_seeds = [s for s in runs if all(runs[s].get(str(k)) is not None for k in kappas)]
    summary = []
    for kap in [0.0, 2.0]:
        kkey = str(kap)
        for metric in ["J", "waits", "makespan"]:
            diffs = [runs[s][kkey][metric] - runs[s]["0.5"][metric] for s in common_seeds]
            rels = [100.0 * (runs[s][kkey][metric] - runs[s]["0.5"][metric]) / max(1e-9, runs[s]["0.5"][metric]) for s in common_seeds]
            st = common.paired_stats(diffs)
            st_rel = common.paired_stats(rels)
            summary.append(dict(
                kappa=kap,
                metric=metric,
                n_common=len(common_seeds),
                diff_mean=st["mean"],
                ci_low=st["ci_low"],
                ci_high=st["ci_high"],
                rel_pct=st_rel["mean"],
                p=st["p"],
            ))

    solved_counts = {str(k): sum(1 for s in runs if runs[s].get(str(k)) is not None) for k in kappas}
    with open("results/warehouse.json", "w", encoding="utf-8") as f:
        json.dump(dict(solved_counts=solved_counts, summary=summary, runs=runs), f, indent=2)

    with open("results/warehouse.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    print(f"Solved counts: {solved_counts} (n_common={len(common_seeds)})")
    for r in summary:
        print(f"  kappa={r['kappa']} {r['metric']:8s}: {r['diff_mean']:+.3f} [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] ({r['rel_pct']:+.2f}%), p={r['p']:.3g}")


if __name__ == "__main__":
    main()
