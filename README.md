# AGV Router — Turn- and Energy-Aware Multi-AGV Routing

## What this project does

AGVs in warehouses and campuses are usually routed by shortest distance, which ignores turning, energy and waiting. This project plans conflict-free routes for several AGVs at once on a graph, prices every move in time and energy, and lets each AGV choose its speed.

- The model: each AGV's state is (position, heading, time). A move costs its seconds plus an exchange rate times its joules.
- The mathematics: a heuristic proved never to overestimate, a certified bound on how far a plan can be from the best possible one, and closed-form results for the best speed and the expected number of turns.
- The simulation: compare three planners on the same instance in 3D, block a cell, and watch the fleet replan.

**Live demo (3D & 2D):** https://harishnarayanaan-prog.github.io/agv-router-mathmode/
**Project page:** https://harishnarayanaan-prog.github.io/agv-router-mathmode/project.html
**Study guide:** [P11_AGV_Routing_Study_Guide_Updated.pdf](docs/P11_AGV_Routing_Study_Guide_Updated.pdf) *(updated with all Phase 1–3 corrections, Fair-B1, warehouse negative result, 3D simulation & 37/39 parity; supersedes [P11_AGV_Routing_Study_Guide_Final.pdf](docs/P11_AGV_Routing_Study_Guide_Final.pdf))*

> Ramanujan MathMode 2026 — Problem P11: Graph-Theoretic Pathfinding and Intelligent Navigation for Autonomous Robots.
> *All results use toy parameters in simulation only.*

---

## The Problem

Automated Guided Vehicles (AGVs) in warehouses, campuses, and factories are commonly routed by shortest distance. Distance-only routing ignores three physical costs:
1. **Turning:** an AGV must decelerate, rotate in place, and accelerate again (costing both time and energy).
2. **Energy:** forward speed, rotation, stop-start overhead, and idle waiting all drain the battery.
3. **Congestion:** multiple AGVs sharing corridors and junctions cause delays and conflicts.

## Our Solution

We model the map as a directed graph $G = (V, E)$ with edge headings and plan conflict-free routes in a time-expanded state space $s = (v, \theta, t)$:
- **Heading-aware cost & speed-dependent energy:** Combines travel time, turning time, speed-dependent energy ($a_0 + a_2 q^2$), and stop-start terms across discrete speed levels $Q = \{0.3, 0.5, 0.7\}\text{ m/s}$, governed by closed-form switching thresholds.
- **Optional congestion penalty:** Includes an optional BPR-style multiplier $m_e(t) = 1 + \kappa(n_e(t)/W)^p \ge 1$, tested and found to show no benefit in one-shot planning (strong settings hurt).
- **Space-time A\* & reservations:** Each AGV searches against a reservation table enforcing vertex, edge/swap, follower, and goal-parking constraints, guided by an exact static cost-to-go heuristic $h(v, \theta)$ proved admissible and consistent.
- **Certified gap bound & best of $K$ orders:** Tries $K$ random priority orders, keeps the lowest static weighted cost, and bounds the optimality gap via $LB = \sum_i h(s_i, \theta_i^0)$.

## Interactive 3D & 2D Demo Controls (`index.html`)

- **3D Warehouse & Space-Time View:** Powered by vendored Three.js `0.128.0` (`vendor/three.min.js`), with speed-coloured trails, turn-hotspot markers, reserved-cell overlay, Space-Time $(x, y, t)$ trajectory view, orbit/pan/zoom, camera presets (`Isometric`, `Top`, `Follow AGV`, `Auto-Orbit`), timeline scrubber, and automatic 2D fallback if WebGL is unavailable.
- **Sliders:** Fleet size (`2–14`), energy weight $w_e$ (`0–4`), optional congestion penalty $\kappa$ (`0–2`), priority orders $K$ (`1–20`), playback speed (`0.25x–4x`).
- **Live HUD & Certified Gap Upper Bound:** Displays $J$, time, energy, turns, waits, makespan, and $(C_{\text{PP}} - LB)/LB$ live.
- **Click any cell:** Blocks or unblocks that cell on the 16×10 grid and replans all three planners (`B1`, `B2`, `Proposed`) in real time.

## Results Summary *(toy parameters, simulation only)*

Sign convention: `variant - reference` (positive = variant is worse). Relative `% = 100 * mean(diff) / mean(ref)`.

- **Heuristic & turn checks (`check_lemmas.py`):** 14,400 move-heading-speed consistency checks with **0 violations**; 200 single-AGV A\* queries matched $h$ within `1.421e-14`; brute-force turn counts matched $2ab/(a+b)$ on all 8 test pairs.
- **Certified lower-bound gap (`exp_lowerbound.py`, 8×8, 30 seeds):** $K=10$ mean upper bound over all 30/30 solved is **2.65%** ($N=4$), **3.57%** ($N=6$), **6.00%** ($N=8$), **6.97%** ($N=10$). Paired on seeds solved by both $K=1$ and $K=10$, $K=1$ is worse by **+2.43 pp** ($N=4$), **+2.15 pp** ($N=6$), **+2.68 pp** ($N=8$), **+3.62 pp** ($N=10$).
- **Ablation decomposition (`exp_ablation.py`, 30 seeds, Holm-adjusted):**
  - Distance-only B1 to Turn-aware B2 (`F vs E`): `+3.14%` ($N=8$, $n=28$) and `+4.70%` ($N=14$, $n=29$) in $J$; even with fair wait costs (`G vs E`), B1 is `+4.40%` ($N=8$) and `+5.47%` ($N=14$) worse.
  - B2 to Full (`E vs A`, speed + energy weight): `+2.09%` ($N=8$, $n=28$) and `+1.63%` ($N=14$, $n=29$).
  - Best-of-$K$ (`D vs A`, $K=1$): `+3.00%` ($N=8$, $n=26$, 3 failed) and `+3.66%` ($N=14$, $n=21$, 8 failed).
  - Congestion penalty (`B vs A`, $\kappa=0$): `-0.08%` ($N=8$, $p_{\text{holm}}=0.020$) and `-0.18%` ($N=14$, $p_{\text{holm}}=0.124$) — no one-shot benefit.
- **Scaling (`exp_scaling.py`, 12×12, 20 seeds):** $K=1$ mean time `0.022 s` ($N=2$) to `0.296 s` ($N=20$, 14/20 solved); $K=10$ mean time `0.040 s` ($N=2$) to `1.205 s` ($N=20$, 19/20 solved).
- **JS–Python parity (`check_parity.py`, 16×10 demo grid, 39 cases):** `37/39 PASS` (`13/13` `full`, `13/13` `turn`, `11/13` `dist`; 2 `dist` cases differed due to tie-breaking affecting downstream reservations).

## What Is New

In the retrieved literature we found no work that combines heading-aware cost with speed-dependent energy, conflict-free prioritised planning, a heuristic proved admissible and consistent, a certified bound on the optimality gap, and closed-form speed and turn results.

## Honest Limitations

- All physical and congestion parameters are **assumed**, not calibrated on hardware (simulation only).
- Prioritised planning is incomplete (4-vertex corridor counterexample; 8/8 `K=1` failures at `N=10` had the failing AGV's start cell crossed earlier) and suboptimal; the certified gap is an upper bound and no MILP was built.
- Optional congestion penalty showed no benefit in one-shot planning and strong settings hurt.
- Planners are scored with the proposed planner's objective (neutral metrics and fair-B1 are reported alongside).
- The study guide PDF in `docs/` predates these corrections; [RESULTS_AND_LIMITATIONS.md](docs/RESULTS_AND_LIMITATIONS.md) holds the current numbers.

## Licence

[MIT License](LICENSE) — **Author:** Harish Narayanaan V, IEEE CASS, Amrita Vishwa Vidyapeetham, Chennai.
