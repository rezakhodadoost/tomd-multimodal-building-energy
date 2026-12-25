"""Tests use generated tiny ZIP fixtures, not TOM.D scientific data."""
import argparse
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from scripts.prepare_lite_data import run
from src.data.lite_data import COLUMNS, DOI, project_split, read_lite_tables
from src.data.range_zip import RangeReader

MD5 = "fixture-test-only"


class Response(io.BytesIO):
    def __init__(self, value, status, headers):
        super().__init__(value)
        self.status = status
        self.headers = headers

    def geturl(self):
        return "https://example.test/fixture.zip"


def zip_fixture():
    file = io.BytesIO()
    with ZipFile(file, "w", ZIP_DEFLATED) as archive:
        for index, name in enumerate(("train.csv", "validate.csv")):
            content = ",".join(COLUMNS + ["unused"]) + "\n"
            content += f"{index+1:03},2019-01-01,2.1,3.8,15,1990,20,100,5,exclude-me\n"
            archive.writestr("source/p1_o/" + name, content)
        archive.writestr("source/p1_o/test.csv", "never read this")
    return file.getvalue()


class LiteTests(unittest.TestCase):
    def fake_ranges(self, payload):
        def answer(request, timeout):
            low, high = map(int, request.get_header("Range")[6:].split("-"))
            return Response(payload[low:high+1], 206, {
                "Content-Range": f"bytes {low}-{high}/{len(payload)}", "ETag": '"abc"'
            })
        return answer

    def test_selective_projection_and_loader(self):
        payload = zip_fixture()
        with tempfile.TemporaryDirectory() as temp, patch("src.data.range_zip.urlopen", side_effect=self.fake_ranges(payload)):
            dest = Path(temp) / "lite"
            args = argparse.Namespace(list_only=False, output=dest, archive=None)
            with RangeReader("https://example.test/fixture.zip", max_bytes=20000, block_size=128) as remote, io.BufferedReader(remote) as buffer, ZipFile(buffer) as archive:
                run(archive, args, {"url": "https://example.test/fixture.zip", "md5": MD5}, remote)
            train, valid, meta = read_lite_tables(dest, "naturalgas_mwh", MD5)
            self.assertEqual(list(train["Property Id"]), ["001"])
            self.assertEqual(list(valid["Property Id"]), ["002"])
            self.assertEqual(train["naturalgas_mwh"].iloc[0], 2.1)
            self.assertNotIn("unused", train.columns)
            self.assertFalse(meta["independent_test_opened"])
            self.assertEqual(meta["integrity"], "remote_range_member_crc32_only")
            self.assertEqual(meta["members"]["train.csv"]["rows"], 1)
            with (dest / "train.csv.gz").open("ab") as out:
                out.write(b"altered")
            with self.assertRaisesRegex(ValueError, "checksum"):
                read_lite_tables(dest, "naturalgas_mwh", MD5)

    def test_http_200_refused(self):
        with patch("src.data.range_zip.urlopen", return_value=Response(b"full archive", 200, {})):
            with self.assertRaisesRegex(ValueError, "Expected HTTP 206"):
                RangeReader("https://example.test/fixture.zip", max_bytes=100)

    def test_budget_refused(self):
        with patch("src.data.range_zip.urlopen", side_effect=self.fake_ranges(zip_fixture())):
            with RangeReader("https://example.test/fixture.zip", max_bytes=1, block_size=8) as reader:
                with self.assertRaisesRegex(ValueError, "budget"):
                    reader.read(2)

    def test_invalid_content_range_refused(self):
        with patch("src.data.range_zip.urlopen", return_value=Response(b"x", 206, {"Content-Range":"bytes 1-1/20"})):
            with self.assertRaisesRegex(ValueError, "bounds"):
                RangeReader("https://example.test/fixture.zip", max_bytes=100)

    def test_missing_columns_fails_without_output(self):
        with tempfile.TemporaryDirectory() as temp, ZipFile(io.BytesIO(zip_fixture())) as archive:
            with self.assertRaises(ValueError):
                project_split(archive, "not-a-split.csv", Path(temp) / "missing.gz")
            self.assertFalse((Path(temp) / "missing.gz").exists())

if __name__ == "__main__":
    unittest.main()
