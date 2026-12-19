# Literature Review and Positioning

> **Important note on citations:** Entries marked `VERIFY DOI BEFORE CITING` are summarised from retrieved abstracts and search outputs. Several 2026 papers could not be independently opened, and some author lists in the original Consensus retrieval were truncated. Verify every DOI, author list, and finding before citing in formal publications or slides.

## Literature Comparison Table

| Paper | What it does | What it lacks relative to this project | Status |
|---|---|---|---|
| **Xin et al. (2023)** | Flexible time-space network with joint conflict-free path and speed optimisation (~10% kinetic energy saved). | No turning/rotation costs, no heading state, no congestion multiplier. | VERIFY DOI BEFORE CITING |
| **Fransen & Van Eekelen (2021)** | Admissible, monotone A\* heuristic incorporating turning costs on general geometric graphs. | Single-AGV focus; no multi-AGV reservations, speed-dependent energy, or congestion term. | VERIFY DOI BEFORE CITING |
| **Zhang et al. (2023)** | MAPF with turn actions (turn-aware CBS with symmetry breaking and redundant-branch pruning). | No speed-dependent energy objective, no speed levels, no congestion multiplier, no certified PP bound. | VERIFY DOI BEFORE CITING |
| **Nagai & Okumura (2026)** | MAPF adapted for differential-drive AGVs (straight moves, multi-step rotation, acceleration, no follower collisions). | Focuses on one-shot lightweight feasibility/scalability; no energy/speed trade-off or congestion multiplier. | VERIFY DOI BEFORE CITING |
| **Salanova et al. (2026)** | Decoupled A\* with cost inflation on vertices used by higher-priority paths + FIFO execution, scaling to 1000 agents. | No turning/heading state, no speed-dependent energy model, no certified PP gap bound. | VERIFY DOI BEFORE CITING |
| **Kato et al. (2025)** | Flow-based multiplicative congestion penalty (CMPP) on sparse graphs using MINLP for small cases. | No turning costs, no speed-dependent energy model, no space-time A\* heuristic proof. | VERIFY DOI BEFORE CITING |
| **Wang et al. (2024)** | Approximate Pareto fronts for multi-objective MAPF (including energy as a metric). | Does not combine heading-aware kinematics, speed-level thresholds, and congestion multiplier in PP. | VERIFY DOI BEFORE CITING |
| **Morag et al. (2024, 2025)** | Formalises Priority-Constrained MAPF; analyses PP suboptimality, incompleteness, and PaPS order search. | Studies plain unit-cost MAPF rather than turn-, energy-, and speed-aware costs. | VERIFY DOI BEFORE CITING |
| **Zhang et al. (2022)** | Studies spread of PP solution quality across random priority orders and learns priority orderings. | Unit-cost MAPF setting; no turn/energy/speed model or certified lower bound. | VERIFY DOI BEFORE CITING |
| **Li et al. (2022)** | MAPF-LNS2: fast repair for multi-agent path finding via large neighbourhood search. | Standard unit-step MAPF; does not model turning kinematics, speed levels, or energy. | VERIFY DOI BEFORE CITING |
| **Nannicini et al. (2011)** | Bidirectional A\* on time-dependent road networks under the FIFO property. | Road-network single-agent routing; no multi-AGV reservations or turning kinematics. | VERIFY DOI BEFORE CITING |
| **Botero-Gómez et al. (2026)** | Energy-aware route planning proxy for differential-drive robots (distance, rotation, squared rotation, clearance). | Single-robot focus; no multi-AGV conflict-free space-time planning. | VERIFY DOI BEFORE CITING |
| **Din et al. (2026)** | Orientation-aware A\* with tunable length-vs-turning weight tested on an electric wheelchair. | Single-agent pathfinding; no multi-AGV reservations, speed choice, or congestion. | VERIFY DOI BEFORE CITING |
| **Trojnacki & Agakpe (2026)** | Model-based global path planning (A\*, Theta\*, RRT\*) with dynamics for differential-drive vs skid-steer robots. | Single-robot; no multi-agent space-time coordination or congestion. | VERIFY DOI BEFORE CITING |
| **Geft & Halperin (2022)** | Proves refined NP-hardness of distance-optimal MAPF on 2D grids. | Theoretical hardness result; does not address turn/energy/congestion routing algorithms. | VERIFY DOI BEFORE CITING |
| **Ma et al. (2019)** | Consistent prioritization for MAPF; shows PP incompleteness and well-formedness conditions. | Base-graph unit-cost MAPF without heading-augmented states or energy/speed costs. | VERIFY DOI BEFORE CITING |
| **Roy et al. (2015)** | Non-linear traffic-flow queueing model for AGV container-terminal throughput. | Analytic queueing performance estimation rather than conflict-free space-time path planning. | VERIFY DOI BEFORE CITING |

## Closest Competitors and How We Differ

In the retrieved literature, **Zhang et al. (2023)** is the closest work on multi-agent turning costs (adding turn actions to CBS, without energy, speed levels, or congestion), **Xin et al. (2023)** is the closest on joint speed and conflict-free energy optimisation (without turning costs), and **Kato et al. (2025)** / **Salanova et al. (2026)** are the closest on multiplicative congestion penalties (without turning or energy). In the retrieved literature we found no work that combines heading-aware cost, speed-dependent energy, a congestion multiplier, and conflict-free prioritised planning with a stated proof that the heuristic stays admissible and consistent and a certified lower bound on the prioritised-planning gap.
