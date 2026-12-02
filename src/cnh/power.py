"""Power simulation for H1: how many questions the hard set needs to separate endpoint pairs.

Model: question i has latent difficulty d_i ~ N(0, sigma^2); endpoint k answers correctly with probability
sigmoid(a_k - d_i), with a_k calibrated so that the marginal accuracy equals the scenario's p_k. A shared
difficulty makes endpoints' outcomes correlated, as on real benchmarks (hard questions are hard for all).
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np
from scipy.optimize import brentq

from .stats import holm, mcnemar_from_counts

_NODES, _WEIGHTS = np.polynomial.hermite_e.hermegauss(80)
_WEIGHTS = _WEIGHTS / _WEIGHTS.sum()


def marginal(a: float, sigma: float) -> float:
    return float(np.sum(_WEIGHTS / (1 + np.exp(-(a - sigma * _NODES)))))


def calibrate(p: float, sigma: float) -> float:
    return brentq(lambda a: marginal(a, sigma) - p, -30, 30)


@dataclass(frozen=True)
class Scenario:
    name: str
    accuracies: tuple[float, ...]


HARD_SCENARIOS = (
    Scenario("wide (78/68/60/50/42)", (0.78, 0.68, 0.60, 0.50, 0.42)),
    Scenario("moderate (78/72/66/60/54)", (0.78, 0.72, 0.66, 0.60, 0.54)),
    Scenario("narrow (78/75/72/69/66)", (0.78, 0.75, 0.72, 0.69, 0.66)),
)
# Their 1 Dec 2026 board accuracies for our five endpoints (Exa lite, Linkup fast, Tavily advanced,
# TinyFish, Firecrawl), used as the public-set stand-in.
PUBLIC_SCENARIO = Scenario("public (board)", (0.997, 0.997, 0.990, 0.940, 0.917))


def simulate(scenario: Scenario, n: int, sims: int, sigma: float, rng: np.random.Generator) -> np.ndarray:
    """Boolean outcomes, shape (sims, n, k)."""
    a = np.array([calibrate(p, sigma) for p in scenario.accuracies])
    d = rng.normal(0, sigma, size=(sims, n, 1))
    prob = 1 / (1 + np.exp(-(a[None, None, :] - d)))
    return rng.random(prob.shape) < prob


def separated_pairs(outcomes: np.ndarray, alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    """Number of Holm-separated and uncorrected-separated pairs per simulation."""
    k = outcomes.shape[-1]
    pvals = []
    for i, j in combinations(range(k), 2):
        x, y = outcomes[..., i], outcomes[..., j]
        pvals.append(mcnemar_from_counts((x & ~y).sum(-1), (~x & y).sum(-1)))
    p = np.stack(pvals, axis=-1)
    return (holm(p) < alpha).sum(-1), (p < alpha).sum(-1)


def matched_public_median(n: int, sims: int, sigma: float, rng: np.random.Generator,
                          n_public: int = 100, subsets: int = 200) -> float:
    """Median Holm-separated pairs over random size-n subsets of simulated 100-question public sets."""
    public = simulate(PUBLIC_SCENARIO, n_public, sims, sigma, rng)
    counts = []
    for _ in range(subsets // 10):
        idx = np.argsort(rng.random((sims, n_public)), axis=1)[:, :n]
        sub = np.take_along_axis(public, idx[..., None], axis=1)
        counts.append(separated_pairs(sub)[0])
    return float(np.median(np.concatenate(counts)))


def power_table(ns: tuple[int, ...], sigmas: tuple[float, ...], sims: int = 4000, seed: int = 7,
                scenarios: tuple[Scenario, ...] = HARD_SCENARIOS) -> list[dict[str, object]]:
    rng = np.random.default_rng(seed)
    rows = []
    for sigma in sigmas:
        public_full_holm, _ = separated_pairs(simulate(PUBLIC_SCENARIO, 100, sims, sigma, rng))
        for n in ns:
            pub_median = matched_public_median(n, sims // 4, sigma, rng)
            for scenario in scenarios:
                holm_count, raw_count = separated_pairs(simulate(scenario, n, sims, sigma, rng))
                rows.append({
                    "sigma": sigma, "n": n, "scenario": scenario.name,
                    "mean_holm_pairs": float(holm_count.mean()), "mean_raw_pairs": float(raw_count.mean()),
                    "public_matched_median": pub_median,
                    "public_full_mean": float(public_full_holm.mean()),
                    "power_h1b": float((holm_count > pub_median).mean()),
                    "p_at_least_2": float((holm_count >= 2).mean()),
                    "p_at_least_3": float((holm_count >= 3).mean()),
                    "p_at_least_5": float((holm_count >= 5).mean()),
                })
    return rows


def saturation_power(p_best: float, n: int, level: float = 0.95, bound: float = 0.95) -> float:
    """P(the best endpoint's percentile-bootstrap upper bound is below `bound`) for true accuracy p_best.

    For a 0/1 vector with k successes, the bootstrap distribution of the mean is Binomial(n, k/n)/n, so the
    upper bound is its (1+level)/2 quantile. This sums exactly over k instead of simulating.
    """
    from scipy.stats import binom

    k = np.arange(n + 1)
    upper = binom.ppf((1 + level) / 2, n, k / n) / n
    return float(binom.pmf(k, n, p_best)[upper < bound].sum())
