"""Create a minimal, lossless column projection of the two author pilot splits."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from src.data.pilot_input import BASE_FEATURES, DATE, ID, TARGETS, member_name

COLUMNS = [ID, DATE, *TARGETS, *BASE_FEATURES]
SPLITS = ("train.csv", "validate.csv")
DOI = "10.5281/zenodo.7897689"


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def project_split(archive: ZipFile, name, output):
    member = archive.getinfo(member_name(archive, name))
    total_rows = 0
    with archive.open(member) as binary, io.TextIOWrapper(binary, encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        header = next(reader, None)
        if not header or len(header) != len(set(header)):
            raise ValueError(f"{name}: missing or duplicate CSV headers.")
        missing = set(COLUMNS) - set(header)
        if missing:
            raise ValueError(f"{name}: absent required columns: {sorted(missing)}")
        indexes = [header.index(col) for col in COLUMNS]
        with output.open("wb") as file, gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as compressed, io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(COLUMNS)
            for row in reader:
                if len(row) != len(header):
                    raise ValueError(f"{name}: CSV record {total_rows+2} has wrong field count.")
                writer.writerow([row[i] for i in indexes])
                total_rows += 1
    # Reading to EOF makes zipfile verify the member CRC against its directory entry.
    if not total_rows:
        raise ValueError(f"{name}: empty table.")
    return {"source_member": member.filename, "source_crc32": f"{member.CRC:08x}",
            "source_compressed_bytes": member.compress_size, "source_uncompressed_bytes": member.file_size,
            "original_columns": len(header), "retained_columns": COLUMNS, "rows": total_rows,
            "filename": output.name, "bytes": output.stat().st_size, "sha256": sha256_file(output)}


def read_lite_tables(directory, target, expected_md5):
    if target not in TARGETS:
        raise ValueError("Invalid measured energy target.")
    directory = Path(directory)
    meta = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if meta.get("source_doi") != DOI or meta.get("published_archive_md5") != expected_md5:
        raise ValueError("Unexpected official source provenance.")
    if meta.get("integrity") not in {"full_archive_md5_and_member_crc32", "remote_range_member_crc32_only"}:
        raise ValueError("Unrecognized source integrity level.")
    if set(meta.get("members", {})) != set(SPLITS) or meta.get("independent_test_opened") is not False:
        raise ValueError("Expected only the author train/validation splits.")
    tables = []
    for name in SPLITS:
        item = meta["members"][name]
        file = directory / (name + ".gz")
        if item.get("filename") != file.name or item.get("sha256") != sha256_file(file):
            raise ValueError(f"Lightweight file checksum mismatch: {name}")
        table = pd.read_csv(file, dtype={ID: "string"})
        if list(table.columns) != COLUMNS or len(table) != item.get("rows"):
            raise ValueError(f"Unexpected lightweight schema/row count: {name}")
        tables.append(table[[ID, DATE, target, *BASE_FEATURES]])
    return (*tables, meta)
