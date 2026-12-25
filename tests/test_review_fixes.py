"""Tests for the changes made after peer review (synthetic fixtures; verification only)."""
import pandas as pd
import pytest
from bbe.engine import Ledger
from bbe.attack import min_dust_prop, min_dust
from bbe.linking import candidates, link_stats
from bbe.replay import seeded_replay
from bbe.adapters import norm_address

P, Q, U, DELTA = 1, 10, 1, 100_000_000   # theta = 10%, floor 100 USD in micro-USD


def _flags(pol, rule, delta, bal, d):
    L = Ledger(pol); L.fund("V", bal)
    if d > 0:
        L.fund("ATT", d, True); L.transfer("ATT", "V", d)
    return L.flagged("V", rule, delta, P, Q)


@pytest.mark.parametrize("pol", ["poison", "haircut", "fifo"])
@pytest.mark.parametrize("rule", ["poison", "share", "bbe"])
@pytest.mark.parametrize("bal", [1, 5_000_000, 29_500_000, 99_999_999, 100_000_000, 450_000_000, 2_000_000_000])
def test_minimum_dust_flags_and_one_unit_less_does_not(pol, rule, bal):
    delta = DELTA if rule == "bbe" else 0
    d = min_dust_prop(pol, rule, bal, delta=delta, p=P, q=Q)
    assert _flags(pol, rule, delta, bal, d)                    # the minimum flags
    if d > 1:
        assert not _flags(pol, rule, delta, bal, d - 1)        # one unit less does not


def test_poison_propagation_needs_far_less_dust_than_conserving():
    # reviewer's example: 100 USD clean balance and a 100 USD floor, poison propagation: 1 micro-USD is enough
    assert min_dust_prop("poison", "bbe", 100_000_000, delta=DELTA, p=P, q=Q) == 1
    assert min_dust_prop("poison", "share", 100_000_000, p=P, q=Q) == 1
    assert min_dust_prop("fifo", "bbe", 100_000_000, delta=DELTA, p=P, q=Q) == DELTA
    # below the floor the poison rule still needs the balance to reach the floor
    assert min_dust_prop("poison", "bbe", 30_000_000, delta=DELTA, p=P, q=Q) == 70_000_000


def test_pair_precision_counts_all_candidate_pairs():
    dep = pd.DataFrame({"t_dep": [0, 10], "amt_in_u": [1000, 1000], "token": ["U"] * 2, "dst_chain": ["e"] * 2})
    wd = pd.DataFrame({"t_wd": [5, 15, 16], "amt_out_u": [990, 995, 996], "token": ["U"] * 3, "dst_chain": ["e"] * 3})
    c = candidates(dep, wd, 20, 0.02)                         # 3 and 2 candidates
    s = link_stats(c, {0: 0, 1: 1}, pi=0.0)
    assert s["precision"] == 1.0 and s["recall"] == 1.0       # both sets contain the reference
    assert s["pair_precision"] == pytest.approx(2 / 5)        # 2 reference pairs among 5 candidate pairs


def test_withdrawal_side_token_matching_does_not_use_the_pairing():
    dep = pd.DataFrame({"t_dep": [0], "amt_in_u": [1000], "token": ["srcUSDC"], "dst_token": ["dstUSDC"], "dst_chain": ["e"]})
    wd = pd.DataFrame({"t_wd": [5, 6], "amt_out_u": [995, 995], "token": ["srcUSDC", "srcUSDC"],
                       "dst_token": ["dstUSDC", "dstWETH"], "dst_chain": ["e", "e"]})
    assert len(candidates(dep, wd, 20, 0.02)[0]) == 2                                       # deposit-side token: both look alike
    c = candidates(dep, wd, 20, 0.02, dep_token="dst_token", wd_token="dst_token")
    assert list(c[0]) == [0]                                                                 # destination token separates them


def test_non_evm_addresses_keep_their_case():
    s = pd.Series(["0xAbCdEf0123456789aBcDeF0123456789AbCdEf01", "7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU", "0xABC"])
    n = norm_address(s)
    assert n[0] == s[0].lower()                                # EVM: case-insensitive hex, lower-cased
    assert n[1] == s[1] and n[2] == s[2]                       # base58 and malformed strings are untouched


def test_misattribution_counters_split_the_allocation():
    # two candidates for deposit 0: the reference (0) and another withdrawal (1); equal split
    dep = pd.DataFrame(dict(t_dep=[0, 100], amt_in_u=[1000, 1000], token="U", dst_chain="e"))
    wd = pd.DataFrame(dict(t_wd=[5, 6], amt_out_u=[1000, 1000], token="U", dst_chain="e"))
    cands = candidates(dep, wd, 10, 0.0)
    assert sorted(cands[0]) == [0, 1]
    ev = [(0, 0, 0), (5, 1, 0), (6, 1, 1), (100, 0, 1)]
    arr, acc, L = seeded_replay(ev, ["s", "s"], ["d0", "d1"], [1000, 1000], [1000, 1000], {"s"}, cands, 0.0)
    assert acc["alloc_ref"] == 500 and acc["alloc_other"] == 500
    assert acc["delivered"] + acc["capped"] + acc["remainder"] + acc["not_followed"] + acc["leftover"] == acc["locked_taint"]
