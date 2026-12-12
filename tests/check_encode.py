"""Check the native JPEG encoder against an independent JPEG decoder."""

import argparse
from io import BytesIO
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, JpegImagePlugin


def sample(mode, width, height, pattern):
    channels = len(mode) if mode == "RGB" else 1
    rng = Random(width * 193 + height)
    return bytes(
        (
            (x * 3 + y * 2 + 23 * channel) % 256
            if pattern == "ramp"
            else (255 * ((x // 3 + y // 5 + channel) % 2))
            if pattern == "edge"
            else rng.randrange(256)
        )
        for y in range(height)
        for x in range(width)
        for channel in range(channels)
    )


def encode(driver, directory, data, width, height, channels, stride, quality, sampling,
           valid=True):
    source = directory / "source.raw"
    target = directory / "encoded.jpg"
    source.write_bytes(data)
    target.unlink(missing_ok=True)
    result = subprocess.run(
        [driver, str(source), str(target), str(width), str(height), str(channels),
         str(stride), str(quality), sampling],
        capture_output=True,
        check=False,
    )
    if not valid:
        assert result.returncode == 1 and b"JPEG" in result.stderr, result
        assert not target.exists()
        return b""
    result.check_returncode()
    return target.read_bytes()


def mean_error(first, second):
    assert len(first) == len(second)
    return sum(abs(a - b) for a, b in zip(first, second)) / len(first)


def check_against_pillow(driver, decoder, directory):
    count = 0
    saw_stuffed_byte = False
    geometries = [(1, 1), (1, 17), (19, 1), (7, 6), (8, 8), (9, 9),
                  (15, 16), (16, 17), (17, 19), (31, 33), (47, 29)]
    for mode, sampling, reference_sampling in [("L", "444", -1),
                                                ("RGB", "444", 0),
                                                ("RGB", "420", 2)]:
        channels = 1 if mode == "L" else 3
        for width, height in geometries:
            for quality, pattern in [(1, "noise"), (37, "ramp"),
                                     (85, "edge"), (100, "noise")]:
                source = sample(mode, width, height, pattern)
                row = width * channels
                padding = (height + quality) % 5
                padded = b"".join(
                    source[y * row:(y + 1) * row] + bytes([213]) * padding
                    for y in range(height)
                )
                encoded = encode(driver, directory, padded, width, height, channels,
                                 row + padding, quality, sampling)
                assert encoded.startswith(b"\xff\xd8") and encoded.endswith(b"\xff\xd9")
                assert encoded.count(b"JFIF\x00") == 1
                saw_stuffed_byte |= b"\xff\x00" in encoded[encoded.index(b"\xff\xda"):]
                reference = BytesIO()
                Image.frombytes(mode, (width, height), source).save(
                    reference, "JPEG", quality=quality, subsampling=reference_sampling,
                    optimize=False,
                )
                with Image.open(BytesIO(encoded)) as actual, Image.open(reference) as expected:
                    assert actual.size == (width, height) and actual.mode == mode
                    assert JpegImagePlugin.get_sampling(actual) == reference_sampling
                    assert not actual.info.get("progressive")
                    assert actual.quantization == expected.quantization
                    # Color matrix and DCT rounding vary by implementation. At very
                    # low quality, a one-unit coefficient error can cross a wide bin.
                    error = mean_error(actual.tobytes(), expected.tobytes())
                    assert error <= (14 if quality == 1 else 4), (
                        mode, sampling, width, height, quality, error
                    )
                    if width == 17 and quality == 85:
                        decoded = directory / "decoded.raw"
                        result = subprocess.run(
                            [decoder, "decode", str(directory / "encoded.jpg"), str(decoded)],
                            capture_output=True, check=True,
                        )
                        assert result.stdout.split() == [b"17", b"19", str(channels).encode()]
                        assert mean_error(actual.tobytes(), decoded.read_bytes()) <= 2
                count += 1
    assert saw_stuffed_byte
    return count


def check_flat_and_padding(driver, directory):
    count = 0
    for mode, sampling, pixel in [("L", "444", b"\x00"), ("L", "444", b"\xff"),
                                  ("RGB", "444", b"\x7f\x7f\x7f"),
                                  ("RGB", "420", b"\x00\x00\xff")]:
        width, height = 33, 29
        row = width * len(pixel)
        source = pixel * (width * height)
        first = encode(driver, directory, source, width, height, len(pixel), row, 100, sampling)
        padded = (pixel * width + b"\x05\xff\x12") * height
        second = encode(driver, directory, padded, width, height, len(pixel), row + 3, 100, sampling)
        assert first == second
        with Image.open(BytesIO(first)) as decoded:
            assert decoded.mode == mode
            assert max(abs(a - b) for a, b in zip(decoded.tobytes(), source)) <= 2
        count += 1
    return count


def check_bad_arguments(driver, directory):
    cases = [
        (0, 1, 1, 1, 85, "444"), (1, 0, 1, 1, 85, "444"),
        (-1, 1, 1, 1, 85, "444"), (65536, 1, 1, 65536, 85, "444"),
        (1, 65536, 1, 1, 85, "444"), (1, 1, 2, 2, 85, "444"),
        (1, 1, 4, 4, 85, "444"), (1, 1, 3, 2, 85, "444"),
        (1, 1, 1, 0, 85, "444"), (1, 1, 1, -1, 85, "444"),
        (3, 2, 1, 3, 85, "444"), (1, 1, 1, 9223372036854775807, 85, "444"),
        (1, 1, 1, 1, 0, "444"), (1, 1, 1, 1, 101, "444"),
        (1, 1, 1, 1, 85, "420"),
    ]
    for args in cases:
        encode(driver, directory, bytes(5), *args, valid=False)
    return len(cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("encoder", type=lambda value: str(Path(value).resolve()))
    parser.add_argument("decoder", type=lambda value: str(Path(value).resolve()))
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="jpeg-encode-", dir=args.work) as temp:
        directory = Path(temp)
        valid = check_against_pillow(args.encoder, args.decoder, directory)
        flat = check_flat_and_padding(args.encoder, directory)
        invalid = check_bad_arguments(args.encoder, directory)
    print(f"JPEG encode checks passed ({valid} reference, {flat} flat and {invalid} invalid)")


if __name__ == "__main__":
    main()
