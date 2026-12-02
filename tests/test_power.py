import numpy as np
import pytest

from cnh.power import Scenario, calibrate, marginal, separated_pairs, simulate


@pytest.mark.parametrize("p,sigma", [(0.5, 1.0), (0.78, 2.0), (0.997, 1.0), (0.42, 2.0)])
def test_calibration_hits_target_accuracy(p, sigma):
    assert marginal(calibrate(p, sigma), sigma) == pytest.approx(p, abs=1e-6)


def test_simulated_accuracy_matches_scenario():
    rng = np.random.default_rng(0)
    out = simulate(Scenario("t", (0.8, 0.5)), n=200, sims=500, sigma=1.5, rng=rng)
    assert out.mean(axis=(0, 1)) == pytest.approx([0.8, 0.5], abs=0.01)


def test_identical_endpoints_are_never_separated():
    outcomes = np.repeat(np.random.default_rng(1).random((100, 60, 1)) < 0.6, 3, axis=2)
    holm_count, raw_count = separated_pairs(outcomes)
    assert holm_count.max() == 0 and raw_count.max() == 0


def test_saturation_power_extremes():
    from cnh.power import saturation_power

    assert saturation_power(0.78, 80) > 0.98
    assert saturation_power(0.99, 80) < 0.01
    assert saturation_power(0.85, 80) > saturation_power(0.90, 80)


def test_saturation_upper_bound_matches_resampling():
    rng = np.random.default_rng(3)
    x = np.r_[np.ones(70), np.zeros(10)]
    boots = rng.choice(x, size=(20000, 80)).mean(1)
    from scipy.stats import binom
    assert np.quantile(boots, 0.975) == pytest.approx(binom.ppf(0.975, 80, 70 / 80) / 80, abs=0.0126)
