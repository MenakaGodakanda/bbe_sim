import pandas as pd
from bbe.linking import candidates, link_stats


def test_unique_and_ambiguous():
    dep = pd.DataFrame({"t_dep": [0, 10], "amt_in_u": [1000, 1000], "token": ["U"] * 2, "dst_chain": ["e"] * 2})
    wd = pd.DataFrame({"t_wd": [5, 15, 16], "amt_out_u": [990, 995, 996], "token": ["U"] * 3, "dst_chain": ["e"] * 3})
    c = candidates(dep, wd, 20, 0.02)
    assert len(c[0]) == 3 and len(c[1]) == 2
    s = link_stats(c, {0: 0, 1: 1}, pi=0.5)
    assert s["n"] == 2 and s["recall"] == 0.5
