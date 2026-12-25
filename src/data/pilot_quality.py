"""Validate the evidence and prevent overlap before fitting any candidate."""
import numpy as np
import pandas as pd

from src.data.pilot_input import BASE_FEATURES, DATE, ID


def clean_split(frame, target, split):
    frame = frame.copy()
    frame[ID] = frame[ID].astype("string").str.strip()
    if frame[ID].isna().any() or frame[ID].eq("").any():
        raise ValueError(f"{split}: missing property identifiers")
    frame[DATE] = pd.to_datetime(frame[DATE], errors="raise").dt.to_period("M").dt.to_timestamp()
    if frame[DATE].isna().any():
        raise ValueError(f"{split}: missing date")
    if frame.duplicated([ID, DATE]).any():
        raise ValueError(f"{split}: duplicate property-month rows; audit parcel/property joins.")
    frame[target] = pd.to_numeric(frame[target], errors="coerce")
    valid = np.isfinite(frame[target]) & frame[target].ge(0)
    count = int((~valid).sum())
    frame = frame.loc[valid].copy()
    if frame.empty:
        raise ValueError(f"{split}: no valid measured outcomes")
    for col in BASE_FEATURES:
        frame[col] = pd.to_numeric(frame[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
    return frame, {"rows": len(frame), "properties": frame[ID].nunique(), "invalid_targets_removed": count,
                   "first_month": frame[DATE].min().strftime("%Y-%m"),
                   "last_month": frame[DATE].max().strftime("%Y-%m")}


def prepare_splits(train, valid, target):
    train, train_audit = clean_split(train, target, "train")
    valid, valid_audit = clean_split(valid, target, "validation")
    overlap = set(train[ID]) & set(valid[ID])
    if overlap:
        raise ValueError(f"Train/validation property overlap: {len(overlap)}. Stop and audit.")
    if max(train[DATE].max(), valid[DATE].max()) >= pd.Timestamp("2020-01-01"):
        raise ValueError("Pilot uses the authors' pre-2020 train/validation only.")
    if train[target].nunique() < 2 or valid[target].nunique() < 2:
        raise ValueError("Too little target variation for a meaningful comparison.")
    if train[ID].nunique() < 2 or valid[ID].nunique() < 2:
        raise ValueError("At least two independent properties per split are required.")
    missing = [c for c in BASE_FEATURES if train[c].isna().all()]
    if missing:
        raise ValueError(f"Training features entirely missing: {missing}")
    return train, valid, {"train": train_audit, "validation": valid_audit}
