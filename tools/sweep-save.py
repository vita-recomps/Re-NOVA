"""Create a disposable edited save directory from a private fixture copy."""
import argparse
import shutil
import struct
from pathlib import Path

SAVE_NAME = "savedata0.bin"
FILES = (SAVE_NAME, "SlotParam_0.bin", "SlotParam_255.bin", "system.bin")
SAVE_SIZE = 569108
HEADER_SIZE = 569116
PROGRESS_OFFSET = 0x3B43C
HUNTER_LEVEL_OFFSET = 0x3B448
QUEST_OFFSET = 0x3FF54
QUEST_COUNT_OFFSET = 0x408B4
QUEST_CAPACITY = 300
ENERGY_OFFSET = 0x4442C
FLAGS_OFFSET = 0x3B23C
FLAG_COUNT = (PROGRESS_OFFSET - FLAGS_OFFSET) * 8
DIFFICULTIES = ("normal", "hard", "vh", "sh", "ex")
INVENTORY_OFFSET = 0x30
INVENTORY_RECORDS = 200
STORAGE_OFFSET = 0x2294
STORAGE_RECORDS = 5000
RECORD_SIZE = 44
STORAGE_META_OFFSET = 0x37DF4
INVENTORY_COUNT_OFFSET = 0x2292
CLASS_OFFSET = 0x3A3F4
CLASS_LEVEL_OFFSETS = (0x3B448, 0x3B450, 0x3B458, 0x3B460)
TRAINING_CLASSES = {"hunter": 1, "ranger": 2, "force": 3, "buster": 4}
BASIC_WEAPON_CATEGORIES = (1, 3, 5, 6, 8, 10, 11, 12, 13, 14, 15)


def load_save(source):
    source = Path(source)
    if not source.is_dir():
        raise ValueError("source must be an existing directory")
    for name in FILES:
        if not (source / name).is_file():
            raise ValueError("source is missing " + name)
    data = bytearray((source / SAVE_NAME).read_bytes())
    if len(data) != SAVE_SIZE:
        raise ValueError("savedata0.bin must be exactly 569108 bytes")
    header, = struct.unpack_from("<I", data, 0)
    if header & 0xFFFFF != HEADER_SIZE:
        raise ValueError("save header low 20 bits must be 569116")
    count, = struct.unpack_from("<I", data, QUEST_COUNT_OFFSET)
    if count > QUEST_CAPACITY:
        raise ValueError("quest count exceeds the 300-entry table")
    return data, count


def apply_edits(data, count, progress=None, hunter_level=None, energy=None,
                quests=(), flags=(), materials=(), training_kit=None):
    if training_kit is not None and hunter_level not in (None, 150):
        raise ValueError("training kit requires Hunter level 150")
    if progress is not None:
        if not 0 <= progress <= 0xFFFFFFFF:
            raise ValueError("step must be an unsigned 32-bit integer")
        struct.pack_into("<I", data, PROGRESS_OFFSET, progress)
    if hunter_level is not None:
        if not 1 <= hunter_level <= 150:
            raise ValueError("hunter level must be from 1 through 150")
        struct.pack_into("<I", data, HUNTER_LEVEL_OFFSET, hunter_level)
    if energy is not None:
        if not 0 <= energy <= 0xFFFFFFFF:
            raise ValueError("energy must be an unsigned 32-bit integer")
        struct.pack_into("<I", data, ENERGY_OFFSET, energy)

    for quest_id, rank, difficulty in quests:
        if not 0 <= quest_id <= 0xFFFFFFFF:
            raise ValueError("quest ID must be an unsigned 32-bit integer")
        if rank is not None and not 0 <= rank <= 4:
            raise ValueError("quest rank must be from 0 through 4")
        found = None
        for index in range(count):
            current, = struct.unpack_from("<I", data, QUEST_OFFSET + index * 8)
            if current == quest_id:
                found = index
                break
        if found is None:
            if count >= QUEST_CAPACITY:
                raise ValueError("quest table is full")
            found = count
            count += 1
            struct.pack_into("<I", data, QUEST_COUNT_OFFSET, count)
            old_rank = 0
        else:
            old_rank, = struct.unpack_from("<I", data, QUEST_OFFSET + found * 8 + 4)
        if rank is not None:
            shift = 3 * DIFFICULTIES.index(difficulty)
            old_rank = (old_rank & ~(7 << shift)) | (rank << shift)
        struct.pack_into("<II", data, QUEST_OFFSET + found * 8, quest_id, old_rank)

    for flag in flags:
        if not 0 <= flag < FLAG_COUNT:
            raise ValueError(f"flag must be from 0 through {FLAG_COUNT - 1}")
        data[FLAGS_OFFSET + flag // 8] |= 1 << (flag % 8)
    add_materials(data, materials)
    if training_kit is not None:
        add_training_kit(data, training_kit)
    return data


def add_training_kit(data, training_kit):
    """Set all class levels and grant missing basic weapon-category records."""
    if training_kit not in TRAINING_CLASSES:
        raise ValueError("training kit must be hunter, ranger, force, or buster")
    capacity, occupied = struct.unpack_from("<HH", data, STORAGE_META_OFFSET)
    if not 1 <= capacity <= STORAGE_RECORDS or occupied > capacity:
        raise ValueError("invalid storage capacity/occupied metadata")

    limit, item_count = struct.unpack_from("<HH", data, INVENTORY_COUNT_OFFSET - 2)
    if not 1 <= limit <= INVENTORY_RECORDS:
        raise ValueError("invalid inventory capacity")
    existing = set()
    free = []
    highest = -1
    max_uid = 10699
    for slot in range(limit):
        offset = INVENTORY_OFFSET + slot * RECORD_SIZE
        if not any(data[offset:offset + RECORD_SIZE]):
            free.append(slot)
            continue
        highest = slot
        uid, kind, category, index = struct.unpack_from("<IHH2xH", data, offset)
        max_uid = max(max_uid, uid)
        if kind == 1 and index == 1:
            existing.add(category)
    if item_count != limit - len(free):
        raise ValueError("inventory count metadata does not match populated records")

    populated = 0
    for offset in range(STORAGE_OFFSET, STORAGE_META_OFFSET, RECORD_SIZE):
        if any(data[offset:offset + RECORD_SIZE]):
            populated += 1
            max_uid = max(max_uid, struct.unpack_from("<I", data, offset)[0])
    if populated != occupied:
        raise ValueError("storage occupied metadata does not match populated records")

    missing = [k for k in BASIC_WEAPON_CATEGORIES if k not in existing]
    if len(free) < len(missing):
        raise ValueError("inventory has no free record slots for training kit")
    if max_uid + len(missing) > 0xFFFFFFFF:
        raise ValueError("no fresh u32 item UIDs remain")

    # Append first to preserve existing gaps unless the tail is full.
    free.sort(key=lambda slot: slot <= highest)
    for uid, (category, slot) in enumerate(zip(missing, free), max_uid + 1):
        offset = INVENTORY_OFFSET + slot * RECORD_SIZE
        struct.pack_into("<IHH2xH", data, offset, uid, 1, category, 1)
    struct.pack_into("<H", data, INVENTORY_COUNT_OFFSET, item_count + len(missing))
    struct.pack_into("<I", data, CLASS_OFFSET, TRAINING_CLASSES[training_kit])
    for offset in CLASS_LEVEL_OFFSETS:
        struct.pack_into("<I", data, offset, 150)


def add_materials(data, materials):
    """Add type-3/category-3 materials into unused storage records."""
    if not materials:
        return
    requested = set()
    for index, quantity in materials:
        if not 1 <= index <= 0xFFFF:
            raise ValueError("material index must be a positive u16")
        if not 1 <= quantity <= 99:
            raise ValueError("material quantity must be from 1 through 99")
        if index in requested:
            raise ValueError("duplicate requested material index")
        requested.add(index)

    capacity, occupied = struct.unpack_from("<HH", data, STORAGE_META_OFFSET)
    if not 1 <= capacity <= STORAGE_RECORDS or occupied > capacity:
        raise ValueError("invalid storage capacity/occupied metadata")
    # Occupied slots need not be contiguous after consuming items.
    free = []
    populated = 0
    max_uid = 10000
    for base, slots in ((INVENTORY_OFFSET, INVENTORY_RECORDS),
                        (STORAGE_OFFSET, STORAGE_RECORDS)):
        for slot in range(slots):
            offset = base + slot * RECORD_SIZE
            uid, kind, category, item_index = struct.unpack_from("<IHH2xH", data, offset)
            max_uid = max(max_uid, uid)
            if base == INVENTORY_OFFSET:
                continue
            if not any(data[offset:offset + RECORD_SIZE]):
                if slot < capacity:
                    free.append(offset)
                continue
            populated += 1
            if kind == category == 3 and item_index in requested:
                raise ValueError("requested material already exists in storage")
    if populated != occupied:
        raise ValueError("storage occupied metadata does not match populated records")
    if len(materials) > min(capacity - occupied, len(free)):
        raise ValueError("storage has no free record slots")
    if max_uid + len(materials) > 0xFFFFFFFF:
        raise ValueError("no fresh u32 item UIDs remain")

    for uid, ((index, quantity), offset) in enumerate(zip(materials, free), max_uid + 1):
        struct.pack_into("<IHH2xH2xH", data, offset, uid, 3, 3, index, quantity)
    struct.pack_into("<H", data, STORAGE_META_OFFSET + 2, occupied + len(materials))


def parse_quest(value):
    try:
        quest_text, separator, rank_text = value.partition(":")
        quest_id = int(quest_text, 0)
        rank_text, _, difficulty = rank_text.partition(":")
        rank = int(rank_text, 0) if separator else None
    except ValueError as exc:
        raise argparse.ArgumentTypeError("quest must be ID[:RANK[:DIFFICULTY]]") from exc
    if not 0 <= quest_id <= 0xFFFFFFFF or (rank is not None and not 0 <= rank <= 4):
        raise argparse.ArgumentTypeError("quest ID must fit u32 and rank must be 0..4")
    if difficulty and difficulty not in DIFFICULTIES:
        raise argparse.ArgumentTypeError("unknown difficulty")
    return quest_id, rank, difficulty or "normal"


def parse_material(value):
    try:
        index_text, quantity_text = value.split(":", 1)
        index = int(index_text, 0)
        quantity = int(quantity_text, 0)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("material must be INDEX:COUNT") from exc
    if not 1 <= index <= 0xFFFF or not 1 <= quantity <= 99:
        raise argparse.ArgumentTypeError("material index must be positive u16 and count 1..99")
    return index, quantity


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--step", type=lambda value: int(value, 0))
    parser.add_argument("--hunter-level", type=int)
    parser.add_argument("--energy", type=int)
    parser.add_argument("--quest", action="append", type=parse_quest, default=[],
                        metavar="ID[:RANK[:DIFFICULTY]]",
                        help="0-4 for uncleared through S on normal (default), hard, vh, sh or ex")
    parser.add_argument("--flag", action="append", type=lambda value: int(value, 0), default=[])
    parser.add_argument("--material", action="append", type=parse_material,
                        default=[], metavar="INDEX:COUNT",
                        help="add a type-3/category-3 material to storage")
    parser.add_argument("--training-kit", choices=tuple(TRAINING_CLASSES),
                        help="set all class levels to 150 and add missing basic weapons")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    data, count = load_save(args.source)
    data = apply_edits(data, count, args.step, args.hunter_level, args.energy,
                       args.quest, args.flag, args.material, args.training_kit)
    dest = args.dest
    if dest.exists():
        raise ValueError("destination already exists; choose a new directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.mkdir()
    try:
        for name in FILES:
            shutil.copyfile(args.source / name, dest / name)
        (dest / SAVE_NAME).write_bytes(data)
    except Exception:
        shutil.rmtree(dest)
        raise
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        raise SystemExit("sweep-save: " + str(error))
