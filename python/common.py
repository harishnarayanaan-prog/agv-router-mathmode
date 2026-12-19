"""Shared experiment utilities, instance generator, best-of-K solver, and statistics."""
import copy
import math
import random
import statistics
import algo

DEFAULTS = copy.deepcopy(algo.P)
DEFAULT_MAP_SIZE = 8
DEFAULT_BLOCKED = {(3, 3), (3, 4), (4, 3), (4, 4)}

try:
    from scipy import stats as _scipy_stats
    HAS_SCIPY = True
except ImportError:
    _scipy_stats = None
    HAS_SCIPY = False

# Two-tailed 95% t critical values (alpha=0.05) for fallback if scipy is unavailable
_T_CRIT_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
    26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def setP(**overrides):
    """Restore algo.P to defaults, then apply keyword overrides."""
    for k, v in DEFAULTS.items():
        algo.P[k] = list(v) if isinstance(v, list) else v
    for k, v in overrides.items():
        algo.P[k] = list(v) if isinstance(v, list) else v


def make_instance(size, N, seed, blocked=()):
    """Generate grid and N agents on a size x size map."""
    return make_rect_instance(size, size, N, seed, blocked=blocked)


def make_rect_instance(width, height, N, seed, blocked=()):
    """Generate grid and N agents on a width x height map."""
    grid = algo.build_grid(width, height, blocked)
    rng = random.Random(seed)
    cells = list(grid)
    pick = rng.sample(cells, 2 * N)
    agents = [(pick[i], rng.randrange(4), pick[N + i]) for i in range(N)]
    return grid, agents


def best_of_k(grid, agents, K=10, mode="full", seed=0):
    """Try K random priority orders with algo.prioritized(); return lowest fleet_cost plan or None."""
    rng = random.Random(seed)
    h_cache = {(a[2], mode): algo.cost_to_go(grid, a[2], mode) for a in agents}
    best = None
    best_c = 1e18
    for _ in range(K):
        order = list(range(len(agents)))
        rng.shuffle(order)
        paths = algo.prioritized(grid, agents, order, mode, h_cache)
        if paths is not None:
            c = algo.fleet_cost(paths, mode)
            if c < best_c:
                best = paths
                best_c = c
    return best


def eval_default(paths):
    """Evaluate any plan using fleet_metrics() under the default physical model and fixed objective J."""
    saved = copy.deepcopy(algo.P)
    setP()
    try:
        m = algo.fleet_metrics(paths)
        J = algo.P["w_t"] * (m["time"] + m["waits"] * algo.P["dt"]) + algo.P["w_e"] * m["energy"]
        m["J"] = J
        return m
    finally:
        for k, v in saved.items():
            algo.P[k] = list(v) if isinstance(v, list) else v


def _t_crit(df):
    if HAS_SCIPY:
        return float(_scipy_stats.t.ppf(0.975, df=df))
    return _T_CRIT_95.get(df, 2.045 if df >= 29 else 1.96)


def paired_stats(vals):
    """Return dict with n, mean, ci_low, ci_high, p_value for a list of paired differences."""
    n = len(vals)
    if n == 0:
        return dict(n=0, mean=float("nan"), ci_low=float("nan"), ci_high=float("nan"), p=float("nan"))
    mean = statistics.mean(vals)
    if n == 1:
        return dict(n=1, mean=mean, ci_low=mean, ci_high=mean, p=1.0)
    sd = statistics.stdev(vals)
    se = sd / math.sqrt(n)
    tc = _t_crit(n - 1)
    ci_low = mean - tc * se
    ci_high = mean + tc * se
    if se == 0.0:
        p = 1.0 if mean == 0.0 else 0.0
    elif HAS_SCIPY:
        p = float(_scipy_stats.ttest_1samp(vals, 0.0).pvalue)
    else:
        t_stat = abs(mean / se)
        # Normal approximation fallback only if scipy missing
        p = math.erfc(t_stat / math.sqrt(2.0))
    return dict(n=n, mean=mean, ci_low=ci_low, ci_high=ci_high, p=p)


def holm_adjust(pvals):
    """Holm-Bonferroni step-down adjusted p-values."""
    m = len(pvals)
    indexed = sorted(enumerate(pvals), key=lambda x: x[1])
    adj = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        val = (m - rank) * p
        running_max = max(running_max, val)
        adj[orig_idx] = min(1.0, running_max)
    return adj
