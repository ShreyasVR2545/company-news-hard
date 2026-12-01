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
