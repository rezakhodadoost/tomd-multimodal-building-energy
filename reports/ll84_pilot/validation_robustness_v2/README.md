# Validation robustness and data-quality sensitivity (exploratory)

The original snapshot SHA-256, source modules, fixed candidates, split seeds and archived validation results were matched. The seven candidates were refitted on each original training split. **All 28 model/scenario rows and 140 archived metric values were reproduced within rtol 1e-5 and atol 1e-4.** No independent-test predictions were made. See [reproduction.json](reproduction.json). The archived v1 results remain unchanged.

## 1. Paired differences in validation Macro-MAE

Each property contributes its monthly mean absolute error. Compute comparator minus the archived validation winner on identical validation properties. Resample whole parcels or 2 km blocks, using the same group draws for both models; 2,000 draws, fixed seed 42. The ratio of resampled group loss sums to property counts preserves equal-property weighting. Intervals are percentile 95% summaries conditional on the fitted models and previously selected winner; they are exploratory, not multiplicity-adjusted tests or independent confirmation of the model ranking.

![Paired validation comparisons](figures/paired_validation_intervals.svg)

- Gas / property: all six competitors have positive observed differences and intervals excluding zero in this exploratory comparison.
- Gas / spatial: LightGBM minus XGBoost = 0.80 MWh/month, interval [-2.60, 3.47]. Random Forest and CatBoost intervals also include zero.
- Electricity / property: XGBoost minus LightGBM = 0.10, interval [-1.20, 1.27].
- Electricity / spatial: Random Forest minus LightGBM = 0.43, interval [-6.45, 5.89]. Linear regression and XGBoost intervals also include zero.
- Spatial validation comprises only 32 target-bearing groups in each target. Adjacent spatial groups and fixed year may remain correlated.

These intervals show why a marginal leaderboard difference is not enough to assert that the selected model is definitively better. Original selection remains fixed; results do not authorize test-set tuning.

## 2. Floor-area quality and intensity-normalized error

The new diagnostic computes equal-property mean absolute error after dividing each month's absolute error (converted to kWh) by its reported floor area in m². It revealed **one eligible property with a reported area of just 0.09290304 m² (one square foot)**. This is implausible for whole-building floor area and requires verification against the source. It contributes 11 electricity months, in the property-holdout training split and the spatial-block validation split; it contributes no gas rows to these splits. The baseline filtered only nonpositive/missing area, so this positive but implausible value passed.

A retrospective sensitivity rule excludes area <1 m² from training/validation, keeping the already established split assignments fixed (no split recalculation). Refit only when training rows change. Compare both original predictions and filtered fits on the same restricted validation records. The threshold is a diagnostic of this discovered reporting anomaly, not a fully validated building-area standard or a new training protocol selected in advance. Verify the source property and other suspicious area/intensity tails before a confirmatory experiment.

![Area sensitivity](figures/area_sensitivity.svg)

For spatial electricity validation, the original LightGBM intensity Macro-MAE is 285.54 kWh/m²/month and falls to 3.20 after excluding the single implausible area (1,767 remaining properties), using the very same fitted model. The raw MWh Macro-MAE changes only from 28.709 to 28.699. Thus the original raw-energy chart remains a reproducible baseline, while the unfiltered area-normalized metric is highly misleading. In the property-electricity split, excluding the eleven affected training rows changes some estimates and moves the exploratory raw-energy ranking narrowly from LightGBM toward XGBoost (19.62 vs 19.56 MWh/month); do not change the original locked model choice or claim new independent test performance.

## 3. Files and reproducibility

- [Paired differences and bootstrap intervals (24 rows)](paired_validation_intervals.csv)
- [Reproduced metric values plus area-normalized mean and median errors (28 rows)](validation_intensity_metrics.csv)
- [Area diagnostic counts](area_audit.csv)
- [Matched validation sensitivity (28 rows)](area_sensitivity.csv)
- [Run metadata](reproduction.json)

From the repository root, with the original package versions (Linux CPU run recorded; alternative platforms can differ):

```powershell
python -m pip install -r requirements-ll84-reproduction.txt
python scripts/ll84_validation_robustness.py --output reports/ll84_pilot/validation_robustness_reproduced --jobs 5
python scripts/plot_ll84_validation_robustness.py --source reports/ll84_pilot/validation_robustness_reproduced --output reports/ll84_pilot/validation_robustness_reproduced/figures
python -m unittest discover -s tests -v
```

All generated directories must be new. No archived figures or raw dataset were replaced. This analysis remains a tabular gas/electricity pilot: no direct HVAC labels, satellite LST, future-year holdout, external validation or intervention results. See [publication-readiness review](../../../docs/ll84-publication-readiness.md).
