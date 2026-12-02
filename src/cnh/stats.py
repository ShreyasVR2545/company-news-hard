"""Paired statistics on per-question binary outcomes: exact McNemar, Holm, tiers, bootstrap CIs."""

from __future__ import annotations

from itertools import combinations

import numpy as np
from scipy.stats import binom


def mcnemar_exact(a: np.ndarray, b: np.ndarray) -> float:
    """Two-sided exact McNemar p-value for paired 0/1 outcome vectors (binomial test on discordant pairs)."""
    a, b = np.asarray(a, dtype=bool), np.asarray(b, dtype=bool)
    only_a, only_b = int(np.sum(a & ~b)), int(np.sum(~a & b))
    return mcnemar_from_counts(only_a, only_b)


def mcnemar_from_counts(only_a: int | np.ndarray, only_b: int | np.ndarray) -> np.ndarray | float:
    """Vectorised exact p from discordant counts; p = 1 when there are no discordant pairs."""
    lo = np.minimum(only_a, only_b)
    n = np.asarray(only_a) + np.asarray(only_b)
    p = np.minimum(1.0, 2.0 * binom.cdf(lo, np.maximum(n, 1), 0.5))
    p = np.where(n == 0, 1.0, p)
    return float(p) if np.ndim(p) == 0 else p


def holm(pvalues: np.ndarray) -> np.ndarray:
    """Holm step-down adjusted p-values (same order as input). Works on the last axis."""
    p = np.asarray(pvalues, dtype=float)
    m = p.shape[-1]
    order = np.argsort(p, axis=-1)
    sorted_p = np.take_along_axis(p, order, axis=-1)
    factors = m - np.arange(m)
    adjusted = np.minimum(1.0, np.maximum.accumulate(sorted_p * factors, axis=-1))
    out = np.empty_like(adjusted)
    np.put_along_axis(out, order, adjusted, axis=-1)
    return out


def pairwise(outcomes: dict[str, np.ndarray]) -> list[dict[str, object]]:
    """Exact McNemar for every endpoint pair, with uncorrected and Holm-adjusted p-values."""
    names = list(outcomes)
    pairs = list(combinations(names, 2))
    raw = np.array([mcnemar_exact(outcomes[x], outcomes[y]) for x, y in pairs])
    adjusted = holm(raw) if len(raw) else raw
    rows = []
    for (x, y), p, q in zip(pairs, raw, adjusted):
        ox, oy = np.asarray(outcomes[x], bool), np.asarray(outcomes[y], bool)
        rows.append({"a": x, "b": y, "only_a": int(np.sum(ox & ~oy)), "only_b": int(np.sum(~ox & oy)),
                     "p": float(p), "p_holm": float(q)})
    return rows


def tiers(accuracy: dict[str, float], pvals: dict[frozenset[str], float], alpha: float = 0.05) -> list[list[str]]:
    """Openbenchmarks-style tiers: the best remaining endpoint leads a tier; every remaining endpoint the
    test cannot separate from that leader (p >= alpha) joins it. Pass raw or Holm-adjusted p-values."""
    remaining = sorted(accuracy, key=lambda k: (-accuracy[k], k))
    result = []
    while remaining:
        leader = remaining[0]
        tier = [leader] + [k for k in remaining[1:] if pvals[frozenset((leader, k))] >= alpha]
        result.append(tier)
        remaining = [k for k in remaining if k not in tier]
    return result


def bootstrap_ci(outcomes: np.ndarray, n_resamples: int = 10_000, level: float = 0.95,
                 seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap CI for a mean over questions."""
    x = np.asarray(outcomes, dtype=float)
    rng = np.random.default_rng(seed)
    means = x[rng.integers(0, len(x), size=(n_resamples, len(x)))].mean(axis=1)
    tail = (1 - level) / 2
    return float(np.quantile(means, tail)), float(np.quantile(means, 1 - tail))


def cohen_kappa(a: list[bool] | np.ndarray, b: list[bool] | np.ndarray) -> float:
    """Cohen's kappa for two binary raters. Returns 1.0 when both raters are constant and identical."""
    x, y = np.asarray(a, dtype=bool), np.asarray(b, dtype=bool)
    po = float(np.mean(x == y))
    pe = float(x.mean() * y.mean() + (1 - x.mean()) * (1 - y.mean()))
    return 1.0 if pe == 1.0 else (po - pe) / (1 - pe)
