"""Reproduce the NYC LL84 2023 exploratory charts from the verified snapshot."""
from pathlib import Path
import argparse,sys,json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.data.ll84 import load_snapshot,target_frame,TARGETS,split_properties
from scripts.ll84_weather_context import aggregate_daily
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True,help='A new output directory; existing results are preserved')
    a=p.parse_args();out=a.output.resolve()
    if out.exists():
        p.error('Output directory already exists; choose a fresh directory')
    figures=out/'figures'; tables=out/'tables'
    figures.mkdir(parents=True,exist_ok=True);tables.mkdir(exist_ok=True)
    j,b,qa=load_snapshot(ROOT/'data/nyc_ll84_2023/NYC_LL84_2023_pilot.zip')
    frames={k:target_frame(j,k)[0] for k in TARGETS}
    audit={k:target_frame(j,k)[1] for k in TARGETS}
    weather=aggregate_daily(ROOT/'data/nyc_ll84_2023/weather/central_park_2023_daily.csv')
    res=ROOT/'reports/ll84_pilot/v1'
    old=json.loads((res/'data_audit.json').read_text())
    if len(j)!=old['joined_property_months'] or len(b)!=old['eligible_properties']:
        raise ValueError('Cohort counts do not match archived pilot audit')
    for k,f in frames.items():
        if len(f)!=old[k]['included_rows']:
            raise ValueError(f'Target cohort count mismatch: {k}')
    plt.rcParams.update({'figure.facecolor':'white','axes.facecolor':'white','font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.15,'axes.axisbelow':True,'axes.titlesize':12,'axes.labelcolor':'#32465b','text.color':'#17334a','xtick.color':'#32465b','ytick.color':'#32465b','svg.fonttype':'none'})
    gas='#db7a35';elec='#16859b';navy='#244b68';green='#37876b';pink='#c4676c'
    def save(fig,name,subtitle=None):
        if subtitle:fig.text(.5,.015,subtitle,ha='center',fontsize=8,color='#546579')
        fig.tight_layout(rect=(0,.045,1,.95));fig.savefig(figures/(name+'.png'),dpi=200,bbox_inches='tight',facecolor='white');fig.savefig(figures/(name+'.svg'),bbox_inches='tight');plt.close(fig)

    # quality counts per stage, not sums of independently overlapping target cohorts
    fig,ax=plt.subplots(1,2,figsize=(11,4.7))
    fig.suptitle('01  |  Data quality and cohort construction',fontsize=16,fontweight='bold')
    for aa,vals,labels in [(ax[0],[qa['annual_input_rows'],qa['annual_unique_unambiguous'],qa['eligible_properties']],['Raw property metadata','Unique, unambiguous records','Eligible standalone buildings']),(ax[1],[qa['monthly_input_rows'],qa['joined_property_months'],len(frames['gas']),len(frames['grid_electricity'])],['Raw monthly input','Joined eligible records','Valid gas records','Valid grid electricity records'])]:
        pos=np.arange(len(vals));aa.barh(pos,vals,color=[navy,green,gas,elec][:len(vals)]);aa.set_yticks(pos,labels);aa.invert_yaxis();aa.set_xlim(0,max(vals)*1.25)
        for i,v in enumerate(vals):aa.text(v+max(vals)*.02,i,f'{v:,}',va='center',fontsize=9)
        aa.set_xlabel('Record count')
    save(fig,'01_data_quality','NYC LL84 2023 • Gas and electricity subsets overlap; counts are not additive.')
    # Distribution of positive values with zeros explicitly
    fig,axs=plt.subplots(1,2,figsize=(11,4.6))
    fig.suptitle('02  |  Distribution of reported monthly energy',fontsize=16,fontweight='bold')
    for ax,(k,f),c in zip(axs,frames.items(),[gas,elec]):
        vals=f.target_mwh;positive=np.log10(vals[vals>0]);p25,med,p75=vals.quantile([.25,.5,.75])
        ax.hist(positive,bins=55,color=c,alpha=.87); ax.set_title(k.replace('_',' ').title());ax.set_xlabel('Positive monthly MWh (log10 scale)');ax.set_ylabel('Property-months');ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{10**x:g}'))
        ax.text(.02,.98,f'n = {len(vals):,}\nZeros retained: {(vals==0).sum():,}\nMedian (all): {med:.1f} MWh',transform=ax.transAxes,ha='left',va='top',bbox=dict(facecolor='white',edgecolor='#d9e3eb',alpha=.95),fontsize=9)
    save(fig,'02_energy_distribution','Zeros excluded only from the logarithmic histogram; included during model training. No outlier clipping.')
    # fixed monthly cohort intensity and IQR
    items=[];fig,axs=plt.subplots(1,2,figsize=(11,4.6))
    fig.suptitle('03  |  Observed energy intensity by month',fontsize=16,fontweight='bold')
    for ax,(k,f),c in zip(axs,frames.items(),[gas,elec]):
        d=f.groupby('property_id').filter(lambda g:g.month_number.nunique()==12).copy();d['intensity']=d.target_mwh*1000/d.area_m2
        q=d.groupby('month_number').intensity.agg(median='median',q25=lambda x:x.quantile(.25),q75=lambda x:x.quantile(.75)).reset_index();q['target']=k;q['properties']=d.property_id.nunique();items.append(q)
        ax.plot(q.month_number,q['median'],marker='o',color=c,lw=2.2);ax.fill_between(q.month_number,q.q25,q.q75,color=c,alpha=.16,label='25–75th percentile')
        ax.set_xticks(range(1,13));ax.set_xlabel('Month in 2023');ax.set_ylabel('kWh / m² / month');ax.set_title(f'{k.replace("_"," ").title()} • {d.property_id.nunique():,} properties');ax.legend()
    pd.concat(items).to_csv(tables/'monthly_intensity.csv',index=False)
    save(fig,'03_monthly_intensity','Complete 12-month reporters only • fixed building cohort, actual reported energy, not HVAC load.')
    # category data and intensity per property
    items=[];fig,axs=plt.subplots(1,2,figsize=(13,5.5))
    fig.suptitle('04  |  Energy intensity by building use',fontsize=16,fontweight='bold')
    for ax,(k,f),c in zip(axs,frames.items(),[gas,elec]):
        d=f.copy();d['intensity']=d.target_mwh*1000/d.area_m2
        prop=d.groupby(['property_id','building_type'],as_index=False).intensity.mean()
        q=prop.groupby('building_type').intensity.agg(properties='size',median='median',q25=lambda x:x.quantile(.25),q75=lambda x:x.quantile(.75)).reset_index().sort_values('properties',ascending=False);q['target']=k;items.append(q)
        z=q[q.properties>=30].head(8).sort_values('median');y=np.arange(len(z))
        ax.errorbar(z['median'],y,xerr=[z['median']-z.q25,z.q75-z['median']],fmt='o',color=c,capsize=3,markersize=7);ax.set_yticks(y,[f'{s[:36]} (n={n:,})' for s,n in zip(z.building_type,z.properties)],fontsize=8)
        ax.set_xlabel('Median property-mean kWh/m²/month');ax.set_title(k.replace('_',' ').title())
    pd.concat(items).to_csv(tables/'building_use_intensity.csv',index=False)
    save(fig,'04_building_use','Top eight use categories by property count (at least 30 properties); intervals are interquartile ranges, not confidence intervals.')
    # spatial coverage gridded with actual location and density, no external map needed
    fig,axs=plt.subplots(1,2,figsize=(11,5.5))
    fig.suptitle('05  |  Spatial coverage of eligible energy records',fontsize=16,fontweight='bold')
    items=[]
    for ax,(k,f),c in zip(axs,frames.items(),['YlOrBr','GnBu']):
        q=f.drop_duplicates('property_id').groupby('block').agg(properties=('property_id','size'),longitude=('longitude','mean'),latitude=('latitude','mean')).reset_index();q['target']=k;items.append(q)
        ix=q.block.str.split(':',expand=True).astype(int);sc=ax.scatter(ix[0],ix[1],c=q.properties,s=38,marker='s',cmap=c,edgecolor='#667788',linewidth=.25);fig.colorbar(sc,ax=ax,label='Properties per cell',shrink=.82)
        ax.set_aspect('equal');ax.set_xlabel('Approx. 2 km east grid index');ax.set_ylabel('Approx. 2 km north grid index');ax.set_title(k.replace('_',' ').title())
    pd.concat(items).to_csv(tables/'spatial_coverage.csv',index=False)
    save(fig,'05_spatial_coverage','Approximate grid used in model evaluation; no official borough boundaries or surveyed coordinates.')
    # Weather daily / degree days
    fig,axs=plt.subplots(2,1,figsize=(10,6.6),sharex=True)
    fig.suptitle('06  |  Observed weather and degree days',fontsize=16,fontweight='bold')
    axs[0].plot(weather.month,weather.mean_temp_c,color=navy,marker='o',lw=2);axs[0].axhline(18.3333,color='#8b7b62',ls='--',label='18.33°C base');axs[0].set_ylabel('Mean temperature (°C)');axs[0].legend()
    axs[1].bar(weather.month-.18,weather.hdd_c_days,width=.35,color=gas,label='Heating degree days');axs[1].bar(weather.month+.18,weather.cdd_c_days,width=.35,color=elec,label='Cooling degree days');axs[1].set_xticks(range(1,13));axs[1].set_xlabel('Month in 2023');axs[1].set_ylabel('°C·days');axs[1].legend()
    save(fig,'06_weather_degree_days','NOAA Central Park station • all 365 days; mean approximated from daily minimum and maximum.')
    # test comparison different scenarios; no comparison against nonwinning models on test
    t=pd.read_csv(res/'independent_test_metrics.csv')
    fig,axs=plt.subplots(1,2,figsize=(12,4.8))
    fig.suptitle('07  |  Independent test: locked validation winners',fontsize=16,fontweight='bold')
    labels=[f'{r.target.replace("grid_electricity","Electricity").title()} / {"property" if r.scenario=="property_holdout" else "spatial"}\n{r.selected_model}' for r in t.itertuples()]
    y=np.arange(len(t));colors=[gas,gas,elec,elec]
    axs[0].barh(y,t.macro_mae_mwh,color=colors,alpha=.9)
    axs[0].errorbar(t.macro_mae_mwh,y,xerr=[t.macro_mae_mwh-t.macro_mae_bootstrap_lo,t.macro_mae_bootstrap_hi-t.macro_mae_mwh],fmt='none',color=navy,capsize=3)
    axs[0].set_yticks(y,labels,fontsize=9);axs[0].invert_yaxis();axs[0].set_xlabel('Macro-MAE (MWh/month) • lower is better')
    axs[1].barh(y,t.r2,color=colors);axs[1].set_yticks(y,labels,fontsize=9);axs[1].invert_yaxis();axs[1].set_xlim(0,1.05);axs[1].set_xlabel('R² • higher is better')
    for i,v in enumerate(t.r2):axs[1].text(v+.025,i,f'{v:.3f}',va='center')
    save(fig,'07_independent_test','95% group-bootstrap intervals for Macro-MAE; same-year held-out properties/blocks, not a future-year forecast.')
    # Area relationship stratified sample of property medians; hexbin all properties
    fig,axs=plt.subplots(1,2,figsize=(11,4.7))
    fig.suptitle('08  |  Floor area and reported energy use',fontsize=16,fontweight='bold')
    for ax,(k,f),c in zip(axs,frames.items(),['YlOrBr','GnBu']):
        q=f.groupby('property_id').agg(area=('area_m2','first'),mean_mwh=('target_mwh','mean'));q=q[q.mean_mwh>0]
        h=ax.hexbin(q.area,q.mean_mwh,xscale='log',yscale='log',gridsize=35,cmap=c,mincnt=1,bins='log');fig.colorbar(h,ax=ax,label='Property count',shrink=.85)
        ax.set_title(k.replace('_',' ').title());ax.set_xlabel('Reported gross floor area (m²)');ax.set_ylabel('Mean reported MWh/month')
    save(fig,'08_area_energy','All eligible properties with positive mean reported use; logarithmic axes, not a causal relationship.')
    print('Verified real archive; generated 8 new chart pairs, validated cohort counts.')

if __name__ == '__main__':
    main()
