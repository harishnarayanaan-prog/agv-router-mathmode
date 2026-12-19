"""Shared statistical conventions for Phase 1 analyses."""
import math
import statistics
import common

HAS_SCIPY = common.HAS_SCIPY


def paired_diff_summary(var_vals, ref_vals, compute_rel=True):
    """
    Compute paired difference summary for (variant - reference).
    Relative % = 100 * mean(diff) / mean(ref_vals) — never per-seed division.
    """
    assert len(var_vals) == len(ref_vals)
    n = len(var_vals)
    if n == 0:
        return dict(
            n=0, ref_mean=float("nan"), var_mean=float("nan"),
            diff_mean=float("nan"), ci_low=float("nan"), ci_high=float("nan"),
            rel_pct=None, rel_ci_low=None, rel_ci_high=None, p=float("nan"),
        )
    diffs = [v - r for v, r in zip(var_vals, ref_vals)]
    st = common.paired_stats(diffs)
    ref_mean = statistics.mean(ref_vals)
    var_mean = statistics.mean(var_vals)

    rel_pct = rel_ci_low = rel_ci_high = None
    if compute_rel and abs(ref_mean) > 1e-12:
        rel_pct = 100.0 * st["mean"] / ref_mean
        rel_ci_low = 100.0 * st["ci_low"] / ref_mean
        rel_ci_high = 100.0 * st["ci_high"] / ref_mean

    return dict(
        n=n,
        ref_mean=ref_mean,
        var_mean=var_mean,
        diff_mean=st["mean"],
        ci_low=st["ci_low"],
        ci_high=st["ci_high"],
        rel_pct=rel_pct,
        rel_ci_low=rel_ci_low,
        rel_ci_high=rel_ci_high,
        p=st["p"],
    )


def holm_adjust(pvals):
    return common.holm_adjust(pvals)
