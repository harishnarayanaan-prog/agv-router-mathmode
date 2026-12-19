# Mathematical Model and Proofs

This document presents the mathematical formulation of the turn-, energy- and congestion-aware multi-AGV routing model, exactly as implemented in [`python/algo.py`](../python/algo.py).

---

## 1. Fundamentals

- **Graph:** A directed graph $G = (V, E)$, where each vertex $v \in V$ is a junction or grid cell and each directed edge $e = (v, u) \in E$ has length $d_e > 0$ and compass heading $\varphi_e \in \{0, \pi/2, \pi, 3\pi/2\}$ (East, North, West, South).
- **Dijkstra's algorithm:** Computes single-source shortest paths on graphs with non-negative edge weights in $O((|V| + |E|)\log |V|)$ time. Run on reversed edges from a goal $g$, it yields the exact static cost-to-go $h(v, \theta)$ from every $(v, \theta)$ pair.
- **A\* search:** Expands states in increasing order of $f(s) = g(s) + h(s)$, where $g(s)$ is the accumulated path cost and $h(s)$ is an estimate of the remaining cost.
  - *Admissible:* $h(s) \le h^*(s)$ for every state $s$, where $h^*(s)$ is the true minimum remaining cost.
  - *Consistent (monotone):* $h(s) \le c(s \to s') + h(s')$ for every transition $s \to s'$, with $h(\text{goal}) = 0$. Consistency implies admissibility and guarantees that A\* never needs to reopen a closed state.
  - *Tiny worked example:* On a 2-edge straight path $A \to B \to C$ with unit edge cost $1$, $h(C)=0, h(B)=1, h(A)=2$. Along $A \to B$, $f(B) = g(B)+h(B) = 1+1 = 2 \ge f(A) = 0+2 = 2$.
- **Time-expanded graph:** States are $s = (v, \theta, t)$ where $v \in V$, $\theta \in \{0,1,2,3\}$ is the heading, and $t \in \{0, 1, \dots, T_{\max}\}$ is the discrete time step. Because time is part of the state, every transition cost in the expanded graph is a fixed number, so standard A\* applies without requiring a FIFO assumption.

---

## 2. Cost Model and Units

Let $q \in Q$ be the chosen forward speed level (`P['speeds'] = [0.3, 0.5, 0.7]`). For an edge $e = (v, u)$ entered from heading $\theta$:

- **Turn angle:** $\Delta\theta = |\text{wrap}(\varphi_e - \theta)| \in \{0, \pi/2, \pi\}$ (`turn_angle`).
- **Physical duration $T$ and energy $E$ (`move_cost`):**
  $$T(\theta, e, q) = \frac{d}{\,q\,} + \frac{\Delta\theta}{\omega} + t_{\text{stop}}\,\mathbf{1}[\Delta\theta > 0]$$
  $$E(\theta, e, q) = (a_0 + a_2 q^2)d + \beta\,\Delta\theta + \gamma\,\mathbf{1}[\Delta\theta > 0]$$
- **Discrete step duration:** $k = \max(1, \lceil T / \Delta t \rceil)$.
- **Congestion multiplier (`Reservations.density` and `plan`):**
  Let $n_e(t)$ be the number of reserved vertex slots at endpoints $u$ and $v$ within the window $[t - \lfloor W/2 \rfloor,\, t + \lfloor W/2 \rfloor]$, and $\text{cap}_e = W$:
  $$m_e(t) = 1 + \kappa \left(\frac{n_e(t)}{W}\right)^p \ge 1$$
  Because $\kappa \ge 0$ and $n_e(t) \ge 0$, we always have $m_e(t) \ge 1$.
- **Action cost:**
  - *Move (mode `"full"`):* $c(s \to s') = w_t \, T(\theta, e, q) \, m_e(t) + w_e \, E(\theta, e, q)$.
  - *Wait one step:* $c_{\text{wait}} = w_t \Delta t + w_e P_{\text{idle}} \Delta t \ge 0$.

| Symbol | Meaning | Unit | Default (toy) |
|---|---|---|---|
| $q, v$ | Forward speed levels | $\text{m/s}$ | $\{0.3, 0.5, 0.7\}$ |
| $d$ | Edge length | $\text{m}$ | $1.0$ |
| $\omega$ | Rotation rate | $\text{rad/s}$ | $1.0$ |
| $t_{\text{stop}}$ | Stop/restart time per turn | $\text{s}$ | $0.6$ |
| $a_0$ | Base energy per metre | $\text{J/m}$ | $3.0$ |
| $a_2$ | Speed-squared coefficient | $\text{J}\cdot\text{s}^2/\text{m}^3$ | $8.0$ |
| $\beta$ | Energy per radian turned | $\text{J/rad}$ | $1.2$ |
| $\gamma$ | Fixed stop-start energy per turn | $\text{J}$ | $0.9$ |
| $P_{\text{idle}}$ | Idle power while waiting | $\text{W} = \text{J/s}$ | $0.3$ |
| $\Delta t$ | Discrete time step | $\text{s}$ | $1.0$ |
| $w_t$ | Weight of time | $\text{cost/s}$ | $1.0$ |
| $w_e$ | Weight of energy | $\text{cost/J}$ | $0.5$ |
| $\kappa, p, W$ | Congestion strength, exponent, window | dimensionless, dimensionless, steps | $0.5, 2, 5$ |

---

## 3. Heuristic Admissibility and Consistency (Lemmas 1 & 2)

Define the static move cost $c_0(\theta, e) = \min_{q \in Q} \big[ w_t T(\theta, e, q) + w_e E(\theta, e, q) \big]$ (`static_cost`), and define $h(v, \theta)$ as the exact shortest path cost from $(v, \theta)$ to any $(g, \cdot)$ in the static $(V \times \{0,1,2,3\})$ graph (`cost_to_go`).

**Assumptions:** (i) $w_t, w_e \ge 0$ and all physical parameters are non-negative so $T, E, c_{\text{wait}} \ge 0$; (ii) congestion multiplier $m_e(t) \ge 1$; (iii) the reservation table is fixed during a single AGV's A\* search; (iv) the heuristic uses the exact same speed set $Q$ as the planner.

### Lemma 1 (Admissibility)
*For every state $s = (v, \theta, t)$ and any fixed reservation table, $h(v, \theta) \le h^*(s)$.*

**Proof (by domination).** Let $\pi$ be any feasible continuation from $s = (v, \theta, t)$ to a goal state $(g, \theta_g, t_g)$ in the space-time graph. Projecting $\pi$ onto $(V \times \{0,1,2,3\})$ by dropping the time coordinate turns every wait into a zero-length self-loop and leaves a valid static path from $(v, \theta)$ to $(g, \theta_g)$. Every move in $\pi$ has cost $w_t T m_e(t) + w_e E \ge w_t T + w_e E \ge c_0(\theta, e)$ since $m_e(t) \ge 1$, and every wait has cost $c_{\text{wait}} \ge 0$. Summing along $\pi$, the space-time cost is at least the static path cost, which is at least the static shortest-path cost $h(v, \theta)$. $\blacksquare$

### Lemma 2 (Consistency)
*For every feasible space-time transition $s \to s'$, $h(v, \theta) \le c(s \to s') + h(v', \theta')$, and $h(g, \cdot) = 0$.*

**Proof (by domination).**
- *Move:* If $s = (v, \theta, t) \to s' = (u, \varphi_e, t+k)$, then $(v, \theta) \to (u, \varphi_e)$ is an edge in the static graph with cost $c_0(\theta, e)$. By optimality of $h$, $h(v, \theta) \le c_0(\theta, e) + h(u, \varphi_e) \le c(s \to s') + h(u, \varphi_e)$ because $m_e(t) \ge 1$.
- *Wait:* If $s = (v, \theta, t) \to s' = (v, \theta, t+1)$, then $(v, \theta)$ is unchanged, so $h(v, \theta) = h(v', \theta') \le c_{\text{wait}} + h(v', \theta')$ because $c_{\text{wait}} \ge 0$.
- *Goal:* By construction in `cost_to_go`, $h(g, \theta) = 0$ for all $\theta \in \{0,1,2,3\}$. $\blacksquare$

Consequently, space-time A\* returns an optimal path for each individual AGV given the fixed reservations of earlier AGVs.

---

## 4. Certified Lower Bound on Fleet Cost (Lemma 3)

### Lemma 3 (Certified Gap Upper Bound)
*Let $C_{\text{OPT}}$ be the minimum static weighted cost over all conflict-free plans for $N$ AGVs, and let $C_{\text{PP}}$ be the static weighted cost (`fleet_cost(..., "full")`) of any feasible conflict-free plan. Define:*
$$LB = \sum_{i=1}^{N} h(s_i, \theta_i^0)$$
*Then $LB \le C_{\text{OPT}} \le C_{\text{PP}}$, and therefore the relative optimality gap satisfies:*
$$\frac{C_{\text{PP}} - C_{\text{OPT}}}{C_{\text{OPT}}} \le \frac{C_{\text{PP}} - LB}{LB}$$

**Proof.** In any conflict-free plan, each AGV $i$'s trajectory is a valid path from $(s_i, \theta_i^0)$ to its goal. By Lemma 1 (with $m=1$), its static cost is at least $h(s_i, \theta_i^0)$. Summing over $i=1,\dots,N$ gives $LB \le C$ for every conflict-free plan, hence $LB \le C_{\text{OPT}} \le C_{\text{PP}}$. Since $x \mapsto (C_{\text{PP}} - x)/x$ is strictly decreasing for $x > 0$ and $C_{\text{OPT}} \ge LB > 0$, the bound follows. $\blacksquare$

**Conditions:** (1) $h$ and the planner must use the exact same static cost and speed set $Q$; (2) $C_{\text{PP}}$ is evaluated with the static cost (`m = 1`, i.e., `fleet_cost`); (3) the bound is computed only on solved instances, with success counts reported separately; (4) $(C_{\text{PP}} - LB)/LB$ is an **upper bound** on the gap, not the exact gap itself, and loosens as inter-AGV conflicts force waits and detours.

---

## 5. Expected Turns on Monotone Grid Paths

*Standard counting identity used as motivation:* On an obstacle-free grid, choose uniformly at random among all $\binom{a+b}{a}$ shortest paths taking $a$ right-steps and $b$ up-steps.

Let $X_j = 1$ if step $j$ and step $j+1$ have different directions ($j = 1, \dots, a+b-1$), and $0$ otherwise. The total number of turns is $X = \sum_{j=1}^{a+b-1} X_j$. By symmetry, for every $j$,
$$\mathbb{P}(X_j = 1) = \frac{a}{a+b}\cdot\frac{b}{a+b-1} + \frac{b}{a+b}\cdot\frac{a}{a+b-1} = \frac{2ab}{(a+b)(a+b-1)}$$
By linearity of expectation:
$$\mathbb{E}[X] = (a+b-1)\,\mathbb{P}(X_1 = 1) = \frac{2ab}{a+b}$$
For $a = b = n-1$ (corner-to-corner on an $n \times n$ grid), $\mathbb{E}[X] = n - 1$ (e.g., $9$ turns on a $10 \times 10$ grid vs. $1$ turn for an L-shaped path).

---

## 6. Speed Choice, Convexity, and Switching Thresholds

On a straight edge of length $d$ ($\Delta\theta = 0$) with $m=1$, the cost at speed $v > 0$ is:
$$f(v) = d\left[\frac{w_t}{v} + w_e(a_0 + a_2 v^2)\right]$$
Setting $f'(v) = d\left[-\frac{w_t}{v^2} + 2 a_2 w_e v\right] = 0$ gives the unique minimum ($f''(v) = d[2w_t/v^3 + 2a_2 w_e] > 0$):
$$v^* = \left(\frac{w_t}{2 a_2 w_e}\right)^{1/3}$$
Note that $a_0$ drops out of $v^*$. Taking logarithms gives the parameter elasticities: $v^* \propto w_t^{1/3} \, w_e^{-1/3} \, a_2^{-1/3}$, and under congestion multiplier $m$ on the time term, $v^*$ scales by $m^{1/3}$.

**Convexity in $\tau = 1/v$:** Writing $E(\tau) = a_0 + a_2/\tau^2$ gives $E''(\tau) = 6a_2/\tau^4 > 0$, so energy per metre is strictly convex in time per metre. Consequently, any finite set of discrete speeds $Q = \{0.3, 0.5, 0.7\}$ lies in convex position on its lower convex hull, meaning **every** discrete speed level is a supported Pareto point (minimiser for some weight ratio $w_e/w_t$).

**Exact switching thresholds:** Two adjacent speeds $v_1 < v_2$ tie when $f(v_1) = f(v_2)$:
$$\frac{w_e}{w_t} = \frac{1/v_1 - 1/v_2}{a_2(v_2^2 - v_1^2)}$$
With $a_2 = 8.0$:
- Between $0.3$ and $0.5\text{ m/s}$: $w_e/w_t = \frac{1/0.3 - 1/0.5}{8(0.25 - 0.09)} = \frac{1.3333}{1.28} \approx 1.0417$.
- Between $0.5$ and $0.7\text{ m/s}$: $w_e/w_t = \frac{1/0.5 - 1/0.7}{8(0.49 - 0.25)} = \frac{0.5714}{1.92} \approx 0.2976$.

**Warning:** Do not round $v^*$ to the nearest discrete speed. At $w_e = 1, w_t = 1$, $v^* = 0.397\text{ m/s}$ is closer to $0.3$ than $0.5$, yet $w_e/w_t = 1.0 < 1.0417$, so the true optimal discrete level is $0.5\text{ m/s}$ because $f(v)$ is asymmetric.

---

## 7. Incompleteness of Prioritised Planning (Counterexample)

Prioritised planning is neither complete nor optimal. Consider the 4-vertex graph with vertices $\{A, B, C, D\}$ and undirected edges $A\text{--}B$, $B\text{--}C$, $B\text{--}D$ (a corridor $A\text{--}B\text{--}C$ with one passing siding $D$ at $B$). Suppose AGV 1 must travel $A \to C$ and AGV 2 must travel $C \to A$, with unit-time steps and goal parking:
- **Order $(1, 2)$:** AGV 1 takes $A, B, C$ (at $B$ at $t=1$, parked at $C$ from $t=2$). AGV 2 cannot stay at $C$ at $t=2$, cannot enter $B$ at $t=1$ (vertex conflict), and cannot swap along $B\text{--}C$ at $t=1$ (edge conflict). No plan exists for AGV 2.
- **Order $(2, 1)$:** Symmetric failure.
- **Joint plan (4 steps):** $(A, C) \xrightarrow{t=1} (B, C) \xrightarrow{t=2} (D, B) \xrightarrow{t=3} (B, A) \xrightarrow{t=4} (C, A)$, where AGV 1 steps aside into $D$ while AGV 2 passes.

---

## 8. Weighted-Sum Pareto Limitation

A weighted sum $w_t T + w_e E$ can only recover **supported** Pareto-optimal solutions (those lying on the lower convex hull of the feasible $(T, E)$ set). While every speed level on a single segment is supported due to convexity of $E(\tau)$, non-convexities can arise across multi-AGV plans from discrete route choices, turns, and reservations, so unsupported Pareto points cannot be found by sweeping $w_e/w_t$ alone.
