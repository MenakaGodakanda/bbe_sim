"""Synthetic fixtures for VERIFICATION ONLY (never mixed with real-data results)."""
import random
from bbe.engine import Ledger
from bbe.attack import min_dust


def test_conservation_haircut_fifo():
    for pol in ("haircut", "fifo"):
        L = Ledger(pol)
        L.fund("a", 1000, True)
        random.seed(1)
        addrs = list("abcdef")
        for _ in range(500):
            L.transfer(random.choice(addrs), random.choice(addrs), random.randint(1, 300))
        assert L.total_taint() == 1000, pol
        assert all(0 <= L.T[a] <= L.bal[a] for a in addrs)


def test_poison_creates_taint():
    L = Ledger("poison")
    L.fund("bad", 10, True); L.fund("v", 10_000)
    L.transfer("bad", "v", 1)
    assert L.T["v"] == L.bal["v"] == 10_001  # violates conservation


def test_min_dust_matches_replay():
    B, p, q, delta = 9_000_000, 1, 10, 2_000_000
    for rule, kw in (("share", {}), ("bbe", {"delta": delta})):
        d = min_dust(rule, B, p=p, q=q, **kw)
        for dd, expect in ((d, True), (d - 1, False)):
            L = Ledger("haircut"); L.fund("v", B); L.fund("x", dd, True)
            L.transfer("x", "v", dd)
            assert L.flagged("v", rule, delta, p, q) == expect, (rule, dd)


def test_bbe_bound():
    delta = 500
    L = Ledger("fifo"); L.fund("s", 10_000, True)
    random.seed(2)
    addrs = [f"v{i}" for i in range(50)]
    for _ in range(2000):
        L.transfer(random.choice(addrs + ["s"]), random.choice(addrs), random.randint(1, 400))
    n = sum(1 for a in L.T if L.T[a] >= delta)
    assert n <= 10_000 // delta
