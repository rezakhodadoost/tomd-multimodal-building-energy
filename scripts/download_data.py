"""Download the pinned TOM.D archive, with resume and integrity verification."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def md5_file(path: Path) -> str:
    digest = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify(path: Path, expected: str) -> bool:
    return path.is_file() and md5_file(path) == expected.lower()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    entry = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))["files"][0]
    target = ROOT / entry["relative_path"]
    expected = entry["md5"]
    if target.exists():
        if verify(target, expected):
            print(f"Verified: {target}")
            return 0
        print(f"Checksum mismatch: {target}. Move the invalid file aside before retrying.", file=sys.stderr)
        return 2
    if args.verify_only:
        print(f"File not found: {target}", file=sys.stderr)
        return 2
    target.parent.mkdir(parents=True, exist_ok=True)
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        print("curl is required. Alternatively download the ZIP manually from Zenodo.", file=sys.stderr)
        return 2
    partial = target.with_suffix(target.suffix + ".part")
    if partial.exists() and verify(partial, expected):
        partial.replace(target)
        print(f"Verified: {target}")
        return 0
    existing = partial.stat().st_size if partial.exists() else 0
    # Size is rounded in the public record; use a conservative free-space budget.
    if shutil.disk_usage(target.parent).free + existing < 20_000_000_000:
        print("Insufficient disk space: reserve at least 20 GB for the archive.", file=sys.stderr)
        return 2
    cmd = [curl, "--fail", "--location", "--proto", "=https",
           "--continue-at", "-", "--output", str(partial), entry["url"]]
    result = subprocess.run(cmd, check=False)
    if result.returncode:
        print("Download incomplete. Retry later to resume, or use the official manual download.", file=sys.stderr)
        return result.returncode
    if not verify(partial, expected):
        print(f"Checksum mismatch: {partial}. Do not use this file; move it aside before retrying.", file=sys.stderr)
        return 2
    partial.replace(target)
    print(f"Verified: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
