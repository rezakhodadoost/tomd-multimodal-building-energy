"""Reproduce baseline validation, then quantify paired uncertainty and intensity error.

This post-hoc diagnostic never evaluates test predictions or changes the archived
selection. It uses the original fixed model configurations and split seeds.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from src.data.ll84 import FEATURES, SHA256, TARGETS, load_snapshot, split_properties, target_frame
from src.models.ll84_candidates import build_models, pipeline, seasonal_intensity
from src.evaluation.ll84_metrics import metrics, predict_nonnegative

SCENARIOS = ("property_holdout", "spatial_block_holdout")
CANDIDATES = ("Seasonal intensity", "Median", "Linear regression", "Random forest",
              "XGBoost", "LightGBM", "CatBoost")
FIELDS = ("macro_mae_mwh", "mae_mwh", "rmse_mwh", "r2", "mean_bias_mwh")


def property_losses(frame, predictions, group):
    """One equally weighted loss per property; keep its cluster for paired resampling."""
    data = frame[["property_id", group, "area_m2"]].copy()
    if data.groupby("property_id")[group].nunique().gt(1).any():
        raise ValueError("A property spans multiple resampling groups")
    if not np.isfinite(data.area_m2).all() or data.area_m2.le(0).any():
        raise ValueError("Invalid floor area")
    error = np.abs(frame.target_mwh.to_numpy() - predict_nonnegative(predictions))
    data["error_mwh"] = error
    data["error_kwh_m2"] = 1000 * error / data.area_m2
    return data.groupby(["property_id", group], as_index=False)[["error_mwh", "error_kwh_m2"]].mean()


def paired_interval(a, b, group, seed=42, draws=2000):
    """Comparator minus fixed winner; resample the same whole groups for both."""
    joined = a.merge(b, on=["property_id", group], suffixes=("_candidate", "_winner"),
                     validate="one_to_one")
    if len(joined) != len(a) or len(joined) != len(b):
        raise ValueError("Predictions must refer to identical validation properties")
    if draws < 1:
        raise ValueError("draws must be positive")
    joined["difference"] = joined.error_mwh_candidate - joined.error_mwh_winner
    clusters = joined.groupby(group).difference.agg(["sum", "count"])
    if len(clusters) < 2:
        raise ValueError("At least two independent resampling groups required")
    sums, counts = clusters["sum"].to_numpy(), clusters["count"].to_numpy()
    rng = np.random.default_rng(seed)
    samples = rng.integers(0, len(clusters), size=(draws, len(clusters)))
    dist = sums[samples].sum(axis=1) / counts[samples].sum(axis=1)
    lo, hi = np.quantile(dist, [.025, .975])
    return float(joined.difference.mean()), float(lo), float(hi), len(clusters)


def run(archive, reference, output, jobs=5):
    if output.exists():
        raise FileExistsError(output)
    ref = pd.read_csv(reference)
    expected = {(t, s, m) for t in TARGETS for s in SCENARIOS for m in CANDIDATES}
    if set(ref[["target", "scenario", "model"]].itertuples(index=False, name=None)) != expected or len(ref) != len(expected):
        raise ValueError("Incomplete or duplicate archived metrics")
    joined, annual, audit = load_snapshot(archive)
    all_rows, intervals, sensitivity, area_audit = [], [], [], []
    for target in TARGETS:
        frame, _ = target_frame(joined, target)
        for scenario in SCENARIOS:
            assignments, group = split_properties(annual, scenario)
            tr, va = [frame.loc[frame.property_id.isin(assignments[k])].copy()
                      for k in ("train", "validation")]
            archived = ref[(ref.target == target) & (ref.scenario == scenario)].set_index("model")
            winner = archived.macro_mae_mwh.idxmin()
            losses = {}
            tr_ok, va_ok = tr[tr.area_m2 >= 1].copy(), va[va.area_m2 >= 1].copy()
            area_audit.append(dict(target=target, scenario=scenario,
                                   minimum_validation_area_m2=va.area_m2.min(),
                                   training_rows_below_1m2=len(tr)-len(tr_ok),
                                   training_properties_below_1m2=tr.property_id.nunique()-tr_ok.property_id.nunique(),
                                   validation_rows_below_1m2=len(va)-len(va_ok),
                                   validation_properties_below_1m2=va.property_id.nunique()-va_ok.property_id.nunique()))
            print(target, scenario, winner, flush=True)
            for name in CANDIDATES:
                if name == "Seasonal intensity":
                    pred = seasonal_intensity(tr, va)
                else:
                    model = pipeline(build_models(jobs)[name]).fit(tr[FEATURES], tr.target_mwh)
                    pred = model.predict(va[FEATURES])
                computed = metrics(va, pred)
                # Compare all previously archived metrics before interpreting new diagnostics.
                # Relative 1e-5 / absolute 1e-4 accounts for archived decimal rounding.
                for field in FIELDS:
                    if not np.isclose(computed[field], archived.loc[name, field], rtol=1e-5, atol=1e-4):
                        raise RuntimeError(f"Baseline reproduction mismatch: {target}/{scenario}/{name}/{field}: "
                                           f"{computed[field]} vs {archived.loc[name, field]}")
                loss = property_losses(va, pred, group)
                losses[name] = loss
                all_rows.append(dict(target=target, scenario=scenario, model=name,
                                     **computed, macro_mae_kwh_m2=loss.error_kwh_m2.mean(),
                                     validation_properties=len(loss),
                                     archived_macro_mae_mwh=archived.loc[name, "macro_mae_mwh"],
                                     median_property_mae_kwh_m2=loss.error_kwh_m2.median()))
                # Exploratory, post-audit area plausibility rule: <1 m² is not
                # plausible whole-building floor area. Fix split assignments,
                # compare original and filtered-training fits on identical validation cases.
                pred_matched = np.asarray(pred)[va.area_m2.to_numpy() >= 1]
                before = property_losses(va_ok, pred_matched, group)
                if len(tr_ok) == len(tr):
                    after_pred = pred_matched
                elif name == "Seasonal intensity":
                    after_pred = seasonal_intensity(tr_ok, va_ok)
                else:
                    refit = pipeline(build_models(jobs)[name]).fit(tr_ok[FEATURES], tr_ok.target_mwh)
                    after_pred = refit.predict(va_ok[FEATURES])
                after = property_losses(va_ok, after_pred, group)
                sensitivity.append(dict(target=target, scenario=scenario, model=name,
                                        matched_validation_properties=len(after),
                                        baseline_all_macro_mae_kwh_m2=loss.error_kwh_m2.mean(),
                                        baseline_matched_macro_mae_kwh_m2=before.error_kwh_m2.mean(),
                                        filtered_fit_macro_mae_kwh_m2=after.error_kwh_m2.mean(),
                                        baseline_matched_macro_mae_mwh=before.error_mwh.mean(),
                                        filtered_fit_macro_mae_mwh=after.error_mwh.mean()))
                print(name, round(computed["macro_mae_mwh"], 6), flush=True)
            for name, loss in losses.items():
                if name == winner:
                    continue
                delta, lo, hi, n_groups = paired_interval(loss, losses[winner], group)
                intervals.append(dict(target=target, scenario=scenario, archived_winner=winner,
                                      comparator=name, delta_macro_mae_mwh=delta,
                                      bootstrap_lo=lo, bootstrap_hi=hi, validation_groups=n_groups,
                                      group=group, draws=2000))
    output.mkdir(parents=True)
    rr, pp = pd.DataFrame(all_rows), pd.DataFrame(intervals)
    rr.to_csv(output/"validation_intensity_metrics.csv", index=False, float_format="%.8g")
    pp.to_csv(output/"paired_validation_intervals.csv", index=False, float_format="%.8g")
    pd.DataFrame(sensitivity).to_csv(output/"area_sensitivity.csv", index=False, float_format="%.8g")
    pd.DataFrame(area_audit).to_csv(output/"area_audit.csv", index=False, float_format="%.8g")
    distributions = ["numpy","pandas","scikit-learn","lightgbm","catboost","matplotlib"]
    distributions.append("xgboost-cpu" if any(d.metadata.get("Name") == "xgboost-cpu" for d in importlib.metadata.distributions()) else "xgboost")
    (output/"reproduction.json").write_text(json.dumps({
        "snapshot_sha256": SHA256, "archived_metric_rows_reproduced": len(rr),
        "metric_values_checked": len(rr)*len(FIELDS), "rtol": 1e-5, "atol": 1e-4,
        "test_predictions_evaluated": False, "bootstrap_draws": 2000, "seed": 42,
        "area_sensitivity": "post-audit exploratory rule excluding reported area <1 m²; fixed assignments; matched validation; refit only when training rows excluded",
        "bootstrap_scope": "paired fixed-fit validation cluster resampling; post-selection, exploratory, unadjusted intervals",
        "software": {p: importlib.metadata.version(p) for p in distributions},
    }, indent=2, allow_nan=False)+"\n", encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, default=ROOT/"data/nyc_ll84_2023/NYC_LL84_2023_pilot.zip")
    p.add_argument("--reference", type=Path, default=ROOT/"reports/ll84_pilot/v1/validation_metrics.csv")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--jobs", type=int, default=5)
    a = p.parse_args()
    run(a.archive, a.reference, a.output, a.jobs)
