"""Evaluation and interval estimates on independent property groups."""
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score

def predict_nonnegative(y):
    p=np.asarray(y,dtype=float)
    if not np.isfinite(p).all():raise ValueError("Nonfinite predictions")
    return np.maximum(p,0)

def metrics(frame,pred):
    y=frame.target_mwh.to_numpy();p=predict_nonnegative(pred)
    error=pd.Series(np.abs(y-p),index=frame.index)
    return {"macro_mae_mwh":float(error.groupby(frame.property_id).mean().mean()),
            "mae_mwh":float(mean_absolute_error(y,p)),
            "rmse_mwh":float(np.sqrt(mean_squared_error(y,p))),
            "r2":float(r2_score(y,p)),
            "mean_bias_mwh":float(np.mean(p-y))}

def bootstrap_macro(frame,pred,group,seed=42,n_boot=1000):
    data=frame[["property_id",group]].copy()
    data["error"]=np.abs(frame.target_mwh.to_numpy()-predict_nonnegative(pred))
    props=data.groupby(["property_id",group],as_index=False).error.mean()
    clusters=props.groupby(group).error.agg(["sum","count"])
    rng=np.random.default_rng(seed)
    sums=clusters["sum"].to_numpy();counts=clusters["count"].to_numpy()
    samples=rng.integers(0,len(sums),size=(n_boot,len(sums)))
    result=sums[samples].sum(axis=1)/counts[samples].sum(axis=1)
    return tuple(np.quantile(result,[.025,.975]))
