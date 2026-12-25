"""Dust-attack economics: closed-form minimal dust and greedy leverage."""
from .units import ceil_div


def min_dust(policy_rule, B, delta=0, p=1, q=10, unit=1):
    """Smallest dust d (micro-USD) that flags a victim with clean balance B.
    Rules: 'poison' -> unit; 'share' -> ceil(pB/(q-p)); 'bbe' -> max(delta, share, unit)."""
    share = max(unit, ceil_div(p * B, q - p))
    if policy_rule == "poison":
        return unit
    if policy_rule == "share":
        return share
    if policy_rule == "bbe":
        return max(delta, share, unit)
    raise ValueError(policy_rule)


def greedy_leverage(balances, budget, rule, cost_per_transfer=0, **kw):
    """Number of victims an attacker with `budget` can flag, cheapest first."""
    costs = sorted(min_dust(rule, b, **kw) + cost_per_transfer for b in balances)
    n, spent = 0, 0
    for c in costs:
        if spent + c > budget:
            break
        spent += c
        n += 1
    return n, spent


def min_dust_prop(prop, rule, B, delta=0, p=1, q=10, unit=1):
    """Smallest single dust (micro-USD) that flags a CLEAN victim with balance B, when taint moves
    by propagation rule `prop`. Under haircut and FIFO the victim receives exactly d tainted units
    (Equation 3 of the paper). Under poison propagation the whole balance becomes tainted, so the
    tainted share is 100% and only the floor can bind: T = B + d >= delta."""
    if prop in ("haircut", "fifo"):
        return min_dust(rule, B, delta=delta, p=p, q=q, unit=unit)
    if prop == "poison":
        if rule in ("poison", "share"):
            return unit
        if rule == "bbe":
            return max(unit, delta - B)
        raise ValueError(rule)
    raise ValueError(prop)
