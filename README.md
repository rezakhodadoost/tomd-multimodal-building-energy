# TOM.D — Multimodal Building Energy Prediction

Private research workspace for a separate study of monthly building energy consumption in New York City using microclimate and remote-sensing data. **Official TOM.D data remain unavailable in this workspace. A distinct NYC LL84 2023 alternative pilot has now been run with real reported energy and observed reference-station weather.** This is not the earlier BDG2 hourly electricity project.

## Research question
Do building-local thermal and microclimate observations add predictive value beyond building attributes and conventional weather summaries, particularly for unseen buildings and future months?

## Source
Thomas Dougherty, TOM.D dataset v1.0, Stanford University, Zenodo (2023), [DOI 10.5281/zenodo.7897689](https://doi.org/10.5281/zenodo.7897689), CC BY 4.0. [Associated article](https://doi.org/10.1016/j.adapen.2023.100138). The source describes building footprints, monthly energy consumption, thermal infrared and NOAA/ERA5 microclimate data. Exact archive contents, units, years, and data coverage require inspection before experimentation.

## Get the original data
The official single ZIP is approximately 17.2 GB; GitHub normal file storage rejects files over 100 MiB. No paid Git LFS enabled. Raw data is stored locally inside this checkout, not committed. Ensure at least 20 GB free for the archive alone and additional disk space before extraction.

Windows PowerShell (Python 3.11+ and curl.exe available):
```powershell
git clone https://github.com/rezakhodadoost/tomd-multimodal-building-energy.git
cd tomd-multimodal-building-energy
py -3.11 scripts/download_data.py
```
Other platforms: `python3 scripts/download_data.py`.

The download script resumes compatible partial transfers, verifies the published MD5, and saves the exact original ZIP to `data/raw/tomd_apen.zip`. If already downloaded manually from [Zenodo](https://zenodo.org/records/7897689), put the ZIP in `data/raw/` and run the same command to verify it. Use `--verify-only` for offline verification. Do not extract data until there is adequate space; no automatic extraction occurs.

Current status: original download could not be completed from the assistant's cloud environment (HTTP 403 on 2026-12-24); the published archive checksum is recorded, but no archive has been verified or uploaded. See [data manifest](data/manifest.json).

## Structure
- `data/`: original archive (local), manifest, intermediate and processed data
- `scripts/`: acquisition and integrity check
- `notebooks/`: future exploratory notebooks
- `src/data/`, `src/features/`, `src/models/`, `src/evaluation/`: official TOM.D scaffolding and separately named LL84 pilot modules
- `configs/`: experiment definitions to be finalized after the data audit
- `reports/figures/`, `reports/tables/`: reserved for official TOM.D; LL84 results are in `reports/ll84_pilot/v1/`
- `docs/research-plan.md`: proposed methodology and safeguards
- `tests/`: downloader integrity tests

No independent heating or cooling load labels are established by monthly whole-building electricity/gas data. Such prediction requires validated end-use labels or independently checked building-energy simulation. Optimization requires a separate validated intervention or simulation, not just predictive accuracy.

## Initial model selection
The executable first-stage comparison is documented in [docs/model-selection.md](docs/model-selection.md). It uses the official author's separate pre-2020 training and validation tables if they exist in the verified ZIP. Five candidate regression algorithms plus a baseline are available; the independent test set is not opened. **No real metric or winner is available until the original data is obtained and the run succeeds.** See [result status](reports/model_selection/README.md).

## Low-bandwidth pilot (optional)
If Zenodo supports byte-range requests on your connection, the lightweight workflow can inspect the official ZIP and selectively retrieve its author train/validation tables. See [docs/lite-data.md](docs/lite-data.md). It preserves all rows in a column projection, logs integrity and sizes and adds a bounded download path. The live cloud range probe returned HTTP 403, so no real subset has been generated or committed.

## Executed alternative pilot — NYC LL84, 2023

[Read the results and methodology](reports/ll84_pilot/v1/README.md).
The source snapshot is the independently sourced 4.9 MiB NYC Open Data archive in
`data/nyc_ll84_2023/`, not an extraction from TOM.D. After conservative quality
filtering the experiments used 84,385 gas property-months and 99,319 grid
electricity property-months. Seven candidates were compared in each of four
target/split scenarios. A locked validation winner was evaluated on independently
held-out properties or spatial blocks. Observed NOAA 2023 Central Park weather
was then used for a descriptive seasonal analysis and a **validation-only**
weather-augmentation comparison; it is not rooftop thermal imagery.

All numerical tables, figures, data audit, split definitions and reproducible
scripts are in the repository. No measured heating/cooling end-use labels or
validated physical optimization results are claimed.

## Exploratory figures and aggregate data
[Eight additional reproducible EDA charts](reports/ll84_pilot/eda/README.md)
document data quality, consumption distributions and intensity, building use,
spatial coverage, weather, the locked independent test and floor-area relationships.
PNG/SVG figures and derived CSV tables are provided. Run
`python scripts/plot_ll84_eda.py --output reports/ll84_pilot/eda_reproduced`
from the repository root to reproduce them without modifying the original results.

## Research readiness and robustness
[Publication-readiness review](docs/ll84-publication-readiness.md) distinguishes available evidence from missing thermal/HVAC and temporal validation. [Validation robustness and area sensitivity](reports/ll84_pilot/validation_robustness_v2/README.md) reproduces the archived validation results and reports paired uncertainty and an exploratory floor-area quality check without changing the original results. [All-metric rank comparison](reports/ll84_pilot/metric_comparison/README.md) provides five metrics for every candidate.
