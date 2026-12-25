"""Independent verification of the engine (synthetic fixtures; never mixed with real-data results).

The reference models below share NO code with bbe.engine and use different representations:
  * FIFO: every unit of value is an explicit list element (True = tainted), moved one unit at a time;
  * haircut: exact rational arithmetic (fractions.Fraction) instead of integer floor division.
"""
import random
from fractions import Fraction
from math import floor
from bbe.engine import Ledger


def _fifo_ref_transfer(q, s, r, n):
    qs = q.setdefault(s, [])
    if len(qs) < n:                          # documented assumption: unknown opening balance is clean
        qs.extend([False] * (n - len(qs)))
    taken, q[s] = qs[:n], qs[n:]
    q.setdefault(r, []).extend(taken)
    return sum(taken)


def test_fifo_matches_unit_level_reference():
    for seed in range(40):
        rnd = random.Random(seed)
        addrs = list("abcde")
        L, ref = Ledger("fifo"), {}
        for a in addrs:
            amt, tn = rnd.randint(0, 60), rnd.random() < .5
            L.fund(a, amt, tn); ref.setdefault(a, []).extend([tn] * amt)
        for _ in range(300):
            s, r, x = rnd.choice(addrs), rnd.choice(addrs), rnd.randint(1, 40)
            if s == r:
                continue
            m1 = L.transfer(s, r, x)
            m2 = _fifo_ref_transfer(ref, s, r, x)
            assert m1 == m2, (seed, s, r, x)
        for a in addrs:
            assert L.T[a] == sum(ref.get(a, [])) and L.bal[a] == len(ref.get(a, [])), (seed, a)


def test_haircut_matches_exact_rational_reference():
    for seed in range(40):
        rnd = random.Random(100 + seed)
        addrs = list("abcd")
        L = Ledger("haircut"); bal = {a: 0 for a in addrs}; T = {a: 0 for a in addrs}
        for a in addrs:
            amt = rnd.randint(1, 500); tn = rnd.randint(0, amt)
            L.fund(a, amt - tn, False); L.fund(a, tn, True); bal[a] += amt; T[a] += tn
        for _ in range(300):
            s, r, x = rnd.choice(addrs), rnd.choice(addrs), rnd.randint(1, 200)
            if s == r:
                continue
            if bal[s] < x:                       # clean top-up, as documented
                bal[s] += x - bal[s]
            moved = floor(Fraction(x) * Fraction(T[s], bal[s]))
            bal[s] -= x; bal[r] += x; T[s] -= moved; T[r] += moved
            L.transfer(s, r, x)
            for a in addrs:
                assert L.T[a] == T[a] and L.bal[a] == bal[a], (seed, a)


def test_lock_removes_value_without_crediting():
    L = Ledger("fifo"); L.fund("s", 100, True); L.fund("s", 100, False)
    moved = L.lock("s", 150)                     # takes 100 tainted then 50 clean (FIFO)
    assert moved == 100 and L.bal["s"] == 50 and L.T["s"] == 0 and L.total_taint() == 0
    H = Ledger("haircut"); H.fund("s", 100, True); H.fund("s", 100, False)
    assert H.lock("s", 50) == 25 and H.T["s"] == 75 and H.total_taint() == 75
