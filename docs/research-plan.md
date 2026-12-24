# Proposed research plan (not executed)
1. Audit source files, spatial/temporal coverage, meters, missing values, units, duplicate building-month records, geometry validity, CRS, and thermal product resolution and dates. Confirm actual energy targets and sensor products before naming predictors.
2. Harmonize building footprints, observed energy and measured or/model-derived climate at consistent spatial supports and monthly time steps; preserve provenance and uncertainty. Avoid using imagery acquired after the target prediction date for prospective forecasting.
3. Establish fixed, grouped validation splits: building-disjoint, chronological, and ideally spatially held-out neighborhoods. Keep a final untouched test set; fit preprocessing only on training data.
4. Tabular baseline: simple seasonal or regression benchmark, Random Forest, XGBoost. Compare a weather/building-only baseline to added thermal and microclimate summaries. A CNN branch is a proposal only if adequate actual image tiles are available. Fuse image and tabular features and compare on identical splits; include ablation tests, not merely a model leaderboard.
5. Report MAE, RMSE, R², and equal-building Macro-MAE in consistent energy units; if data permit, report uncertainty intervals by building and performance by season, use, floor area and location. Keep electricity and gas separate where units and availability warrant.
6. Explain predictions with feature attribution and sensitivity analysis; do not treat associations as causal. Validate any demand reduction scenario via physical simulation or observed interventions.
7. Document reproducibility, data limitations, selection criterion, leakage checks, and independent testing. Compare with the original TOM.D paper before declaring novelty.

## Planned targets
Monthly consumption is supported by the source description. Heating load and cooling load are **not confirmed directly measured labels**. Any end-use estimates must be clearly distinguished from observations and validated against separate ground truth or suitable physics-based simulation.
