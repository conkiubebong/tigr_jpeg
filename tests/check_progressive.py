# SPDX-License-Identifier: MIT OR Apache-2.0
"""Check progressive scan sequencing, coefficient reconstruction and rejection."""

import argparse
import io
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageFile, JpegImagePlugin

from check import EOI, SOI, entropy, generated, header, huffman, scan, segment


def progressive_scan(components, first, last, high, low, payload):
    selectors = bytes(byte for ident in components for byte in (ident, 0))
    return segment(0xDA, bytes((len(components),)) + selectors +
                   bytes((first, last, high * 16 + low))) + payload


def progressive_header(width, height, layout):
    baseline = header(width, height, layout)
    return b"\xff\xc2" + baseline[2:]


def fixed_table(group, *symbols):
    assert len(symbols) < 8
    return bytes((group, 0, 0, len(symbols))) + bytes(13) + bytes(symbols)


def gray_prefix(width, dc, ac=None):
    tables = dc if ac is None else dc + ac
    return (SOI + segment(0xDB, b"\x00" + bytes([8]) * 64)
            + progressive_header(width, 1, (1, 0x11, 0)) + segment(0xC4, tables))


def dc_run_fixture():
    tables = gray_prefix(17, fixed_table(0, 2, 0), huffman(0x10, 1, 0x10))
    initial = progressive_scan((1,), 0, 0, 0, 1, entropy("00001" + "001" + "001"))
    refine = progressive_scan((1,), 0, 0, 1, 0, entropy("101"))
    sweep = progressive_scan((1,), 1, 63, 0, 0, entropy("01"))
    return tables, initial, refine, sweep


def refinement_pair():
    dc = huffman(0, 1, 0)
    ac = fixed_table(0x10, 0x01, 0xF0, 0x00)
    prefix = gray_prefix(7, dc, ac)
    initial = progressive_scan((1,), 0, 0, 0, 0, entropy("0"))
    band = progressive_scan((1,), 1, 63, 0, 1, entropy("0001" + "001" + "0000" + "010"))
    # ZRL passes coefficient 1 and skips 16 zeros. A new coefficient
    # follows the existing negative coefficient 18 and its correction bit.
    bits = "0011" + "00011" + "010"
    refine = progressive_scan((1,), 1, 63, 1, 0, entropy(bits))
    baseline = (SOI + segment(0xDB, b"\x00" + bytes([8]) * 64)
                + header(7, 1, (1, 0x11, 0))
                + segment(0xC4, dc + fixed_table(0x10, 0x02, 0xF0, 0x01, 0x00))
                + scan((1,), "0" + "00011" + "001" + "00000" + "0101" + "011") + EOI)
    return prefix, initial, band, refine, baseline


def generated_pairs():
    # libjpeg can need a larger output chunk for dense, high-quality scans.
    previous = ImageFile.MAXBLOCK
    ImageFile.MAXBLOCK = max(previous, 1048576)
    try:
        for width, height in ((1, 1), (1, 27), (7, 6), (9, 9), (17, 25),
                              (31, 32), (65, 37), (193, 129)):
            for channels, sampling in ((1, 0), (3, 0), (3, 1), (3, 2)):
                for quality in (1, 55, 100):
                    for restart in (0, 3):
                        name = f"{width}x{height}-{channels}-{sampling}-{quality}-{restart}"
                        args = (width, height, channels, 133)
                        options = dict(quality=quality, subsampling=sampling,
                                       restart_marker_blocks=restart)
                        yield (name, generated(*args, **options),
                               generated(*args, progressive=True, **options))
        args = (29, 31, 3, 77)
        yield ("adobe-rgb", generated(*args, keep_rgb=True, quality=96),
               generated(*args, keep_rgb=True, quality=96, progressive=True))
    finally:
        ImageFile.MAXBLOCK = previous


def malformed():
    prefix, initial, refine, sweep = dc_run_fixture()
    fixture = prefix + initial + refine + sweep + EOI
    for limit in range(len(fixture)):
        yield f"truncated-{limit}", fixture[:limit], b"JPEG"
    yield "missing-dc", prefix + sweep + EOI, b"first DC scan"
    yield "missing-scan", prefix + EOI, b"scan data is incomplete"
    yield "duplicate-dc", prefix + initial + initial + EOI, b"scan order"
    yield "early-dc-refine", prefix + refine + EOI, b"first DC scan"
    yield "duplicate-dc-refine", prefix + initial + refine + refine + EOI, b"scan order"
    yield "duplicate-ac", prefix + initial + sweep + sweep + EOI, b"scan order"
    yield "wrong-dc-band", prefix + progressive_scan((1,), 0, 1, 0, 0, b"") + EOI, b"spectral"
    yield "reversed-band", prefix + progressive_scan((1,), 5, 4, 0, 0, b"") + EOI, b"spectral"
    yield "invalid-band", prefix + progressive_scan((1,), 1, 64, 0, 0, b"") + EOI, b"spectral"
    yield "invalid-low", prefix + progressive_scan((1,), 0, 0, 0, 14, b"") + EOI, b"approximation"
    yield "invalid-refinement-step", (prefix + initial +
         progressive_scan((1,), 0, 0, 3, 1, b"") + EOI), b"approximation"
    yield "excess-eob", prefix + initial + segment(0xC4, huffman(0x10, 1, 0x20)) + (
        progressive_scan((1,), 1, 63, 0, 0, entropy("000")) + EOI), b"EOB run exceeds"
    restart = segment(0xDD, b"\x00\x01")
    yield "restart-crossing", prefix + initial + restart + sweep + EOI, b"crosses a restart"
    yield "different-quantizer", prefix + initial + segment(0xDB, b"\x00" + bytes([9]) * 64) + (
        sweep + EOI), b"quantization table changed"
    yield "missing-dc-table", gray_prefix(17, huffman(0x10, 1, 0)) + initial + EOI, b"DC Huffman"
    yield "missing-ac-table", gray_prefix(17, fixed_table(0, 2, 0)) + initial + sweep + EOI, b"AC Huffman"
    rgb = SOI + progressive_header(1, 1, (1, 0x11, 0, 2, 0x11, 0, 3, 0x11, 0))
    yield "interleaved-ac", rgb + progressive_scan((1, 2), 1, 63, 0, 0, b"") + EOI, b"one component"
    yield "zero-run-outside-band", prefix + initial + segment(0xC4, huffman(0x10, 1, 0xF0)) + (
        progressive_scan((1,), 1, 15, 0, 0, entropy("0")) + EOI), b"zero run exceeds"

    prefix, initial, band, _, _ = refinement_pair()
    wrong_run = progressive_scan((1,), 1, 63, 1, 0, entropy("000" + "0"))
    yield "invalid-refinement-code", prefix + initial + band + segment(0xC4, fixed_table(0x10, 0x02)) + (
        wrong_run + EOI), b"refinement category"
    run_overrun = progressive_scan((1,), 2, 3, 1, 0, entropy("001"))
    yield "refinement-run-outside-band", prefix + initial + band + run_overrun + EOI, b"refinement run exceeds"
    data = generated(53, 47, 3, 9, progressive=True, restart_marker_blocks=2)
    marker = data.index(b"\xff\xd0")
    yield "wrong-restart-order", data[:marker + 1] + b"\xd4" + data[marker + 2:], b"restart marker"


def check(driver, directory):
    source, target = directory / "ảnh progressive.jpg", directory / "raster.raw"

    def run(data, action="decode", extra=None):
        source.write_bytes(data)
        target.unlink(missing_ok=True)
        return subprocess.run([driver, action, source, target if extra is None else extra],
                              capture_output=True, check=False)

    def decode(data, name):
        result = run(data)
        assert result.returncode == 0 and not result.stderr, (name, result)
        return tuple(map(int, result.stdout.split())), target.read_bytes()

    pairs = 0
    worst_peak = 0
    worst_mean = 0
    for name, baseline, progressive in generated_pairs():
        geometry, actual = decode(progressive, name)
        assert decode(baseline, name) == (geometry, actual), name
        with Image.open(io.BytesIO(progressive)) as ref:
            assert ref.info.get("progressive") == 1
            assert geometry == (*ref.size, len(ref.getbands()))
            expected = ref.tobytes()
            # The existing Tigr renderer interpolates the vertical chroma of
            # one-pixel-wide 4:2:0 pictures. Pillow uses a different fallback.
            narrow = ref.width == 1 and JpegImagePlugin.get_sampling(ref) == 2
        assert len(actual) == len(expected)
        errors = [abs(a - b) for a, b in zip(actual, expected)]
        peak, mean = max(errors), sum(errors) / len(errors)
        limit = (64, 9) if narrow else (12, 3)
        assert peak <= limit[0] and mean <= limit[1], (name, peak, mean)
        worst_peak = max(worst_peak, peak)
        worst_mean = max(worst_mean, mean)
        pairs += 1

    prefix, initial, refine, sweep = dc_run_fixture()
    golden = bytes([125]) * 8 + bytes([124]) * 8 + bytes([125])
    for data in (prefix + initial + refine + EOI, prefix + initial + refine + sweep + EOI):
        assert decode(data, "DC negative refinement") == ((17, 1, 1), golden)
    prefix, initial, band, refine, baseline = refinement_pair()
    progressive = prefix + initial + band + refine + EOI
    assert decode(progressive, "AC refinement and ZRL") == decode(baseline, "equivalent AC scan")
    probe = run(progressive, "probe", "-")
    assert probe.returncode == 0 and probe.stdout.split() == [b"7", b"1", b"1", b"8", b"194"]
    over = run(progressive, "budget", "6")
    assert over.returncode == 1 and b"pixel budget" in over.stderr
    bounded = run(progressive, "budget", "7")
    assert bounded.returncode == 0 and bounded.stdout.split() == [b"7", b"1", b"1"]

    rejected = 0
    for name, data, error in malformed():
        result = run(data)
        assert result.returncode == 1 and error in result.stderr and not result.stdout, (name, result)
        assert not target.exists()
        rejected += 1
    print(f"PASS {pairs} JPEG pairs, 3 synthetic scans, and {rejected} progressive rejections")
    print(f"Pillow peak difference {worst_peak}, largest per-image mean {worst_mean:.4f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("driver", type=Path)
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.work) as work:
        check(args.driver.resolve(), Path(work))
