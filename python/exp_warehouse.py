"""1C. Warehouse aisle congestion test (14x9 grid, N=10 and N=16, K=10)."""
import csv
import json
import os
import time

import common
import stats_common

TIME_BUDGET = 240.0


def main():
    t0 = time.time()
    os.makedirs("results", exist_ok=True)

    blocked = {(x, y) for x in range(2, 12) for y in (2, 3, 5, 6)}
    seeds = [9000 + s for s in range(30)]
    kappas = [0.0, 0.5, 2.0]
    Ns = [10, 16]

    partial_path = "results/warehouse_v2_partial.json"
    runs = {}
    if os.path.exists(partial_path):
        with open(partial_path, "r", encoding="utf-8") as f:
            runs = json.load(f)
    elif os.path.exists("results/warehouse_partial.json"):
        with open("results/warehouse_partial.json", "r", encoding="utf-8") as f:
            old = json.load(f)
        runs["10"] = old

    for N in Ns:
        nkey = str(N)
        if nkey not in runs:
            runs[nkey] = {}
        for seed in seeds:
            skey = str(seed)
            if skey not in runs[nkey]:
                runs[nkey][skey] = {}
            grid, agents = common.make_rect_instance(14, 9, N, seed, blocked=blocked)
            for kap in kappas:
                kkey = str(kap)
                if kkey in runs[nkey][skey]:
                    continue
                if time.time() - t0 > TIME_BUDGET:
                    with open(partial_path, "w", encoding="utf-8") as f:
                        json.dump(runs, f, indent=2)
                    print(f"Time budget reached at N={N}, seed={seed}; saved partial results.")
                    return
                common.setP(kappa=kap)
                paths = common.best_of_k(grid, agents, K=10, mode="full", seed=seed)
                runs[nkey][skey][kkey] = None if paths is None else common.eval_default(paths)
            with open(partial_path, "w", encoding="utf-8") as f:
                json.dump(runs, f, indent=2)

    all_summaries = {}
    csv_rows = []
    for N in Ns:
        nkey = str(N)
        ndata = runs[nkey]
        solved_counts = {str(k): sum(1 for s in ndata if ndata[s].get(str(k)) is not None) for k in kappas}
        n_rows = []
        pvals_all = []
        for kap in [0.0, 2.0]:
            kkey = str(kap)
            both = [s for s in ndata if ndata[s].get(kkey) is not None and ndata[s].get("0.5") is not None]
            ref_only_fail = sum(1 for s in ndata if ndata[s].get("0.5") is not None and ndata[s].get(kkey) is None)
            for metric, compute_rel in [("J", True), ("makespan", True), ("soc", True), ("waits", False), ("turns", True)]:
                pd = stats_common.paired_diff_summary(
                    [ndata[s][kkey][metric] for s in both],
                    [ndata[s]["0.5"][metric] for s in both],
                    compute_rel=compute_rel,
                )
                pvals_all.append(pd["p"])
                n_rows.append(dict(
                    N=N, kappa=kap, metric=metric, n=pd["n"],
                    ref_solved_var_failed=ref_only_fail,
                    ref_mean=pd["ref_mean"],
                    diff_mean=pd["diff_mean"],
                    ci_low=pd["ci_low"],
                    ci_high=pd["ci_high"],
                    rel_pct=pd["rel_pct"],
                    p_raw=pd["p"],
                ))
        holm_ps = stats_common.holm_adjust(pvals_all)
        for row, hp in zip(n_rows, holm_ps):
            row["p_holm"] = hp
            csv_rows.append(row)
        all_summaries[nkey] = dict(solved_counts=solved_counts, comparisons=n_rows)

    with open("results/warehouse.json", "w", encoding="utf-8") as f:
        json.dump(dict(has_scipy=stats_common.HAS_SCIPY, summaries=all_summaries, runs=runs), f, indent=2)

    with open("results/warehouse.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    for N in Ns:
        s = all_summaries[str(N)]
        print(f"\n=== Warehouse 14x9 N={N} | solved={s['solved_counts']} ===")
        for r in s["comparisons"]:
            rel_str = "" if r["rel_pct"] is None else f" ({r['rel_pct']:+.2f}%)"
            print(f"  kappa={r['kappa']} {r['metric']:8s} (n={r['n']}): {r['diff_mean']:+.3f} [{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]{rel_str}, p_holm={r['p_holm']:.3g}")


if __name__ == "__main__":
    main()
