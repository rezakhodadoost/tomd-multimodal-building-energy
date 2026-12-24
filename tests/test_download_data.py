import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.download_data import verify


class IntegrityTests(unittest.TestCase):
    def test_exact_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            path.write_bytes(b"synthetic test only")
            expected = hashlib.md5(b"synthetic test only", usedforsecurity=False).hexdigest()
            self.assertTrue(verify(path, expected))
            path.write_bytes(b"changed")
            self.assertFalse(verify(path, expected))
            self.assertFalse(verify(path.with_name("missing.zip"), expected))


if __name__ == "__main__":
    unittest.main()
