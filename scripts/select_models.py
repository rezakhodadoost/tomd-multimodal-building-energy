"""Run an initial, property-disjoint TOM.D tabular model selection."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import sys
import time

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.download_data import verify
from src.data.pilot_input import ID, TARGETS, read_pilot_tables
from src.data.pilot_quality import prepare_splits
from src.data.lite_data import read_lite_tables
from src.features.pilot_features import FEATURES, features, pipeline
from src.models.pilot_candidates import model_registry
from src.evaluation.pilot_metrics import score
from src.evaluation.pilot_reporting import write_report


def evaluate(train, valid, target, candidates):
    train, valid, audit = prepare_splits(train, valid, target)
    x_train, x_valid = features(train), features(valid)
    rows = []
    for name, model in candidates.items():
        started = time.monotonic()
        fitted = pipeline(model).fit(x_train, train[target])
        prediction = fitted.predict(x_valid)
        row = score(valid[target], prediction, valid[ID])
        rows.append({"model": name, **row, "fit_predict_seconds": time.monotonic() - started})
        print(f"{name}: Macro-MAE = {row['macro_mae_mwh']:.4f} MWh", flush=True)
    results = pd.DataFrame(rows).sort_values(["macro_mae_mwh", "model"]).reset_index(drop=True)
    return results, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=TARGETS, default="naturalgas_mwh")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--archive", type=Path, default=ROOT / "data/raw/tomd_apen.zip")
    source.add_argument("--lite-dir", type=Path, help="Lightweight official train/validation projection")
    parser.add_argument("--output", type=Path, required=True, help="New results folder (must not exist)")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if args.output.exists() or args.jobs < 1:
        parser.error("Output must be a new directory and jobs must be positive.")
    entry = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))["files"][0]
    if args.lite_dir:
        train, valid, provenance = read_lite_tables(args.lite_dir, args.target, entry["md5"])
    else:
        if not args.archive.is_file():
            parser.error("Official TOM.D ZIP missing. Run scripts/download_data.py or prepare_lite_data.py first.")
        if not verify(args.archive, entry["md5"]):
            parser.error("Archive failed official checksum. Do not use it.")
        train, valid = read_pilot_tables(args.archive, args.target)
        provenance = {"integrity": "full_archive_md5", "published_archive_md5": entry["md5"]}
    models = model_registry(jobs=args.jobs)
    results, audit = evaluate(train, valid, args.target, models)
    meta = {"source": "https://doi.org/10.5281/zenodo.7897689",
            "published_archive_md5": entry["md5"], "source_integrity": provenance["integrity"],
            "source_provenance": provenance, "target": args.target, "target_unit": "MWh/month",
            "scope": "building attributes and calendar only; no thermal/meteorological input yet",
            "target_note": "Monthly natural gas is not isolated heating load.",
            "selection_criterion": "lowest validation Macro-MAE across properties",
            "best_validation_model": results.iloc[0]["model"],
            "features": FEATURES, "audit": audit, "seed": 42, "jobs": args.jobs,
            "test_set_used": False, "model_parameters": {k: v.get_params() for k,v in models.items()},
            "software": {k: importlib.metadata.version(k) for k in
                         ["numpy", "pandas", "scikit-learn", "xgboost", "lightgbm", "catboost", "matplotlib"]}}
    write_report(results, meta, args.output)
    print(f"Validation winner: {meta['best_validation_model']}. Independent test untouched.")


if __name__ == "__main__":
    main()
