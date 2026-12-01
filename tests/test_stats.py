import numpy as np
import pytest
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

from cnh.stats import bootstrap_ci, holm, mcnemar_exact, mcnemar_from_counts, pairwise, tiers


@pytest.mark.parametrize("only_a,only_b", [(0, 0), (1, 0), (5, 1), (10, 2), (13, 1), (7, 7), (30, 12)])
def test_mcnemar_matches_statsmodels(only_a, only_b):
    table = [[20, only_a], [only_b, 5]]
    expected = mcnemar(table, exact=True).pvalue if only_a + only_b else 1.0
    assert mcnemar_from_counts(only_a, only_b) == pytest.approx(expected)


def test_mcnemar_exact_on_vectors():
    a = np.array([1, 1, 1, 1, 1, 0, 0, 1])
    b = np.array([0, 0, 0, 1, 1, 0, 1, 1])
    assert mcnemar_exact(a, b) == pytest.approx(mcnemar_from_counts(3, 1))


def test_holm_matches_statsmodels():
    p = np.array([0.01, 0.04, 0.03, 0.005, 0.5])
    assert holm(p) == pytest.approx(multipletests(p, method="holm")[1])


def test_holm_vectorised_rows():
    p = np.array([[0.01, 0.2, 0.03], [0.5, 0.001, 0.02]])
    for row, adj in zip(p, holm(p)):
        assert adj == pytest.approx(multipletests(row, method="holm")[1])


def test_tiers_top_down():
    acc = {"a": 0.9, "b": 0.85, "c": 0.5, "d": 0.45}
    p = {frozenset(k): v for k, v in {("a", "b"): 0.4, ("a", "c"): 0.001, ("a", "d"): 0.001,
                                      ("b", "c"): 0.01, ("b", "d"): 0.01, ("c", "d"): 0.8}.items()}
    assert tiers(acc, p) == [["a", "b"], ["c", "d"]]


def test_pairwise_reports_counts():
    rows = pairwise({"x": np.array([1, 1, 0]), "y": np.array([0, 1, 1])})
    assert rows[0]["only_a"] == 1 and rows[0]["only_b"] == 1 and rows[0]["p"] == 1.0


def test_bootstrap_ci_brackets_mean():
    x = np.r_[np.ones(70), np.zeros(30)]
    lo, hi = bootstrap_ci(x, n_resamples=2000)
    assert lo < 0.7 < hi and hi - lo < 0.25
