# Copyright (c) 2026 Yu Junzhan
# SPDX-License-Identifier: MIT
import tempfile
import unittest
from pathlib import Path
from offline import transfer


class TransferTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "Arduino15"
        core = self.data / "packages/esp32"
        version = core / "hardware/esp32/3.0"
        version.mkdir(parents=True)
        for file in ("boards.txt", "platform.txt"):
            (version / file).write_text("example")
        (core / "tools").mkdir()
        (core / "tools/sample").write_bytes(b"abc")
        self.bundle = self.root / "copy"
        transfer(self.data, self.bundle)

    def test_roundtrip(self):
        target = self.root / "new"
        transfer(target, self.bundle, True)
        self.assertEqual((target / "packages/esp32/tools/sample").read_bytes(), b"abc")

    def test_modified(self):
        (self.bundle / "esp32/tools/sample").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            transfer(self.root / "new", self.bundle, True)

    def test_existing(self):
        with self.assertRaises(FileExistsError):
            transfer(self.data, self.bundle, True)

    def test_nested(self):
        with self.assertRaises(ValueError):
            transfer(self.data, self.data / "packages/esp32/backup")
