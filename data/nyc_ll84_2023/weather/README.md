# Observed Central Park weather (separate supplementary source)

Official NOAA NCEI Daily Summaries, station [USW00094728, NY City Central Park](https://www.ncei.noaa.gov/cdo-web/datasets/GHCND/stations/GHCND%3AUSW00094728/detail).
Retrieved 2026-12-26 via the [NCEI CSV query](https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries&stations=USW00094728&startDate=2023-01-01&endDate=2023-12-31&dataTypes=TMAX,TMIN&units=metric&includeAttributes=true&format=csv).
All 365 original daily rows, TMAX/TMIN in °C with quality/measurement/source attributes retained.
SHA-256: `0f113bbc803d563a71c1d323693f2215b62e5e26a3a8ab90faca28c3d7336a3a`.

Reference station only; it is **not** per-building microclimate or remote-sensing thermal imagery. Degree days calculated from (TMAX+TMIN)/2, 65°F (=18.333°C) reference temperature. These derived HDD/CDD may differ from NOAA's official degree-day products. The descriptive comparison uses 12 monthly observations and a fixed cohort of complete property reporters. Weather is not included in the tabular candidate selection; one shared station in a single year cannot establish out-of-year weather generalization.
