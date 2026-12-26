"""Conservative intake for the separately sourced NYC LL84 2023 snapshot."""
from pathlib import Path
import hashlib
from zipfile import ZipFile
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

SHA256 = "25ef7dc95a5a3b53128430029f650de1f134840c29427c9a5310f4ffd5b8bc21"
STANDALONE = "Not Applicable: Standalone Property"
KBTU_TO_MWH = 0.00029307107
TARGETS = {"gas": ("natural_gas_use_kbtu", "estimated_data_flag_natural"),
           "grid_electricity": ("electricity_use_grid_kbtu_", "estimated_data_flag")}
MONTHS = {f"23-{v}": i for i,v in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),1)}
NUM = ["log_area", "area_m2", "age_years", "latitude", "longitude", "month_sin", "month_cos"]
CAT = ["building_type", "borough"]
FEATURES = NUM+CAT

def numeric(s):
    return pd.to_numeric(s, errors="coerce").replace([np.inf,-np.inf],np.nan)

def remove_conflicts(df, keys):
    exact = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    bad = df.duplicated(keys,keep=False)
    return df.loc[~bad].copy(), {"exact_duplicate_rows_removed":exact,
                                "conflicting_rows_removed":int(bad.sum()),
                                "conflicting_keys_removed":int(df.loc[bad,keys].drop_duplicates().shape[0])}

def audit_population(monthly, annual):
    """No label imputation, arbitrary duplicate choice, or campus double-counting."""
    monthly=monthly.copy();annual=annual.copy()
    audit={"monthly_input_rows":len(monthly),"annual_input_rows":len(annual)}
    # Empty ID or date never enters a split; verify expected reporting year.
    for frame,year in ((monthly,"calendar_year"),(annual,"report_year")):
        if not frame[year].astype(str).eq("2023").all():raise ValueError("Unexpected reporting year")
        if frame.property_id.isna().any() or frame.property_id.astype(str).str.strip().eq("").any():raise ValueError("Missing property ID")
    monthly["month_number"]=monthly.month.map(MONTHS)
    if monthly.month_number.isna().any():raise ValueError("Unknown 2023 month")
    # Identify campus parents before any filtering; a parent may itself be marked standalone.
    parents=set(annual.loc[annual.parent_property_id.str.fullmatch(r"\d+",na=False),"parent_property_id"])
    parents |= set(monthly.loc[monthly.parent_property_id.str.fullmatch(r"\d+",na=False),"parent_property_id"])
    monthly,audit["monthly_duplicates"]=remove_conflicts(monthly,["property_id","month_number"])
    annual,audit["annual_duplicates"]=remove_conflicts(annual,["property_id"])
    audit["annual_unique_unambiguous"]=len(annual)
    def keep(frame,mask,key):
        audit[key]=int((~mask).sum())
        return frame.loc[mask].copy()
    annual=keep(annual,annual.parent_property_id.eq(STANDALONE)&~annual.property_id.isin(parents),"non_standalone_or_campus_parent_removed")
    annual=keep(annual,numeric(annual.number_of_buildings).eq(1),"not_one_building_removed")
    annual["bin"]=annual.nyc_building_identification.str.strip()
    annual["bbl"]=annual.nyc_borough_block_and_lot.str.strip()
    annual=keep(annual,annual.bin.str.fullmatch(r"[1-5]\d{6}",na=False)&annual.bbl.str.fullmatch(r"[1-5]\d{9}",na=False),"invalid_or_multiple_bin_bbl_removed")
    annual=keep(annual,~annual.bin.duplicated(keep=False),"duplicate_physical_bin_removed")
    annual=keep(annual,~annual.bbl.duplicated(keep=False),"ambiguous_multiple_properties_on_lot_removed")
    annual["area_m2"]=numeric(annual.property_gfa_self_reported)*.09290304
    annual=keep(annual,annual.area_m2.gt(0),"nonpositive_or_missing_area_removed")
    annual["latitude"]=numeric(annual.latitude);annual["longitude"]=numeric(annual.longitude)
    annual=keep(annual,annual.latitude.between(40.45,40.95)&annual.longitude.between(-74.30,-73.65),"missing_or_outside_nyc_bbox_removed")
    annual["log_area"]=np.log1p(annual.area_m2)
    year=numeric(annual.year_built);annual["age_years"]=2023-year.where(year.between(1700,2023))
    annual["building_type"]=annual.primary_property_type_self.fillna("Unknown").replace("Not Available","Unknown")
    annual["borough"]=annual.borough.fillna("Unknown")
    # Approximate local 2 km grid; block split is not a forecast and has no buffer.
    x=(annual.longitude+74)*111.32*np.cos(np.deg2rad(40.7))
    y=(annual.latitude-40.7)*111.32
    annual["block"]=(np.floor(x/2).astype(int).astype(str)+":"+np.floor(y/2).astype(int).astype(str))
    audit["eligible_properties"]=len(annual);audit["eligible_blocks"]=annual.block.nunique()
    # Do not train on monthly rows having a contradictory parent status.
    monthly=monthly.loc[monthly.parent_property_id.eq(STANDALONE)].copy()
    cols=["property_id","bin","bbl","block","log_area","area_m2","age_years","latitude","longitude","building_type","borough","estimated_data_flag","estimated_data_flag_natural"]
    joined=monthly.merge(annual[cols],on="property_id",how="inner",validate="many_to_one")
    joined["month_sin"]=np.sin(2*np.pi*(joined.month_number-1)/12)
    joined["month_cos"]=np.cos(2*np.pi*(joined.month_number-1)/12)
    audit["joined_property_months"]=len(joined)
    audit["nonmissing_other_energy"]={col:int(numeric(joined[col]).notna().sum()) for col in ["electricity_use_onsite_renewables_kbtu_","district_steam_use_kbtu_"]}
    return joined,annual,audit

def load_snapshot(path):
    path=Path(path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=SHA256:raise ValueError("Unexpected LL84 snapshot SHA-256")
    with ZipFile(path) as z:
        a=pd.read_csv(z.open("metadata_2023.csv"),dtype=str)
        m=pd.read_csv(z.open("monthly_2023.csv"),dtype=str)
    return audit_population(m,a)

def target_frame(joined,name):
    col,flag=TARGETS[name]
    values=numeric(joined[col])
    numeric_ok=values.ge(0)
    good=numeric_ok&joined[flag].eq("No")
    f=joined.loc[good].copy()
    f["target_mwh"]=values.loc[good]*KBTU_TO_MWH
    audit={"valid_nonnegative_before_flag":int(numeric_ok.sum()),
           "excluded_missing_or_negative":int((~numeric_ok).sum()),
           "excluded_estimated_or_unknown_flag":int((numeric_ok&~joined[flag].eq("No")).sum()),
           "included_rows":len(f),"included_properties":f.property_id.nunique(),"included_zero_rows":int(f.target_mwh.eq(0).sum())}
    return f,audit

def split_properties(annual,scenario,seed=42):
    group={"property_holdout":"bbl","spatial_block_holdout":"block"}[scenario]
    a=annual.sort_values("property_id").reset_index(drop=True)
    # First reserve 15% of groups for independent holdout; then 15% of original groups for validation.
    trainval,test=next(GroupShuffleSplit(n_splits=1,test_size=.15,random_state=seed).split(a,groups=a[group]))
    tr,va=next(GroupShuffleSplit(n_splits=1,test_size=.15/.85,random_state=seed+1).split(a.iloc[trainval],groups=a.iloc[trainval][group]))
    out={k:set(a.iloc[v].property_id) for k,v in (("train",trainval[tr]),("validation",trainval[va]),("test",test))}
    for x,y in (("train","validation"),("train","test"),("validation","test")):
        assert not out[x]&out[y]
        assert not set(a.loc[a.property_id.isin(out[x]),group])&set(a.loc[a.property_id.isin(out[y]),group])
    return out,group
