# Sensitivity of validation model selection to evaluation metric

The figure and CSV derive from the existing [28-row baseline validation table](../v1/validation_metrics.csv). All seven candidates appear for each of the four target/split combinations. Each cell contains the rank and the original metric value (rounded only for display). Rank 1 means best within that scenario and metric. Macro-MAE, MAE and RMSE are minimized; R² is maximized; bias is ranked by absolute magnitude while its signed value is shown. Exact ties share rank.

![Validation metric ranks](validation_metric_ranks.svg)

| Target / scenario | Macro-MAE and MAE winner | RMSE and R² winner | Closest-to-zero bias |
|---|---|---|---|
| Gas / property | Random forest | Random forest | Linear regression |
| Gas / spatial | XGBoost | Seasonal intensity | Linear regression |
| Grid electricity / property | LightGBM | XGBoost | XGBoost |
| Grid electricity / spatial | LightGBM | Linear regression | Linear regression |

The seven-model ranking by Macro-MAE and MAE is identical in each scenario in this archived pilot. This is an empirical finding, not evidence that the two metrics are interchangeable in general. Equal-property Macro-MAE gives each property the same weight irrespective of its number of available months; row MAE gives each reported property-month equal weight. Both absolute errors are still scale-sensitive. RMSE emphasizes large individual errors and R² ranks identically to RMSE when evaluated on the same target observations. Near-zero bias can hide compensating positive and negative errors. These metrics answer different questions; rank differences expose the sensitivity of model selection, not the intrinsic superiority of any metric.

The primary criterion remains the pre-existing validation Macro-MAE, without re-selecting models on their independent test scores. No additional models were fitted and no new independent-test results were obtained. The differences seen in the validation set have not been tested for statistical significance. The underlying targets are whole-property monthly gas and grid electricity, not directly measured heating and cooling loads. No thermal imagery is used in this baseline.

## Reproduce

From the repository root, install the existing model-selection requirements, then run:

```powershell
python scripts/plot_ll84_metric_ranks.py --output reports/ll84_pilot/metric_comparison_reproduced
python -m unittest discover -s tests -p test_ll84_metric_ranks.py -v
```

The output directory must be new. Outputs are the rank/value CSV and matching PNG (300 dpi) and SVG. Input is the archived validation CSV, not test scores. The original source table is unchanged.
