# Publication-readiness review — NYC 2023 LL84 pilot

## Scope and status

This is a research baseline using the verified NYC Local Law 84 and NOAA snapshots. It is not a completed multimodal heating/cooling study, and no journal's editorial decision is guaranteed. Preserve the archived v1 results, including the independent test table, without choosing new models or features from it.

| Claim or requirement | Current evidence | Status |
|---|---|---|
| Actual energy observations | Reported monthly property-level natural gas and grid electricity; estimated/unknown flags excluded | Available; reporting accuracy is not independently audited |
| Building data and provenance | 14,291 eligible standalone properties, conservative identifier/parcel deduplication, 2023; preprocessed target-specific cohorts | Available |
| Fair fixed-model baseline | Seven candidates, group/property and approximate 2 km spatial holdout, train-only preprocessing, Macro-MAE chosen on validation | Available; no comprehensive hyperparameter tuning |
| Independent held-out locations in NYC | Four original locked validation winners, held-out property/blocks; group bootstrap intervals | Available; same year/city only |
| Metric sensitivity | Five metrics with 28 candidate rows, directional ranks and real values | Available |
| Weather ablation | Central Park daily TMAX/TMIN and derived monthly HDD/CDD; exploratory validation only | Available; shared calendar confounding remains |
| Ground-measured heating and cooling end uses | Total gas and electricity are proxies, no HVAC-specific labels | Missing |
| Thermal satellite / building-scale microclimate | No verified Landsat LST or thermal image features in baseline; original TOM.D archive not used | Missing |
| Temporal transfer and climate diversity | Only 2023, only NYC | Missing |
| Causal/optimization claim | No intervention, equipment parameters, validated simulation or counterfactual | Missing |
| Author verification and journal requirements | Authors need to reproduce, verify interpretations, citations, data licensing, contribution and disclosure statements | Pending |

## Recommended research sequence

1. **Define the defensible target.** For the present study use monthly reported gas and grid electricity (heating-/cooling-sensitive proxies) throughout title, abstract, tables and discussion. Direct HVAC end uses require validated metered labels or explicitly documented simulations. Never relabel existing targets.
2. **Obtain genuine thermal observations.** Acquire matching 2023 building footprints keyed by verified BIN, Landsat 8/9 Collection 2 Level-2 surface temperature imagery and QA masks. Record product IDs, acquisition timestamps, scale/offset, units, cloud/quality coverage, footprint and buffer geometry, effective thermal resolution and missing observations. A nominal output pixel size is not independently resolved rooftop temperature. Do not equate LST with indoor temperature or energy use.
3. **Construct matched ablation cohorts.** Keep identical records/splits and model budgets for building/calendar, + weather, + thermal, and + weather + thermal. Compare on matched cases, disclose missingness and selection effects. No invented satellite features; CNN only with genuine imagery, appropriate spatial sampling and sufficient training data.
4. **Freeze validation design before the final experiment.** Reserve a new untouched time period and/or external area. Use grouped/nested model selection with equal search budget and geographically buffered sensitivity tests; make sure no building, overlapping patch, or group of spatially correlated inputs leaks across splits. Test only after freezing model and features. Existing 2023 holdout results have been examined and cannot serve as a fresh final test for the changed method.
5. **Report uncertainty and practical consequences.** Compare MAE, equal-property Macro-MAE, RMSE, R² and signed bias; include area-normalized errors (kWh/m²-month), subgroup/coverage diagnostics and paired group-resampling differences. Rank order does not imply statistical significance; report uncertainty, post-selection limitations and multiplicity. Physical energy savings need actual intervention validation or a calibrated energy simulation and uncertainty.
6. **Finalize the paper and code package.** Verify every figure against its table and commit. Report data access, versions, seeds, split rules, exclusion counts, model settings and hardware; preserve reproducibility scripts and cite original data providers. Review actual journal author instructions and disclose how generative AI assisted coding/analysis/writing. Do not add a false declaration of manual-only work or list an AI as an author.

## Existing evidence

- [Archived v1 baseline and limitations](../reports/ll84_pilot/v1/README.md)
- [Data exploration figures](../reports/ll84_pilot/eda/README.md)
- [Metric-specific rankings](../reports/ll84_pilot/metric_comparison/README.md)
- [Source dataset documentation](../data/nyc_ll84_2023/README.md)
- [Recorded model versions and settings](../reports/ll84_pilot/v1/run_metadata.json)
- [Reproduction package pins](../requirements-ll84-reproduction.txt) list direct packages, not every transitive/platform dependency; do not promise bitwise model equivalence.

## Data attribution and author review

The actual pilot sources are NYC Department of Buildings [monthly LL84](https://data.cityofnewyork.us/d/fvp3-gcb2), [annual LL84 metadata](https://data.cityofnewyork.us/d/5zyy-y8am), and NOAA NCEI station USW00094728. The proposed [TOM.D archive](https://doi.org/10.5281/zenodo.7897689) is a separate source and must not be cited as having been used in the pilot. Review the primary source terms before external redistribution or publication. Author contributions, conflicts, funding and AI disclosure must reflect what actually happened and be approved by the authors.

Suggested title for the **pilot as it stands**: *Spatial validation and metric sensitivity of monthly building energy prediction in New York City: a 2023 tabular baseline*. Do not use a title implying validated thermal-image fusion or measured HVAC loads until those experiments are performed.

## Additional audit results (post-hoc validation only)

[Validation robustness](../reports/ll84_pilot/validation_robustness_v2/README.md) independently reproduced 140 archived metric values, quantified 24 paired group-bootstrap intervals, and identified a one-square-foot floor-area anomaly. A matched exploratory exclusion/refit showed large sensitivity in intensity-normalized electricity estimates; retain the raw-energy v1 results as archived, explicitly acknowledge the area-quality issue and repeat the corrected protocol with a new untouched final test after source verification. No existing results or figures were overwritten.
