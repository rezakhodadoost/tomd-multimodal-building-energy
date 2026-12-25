"""Common tabular baseline; identical predictors for every candidate."""
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.data.pilot_input import BASE_FEATURES, DATE

FEATURES = [*BASE_FEATURES, "month_sin", "month_cos"]


def features(frame):
    out = frame.loc[:, list(BASE_FEATURES)].copy()
    month = frame[DATE].dt.month
    out["month_sin"] = np.sin(2 * np.pi * (month - 1) / 12)
    out["month_cos"] = np.cos(2 * np.pi * (month - 1) / 12)
    return out.loc[:, FEATURES]


def pipeline(model):
    # Train-only median imputation. Apply the same numeric transformations to all.
    return Pipeline([("fill", SimpleImputer(strategy="median", add_indicator=True)),
                     ("scale", StandardScaler()), ("model", model)])
