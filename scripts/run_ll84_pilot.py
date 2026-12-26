"""Reproducible, real-data LL84 tabular pilot; separate from TOM.D."""
import argparse, importlib.metadata, json, os, sys, time
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR","/tmp/ll84-mpl" if os.name!="nt" else str(Path.home()/".matplotlib"))
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.inspection import permutation_importance
from src.data.ll84 import FEATURES,SHA256,TARGETS,load_snapshot,target_frame,split_properties
from src.models.ll84_candidates import build_models,pipeline,seasonal_intensity
from src.evaluation.ll84_metrics import metrics,predict_nonnegative,bootstrap_macro

SCENARIOS=("property_holdout","spatial_block_holdout")
CANDIDATES=("Seasonal intensity","Median","Linear regression","Random forest","XGBoost","LightGBM","CatBoost")

def json_write(path,obj):
    path.write_text(json.dumps(obj,indent=2,default=str)+"\n",encoding="utf-8")

def plot_outputs(out,val,test,monthly,observed,importance,spatial):
    plt.rcParams.update({"figure.facecolor":"white","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18,"svg.fonttype":"none","font.size":10})
    fig,ax=plt.subplots(2,2,figsize=(12,8),layout="constrained")
    for a,(target,scenario) in zip(ax.ravel(),[(t,s) for t in TARGETS for s in SCENARIOS]):
        d=val[(val.target==target)&(val.scenario==scenario)].sort_values("macro_mae_mwh",ascending=False)
        if d.empty: a.set_visible(False);continue
        colors=["#25806c" if x==d.iloc[-1].model else "#90a8bd" for x in d.model]
        a.barh(d.model,d.macro_mae_mwh,color=colors)
        for j,v in enumerate(d.macro_mae_mwh):a.text(v,j,f" {v:.2f}",va="center",fontsize=9)
        a.set_xlim(0,d.macro_mae_mwh.max()*1.25)
        a.set_title(target.replace("_"," ").title()+" | "+scenario.replace("_"," "))
        a.set_xlabel("Validation Macro-MAE (MWh/month; lower is better)")
    fig.suptitle("NYC LL84 2023 • same-year tabular baselines",fontsize=15,fontweight="bold")
    fig.savefig(out/"validation_comparison.svg");plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(12,4),layout="constrained")
    for a,target in zip(axes,TARGETS):
        d=observed[observed.target==target]
        a.plot(d.month,d.median_mwh,"o-",color="#187f78",label="Median observed")
        a.fill_between(d.month,d.p25_mwh,d.p75_mwh,alpha=.16,color="#187f78",label="25–75th percentile")
        a.set_xticks(range(1,13));a.set_title(target.replace("_"," ").title());a.set_xlabel("2023 month");a.set_ylabel("Reported MWh / property");a.legend()
    fig.suptitle("Observed 2023 seasonal consumption (not HVAC end-use)",fontweight="bold")
    fig.savefig(out/"observed_seasonality.svg");plt.close(fig)

    fig,axes=plt.subplots(2,2,figsize=(12,7),layout="constrained")
    for a,(target,scenario) in zip(axes.ravel(),[(t,s) for t in TARGETS for s in SCENARIOS]):
        d=monthly[(monthly.target==target)&(monthly.scenario==scenario)]
        if d.empty:a.set_visible(False);continue
        a.plot(d.month,d.observed_mean,"o-",label="Actual mean",color="#166534")
        a.plot(d.month,d.predicted_mean,"s--",label="Predicted mean",color="#2563eb")
        a.set_xticks(range(1,13));a.set_title(target.replace("_"," ")+" | "+scenario.replace("_"," "))
        a.set_xlabel("2023 month (held-out properties)");a.set_ylabel("MWh/month");a.legend(fontsize=8)
    fig.suptitle("Independent holdout: selected models",fontweight="bold")
    fig.savefig(out/"holdout_monthly.svg");plt.close(fig)

    fig,axes=plt.subplots(2,2,figsize=(12,8),layout="constrained")
    for a,(target,scenario) in zip(axes.ravel(),[(t,s) for t in TARGETS for s in SCENARIOS]):
        d=importance[(importance.target==target)&(importance.scenario==scenario)].sort_values("increase_mae_mwh")
        if d.empty:a.set_visible(False);continue
        a.barh(d.feature,d.increase_mae_mwh,xerr=d.std_mwh,color="#429c8c")
        a.axvline(0,color="#64748b");a.set_xlabel("Increase in validation MAE (MWh)")
        a.set_title(target.replace("_"," ")+" | "+scenario.replace("_"," "))
    fig.suptitle("Selected-model permutation importance (exploratory, not causal)",fontweight="bold")
    fig.savefig(out/"validation_feature_importance.svg");plt.close(fig)

    d=spatial[(spatial.target=="gas")&(spatial.scenario=="spatial_block_holdout")]
    if not d.empty:
        fig,a=plt.subplots(figsize=(7,6),layout="constrained")
        cells=d.block.str.split(":",expand=True).astype(int)
        points=a.scatter(cells[0],cells[1],c=d.macro_mae_mwh,s=np.sqrt(d.properties)*15+15,cmap="magma_r",edgecolors="#374151",linewidth=.4)
        fig.colorbar(points,ax=a,label="Macro-MAE (MWh/month)")
        a.set_aspect("equal");a.set_xlabel("Approx. 2 km east grid index");a.set_ylabel("Approx. 2 km north grid index")
        a.set_title("Gas spatial holdout errors\nOnly held-out cells with ≥10 properties")
        fig.savefig(out/"gas_spatial_holdout_grid.svg");plt.close(fig)

def run(archive,out,jobs):
    if out.exists():raise ValueError("Output directory already exists; choose a fresh run")
    joined,annual,audit=load_snapshot(archive)
    print("Eligible properties",audit["eligible_properties"],"joined months",audit["joined_property_months"],flush=True)
    splitmap={s:split_properties(annual,s) for s in SCENARIOS}
    models=[];selected=[];months=[];types=[];importance=[];spatial=[];observed=[];seasonal=[];split_audit={}
    reg=build_models(jobs)
    # Windows commonly installs the standard distribution rather than xgboost-cpu.
    xgb_distribution="xgboost-cpu" if any(d.metadata.get("Name")=="xgboost-cpu" for d in importlib.metadata.distributions()) else "xgboost"
    for target in TARGETS:
        frame,qa=target_frame(joined,target);audit[target]=qa
        print(target,qa,flush=True)
        for month,d in frame.groupby("month_number"):
            vv=d.target_mwh;observed.append(dict(target=target,month=month,properties=d.property_id.nunique(),median_mwh=vv.median(),p25_mwh=vv.quantile(.25),p75_mwh=vv.quantile(.75),mean_mwh=vv.mean(),total_mwh=vv.sum()))
        complete=frame.groupby("property_id").filter(lambda d:d.month_number.nunique()==12)
        # Within complete 2023 reporters only: a seasonal proxy, not heating demand.
        piv=complete.pivot(index="property_id",columns="month_number",values="target_mwh")
        winter=piv[[1,2,12]].mean(axis=1);summer=piv[[6,7,8]].mean(axis=1);excess=winter-summer
        seasonal.append(dict(target=target,complete_properties=len(piv),median_winter_monthly_mwh=winter.median(),median_summer_monthly_mwh=summer.median(),median_winter_minus_summer_mwh=excess.median(),fraction_winter_gt_summer=(excess>0).mean()))
        for scenario in SCENARIOS:
            assignments,group=splitmap[scenario]
            tr,va,te=[frame.loc[frame.property_id.isin(assignments[k])].copy() for k in ("train","validation","test")]
            key=target+" / "+scenario
            split_audit[key]={k:{"rows":len(df),"properties":df.property_id.nunique(),"split_groups":df[group].nunique()} for k,df in (("train",tr),("validation",va),("test",te))}
            if min(len(x) for x in (tr,va,te))<100:raise ValueError("Split too small")
            print("Experiment",key,split_audit[key],flush=True)
            rows=[];best=None;best_score=float("inf")
            for name in CANDIDATES:
                started=time.monotonic()
                if name=="Seasonal intensity":
                    fitted=None;pv=seasonal_intensity(tr,va)
                else:
                    # Fresh model for each experiment.
                    fitted=pipeline(build_models(jobs)[name]).fit(tr[FEATURES],tr.target_mwh)
                    pv=fitted.predict(va[FEATURES])
                result=metrics(va,pv)
                row={"target":target,"scenario":scenario,"model":name,**result,"fit_predict_seconds":time.monotonic()-started}
                rows.append(row);print(name,"val Macro-MAE",round(result["macro_mae_mwh"],3),flush=True)
                if result["macro_mae_mwh"]<best_score:
                    best_score=result["macro_mae_mwh"];best=(name,fitted)
            models.extend(rows)
            winner,fitted=best
            # Do not choose or tune from test. Test only the locked validation winner.
            pt=predict_nonnegative(seasonal_intensity(tr,te) if fitted is None else fitted.predict(te[FEATURES]))
            ci=bootstrap_macro(te,pt,group)
            selected.append({"target":target,"scenario":scenario,"selected_model":winner,"selection_validation_macro_mae_mwh":best_score,**metrics(te,pt),"macro_mae_bootstrap_lo":ci[0],"macro_mae_bootstrap_hi":ci[1],"train_rows":len(tr),"validation_rows":len(va),"test_rows":len(te),"test_properties":te.property_id.nunique(),"bootstrap_group":group})
            ev=te[["property_id","month_number","borough","block"]].copy();ev["actual"]=te.target_mwh;ev["prediction"]=pt;ev["error"]=abs(ev.actual-ev.prediction)
            for m,d in ev.groupby("month_number"):
                months.append(dict(target=target,scenario=scenario,month=m,rows=len(d),observed_mean=d.actual.mean(),predicted_mean=d.prediction.mean(),mae_mwh=d.error.mean(),bias_mwh=(d.prediction-d.actual).mean()))
            for b,d in ev.groupby("borough"):
                types.append(dict(target=target,scenario=scenario,borough=b,properties=d.property_id.nunique(),macro_mae_mwh=d.groupby("property_id").error.mean().mean()))
            for b,d in ev.groupby("block"):
                n=d.property_id.nunique()
                if n>=10:spatial.append(dict(target=target,scenario=scenario,block=b,properties=n,macro_mae_mwh=d.groupby("property_id").error.mean().mean()))
            if fitted is not None:
                subset=va.sample(min(8000,len(va)),random_state=42)
                perm=permutation_importance(fitted,subset[FEATURES],subset.target_mwh,scoring="neg_mean_absolute_error",n_repeats=3,random_state=42,n_jobs=1)
                for feature,mu,sd in zip(FEATURES,perm.importances_mean,perm.importances_std):importance.append(dict(target=target,scenario=scenario,model=winner,feature=feature,increase_mae_mwh=mu,std_mwh=sd))
            print("Locked holdout",winner,selected[-1]["macro_mae_mwh"],flush=True)
    out.mkdir(parents=True)
    val,test,monthly,borough,obs,imp,spa,season=[pd.DataFrame(x) for x in (models,selected,months,types,observed,importance,spatial,seasonal)]
    for name,df in (("validation_metrics",val),("independent_test_metrics",test),("holdout_monthly",monthly),("holdout_borough",borough),("observed_monthly",obs),("validation_permutation_importance",imp),("holdout_spatial_blocks",spa),("seasonal_proxy",season)):
        df.to_csv(out/(name+".csv"),index=False,float_format="%.8g")
    json_write(out/"data_audit.json",audit);json_write(out/"split_audit.json",split_audit)
    json_write(out/"run_metadata.json",{"source":"NYC Open Data LL84 2023 tabular alternative; NOT TOM.D", "snapshot_sha256":SHA256,
               "targets":"reported monthly natural gas and grid electricity MWh; not measured heating/cooling loads",
               "inputs":FEATURES,"source_urls":["https://data.cityofnewyork.us/d/fvp3-gcb2","https://data.cityofnewyork.us/d/5zyy-y8am"],
               "model_parameters":{n:m.get_params() for n,m in reg.items()},"seed":42,"jobs":jobs,
               "split":"70/15/15 group fractions; held-out groups selected on metadata, before fitting. Spatial blocks approximate 2 km, no buffer; no unseen-year data.",
               "selection":"lowest validation equal-property Macro-MAE; selected candidate tested once",
               "software":{p:importlib.metadata.version(p) for p in ["numpy","pandas","scikit-learn",xgb_distribution,"lightgbm","catboost","matplotlib"]}})
    plot_outputs(out,val,test,monthly,obs,imp,spa)
    print("Saved",out,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path,default=ROOT/"data/nyc_ll84_2023/NYC_LL84_2023_pilot.zip");p.add_argument("--output",type=Path,required=True);p.add_argument("--jobs",type=int,default=4);a=p.parse_args()
    run(a.archive,a.output,a.jobs)
