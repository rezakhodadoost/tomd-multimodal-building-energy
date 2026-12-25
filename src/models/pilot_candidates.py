"""Predeclared models; no model-specific tuning on the validation rows."""
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression


def model_registry(seed=42, jobs=2):
    # Fail explicitly if a candidate is missing; never silently rank an incomplete set.
    import lightgbm as lgb
    import xgboost as xgb
    from catboost import CatBoostRegressor

    return {
        "MedianBaseline": DummyRegressor(strategy="median"),
        "LinearRegression": LinearRegression(),
        "RandomForest": RandomForestRegressor(n_estimators=150, min_samples_leaf=3,
                                              random_state=seed, n_jobs=jobs),
        "XGBoost": xgb.XGBRegressor(n_estimators=250, max_depth=6, learning_rate=.05,
                                     objective="reg:squarederror", tree_method="hist",
                                     random_state=seed, n_jobs=jobs, verbosity=0),
        "LightGBM": lgb.LGBMRegressor(n_estimators=250, learning_rate=.05,
                                       num_leaves=31, random_state=seed,
                                       n_jobs=jobs, verbosity=-1),
        "CatBoost": CatBoostRegressor(iterations=250, depth=6, learning_rate=.05,
                                      random_seed=seed, thread_count=jobs,
                                      verbose=False, allow_writing_files=False),
    }
