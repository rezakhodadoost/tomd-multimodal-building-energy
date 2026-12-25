"""Save only completed validation runs, with a figure and provenance."""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def json_safe(value):
    """Keep non-finite hyperparameters (e.g. XGBoost's missing marker) explicit."""
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_safe(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def write_report(results, metadata, destination: Path):
    # Use a unique new directory to prevent mixing results from different sources.
    destination.mkdir(parents=True, exist_ok=False)
    results.to_csv(destination / "validation_metrics.csv", index=False)
    (destination / "run_metadata.json").write_text(json.dumps(json_safe(metadata), indent=2, allow_nan=False),
                                                    encoding="utf-8")
    metrics = [("macro_mae_mwh", "Macro-MAE (MWh) ↓"),
               ("mae_mwh", "MAE (MWh) ↓"), ("rmse_mwh", "RMSE (MWh) ↓"), ("r2", "R² ↑")]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    colors = ["#14866d" if name == metadata["best_validation_model"] else "#49677b"
              for name in results["model"]]
    for ax, (key, title) in zip(axes.flat, metrics):
        ax.barh(results["model"], results[key], color=colors)
        ax.invert_yaxis()
        ax.axvline(0, color="grey", linewidth=.7)
        ax.set_title(title)
        ax.grid(axis="x", alpha=.2)
    fig.suptitle(f"TOM.D • {metadata['target']} • validation only")
    fig.savefig(destination / "model_comparison.png", dpi=180)
    plt.close(fig)
