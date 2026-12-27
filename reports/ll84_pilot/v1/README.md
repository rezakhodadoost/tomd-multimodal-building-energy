# NYC 2023 — building-energy baseline and observed weather pilot

**Dataset:** the real NYC Local Law 84 2023 alternative snapshot (not the original TOM.D archive and not the earlier BDG2 project). The objective is monthly reported whole-property natural-gas consumption and grid-electricity consumption. Gas is a heating-sensitive proxy, not measured space-heating load; grid electricity is not measured cooling load. No equipment efficiency, HVAC end-use, retrofit counterfactual, thermal image, or energy-saving percentage has been established.

## 1. Data audit

The SHA-256 verified 4.9 MiB ZIP contains 404,208 monthly rows and 33,684 annual metadata rows. Exact duplicate rows were removed (3,254 monthly and 438 annual). Conflicting property-month keys and conflicting annual property records were excluded rather than choosing an arbitrary record. The main cohort excludes non-standalone/campus parents, multi-building reporters, invalid/multiple building or parcel IDs, duplicate physical BINs, duplicate parcel associations, nonpositive area, and missing/out-of-bounds locations. Coordinates are reported, not surveyed or independently confirmed. Remaining properties: **14,291**, producing 170,321 joined property-months. Require nonnegative numeric consumption and an explicit `No` reporting-estimation flag (gas-specific for gas, general flag for electricity); reported zeros are retained.

| Target | Eligible property-months | Properties | Zero-valued reported months |
|---|---:|---:|---:|
| Natural gas | 84,385 | 7,045 | 3,723 |
| Grid electricity | 99,319 | 8,283 | 422 |

The energy targets are converted from reported kBtu to MWh using 0.00029307107 MWh/kBtu. Both district steam and onsite renewable electricity are entirely missing in this joined cohort, and are not usable extra targets. The filtered cohort is not representative of every NYC building.

## 2. Fair model selection

The same building/geographic/calendar predictors and fixed train-only preprocessing were used for each model: self-reported area (m² and log area), building age, latitude, longitude, building use category, borough, cyclic month. IDs and energy columns are not model inputs. Two simple baselines (global median and monthly training median energy intensity × floor area) accompany Linear Regression, Random Forest, XGBoost, LightGBM, CatBoost. No hyperparameter search was performed. Predicted negative energy is clipped to zero for metric calculation.

Two distinct scenarios, both same-year rather than future-year forecasting:

- **Property holdout:** grouped by unique physical parcel after conservative deduplication.
- **Spatial block holdout:** approximately 2 km grid groups reserved as entire blocks, not random individual rows. Adjacent training and test blocks may touch; no geographic buffer. Same-year held-out-location generalization, not transfer to unseen cities.

The group split fractions were approximately 70/15/15 by group (actual row/property shares differ). Rank by validation Macro-MAE in MWh per property-month, equal weight per property. Evaluate only the locked validation winner on the held-out test data. Report MAE, RMSE, R², bias, and a 1,000-draw group-bootstrap interval for test Macro-MAE. The intervals reflect sampling variation among held-out groups, not all model/data uncertainties.

## 3. Actual baseline results

| Target / scenario | Validation winner | Validation Macro-MAE | Independent test Macro-MAE (95% group bootstrap) | Test R² |
|---|---|---:|---:|---:|
| Gas / property | Random Forest | 48.68 | 50.73 [43.23, 60.80] | 0.241 |
| Gas / spatial | XGBoost | 54.55 | 52.51 [42.23, 65.06] | 0.262 |
| Grid electricity / property | LightGBM | 19.68 | 22.55 [18.27, 27.47] | 0.700 |
| Grid electricity / spatial | LightGBM | 28.71 | 39.44 [24.64, 56.98] | 0.274 |

Errors are expressed in MWh/month. These results reflect a building/calendar tabular pilot, not validated physical HVAC power. Gas errors and low independent R² warrant caution. Several property-validation gas candidates have negative R², meaning worse squared-error performance than the mean reference. Spatial electricity validation performance also does not transfer cleanly to the held-out blocks. Select models separately by scenario; do not declare a universally best model.

![Validation comparison](validation_comparison.svg)

## 4. Heating-sensitive context (exploratory)

Among 7,020 gas properties reporting all 12 months without the estimated flag, the median across property-specific winter (January, February, December) monthly gas means is **92.77 MWh**, versus **14.80 MWh** in summer (June–August). The median within-property winter-minus-summer difference is **71.92 MWh/month**; 94.44% have higher winter than summer use. These are seasonal patterns of total gas consumption, not separable space heating, energy savings, or installed HVAC system demand. Cooking and hot water may contribute.

The independent NOAA Central Park daily weather snapshot includes all 365 days in 2023, with valid TMAX/TMIN. Calculate approximate HDD/CDD at 18.33°C from daily (TMAX+TMIN)/2. Across the 12 months, the Pearson association between HDD and the median monthly gas intensity (fixed cohort) was 0.985; for CDD and grid electricity intensity it was 0.966. Shared seasonality is a confounder; these are not causal estimates, not building-specific thermal data, and not a prediction of heating load.

![Observed monthly profile](observed_seasonality.svg)
![Weather association](weather_energy_context.svg)

## 5. Weather augmentation — validation only

This explicitly exploratory extension adds observed monthly mean temperature, heating degree-days and cooling degree-days from the same reference station to the existing calendar and building descriptors. Identical split assignments and model hyperparameters are used; independent test predictions were NOT recomputed or used to select the weather-augmented candidates. Examples: spatial gas XGBoost validation Macro-MAE decreases from 54.55 to 54.21 MWh/month (0.61%), while the property gas RF increases from 48.68 to 48.88 (0.41%). The property electricity XGBoost decreases from 19.78 to 19.59 (0.93%), while spatial electricity LightGBM increases from 28.71 to 28.86 (0.53%). Improvements are small and inconsistent. Weather values are shared by all properties in each month, so the calendar may encode much of the same signal; one year cannot establish weather-generalization or isolate thermal/microclimate value.

![Validation ablation](weather_ablation.svg)

## 6. Other results

- [Validation metrics, all 28 target/split/candidate rows](validation_metrics.csv)
- [Metric-specific rankings: Macro-MAE, MAE, RMSE, R² and bias](../metric_comparison/README.md)
- [Test results for the four validation winners](independent_test_metrics.csv)
- [QA and cohort counts](data_audit.json), [split audit](split_audit.json), [model parameters and software](run_metadata.json)
- [Monthly test error](holdout_monthly.csv), [borough-level test error](holdout_borough.csv), [aggregated spatial block error (at least 10 properties)](holdout_spatial_blocks.csv)
- [Permutation importance](validation_permutation_importance.csv) on up to 8,000 sampled validation rows, three permutations per raw feature, row MAE of the estimator's raw predictions (not causal; not an out-of-sample importance estimate)
- [Observed monthly aggregates](observed_monthly.csv), [seasonal proxy](seasonal_proxy.csv)
- [NOAA monthly aggregate](noaa_monthly_weather.csv), [weather/energy context](weather_energy_context.csv), [weather metadata](weather_context.json), [all weather validation metrics](weather_augmented_validation.csv)

![Independent test monthly averages](holdout_monthly.svg)
![Validation permutation importance](validation_feature_importance.svg)
![Spatial holdout gas error grid](gas_spatial_holdout_grid.svg)

## Reproduction

From the repository root, using the checked-in snapshot and dependencies:

```powershell
python -m pip install -r requirements-model-selection.txt
python scripts/run_ll84_pilot.py --output reports/ll84_pilot/reproduction --jobs 5
python scripts/ll84_weather_context.py --output reports/ll84_pilot/reproduction
python scripts/ll84_weather_ablation.py --output reports/ll84_pilot/reproduction --jobs 5
python -m unittest discover -s tests -v
```

All input columns, filtering and split rules are executable. Output files include no individual predictions, property identifiers, or fitted models. Library/hardware versions can alter fitted tree models and wall-clock timings. The original LL84 archive is unchanged. For follow-up, obtain actual building-local thermal imagery, weather over multiple years, and independently validated heating/cooling end-use or simulation data; use a new temporal/spatial holdout before drawing research conclusions or optimizing a physical system.

### References and provenance

- NYC Department of Buildings: [monthly Local Law 84 data](https://data.cityofnewyork.us/d/fvp3-gcb2), [annual metadata](https://data.cityofnewyork.us/d/5zyy-y8am).
- NOAA National Centers for Environmental Information: [Central Park Daily Summaries USW00094728](https://www.ncei.noaa.gov/cdo-web/datasets/GHCND/stations/GHCND%3AUSW00094728/detail); [exact daily CSV query](https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries&stations=USW00094728&startDate=2023-01-01&endDate=2023-12-31&dataTypes=TMAX,TMIN&units=metric&includeAttributes=true&format=csv).
- Dougherty, T., TOM.D dataset, [Zenodo DOI 10.5281/zenodo.7897689](https://doi.org/10.5281/zenodo.7897689); original associated paper [10.1016/j.adapen.2023.100138](https://doi.org/10.1016/j.adapen.2023.100138). Original TOM.D is the separate planned source, not used to generate these metrics.
