"""1A. Seven-variant ablation with pairwise comparisons and decomposition."""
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

VARIANTS = [
    ("A_full", "A full model", "full", 10, {}, False),
    ("B_no_cong", "B no congestion (kappa=0)", "full", 10, {"kappa": 0.0}, False),
    ("C_no_speed", "C no speed choice (0.5 m/s)", "full", 10, {"speeds": [0.5]}, False),
    ("D_K1", "D no best-of-K (K=1)", "full", 1, {}, False),
    ("E_B2_turn", "E B2 turn-aware", "turn", 10, {}, False),
    ("F_B1_dist", "F B1 distance-only", "dist", 10, {}, False),
    ("G_fair_B1", "G fair B1 (wait = w_t*dt)", "dist", 10, {}, True),
]

SCENARIOS = [
    ("8x8_N8", 8, 8, {(3, 3), (3, 4), (4, 3), (4, 4)}),
    ("10x10_N14", 10, 14, {(4, 4), (4, 5), (5, 4), (5, 5)}),
]

UNIQUE_COMPARISONS = [
    ("B_no_cong", "A_full", "B (no cong) vs A (full)"),
    ("C_no_speed", "A_full", "C (no speed) vs A (full)"),
    ("D_K1", "A_full", "D (K=1) vs A (full)"),
    ("E_B2_turn", "A_full", "E (B2 turn) vs A (full)"),
    ("F_B1_dist", "A_full", "F (B1 dist) vs A (full)"),
    ("G_fair_B1", "A_full", "G (fair B1) vs A (full)"),
    ("F_B1_dist", "E_B2_turn", "F (B1 dist) vs E (B2 turn)"),
    ("G_fair_B1", "E_B2_turn", "G (fair B1) vs E (B2 turn)"),
]


def _fair_wait_cost(mode):
    if mode == "dist":
        return algo.P["w_t"] * algo.P["dt"]
    return algo._orig_wait_cost(mode)


def main():
    t0 = time.time()
    os.makedirs("results", exist_ok=True)
    os.makedirs("docs", exist_ok=True)

    if not hasattr(algo, "_orig_wait_cost"):
        algo._orig_wait_cost = algo.wait_cost

    seeds = [5000 + s for s in range(30)]
    partial_path = "results/ablation_v2_partial.json"
    runs = {}
    if os.path.exists(partial_path):
        with open(partial_path, "r", encoding="utf-8") as f:
            runs = json.load(f)
    elif os.path.exists("results/ablation_partial.json"):
        with open("results/ablation_partial.json", "r", encoding="utf-8") as f:
            runs = json.load(f)

    for scen_name, size, N, blocked in SCENARIOS:
        if scen_name not in runs:
            runs[scen_name] = {}
        for seed in seeds:
            skey = str(seed)
            if skey not in runs[scen_name]:
                runs[scen_name][skey] = {}
            grid, agents = common.make_instance(size, N, seed, blocked)
            for vkey, _, mode, K, overrides, fair_wait in VARIANTS:
                if vkey in runs[scen_name][skey]:
                    continue
                if time.time() - t0 > TIME_BUDGET:
                    with open(partial_path, "w", encoding="utf-8") as f:
                        json.dump(runs, f, indent=2)
                    print("Time budget reached; saved partial ablation results.")
                    return
                common.setP(**overrides)
                algo.wait_cost = _fair_wait_cost if fair_wait else algo._orig_wait_cost
                try:
                    paths = common.best_of_k(grid, agents, K=K, mode=mode, seed=seed)
                finally:
                    algo.wait_cost = algo._orig_wait_cost
                runs[scen_name][skey][vkey] = None if paths is None else common.eval_default(paths)
            with open(partial_path, "w", encoding="utf-8") as f:
                json.dump(runs, f, indent=2)

    summaries = {}
    success_rows = []
    comp_rows = []

    for scen_name, *_ in SCENARIOS:
        scen_data = runs[scen_name]
        var_succ = {}
        for vkey, label, *_ in VARIANTS:
            solved = sum(1 for s in scen_data if scen_data[s].get(vkey) is not None)
            ref_only = sum(1 for s in scen_data if scen_data[s].get("A_full") is not None and scen_data[s].get(vkey) is None)
            var_succ[vkey] = dict(scenario=scen_name, variant=vkey, label=label, solved=solved, total=len(seeds), ref_only_failed=ref_only)
            success_rows.append(var_succ[vkey])

        scen_comps = []
        pvals_J = []
        for var_k, ref_k, clabel in UNIQUE_COMPARISONS:
            both = [s for s in scen_data if scen_data[s].get(var_k) is not None and scen_data[s].get(ref_k) is not None]
            ref_solved_var_failed = sum(1 for s in scen_data if scen_data[s].get(ref_k) is not None and scen_data[s].get(var_k) is None)

            m_J = stats_common.paired_diff_summary([scen_data[s][var_k]["J"] for s in both], [scen_data[s][ref_k]["J"] for s in both], compute_rel=True)
            m_E = stats_common.paired_diff_summary([scen_data[s][var_k]["energy"] for s in both], [scen_data[s][ref_k]["energy"] for s in both], compute_rel=True)
            m_T = stats_common.paired_diff_summary([scen_data[s][var_k]["time"] for s in both], [scen_data[s][ref_k]["time"] for s in both], compute_rel=True)
            m_turns = stats_common.paired_diff_summary([scen_data[s][var_k]["turns"] for s in both], [scen_data[s][ref_k]["turns"] for s in both], compute_rel=True)
            m_waits = stats_common.paired_diff_summary([scen_data[s][var_k]["waits"] for s in both], [scen_data[s][ref_k]["waits"] for s in both], compute_rel=False)
            m_mk = stats_common.paired_diff_summary([scen_data[s][var_k]["makespan"] for s in both], [scen_data[s][ref_k]["makespan"] for s in both], compute_rel=True)
            m_soc = stats_common.paired_diff_summary([scen_data[s][var_k]["soc"] for s in both], [scen_data[s][ref_k]["soc"] for s in both], compute_rel=True)

            pvals_J.append(m_J["p"])
            row = dict(
                scenario=scen_name,
                comparison=clabel,
                var_key=var_k,
                ref_key=ref_k,
                n=len(both),
                ref_solved_var_failed=ref_solved_var_failed,
                ref_J_mean=m_J["ref_mean"],
                dJ_abs=m_J["diff_mean"],
                dJ_abs_ci_low=m_J["ci_low"],
                dJ_abs_ci_high=m_J["ci_high"],
                dJ_pct=m_J["rel_pct"],
                dJ_pct_ci_low=m_J["rel_ci_low"],
                dJ_pct_ci_high=m_J["rel_ci_high"],
                p_raw_J=m_J["p"],
                dE_pct=m_E["rel_pct"],
                dT_pct=m_T["rel_pct"],
                d_turns_abs=m_turns["diff_mean"],
                d_turns_pct=m_turns["rel_pct"],
                d_waits_abs=m_waits["diff_mean"],
                d_waits_ci_low=m_waits["ci_low"],
                d_waits_ci_high=m_waits["ci_high"],
                d_mk_abs=m_mk["diff_mean"],
                d_mk_pct=m_mk["rel_pct"],
                d_soc_abs=m_soc["diff_mean"],
                d_soc_pct=m_soc["rel_pct"],
            )
            scen_comps.append(row)

        holm_ps = stats_common.holm_adjust(pvals_J)
        for row, hp in zip(scen_comps, holm_ps):
            row["p_holm_J"] = hp
            comp_rows.append(row)

        summaries[scen_name] = dict(success=var_succ, comparisons=scen_comps)

    with open("results/ablation.json", "w", encoding="utf-8") as f:
        json.dump(dict(has_scipy=stats_common.HAS_SCIPY, summaries=summaries, runs=runs), f, indent=2)

    with open("results/ablation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        w.writeheader()
        w.writerows(comp_rows)

    with open("results/ablation_success.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(success_rows[0].keys()))
        w.writeheader()
        w.writerows(success_rows)

    fig, ax = plt.subplots(figsize=(8.5, 5.8))
    y_pos, y_labels = [], []
    idx = 0
    for scen_name, color in [("8x8_N8", "#0f766e"), ("10x10_N14", "#1e3a5f")]:
        vs_a = [r for r in summaries[scen_name]["comparisons"] if r["ref_key"] == "A_full"]
        for r in reversed(vs_a):
            m = r["dJ_pct"]
            lo = m - r["dJ_pct_ci_low"]
            hi = r["dJ_pct_ci_high"] - m
            ax.errorbar(m, idx, xerr=[[lo], [hi]], fmt="o", color=color, capsize=4, markersize=6)
            y_pos.append(idx)
            y_labels.append(f"{scen_name} (n={r['n']}): {r['comparison']}")
            idx += 1
        idx += 0.6
    ax.axvline(0.0, color="gray", linestyle="--", linewidth=1)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels, fontsize=8.5)
    ax.set_xlabel("Paired % change in J: 100 * mean(var - A) / mean(A) — positive = worse")
    ax.set_title("Ablation Study: Pairwise % Change in Weighted Cost J (95% CI)")
    ax.grid(True, axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig("docs/ablation.png", dpi=150)
    plt.close(fig)

    for scen_name, *_ in SCENARIOS:
        print(f"\n=== {scen_name} ===")
        for r in summaries[scen_name]["comparisons"]:
            print(f"  {r['comparison']:30s} (n={r['n']:2d}, ref_only_fail={r['ref_solved_var_failed']}): "
                  f"dJ={r['dJ_pct']:+.2f}% [{r['dJ_pct_ci_low']:+.2f}, {r['dJ_pct_ci_high']:+.2f}], "
                  f"p_holm={r['p_holm_J']:.3g}, dE={r['dE_pct']:+.2f}%, dTurns={r['d_turns_abs']:+.2f} ({r['d_turns_pct']:+.1f}%), "
                  f"dWaits={r['d_waits_abs']:+.2f}")


if __name__ == "__main__":
    main()
