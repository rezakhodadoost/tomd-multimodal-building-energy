# NYC Local Law 84 — 2023 tabular pilot (alternative data source)

This is the actual NYC Open Data snapshot obtained on 2026-12-25, not a subset of the TOM.D Zenodo archive. It is intentionally stored separately. No thermal imagery has been added. Observed reference-station weather is supplied separately in `weather/`; real-data model results are in `../../reports/ll84_pilot/v1/`.

## Files
- `NYC_LL84_2023_pilot.zip`: exact 5,093,778-byte archive with two complete selected-column CSVs and provenance notes (SHA-256 `25ef7dc95a5a3b53128430029f650de1f134840c29427c9a5310f4ffd5b8bc21`).
- `monthly_2023_preview.csv` and `metadata_2023_preview.csv`: the first 20 unmodified rows of each CSV, for browsing only. Not modeling samples.

| Table | Rows | Unique property IDs |
| --- | ---: | ---: |
| Monthly consumption | 404,208 | 33,062 |
| Annual property attributes | 33,684 | 33,062 |

Official sources: [NYC Local Law 84 monthly](https://data.cityofnewyork.us/d/fvp3-gcb2), [NYC Local Law 84 annual](https://data.cityofnewyork.us/d/5zyy-y8am). Retrieved with the Socrata API, filtering calendar year 2023 and selecting necessary columns; all filtered rows retained. Units: reported monthly energy in kBtu; reported gross floor area in ft². The grid electricity field is used as the separately reported total electricity field was empty for 2023. Onsite renewables and district steam are retained separately. Gas and grid electricity are not direct HVAC end-use labels.

## Quality notes
- 7,416 repeated property-month keys and 618 repeated annual property keys. Do not join the tables blindly.
- 303,577 monthly rows contain nonnegative numeric gas; 327,700 contain nonnegative numeric grid electricity. These counts are not an accepted cleaned population.
- All 33,062 distinct IDs match between tables; 31,801 distinct IDs have at least one reported coordinate within broad NYC bounds. Coordinate accuracy, campus overlaps, missing data, estimated data flags, and duplicate conflicts still require review.
- A property ID may refer to a campus or multiple buildings.

The proposed next phase is an independently documented, geographically and temporally relevant pilot: audit and select property IDs; add actual Landsat thermal imagery/patches and matched weather data. Do not label this snapshot a multimodal training dataset or combine it with TOM.D splits until methodology is established.

The exact ZIP remains unchanged. The executed quality filters, data audit, and model metrics are documented in [the separate LL84 pilot report](../../reports/ll84_pilot/v1/README.md).
