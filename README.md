# Budget-Bounded Exposure (BBE): reproducible simulation

Code, configuration and result files for the paper **"Budget-Bounded Exposure (BBE): Protecting Innocent Users from Dusting in Cross-Chain Anti-Money Laundering (AML)"** (MDPI *Information*, Special Issue "Blockchain Security and Smart Contract").
Paper: under revision at MDPI *Information* (link to be added on publication). Code archive DOI: to be added after the Zenodo release.

> A detailed, plain-language explanation of every script, formula and algorithm, and of where each output appears in the paper, is in **[`scripts_paper.md`](https://github.com/MenakaGodakanda/bbe_sim/blob/main/scripts_paper.md)**.

---

## 1. What this repository does

Anti-money-laundering (AML) screening follows tainted value (money that can be traced back to an illicit source) from account to account, and flags accounts that look too exposed. Because anyone can send money to any address, an attacker can send small amounts of tainted value to innocent users ("dusting") and make them look exposed. Cross-chain bridges make this harder to defend against, because the link between a deposit on one chain and a withdrawal on another has to be inferred.

**BBE** (Budget-Bounded Exposure) is a flagging policy. An account is flagged only if **all three** conditions hold:

```
T > 0     and     T >= delta     and     T >= theta * B
```

where `T` is the tainted part of the account's balance, `B` is the balance, `delta` is an absolute floor (in US dollars) and `theta` is a share threshold (for example 10%). Taint is moved by a rule that conserves value (FIFO or haircut), so no transfer creates new taint.

**Theorem 1.** An attacker whose total outlay, including transfer fees, is `B_attack` can flag at most `B_attack / (delta + c)` accounts, whatever the victims' balances. Here `c` is the fee per transfer.

The code evaluates the policy on **250,527 real Wormhole bridge transfers** and reproduces every number, table and figure in the paper's Results section.

---

## 2. What is real and what is synthetic

| Item | Source | Used for |
|---|---|---|
| Cross-chain transfers | Real: Zenodo record 15354599, Wormhole file (`wormhole_data.parquet`) | All reported results |
| Sanctioned addresses | Real: US Treasury OFAC list, via the 0xB10C mirror | Overlap check only (no overlap with the ledger was found) |
| E4 "seed" addresses | Hypothetical: senders chosen at random from the real flows and *assumed* illicit | E4, S4 and R1 only. Labelled hypothetical everywhere |
| Dust injection | In-memory counterfactual during a replay | E3, E5 and the sensitivity analyses. No dataset is ever changed |
| Fee table for R3 | Assumed, illustrative (inside `scripts/09_robustness.py`) | R3 only. **Replace it with measured fees before relying on R3** |
| Synthetic fixtures | `tests/` only | Code-correctness tests only. Never written to `data/`, never used for results |

---

## 3. Requirements

- Linux (tested on Ubuntu 22.04 or later)
- Python 3.10 or later with `pip` and `venv`; `wget`, `curl` and `md5sum`
- About 5 GB of free disk space (the raw Wormhole file dominates) and 8 GB of RAM or more
- Internet access for the download step only. After that everything runs offline
- Python packages (`requirements.txt`): numpy, pandas, pyarrow, pyyaml, matplotlib, pytest, requests

---

## 4. Repository layout

```
bbe_sim/
├── README.md                   this file
├── docs/SCRIPTS_AND_PAPER.md   scripts, formulas, algorithms and outputs explained, with paper cross-references
├── requirements.txt            Python dependencies
├── config.yaml                 every parameter and the column mapping (single source of truth)
├── bbe/                        library code
│   ├── units.py                exact integer micro-USD arithmetic
│   ├── engine.py               Ledger class: poison, haircut and FIFO propagation; flag rules (Algorithm 1)
│   ├── attack.py               minimal dust and greedy attacker (Equations 3 and 4, Algorithm 3)
│   ├── linking.py              candidate withdrawals for a bridge deposit (Equation 6, Algorithm 2)
│   ├── replay.py               seeded replay with cross-chain taint accounting (Algorithm 4, Equation 7)
│   ├── adapters.py             maps the raw parquet schema to the standard ledger, with filter reports
│   └── stats.py                bootstrap confidence intervals
├── scripts/                    numbered scripts (see section 6)
├── tests/                      synthetic tests, 85 cases (verification only)
├── data/raw/                   downloaded real data (not committed)
├── data/processed/             ledger.parquet (not committed)
└── outputs/                    all result files (CSV, JSON, TXT, PNG)
```

---

## 5. Quick start

```bash
git clone https://github.com/MenakaGodakanda/bbe_sim.git
cd bbe_sim
bash scripts/00_setup_env.sh            # environment
source .venv/bin/activate
bash scripts/04_run_verification.sh     # all tests (85 cases) must pass before you continue
bash scripts/01_download_data.sh        # real data, md5-checked
python3 scripts/02_verify_and_inspect.py
python3 scripts/03_build_ledger.py      # ledger + filtering reports
python3 scripts/05_run_experiments.py   # E1 to E6
python3 scripts/08_sensitivity.py       # S1 to S6
python3 scripts/09_robustness.py        # R1 to R3
python3 scripts/11_pairing_check.py     # how clean the deposit-withdrawal pairs are; chain-pair tables
python3 scripts/06_make_figures.py      # Figures 6 to 9
python3 scripts/10_make_new_figures.py  # Figures 13 and 14
python3 scripts/12_make_paper_figures.py   # Figures 1 to 4, 10 and 11
python3 scripts/13_make_diagram_figures.py # Figures 5 and 15
python3 scripts/14_reviewer_analyses.py    # analyses added after peer review (Step 12)
bash scripts/07_collect_outputs.sh      # pack outputs/ into bbe_outputs.tar.gz
```

The fixed random seed (`seed: 20261030` in `config.yaml`) and the integer arithmetic make a re-run produce identical CSV files. Figure 12 (`fig_sens_cost.png`) is written by `08_sensitivity.py`.

---

## 6. Step-by-step guide

Each step lists what it does, the command, and what you should see.

### Step 1. Set up the environment

```bash
bash scripts/00_setup_env.sh
source .venv/bin/activate
```

Installs system packages, creates `.venv/`, installs `requirements.txt` and records versions. **Expected:** `Setup complete. Activate with: source .venv/bin/activate`, and `outputs/env_report.txt` with the Python version and `pip freeze`.

### Step 2. Run the verification tests

```bash
bash scripts/04_run_verification.sh
```

Runs all of `tests/` with pytest. The tests use small synthetic examples with known answers; they do not touch the real data and produce no result in the paper. **Expected:** `17 passed`, log in `outputs/verification_tests.txt`. **Do not continue if any test fails.**

| Test file | What it checks |
|---|---|
| `test_policies.py` | Haircut and FIFO conserve taint, poison creates taint, minimal dust flags in a replay and one unit less does not, flagged count never exceeds the bound |
| `test_reference.py` | The engine agrees exactly with two independent reference models (FIFO with one list element per unit; haircut with exact rational arithmetic); `lock` removes value without crediting anyone |
| `test_theorem.py` | Theorem 1 under random attack strategies with fees; the equality conditions; heterogeneous fees with the minimum fee |
| `test_attack.py` | The vectorised leverage equals the greedy reference; a zero balance costs one unit under the share rule |
| `test_linking.py` | Unique and ambiguous links are found |
| `test_bridge_accounting.py` | The accounting identity of Equation (7); overlapping candidate sets are capped and reported; the linker does not depend on input order |

### Step 3. Download the real data

```bash
bash scripts/01_download_data.sh
```

Downloads the Zenodo record 15354599 files into `data/raw/` and checks each against the published md5 sum, then downloads the OFAC list. Only the Wormhole file is used. **Expected:** one `OK` line per file (saved in `outputs/download_integrity.txt`). A `FAIL` line means the file is corrupt: delete it and run the step again. A failed OFAC download is not fatal.

### Step 4. Inspect the raw schema

```bash
python3 scripts/02_verify_and_inspect.py
```

Prints row counts, column types, sample rows and null rates (`outputs/schema_report.txt`). Use it to confirm that the columns named in `config.yaml` exist. If the dataset version changes, edit `config.yaml`, not the code.

### Step 5. Build the ledger

```bash
python3 scripts/03_build_ledger.py
```

Converts the Wormhole file into the standard ledger (`bbe/adapters.py`): maps columns, converts timestamps, normalises chain ids, converts USD to integer micro-USD, and keeps records with a dollar value at both ends, a completion time not before the creation time, and positive amounts. **Expected:** `wormhole: raw=699474 kept=250527 ...`; files `data/processed/ledger.parquet`, `outputs/ledger_build_report.txt` and the filtering reports `filter_steps_wormhole.csv`, `filter_retained_vs_excluded_wormhole.csv`, `filter_retention_by_dst_chain_wormhole.csv`.

### Step 6. Run the experiments (E1 to E6)

```bash
python3 scripts/05_run_experiments.py
```

| Experiment | Question | Output files |
|---|---|---|
| E1 | How ambiguous is bridge-link inference? | `E1_linking.csv`, `E1_pi_sweep.csv`, `E1_k_hist.csv` |
| E2 | How many accounts can an attacker flag with a given budget? | `E2_leverage.csv`, `E2b_bootstrap.csv` |
| E3 | Does a real ledger replay agree with the closed form? (3 propagation rules x 3 flag rules) | `E3_replay.csv` |
| E4 | How much assumed illicit tainted value stays visible after the bridge? | `E4_recall.csv`, `E4_conservation.csv` |
| E5 | What does one real account look like under each rule? | `E5_case_trace.csv` |
| E6 | Does the result depend on the destination chain? | `E6_by_dst_chain.csv`, `E6_chain_pairs.csv` |

All headline numbers are also written to `outputs/summary.json`. **Checks:** in `E3_replay.csv` every `closed_form_mismatch` must be `0`; in `E1_linking.csv` the mean `k` at a one-hour window and 2% tolerance is about 4.59; `E4_conservation.csv` is written only if the accounting identity (Equation 7) held, because the script asserts it.

### Step 7. Sensitivity analyses (S1 to S6)

```bash
python3 scripts/08_sensitivity.py
```

| Analysis | Varies | Output |
|---|---|---|
| S1 | transfer cost `c` (0.01, 0.05, 0.25, 1 USD); checks flagged <= `B/(delta+c)` | `S1_cost_sweep.csv` |
| S2 | hub-exclusion threshold (10, 50, 100, 500 receipts) | `S2_hub_threshold.csv` |
| S3 | random seed (5) and victim sample size (1,000, 5,000, 10,000) in the E3 replay | `S3_replay_stability.csv` |
| S4 | draw and volume range of the hypothetical E4 seeds | `S4_e4_stability.csv` |
| S5 | assumed opening balance of every victim (0, 100, 1,000 USD) | `S5_opening_balance.csv` |
| S6 | share threshold theta (1%, 5%, 10%, 20%) | `S6_theta.csv` |

Also writes `sensitivity_summary.json` and `fig_sens_cost.png` (Figure 12). **Checks:** `S1_bound_holds_all` is `true`; `S3_max_mismatch` and `S6_max_mismatch` are `0`.

### Step 8. Robustness analyses (R1 to R3)

```bash
python3 scripts/09_robustness.py
```

| Analysis | What it does | Output |
|---|---|---|
| R1 | Visibility over floor x share threshold x linker x matching window, floor-only and full rule | `R1_interaction_grid.csv`, `R1_conservation.csv` |
| R2 | Bootstrap that resamples *clusters* of victims funded by the same sender | `R2_clustered_bootstrap.csv` |
| R3 | Transfer cost that depends on the victim's chain; checks Theorem 1 with the smallest fee | `R3_heterogeneous_cost.csv` |

The per-chain fee table used by R3 is **illustrative**. Put your measured fees under `robustness: chain_fee_usd:` in `config.yaml`. The script stops with an error if Theorem 1 with the minimum fee is violated.

### Step 9. Pairing check and chain-pair tables

```bash
python3 scripts/11_pairing_check.py
```

Each Wormhole record carries `srcTxhash` (deposit) and `dstTxhash` (withdrawal), supplied by the bridge platform. The study uses the record as the reference pair and never infers it. This script reports how many records carry both hashes and how often each hash repeats, for all, retained and excluded records, and writes every chain pair. **Output:** `pairing_check.csv`, `E6_chain_pairs_all.csv`, `E6_chain_pairs_top_by_value.csv`.

### Step 10. Figures

```bash
python3 scripts/06_make_figures.py          # Figures 6, 7, 8, 9
python3 scripts/10_make_new_figures.py      # Figures 13, 14
python3 scripts/12_make_paper_figures.py    # Figures 1, 2, 3, 4, 10, 11
python3 scripts/13_make_diagram_figures.py  # Figures 5, 15
```

| Paper figure | File in `outputs/` | Script |
|---|---|---|
| 1 Overview | `fig_overview.png` | `12_make_paper_figures.py` |
| 2 Threat model | `fig_threat_model.png` | `12_make_paper_figures.py` |
| 3 Flag rules compared | `fig_flag_regions.png` | `12_make_paper_figures.py` |
| 4 Link ambiguity for one deposit | `fig_linking_ambiguity.png` | `12_make_paper_figures.py` |
| 5 Architecture | `fig_architecture.png` | `13_make_diagram_figures.py` |
| 6 Candidates against window | `fig_ambiguity.png` | `06_make_figures.py` |
| 7 Recall against `pi` | `fig_pi.png` | `06_make_figures.py` |
| 8 Leverage against floor | `fig_leverage.png` | `06_make_figures.py` |
| 9 Visibility at arrival | `fig_recall.png` | `06_make_figures.py` |
| 10 Per destination chain | `fig_per_chain.png` | `12_make_paper_figures.py` (reads `E6_by_dst_chain.csv`) |
| 11 Case-study account | `fig_case_study.png` | `12_make_paper_figures.py` |
| 12 Leverage against cost `c` | `fig_sens_cost.png` | `08_sensitivity.py` |
| 13 Fate of locked taint | `fig_taint_accounting.png` | `10_make_new_figures.py` |
| 14 Visibility grid (R1) | `fig_interaction_grid.png` | `10_make_new_figures.py` |
| 15 Tornado Cash record | `fig_tornado_cash.png` | `13_make_diagram_figures.py` |

Figures 1, 2, 4 and 5 are diagrams. Figure 3 is drawn from the closed-form formulas (Equations 2 to 4) plus the median balance of 29.50 USD typed into the script. Figure 11 is drawn from the real receipts of the case-study account, whose four amounts are typed into the script and match `E5_case_trace.csv`. `12_make_paper_figures.py` also writes `fig_validation.png`, which the paper does not use. Retype the case-study numbers if you rerun with another seed.

### Step 11. Collect the outputs

```bash
bash scripts/07_collect_outputs.sh
```

Packs `outputs/` into `bbe_outputs.tar.gz`.

---

### Step 12. Analyses added after peer review

```bash
python3 scripts/03_build_ledger.py        # re-run: the ledger now keeps the withdrawal-side token and non-EVM address case
python3 scripts/05_run_experiments.py     # re-run: adds pair precision to E1 and the allocation split to E4_conservation.csv
python3 scripts/14_reviewer_analyses.py
```

| Part | What it does | Output |
|---|---|---|
| A | E3 with the minimal dust recomputed for each propagation rule (poison propagation taints the whole balance); every minimum is tested together with one unit less | `E3_replay_v2.csv` |
| B | E3b: dust taint is carried through later bridge transfers by the dataset's own pairing | `E3b_replay_linked.csv` |
| C | E4b: share of allocated taint that a conserving linker gives to the reference withdrawal and to other candidates | `E4b_misattribution.csv` |
| D | E1b: ambiguity when each withdrawal's token is read from the withdrawal itself; adds precision over candidate pairs | `E1b_linking_dsttoken.csv` |
| E | Data hygiene: duplicate records and hash pairs, address case, token fields, effect of removing duplicates | `R4_data_hygiene.json` |
| F | Floor-only rule against BBE and the share rule, tainted value held by flagged accounts, opening balances | `E2c_floor_only.csv` |
| G | Seeded random sample of 100 retained pairs for manual checking on block explorers | `R4_onchain_sample.csv` |
| H | Sanctions lists used, with overlap per list | `R4_sanctions_lists.csv` |
| I | E2d: leverage on all records that carry a dollar value at both ends (selection check) | `E2d_selection.csv` |
| J | E4c: floor-only rule against BBE on the seeded arrivals (accounts flagged, tainted value held) | `E4c_floor_only_vs_bbe.csv` |

`outputs/R4_fill_in.md` lists the values quoted in the paper.

---

## 7. Configuration (`config.yaml`)

| Parameter | Value | Meaning |
|---|---|---|
| `seed` | `20261030` | Random seed for every sample and bootstrap |
| `theta` | `[1, 10]` | Share threshold `p/q` = 1/10 = 10% |
| `delta_usd` | `[1, 5, 10, 50, 100, 500, 1000]` | Floors for BBE |
| `budgets_usd` | `[100, 1000, 10000]` | Attacker budgets |
| `cost_per_transfer_usd` | `0.05` | Attacker fee `c` per transfer |
| `link_window_s` | `[600, 1800, 3600, 7200]` | Matching windows |
| `link_fee_tol` | `[0.005, 0.01, 0.02, 0.05]` | Fee tolerances |
| `link_sample` | `10000` | Deposits sampled for E1 |
| `hub_receipt_threshold` | `100` | A destination with more receipts is treated as a hub or relayer |
| `e4_seed_count`, `e4_seed_min_usd`, `e4_seed_max_usd` | `200`, `1000`, `1000000` | Hypothetical illicit senders for E4 |
| `linker_pi_variants` | `[0.0, 0.5]` | Confidence thresholds for the conserving linker |
| `victim_sample` | `5000` | Victims dusted in E3 |
| `bootstrap_n` | `2000` | Bootstrap resamples |
| `chain_qualified` | `true` | Accounts are (chain, address) pairs |
| `columns:` | see file | Mapping from the Zenodo columns to the ledger |
| `sensitivity:` | see file | Grids for S1 to S6 |
| `robustness:` (optional) | built-in defaults | Grids and the fee table for R1 to R3 |

Changing any value changes the results. Keep a copy of the configuration you used.

---

## 8. Output files

| File | Content |
|---|---|
| `env_report.txt`, `verification_tests.txt`, `download_integrity.txt`, `schema_report.txt`, `ledger_build_report.txt` | Environment, tests, integrity, raw schema and ledger build |
| `filter_steps_*.csv`, `filter_retained_vs_excluded_*.csv`, `filter_retention_by_dst_chain_*.csv` | Filtering of the raw records |
| `E1_*.csv` | Link ambiguity, recall against `pi`, histogram of `k` |
| `E2_leverage.csv`, `E2b_bootstrap.csv` | Attacker leverage with 95% bootstrap intervals |
| `E3_replay.csv` | Replay against the closed form, nine combinations |
| `E4_recall.csv`, `E4_conservation.csv` | Visibility at arrival; where locked taint goes |
| `E5_case_trace.csv` | Case-study trace |
| `E6_by_dst_chain.csv`, `E6_chain_pairs.csv`, `E6_chain_pairs_all.csv`, `E6_chain_pairs_top_by_value.csv` | Per-chain and chain-pair tables |
| `pairing_check.csv` | Transaction-hash pairing statistics |
| `S1_*.csv` to `S6_*.csv`, `sensitivity_summary.json` | Sensitivity analyses |
| `E3_replay_v2.csv`, `E3b_replay_linked.csv`, `E4b_misattribution.csv`, `E1b_linking_dsttoken.csv`, `E2c_floor_only.csv`, `E2d_selection.csv`, `E4c_floor_only_vs_bbe.csv`, `R4_*` | Analyses added after peer review (Step 12) |
| `R1_*.csv`, `R2_*.csv`, `R3_*.csv` | Robustness analyses |
| `summary.json` | Headline numbers |
| `fig_*.png` | Figures |

The mapping from each file to the paper's tables, figures and sections is in [`scripts_paper.md`](https://github.com/MenakaGodakanda/bbe_sim/blob/main/scripts_paper.md).

---

## 9. Limitations (the same as in the paper)

- One bridge (Wormhole). The other Zenodo files lack completion times or dollar values.
- Opening balances are unobserved. A victim's balance is the sum of its bridge-observed receipts, so share-rule leverage is an upper bound.
- E4 uses assumed illicit senders on real flows, because no sanctioned address appears in the ledger.
- The reference deposit-withdrawal pairs are the bridge platform's own records and were not checked on the chains.
- The floor can be evaded by splitting value over many addresses. BBE bounds the dusting attacker, not the evading launderer.
- Accounts are (chain, address) pairs and are not clustered across chains.
- Dollar values are those supplied by the dataset and were not audited.
- The R3 fee table is an illustrative assumption.

---

## 10. Troubleshooting

| Problem | Fix |
|---|---|
| `FAIL` in `download_integrity.txt` | Delete that file from `data/raw/` and run step 3 again |
| `KeyError` or an unmapped column in step 5 | Compare `schema_report.txt` with the `columns:` section of `config.yaml` |
| `MemoryError` or the process is killed | Use a machine with more RAM, or lower `link_sample` and `victim_sample` (this changes the results) |
| A test fails | Do not continue; send `outputs/verification_tests.txt` and `outputs/env_report.txt` |
| `FileNotFoundError` for a CSV in a figure script | Run the experiment script that writes that file first (see the table in step 10) |
| `Theorem 1 with c_min violated` in R3 | Check the fee table; this message means the bound failed and should be reported |
| Results differ from the paper | Check that `config.yaml` and the seed are unchanged and that the md5 sums match |

---

## 11. Data licences, citation and contact

- Cross-chain data: Zenodo record 15354599 (Creative Commons Attribution). Cite the dataset paper: Yan et al., "An Empirical Study on Cross-chain Transactions: Costs, Inconsistencies, and Activities", ASIA CCS '25. [https://doi.org/10.1145/3708821.3733878]
- OFAC list: US Treasury Office of Foreign Assets Control, via https://github.com/0xB10C/ofac-sanctioned-digital-currency-addresses
- Code licence: MIT (see `LICENSE`).
