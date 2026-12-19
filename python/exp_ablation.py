"""2C. Six-variant ablation experiment across two scenarios."""
import csv
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import common

TIME_BUDGET = 240.0

VARIANTS = [
    ("A_full", "A full model", "full", 10, {}),
    ("B_no_cong", "B no congestion (kappa=0)", "full", 10, {"kappa": 0.0}),
    ("C_no_speed", "C no speed choice (0.5 m/s)", "full", 10, {"speeds": [0.5]}),
    ("D_K1", "D no best-of-K (K=1)", "full", 1, {}),
    ("E_B2_turn", "E B2 turn-aware", "turn", 10, {}),
    ("F_B1_dist", "F B1 distance-only", "dist", 10, {}),
]

SCENARIOS = [
    ("8x8_N8", 8, 8, {(3, 3), (3, 4), (4, 3), (4, 4)}),
    ("10x10_N14", 10, 14, {(4, 4), (4, 5), (5, 4), (5, 5)}),
]


def main():
    t0 = time.time()
    os.makedirs("results", exist_ok=True)
    os.makedirs("docs", exist_ok=True)

    seeds = [5000 + s for s in range(30)]
    partial_path = "results/ablation_partial.json"
    runs = {}
    if os.path.exists(partial_path):
        with open(partial_path, "r", encoding="utf-8") as f:
            runs = json.load(f)

    for scen_name, size, N, blocked in SCENARIOS:
        if scen_name not in runs:
            runs[scen_name] = {}
        for seed in seeds:
            skey = str(seed)
            if skey not in runs[scen_name]:
                runs[scen_name][skey] = {}
            grid, agents = common.make_instance(size, N, seed, blocked)
            for vkey, _, mode, K, overrides in VARIANTS:
                if vkey in runs[scen_name][skey]:
                    continue
                if time.time() - t0 > TIME_BUDGET:
                    with open(partial_path, "w", encoding="utf-8") as f:
                        json.dump(runs, f, indent=2)
                    print("Time budget reached; saved partial results.")
                    return
                common.setP(**overrides)
                paths = common.best_of_k(grid, agents, K=K, mode=mode, seed=seed)
                if paths is None:
                    runs[scen_name][skey][vkey] = None
                else:
                    runs[scen_name][skey][vkey] = common.eval_default(paths)
            with open(partial_path, "w", encoding="utf-8") as f:
                json.dump(runs, f, indent=2)

    all_summaries = {}
    csv_rows = []
    for scen_name, size, N, _ in SCENARIOS:
        scen_data = runs[scen_name]
        common_seeds = [
            skey for skey, vmap in scen_data.items()
            if all(vmap.get(vkey) is not None for vkey, *_ in VARIANTS)
        ]
        n_common = len(common_seeds)
        ref_key = "A_full"
        ref_J_mean = sum(scen_data[s][ref_key]["J"] for s in common_seeds) / n_common

        pvals_J = []
        comp_keys = [v[0] for v in VARIANTS[1:]]
        stats_by_var = {}

        for vkey, label, *_ in VARIANTS:
            solved_count = sum(1 for s in scen_data if scen_data[s].get(vkey) is not None)
            if vkey == ref_key:
                stats_by_var[vkey] = dict(
                    scenario=scen_name, variant=vkey, label=label,
                    solved=solved_count, total=len(seeds), n_common=n_common,
                    ref_J_mean=ref_J_mean,
                )
                continue

            d_J_abs = [scen_data[s][vkey]["J"] - scen_data[s][ref_key]["J"] for s in common_seeds]
            d_J_pct = [100.0 * (scen_data[s][vkey]["J"] - scen_data[s][ref_key]["J"]) / scen_data[s][ref_key]["J"] for s in common_seeds]
            d_E_pct = [100.0 * (scen_data[s][vkey]["energy"] - scen_data[s][ref_key]["energy"]) / scen_data[s][ref_key]["energy"] for s in common_seeds]
            d_turns = [scen_data[s][vkey]["turns"] - scen_data[s][ref_key]["turns"] for s in common_seeds]
            d_turns_pct = [100.0 * (scen_data[s][vkey]["turns"] - scen_data[s][ref_key]["turns"]) / max(1, scen_data[s][ref_key]["turns"]) for s in common_seeds]
            d_waits = [scen_data[s][vkey]["waits"] - scen_data[s][ref_key]["waits"] for s in common_seeds]
            d_makespan = [scen_data[s][vkey]["makespan"] - scen_data[s][ref_key]["makespan"] for s in common_seeds]

            st_J_abs = common.paired_stats(d_J_abs)
            st_J_pct = common.paired_stats(d_J_pct)
            st_E_pct = common.paired_stats(d_E_pct)
            st_turns = common.paired_stats(d_turns)
            st_turns_pct = common.paired_stats(d_turns_pct)
            st_waits = common.paired_stats(d_waits)
            st_makespan = common.paired_stats(d_makespan)

            pvals_J.append(st_J_pct["p"])
            stats_by_var[vkey] = dict(
                scenario=scen_name, variant=vkey, label=label,
                solved=solved_count, total=len(seeds), n_common=n_common,
                dJ_abs_mean=st_J_abs["mean"], dJ_abs_ci_low=st_J_abs["ci_low"], dJ_abs_ci_high=st_J_abs["ci_high"],
                dJ_pct_mean=st_J_pct["mean"], dJ_pct_ci_low=st_J_pct["ci_low"], dJ_pct_ci_high=st_J_pct["ci_high"],
                p_raw=st_J_pct["p"],
                dE_pct_mean=st_E_pct["mean"],
                d_turns_mean=st_turns["mean"],
                d_turns_pct_mean=st_turns_pct["mean"],
                d_waits_mean=st_waits["mean"],
                d_makespan_mean=st_makespan["mean"],
            )

        adj = common.holm_adjust(pvals_J)
        for vkey, p_holm in zip(comp_keys, adj):
            stats_by_var[vkey]["p_holm"] = p_holm

        all_summaries[scen_name] = stats_by_var
        for vkey, *_ in VARIANTS:
            csv_rows.append(stats_by_var[vkey])

    with open("results/ablation.json", "w", encoding="utf-8") as f:
        json.dump(dict(has_scipy=common.HAS_SCIPY, summaries=all_summaries, runs=runs), f, indent=2)

    fieldnames = sorted({k for r in csv_rows for k in r.keys()})
    with open("results/ablation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(csv_rows)

    # Forest plot docs/ablation.png
    fig, ax = plt.subplots(figsize=(8, 5))
    y_pos = []
    y_labels = []
    idx = 0
    for scen_name, color in [("8x8_N8", "#0f766e"), ("10x10_N14", "#1e3a5f")]:
        for vkey, label, *_ in reversed(VARIANTS[1:]):
            row = all_summaries[scen_name][vkey]
            m = row["dJ_pct_mean"]
            lo = m - row["dJ_pct_ci_low"]
            hi = row["dJ_pct_ci_high"] - m
            ax.errorbar(m, idx, xerr=[[lo], [hi]], fmt="o", color=color, capsize=4, markersize=6)
            y_pos.append(idx)
            y_labels.append(f"{scen_name}: {label}")
            idx += 1
        idx += 0.5
    ax.axvline(0.0, color="gray", linestyle="--", linewidth=1)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels, fontsize=8.5)
    ax.set_xlabel("Change in weighted cost J vs full model (%) — positive = worse")
    ax.set_title("Ablation Study: Paired % Change in Weighted Cost J (95% CI)")
    ax.grid(True, axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig("docs/ablation.png", dpi=150)
    plt.close(fig)

    for scen_name, *_ in SCENARIOS:
        s = all_summaries[scen_name]
        print(f"\n=== {scen_name} (n_common={s['A_full']['n_common']}) ===")
        print(f"  A_full: solved={s['A_full']['solved']}/30, J_mean={s['A_full']['ref_J_mean']:.2f}")
        for vkey, label, *_ in VARIANTS[1:]:
            r = s[vkey]
            print(f"  {vkey:12s}: solved={r['solved']}/30, dJ={r['dJ_pct_mean']:+.2f}% [{r['dJ_pct_ci_low']:+.2f}, {r['dJ_pct_ci_high']:+.2f}], "
                  f"p_holm={r['p_holm']:.3g}, dE={r['dE_pct_mean']:+.2f}%, dTurns={r['d_turns_mean']:+.2f} ({r['d_turns_pct_mean']:+.1f}%), dWaits={r['d_waits_mean']:+.2f}")


if __name__ == "__main__":
    main()
