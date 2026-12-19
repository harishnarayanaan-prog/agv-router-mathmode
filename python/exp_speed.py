"""2D. Speed formula, switching thresholds, and convexity check."""
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import algo
import common


def threshold(v1, v2, a2):
    return (1.0 / v1 - 1.0 / v2) / (a2 * (v2 ** 2 - v1 ** 2))


def main():
    os.makedirs("results", exist_ok=True)
    os.makedirs("docs", exist_ok=True)
    common.setP()

    print("Defaults from algo.P:")
    print(f"  speeds={algo.P['speeds']}, a0={algo.P['a0']}, a2={algo.P['a2']}, w_t={algo.P['w_t']}, w_e={algo.P['w_e']}")

    a0 = algo.P["a0"]
    a2 = algo.P["a2"]
    w_t = 1.0
    speeds = list(algo.P["speeds"])

    th_03_05 = threshold(speeds[0], speeds[1], a2)
    th_05_07 = threshold(speeds[1], speeds[2], a2)

    grid = algo.build_grid(8, 1)
    we_list = [0, 0.1, 0.25, 0.5, 1, 2, 4]
    rows = []
    for w_e in we_list:
        common.setP(w_t=w_t, w_e=w_e)
        ht = algo.cost_to_go(grid, (7, 0), "full")
        path = algo.plan(grid, (0, 0), 0, (7, 0), algo.Reservations(), ht, mode="full")
        used_speeds = [step[3] for step in path[1:] if step[3] is not None]
        planner_speed = used_speeds[0] if len(set(used_speeds)) == 1 else used_speeds

        v_star = float("inf") if w_e == 0 else (w_t / (2.0 * a2 * w_e)) ** (1.0 / 3.0)
        best_level = min(speeds, key=lambda v: 1.0 / v + w_e * (a0 + a2 * v * v))
        nearest_level = min(speeds, key=lambda v: abs(v - v_star)) if w_e > 0 else speeds[-1]

        rows.append(dict(
            w_e=w_e,
            v_star=None if w_e == 0 else v_star,
            best_level=best_level,
            nearest_level=nearest_level,
            planner_speed=planner_speed,
            matches_best=(planner_speed == best_level),
            matches_nearest=(planner_speed == nearest_level),
        ))

    # Convexity check: energy per metre E(tau) = a0 + a2 / tau^2 over tau = 1/v
    taus = [1.0 / v for v in sorted(speeds, reverse=True)]  # increasing tau: 1/0.7 < 1/0.5 < 1/0.3
    energies = [a0 + a2 / (tau ** 2) for tau in taus]
    # Slope between adjacent points must be strictly increasing (or negative and increasing toward 0)
    slope_01 = (energies[1] - energies[0]) / (taus[1] - taus[0])
    slope_12 = (energies[2] - energies[1]) / (taus[2] - taus[1])
    second_diff_positive = slope_12 > slope_01

    out = dict(
        defaults=dict(speeds=speeds, a0=a0, a2=a2, w_t=w_t),
        thresholds={"0.3_to_0.5": th_03_05, "0.5_to_0.7": th_05_07},
        convexity=dict(taus=taus, energies=energies, slope_01=slope_01, slope_12=slope_12, convex=second_diff_positive),
        runs=rows,
    )
    with open("results/speed_check.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    with open("results/speed_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Plot docs/speed_check.png
    fig, ax = plt.subplots(figsize=(7, 4.2))
    we_plot = [0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 6.0]
    import numpy as np
    xs = np.logspace(-1.3, 0.7, 200)
    vstars = (w_t / (2.0 * a2 * xs)) ** (1.0 / 3.0)
    ax.plot(xs, vstars, color="#1e3a5f", label="Continuous optimum v*", linewidth=2)
    bests = [min(speeds, key=lambda v: 1.0 / v + x * (a0 + a2 * v * v)) for x in xs]
    ax.step(xs, bests, where="post", color="#d97706", label="Exact best of 3 levels", linewidth=2)
    nz = [r for r in rows if r["w_e"] > 0]
    ax.scatter([r["w_e"] for r in nz], [r["planner_speed"] for r in nz], s=70, facecolors="none", edgecolors="#0f766e", linewidths=2, zorder=5, label="A* planner choice")
    ax.axvline(th_05_07, linestyle=":", color="gray", alpha=0.8)
    ax.axvline(th_03_05, linestyle=":", color="gray", alpha=0.8)
    ax.text(th_05_07 * 1.05, 0.85, f"{th_05_07:.3f}", fontsize=8, color="gray")
    ax.text(th_03_05 * 1.05, 0.85, f"{th_03_05:.3f}", fontsize=8, color="gray")
    ax.set_xscale("log")
    ax.set_xlabel("Energy weight w_e (w_t = 1)")
    ax.set_ylabel("Speed (m/s)")
    ax.set_title("Speed Choice vs Energy Weight (Exact Thresholds)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig("docs/speed_check.png", dpi=150)
    plt.close(fig)

    print(f"Thresholds: 0.5|0.7 = {th_05_07:.4f}, 0.3|0.5 = {th_03_05:.4f}")
    print(f"Convexity in tau=1/v: slope_01={slope_01:.3f} < slope_12={slope_12:.3f} -> {second_diff_positive}")
    for r in rows:
        vs = "inf" if r["v_star"] is None else f"{r['v_star']:.3f}"
        print(f"  w_e={r['w_e']:4}: v*={vs:>5}, best={r['best_level']}, nearest={r['nearest_level']}, planner={r['planner_speed']}, match_best={r['matches_best']}")


if __name__ == "__main__":
    main()
