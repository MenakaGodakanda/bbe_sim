"""Verification only: the vectorised leverage used in experiments E2 and S1-S6
(sort + cumulative sum) must equal the literal greedy Algorithm 3."""
import numpy as np
from bbe.attack import greedy_leverage, min_dust


def lev_vectorised(balances, budget, rule, c, p, q, delta):
    B = np.array(balances, dtype=np.int64)
    share = np.maximum(1, -(-(p * B) // (q - p)))
    if rule == "poison":
        cost = np.ones_like(B) + c
    elif rule == "share":
        cost = share + c
    else:
        cost = np.maximum(np.maximum(delta, share), 1) + c
    return int(np.searchsorted(np.cumsum(np.sort(cost)), budget, side="right"))


def test_vectorised_equals_greedy():
    rng = np.random.default_rng(7)
    p, q = 1, 10
    for _ in range(200):
        bal = rng.integers(0, 5_000_000_000, size=rng.integers(1, 300)).tolist()
        budget = int(rng.integers(0, 20_000_000_000))
        c = int(rng.integers(0, 1_000_000))
        delta = int(rng.integers(0, 500_000_000))
        for rule in ("poison", "share", "bbe"):
            n, spent = greedy_leverage(bal, budget, rule, c, delta=delta, p=p, q=q)
            assert n == lev_vectorised(bal, budget, rule, c, p, q, delta), rule
            assert spent <= budget


def test_zero_balance_costs_one_unit_under_share():
    assert min_dust("share", 0, p=1, q=10) == 1
