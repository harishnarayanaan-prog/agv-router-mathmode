# Results and Limitations

> **Sign convention:** Every difference is `(variant - reference)`. **Positive** means the variant is worse (higher cost, more waits, more turns). Relative percentages are computed as `100 * mean(paired difference) / mean(reference over the SAME seeds)` — never per-seed division. For waits, only **absolute** differences are reported. All parameters are **assumed toy parameters**, and all results are **simulation only** (`scipy` 1.18.1 used for 95% $t$-intervals and $p$-values).

---

## 1. Heuristic & Turn Formula Checks (`python/check_lemmas.py`)

- **Consistency (Lemma 2):** 6 random goals on the default 8×8 map with 2×2 central obstacle (`{(3,3),(3,4),(4,3),(4,4)}`), all vertices, 4 headings, outgoing edges, and 3 speeds: **14,400 cases checked, 0 violations** (`max_violation = 0.0`).
- **Exactness:** 200 random single-AGV queries with empty `Reservations()`: A\* plan cost matched `cost_to_go` with **max difference `1.421e-14`** (< `1e-9`).
- **Turn formula:** Brute-force enumeration matched $2ab/(a+b)$ with `0.0` error on all 8 pairs: `(1,1)=1.0`, `(2,2)=2.0`, `(3,2)=2.4`, `(3,3)=3.0`, `(4,3)=3.4286`, `(5,5)=5.0`, `(6,4)=4.8`, `(8,8)=8.0`.

---

## 2. Certified Lower-Bound Gap (`python/exp_lowerbound.py`)

8×8 map with central 2×2 obstacle, 30 seeds (`1000..1029`) per $N \in \{4, 6, 8, 10\}$ and $K \in \{1, 10\}$, mode `"full"`, static cost $C_{\text{PP}}$. Note: $(C_{\text{PP}} - LB)/LB$ is an **upper bound on the gap, not the gap**; it loosens with more conflicts.

### (i) & (ii) Success Counts & All-Solved Gap Bound (30 seeds each)

| $N$ | $K=1$ Solved | $K=1$ Mean [95% CI] | $K=10$ Solved | $K=10$ Mean [95% CI] | $K=10$ Max |
|---|---|---|---|---|---|
| 4 | 29/30 | 4.15% [1.51, 6.78] | 30/30 | **2.65%** [0.53, 4.76] | 29.58% |
| 6 | 29/30 | 5.79% [3.42, 8.16] | 30/30 | **3.57%** [2.32, 4.82] | 13.74% |
| 8 | 26/30 | 8.45% [6.13, 10.77] | 30/30 | **6.00%** [4.62, 7.37] | 17.53% |
| 10 | 22/30 | 10.51% [8.22, 12.81] | 30/30 | **6.97%** [5.81, 8.13] | 13.33% |

### (iii) Paired $K=1$ vs $K=10$ on Seeds Solved by Both (`K=1 - K=10`, positive = $K=1$ worse)

| $N$ | $n$ (both solved) | $K=1$ Mean | $K=10$ Mean | Diff (pp) [95% CI] | Holm $p$ |
|---|---|---|---|---|---|
| 4 | 29 | 4.15% | 1.72% | **+2.43** [+0.37, +4.49] | 0.0224 |
| 6 | 29 | 5.79% | 3.64% | **+2.15** [+0.85, +3.45] | 0.00426 |
| 8 | 26 | 8.45% | 5.77% | **+2.68** [+1.58, +3.78] | 0.000139 |
| 10 | 22 | 10.51% | 6.89% | **+3.62** [+1.88, +5.37] | 0.000929 |

![Certified Lower-Bound Gap](lb_gap.png)

---

## 3. Seven-Variant Ablation & Decomposition (`python/exp_ablation.py`)

30 seeds (`5000..5029`) per scenario. Sign convention: `variant - reference` (positive = variant is worse). Each comparison uses the pairwise set of $n$ seeds solved by **both** variants; $p$-values are Holm-adjusted across the 8 unique comparisons per scenario.

### Success Counts (out of 30 seeds; `ref_only_failed` = solved by A, failed by variant)

| Variant | 8×8 ($N=8$) Solved (ref-only failed) | 10×10 ($N=14$) Solved (ref-only failed) |
|---|---|---|
| A: Full model (`full`, $K=10$) | 29/30 (0) | 29/30 (0) |
| B: No congestion ($\kappa=0$) | 29/30 (0) | 29/30 (0) |
| C: No speed choice (`0.5 m/s`) | 29/30 (0) | 29/30 (0) |
| D: No best-of-$K$ ($K=1$) | 26/30 (3) | 21/30 (8) |
| E: B2 turn-aware (`turn`, $K=10$) | 28/30 (1) | 29/30 (0) |
| F: B1 distance-only (`dist`, $K=10$) | 29/30 (0) | 29/30 (0) |
| G: Fair B1 (`dist`, wait = $w_t\Delta t$) | 30/30 (0) | 29/30 (0) |

### Scenario 1: $N=8$ on 8×8 map (`variant - reference`, positive = variant worse)

| Comparison | $n$ | $\Delta J$ (%) [95% CI] | Holm $p$ | $\Delta E$ (%) | $\Delta$ Turns (%) | $\Delta$ Waits (abs) | $\Delta$ Makespan (%) |
|---|---|---|---|---|---|---|---|
| B (no cong) vs A (full) | 29 | -0.08% [-0.15, -0.01] | 0.0202 | -0.14% | -0.25% | +0.00 | +0.12% |
| C (no speed) vs A (full) | 29 | +1.91% [+0.85, +2.97] | 0.00352 | +2.34% | +3.05% | +2.72 | +0.12% |
| D ($K=1$) vs A (full) | 26 | +3.00% [+1.54, +4.46] | 0.00136 | +2.18% | +3.39% | +1.69 | +2.22% |
| E (B2 turn) vs A (full) | 28 | +2.09% [+0.91, +3.27] | 0.00352 | +3.43% | +5.24% | -0.25 | -0.52% |
| F (B1 dist) vs A (full) | 29 | +5.34% [+3.80, +6.89] | 7.19e-07 | +4.29% | +23.60% | +3.79 | +7.87% |
| G (fair B1) vs A (full) | 29 | +6.81% [+5.28, +8.35] | 6.14e-09 | +7.33% | +28.93% | -1.41 | +7.12% |
| **F (B1) vs E (B2)** (turn/time) | 28 | **+3.14%** [+1.42, +4.87] | 0.00352 | +0.76% | +17.16% | +4.04 | +8.09% |
| **G (fair B1) vs E (B2)** | 28 | **+4.40%** [+2.78, +6.01] | 3.71e-05 | +3.56% | +21.89% | -1.25 | +7.31% |

### Scenario 2: $N=14$ on 10×10 map (`variant - reference`, positive = variant worse)

| Comparison | $n$ | $\Delta J$ (%) [95% CI] | Holm $p$ | $\Delta E$ (%) | $\Delta$ Turns (%) | $\Delta$ Waits (abs) | $\Delta$ Makespan (%) |
|---|---|---|---|---|---|---|---|
| B (no cong) vs A (full) | 29 | -0.18% [-0.40, +0.05] | 0.124 | -0.28% | -1.11% | +0.86 | -0.60% |
| C (no speed) vs A (full) | 29 | +1.64% [+1.11, +2.17] | 3.04e-06 | +2.22% | +2.22% | +7.07 | -0.70% |
| D ($K=1$) vs A (full) | 21 | +3.66% [+2.27, +5.04] | 4.33e-05 | +2.10% | +5.71% | +5.43 | +3.09% |
| E (B2 turn) vs A (full) | 29 | +1.63% [+1.06, +2.21] | 9.94e-06 | +2.91% | +5.41% | +2.07 | +0.20% |
| F (B1 dist) vs A (full) | 29 | +6.41% [+4.97, +7.85] | 4.98e-09 | +4.93% | +26.21% | +12.72 | +7.27% |
| G (fair B1) vs A (full) | 29 | +7.20% [+5.87, +8.52] | 7.35e-11 | +7.97% | +34.12% | -3.00 | +8.76% |
| **F (B1) vs E (B2)** (turn/time) | 29 | **+4.70%** [+3.34, +6.07] | 5.51e-07 | +1.96% | +19.74% | +10.66 | +7.06% |
| **G (fair B1) vs E (B2)** | 29 | **+5.47%** [+4.19, +6.75] | 9.75e-09 | +4.92% | +27.24% | -5.07 | +8.55% |

![Ablation Forest Plot](ablation.png)

**Plain-words conclusions:**
- **Decomposition (`F vs E`, `G vs E`, `E vs A`):** Turn/time awareness (`F vs E`) accounts for `+3.14%` to `+4.70%` in $J$ and `+17.2%` to `+19.7%` in turns. B1 was *not* artificially inflated by its near-free wait cost (`0.01`): fair B1 (`G vs E`, wait = $w_t\Delta t$) was even worse (`+4.40%` to `+5.47%` in $J$, trading waits for extra turns). Speed choice + energy weight (`E vs A`) adds a further `+1.63%` to `+2.09%`.
- **Best-of-$K$ (`D vs A`):** Removing $K=10$ costs `+3.00%` to `+3.66%` in $J$ and drops solved rate to 26/30 ($N=8$) and 21/30 ($N=14$).
- **Speed choice (`C vs A`):** Removing speed levels costs `+1.64%` to `+1.91%` in $J$ and increases waits.
- **Congestion penalty (`B vs A`):** No measurable benefit in one-shot planning (`-0.08%`, $p_{\text{holm}}=0.020$ at $N=8$; `-0.18%`, $p_{\text{holm}}=0.124$ at $N=14$).

---

## 4. Warehouse Aisle Congestion Test (`python/exp_warehouse.py`)

14×9 warehouse grid with shelf blocks, $K=10$, 30 seeds (`9000..9029`). Sign convention: `variant - reference (kappa=0.5)` (positive = worse). Relative `%` = `100 * mean(diff) / mean(ref)`; waits reported in absolute steps only; Holm-adjusted across the 10 comparisons per $N$.

- **$N=10$ solved:** `κ=0.0`: 30/30, `κ=0.5`: 30/30, `κ=2.0`: 30/30.
- **$N=16$ solved:** `κ=0.0`: 26/30, `κ=0.5`: 25/30, `κ=2.0`: 25/30.

| $N$ | $\kappa$ vs `0.5` | Metric | $n$ | Diff [95% CI] | Rel (%) | Holm $p$ |
|---|---|---|---|---|---|---|
| 10 | `0.0` | $J$ | 30 | -1.289 [-1.802, -0.776] | -0.23% | 0.000174 |
| 10 | `0.0` | Makespan | 30 | -0.267 [-0.591, +0.058] | -0.54% | 0.310 |
| 10 | `0.0` | SOC (steps) | 30 | -1.833 [-3.275, -0.392] | -0.61% | 0.0975 |
| 10 | `0.0` | Waits (abs) | 30 | -0.833 [-1.593, -0.073] | — | 0.164 |
| 10 | `0.0` | Turns | 30 | -0.100 [-0.250, +0.050] | -0.44% | 0.368 |
| 10 | `2.0` | $J$ | 30 | +4.007 [+2.330, +5.684] | +0.71% | 0.000314 |
| 10 | `2.0` | Makespan | 30 | +1.733 [+0.075, +3.392] | +3.53% | 0.164 |
| 10 | `2.0` | SOC (steps) | 30 | +4.400 [+1.380, +7.420] | +1.47% | 0.0463 |
| 10 | `2.0` | Waits (abs) | 30 | +2.867 [+0.627, +5.107] | — | 0.0975 |
| 10 | `2.0` | Turns | 30 | -0.200 [-0.723, +0.323] | -0.88% | 0.440 |
| 16 | `0.0` | $J$ | 25 | -6.400 [-11.726, -1.075] | -0.65% | 0.164 |
| 16 | `0.0` | Makespan | 25 | -0.960 [-2.106, +0.186] | -1.57% | 0.677 |
| 16 | `0.0` | SOC (steps) | 25 | -7.800 [-13.501, -2.099] | -1.46% | 0.0939 |
| 16 | `0.0` | Waits (abs) | 25 | -1.200 [-3.190, +0.790] | — | 1.00 |
| 16 | `0.0` | Turns | 25 | -0.040 [-0.779, +0.699] | -0.10% | 1.00 |
| 16 | `2.0` | $J$ | 24 | +6.967 [-4.898, +18.832] | +0.70% | 1.00 |
| 16 | `2.0` | Makespan | 24 | +1.083 [-1.295, +3.462] | +1.77% | 1.00 |
| 16 | `2.0` | SOC (steps) | 24 | +3.750 [-4.267, +11.767] | +0.70% | 1.00 |
| 16 | `2.0` | Waits (abs) | 24 | +1.667 [-3.456, +6.790] | — | 1.00 |
| 16 | `2.0` | Turns | 24 | +1.292 [+0.276, +2.307] | +3.09% | 0.134 |

---

## 5. Speed Thresholds, Scaling, Diagnostic & Parity

- **Speed thresholds (`exp_speed.py`):** Thresholds $0.2976$ ($0.5\mid 0.7$) and $1.0417$ ($0.3\mid 0.5$); convex in $\tau=1/v$ (slopes $-3.36 < -0.96$); planner matched exact best level on **7/7** $w_e$ values (`0, 0.1, 0.25, 0.5, 1, 2, 4`).
- **Scaling (`exp_scaling.py`, 12×12, 20 seeds):**
  - $K=1$: $N=2$ `0.022s` (20/20) $\to$ $N=10$ `0.119s` (18/20) $\to$ $N=18$ `0.312s` (16/20) $\to$ $N=20$ `0.296s` (14/20).
  - $K=10$: $N=2$ `0.040s` (20/20) $\to$ $N=10$ `0.328s` (20/20) $\to$ $N=18$ `1.558s` (19/20) $\to$ $N=20$ `1.205s` (19/20).
- **Diagnostic (`exp_diagnostic.py`, not a proof):** At $N=10$ ($K=1$, 8×8), **8/8 (100.0%)** of `K=1` failures had the failing AGV's start cell crossed earlier by a higher-priority AGV.
- **Parity (`check_parity.py`, 16×10 demo grid, 39 cases across 12 seeds + replanning):** **37/39 PASS** (tol `1e-6`): `13/13` Proposed (`full`), `13/13` B2 (`turn`), `11/13` B1 (`dist`). The 2 `dist` mismatches occur because equal-distance tie-breaking in JS vs Python picks different routes for AGV 0, changing downstream reservations. Certified gap `(C - LB)/LB` matched Python within `0.00e+00` on all 6 checked `full` instances.

![Scaling](scaling.png)
![Speed Check](speed_check.png)

---

## 6. Honest Limitations and Future Work

- **Assumed parameters, simulation only:** Not calibrated on physical AGV hardware.
- **Evaluation bias:** Planners are scored with the proposed planner's weighted objective $J$; neutral metrics (makespan, SOC, time, energy, turns, waits) and fair-B1 (`G`) are reported alongside.
- **Certified gap is an upper bound:** No MILP was built; the bound loosens as conflicts increase.
- **Congestion penalty:** Optional penalty, tested — no benefit in one-shot planning, strong settings hurt; no throughput or lifelong-operation data were collected.
- **Incomplete prioritised planning:** Fails on the 4-vertex corridor-with-siding counterexample; start-vertex crossing by earlier AGVs occurred in 8/8 $K=1$ failures at $N=10$ (diagnostic, not a proof).
- **Demo & parity:** The 3D/2D web demo was written by the coding agent and verified by `check_parity.py` (`37/39` cases, `13/13` Proposed).
- **Study guide PDF:** `docs/P11_AGV_Routing_Study_Guide_Final.pdf` predates these Phase 1–3 corrections; the numbers in this file are the current ones.
