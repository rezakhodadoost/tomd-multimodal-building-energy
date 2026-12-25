"""Read the authors' precomputed train/validation tables from the source ZIP."""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import pandas as pd

ID = "Property Id"
DATE = "date"
TARGETS = ("naturalgas_mwh", "electricity_mwh")
BASE_FEATURES = ("heightroof", "cnstrct_yr", "groundelev", "area",
                 "weather_station_distance")


def member_name(archive: ZipFile, name: str) -> str:
    matches = [
        item.filename for item in archive.infolist()
        if not item.is_dir()
        and PurePosixPath(item.filename.replace("\\", "/")).parts[-2:] == ("p1_o", name)
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one p1_o/{name}, found {len(matches)}. Audit ZIP members first.")
    return matches[0]


def read_split(archive: ZipFile, name: str, target: str) -> pd.DataFrame:
    required = [ID, DATE, target, *BASE_FEATURES]
    with archive.open(member_name(archive, name)) as source:
        frame = pd.read_csv(source, usecols=required, dtype={ID: "string"})
    return frame


def read_pilot_tables(archive_path: Path, target: str):
    if target not in TARGETS:
        raise ValueError("Select measured natural gas or electricity consumption (MWh).")
    with ZipFile(archive_path) as archive:
        # Never read the independent test table during model selection.
        train = read_split(archive, "train.csv", target)
        valid = read_split(archive, "validate.csv", target)
    return train, valid
