#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program.

Writes the entry's single AI-generated kitten picture to /output/entry.png.

The picture ships inside this repository as kitten.jpg (a 1024x1024 JPEG,
252,194 bytes: inside the gate's caps of 1 MiB and 1024x1024 pixels). The
program copies it to /output/entry.png and self-checks the gate limits
(format, byte size, dimensions) with the standard library only, so the
graded run needs no network and no third-party packages.
"""

import hashlib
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


def read_back_and_verify(path, expected_digest):
    """Read the written file back and verify it is the whole source image.

    The gate self-check used to trust the copy after only reading the
    JPEG header (dimensions live near the start of the file), so a copy
    truncated after the SOF marker would still have passed. Reading the
    file back and comparing its SHA-256 against the source, plus checking
    the JPEG end-of-image marker, proves the written file is complete
    and byte-identical to the shipped image before the gate is claimed.
    """
    with open(path, "rb") as f:
        data = f.read()
    if hashlib.sha256(data).hexdigest() != expected_digest:
        raise ValueError("written file differs from source image")
    if data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        raise ValueError("written file is not a whole JPEG "
                         "(missing SOI/EOI marker)")
    return data


def jpeg_dimensions(data):
    """Return (width, height) of a JPEG byte string using only the stdlib.

    Parses the bytes already read back from disk, so the file is read
    once. A malformed or truncated input raises ValueError (a clean
    gate failure) instead of crashing with IndexError/struct.error on
    a short segment header or a trailing 0xFF byte.
    """
    if len(data) < 2 or data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG file")
    i = 2
    while i < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        if i + 1 >= len(data):
            break
        marker = data[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 4 > len(data):
            break
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        if length < 2 or i + 2 + length > len(data):
            break
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if i + 9 > len(data):
                break
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        i += 2 + length
    raise ValueError("no JPEG SOF marker found")


def main():
    if not os.path.isfile(SOURCE):
        print(f"error: source image missing: {SOURCE}", file=sys.stderr)
        return 1

    with open(SOURCE, "rb") as f:
        source_digest = hashlib.sha256(f.read()).hexdigest()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    shutil.copyfile(SOURCE, OUTPUT_PATH)

    # Read the written file back: prove it is complete and byte-identical
    # to the source before claiming the gate, instead of trusting the copy.
    # Parse the dimensions from those same bytes, so the file is read once.
    written = read_back_and_verify(OUTPUT_PATH, source_digest)

    size = os.path.getsize(OUTPUT_PATH)
    width, height = jpeg_dimensions(written)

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
