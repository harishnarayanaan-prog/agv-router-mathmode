# Evaluator Demo Guide (2-Minute Walkthrough & Judge Q&A)

## 2-Minute Live Demo Walkthrough (3D & 2D)

1. **Open the live 3D simulation** (`index.html`) — point out the 16×10 warehouse floor with 3D AGVs, speed-coloured path trails (`0.3` blue, `0.5` green, `0.7` orange), yellow turn-hotspot markers, and goal rings.
2. **Toggle Space-Time View:** Click **Space-Time View** to show the 3D $(x, y, t)$ trajectories rising above the floor — visually proving that routes never cross at the same height (conflict-free).
3. **Show the HUD & Certified Gap Upper Bound:** Point out the live `Certified Gap Upper Bound` (`(C_PP - LB)/LB`) alongside `J`, `Time`, `Energy`, `Turns`, `Waits`, and `Makespan`, plus the **"Same instance, three planners"** table below.
4. **Interactive controls:**
   - Switch **Visualised planner** between `B1: Distance-only`, `B2: Turn-aware`, and `Proposed` to see the 3D routes and HUD update immediately.
   - Move **Energy weight $w_e$** to `2.0` and click **Run $w_e$ Sweep** to show the speed shift.
   - **Click any free floor cell** in 3D (or 2D fallback) to drop a red/white hazard block and watch the fleet replan live.
5. **Jump to `project.html`** for the mathematical proofs, ablation decomposition, and certified gap chart.

---

## 8 Likely Judge Questions & Honest Answers

1. **Why not just run standard A\* or Dijkstra?**
   Distance-only routing treats a 6 m staircase (5 turns) and a 6 m L-shape (1 turn) as equal. Our turn- and energy-aware model prices rotation and stop-start overhead, cutting combined cost $J$ by 32% on that 6 m example and by 3.1%–4.7% (`F vs E`) on random multi-AGV grids.
2. **Is your multi-AGV plan globally optimal?**
   Each AGV's path is optimal given earlier reservations (Lemma 2), but prioritised planning is globally suboptimal. Lemma 3 gives a solver-free certified upper bound: 2.65% to 6.97% on average for $K=10$ with $N=4\dots 10$ AGVs.
3. **How do you know your heuristic is admissible and consistent?**
   It is the exact static cost-to-go $h(v, \theta)$ from backward Dijkstra. Because $m_e(t) \ge 1$ and waits cost $\ge 0$, real costs dominate static costs (Lemmas 1–2). Checked on 14,400 cases with 0 violations.
4. **Where do the parameters come from?**
   They are **assumed** toy values for simulation, not measured on physical hardware.
5. **Does the congestion penalty help?**
   No: it is an optional penalty that we tested and found no benefit in one-shot planning (strong settings hurt). Our proofs hold for any $m_e(t) \ge 1$ and do not depend on $\kappa > 0$.
6. **Isn't B1 handicapped by its near-free wait cost (0.01)?**
   We tested a fair B1 (`G_fair_B1`) with wait cost equal to B2's $w_t \Delta t$: `G` was still `+4.40%` ($N=8$) and `+5.47%` ($N=14$) worse in $J$ than B2, confirming the gain is from turn/time awareness, not cheap waits.
7. **Why do $K=1$ runs fail on some instances?**
   Prioritised planning is incomplete (4-vertex corridor counterexample). In a diagnostic on $N=10$ (8×8), 8/8 $K=1$ failures had the failing AGV's start cell crossed by an earlier-planned AGV. Trying $K=10$ random orders rescued 30/30 instances in the lower-bound runs.
8. **Why not CBS or MILP?**
   CBS/MILP are exact for small fleets, whereas $K=10$ prioritised planning scales to 20 AGVs in ~1.2 s (`0.30 s` for $K=1$). Lemma 3's certified bound replaces a MILP for bounding the optimality gap.
