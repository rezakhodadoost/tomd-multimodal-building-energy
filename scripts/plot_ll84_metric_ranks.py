"""Compare the archived LL84 validation rankings without revisiting test data."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GROUPS = (
    ("gas", "property_holdout", "Gas | property holdout"),
    ("gas", "spatial_block_holdout", "Gas | spatial block holdout"),
    ("grid_electricity", "property_holdout", "Grid electricity | property holdout"),
    ("grid_electricity", "spatial_block_holdout", "Grid electricity | spatial block holdout"),
)
MODELS = {"Median", "Seasonal intensity", "Linear regression", "Random forest",
          "XGBoost", "LightGBM", "CatBoost"}
METRICS = (
    ("macro_mae_mwh", "Macro-MAE ↓", "min"),
    ("mae_mwh", "MAE ↓", "min"),
    ("rmse_mwh", "RMSE ↓", "min"),
    ("r2", "R² ↑", "max"),
    ("mean_bias_mwh", "Bias* → 0", "abs"),
)


def rank_validation(df: pd.DataFrame) -> pd.DataFrame:
    """Rank unrounded values, sharing rank in exact ties (competition ranking)."""
    keys = ["target", "scenario", "model"]
    fields = keys + [m[0] for m in METRICS]
    if not set(fields).issubset(df.columns):
        raise ValueError("Missing validation metric fields")
    result = df[fields].copy()
    if result[keys].isna().any().any() or result.duplicated(keys).any():
        raise ValueError("Missing or repeated candidate key")
    expected = {(target, scenario, model) for target, scenario, _ in GROUPS for model in MODELS}
    if set(result[keys].itertuples(index=False, name=None)) != expected:
        raise ValueError("Expected the complete four-scenario, seven-candidate baseline")
    for field, _, direction in METRICS:
        result[field] = pd.to_numeric(result[field], errors="raise")
        if not np.isfinite(result[field]).all():
            raise ValueError(f"Nonfinite {field}")
        if direction == "min" and (result[field] < 0).any():
            raise ValueError(f"Negative error metric {field}")
        values = result[field].abs() if direction == "abs" else result[field]
        result[field + "_rank"] = (
            values.groupby([result.target, result.scenario])
            .rank(method="min", ascending=direction != "max").astype(int)
        )
    return result.sort_values(["target", "scenario", "macro_mae_mwh_rank", "model"])


def render(ranked: pd.DataFrame, output: Path) -> None:
    colors = ["#075f57", "#4b9185", "#9bc5b7", "#e7eee9",
              "#f3d9ac", "#e6af80", "#bf755c"]
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(np.arange(0.5, 8.5), cmap.N)
    with plt.rc_context({"font.family": "DejaVu Sans", "svg.hashsalt": "ll84-rank-v1",
                         "axes.titlesize": 12, "font.size": 10}):
        fig, axes = plt.subplots(2, 2, figsize=(16, 10.1))
        fig.subplots_adjust(left=.115, right=.985, top=.856, bottom=.155,
                            hspace=.42, wspace=.37)
        for ax, (target, scenario, title) in zip(axes.flat, GROUPS):
            group = ranked[(ranked.target == target) & (ranked.scenario == scenario)]
            ranks = group[[field + "_rank" for field, _, _ in METRICS]].to_numpy()
            ax.imshow(ranks, aspect="auto", cmap=cmap, norm=norm)
            ax.set_title(title, loc="left", fontweight="bold", pad=13)
            ax.set_xticks(range(len(METRICS)), [label for _, label, _ in METRICS])
            ax.xaxis.tick_top()
            ax.tick_params(axis="both", length=0, pad=6)
            ax.set_yticks(range(len(group)), group.model)
            for i, row in enumerate(group.itertuples(index=False)):
                for j, (field, _, _) in enumerate(METRICS):
                    v = getattr(row, field)
                    rank = ranks[i, j]
                    value = f"{v:.3f}" if field == "r2" else f"{v:.2f}"
                    ax.text(j, i, f"#{rank}\n{value}", ha="center", va="center",
                            color="white" if rank <= 2 else "#17272d",
                            fontsize=9, fontweight="bold" if rank == 1 else "normal")
            ax.set_xticks(np.arange(-.5, len(METRICS), 1), minor=True)
            ax.set_yticks(np.arange(-.5, len(group), 1), minor=True)
            ax.grid(which="minor", color="white", linewidth=1.5)
            ax.tick_params(which="minor", bottom=False, left=False, top=False)
            for spine in ax.spines.values():
                spine.set_visible(False)
        fig.suptitle("NYC LL84 2023 | sensitivity of model selection to evaluation metric",
                     x=.5, y=.975, fontsize=18, fontweight="bold")
        fig.text(.5, .938, "Archived validation results only • all seven candidates • ranks within each target and split",
                 ha="center", fontsize=11, color="#3c545b")
        cax = fig.add_axes([.32, .097, .36, .018])
        cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax,
                          orientation="horizontal", ticks=range(1, 8))
        cb.set_label("Metric-specific rank (1 = best)", labelpad=3)
        fig.text(.5, .036, "Cells: rank and metric value. Error and bias values in MWh per property-month; R² is unitless. "
                 "*Bias is signed; rank by absolute bias.\n"
                 "Primary metric: equal-property Macro-MAE. Ranks use unrounded values; ties share rank. "
                 "No re-selection on the independent test set.",
                 ha="center", va="center", fontsize=9.5, color="#3c545b")
        fig.savefig(output / "validation_metric_ranks.png", dpi=300, facecolor="white")
        fig.savefig(output / "validation_metric_ranks.svg", facecolor="white", metadata={"Date": None})
        plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "reports/ll84_pilot/v1/validation_metrics.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/ll84_pilot/metric_comparison")
    args = parser.parse_args()
    ranked = rank_validation(pd.read_csv(args.input))
    args.output.mkdir(parents=True, exist_ok=False)
    ranked.to_csv(args.output / "validation_metric_ranks.csv", index=False, float_format="%.10g")
    render(ranked, args.output)
    for target, scenario, label in GROUPS:
        group = ranked[(ranked.target == target) & (ranked.scenario == scenario)]
        print(label)
        for field, name, _ in METRICS:
            print("  ", name, ": ", ", ".join(group.loc[group[field + "_rank"] == 1, "model"]))


if __name__ == "__main__":
    main()
