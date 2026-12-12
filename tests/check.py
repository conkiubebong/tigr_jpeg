# SPDX-License-Identifier: MIT OR Apache-2.0
"""Compare native JPEG decoding with Pillow and reject malformed scan data."""

import argparse
from dataclasses import dataclass
import io
from pathlib import Path
import random
import struct
import subprocess
import tempfile

from PIL import Image


SOI = b"\xff\xd8"
EOI = b"\xff\xd9"


@dataclass(frozen=True)
class Fixture:
    name: str
    encoded: bytes
    tolerance: int
    mean_limit: float


def segment(marker, data):
    return bytes((255, marker)) + struct.pack(">H", len(data) + 2) + data


def header(width, height, components):
    start = struct.pack(">BHHB", 8, height, width, len(components) // 3)
    return segment(0xC0, start + bytes(components))


def huffman(group, size, symbol):
    counts = bytearray(16)
    counts[size - 1] = 1
    return bytes((group,)) + counts + bytes((symbol,))


def entropy(bits):
    padded = bits + "1" * (-len(bits) % 8)
    return bytes(int(padded[i:i + 8], 2) for i in range(0, len(padded), 8)).replace(b"\xff", b"\xff\x00")


def scan(components, bits):
    header = bytes((len(components),)) + bytes(n for component in components for n in (component, 0))
    return segment(0xDA, header + bytes((0, 63, 0))) + entropy(bits)


def simple_jpeg(long_codes=False):
    length = 16 if long_codes else 1
    return (
        SOI + segment(0xDB, bytes((0,)) + bytes((8,)) * 64)
        + header(1, 1, (1, 0x11, 0))
        + segment(0xC4, huffman(0, length, 0) + huffman(0x10, length, 0))
        + scan((1,), "0" * (2 * length)) + EOI
    )


def separate_rgb():
    dc_values = ((66, "11100"), (82, "00111"), (71, "10000"))
    return (
        SOI + segment(0xDB, bytes((0,)) + bytes((8,)) * 64)
        + header(5, 7, (82, 0x11, 0, 71, 0x11, 0, 66, 0x11, 0))
        + segment(0xC4, huffman(0, 1, 5) + huffman(0x10, 1, 0))
        + b"".join(scan((component,), "0" + bits + "0") for component, bits in dc_values)
        + EOI
    )


def generated(width, height, channels, seed, **options):
    rng = random.Random(seed)
    pixels = bytearray()
    for y in range(height):
        for x in range(width):
            if channels == 1:
                pixels.append((17 * x + 19 * y + rng.randrange(20)) & 255)
            else:
                pixels.extend(((11 * x + rng.randrange(35)) & 255,
                               (27 * y + rng.randrange(35)) & 255,
                               (5 * x + 11 * y + rng.randrange(35)) & 255))
    mode = "L" if channels == 1 else "RGB"
    output = io.BytesIO()
    Image.frombytes(mode, (width, height), bytes(pixels)).save(output, "JPEG", **options)
    return output.getvalue()


def fixtures():
    yield Fixture("one-pixel", simple_jpeg(), 0, 0)
    yield Fixture("sixteen-bit-huffman-code", simple_jpeg(long_codes=True), 0, 0)
    yield Fixture("separate-rgb-scans", separate_rgb(), 0, 0)
    for index, (width, height) in enumerate(((1, 1), (7, 9), (16, 8), (19, 35), (80, 37))):
        for quality in (20, 85, 100):
            yield Fixture(f"gray-{width}x{height}-{quality}",
                          generated(width, height, 1, index, quality=quality, optimize=bool(index % 2)),
                          1, 0.15)
    for index, (width, height) in enumerate(((1, 1), (17, 25), (32, 33), (65, 37), (193, 129))):
        for subsampling in (0, 1, 2):
            for quality in (55, 95):
                yield Fixture(f"color-{width}x{height}-{subsampling}-{quality}",
                              generated(width, height, 3, index, quality=quality, subsampling=subsampling,
                                        optimize=bool(index % 2)), 5, 1.1)
    for width, height in ((2, 1), (3, 1), (2, 7), (4, 7)):
        for subsampling in (1, 2):
            # Pillow uses different chroma interpolation on very narrow rasters.
            yield Fixture(f"chroma-edge-{width}x{height}-{subsampling}",
                          generated(width, height, 3, width, quality=95, subsampling=subsampling), 12, 5)
    for restart in ("restart_marker_blocks", "restart_marker_rows"):
        options = {restart: 2}
        encoded = generated(89, 75, 3, 4, quality=91, subsampling=2, **options)
        assert any(bytes((255, marker)) in encoded for marker in range(0xD0, 0xD8)), restart
        yield Fixture(restart, encoded, 5, 1.1)
    yield Fixture("adobe-rgb", generated(37, 19, 3, 5, keep_rgb=True, quality=92), 2, 0.3)


def malformed():
    valid = simple_jpeg()
    for size in range(len(valid)):
        yield f"truncated-{size}", valid[:size]
    yield "zero-length", SOI + bytes((255, 219, 0, 0)) + valid[2:]
    yield "zero-quantizer", valid[:7] + b"\x00" + valid[8:]
    yield "non-one-padding", valid[:-3] + b"\x3e" + EOI
    yield "duplicate-frame", valid[:71] + header(1, 1, (1, 0x11, 0)) + valid[71:]
    yield "missing-frames", SOI + EOI
    yield "extra-entropy", valid[:-2] + b"\x00" + EOI
    yield "missing-tables", SOI + header(1, 1, (1, 0x11, 0)) + scan((1,), "00") + EOI
    yield "table-all-ones", SOI + segment(0xC4, bytes((0, 2)) + bytes(15) + bytes((0, 1))) + valid[2:]
    yield "invalid-AC-run", (
        SOI + segment(0xDB, bytes((0,)) + bytes((8,)) * 64) + header(1, 1, (1, 0x11, 0))
        + segment(0xC4, huffman(0, 1, 0) + huffman(0x10, 1, 0xF0))
        + scan((1,), "00000") + EOI
    )
    yield "progressive", generated(11, 9, 3, 1, progressive=True)
    output = io.BytesIO()
    Image.new("CMYK", (3, 3), (0, 32, 64, 128)).save(output, "JPEG")
    yield "cmyk", output.getvalue()
    restart = generated(96, 96, 3, 1, restart_marker_blocks=1)
    first = restart.index(b"\xff\xd0")
    yield "wrong-restart", restart[:first + 1] + b"\xd3" + restart[first + 2:]


def compare(path, image_path, output_path, fixture, runner):
    image_path.write_bytes(fixture.encoded)
    result = subprocess.run([*runner, path, "decode", image_path, output_path], capture_output=True, check=False)
    assert result.returncode == 0 and not result.stderr, (fixture.name, result)
    with Image.open(io.BytesIO(fixture.encoded)) as source:
        channels = 1 if source.mode == "L" else 3
        width, height = source.size
        expected = source.convert("L" if channels == 1 else "RGB").tobytes()
    assert tuple(map(int, result.stdout.split())) == (width, height, channels), fixture.name
    actual = output_path.read_bytes()
    assert len(actual) == len(expected), fixture.name
    errors = [abs(a - b) for a, b in zip(actual, expected)]
    peak = max(errors)
    mean = sum(errors) / len(errors)
    assert peak <= fixture.tolerance and mean <= fixture.mean_limit, (fixture.name, peak, mean)
    probe = subprocess.run([*runner, path, "probe", image_path, "-"], capture_output=True, check=True)
    assert tuple(map(int, probe.stdout.split())) == (width, height, channels, 8, 0xC0), fixture.name
    return peak, mean


def check(path, work, runner):
    image_path, output_path = work / "ảnh thử.jpg", work / "pixels.raw"
    valid = 0
    peaks = []
    for fixture in fixtures():
        peaks.append(compare(path, image_path, output_path, fixture, runner))
        valid += 1
    rejected = 0
    for name, data in malformed():
        image_path.write_bytes(data)
        result = subprocess.run([*runner, path, "decode", image_path, output_path],
                                capture_output=True, check=False)
        assert result.returncode == 1 and result.stderr and not result.stdout, (name, result)
        rejected += 1
    image_path.write_bytes(generated(11, 9, 3, 1, progressive=True))
    probe = subprocess.run([*runner, path, "probe", image_path, "-"], capture_output=True, check=True)
    assert tuple(map(int, probe.stdout.split())) == (11, 9, 3, 8, 0xC2), probe
    image_path.write_bytes(generated(31, 19, 3, 1))
    capped = subprocess.run([*runner, path, "budget", image_path, "588"], capture_output=True, check=False)
    assert capped.returncode == 1 and b"pixel budget" in capped.stderr, capped
    bounded = subprocess.run([*runner, path, "budget", image_path, "589"], capture_output=True, check=True)
    assert tuple(map(int, bounded.stdout.split())) == (31, 19, 3), bounded
    print(f"PASS {valid} baseline JPEGs, {rejected} input rejections and progressive probe")
    print(f"Worst sample error {max(peak for peak, _ in peaks)}, worst mean {max(mean for _, mean in peaks):.4f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("driver", type=Path)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--runner", nargs="+", default=[])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=args.work) as work:
        check(args.driver.resolve(), Path(work), args.runner)


if __name__ == "__main__":
    main()
