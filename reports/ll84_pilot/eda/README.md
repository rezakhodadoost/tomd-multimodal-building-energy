# Exploratory analysis — NYC building energy, 2023

Eight additional charts generated from the existing real LL84 data archive and NOAA Central Park observations, with the independent-test results from the [executed pilot](../v1/README.md). Together with the seven figures in that report, this provides 15 charts. These are aggregate outputs; no individual property identifiers or raw predictions are published in this directory.

The input snapshot checksum and cohort counts are verified when the script runs: 404,208 monthly source rows, 33,684 annual metadata rows, 14,291 eligible standalone properties, 170,321 joined property-months, 84,385 valid gas records and 99,319 valid grid-electricity records. Targets overlap. See [data audit](../v1/data_audit.json).

| Figure | Purpose |
| --- | --- |
| [01 Data quality](figures/01_data_quality.png) | Counts before and after the conservative quality filters. |
| [02 Energy distributions](figures/02_energy_distribution.png) | Positive monthly energy on a log scale; zero counts explicitly reported. |
| [03 Monthly intensity](figures/03_monthly_intensity.png) | Median and interquartile range among complete 12-month reporters. |
| [04 Building use](figures/04_building_use.png) | Property-mean energy intensity by major use categories. |
| [05 Spatial coverage](figures/05_spatial_coverage.png) | Property counts in approximate 2 km cells. |
| [06 Weather and degree days](figures/06_weather_degree_days.png) | Monthly temperature, heating/cooling degree days; NOAA daily data. |
| [07 Independent test](figures/07_independent_test.png) | Locked validation winners and independent-test Macro-MAE intervals and R². |
| [08 Area and energy](figures/08_area_energy.png) | Relationship between floor area and positive mean reported use. |

Every chart is available as PNG and editable vector SVG. [Tables](tables/) contain the corresponding derived aggregate data for monthly intensity, building use and spatial coverage. The audit, weather observations and independent-test metrics are available in the original pilot report. The seven original plots are linked there; they have not been duplicated or recalculated.

![Monthly energy intensity](figures/03_monthly_intensity.png)

![Independent test results](figures/07_independent_test.png)

## Reproduction

From the repository root:

```powershell
python -m pip install -r requirements-model-selection.txt
python scripts/plot_ll84_eda.py --output reports/ll84_pilot/eda_reproduced
```

Choose a fresh output directory so existing outputs are not overwritten. The script re-reads the checksum-verified LL84 and NOAA snapshots, verifies the same cohort counts as the archived pilot audit, and uses the frozen independent-test metrics rather than fitting or selecting new models. The raw input data and model evaluation remain unchanged; image bytes may differ across Matplotlib versions and environments.

**Interpretation:** observed whole-property gas and grid electricity are not measured heating or cooling end-use loads. Thermal/LST imagery, building-local microclimate and validated HVAC end-use labels have not yet been integrated. The LL84 pilot is distinct from the original TOM.D archive.
