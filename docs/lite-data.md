# Lightweight TOM.D pilot data

## Scope and reproducibility

The 17.2 GB TOM.D v1.0 ZIP (Dougherty, 2023; DOI 10.5281/zenodo.7897689;
CC BY 4.0) is archived unchanged. We **propose** a lossless column projection
of the authors' pre-2020 property-disjoint train and validation files for
initial baseline model selection. Their exact presence and schemas still
need verification on the real ZIP. The independent test table is not
read. The workflow retains every row, property identifier, month, both
measured energy outcomes (MWh/month), and the five specified geometry
and location attributes: roof height, construction year, ground elevation,
area, and weather-station distance. Unused columns are excluded from this
pilot view; values are not rounded, imputed, or downsampled during
projection. The existing model quality checks and train-only preprocessing
remain in force.

This is not yet a full multimodal dataset. Monthly weather and derived thermal
attributes (including suitable Landsat summary features) should be retained for
the subsequent climate/thermal comparison after auditing spatial and temporal
join keys, units, and coverage. Raw imagery and auxiliary files are not needed
for the initial geometry/calendar baseline; exclusion from this view does
not mean permanent deletion from the study or from the official archive.
Natural gas consumption is not a direct heating-load label.

## Windows instructions

From the repository root, after `git pull`:

```powershell
py -3.11 scripts/prepare_lite_data.py --list-only
```

This lists CSV/Parquet/Feather members and compressed sizes without downloading
the entire archive **if** the server supports HTTP 206 byte ranges. If it
succeeds and the official split members are present, run:

```powershell
py -3.11 scripts/prepare_lite_data.py --max-download-mib 512
```

The 512 MiB limit is a maximum network payload per invocation, not an estimate
of the actual data volume. A server ignoring ranges or returning HTTP 403
causes the script to stop; it never falls back to a multi-gigabyte download.
If the complete archive is already available locally, use:

```powershell
py -3.11 scripts/prepare_lite_data.py --archive data/raw/tomd_apen.zip
```

By default, successful output is `data/processed/pilot_lite/`
(`train.csv.gz`, `validate.csv.gz`, `manifest.json`). The manifest records
original member names and compressed/uncompressed sizes, CRC32, retained columns,
row counts, output sizes and SHA-256 hashes. The local archive path requires
the published full-archive MD5; range extraction cannot validate that full MD5,
and explicitly records member CRC32 only. CRC32 is an integrity check, not
a cryptographic proof of provenance. Output directories are never overwritten.
If either table is missing or fails a check, the workflow stops without
publishing a partial dataset. Preserve the manifest with the output.

After a successful run:

```powershell
py -3.11 -m pip install -r requirements-model-selection.txt
py -3.11 scripts/select_models.py --lite-dir data/processed/pilot_lite --target naturalgas_mwh --output reports/model_selection/naturalgas_lite_v1
```

The selector rechecks projected files' hashes, columns and row counts. The
existing checks reject property overlap, duplicate property-month records and
invalid time coverage before fitting.

## Live test status (2026-12-25)

The direct official Zenodo request for byte 0 returned HTTP 403 from the
cloud environment. No live archive member listing or actual TOM.D data
projection, size, row count or model result is available. Tests use synthetic
ZIP/CSV fixtures exclusively. The remote code checks the full response length
and bounds and refuses HTTP 200 responses and budget overruns; source and
derived checksums are recorded at runtime. Do not treat test fixtures as
research data. No synthetic data or unverified real rows are committed.

## Proposed manuscript text (Persian)

به‌منظور کاهش حجم داده و هزینه محاسباتی در مرحله مقایسه اولیه مدل‌ها،
پیشنهاد می‌شود از داده‌های TOM.D یک زیرمجموعه جدولی با حفظ شناسه
دارایی، زمان ثبت ماهانه، مقادیر اندازه‌گیری‌شده مصرف گاز و برق و
ویژگی‌های هندسی و مکانی موردنیاز تهیه شود. در این مرحله صرفاً ستون‌های
نامرتبط با هدف مدل پایه کنار گذاشته می‌شوند و هیچ نمونه‌ای بر اساس
عملکرد مدل انتخاب یا حذف نمی‌شود. تفکیک مستقل داده‌های آموزش و
اعتبارسنجی حفظ می‌شود و داده‌های آزمون تا مرحله ارزیابی نهایی مورد
استفاده قرار نمی‌گیرند. داده‌های هواشناسی و ویژگی‌های حرارتیِ استخراج‌شده
پس از کنترل کیفیت و تطبیق مکانی و زمانی، به مرحله مقایسه چندوجهی
افزوده خواهند شد. فایل منبع بدون تغییر نگهداری می‌شود و ابعاد،
حجم و منشأ زیرمجموعه پس از اجرای واقعی ثبت می‌گردد.

Use past tense only after successful real-data execution and confirm the
actual retained variables, date coverage, row counts, size and exclusions.
