"""Cross-chain bridge-link inference: candidate matching, ambiguity, weights."""
import numpy as np
import pandas as pd


def candidates(dep: pd.DataFrame, wd: pd.DataFrame, window_s: int, fee_tol: float,
               dep_token: str = "token", wd_token: str = "token"):
    """Candidate withdrawals for each deposit row. `wd` is the FULL withdrawal pool
    (never a thinned sample, which would understate ambiguity). Index labels of `wd`
    are returned. Match: same token and destination chain, withdrawal within
    window_s after the deposit, amount in [(1-fee_tol)*in, in].
    dep_token / wd_token name the token columns. The default ("token" on both sides) uses the deposit-side
    token of each record, so a withdrawal's token comes from its own paired deposit. Passing
    dep_token="dst_token", wd_token="dst_token" matches the token that the deposit expects to receive
    against the token that each withdrawal actually delivers, which does not use the pairing."""
    groups = {}
    # Deterministic: stable sort by (time, index) so ties never depend on input order.
    # Candidate sets of different deposits may overlap; allocation is handled in bbe.replay.
    for key, g in wd.assign(_ix=wd.index).sort_values(["t_wd", "_ix"], kind="mergesort").groupby([wd_token, "dst_chain"]):
        groups[key] = (g["t_wd"].to_numpy(), g["amt_out_u"].to_numpy(), g.index.to_numpy())
    empty = np.array([], dtype=np.int64)
    out = {}
    for i, t, a, tok, dc in zip(dep.index, dep["t_dep"].to_numpy(), dep["amt_in_u"].to_numpy(),
                                dep[dep_token], dep["dst_chain"]):
        g = groups.get((tok, dc))
        if g is None:
            out[i] = empty
            continue
        tw, aw, ix = g
        lo = np.searchsorted(tw, t, "left")
        hi = np.searchsorted(tw, t + window_s, "right")
        a_ = aw[lo:hi]
        out[i] = ix[lo:hi][(a_ <= a) & (a_ >= a * (1.0 - fee_tol))]
    return out


def link_stats(cands: dict, truth: dict, pi: float = 0.0):
    """Recall/precision of uniform-weight linking at confidence threshold pi, plus k."""
    ks, hit, tot, emitted, correct, pairs = [], 0, 0, 0, 0, 0
    for d, cs in cands.items():
        k = len(cs)
        ks.append(k)
        pairs += k
        tot += 1
        if k and 1.0 / k >= pi:
            emitted += 1
            if truth.get(d) in set(cs):
                hit += 1
                correct += 1
    ks = np.array(ks)
    return {"n": tot, "mean_k": float(ks.mean()) if tot else 0.0,
            "p_k1": float((ks == 1).mean()) if tot else 0.0,
            "recall": hit / tot if tot else 0.0,
            "precision": correct / emitted if emitted else 0.0,        # share of non-empty sets that contain the reference
            # share of all candidate pairs (deposit, candidate) whose candidate is the reference withdrawal
            "pair_precision": (sum(1 for d, cs in cands.items() if truth.get(d) in set(cs)) / pairs) if pairs else 0.0}
