"""Inspect or project official TOM.D pilot tables without downloading all imagery."""
import argparse
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.error import URLError
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.download_data import verify
from src.data.lite_data import DOI, SPLITS, project_split
from src.data.range_zip import RangeReader


def run(archive, args, entry, remote=None):
    if args.list_only:
        for item in archive.infolist():
            if not item.is_dir() and item.filename.lower().endswith((".csv", ".parquet", ".feather")):
                print(f"{item.compress_size / 1024**2:10.2f} MiB compressed  {item.filename}")
        if remote:
            print(f"Payload transferred: {remote.transferred / 1024**2:.2f} MiB")
        return
    target = args.output.resolve()
    if target.exists():
        raise ValueError("Output directory already exists; choose a fresh name.")
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".tomd-lite-", dir=target.parent))
    try:
        members = {name: project_split(archive, name, stage / (name + ".gz")) for name in SPLITS}
        metadata = {
            "source_doi": DOI, "source_url": entry["url"],
            "published_archive_md5": entry["md5"],
            "integrity": "remote_range_member_crc32_only" if remote else "full_archive_md5_and_member_crc32",
            "source_archive_bytes": remote.size if remote else args.archive.stat().st_size,
            "network_payload_bytes": remote.transferred if remote else 0,
            "source_etag": remote.etag if remote else None,
            "independent_test_opened": False, "member_selection": "author train and validation only",
            "projection": "retain all rows and original cells in explicitly selected columns",
            "scope": "geometry/calendar pilot, measured monthly natural gas/electricity; no climate or thermal claim",
            "members": members,
        }
        (stage / "manifest.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        stage.rename(target)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    print(json.dumps(metadata, indent=2))
    print(f"Prepared {sum(x['bytes'] for x in members.values()) / 1024**2:.2f} MiB at {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Local original ZIP (verified before use); omit for HTTPS range mode")
    parser.add_argument("--list-only", action="store_true", help="List archive CSV/Parquet/Feather members and compressed sizes")
    parser.add_argument("--output", type=Path, default=ROOT / "data/processed/pilot_lite")
    parser.add_argument("--max-download-mib", type=int, default=512)
    args = parser.parse_args()
    entry = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))["files"][0]
    try:
        if args.archive:
            if not verify(args.archive, entry["md5"]):
                raise ValueError("Local archive failed the published MD5 check.")
            with ZipFile(args.archive) as archive:
                run(archive, args, entry)
        else:
            if args.max_download_mib < 1:
                raise ValueError("Download budget must be positive.")
            with RangeReader(entry["url"], args.max_download_mib * 1024**2) as remote, io.BufferedReader(remote) as buffer, ZipFile(buffer) as archive:
                run(archive, args, entry, remote)
    except (OSError, ValueError, UnicodeError, BadZipFile, URLError) as exc:
        print(f"Stopped: {exc}. Original data was not modified; no full download attempted.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
