"""Theorem 1 under an explicit budget model (synthetic fixtures; verification only).

Budget model: the attacker's total outlay B covers BOTH the tainted value it injects (D) and the fee c of every
transfer it makes (n transfers): D + n*c <= B. Proof: a flagged address holds >= delta of tainted value and the
total tainted value never exceeds D (conservation), so f*delta <= D; each flagged address received at least one
transfer and each transfer has one recipient, so f <= n; hence f*(delta + c) <= D + n*c <= B.
"""
import random
from bbe.engine import Ledger
from bbe.attack import min_dust, greedy_leverage


def _attack(rnd, policy, B, c, delta, n_victims=60, relays=5):
    """Random strategy: split D among direct victims and relays that forward onward; every transfer costs c."""
    L = Ledger(policy)
    victims = [f"v{i}" for i in range(n_victims)]
    for v in victims:
        L.fund(v, rnd.randint(0, 3 * delta))            # clean balances
    relay = [f"r{i}" for i in range(relays)]
    spent_fee, injected = 0, 0
    L.fund("att", 0)
    while True:
        remaining = B - spent_fee - injected
        if remaining < c + 1:
            break
        dust = rnd.randint(1, max(1, min(remaining - c, 2 * delta)))
        tgt = rnd.choice(victims + relay)
        L.fund("att", dust, True); injected += dust
        L.transfer("att", tgt, dust); spent_fee += c
        if tgt in relay and rnd.random() < .8:           # relay forwards part of its holding
            amt = min(L.bal[tgt], rnd.randint(1, 2 * delta))
            if B - spent_fee - injected >= c:
                L.transfer(tgt, rnd.choice(victims), amt); spent_fee += c
    assert injected + spent_fee <= B
    return sum(1 for a in L.T if L.T[a] >= delta and L.T[a] > 0), L


def test_bound_with_fees_random_strategies():
    delta, c = 500, 7
    for pol in ("haircut", "fifo"):
        for seed in range(60):
            rnd = random.Random(seed)
            B = rnd.randint(2_000, 20_000)
            f, L = _attack(rnd, pol, B, c, delta)
            flagged = [a for a in L.T if L.T[a] >= delta]
            assert len(flagged) <= B // (delta + c), (pol, seed, len(flagged), B)
            assert L.total_taint() <= B


def test_tainted_value_only_bound_when_fees_paid_separately():
    """If fees are paid from clean funds outside B, the guaranteed bound is B/delta (not B/(delta+c))."""
    delta, B = 500, 10_000
    L = Ledger("fifo")
    for i in range(20):
        L.fund(f"v{i}", 0)
        L.fund("att", delta, True); L.transfer("att", f"v{i}", delta)   # 20 = B/delta victims, fees ignored
    assert sum(1 for a in L.T if L.T[a] >= delta) == B // delta


def test_equality_conditions():
    """Equality f = floor(B/(delta+c)) holds when enough victims cost exactly delta + c, i.e. V <= delta*(q-p)/p;
    it fails when victims are rich enough that the share condition (not the floor) binds."""
    delta, c, p, q = 100_000, 50, 1, 10
    B = 10_000_000
    poor = [delta * (q - p) // p for _ in range(1000)]       # V = 9*delta: d_share = delta exactly
    n, _ = greedy_leverage(poor, B, "bbe", cost_per_transfer=c, delta=delta, p=p, q=q)
    assert n == B // (delta + c)
    rich = [delta * (q - p) // p + 100_000 for _ in range(1000)]   # share condition binds: cost > delta + c
    n2, _ = greedy_leverage(rich, B, "bbe", cost_per_transfer=c, delta=delta, p=p, q=q)
    assert n2 < B // (delta + c)
    few = [0] * 5                                             # fewer eligible victims than the bound
    n3, _ = greedy_leverage(few, B, "bbe", cost_per_transfer=c, delta=delta, p=p, q=q)
    assert n3 == 5 < B // (delta + c)


def test_heterogeneous_fees_use_minimum_fee():
    delta, B = 1_000, 100_000
    fees = [5, 20, 50]
    rnd = random.Random(3)
    victims = [(0, rnd.choice(fees)) for _ in range(500)]
    costs = sorted(delta + c for _, c in victims)
    n, spent = 0, 0
    for k in costs:
        if spent + k > B: break
        spent += k; n += 1
    assert n <= B // (delta + min(fees))
