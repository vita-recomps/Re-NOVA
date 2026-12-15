"""Synthetic tests for the local AIF atlas metadata generator."""
import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "tools" / "button-atlases.py"
spec = importlib.util.spec_from_file_location("button_atlases", MODULE)
atlases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(atlases)


def fake_aif(width, height, fill=0):
    data = bytearray(0x1E0 + width * height)
    data[:4] = data[0x24:0x28] = b" FIA"
    data[0x2C:0x30] = b"ATIV"
    data[0x80:0x85] = b"Xgmip"
    data[0x180:0x184] = b"rdda"
    struct.pack_into("<HH", data, 0xA8, width, height)
    struct.pack_into("<I", data, 0x1A0, width * height)
    data[0x1E0:] = bytes([fill]) * (width * height)
    return data


class ButtonAtlasTests(unittest.TestCase):
    def test_hash_and_aif_level(self):
        self.assertEqual(atlases.fnv1a64(b"hello"), 0xA430D84680AABD0B)
        data = fake_aif(8, 4, 17)
        self.assertEqual(atlases.aif_level(data, (8, 4)), bytes([17]) * 32)
        for bad in (data[:100], bytes(len(data)), data[:-1]):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                atlases.aif_level(bad, (8, 4))
        with self.assertRaises(ValueError):
            atlases.aif_level(data, (4, 8))

    def test_collect_deduplicates_patch_and_retains_changed_atlas(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, patch_file = Path(tmp) / "base", Path(tmp) / "patch"
            entries = {}
            for path, fill in ((base, 1), (patch_file, 2)):
                rows = []
                with path.open("wb") as out:
                    for name, (w, h, _) in atlases.ATLASES.items():
                        payload = fake_aif(w, h, fill if name == "ui_field.aif" else 0)
                        rows.append(dict(name=name, offset=out.tell(), size=len(payload)))
                        out.write(payload)
                entries[path] = rows
            with patch.object(atlases.lscpk, "files", side_effect=lambda p: ({}, entries[p])):
                result = atlases.collect([("base", base), ("patch", patch_file)])
            self.assertEqual(len(result), 3)
            self.assertEqual([row[3] for row in result],
                             ["tex_nova_ui_common.aif", "ui_field.aif", "ui_field.aif"])
            rendered = atlases.render(result)
            self.assertIn("{ Symbol::Square, 10, 344, 8, 8, false, true }", rendered)
            self.assertIn("}, false },", rendered)

    def test_missing_base_and_invalid_box_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty"
            path.write_bytes(b"")
            with patch.object(atlases.lscpk, "files", return_value=({}, [])):
                with self.assertRaisesRegex(ValueError, "missing"):
                    atlases.collect([("base", path)])
        with self.assertRaisesRegex(ValueError, "invalid button box"):
            atlases.render([(1, 4, 4, "bad", "base", [("L", 3, 0, 2, 1)])])


if __name__ == "__main__":
    unittest.main()
