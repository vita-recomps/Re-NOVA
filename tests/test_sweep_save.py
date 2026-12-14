"""Synthetic-only tests for tools/sweep-save.py; no private fixture data."""
import importlib.util
import argparse
import struct
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "tools" / "sweep-save.py"
spec = importlib.util.spec_from_file_location("sweep_save", MODULE)
sweep_save = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sweep_save)


class SweepSaveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source = root / "fixture"
        self.source.mkdir()
        data = bytearray(sweep_save.SAVE_SIZE)
        struct.pack_into("<I", data, 0, sweep_save.HEADER_SIZE)
        struct.pack_into("<I", data, sweep_save.QUEST_COUNT_OFFSET, 1)
        struct.pack_into("<II", data, sweep_save.QUEST_OFFSET, 10020, 4)
        struct.pack_into("<I", data, sweep_save.HUNTER_LEVEL_OFFSET, 12)
        struct.pack_into("<H", data, sweep_save.INVENTORY_COUNT_OFFSET - 2, 200)
        data[sweep_save.FLAGS_OFFSET] = 0x80
        struct.pack_into("<HH", data, sweep_save.STORAGE_META_OFFSET, 2000, 0)
        (self.source / "savedata0.bin").write_bytes(data)
        for name in sweep_save.FILES[1:]:
            (self.source / name).write_bytes((name + " synthetic").encode())
        self.original = {name: (self.source / name).read_bytes() for name in sweep_save.FILES}

    def test_round_trip_edits_and_preserves_original(self):
        dest = Path(self.temp.name) / "edited"
        self.assertEqual(sweep_save.main([
            str(self.source), str(dest), "--step", "9090090", "--hunter-level", "150",
            "--energy", "12345", "--quest", "10020", "--quest", "20010:3",
            "--flag", "1", "--flag", "1343",
            "--material", "0x1234:17",
        ]), 0)
        data = (dest / "savedata0.bin").read_bytes()
        self.assertEqual(len(data), sweep_save.SAVE_SIZE)
        self.assertEqual(struct.unpack_from("<I", data)[0] & 0xFFFFF, sweep_save.HEADER_SIZE)
        self.assertEqual(struct.unpack_from("<I", data, sweep_save.PROGRESS_OFFSET)[0], 9090090)
        self.assertEqual(struct.unpack_from("<I", data, sweep_save.HUNTER_LEVEL_OFFSET)[0], 150)
        self.assertEqual(struct.unpack_from("<I", data, sweep_save.ENERGY_OFFSET)[0], 12345)
        self.assertEqual(struct.unpack_from("<I", data, sweep_save.QUEST_COUNT_OFFSET)[0], 2)
        self.assertEqual(struct.unpack_from("<II", data, sweep_save.QUEST_OFFSET), (10020, 4))
        self.assertEqual(struct.unpack_from("<II", data, sweep_save.QUEST_OFFSET + 8), (20010, 3))
        self.assertTrue(data[sweep_save.FLAGS_OFFSET] & 2)
        self.assertTrue(data[sweep_save.FLAGS_OFFSET + 167] & 0x80)
        material = sweep_save.STORAGE_OFFSET
        self.assertEqual(struct.unpack_from("<IHHIHH", data, material),
                         (10001, 3, 3, 0x1234 << 16, 0, 17))
        self.assertEqual(struct.unpack_from("<HH", data, sweep_save.STORAGE_META_OFFSET),
                         (2000, 1))
        for name in sweep_save.FILES:
            self.assertEqual((self.source / name).read_bytes(), self.original[name])
            self.assertTrue((dest / name).is_file())
        self.assertEqual((dest / "system.bin").read_bytes(), self.original["system.bin"])

    def test_refuses_existing_destination_without_mutation(self):
        dest = Path(self.temp.name) / "occupied"
        dest.mkdir()
        marker = dest / "keep"
        marker.write_text("keep")
        with self.assertRaisesRegex(ValueError, "already exists"):
            sweep_save.main([str(self.source), str(dest)])
        self.assertEqual(marker.read_text(), "keep")

    def test_refuses_invalid_source_saves(self):
        (self.source / "savedata0.bin").write_bytes(b"short")
        with self.assertRaisesRegex(ValueError, "exactly 569108"):
            sweep_save.load_save(self.source)

    def test_refuses_bad_header_and_corrupt_quest_count(self):
        data = bytearray((self.source / "savedata0.bin").read_bytes())
        struct.pack_into("<I", data, 0, 0)
        (self.source / "savedata0.bin").write_bytes(data)
        with self.assertRaisesRegex(ValueError, "header"):
            sweep_save.load_save(self.source)
        struct.pack_into("<I", data, 0, sweep_save.HEADER_SIZE)
        struct.pack_into("<I", data, sweep_save.QUEST_COUNT_OFFSET, 301)
        (self.source / "savedata0.bin").write_bytes(data)
        with self.assertRaisesRegex(ValueError, "quest count"):
            sweep_save.load_save(self.source)

    def test_refuses_bad_edits_and_full_table(self):
        data, count = sweep_save.load_save(self.source)
        for kwargs, message in [
            ({"hunter_level": 0}, "hunter level"),
            ({"quests": [(1, 5, "normal")]}, "quest rank"),
            ({"flags": [4096]}, "flag"),
            ({"flags": [-1]}, "flag"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                sweep_save.apply_edits(bytearray(data), count, **kwargs)
        struct.pack_into("<I", data, sweep_save.QUEST_COUNT_OFFSET, 300)
        with self.assertRaisesRegex(ValueError, "table is full"):
            sweep_save.apply_edits(data, 300, quests=[(999999, 1, "normal")])

    def test_parser_handles_integer_forms(self):
        self.assertEqual(sweep_save.parse_quest("0x123:4"), (0x123, 4, "normal"))
        self.assertEqual(sweep_save.parse_quest("42"), (42, None, "normal"))
        with self.assertRaises(argparse.ArgumentTypeError):
            sweep_save.parse_quest("42:4:unknown")

    def test_material_grant_uses_fresh_uid_and_free_sparse_storage(self):
        data, _ = sweep_save.load_save(self.source)
        inv = sweep_save.INVENTORY_OFFSET
        occupied = sweep_save.STORAGE_OFFSET + 7 * sweep_save.RECORD_SIZE
        struct.pack_into("<I", data, inv, 15000)
        struct.pack_into("<IHHIHH", data, occupied, 16000, 3, 3, 0x222 << 16, 0, 9)
        struct.pack_into("<HH", data, sweep_save.STORAGE_META_OFFSET, 2000, 1)
        prior = bytes(data[occupied:occupied + sweep_save.RECORD_SIZE])
        sweep_save.apply_edits(data, 1, materials=[(0x1234, 17)])
        granted = sweep_save.STORAGE_OFFSET
        self.assertEqual(bytes(data[occupied:occupied + sweep_save.RECORD_SIZE]), prior)
        self.assertEqual(struct.unpack_from("<IHHIHH", data, granted),
                         (16001, 3, 3, 0x1234 << 16, 0, 17))
        self.assertEqual(struct.unpack_from("<HH", data, sweep_save.STORAGE_META_OFFSET),
                         (2000, 2))

    def test_material_grant_refuses_bad_requests_and_metadata(self):
        data, _ = sweep_save.load_save(self.source)
        for materials, reason in [
            ([(4, 1), (4, 2)], "duplicate requested"),
            ([(0, 1)], "positive u16"),
            ([(4, 100)], "1 through 99"),
        ]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                sweep_save.apply_edits(bytearray(data), 1, materials=materials)
        struct.pack_into("<HH", data, sweep_save.STORAGE_META_OFFSET, 2000, 1)
        with self.assertRaisesRegex(ValueError, "occupied metadata"):
            sweep_save.apply_edits(data, 1, materials=[(4, 1)])
        struct.pack_into("<HH", data, sweep_save.STORAGE_META_OFFSET, 5001, 0)
        with self.assertRaisesRegex(ValueError, "capacity/occupied"):
            sweep_save.apply_edits(data, 1, materials=[(4, 1)])

    def test_material_grant_refuses_existing_index_and_full_storage(self):
        data, _ = sweep_save.load_save(self.source)
        slot = sweep_save.STORAGE_OFFSET + 5 * sweep_save.RECORD_SIZE
        struct.pack_into("<IHHIHH", data, slot, 10001, 3, 3, 77 << 16, 0, 1)
        struct.pack_into("<HH", data, sweep_save.STORAGE_META_OFFSET, 6, 1)
        with self.assertRaisesRegex(ValueError, "already exists"):
            sweep_save.apply_edits(data, 1, materials=[(77, 2)])
        data = bytearray((self.source / "savedata0.bin").read_bytes())
        struct.pack_into("<HH", data, sweep_save.STORAGE_META_OFFSET, 1, 0)
        with self.assertRaisesRegex(ValueError, "no free record"):
            sweep_save.apply_edits(data, 1, materials=[(77, 2), (78, 1)])

    def test_training_kit_sets_class_levels_and_grants_missing_weapons(self):
        data, _ = sweep_save.load_save(self.source)
        struct.pack_into("<IHHI", data, sweep_save.INVENTORY_OFFSET,
                         100, 1, 1, 1 << 16)
        struct.pack_into("<IHHI", data, sweep_save.INVENTORY_OFFSET + 2 * sweep_save.RECORD_SIZE,
                         10698, 1, 3, 1 << 16)
        struct.pack_into("<H", data, sweep_save.INVENTORY_COUNT_OFFSET, 2)
        before = bytes(data)
        sweep_save.apply_edits(data, 1, training_kit="force")
        self.assertEqual(struct.unpack_from("<I", data, sweep_save.CLASS_OFFSET)[0], 3)
        self.assertEqual([struct.unpack_from("<I", data, offset)[0]
                          for offset in sweep_save.CLASS_LEVEL_OFFSETS], [150] * 4)
        self.assertEqual(struct.unpack_from("<H", data, sweep_save.INVENTORY_COUNT_OFFSET)[0], 11)
        # Nine categories were missing; append after the highest occupied slot.
        for n, category in enumerate((5, 6, 8, 10, 11, 12, 13, 14, 15), 3):
            record = sweep_save.INVENTORY_OFFSET + n * sweep_save.RECORD_SIZE
            self.assertEqual(struct.unpack_from("<IHHI", data, record),
                             (10700 + n - 3, 1, category, 1 << 16))
            self.assertFalse(any(data[record + 12:record + sweep_save.RECORD_SIZE]))
        self.assertEqual(bytes(data[sweep_save.INVENTORY_OFFSET:
                                    sweep_save.INVENTORY_OFFSET + sweep_save.RECORD_SIZE]),
                         before[sweep_save.INVENTORY_OFFSET:
                                sweep_save.INVENTORY_OFFSET + sweep_save.RECORD_SIZE])

    def test_training_kit_parser_and_refusals(self):
        args = sweep_save.parse_args(["source", "dest", "--training-kit", "ranger"])
        self.assertEqual(args.training_kit, "ranger")
        with self.assertRaises(SystemExit):
            sweep_save.parse_args(["source", "dest", "--training-kit", "invalid"])
        data, _ = sweep_save.load_save(self.source)
        struct.pack_into("<H", data, sweep_save.INVENTORY_COUNT_OFFSET, 1)
        with self.assertRaisesRegex(ValueError, "inventory count metadata"):
            sweep_save.apply_edits(data, 1, training_kit="hunter")

    def test_training_kit_checks_capacity_uid_and_conflicts(self):
        data, _ = sweep_save.load_save(self.source)
        with self.assertRaisesRegex(ValueError, "Hunter level 150"):
            sweep_save.apply_edits(data, 1, hunter_level=1, training_kit="hunter")
        struct.pack_into("<H", data, sweep_save.INVENTORY_COUNT_OFFSET - 2, 10)
        with self.assertRaisesRegex(ValueError, "no free record"):
            sweep_save.add_training_kit(data, "ranger")
        struct.pack_into("<H", data, sweep_save.INVENTORY_COUNT_OFFSET - 2, 200)
        struct.pack_into("<I", data, sweep_save.STORAGE_OFFSET, 0xFFFFFFFF)
        struct.pack_into("<H", data, sweep_save.STORAGE_META_OFFSET + 2, 1)
        with self.assertRaisesRegex(ValueError, "fresh u32"):
            sweep_save.add_training_kit(data, "ranger")

    def test_story_bits_match_observed_thaw_and_research_offsets(self):
        data, count = sweep_save.load_save(self.source)
        expected = bytearray(data)
        expected[0x3B25A] |= 1  # 240, section leaders
        expected[0x3B27C] |= 16  # 516, Pile
        expected[0x3B2F8] |= 4  # 1506, Grand Act I tutorial
        expected[0x3B43B] |= 128
        sweep_save.apply_edits(data, count, flags=[240, 516, 1506, 4095])
        self.assertEqual(data, expected)

    def test_edit_preserves_ranks_at_other_difficulties(self):
        data, count = sweep_save.load_save(self.source)
        edits = [sweep_save.parse_quest(s) for s in ("10020:3:vh", "10020:1:vh")]
        sweep_save.apply_edits(data, count, quests=edits)
        self.assertEqual(struct.unpack_from("<II", data, sweep_save.QUEST_OFFSET),
                         (10020, 4 | (1 << 6)))


if __name__ == "__main__":
    unittest.main()
