"""Trophy Loaf: one proud robot, one unreasonable sourdough.

The picture beside this file shows the whole joke in a single
glance -- a tiny flour-dusted kitchen robot up on a stool, chest
out, hoisting a lopsided loaf bigger than itself overhead like a
championship trophy, flour handprint still on its face.

This program's only job is delivery. It checks the shipped JPEG
against the bounty gate (square, 1024 by 1024, at most one
mebibyte), then copies those exact bytes to entry.png in the
output folder. The gate accepts a whole PNG or JPEG under that
name, and JPEG keeps the warm kitchen light without bloating
the file. Nothing is drawn, fetched, randomised or timed here,
so every run lands byte-identical output.
"""

import hashlib
import os
import struct
from pathlib import Path

PICTURE_NAME = "trophy-loaf.jpg"
ENTRY_NAME = "entry.png"
SIDE = 1024
MAX_BYTES = 1_048_576
# Pinned so a swapped or truncated asset fails loudly instead of
# quietly entering a different picture than the one reviewed.
EXPECTED_SHA256 = (
    "5a7f2bb1c4477b500dfcae019940f7ee4dbe636da704e9149604a5b8e44d304e"
)


def shipped_picture() -> Path:
    """The JPEG that travels inside this repository."""
    return Path(__file__).resolve().parent / PICTURE_NAME


def destination() -> Path:
    """Where the grader collects the entry image."""
    override = os.environ.get("MAKEFUN_OUTPUT_DIR")
    folder = Path(override) if override else Path("/output")
    return folder / ENTRY_NAME


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Read width and height from the JPEG start-of-frame marker.

    Walking the marker segments by hand keeps this entry free of
    any imaging library: the grader's bare Python is enough.
    """
    if data[:2] != b"\xff\xd8":
        raise ValueError("shipped picture is not a JPEG (no SOI marker)")
    cursor = 2
    while cursor + 4 <= len(data):
        if data[cursor] != 0xFF:
            raise ValueError(f"lost JPEG marker sync at byte {cursor}")
        marker = data[cursor + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[cursor + 5 : cursor + 9])
            return width, height
        segment_length = struct.unpack(">H", data[cursor + 2 : cursor + 4])[0]
        cursor += 2 + segment_length
    raise ValueError("no start-of-frame marker found in shipped picture")


def gate_check(data: bytes) -> None:
    """Hold the picture to the gate before it goes anywhere."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"picture is {len(data)} bytes, over the 1 MiB cap")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("picture is truncated (no JPEG end-of-image marker)")
    if hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
        raise ValueError("picture bytes differ from the reviewed Trophy Loaf")
    width, height = jpeg_dimensions(data)
    if (width, height) != (SIDE, SIDE):
        raise ValueError(f"picture is {width}x{height}, gate wants {SIDE}x{SIDE}")


def main() -> None:
    data = shipped_picture().read_bytes()
    gate_check(data)
    target = destination()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    # Read-back: the trophy only counts if what landed is intact.
    if target.read_bytes() != data:
        raise ValueError("entry.png on disk differs from the shipped picture")
    print(f"Trophy Loaf delivered to {target} ({len(data)} bytes, {SIDE}x{SIDE})")


if __name__ == "__main__":
    main()
