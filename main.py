#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program.

Writes the entry's single AI-generated kitten picture to /output/entry.png.

The picture ships inside this repository as kitten.jpg (a 1024x1024 JPEG,
170,322 bytes: inside the gate's caps of 1 MiB and 1024x1024 pixels). The
program copies it to /output/entry.png and self-checks the gate limits
(format, byte size, dimensions) with the standard library only, so the
graded run needs no network and no third-party packages.
"""

import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "kitten.jpg")
OUTPUT_DIR = "/output"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "entry.png")

MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024


def jpeg_dimensions(path):
    """Return (width, height) of a JPEG file using only the stdlib."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG file")
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        i += 2 + length
    raise ValueError("no JPEG SOF marker found")


def main():
    if not os.path.isfile(SOURCE):
        print(f"error: source image missing: {SOURCE}", file=sys.stderr)
        return 1

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    shutil.copyfile(SOURCE, OUTPUT_PATH)

    size = os.path.getsize(OUTPUT_PATH)
    width, height = jpeg_dimensions(OUTPUT_PATH)

    print(f"wrote {OUTPUT_PATH}: {width}x{height} JPEG, {size} bytes")

    problems = []
    if size > MAX_BYTES:
        problems.append(f"size {size} exceeds {MAX_BYTES} bytes")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        problems.append(f"dimensions {width}x{height} exceed "
                        f"{MAX_DIMENSION}x{MAX_DIMENSION}")
    if problems:
        print("gate check FAILED: " + "; ".join(problems), file=sys.stderr)
        return 1

    print("gate check passed: valid JPEG, within 1 MiB and 1024x1024")
    return 0


if __name__ == "__main__":
    sys.exit(main())
