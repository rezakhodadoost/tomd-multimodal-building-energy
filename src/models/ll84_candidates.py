"""Fixed transparent comparison, all models use the same feature inputs."""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from src.data.ll84 import NUM,CAT,FEATURES

def build_models(jobs=4,seed=42):
    from xgboost import XGBRegressor
    from lightgbm import LGBMRegressor
    from catboost import CatBoostRegressor
    return {
        "Median":DummyRegressor(strategy="median"),
        "Linear regression":LinearRegression(),
        "Random forest":RandomForestRegressor(n_estimators=80,max_depth=15,min_samples_leaf=8,max_features=.8,n_jobs=jobs,random_state=seed),
        "XGBoost":XGBRegressor(n_estimators=200,max_depth=6,learning_rate=.05,objective="reg:squarederror",tree_method="hist",n_jobs=jobs,random_state=seed,verbosity=0),
        "LightGBM":LGBMRegressor(n_estimators=200,learning_rate=.05,num_leaves=31,n_jobs=jobs,random_state=seed,verbosity=-1),
        "CatBoost":CatBoostRegressor(iterations=200,depth=6,learning_rate=.05,thread_count=jobs,random_seed=seed,verbose=False,allow_writing_files=False)
    }

def pipeline(model, extra_numeric=()):
    preprocess=ColumnTransformer([
        ("numeric",Pipeline([("fill",SimpleImputer(strategy="median",add_indicator=True)),("scale",StandardScaler())]),NUM+list(extra_numeric)),
        ("categorical",OneHotEncoder(handle_unknown="infrequent_if_exist",min_frequency=20,sparse_output=False),CAT)
    ])
    return Pipeline([("preprocess",preprocess),("model",model)])

def seasonal_intensity(train,other):
    intensity=train.target_mwh/train.area_m2
    med=intensity.groupby(train.month_number).median()
    return other.area_m2.to_numpy()*other.month_number.map(med).fillna(intensity.median()).to_numpy()
