"""Report row-level and equal-property validation metrics, in MWh."""
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def score(y, prediction, groups):
    y = np.asarray(y, dtype=float)
    prediction = np.asarray(prediction, dtype=float)
    if not np.isfinite(prediction).all():
        raise ValueError("Candidate returned non-finite predictions")
    errors = pd.DataFrame({"property": np.asarray(groups), "error": abs(y - prediction)})
    return {"macro_mae_mwh": float(errors.groupby("property")["error"].mean().mean()),
            "mae_mwh": float(mean_absolute_error(y, prediction)),
            "rmse_mwh": float(np.sqrt(mean_squared_error(y, prediction))),
            "r2": float(r2_score(y, prediction))}
