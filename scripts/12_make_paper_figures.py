#!/usr/bin/env python3
"""Figures 1, 2, 3, 4, 10 and 11 of the paper (Figures 1 to 4 redrawn with larger text after peer review) (the diagrams, the closed-form figure and the per-chain chart).

Usage:
    python3 scripts/12_make_paper_figures.py [--csv outputs/E6_by_dst_chain.csv --out outputs]

Needs: numpy, pandas, matplotlib   (pip install numpy pandas matplotlib)
The six diagram figures need no data. The per-chain figure needs the file
E6_by_dst_chain.csv written by the simulation; without --csv it is skipped.
Output: PNG files at 300 dpi in the --out directory (default ./figures).
"""
import argparse, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
import numpy as np
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch

ap = argparse.ArgumentParser()
ap.add_argument("--csv", default=os.path.join(ROOT, "outputs", "E6_by_dst_chain.csv"), help="path to E6_by_dst_chain.csv (per-chain figure only)")
ap.add_argument("--out", default=os.path.join(ROOT, "outputs"), help="output directory (default: outputs/)")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
OUT = os.path.join(args.out, "")

RED="#b03a2e"; BLUE="#1f618d"; GREY="#566573"; GREEN="#1e8449"; AMBER="#b9770e"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9.5})

def box(ax,x,y,w,h,fc,ec,lw=1.2,r=1.2,ls="-"):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",fc=fc,ec=ec,lw=lw,ls=ls))
def arrow(ax,a,b,color=GREY,ls="-",lw=1.1,ms=9):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=ms,color=color,lw=lw,ls=ls))

# ============ Figure 2: threat model (large text, few words) ============
fig,ax=plt.subplots(figsize=(6.4,4.6)); ax.set_xlim(0,100); ax.set_ylim(-2,58); ax.axis("off")
box(ax,0,26,25,30,"#fdedec",RED); ax.text(12.5,52,"Attacker",ha="center",weight="bold",color=RED,fontsize=11)
ax.text(12.5,45.5,"holds tainted\nvalue, budget B",ha="center",va="top",fontsize=9.5); ax.text(12.5,35,"pays a fee c\nper transfer",ha="center",va="top",fontsize=9.5)
box(ax,35,26,30,30,"#eaf2f8",BLUE); ax.text(50,52,"Innocent users",ha="center",weight="bold",color=BLUE,fontsize=10.5)
for i,l in enumerate(["user 1","user 2","user 3"]):
    y=44-i*6.5; ax.add_patch(Circle((43,y),1.9,fc="white",ec=BLUE,lw=1.3)); ax.text(46.5,y,l,va="center",fontsize=9.5)
arrow(ax,(25.3,41),(34.7,41),color=RED,lw=1.6,ms=12); ax.text(30,44,"dust d",color=RED,fontsize=9.5,style="italic",ha="center")
box(ax,75,26,25,30,"#eafaf1",GREEN); ax.text(87.5,52,"Defender",ha="center",weight="bold",color=GREEN,fontsize=11)
ax.text(87.5,45.5,"follows taint;\nflags an account\nwhen its rule fires",ha="center",va="top",fontsize=9.5)
arrow(ax,(65.3,38),(74.7,38),color=GREEN,ls="--",lw=1.4,ms=12)
ax.text(50,21.5,"Users cannot refuse incoming transfers",ha="center",fontsize=9.5,style="italic",color=BLUE)
ax.text(50,15.5,"Cost to the attacker of flagging one user",ha="center",fontsize=10.5,weight="bold",color=GREY)
for i,(t,a,col) in enumerate([("Poison rule","about one unit\n(the fee only)",RED),("Share rule","about V / 9 + fee\n(V = user's balance)",AMBER),("BBE","at least δ + fee,\nwhatever V is",GREEN)]):
    x0=i*34; box(ax,x0,0,32,12.5,"white",col,lw=1.6)
    ax.text(x0+16,9.3,t,ha="center",weight="bold",color=col,fontsize=10.5); ax.text(x0+16,4.2,a,ha="center",va="center",fontsize=9.5)
fig.savefig(OUT+"fig_threat_model.png",dpi=300,bbox_inches="tight",facecolor="white"); plt.close(fig)

# ============ Figure 3: flag rules compared (two stacked panels, large text) ============
th=0.1; delta=100; c=0.05
B=np.logspace(0,5,400)
fig,(a1,a2)=plt.subplots(2,1,figsize=(6.4,7.0))
share_line=th/(1-th)*B
a1.fill_between(B,np.maximum(share_line,delta),1e6,color=GREEN,alpha=0.25,lw=0)
a1.fill_between(B,share_line,np.maximum(share_line,delta),where=(share_line<delta),color=RED,alpha=0.25,lw=0)
a1.plot(B,share_line,color=AMBER,lw=1.8); a1.axhline(delta,color=GREEN,lw=1.8,ls="--")
a1.text(1.3,3.2e4,"flagged by the share rule and by BBE",color=GREEN,fontsize=9.5,weight="bold",va="center")
a1.text(1.3,1.6,"flagged by the share rule only",color=RED,fontsize=9.5,weight="bold",va="center",bbox=dict(fc="white",ec="none",pad=1.5,alpha=0.8))
a1.text(2.2e3,2.2,"share rule line\nT = θB / (1 − θ)",color=AMBER,fontsize=9.5,ha="left",va="center")
a1.text(1.3,135,"floor δ = 100 USD",color=GREEN,fontsize=9.5,va="bottom")
a1.set_xscale("log"); a1.set_yscale("log"); a1.set_xlim(1,1e5); a1.set_ylim(0.1,1e5)
a1.set_xlabel("victim's clean balance B (USD)"); a1.set_ylabel("tainted amount T (USD)")
a1.set_title("(a) Which victims are flagged",fontsize=10.5,loc="left")
poison=np.full_like(B,1e-6+c); share=share_line+c; bbe=np.maximum(delta,share_line)+c
a2.plot(B,poison,color=RED,lw=2); a2.plot(B,share,color=AMBER,lw=2); a2.plot(B,bbe,color=GREEN,lw=2.2)
a2.text(3e3,0.075,"poison",color=RED,fontsize=9.5,weight="bold"); a2.text(2e3,35,"share rule",color=AMBER,fontsize=9.5,weight="bold",rotation=0)
a2.text(1.3,320,"BBE (δ = 100 USD)",color=GREEN,fontsize=9.5,weight="bold")
a2.axvline(29.5,color=GREY,lw=1.1,ls=":"); a2.text(33,0.35,"median observed\nbalance 29.50 USD",fontsize=9.5,color=GREY,va="center")
a2.set_xscale("log"); a2.set_yscale("log"); a2.set_xlim(1,1e5); a2.set_ylim(1e-2,1e5)
a2.set_xlabel("victim's clean balance B (USD)"); a2.set_ylabel("attacker's cost for one victim (USD)")
a2.set_title("(b) What the attacker must pay (fee c = 0.05 USD)",fontsize=10.5,loc="left")
fig.tight_layout(h_pad=2.0); fig.savefig(OUT+"fig_flag_regions.png",dpi=300,facecolor="white"); plt.close(fig)

# ============ Figure C: case study ============
rec=[250.12,249.92,250.37,247.65]; cum=np.cumsum(rec); lab=["1st receipt\n17 Dec","2nd receipt\n+2.4 h","3rd receipt\n+2.9 h","4th receipt\n25 Dec (+8 d)"]
dust={"share":cum[0]/9,"bbe":100.0}
exp_share=[dust["share"]/(cum[i]+dust["share"])*100 for i in range(4)]
exp_bbe=[dust["bbe"]/(cum[i]+dust["bbe"])*100 for i in range(4)]
flag_share=[e>=10-1e-9 for e in exp_share]; flag_bbe=[(dust["bbe"]>=100) and e>=10 for e in exp_bbe]
fig,(a1,a2)=plt.subplots(1,2,figsize=(7.4,3.5),gridspec_kw={"width_ratios":[1,1.25]})
x=np.arange(4); a1.bar(x,rec,bottom=np.r_[0,cum[:-1]],color="#aed6f1",ec=BLUE,lw=0.8,width=0.72)
for i in range(4): a1.text(i,cum[i]-rec[i]/2,f"+{rec[i]:.2f}",ha="center",va="center",fontsize=6.4)
a1.set_xticks(x); a1.set_xticklabels(lab,fontsize=6.3); a1.set_ylabel("clean balance after receipt (USD)"); a1.set_title("(a) A real account, four receipts",fontsize=8.5)
a1.text(0.02,0.97,"Dust sent right after the 1st receipt:\npoison \\$0.000001 · share rule \\$27.79 · BBE \\$100",transform=a1.transAxes,fontsize=6.4,va="top",color=RED)
a1.set_ylim(0,1250)
a2.axhline(10,color=GREY,lw=1,ls="--"); a2.text(-0.45,12.5,"θ = 10%",fontsize=6.5,color=GREY,ha="left")
a2.plot(x,[100]*4,color=RED,lw=1.4,marker="o",label="poison (whole balance tainted)")
a2.plot(x,exp_share,color=AMBER,lw=1.4,marker="o",label="share rule, dust \\$27.79")
a2.plot(x,exp_bbe,color=GREEN,lw=1.6,marker="o",label="BBE, floor \\$100, dust \\$100")
for xs,ys,fl,col in [(x,[100]*4,[True]*4,RED),(x,exp_share,flag_share,AMBER),(x,exp_bbe,flag_bbe,GREEN)]:
    for xi,yi,f in zip(xs,ys,fl): a2.plot(xi,yi,"o",ms=6.5,mfc=(col if f else "white"),mec=col,zorder=5)
for xi,yi in zip(x,exp_share): a2.text(xi,yi-7.5,f"{yi:.1f}%",fontsize=8,color=AMBER,ha="center")
for xi,yi in zip(x,exp_bbe): a2.text(xi,yi+4.5,f"{yi:.1f}%",fontsize=8,color=GREEN,ha="center")
a2.set_xticks(x); a2.set_xticklabels(lab,fontsize=6.3); a2.set_xlim(-0.5,3.5); a2.set_ylim(-14,112); a2.set_ylabel("tainted share of balance (%)")
a2.set_title("(b) Exposure after the dust (filled = flagged)",fontsize=8.5); a2.legend(fontsize=8,loc="center right",bbox_to_anchor=(1.0,0.62),frameon=False)
fig.tight_layout(); fig.savefig(OUT+"fig_case_study.png",dpi=300,facecolor="white"); plt.close(fig)

# ============ Figure 1: overview of the method (large text, few words) ============
fig,ax=plt.subplots(figsize=(6.4,5.2)); ax.set_xlim(0,100); ax.set_ylim(0,80); ax.axis("off")
box(ax,0,66,100,14,"#fef9e7",AMBER)
ax.text(50,77,"Research question",ha="center",weight="bold",color="#7e5109",fontsize=11)
ax.text(50,71,"How many innocent accounts can an attacker with budget B get flagged,\nand how much genuine tainted value does the BBE floor let escape?",ha="center",va="center",fontsize=9.5)
box(ax,0,28,47,33,"#eaf2f8",BLUE); ax.text(23.5,57,"Analytical part",ha="center",weight="bold",color=BLUE,fontsize=11)
for i,t in enumerate(["taint rules and the BBE flag rule","Theorem 1: flags ≤ B / (δ + c)","link ambiguity k, threshold π"]):
    ax.text(3,49.5-i*8.5,"•  "+t,fontsize=9.5,va="center")
box(ax,53,28,47,33,"#eafaf1",GREEN); ax.text(76.5,57,"Empirical part",ha="center",weight="bold",color=GREEN,fontsize=11)
for i,t in enumerate(["250,527 Wormhole transfers","experiments E1 to E6","sensitivity: S1 to S6, R1 to R3"]):
    ax.text(56,49.5-i*8.5,"•  "+t,fontsize=9.5,va="center")
arrow(ax,(47.3,47),(52.7,47),ms=12); arrow(ax,(52.7,41),(47.3,41),ms=12)
arrow(ax,(23.5,65.7),(23.5,61.3),color=GREY,ms=11); arrow(ax,(76.5,65.7),(76.5,61.3),color=GREY,ms=11)
ax.text(50,23.5,"What answers the research question",ha="center",weight="bold",color=GREY,fontsize=10.5)
for i,(t,s_,col) in enumerate([("Protection","E2, E3: accounts\nflagged per budget",RED),("Price","E1, E4: link ambiguity,\nvalue below the floor",AMBER),("Relevance","case study and\ncourt case",BLUE)]):
    x0=i*34; box(ax,x0,0,32,19,"white",col,lw=1.6)
    ax.text(x0+16,14.5,t,ha="center",weight="bold",color=col,fontsize=10.5); ax.text(x0+16,7,s_,ha="center",va="center",fontsize=9.5)
fig.savefig(OUT+"fig_overview.png",dpi=300,bbox_inches="tight",facecolor="white"); plt.close(fig)

# ============ Figure 4: bridge-link ambiguity for one deposit (large text) ============
fig,ax=plt.subplots(figsize=(6.4,5.0)); ax.set_xlim(0,100); ax.set_ylim(0,78); ax.axis("off")
box(ax,0,48,28,28,"#fdedec",RED); ax.text(14,72,"Deposit",ha="center",weight="bold",color=RED,fontsize=11)
ax.text(14,65.5,"1,000 USD\ntainted",ha="center",va="top",fontsize=9.5)
box(ax,34,48,66,28,"#eaf2f8",BLUE); ax.text(67,72,"Candidate withdrawals (k = 20)",ha="center",weight="bold",color=BLUE,fontsize=11)
for i in range(20):
    r,cidx=divmod(i,10); cx=40+cidx*5.5; cy=64-r*8.0
    ax.add_patch(Circle((cx,cy),2.0,fc="white" if i else "#f5b7b1",ec=BLUE if i else RED,lw=1.3))
ax.text(67,50.3,"red circle = the true recipient",ha="center",fontsize=9.5,style="italic",color=BLUE)
arrow(ax,(28.3,62),(33.7,62),color=RED,lw=1.6,ms=12)
rows=[("Copying linker",RED,"20,000 USD of taint created;\n20 users flagged"),
      ("Conserving linker",AMBER,"50 USD each, below the floor\nδ = 100: none flagged"),
      ("With π = 0.5",GREEN,"1/k = 0.05 is below π:\nlink not followed, none flagged")]
for i,(t,col,b_) in enumerate(rows):
    y0=36-i*14
    box(ax,0,y0-5.5,100,11.5,"white",col,lw=1.6)
    ax.text(2.5,y0+0.3,t,weight="bold",color=col,fontsize=10,va="center")
    arrow(ax,(34,y0+0.3),(38,y0+0.3),color=col,ms=11); ax.text(40,y0+0.3,b_,fontsize=9.5,va="center")
fig.savefig(OUT+"fig_linking_ambiguity.png",dpi=300,bbox_inches="tight",facecolor="white"); plt.close(fig)


if not os.path.exists(args.csv):
    print("E6_by_dst_chain.csv not found: per-chain figure (Figure 10) skipped. Run scripts/05_run_experiments.py first.")
else:
    # ============ Per-chain chart ============
    d=pd.read_csv(args.csv)
    if "name" not in d.columns: d["name"]=np.nan
    d=d[d.n_transfers>=1000].copy(); d["name"]=d.name.fillna(d.dst_chain.astype(int).astype(str))
    d=d.iloc[::-1]; y=np.arange(len(d)); h=0.26
    fig,(a1,a2)=plt.subplots(1,2,figsize=(7.4,4.4),gridspec_kw={"width_ratios":[1.25,1]},sharey=True)
    a1.barh(y+h,d.poison,height=h,color=RED,label="poison"); a1.barh(y,d.share,height=h,color=AMBER,label="share rule"); a1.barh(y-h,d.bbe_floor100,height=h,color=GREEN,label="BBE (δ = 100)")
    a1.axvline(9,color=GREEN,ls=":",lw=1); a1.set_xscale("log"); a1.set_xlim(5,4e4)
    a1.set_yticks(y); a1.set_yticklabels([f"{n}\n(median ${m:,.0f})" for n,m in zip(d.name,d.median_balance_usd)],fontsize=8.5)
    a1.set_xlabel("accounts flagged (budget 1,000 USD)"); a1.set_title("(a) Leverage by destination chain",fontsize=10); h_,l_=a1.get_legend_handles_labels()
    cols=[RED if n=="Moonbeam" else BLUE for n in d.name]
    a2.barh(y,d.mean_k,height=0.55,color=cols); a2.set_xscale("log"); a2.set_xlim(0.3,900)
    for yi,k_,u in zip(y,d.mean_k,d.share_unique): a2.text(k_*1.12,yi,f"{k_:.2f}  ({u*100:.0f}% unique)",va="center",fontsize=8)
    a2.set_xlabel("mean candidates per deposit, k"); a2.set_title("(b) Link ambiguity by chain",fontsize=10); a2.axvline(1,color=GREY,ls=":",lw=1)
    fig.legend(h_,l_,loc="lower center",ncol=3,fontsize=9,frameon=False); fig.tight_layout(rect=(0,0.05,1,1)); fig.savefig(OUT+"fig_per_chain.png",dpi=300,facecolor="white"); plt.close(fig)
    print("done")

print("Figures written to", os.path.abspath(args.out))
