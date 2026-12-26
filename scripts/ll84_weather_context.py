"""Descriptive Central Park heating/cooling degree-day context for LL84 2023.
No thermal image, building-local weather, HVAC load, or causal savings claim.
"""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.data.ll84 import load_snapshot,target_frame,TARGETS

NOAA_SHA256="0f113bbc803d563a71c1d323693f2215b62e5e26a3a8ab90faca28c3d7336a3a"
BASE_C=(65-32)*5/9

def aggregate_daily(path):
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=NOAA_SHA256:raise ValueError("Unexpected NOAA snapshot")
    w=pd.read_csv(path,dtype={"STATION":str,"TMAX_ATTRIBUTES":str,"TMIN_ATTRIBUTES":str})
    w["date"]=pd.to_datetime(w.DATE,errors="raise")
    if len(w)!=365 or w.date.duplicated().any() or set(w.date)!=set(pd.date_range("2023-01-01","2023-12-31")) or not w.STATION.eq("USW00094728").all():raise ValueError("Unexpected station or date coverage")
    for col in ("TMAX","TMIN"):
        # GHCN daily attributes are measurement, quality, source; reject nonempty quality flags.
        q=w[col+"_ATTRIBUTES"].fillna("").str.split(",").str[1]
        if q.fillna("?").ne("").any():raise ValueError("Quality-flagged or missing temperature record")
        w[col]=pd.to_numeric(w[col],errors="coerce")
    if not (w.TMAX.notna()&w.TMIN.notna()&w.TMAX.ge(w.TMIN)).all():raise ValueError("Invalid daily temperature")
    w["mean_c"]=(w.TMAX+w.TMIN)/2
    w["hdd_c"]=np.maximum(BASE_C-w.mean_c,0)
    w["cdd_c"]=np.maximum(w.mean_c-BASE_C,0)
    w["month"]=w.date.dt.month
    return w.groupby("month",as_index=False).agg(days=("date","size"),mean_temp_c=("mean_c","mean"),hdd_c_days=("hdd_c","sum"),cdd_c_days=("cdd_c","sum"))

def run(archive,weather,out):
    if not out.is_dir():raise ValueError("Run the tabular pilot first")
    paths=[out/x for x in ["noaa_monthly_weather.csv","weather_energy_context.csv","weather_context.json","weather_energy_context.svg"]]
    if any(p.exists() for p in paths):raise ValueError("Weather output already exists")
    w=aggregate_daily(weather)
    joined,_,_=load_snapshot(archive)
    rows=[];stats={}
    for target in TARGETS:
        frame,_=target_frame(joined,target)
        # Fixed cohort of complete 12-month reporters avoids changing population by month.
        f=frame.groupby("property_id").filter(lambda d:d.month_number.nunique()==12).copy()
        f["kwh_m2"]=1000*f.target_mwh/f.area_m2
        monthly=f.groupby("month_number",as_index=False).agg(median_kwh_m2=("kwh_m2","median"),observed_median_mwh=("target_mwh","median"),properties=("property_id","nunique")).rename(columns={"month_number":"month"})
        d=monthly.merge(w,on="month",validate="one_to_one");d["target"]=target
        driver="hdd_c_days" if target=="gas" else "cdd_c_days"
        stats[target]={"complete_properties":int(f.property_id.nunique()),"months":12,"driver":driver,
                       "pearson_across_12_months":float(d[driver].corr(d.median_kwh_m2)),
                       "spearman_across_12_months":float(d[driver].corr(d.median_kwh_m2,method="spearman"))}
        rows.append(d)
    d=pd.concat(rows,ignore_index=True);w.to_csv(paths[0],index=False,float_format="%.8g");d.to_csv(paths[1],index=False,float_format="%.8g")
    paths[2].write_text(json.dumps({"station":"NOAA GHCND USW00094728 Central Park","daily_sha256":NOAA_SHA256,
      "source":"https://www.ncei.noaa.gov/cdo-web/datasets/GHCND/stations/GHCND%3AUSW00094728/detail",
      "base_c":BASE_C,"daily_mean":"(TMAX+TMIN)/2, not NOAA official daily mean",
      "stats":stats,"interpretation":"Descriptive association across one calendar year and one shared station; not measured heating/cooling, not building-local microclimate, no causal or forecasting inference. Weather is not used in the model selection fit."},indent=2)+"\n")
    plt.rcParams.update({"svg.fonttype":"none","axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18})
    fig,axes=plt.subplots(1,2,figsize=(11,4.6),layout="constrained")
    for ax,target,x,title in zip(axes,TARGETS,("hdd_c_days","cdd_c_days"),("Gas and heating degree days","Grid electricity and cooling degree days")):
        v=d[d.target==target]
        ax.scatter(v[x],v.median_kwh_m2,s=55,c="#176d92" if target=="gas" else "#dc7633")
        for _,r in v.iterrows():ax.annotate(str(int(r.month)),(r[x],r.median_kwh_m2),xytext=(4,4),textcoords="offset points",fontsize=8)
        ax.set_title(title);ax.set_xlabel("Degree days (°C·days, base 18.33°C)");ax.set_ylabel("Median observed kWh/m² per month")
    fig.suptitle("2023 Central Park weather and complete-property energy cohorts\nMonthly association only; labels 1–12 are calendar months",fontweight="bold")
    fig.savefig(paths[3]);plt.close(fig);print(stats)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path,default=ROOT/"data/nyc_ll84_2023/NYC_LL84_2023_pilot.zip");p.add_argument("--weather",type=Path,default=ROOT/"data/nyc_ll84_2023/weather/central_park_2023_daily.csv");p.add_argument("--output",type=Path,required=True);a=p.parse_args();run(a.archive,a.weather,a.output)
