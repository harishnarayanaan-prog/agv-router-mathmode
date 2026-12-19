# Slide-Ready Wording (Ramanujan MathMode 2026, P11)

All numbers below come strictly from `results/` on this repository (toy parameters, simulation only).

## (a) Title-Slide Subtitle (Highlight Line)
> "This is an excellent opportunity to demonstrate your mathematical knowledge, analytical thinking and problem-solving skills by developing mathematical models and working simulations for real-world engineering and societal challenges."
> — Ramanujan MathMode'2026 call for participation

## (b) Research Gap Statement
In the retrieved literature we found no work that combines heading-aware cost with speed-dependent energy, conflict-free prioritised planning, a heuristic proved admissible and consistent, a certified bound on the optimality gap, and closed-form speed and turn results.

## (c) Congestion Term (Negative Result Slide)
- The BPR-style congestion multiplier $m_e(t) = 1 + \kappa(n_e(t)/W)^p \ge 1$ is an **optional penalty, tested: no benefit in one-shot planning, strong settings hurt**.
- On our 8×8 ($N=8$, $n=29$) and 10×10 ($N=14$, $n=29$) ablations, removing it ($\kappa=0$) changed weighted cost $J$ by $-0.08\%$ ($[-0.15\%, -0.01\%]$, Holm $p=0.020$) and $-0.18\%$ ($[-0.40\%, +0.05\%]$, Holm $p=0.124$).
- *(Warehouse 14×9 numbers from `results/warehouse.csv` — see `RESULTS_AND_LIMITATIONS.md`.)*
- None of our heuristic or lower-bound proofs depend on $\kappa > 0$; they hold for any $m_e(t) \ge 1$.

## (d) Ablation Slide (Decomposition & Success Rates)
Sign convention: positive $\Delta J$ = variant is worse than reference.
- **8×8 ($N=8$, 30 seeds):**
  - Success rates: A (full) 29/30, B ($\kappa=0$) 29/30, C (fixed speed) 29/30, D ($K=1$) 26/30 (3 A-solved failed), E (B2 turn) 28/30 (1 A-solved failed), F (B1 dist) 29/30, G (fair B1) 30/30.
  - Distance-only B1 to Turn-aware B2 (`F vs E`, $n=28$): $+3.14\%$ $[+1.42, +4.87]$ in $J$, Holm $p=0.0035$.
  - Fair B1 (wait = $w_t\Delta t$) to B2 (`G vs E`, $n=28$): $+4.40\%$ $[+2.78, +6.01]$ in $J$, Holm $p=3.7\times 10^{-5}$.
  - B2 to Full (`E vs A`, speed + energy weight, $n=28$): $+2.09\%$ $[+0.91, +3.27]$ in $J$, Holm $p=0.0035$.
  - Best-of-$K$ (`D vs A`, $n=26$): $+3.00\%$ $[+1.54, +4.46]$ in $J$, Holm $p=0.0014$.
- **10×10 ($N=14$, 30 seeds):**
  - Success rates: A 29/30, B 29/30, C 29/30, D ($K=1$) 21/30 (8 A-solved failed), E 29/30, F 29/30, G 29/30.
  - `F vs E` ($n=29$): $+4.70\%$ $[+3.34, +6.07]$, Holm $p=5.5\times 10^{-7}$.
  - `G vs E` ($n=29$): $+5.47\%$ $[+4.19, +6.75]$, Holm $p=9.8\times 10^{-9}$.
  - `E vs A` ($n=29$): $+1.63\%$ $[+1.06, +2.21]$, Holm $p=9.9\times 10^{-6}$.
  - `D vs A` ($n=21$): $+3.66\%$ $[+2.27, +5.04]$, Holm $p=4.3\times 10^{-5}$.

## (e) Evaluation-Bias Disclosure
All planners are scored with the **proposed planner's weighted objective** $J = w_t(\text{time} + \text{waits}\cdot\Delta t) + w_e\cdot\text{energy}$, which favours speed-and-energy-aware planners over time-only or distance-only baselines. To control for this, we also report neutral physical metrics (makespan, sum of costs in steps, total time, total energy, turns, and waits) and tested a "fair B1" variant (G) whose wait cost equals B2's $w_t\Delta t$ instead of B1's near-free $0.01$.

## (f) Honest Limitations List
1. Parameters are assumed (toy values), not calibrated on physical AGV hardware; simulation only.
2. Prioritised planning is incomplete (4-vertex corridor-with-siding counterexample) and suboptimal; the certified gap $(C_{\text{PP}} - LB)/LB$ is an upper bound and no MILP was built.
3. Optional congestion multiplier showed no benefit in one-shot planning (strong $\kappa$ hurt).
4. Start-vertex blocking by earlier AGVs occurred in 8/8 (100%) of $K=1$ failures at $N=10$ on 8×8 (diagnostic, not a proof).
5. No throughput or lifelong-operation data were collected.
6. Planners are scored with the proposed planner's objective (neutral metrics and fair-B1 G are reported alongside).
7. JS–Python parity was verified on 39 cases across 12 seeds on the 16×10 demo grid (`37/39` PASS; 2 `dist` tie-break differences).

## (g) Live-Demo Line
`Live demo (3D): https://harishnarayanaan-prog.github.io/agv-router-mathmode/  Project page: https://harishnarayanaan-prog.github.io/agv-router-mathmode/project.html  Code: https://github.com/harishnarayanaan-prog/agv-router-mathmode`
