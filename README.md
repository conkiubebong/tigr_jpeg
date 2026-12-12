# Tigr JPEG

Tigr JPEG exposes the `jpeg` module. It reads JPEG frame headers and decodes baseline sequential Huffman JPEG to Gray8 or RGB8. The library is written in Tigr and needs no external decoder.

## Source use

Build with this checkout on the Tigr import path. For a manual source install, copy the `jpeg/` directory into the consumer's `modules/` directory.

```python
import fs
from jpeg import JpegInfo, JpegImage, jpeg_probe, jpeg_decode

data: list[int] = fs.read_bytes("photo.jpg")
info: JpegInfo = jpeg_probe(data)
print(info.width, info.height, info.components)
image: JpegImage = jpeg_decode(data, 16777216)
print(image.width, image.height, image.channels)
```

- `jpeg_probe(data)` returns dimensions, component count, sample depth and the low octet of the SOF marker. It stops after validating the frame header. A height of zero indicates a deferred height.
- `jpeg_decode(data, max_pixels=16777216)` returns tightly packed row-major `image.pixels`, a `bytearray` with one grayscale channel or three channels in RGB order. It checks the pixel budget before allocating sample storage.
- The decoder handles 8-bit SOF0, transmitted quantization and Huffman tables, byte stuffing, restarts, a single interleaved scan or separate component scans, and JFIF-style chroma interpolation. It recognizes Adobe RGB and the standard RGB component names. Invalid data and unsupported modes raise `ValueError`. Progressive JPEG is available through frame inspection. Decoding progressive, CMYK/YCCK, arithmetic, lossless and deferred-height frames remains pending.

Use a DaoMai compiler with the ARM buffer operations from Tigr commit `5b61942` or later for ARM targets. No versioned module ZIP is published yet.

## Tests

```sh
daomai build tests/driver.tg --release --strict --path . -o jpeg-test
python3 -m pip install Pillow==13.0.0
python3 tests/check.py ./jpeg-test
```

On Windows use `-o jpeg-test.exe`. The driver is a test utility. The conformance checks generate JPEG inputs independently with Pillow and with a minimal marker writer, verify geometry and pixels, and test truncation, restart order, malformed tables, the pixel budget and unsupported coding modes.

The parser and decoder follow [ITU-T T.81](https://www.itu.int/rec/T-REC-T.81-199209-I/en). The implementation is available under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE).
