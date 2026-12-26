# Initial model selection — planned, not a result yet
The official TOM.D source is required. The source authors' [p1.jl](https://github.com/trdougherty/tom.d/blob/master/p1.jl#L1711-L1976) produces separate property-level train/validation/test tables under `p1_o/`. The stage pulls only train and validation from the checksum-verified archive if these members are present; the ZIP listing has not yet been verified locally. If they are absent or their schema differs, audit the original archive rather than fabricating data.

## Target
The primary proposed pilot is measured monthly natural-gas consumption (`naturalgas_mwh`); optionally run the electricity endpoint separately. Gas use may also include non-heating end uses. It is not a measured heating-load target. Neither cooling-load prediction nor physical optimization is implemented.

## Fair comparison
Fixed train/validation properties, no property overlap or duplicate property-month rows, dates before 2020, same numeric building and calendar features, valid nonnegative measured outcomes, train-only preprocessing, common set of validation records. The test table is not loaded. This is a geometry/calendar-only baseline, preceding the climate and multimodal stage. A median-only reference, linear regression, RF, XGBoost, LightGBM and CatBoost are compared. Rank by equal-property Macro-MAE (one weight per property); also report row MAE, RMSE and R². Neither a validation winner nor a negative R² alone establishes generalization. A later model selection including thermal and weather features may change the ranking.

## Run
From the repository root, after obtaining the official ZIP:
```powershell
py -3.11 -m pip install -r requirements-model-selection.txt
py -3.11 scripts/select_models.py --target naturalgas_mwh --output reports/model_selection/naturalgas_v1
```
For electricity:
```powershell
py -3.11 scripts/select_models.py --target electricity_mwh --output reports/model_selection/electricity_v1
```
Output is only generated after all candidates finish: validation_metrics.csv, model_comparison.png and run_metadata.json (data provenance, audit, predictor list, parameters, package versions). Existing folders are never overwritten. There are no real model comparison numbers yet; synthetic fixtures in tests verify implementation only. No raw energy rows or trained model binaries are published.

An optional lightweight input route is documented in [lite-data.md](lite-data.md). The selector accepts `--lite-dir data/processed/pilot_lite` in place of the complete archive and records the applicable integrity level (full archive checksum vs. remote member CRC32). Real data remain pending.

## Separate executed NYC LL84 alternative

The official TOM.D workflow above remains pending. The 2023 alternative snapshot has its own real-data experiments, scripts, split protocol, and reports: [LL84 pilot results](../reports/ll84_pilot/v1/README.md). Do not combine their metrics or label the alternative as TOM.D.
