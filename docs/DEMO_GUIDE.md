# Evaluator Demo Guide (2-Minute Walkthrough & Judge Q&A)

## 2-Minute Live Demo Walkthrough

1. **Open the live demo** (`index.html`) — point out the 16×10 warehouse grid with 6 coloured AGVs, their planned routes, heading arrows, and dashed goal cells.
2. **Show the comparison table ("Same instance, three planners"):**
   - **B1 (Distance-only)** takes many unnecessary turns and higher weighted cost $J$.
   - **B2 (Turn-aware, time only)** removes most turning waste.
   - **Proposed** adds speed-level choice, energy weighting, and the congestion multiplier, all evaluated under the exact same physical cost $J = w_t(\text{time} + \text{waits}\cdot\Delta t) + w_e\cdot\text{energy}$.
3. **Interactive controls:**
   - Move the **Energy weight $w_e$** slider from `0.5` up to `2.0` (the fleet shifts to slower, lower-energy speed levels) and down to `0.0` (fastest speed).
   - Click **"Run $w_e$ Sweep"** to show the time-energy trade-off table on the live instance.
4. **Live obstacle replanning:**
   - **Click any free cell** on the grid to block it. Point out that the obstacle appears immediately and the `"Same instance, three planners"` table and routes update in real time.
5. **Jump to the Project & Math Page** (`project.html`) to show the three lemmas, speed thresholds, ablation forest plot, and certified gap bound.

---

## 8 Likely Judge Questions & Honest Answers

1. **Why not just run standard A\* or Dijkstra?**
   Standard shortest-path planners minimise distance alone, so a staircase path and an L-shaped path tie. Our cost model prices turning time, stop-start energy, and speed-dependent energy; on equal-length 6 m paths, an L-route is 32% cheaper in combined cost than a 5-turn staircase.
2. **Is your multi-AGV plan globally optimal?**
   Each individual AGV's path is optimal given the fixed reservations of earlier AGVs (proved by Lemma 2, consistency). The overall fleet plan is *not* guaranteed globally optimal because prioritised planning is suboptimal. Instead, Lemma 3 gives a solver-free certified upper bound on how far the plan can be from optimal: 2.65% to 6.97% on average for $K=10$ with $N=4\dots 10$ AGVs.
3. **How do you know your heuristic is admissible and consistent?**
   It is the exact static cost-to-go $h(v, \theta)$ computed by backward Dijkstra on the $(V \times \{0,1,2,3\})$ graph with $m=1$. Because real moves have $m_e(t) \ge 1$ and waits cost $\ge 0$, real costs dominate static costs (Lemmas 1–2). Checked on 14,400 move-heading-speed cases with 0 violations.
4. **Where do the physical parameters ($a_0, a_2, \beta, \gamma, \dots$) come from?**
   They are **assumed** toy values chosen for simulation, not measured from a physical AGV. Hardware validation and parameter calibration are listed as future work.
5. **Does the congestion multiplier actually improve one-shot fleet plans?**
   Honestly, no: in our ablation on both 8×8 ($N=8$) and 10×10 ($N=14$) maps, removing the congestion term ($\kappa = 0$) changed weighted cost by $-0.08\%$ and $-0.16\%$. We keep it as a modelling option, and none of our heuristic or lower-bound proofs depend on it (they hold for any $m \ge 1$).
6. **Why does the full model beat the turn-aware baseline B2 by only ~1–2%?**
   At a fixed speed, time and energy are nearly collinear. The real advantage of the full model over B2 is **speed choice**, which lets the planner trade time for energy when $w_e/w_t$ crosses the exact switching thresholds ($0.298$ and $1.042$).
7. **Can prioritised planning fail on a solvable instance?**
   Yes. On a 4-vertex corridor $A\text{--}B\text{--}C$ with one passing siding $D$ at $B$, two AGVs swapping $A \leftrightarrow C$ fail under *both* priority orders, even though a 4-step joint plan exists. Trying $K=10$ random orders rescues most random grid failures (30/30 solved in the lower-bound runs vs. 22–29/30 for $K=1$), but cannot guarantee completeness.
8. **Why not use Conflict-Based Search (CBS) or a MILP?**
   CBS and MILP give exact optima for small fleets, whereas prioritised planning with $K=10$ scales to 20 AGVs in ~0.3 s per order. A MILP for 3–5 AGVs was not built; Lemma 3's certified lower bound replaces it without needing an external solver.
