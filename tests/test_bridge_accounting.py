"""Cross-chain taint accounting and linker determinism (synthetic fixtures; verification only)."""
import random
import pandas as pd
from bbe.linking import candidates
from bbe.replay import seeded_replay


def _events(n_dep, n_wd, deps, wds):
    ev = [(deps[i]["t"], 0, i) for i in range(n_dep)] + [(wds[i]["t"], 1, i) for i in range(n_wd)]
    return sorted(ev, key=lambda e: (e[0], e[1]))


def _scenario(seed, n=60):
    rnd = random.Random(seed)
    deps = [dict(t=rnd.randint(0, 500), amt=rnd.choice([100, 100, 100, 250, 1000]) * 1000) for _ in range(n)]
    wds = []
    for i, d in enumerate(deps):     # withdrawals of similar amount shortly after (so candidate sets overlap)
        wds.append(dict(t=d["t"] + rnd.randint(0, 120), amt=int(d["amt"] * rnd.choice([1.0, 0.995, 0.99]))))
    return deps, wds


def test_accounting_identity_and_no_duplication():
    for seed in range(25):
        deps, wds = _scenario(seed)
        n = len(deps)
        dep_df = pd.DataFrame(dict(t_dep=[d["t"] for d in deps], amt_in_u=[d["amt"] for d in deps], token="U", dst_chain="e"))
        wd_df = pd.DataFrame(dict(t_wd=[w["t"] for w in wds], amt_out_u=[w["amt"] for w in wds], token="U", dst_chain="e"))
        cands = candidates(dep_df, wd_df, 120, 0.02)
        assert any(len(v) > 1 for v in cands.values())       # overlapping candidate sets occur
        src = [f"s{i % 7}" for i in range(n)]; dst = [f"d{i % 11}" for i in range(n)]
        ain = [d["amt"] for d in deps]; aout = [w["amt"] for w in wds]
        ev = _events(n, n, deps, wds)
        seeds = {"s0", "s1", "s2"}
        for pi in (0.0, 0.34, 0.5, 1.0):
            arr, acc, L = seeded_replay(ev, src, dst, ain, aout, seeds, cands, pi)   # asserts the identity inside
            assert acc["delivered"] <= acc["locked_taint"]
            # no duplication: taint on the ledger plus taint in transit never exceeds what was seeded
            assert L.total_taint() + (acc["locked_taint"] - acc["delivered"]) == acc["seeded"]
        arr, acc, L = seeded_replay(ev, src, dst, ain, aout, seeds)                    # oracle link i -> i
        assert acc["delivered"] + acc["capped"] + acc["leftover"] == acc["locked_taint"]


def test_overlap_cap_is_reported_not_silently_lost():
    # one withdrawal (j=0) is a candidate for two deposits: allocations add up and the excess over y_0 is 'capped'
    dep = pd.DataFrame(dict(t_dep=[0, 1], amt_in_u=[1000, 1000], token="U", dst_chain="e"))
    wd = pd.DataFrame(dict(t_wd=[5, 100], amt_out_u=[1000, 10], token="U", dst_chain="e"))
    cands = candidates(dep, wd, 10, 0.0)
    assert list(cands[0]) == [0] and list(cands[1]) == [0]
    ev = [(0, 0, 0), (1, 0, 1), (5, 1, 0), (100, 1, 1)]
    src, dst = ["s", "s"], ["d0", "d1"]
    arr, acc, L = seeded_replay(ev, src, dst, [1000, 1000], [1000, 10], {"s"}, cands, 0.0)
    assert acc["delivered"] == 1000 and acc["capped"] == 1000      # 2000 allocated to a 1000-unit withdrawal
    assert acc["locked_taint"] == 2000 and acc["leftover"] == 0


def test_linker_is_deterministic_under_input_order():
    deps, wds = _scenario(3)
    dep_df = pd.DataFrame(dict(t_dep=[d["t"] for d in deps], amt_in_u=[d["amt"] for d in deps], token="U", dst_chain="e"))
    wd_df = pd.DataFrame(dict(t_wd=[w["t"] for w in wds], amt_out_u=[w["amt"] for w in wds], token="U", dst_chain="e"))
    a = candidates(dep_df, wd_df, 120, 0.02)
    shuf = wd_df.sample(frac=1.0, random_state=1)           # same rows, different input order, same labels
    b = candidates(dep_df, shuf, 120, 0.02)
    assert {k: sorted(v.tolist()) for k, v in a.items()} == {k: sorted(v.tolist()) for k, v in b.items()}
