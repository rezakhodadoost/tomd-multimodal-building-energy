"""Render exploratory paired uncertainty and floor-area sensitivity figures."""
from pathlib import Path
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

GROUPS = [
    ("gas", "property_holdout", "Gas | property"),
    ("gas", "spatial_block_holdout", "Gas | spatial blocks"),
    ("grid_electricity", "property_holdout", "Electricity | property"),
    ("grid_electricity", "spatial_block_holdout", "Electricity | spatial blocks"),
]


def render(source, output):
    paired = pd.read_csv(source/"paired_validation_intervals.csv")
    area = pd.read_csv(source/"area_sensitivity.csv")
    if len(paired) != 24 or len(area) != 28:
        raise ValueError("Incomplete robustness tables")
    output.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.family":"DejaVu Sans", "axes.spines.top":False,
                         "axes.spines.right":False, "font.size":10,
                         "svg.hashsalt":"ll84-paired-v1"})
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), layout="constrained")
    for ax, (t,s,title) in zip(axes.flat, GROUPS):
        d = paired[(paired.target==t)&(paired.scenario==s)].sort_values("delta_macro_mae_mwh", ascending=False)
        ax.axvline(0,color="#53646e",ls="--",lw=1)
        for i,row in enumerate(d.itertuples()):
            c = "#187f78" if row.bootstrap_lo > 0 else "#bd7857"
            ax.plot([row.bootstrap_lo,row.bootstrap_hi],[i,i],color=c,lw=2)
            ax.scatter(row.delta_macro_mae_mwh,i,color=c,s=32,zorder=3)
        ax.set_yticks(np.arange(len(d)),d.comparator)
        ax.set_title(f"{title} | reference: {d.archived_winner.iloc[0]}",loc="left",fontweight="bold")
        ax.set_xlabel("Comparator − reference Macro-MAE (MWh/month)")
        ax.grid(axis="x",alpha=.18)
    fig.suptitle("Paired validation error differences • 2,000 group bootstrap draws\n"
                 "Exploratory post-selection 95% intervals; not adjusted for multiple comparisons",
                 fontsize=14,fontweight="bold")
    for ext in ("png","svg"):
        fig.savefig(output/f"paired_validation_intervals.{ext}",dpi=300,facecolor="white",metadata={"Date":None} if ext=="svg" else None)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(11,6),layout="constrained")
    d=area[(area.target=="grid_electricity")&(area.scenario=="spatial_block_holdout")].sort_values("baseline_matched_macro_mae_kwh_m2")
    y=np.arange(len(d))
    ax.barh(y-.19,d.baseline_all_macro_mae_kwh_m2,height=.36,color="#b86d54",label="Original validation")
    ax.barh(y+.19,d.baseline_matched_macro_mae_kwh_m2,height=.36,color="#187f78",label="Exclude implausible area <1 m²")
    ax.set_yticks(y,d.model)
    ax.set_xscale("log")
    ax.set_xlabel("Equal-property area-normalized MAE (kWh/m²/month, logarithmic scale)")
    ax.set_title("Electricity | spatial validation: sensitivity to reported floor area\n"
                 "One property with approximately 0.093 m² reported area; same fitted models",
                 loc="left",fontweight="bold")
    ax.grid(axis="x",alpha=.2,which="both")
    ax.legend(loc="lower right")
    for ext in ("png","svg"):
        fig.savefig(output/f"area_sensitivity.{ext}",dpi=300,facecolor="white",metadata={"Date":None} if ext=="svg" else None)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    render(a.source,a.output)
