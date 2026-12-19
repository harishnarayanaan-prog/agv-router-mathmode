# AGV Router — Turn-, Energy- and Congestion-Aware Multi-AGV Routing

**Live demo:** https://harishnarayanaan-prog.github.io/agv-router-mathmode/
**Project page:** https://harishnarayanaan-prog.github.io/agv-router-mathmode/project.html
**Study guide:** [P11_AGV_Routing_Study_Guide_Final.pdf](docs/P11_AGV_Routing_Study_Guide_Final.pdf)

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
- **Cost model:** Combines travel time, turning time, speed-dependent energy ($a_0 + a_2 q^2$), stop-start terms, and a BPR-style congestion multiplier $m_e(t) = 1 + \kappa(n_e(t)/W)^p \ge 1$.
- **Speed levels:** Each move chooses among discrete speeds $Q = \{0.3, 0.5, 0.7\}\text{ m/s}$, creating a genuine time-energy trade-off governed by closed-form switching thresholds.
- **Space-time A\* & reservations:** Each AGV searches against a reservation table enforcing vertex, edge/swap, follower, and goal-parking constraints, guided by an exact static cost-to-go heuristic $h(v, \theta)$ proved admissible and consistent.
- **Best of $K$ priority orders & replanning:** Tries $K$ random priority orders, keeps the lowest static weighted cost, and replans affected AGVs when a cell is blocked in the live demo.

## Interactive Demo Controls (`index.html`)

- **Fleet size (AGVs):** `2` to `14`
- **Energy weight ($w_e$):** `0` to `4` (default `0.50`)
- **Congestion strength ($\kappa$):** `0` to `2` (default `0.50`)
- **Priority orders ($K$):** `1` to `20` (default `10`)
- **Visualised planner:** Switch between `Proposed`, `B2: Turn-aware (time only)`, and `B1: Distance-only`
- **Click any cell:** Blocks or unblocks that cell on the 16×10 grid and replans all three planners in real time
- **Run $w_e$ Sweep:** Evaluates $w_e \in \{0, 0.1, 0.25, 0.5, 1, 2, 4\}$ on the current instance

### The Three Planners

All three planners are evaluated under the **same physical model** $J = w_t(\text{time} + \text{waits}\cdot\Delta t) + w_e\cdot\text{energy}$:
- **B1 (Distance-only):** Minimises grid distance (`mode="dist"`), breaking equal-distance ties arbitrarily (which wastes turns).
- **B2 (Turn-aware, time only):** Minimises physical travel + turning time at fixed speed `0.5 m/s` (`mode="turn"`). Because B1's tie-breaking is arbitrary, **B2 is the fair baseline**.
- **Proposed:** Full model (`mode="full"`) with turning, speed-dependent energy, speed choice, and congestion multiplier.

## Model Summary

$$T(\theta, e, q) = \frac{d}{q} + \frac{\Delta\theta}{\omega} + t_{\text{stop}}\mathbf{1}[\Delta\theta > 0], \qquad E(\theta, e, q) = (a_0 + a_2 q^2)d + \beta\Delta\theta + \gamma\mathbf{1}[\Delta\theta > 0]$$
$$c_{\text{move}} = w_t \, T \, m_e(t) + w_e \, E, \qquad m_e(t) = 1 + \kappa\left(\frac{n_e(t)}{W}\right)^p \ge 1$$

## Algorithm

```mermaid
flowchart LR
    A["Map & Obstacles -> Graph G=(V,E)"] --> B["Backward Dijkstra: Static Cost-to-Go h(v, theta)"]
    B --> C["Sample K Random Priority Orders"]
    C --> D["For each AGV: Space-Time A* on (v, theta, t)"]
    D --> E["Update Reservation Table (vertex, swap, follower, park)"]
    E --> F["Keep Lowest Fleet Cost J across K Orders"]
    F --> G["Click Cell to Block -> Replan Fleet"]
```

## Results Summary *(toy parameters, simulation only)*

- **Heuristic & turn checks (`check_lemmas.py`):** 14,400 move-heading-speed consistency checks with **0 violations**; 200 single-AGV A\* queries matched $h$ within `1.42e-14`; brute-force turn counts matched $2ab/(a+b)$ exactly on all 8 test pairs.
- **Certified lower-bound gap (`exp_lowerbound.py`, $K=10$, 30/30 solved):** Mean upper bound on optimality gap is **2.65%** ($N=4$), **3.57%** ($N=6$), **6.00%** ($N=8$), and **6.97%** ($N=10$).
- **Ablation (`exp_ablation.py`, 30 seeds per scenario, Holm-adjusted):**
  - Distance-only B1 is **+5.49%** ($N=8$) to **+6.48%** ($N=14$) worse in $J$ and makes **+24.0%** to **+27.3%** more turns than the full model.
  - $K=1$ is **+3.07%** ($N=8$) to **+3.81%** ($N=14$) worse and fails more often (26/30 and 21/30 solved vs 29/30 for $K=10$).
  - Speed choice saves **1.16%–1.71%** in $J$; full model beats B2 by **1.15%–2.14%**.
  - Congestion term ($\kappa=0.5$ vs $\kappa=0$) showed **no measurable benefit** ($-0.08\%$ at $N=8$, $-0.16\%$ with 95% CI crossing zero at $N=14$).
- **Speed thresholds (`exp_speed.py`):** A\* planner speed matched the exact discrete optimum on all 7 $w_e$ values (`0.298` and `1.042` thresholds).
- **Scaling (`exp_scaling.py`):** Smooth growth from **0.026 s** ($N=2$) to **0.301 s** ($N=20$) per $K=1$ fleet plan on a 12×12 grid.
- **JS–Python parity (`check_parity.py`):** **6/6** fixed instances matched identically in cost and routes.

## What Is New

In the retrieved literature we found no work that combines heading-aware cost, speed-dependent energy, a congestion multiplier and conflict-free prioritised planning with a stated proof that the heuristic stays admissible and consistent, together with a solver-free certified lower bound on the prioritised-planning gap.

## Honest Limitations

- All physical and congestion parameters are **assumed**, not calibrated on hardware (simulation only).
- Prioritised planning is neither complete nor globally optimal; the certified gap is an upper bound and no MILP was built.
- The congestion multiplier showed no measurable one-shot benefit on our test maps.
- Full model vs. turn-aware B2 difference is small (~1–2%), and energy saving alone is not robust without speed choice.

## Repository Layout

- `index.html` — Self-contained interactive 16×10 warehouse simulation
- `project.html` — Judge-facing project and mathematics summary page
- `python/algo.py` — Reference Python planner
- `python/test_algo.py` — Unit tests
- `python/common.py`, `python/check_lemmas.py`, `python/exp_*.py`, `python/check_parity.py` — Verification & experiment scripts
- `results/` — Raw JSON and CSV experiment outputs
- `docs/` — [MATHEMATICS.md](docs/MATHEMATICS.md), [LITERATURE.md](docs/LITERATURE.md), [RESULTS_AND_LIMITATIONS.md](docs/RESULTS_AND_LIMITATIONS.md), [DEMO_GUIDE.md](docs/DEMO_GUIDE.md), PNG figures, and [P11_AGV_Routing_Study_Guide_Final.pdf](docs/P11_AGV_Routing_Study_Guide_Final.pdf)

## How to Run Locally

- **Web demo:** Open `index.html` directly in any modern browser (no server required).
- **Python tests:** `python python/test_algo.py`

## Licence

[MIT License](LICENSE)

**Author:** Harish Narayanaan V, IEEE CASS, Amrita Vishwa Vidyapeetham, Chennai.
