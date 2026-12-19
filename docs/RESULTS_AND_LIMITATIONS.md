# Results and Limitations

> **Note:** All parameters (`a0=3.0`, `a2=8.0`, `omega=1.0`, `t_stop=0.6`, `beta=1.2`, `gamma=0.9`, `p_idle=0.3`, `w_t=1.0`, `w_e=0.5`, `kappa=0.5`, `p=2`, `W=5`, `speeds=[0.3, 0.5, 0.7]`) are **assumed toy parameters**, and all results are **simulation only** produced by running the scripts in [`python/`](../python/) on this repository (`scipy` 1.18.1 used for $t$-intervals and $p$-values).

---

## 1. Heuristic & Turn Formula Checks (`python/check_lemmas.py`)

- **Consistency (Lemma 2):** Tested on 6 random goals on the default 8×8 map with 2×2 central obstacle (`{(3,3),(3,4),(4,3),(4,4)}`), across all vertices, 4 headings, outgoing edges, and 3 speeds: **14,400 cases checked, 0 violations** (`max_violation = 0.0`).
- **Exactness:** Across 200 random single-AGV queries with an empty `Reservations()`, the A\* plan cost matched `cost_to_go(grid, goal, "full")[(start, h0)]` with **max difference `1.421e-14`** (< `1e-9`).
- **Turn formula:** Brute-force enumeration over all $\binom{a+b}{a}$ monotone lattice paths matched $2ab/(a+b)$ with `0.0` error on all 8 test pairs:

| $(a, b)$ | Paths | Brute-force mean | $2ab/(a+b)$ |
|---|---|---|---|
| $(1, 1)$ | 2 | 1.0000 | 1.0000 |
| $(2, 2)$ | 6 | 2.0000 | 2.0000 |
| $(3, 2)$ | 10 | 2.4000 | 2.4000 |
| $(3, 3)$ | 20 | 3.0000 | 3.0000 |
| $(4, 3)$ | 35 | 3.4286 | 3.4286 |
| $(5, 5)$ | 252 | 5.0000 | 5.0000 |
| $(6, 4)$ | 210 | 4.8000 | 4.8000 |
| $(8, 8)$ | 12,870 | 8.0000 | 8.0000 |

---

## 2. Certified Lower-Bound Gap (`python/exp_lowerbound.py`)

8×8 map with central 2×2 obstacle, 30 seeds (`1000..1029`) per $N \in \{4, 6, 8, 10\}$ and $K \in \{1, 10\}$, mode `"full"`, static cost $C_{\text{PP}}$. Note: $(C_{\text{PP}} - LB)/LB$ is an **upper bound** on the optimality gap, not the exact gap.

| $N$ | $K=1$ Solved | $K=1$ Mean [95% CI] | $K=1$ Max | $K=10$ Solved | $K=10$ Mean [95% CI] | $K=10$ Max |
|---|---|---|---|---|---|---|
| 4 | 29/30 | 4.15% [1.51, 6.78] | 28.24% | 30/30 | 2.65% [0.53, 4.76] | 29.58% |
| 6 | 29/30 | 5.79% [3.42, 8.16] | 28.66% | 30/30 | 3.57% [2.32, 4.82] | 13.74% |
| 8 | 26/30 | 8.45% [6.13, 10.77] | 26.12% | 30/30 | 6.00% [4.62, 7.37] | 17.53% |
| 10 | 22/30 | 10.51% [8.22, 12.81] | 22.14% | 30/30 | 6.97% [5.81, 8.13] | 13.33% |

![Certified Lower-Bound Gap](lb_gap.png)

---

## 3. Six-Variant Ablation (`python/exp_ablation.py`)

30 seeds (`5000..5029`) per scenario, evaluated under the default physical model $J = w_t(\text{time} + \text{waits}\cdot\Delta t) + w_e\cdot\text{energy}$. Paired differences (Variant $-$ A) are computed on instances solved by all six variants; $p$-values are Holm-adjusted across the 5 comparisons per scenario.

### Scenario 1: $N=8$ on 8×8 map (`n_common = 25`, A mean $J = 261.32$)

| Variant vs A (full) | Solved | $\Delta J$ (%) [95% CI] | Holm $p$ | $\Delta E$ (%) | $\Delta$ Turns | $\Delta$ Waits | $\Delta$ Makespan |
|---|---|---|---|---|---|---|---|
| A: Full model (ref) | 29/30 | — | — | — | — | — | — |
| B: No congestion ($\kappa=0$) | 29/30 | -0.08% [-0.14, -0.01] | 0.0339 | -0.17% | -0.04 | +0.00 | +0.04 |
| C: No speed choice (0.5 m/s) | 29/30 | +1.71% [+0.59, +2.82] | 0.00937 | +2.09% | +0.28 | +3.00 | +0.00 |
| D: No best-of-$K$ ($K=1$) | 26/30 | +3.07% [+1.55, +4.60] | 0.00140 | +2.31% | +0.48 | +1.72 | +0.60 |
| E: B2 turn-aware | 28/30 | +2.14% [+0.80, +3.49] | 0.00937 | +3.55% | +0.72 | -0.28 | -0.08 |
| F: B1 distance-only | 29/30 | +5.49% [+3.69, +7.29] | 8.27e-06 | +4.28% | +3.28 (+24.0%) | +4.24 | +2.32 |

### Scenario 2: $N=14$ on 10×10 map (`n_common = 21`, A mean $J = 538.20$)

| Variant vs A (full) | Solved | $\Delta J$ (%) [95% CI] | Holm $p$ | $\Delta E$ (%) | $\Delta$ Turns | $\Delta$ Waits | $\Delta$ Makespan |
|---|---|---|---|---|---|---|---|
| A: Full model (ref) | 29/30 | — | — | — | — | — | — |
| B: No congestion ($\kappa=0$) | 29/30 | -0.16% [-0.38, +0.07] | 0.158 | -0.07% | -0.10 | +0.05 | -0.38 |
| C: No speed choice (0.5 m/s) | 29/30 | +1.16% [+0.68, +1.65] | 0.000212 | +1.85% | +0.43 | +5.81 | -0.71 |
| D: No best-of-$K$ ($K=1$) | 21/30 | +3.81% [+2.43, +5.19] | 5.00e-05 | +2.21% | +1.38 | +5.43 | +1.05 |
| E: B2 turn-aware | 29/30 | +1.15% [+0.67, +1.64] | 0.000212 | +2.40% | +1.14 | +1.67 | -0.24 |
| F: B1 distance-only | 29/30 | +6.48% [+4.82, +8.14] | 4.52e-07 | +5.21% | +6.52 (+27.3%) | +11.05 | +2.14 |

![Ablation Forest Plot](ablation.png)

**Plain-words conclusions:**
- **Turn awareness** is the strongest effect: B1 distance-only costs $+5.49\%$ to $+6.48\%$ more in $J$ and makes $+24.0\%$ to $+27.3\%$ more turns.
- **Best-of-$K$ ($K=10$)** is the main multi-AGV improvement: $K=1$ costs $+3.07\%$ to $+3.81\%$ more and drops solved rate to 26/30 ($N=8$) and 21/30 ($N=14$).
- **Speed choice** helps modestly: removing it raises $J$ by $+1.16\%$ to $+1.71\%$ and increases waits.
- **Full model vs. B2 turn-aware** difference is small ($+1.15\%$ to $+2.14\%$ worse for B2).
- **Congestion multiplier** showed no measurable benefit in one-shot planning (removing it changed $J$ by $-0.08\%$ at $N=8$ and $-0.16\%$ with CI crossing zero at $N=14$).

---

## 4. Speed Formula, Thresholds, and Convexity (`python/exp_speed.py`)

Defaults: `speeds=[0.3, 0.5, 0.7]`, `a0=3.0`, `a2=8.0`, `w_t=1.0`. Switching thresholds: $w_e/w_t = 0.2976$ ($0.5 \mid 0.7$) and $1.0417$ ($0.3 \mid 0.5$). Convexity in $\tau = 1/v$: slopes $-3.36 < -0.96$ (`convex=True`).

| $w_e$ | $v^*$ (m/s) | Nearest level | Exact best level | Planner speed | Matches exact best? |
|---|---|---|---|---|---|
| 0 | $\infty$ | 0.7 | 0.7 | 0.7 | Yes |
| 0.1 | 0.855 | 0.7 | 0.7 | 0.7 | Yes |
| 0.25 | 0.630 | 0.7 | 0.7 | 0.7 | Yes |
| 0.5 | 0.500 | 0.5 | 0.5 | 0.5 | Yes |
| 1.0 | 0.397 | **0.3** | **0.5** | **0.5** | **Yes** (nearest fails) |
| 2.0 | 0.315 | 0.3 | 0.3 | 0.3 | Yes |
| 4.0 | 0.250 | 0.3 | 0.3 | 0.3 | Yes |

![Speed Check](speed_check.png)

---

## 5. Scaling (`python/exp_scaling.py`)

12×12 map with central 2×2 obstacle, $K=1$, 6 seeds (`7000..7005`) per $N \in \{2, 4, \dots, 20\}$:

| $N$ | Solved | Mean time (s) | Max time (s) |
|---|---|---|---|
| 2 | 6/6 | 0.026 | 0.029 |
| 4 | 5/6 | 0.053 | 0.079 |
| 6 | 6/6 | 0.061 | 0.067 |
| 8 | 6/6 | 0.125 | 0.177 |
| 10 | 6/6 | 0.133 | 0.191 |
| 12 | 6/6 | 0.136 | 0.150 |
| 14 | 6/6 | 0.156 | 0.177 |
| 16 | 5/6 | 0.231 | 0.275 |
| 18 | 6/6 | 0.270 | 0.485 |
| 20 | 6/6 | 0.301 | 0.455 |

![Scaling](scaling.png)

---

## 6. Warehouse Aisle Congestion Test (`python/exp_warehouse.py`)

14×9 warehouse grid with shelf blocks `{(x, y) for x in 2..11 for y in (2, 3, 5, 6)}`, $N=10$ AGVs, $K=10$, 30 seeds (`9000..9029`). All 30/30 instances were solved for $\kappa \in \{0.0, 0.5, 2.0\}$ (`n_common = 30`). Paired differences are versus default $\kappa = 0.5$:

| Comparison vs $\kappa=0.5$ | Metric | Mean diff [95% CI] | Unadjusted $p$ |
|---|---|---|---|
| $\kappa = 0.0$ (no congestion) | Weighted cost $J$ | **-1.289** [-1.802, -0.776] (-0.22%) | 1.74e-05 |
| $\kappa = 0.0$ | Waits (steps) | -0.833 [-1.593, -0.073] | 0.0328 |
| $\kappa = 0.0$ | Makespan (steps) | -0.267 [-0.591, +0.058] (-0.49%) | 0.103 |
| $\kappa = 2.0$ (strong congestion) | Weighted cost $J$ | **+4.007** [+2.330, +5.684] (+0.71%) | 3.48e-05 |
| $\kappa = 2.0$ | Waits (steps) | +2.867 [+0.627, +5.107] | 0.0139 |
| $\kappa = 2.0$ | Makespan (steps) | +1.733 [+0.075, +3.392] (+3.84%) | 0.0411 |

Removing the congestion term ($\kappa=0$) slightly improved one-shot weighted cost ($-0.22\%$), while a strong multiplier ($\kappa=2$) worsened weighted cost ($+0.71\%$), waits ($+2.87$ steps), and makespan ($+1.73$ steps).

---

## 7. Parity Check (`python/check_parity.py`)

Headless Node.js execution of the planner extracted from [`index.html`](../index.html) matched `python/algo.py` on **6/6** fixed 8×8 instances (`seeds 101..106`) with identical fleet costs and identical routes.

---

## 8. Honest Limitations and Future Work

**Limitations:**
- All physical and congestion parameters are **assumed**, not calibrated on real hardware.
- **Simulation only:** no physical AGV hardware validation was performed.
- The **certified gap** is an upper bound that loosens with conflicts; an exact **MILP** was not built.
- The **congestion multiplier** showed no measurable one-shot benefit on our test maps.
- The **full model vs. B2** difference is small ($+1.15\%$ to $+2.14\%$).
- **Energy saving alone** is not a robust headline metric (Report weighted cost $J$, turn reduction, and the Pareto front).

**Future Work:**
1. Exact MILP benchmark on 3–5 AGVs.
2. Safe-Interval Path Planning (SIPP) extended with Pareto sets for heading and energy.
3. Exact multi-objective search (e.g., EMOA\*) to capture unsupported Pareto points.
4. Hardware parameter calibration on a differential-drive AGV and queueing calibration for $\kappa, p$.
5. Completeness conditions on the heading-augmented graph.
