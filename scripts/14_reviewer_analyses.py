"""Additional analyses requested in peer review (real ledger; attacker injection is in memory only).

Run after scripts 01, 03 and 05 (03 must be re-run after this version because the ledger now keeps the
withdrawal-side token and the case of non-EVM addresses).

  A  E3 corrected for the propagation rule: the minimal dust is recomputed per propagation rule
     (poison propagation taints the whole balance), and each minimum is tested together with one unit less.
  B  E3b: dust taint is carried through later bridge transfers by the dataset's own pairing, so the
     replay no longer credits every withdrawal as clean.
  C  E4b: how much of the allocated taint a conserving linker gives to the reference withdrawal and to
     other candidates (value-weighted misattribution).
  D  E1b: link ambiguity when the token of a withdrawal is read from the withdrawal itself
     (destination-side token) and not from its paired deposit; adds precision over candidate pairs.
  E  Data hygiene: duplicates, address case, token fields, effect of removing duplicate hash pairs.
  F  E2c: floor-only rule against BBE and the share rule, with the tainted value held by flagged accounts,
     and the opening-balance cases.
  G  A seeded random sample of 100 retained pairs for manual checking on chain explorers.
  H  Sanctions lists used, with overlap per list and per chain.
  I  E2d: leverage on a population built from ALL records that carry a dollar value at both ends
     (selection check), against the retained population.
  J  E4c: floor-only rule against BBE on the arrivals of the seeded replay (accounts flagged and tainted
     value held by them).

Outputs (outputs/): E3_replay_v2.csv, E3b_replay_linked.csv, E4b_misattribution.csv,
E1b_linking_dsttoken.csv, E2d_selection.csv, E4c_floor_only_vs_bbe.csv, R4_data_hygiene.json, E2c_floor_only.csv, R4_onchain_sample.csv,
R4_sanctions_lists.csv, R4_fill_in.md (the values that the manuscript marks with a diamond).
"""
import os, sys, re, glob, json, hashlib, yaml
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from bbe.units import to_u
from bbe.engine import Ledger
from bbe.attack import min_dust, min_dust_prop
from bbe.linking import candidates, link_stats
from bbe.replay import seeded_replay
from bbe.adapters import norm_address

root = os.path.join(os.path.dirname(__file__), "..")
cfg = yaml.safe_load(open(os.path.join(root, "config.yaml")))
out = os.path.join(root, cfg["out_dir"]); rng = np.random.default_rng(cfg["seed"])
led = pd.read_parquet(os.path.join(root, cfg["processed_dir"], "ledger.parquet"))
if "dst_token" not in led.columns:
    raise SystemExit("ledger.parquet has no dst_token: re-run scripts/03_build_ledger.py with the current config.yaml")
for c in ("amt_in_u", "amt_out_u"):
    led[c] = led[c].astype("int64")
led = led.reset_index(drop=True)
norm = lambda c: (lambda c: c[:-2] if c.endswith(".0") else c)(str(c))
led["src_chain"] = led.src_chain.map(norm); led["dst_chain"] = led.dst_chain.map(norm)
led["src_key"] = led.src_chain + ":" + led.src_addr; led["dst_key"] = led.dst_chain + ":" + led.dst_addr
p, q = cfg["theta"]; c_tx = to_u(cfg["cost_per_transfer_usd"]); DELTA = to_u(100)
fill = []   # (marker, text) pairs written to R4_fill_in.md

# ---- same populations, event list and victim draw as scripts/05 ----------------------------------
rec_cnt = led.groupby("dst_key").size()
hubs = set(rec_cnt[rec_cnt > cfg["hub_receipt_threshold"]].index)
bal_all = led.groupby("dst_key")["amt_out_u"].sum()
nonhub = bal_all[~bal_all.index.isin(hubs)]
t_dep = led.t_dep.tolist(); t_wd = led.t_wd.tolist()
src = led.src_key.tolist(); dst = led.dst_key.tolist(); ain = led.amt_in_u.tolist(); aout = led.amt_out_u.tolist()
ev = [(t_dep[i], 0, i) for i in range(len(led))] + [(t_wd[i], 1, i) for i in range(len(led))]
ev.sort(key=lambda e: (e[0], e[1]))
first_recv = {}
for t, kind, i in ev:
    if kind == 1 and dst[i] not in first_recv:
        first_recv[dst[i]] = i
cand = [a for a in first_recv if a not in hubs]
vict = set(rng.choice(cand, size=min(cfg["victim_sample"], len(cand)), replace=False).tolist())

# ============================ A. E3 with propagation-aware minimal dust ===============================
def flagged_after(pol, rule, delta, bal, d):
    """Fresh ledger: clean victim with balance `bal`, one dust transfer of d tainted units."""
    L = Ledger(pol); L.fund("V", bal)
    if d > 0:
        L.fund("ATT", d, True); L.transfer("ATT", "V", d)
    return L.flagged("V", rule, delta, p, q)

rowsA = []
for pol in ("poison", "haircut", "fifo"):
    for rule in ("poison", "share", "bbe"):
        delta = DELTA if rule == "bbe" else 0
        L = Ledger(pol); done = {}; bal_at = {}; imm = 0; mism = 0
        for t, kind, i in ev:
            if kind == 0:
                L.transfer(src[i], "BRIDGE", ain[i])
            else:
                a = dst[i]; L.fund(a, aout[i])
                if a in vict and a not in done:
                    bal_at[a] = L.bal[a]
                    d = min_dust_prop(pol, rule, L.bal[a], delta=delta, p=p, q=q)
                    L.fund("ATT", d, True); L.transfer("ATT", a, d); done[a] = d
                    ok = L.flagged(a, rule, delta, p, q); imm += ok; mism += (not ok)
        end = sum(L.flagged(a, rule, delta, p, q) for a in done)
        # tightness: the minimum flags a fresh victim, one unit less does not
        fails_min = sum(not flagged_after(pol, rule, delta, bal_at[a], d) for a, d in done.items())
        less_flags = sum(d > 1 and flagged_after(pol, rule, delta, bal_at[a], d - 1) for a, d in done.items())
        v = np.array(list(done.values()), dtype=float) / 1e6
        rowsA.append(dict(policy=pol, rule=rule, delta_usd=delta / 1e6, injected=len(done), flagged_immediately=imm,
                          closed_form_mismatch=mism, minimum_fails_to_flag=fails_min, one_unit_less_still_flags=less_flags,
                          flagged_at_end=end, flagged_at_end_pct=100 * end / len(done),
                          mean_dust_usd=v.mean(), median_dust_usd=float(np.median(v)),
                          taint_conserved=(L.total_taint() == sum(done.values())) if pol != "poison" else None,
                          conserving_policy=(pol != "poison")))
dfA = pd.DataFrame(rowsA); dfA.to_csv(f"{out}/E3_replay_v2.csv", index=False)
for r in rowsA:
    k = f"E3v2|{r['policy']}|{r['rule']}"
    fill.append((k, f"median dust {r['median_dust_usd']:.6f} USD; mean {r['mean_dust_usd']:.2f} USD; still flagged at end {r['flagged_at_end_pct']:.1f}%; "
                    f"minimum fails {r['minimum_fails_to_flag']}; one unit less still flags {r['one_unit_less_still_flags']}"))

# ============================ B. E3b: dust taint carried through linked withdrawals ====================
rowsB = []
for pol in ("haircut", "fifo"):
    for rule in ("share", "bbe"):
        delta = DELTA if rule == "bbe" else 0
        L = Ledger(pol); done = {}; pend = {}; locked = 0; delivered = 0; pre_tainted = 0
        for t, kind, i in ev:
            if kind == 0:
                m = L.lock(src[i], ain[i])
                if m:
                    pend[i] = pend.get(i, 0) + m; locked += m
            else:
                a = dst[i]; x = aout[i]; tj = min(pend.pop(i, 0), x)
                L.fund(a, x - tj, False)
                if tj:
                    L.fund(a, tj, True); delivered += tj
                if a in vict and a not in done:
                    if L.T[a] > 0: pre_tainted += 1
                    d = min_dust(rule, L.bal[a], delta=delta, p=p, q=q)
                    L.fund("ATT", d, True); L.transfer("ATT", a, d); done[a] = d
        injected = sum(done.values())
        end_v = sum(L.flagged(a, rule, delta, p, q) for a in done)
        others = [a for a, tt in L.T.items() if tt > 0 and a not in vict and a != "ATT"]
        sec = sum(L.flagged(a, rule, delta, p, q) for a in others)
        pending_left = sum(pend.values())
        rowsB.append(dict(policy=pol, rule=rule, delta_usd=delta / 1e6, injected=len(done), flagged_at_end=end_v,
                          flagged_at_end_pct=100 * end_v / len(done), victims_already_tainted_at_first_receipt=pre_tainted,
                          dust_total_usd=injected / 1e6, taint_locked_in_deposits_usd=locked / 1e6, taint_delivered_usd=delivered / 1e6,
                          taint_pending_at_end_usd=pending_left / 1e6, other_accounts_holding_taint=len(others), other_accounts_flagged=sec,
                          taint_identity_holds=(L.total_taint() + pending_left == injected)))
        fill.append((f"E3b|{pol}|{rule}", f"victims flagged at end {rowsB[-1]['flagged_at_end_pct']:.1f}%; other accounts holding taint {len(others)}; "
                                           f"other accounts flagged {sec}; identity holds {rowsB[-1]['taint_identity_holds']}"))
pd.DataFrame(rowsB).to_csv(f"{out}/E3b_replay_linked.csv", index=False)

# ============================ C. E4b: misattribution under the conserving linker =======================
vol = led.groupby("src_key")["amt_in_u"].sum()
elig = vol[(vol >= to_u(cfg["e4_seed_min_usd"])) & (vol <= to_u(cfg["e4_seed_max_usd"]))].index.to_numpy()
rng_e4 = np.random.default_rng(cfg["seed"]); rng_e4.choice(cand, size=min(cfg["victim_sample"], len(cand)), replace=False)  # advance as in 05
seeds = set(rng_e4.choice(elig, size=min(cfg["e4_seed_count"], len(elig)), replace=False).tolist())
wd = led[["t_wd", "amt_out_u", "token", "dst_chain"]]
cands = candidates(led[["t_dep", "amt_in_u", "token", "dst_chain"]], wd, 3600, 0.02)
rowsC, rowsJ = [], []
for pi in [None] + list(cfg["linker_pi_variants"]):
    arr, acc, _ = seeded_replay(ev, src, dst, ain, aout, seeds, None if pi is None else cands, pi)
    vname = "oracle" if pi is None else f"linker_pi{pi}"
    for d in (DELTA, to_u(1000)):
        fo = [(a_, T, B) for a_, T, B in arr if T >= d]
        bb = [(a_, T, B) for a_, T, B in fo if T * q >= p * B]
        tot_arr = sum(a_ for a_, _, _ in arr)
        rowsJ.append(dict(variant=vname, delta_usd=d / 1e6, arrivals=len(arr),
                          floor_only_flagged=len(fo), bbe_flagged=len(bb),
                          floor_only_tainted_value_held_usd=sum(T for _, T, _ in fo) / 1e6,
                          bbe_tainted_value_held_usd=sum(T for _, T, _ in bb) / 1e6,
                          floor_only_share_of_arriving_value=(sum(a_ for a_, _, _ in fo) / tot_arr if tot_arr else None),
                          bbe_share_of_arriving_value=(sum(a_ for a_, _, _ in bb) / tot_arr if tot_arr else None)))
    if pi is None:
        continue
    fol = acc["alloc_ref"] + acc["alloc_other"]
    rowsC.append(dict(variant=f"linker_pi{pi}", locked_taint_usd=acc["locked_taint"] / 1e6, followed_usd=(fol + acc["remainder"]) / 1e6,
                      alloc_reference_usd=acc["alloc_ref"] / 1e6, alloc_other_usd=acc["alloc_other"] / 1e6,
                      share_to_other_candidates=(acc["alloc_other"] / fol if fol else None),
                      share_of_locked_to_other=(acc["alloc_other"] / acc["locked_taint"] if acc["locked_taint"] else None)))
    fill.append((f"E4b|pi{pi}", f"of the taint allocated by followed links, {100 * rowsC[-1]['share_to_other_candidates']:.1f}% goes to candidates other than the reference withdrawal "
                                f"({100 * rowsC[-1]['share_of_locked_to_other']:.1f}% of all locked taint)"))
pd.DataFrame(rowsC).to_csv(f"{out}/E4b_misattribution.csv", index=False)
dfJ = pd.DataFrame(rowsJ); dfJ.to_csv(f"{out}/E4c_floor_only_vs_bbe.csv", index=False)
for r in rowsJ:
    if r["delta_usd"] == 100:
        fill.append((f"E4c|{r['variant']}|delta100", f"arrivals {r['arrivals']}; floor-only flags {r['floor_only_flagged']} arrivals holding {r['floor_only_tainted_value_held_usd']:.0f} USD of taint "
                                                    f"({100 * r['floor_only_share_of_arriving_value']:.2f}% of arriving value); BBE flags {r['bbe_flagged']} arrivals holding "
                                                    f"{r['bbe_tainted_value_held_usd']:.0f} USD ({100 * r['bbe_share_of_arriving_value']:.2f}%)"))

# ============================ D. E1b: token read from the withdrawal itself ============================
s = led.sample(min(cfg["link_sample"], len(led)), random_state=cfg["seed"])
truth = {i: i for i in s.index}
rowsD = []
for mode, dt, wt in (("deposit_side_token", "token", "token"), ("withdrawal_side_token", "dst_token", "dst_token")):
    dep = s[["t_dep", "amt_in_u", "token", "dst_token", "dst_chain"]]
    wdm = led[["t_wd", "amt_out_u", "token", "dst_token", "dst_chain"]]
    for w in cfg["link_window_s"]:
        for f in cfg["link_fee_tol"]:
            st = link_stats(candidates(dep, wdm, w, f, dep_token=dt, wd_token=wt), truth, 0.0)
            st.update(token_mode=mode, window_s=w, fee_tol=f); rowsD.append(st)
dfD = pd.DataFrame(rowsD); dfD.to_csv(f"{out}/E1b_linking_dsttoken.csv", index=False)
for w in cfg["link_window_s"]:
    for mode in ("deposit_side_token", "withdrawal_side_token"):
        r = dfD[(dfD.token_mode == mode) & (dfD.window_s == w) & (dfD.fee_tol == 0.02)].iloc[0]
        fill.append((f"E1b|{mode}|{w}s", f"mean k {r.mean_k:.2f}; one candidate {100 * r.p_k1:.1f}%; reference among candidates {100 * r.recall:.1f}%; "
                                         f"sets containing reference {100 * r.precision:.1f}%; pair precision {100 * r.pair_precision:.1f}%"))

# ============================ E. data hygiene on the raw file ==========================================
raw_fp = os.path.join(root, cfg["raw_dir"], "wormhole_data.parquet")
hyg = {}
raw = pd.read_parquet(raw_fp) if os.path.exists(raw_fp) else None
if raw is not None:
    raw = raw.reset_index(drop=True)
    ret = raw[raw["_id"].astype(str).isin(set(led.pair_id))]
    hyg["raw_records"] = int(len(raw)); hyg["retained_records"] = int(len(ret))
    hyg["raw_unique_id"] = int(raw["_id"].nunique())
    cols = [c for c in raw.columns if c not in ("_id", "__index_level_0__")]
    hyg["raw_full_row_duplicates_excluding_id"] = int(raw.duplicated(subset=cols).sum())
    hyg["retained_full_row_duplicates_excluding_id"] = int(ret.duplicated(subset=cols).sum())
    hp = ret.dropna(subset=["srcTxhash", "dstTxhash"])
    hyg["retained_duplicate_hash_pairs"] = int(hp.duplicated(subset=["srcTxhash", "dstTxhash"]).sum())
    hyg["retained_duplicate_src_hash"] = int(hp.duplicated(subset=["srcTxhash"]).sum())
    hyg["retained_duplicate_dst_hash"] = int(hp.duplicated(subset=["dstTxhash"]).sum())
    evm = re.compile(r"^0x[0-9a-fA-F]{40}$")
    for col in ("fromAddress", "toAddress"):
        a = ret[col].astype(str); non = a[~a.str.match(evm)]
        hyg[f"{col}_evm_share"] = float(a.str.match(evm).mean())
        hyg[f"{col}_non_evm_records"] = int(len(non))
        hyg[f"{col}_non_evm_with_uppercase_in_raw"] = int(non.str.contains(r"[A-Z]").sum())
        hyg[f"{col}_distinct_as_supplied"] = int(a.nunique()); hyg[f"{col}_distinct_if_all_lowercased"] = int(a.str.lower().nunique())
    hyg["records_deposit_token_differs_from_withdrawal_token"] = float((ret["fromTokenAddress"] != ret["toTokenAddress"]).mean())
    hyg["records_without_withdrawal_token"] = int(ret["toTokenAddress"].isna().sum())
    hyg["distinct_deposit_tokens"] = int(ret["fromTokenAddress"].nunique()); hyg["distinct_withdrawal_tokens"] = int(ret["toTokenAddress"].nunique())
    # effect of removing records that repeat an earlier hash pair on the headline results
    dup_ids = set(hp[hp.duplicated(subset=["srcTxhash", "dstTxhash"], keep="first")]["_id"].astype(str))
    ld = led[~led.pair_id.isin(dup_ids)]
    rc = ld.groupby("dst_key").size(); hb = set(rc[rc > cfg["hub_receipt_threshold"]].index)
    b = ld.groupby("dst_key")["amt_out_u"].sum(); b = b[~b.index.isin(hb)].to_numpy().astype(np.int64)
    share_c = np.maximum(1, -(-(p * b) // (q - p)))
    lev = lambda cv, bud: int(np.searchsorted(np.cumsum(np.sort(cv)), bud, side="right"))
    for bud in (1000, 10000):
        hyg[f"dedup_nonhub_accounts"] = int(len(b)); hyg[f"dedup_share_rule_{bud}"] = lev(share_c + c_tx, to_u(bud))
        hyg[f"dedup_bbe100_{bud}"] = lev(np.maximum(DELTA, share_c) + c_tx, to_u(bud))
    hyg["dedup_removed_records"] = int(len(led) - len(ld))
    fill.append(("hygiene", json.dumps(hyg)))
    # G. sample for manual verification on explorers
    samp = ret.sample(min(100, len(ret)), random_state=cfg["seed"])[["_id", "fromChainRaw", "toChainRaw", "srcTxhash", "dstTxhash", "fromAddress", "toAddress",
                                                                    "srcUSD", "dstUSD", "createTime", "completeTime"]]
    samp.to_csv(f"{out}/R4_onchain_sample.csv", index=False)
json.dump(hyg, open(f"{out}/R4_data_hygiene.json", "w"), indent=2, default=str)

# ============================ F. E2c: floor-only rule, tainted value held, opening balances ============
rowsF = []
Bv = nonhub.to_numpy().astype(np.int64)
for opening in cfg["sensitivity"]["opening_balances_usd"]:
    B = Bv + to_u(opening)
    share_c = np.maximum(1, -(-(p * B) // (q - p)))
    costs = {"poison": (np.ones_like(B), np.ones_like(B)),
             "share": (share_c, share_c),
             "floor_only": (np.full_like(B, DELTA), np.full_like(B, DELTA)),
             "bbe": (np.maximum(DELTA, share_c), np.maximum(DELTA, share_c))}
    for bud in cfg["budgets_usd"]:
        for rule, (dust, _) in costs.items():
            cv = dust + c_tx; o = np.argsort(cv, kind="stable"); n = int(np.searchsorted(np.cumsum(cv[o]), to_u(bud), side="right"))
            rowsF.append(dict(opening_balance_usd=opening, budget_usd=bud, rule=rule, flagged=n,
                              tainted_value_held_usd=float(dust[o][:n].sum()) / 1e6,
                              bound_floor100=bud / (100 + cfg["cost_per_transfer_usd"])))
dfF = pd.DataFrame(rowsF); dfF.to_csv(f"{out}/E2c_floor_only.csv", index=False)


# ============================ I. E2d: leverage on all records with a dollar value =====================
rowsI = []
def leverage_rows(label, B_series):
    B = B_series.to_numpy().astype(np.int64)
    share_c = np.maximum(1, -(-(p * B) // (q - p)))
    cvs = {"poison": np.ones_like(B) + c_tx, "share": share_c + c_tx, "bbe_floor100": np.maximum(DELTA, share_c) + c_tx}
    row = dict(population=label, accounts=len(B), median_balance_usd=float(np.median(B)) / 1e6)
    for bud in (1000, 10000):
        for k, cv in cvs.items():
            row[f"{k}_{bud}"] = int(np.searchsorted(np.cumsum(np.sort(cv)), to_u(bud), side="right"))
    rowsI.append(row)
leverage_rows("retained_nonhub", nonhub)
if raw is not None:
    allv = raw[raw.srcUSD.notna() & raw.dstUSD.notna() & (raw.srcUSD > 0) & (raw.dstUSD > 0)].copy()
    allv["key"] = allv.toChainRaw.astype(str) + ":" + norm_address(allv.toAddress)
    allv["u"] = (allv.dstUSD * 1e6).round().astype("int64")
    rc_all = allv.groupby("key").size(); hubs_all = set(rc_all[rc_all > cfg["hub_receipt_threshold"]].index)
    b_all = allv.groupby("key")["u"].sum(); b_all = b_all[~b_all.index.isin(hubs_all)]
    leverage_rows("all_records_with_dollar_values_nonhub", b_all)
    fill.append(("E2d", json.dumps(rowsI)))
pd.DataFrame(rowsI).to_csv(f"{out}/E2d_selection.csv", index=False)

# ============================ H. sanctions lists ======================================================
rowsH = []
for fp in sorted(glob.glob(os.path.join(root, cfg["raw_dir"], "sanctioned_addresses_*.txt"))):
    adr = set()
    for l in open(fp):
        l = l.strip()
        if l: adr.add(l.lower() if re.match(r"^0x[0-9a-fA-F]{40}$", l) else l)
    names = os.path.basename(fp)[len("sanctioned_addresses_"):-4]
    rowsH.append(dict(list=names, n_addresses=len(adr), md5=hashlib.md5(open(fp, "rb").read()).hexdigest(),
                      overlap_senders=len(set(led.src_addr) & adr), overlap_receivers=len(set(led.dst_addr) & adr),
                      file_date=pd.Timestamp(os.path.getmtime(fp), unit="s").strftime("%Y-%m-%d")))
dfH = pd.DataFrame(rowsH); dfH.to_csv(f"{out}/R4_sanctions_lists.csv", index=False)
if len(dfH):
    fill.append(("sanctions", f"{len(dfH)} lists, {int(dfH.n_addresses.sum())} addresses in total; overlap senders {int(dfH.overlap_senders.sum())}, receivers {int(dfH.overlap_receivers.sum())}"))

with open(f"{out}/R4_fill_in.md", "w") as f:
    f.write("# Values for the diamond markers of the revised manuscript\n\n")
    for k, v in fill:
        f.write(f"- **{k}**: {v}\n")
print(open(f"{out}/R4_fill_in.md").read())
