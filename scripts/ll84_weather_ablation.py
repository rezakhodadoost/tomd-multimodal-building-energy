"""Exploratory validation-only feature experiment with observed station weather.
Never evaluates weather-augmented models on the previously reported holdout.
"""
import argparse,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.data.ll84 import FEATURES,TARGETS,load_snapshot,target_frame,split_properties
from src.models.ll84_candidates import build_models,pipeline
from src.evaluation.ll84_metrics import metrics
from scripts.ll84_weather_context import aggregate_daily

EXTRA=["mean_temp_c","hdd_c_days","cdd_c_days"]
SCENARIOS=("property_holdout","spatial_block_holdout")

def run(archive,weather,out,jobs):
    csv=out/"weather_augmented_validation.csv";svg=out/"weather_ablation.svg"
    if csv.exists() or svg.exists():raise ValueError("Choose a fresh output folder")
    original=pd.read_csv(out/"validation_metrics.csv")
    joined,annual,_=load_snapshot(archive)
    weather=aggregate_daily(weather).rename(columns={"month":"month_number"})
    base=joined.merge(weather[["month_number",*EXTRA]],on="month_number",validate="many_to_one")
    rows=[]
    for target in TARGETS:
        frame,_=target_frame(base,target)
        for scenario in SCENARIOS:
            split,_=split_properties(annual,scenario)
            tr=frame.loc[frame.property_id.isin(split["train"])]
            va=frame.loc[frame.property_id.isin(split["validation"])]
            # The identical splits and candidate hyperparameters as the baseline.
            for name,model in build_models(jobs).items():
                if name=="Median":continue
                start=time.monotonic()
                f=pipeline(model,EXTRA).fit(tr[FEATURES+EXTRA],tr.target_mwh)
                row=metrics(va,f.predict(va[FEATURES+EXTRA]))
                before=original.loc[(original.target==target)&(original.scenario==scenario)&(original.model==name),"macro_mae_mwh"]
                if len(before)!=1:raise ValueError("Matching baseline result missing")
                before=float(before.iloc[0]); after=row["macro_mae_mwh"]
                rows.append(dict(target=target,scenario=scenario,model=name,baseline_macro_mae_mwh=before,weather_macro_mae_mwh=after,
                                 change_mwh=after-before,change_percent=100*(after-before)/before,**row,fit_predict_seconds=time.monotonic()-start))
                print(target,scenario,name,round(before,3),round(after,3),flush=True)
    d=pd.DataFrame(rows);d.to_csv(csv,index=False,float_format="%.8g")
    plt.rcParams.update({"svg.fonttype":"none","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18})
    fig,axes=plt.subplots(2,2,figsize=(11,7),layout="constrained")
    for a,(t,s) in zip(axes.ravel(),[(t,s) for t in TARGETS for s in SCENARIOS]):
        v=d[(d.target==t)&(d.scenario==s)].sort_values("change_percent",ascending=False)
        a.barh(v.model,v.change_percent,color=["#187f78" if x<0 else "#bd5d43" for x in v.change_percent])
        a.axvline(0,color="#64748b");a.set_xlabel("Change in validation Macro-MAE (%)");a.set_title(t.replace("_"," ")+" | "+s.replace("_"," "))
    fig.suptitle("Exploratory added Central Park weather • validation only\nNegative change is improvement; same-year calendar confounding remains",fontweight="bold")
    fig.savefig(svg);plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path,default=ROOT/"data/nyc_ll84_2023/NYC_LL84_2023_pilot.zip");p.add_argument("--weather",type=Path,default=ROOT/"data/nyc_ll84_2023/weather/central_park_2023_daily.csv");p.add_argument("--output",type=Path,required=True);p.add_argument("--jobs",type=int,default=4);a=p.parse_args();run(a.archive,a.weather,a.output,a.jobs)
