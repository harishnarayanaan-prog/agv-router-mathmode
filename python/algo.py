"""Turn-, energy- and congestion-aware multi-AGV routing (reference skeleton)."""
import heapq
import math
import random

P = dict(
    vmax=0.5,
    speeds=[0.3, 0.5, 0.7],
    a0=3.0,
    a2=8.0,  # energy/m = a0 + a2*v^2
    omega=1.0,
    t_stop=0.6,
    beta=1.2,
    gamma=0.9,
    p_idle=0.3,
    w_t=1.0,
    w_e=0.5,
    dt=1.0,
    kappa=0.5,
    p=2,
    W=5,
    d=1.0,
)

DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # headings 0=E 1=N 2=W 3=S


def build_grid(n, m, blocked=()):
    g = {}
    for x in range(n):
        for y in range(m):
            if (x, y) in blocked:
                continue
            g[(x, y)] = []
            for k, (dx, dy) in enumerate(DIRS):
                u = (x + dx, y + dy)
                if 0 <= u[0] < n and 0 <= u[1] < m and u not in blocked:
                    g[(x, y)].append((u, k))
    return g


def turn_angle(h0, h1):
    return {0: 0.0, 1: math.pi / 2, 2: math.pi, 3: math.pi / 2}[(h1 - h0) % 4]


def speeds_for(mode):
    return P['speeds'] if mode == "full" else [P['vmax']]


def move_cost(h0, h1, v):
    """Physical time T (s) and energy E (J): rotate h0 -> h1, then drive one edge at speed v."""
    th = turn_angle(h0, h1)
    turned = th > 0
    T = P['d'] / v + th / P['omega'] + (P['t_stop'] if turned else 0.0)
    E = (P['a0'] + P['a2'] * v * v) * P['d'] + P['beta'] * th + (P['gamma'] if turned else 0.0)
    return T, E


def static_cost(h0, h1, mode):
    """Cheapest static cost of the move over the allowed speeds (a lower bound for A*)."""
    if mode == "dist":  # baseline B1: distance only
        return P['d']
    best = 1e18
    for v in speeds_for(mode):
        T, E = move_cost(h0, h1, v)
        c = P['w_t'] * T if mode == "turn" else P['w_t'] * T + P['w_e'] * E
        best = min(best, c)
    return best


def wait_cost(mode):
    if mode == "dist":
        return 0.01
    if mode == "turn":
        return P['w_t'] * P['dt']
    return P['w_t'] * P['dt'] + P['w_e'] * P['p_idle'] * P['dt']


def cost_to_go(g, goal, mode):
    """Exact static cost-to-go h(v,heading): backward Dijkstra on the (vertex, heading) graph."""
    rev = {}
    for v, outs in g.items():
        for u, k in outs:
            rev.setdefault(u, []).append((v, k))
    dist = {(goal, h): 0.0 for h in range(4)}
    pq = [(0.0, goal, h) for h in range(4)]
    heapq.heapify(pq)
    while pq:
        c, u, hu = heapq.heappop(pq)
        if c > dist.get((u, hu), 1e18):
            continue
        for v, k in rev.get(u, []):
            if k != hu:  # arrival heading must equal edge heading
                continue
            for hv in range(4):
                nc = c + static_cost(hv, k, mode)
                if nc < dist.get((v, hv), 1e18):
                    dist[(v, hv)] = nc
                    heapq.heappush(pq, (nc, v, hv))
    return dist


class Reservations:
    def __init__(self):
        self.v, self.e, self.park, self.last = set(), set(), {}, {}

    def vfree(self, v, t):
        return (v, t) not in self.v and not (v in self.park and t >= self.park[v])

    def efree(self, u, w, t, dur):
        key = frozenset((u, w))
        return all((key, s) not in self.e for s in range(t, t + dur))

    def parkable(self, v, t):
        return v not in self.park and t > self.last.get(v, -1)

    def add(self, path):
        for (v, h, t, _), (w, h2, t2, _) in zip(path, path[1:]):
            for s in range(t, t2):
                self.v.add((v, s))
                self.last[v] = max(self.last.get(v, -1), s)
                if v != w:
                    self.e.add((frozenset((v, w)), s))
        v, h, t, _ = path[-1]
        self.park[v] = t

    def density(self, u, w, t):
        n = sum(
            1
            for s in range(t - P['W'] // 2, t + P['W'] // 2 + 1)
            for x in (u, w)
            if (x, s) in self.v
        )
        return n / P['W']


def plan(g, start, h0, goal, res, h_tab, mode="full", t_max=250):
    """Space-time A* over states (vertex, heading, step) against a reservation table."""
    s0 = (start, h0, 0)
    best, parent, spd = {s0: 0.0}, {}, {}
    pq = [(h_tab[(start, h0)], 0.0, s0)]
    while pq:
        f, gc, s = heapq.heappop(pq)
        if gc > best.get(s, 1e18):
            continue
        v, h, t = s
        if v == goal and res.parkable(v, t):
            seq = [s]
            while seq[-1] in parent:
                seq.append(parent[seq[-1]])
            seq = seq[::-1]
            return [(a, b, c, spd.get((a, b, c))) for (a, b, c) in seq]  # (v, heading, step, speed used)
        if t >= t_max:
            continue
        nxt = []
        if res.vfree(v, t + 1):  # wait one step
            nxt.append(((v, h, t + 1), wait_cost(mode), None))
        for w, k in g[v]:  # rotate, then drive along edge
            for sp in speeds_for(mode):
                T, E = move_cost(h, k, sp)
                dur = max(1, math.ceil(T / P['dt']))
                if not all(res.vfree(v, t + i) for i in range(1, dur)):
                    continue
                if not (res.vfree(w, t + dur) and res.efree(v, w, t, dur)):
                    continue
                if mode == "full":
                    m = 1.0 + P['kappa'] * res.density(v, w, t) ** P['p']  # BPR multiplier >= 1
                    c = P['w_t'] * T * m + P['w_e'] * E
                elif mode == "turn":
                    c = P['w_t'] * T
                else:
                    c = P['d']
                nxt.append(((w, k, t + dur), c, sp))
        for s2, c, sp in nxt:
            g2 = gc + c
            if g2 < best.get(s2, 1e18):
                best[s2] = g2
                parent[s2] = s
                spd[s2] = sp
                heapq.heappush(pq, (g2 + h_tab[(s2[0], s2[1])], g2, s2))
    return None


def prioritized(g, agents, order, mode="full", h_cache=None):
    """agents[i] = (start, heading, goal). Returns {i: path} or None if some agent fails."""
    res, paths = Reservations(), {}
    for i in order:
        start, h0, goal = agents[i]
        h_tab = (h_cache or {}).get((goal, mode)) or cost_to_go(g, goal, mode)
        path = plan(g, start, h0, goal, res, h_tab, mode)
        if path is None:
            return None
        res.add(path)
        paths[i] = path
    return paths


def metrics(path):
    """Evaluate ANY path with the full physical model (fair comparison across modes)."""
    T = E = turns = waits = 0
    for (v, h, t, _), (w, h2, t2, sp) in zip(path, path[1:]):
        if v == w:
            E += P['p_idle'] * P['dt']
            waits += 1
        else:
            Tm, Em = move_cost(h, h2, sp)
            E += Em
            T += Tm
            turns += turn_angle(h, h2) > 0
    return dict(steps=path[-1][2], time=T, energy=E, turns=turns, waits=waits)


def fleet_metrics(paths):
    ms = [metrics(p) for p in paths.values()]
    return dict(
        soc=sum(m['steps'] for m in ms),
        makespan=max(m['steps'] for m in ms),
        time=sum(m['time'] for m in ms),
        energy=sum(m['energy'] for m in ms),
        turns=sum(m['turns'] for m in ms),
        waits=sum(m['waits'] for m in ms),
    )


def random_order_experiment(g, agents, mode="full", runs=100, seed=0):
    rng = random.Random(seed)
    cache = {(a[2], mode): cost_to_go(g, a[2], mode) for a in agents}
    out = []
    for _ in range(runs):
        order = list(range(len(agents)))
        rng.shuffle(order)
        paths = prioritized(g, agents, order, mode, cache)
        out.append(None if paths is None else fleet_metrics(paths))
    return out


# ---------------------------------------------------------------- best-of-K orders and repair


def fleet_cost(paths, mode="full"):
    """Static weighted cost of a whole plan (same scale the planner minimises, without congestion)."""
    total = 0.0
    for p in paths.values():
        for (v, h, t, _), (w, h2, t2, sp) in zip(p, p[1:]):
            if v == w:
                total += wait_cost(mode)
            elif mode == "dist":
                total += P['d']
            else:
                T, E = move_cost(h, h2, sp)
                total += P['w_t'] * T + (P['w_e'] * E if mode == "full" else 0.0)
    return total


def repair(g, agents, paths, mode="full", iters=30, k=2, seed=0, h_cache=None):
    """LNS-style repair: remove k random AGVs, replan them around the rest, keep if cheaper."""
    rng = random.Random(seed)
    best, best_c = dict(paths), fleet_cost(paths, mode)
    ids = list(range(len(agents)))
    for _ in range(iters):
        subset = rng.sample(ids, min(k, len(ids)))
        res = Reservations()
        for i in ids:
            if i not in subset:
                res.add(best[i])
        trial, ok = dict(best), True
        rng.shuffle(subset)
        for i in subset:
            start, h0, goal = agents[i]
            h_tab = (h_cache or {}).get((goal, mode)) or cost_to_go(g, goal, mode)
            path = plan(g, start, h0, goal, res, h_tab, mode)
            if path is None:
                ok = False
                break
            res.add(path)
            trial[i] = path
        if ok:
            c = fleet_cost(trial, mode)
            if c < best_c - 1e-9:
                best, best_c = trial, c
    return best


def solve(g, agents, mode="full", K=10, repair_iters=30, k=2, seed=0):
    """Best of K random priority orders, then LNS-style repair. Returns paths or None."""
    rng = random.Random(seed)
    cache = {(a[2], mode): cost_to_go(g, a[2], mode) for a in agents}
    best, best_c = None, 1e18
    for _ in range(K):
        order = list(range(len(agents)))
        rng.shuffle(order)
        paths = prioritized(g, agents, order, mode, cache)
        if paths is not None:
            c = fleet_cost(paths, mode)
            if c < best_c:
                best, best_c = paths, c
    if best is None:
        return None
    return repair(g, agents, best, mode, repair_iters, k, seed, cache) if repair_iters else best
