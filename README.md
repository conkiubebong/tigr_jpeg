# Tigr JPEG

Tigr JPEG exposes the `jpeg` module. It reads JPEG frame headers, decodes baseline and progressive Huffman JPEG, and encodes baseline Huffman JPEG. The library is written in Tigr and has no runtime dependency on a system codec.

## Source use

Build with this checkout on the Tigr import path. For a manual source install, copy the `jpeg/` directory into the consumer's `modules/` directory.

```python
import fs
from jpeg import JpegInfo, JpegImage, jpeg_probe, jpeg_decode, jpeg_encode

data: list[int] = fs.read_bytes("photo.jpg")
info: JpegInfo = jpeg_probe(data)
print(info.width, info.height, info.components)
image: JpegImage = jpeg_decode(data, 16777216)
print(image.width, image.height, image.channels)
encoded: bytearray = jpeg_encode(image.pixels, image.width, image.height,
                                 image.channels, image.width * image.channels, 85)
```

- `jpeg_probe(data)` returns dimensions, component count, sample depth and the low octet of the SOF marker. It stops after validating the frame header. A height of zero indicates a deferred height.
- `jpeg_decode(data, max_pixels=16777216)` returns tightly packed row-major `image.pixels`, a `bytearray` with one grayscale channel or three channels in RGB order. It checks the pixel budget before allocating sample storage.
- `jpeg_encode(pixels, width, height, channels, stride, quality=85, subsample_420=False)` returns independently owned JFIF bytes as a `bytearray`. Pass Gray8 (`channels=1`) or interleaved RGB8 (`channels=3`). Supply `height` complete input rows with a byte stride of at least `width * channels`. Dimensions are 1 through 65535 and quality is 1 through 100 inclusive. Color defaults to 4:4:4 and accepts 4:2:0 through `subsample_420=True`. The encoder emits one baseline scan with Annex K Huffman tables. It skips row padding and raises `ValueError` on invalid arguments.
- The decoder handles 8-bit SOF0 and SOF2, transmitted quantization and Huffman tables, byte stuffing, restarts, and JFIF-style chroma interpolation. For progressive frames it accumulates spectral selection and successive approximation scans and returns the raster at end of image. It recognizes Adobe RGB and the standard RGB component names. Invalid data and unsupported modes raise `ValueError`. CMYK/YCCK, arithmetic, lossless and deferred-height decoding remain pending.

Use a DaoMai compiler with the ARM buffer operations from Tigr commit `5b61942` or later for ARM targets. No versioned module ZIP is published yet.

## Tests

```sh
daomai build tests/driver.tg --release --strict --path . -o jpeg-test
daomai build tests/encode_driver.tg --release --strict --path . -o jpeg-encode-test
python3 -m pip install Pillow==13.0.0
python3 tests/check.py ./jpeg-test
python3 tests/check_progressive.py ./jpeg-test
python3 tests/check_encode.py ./jpeg-encode-test ./jpeg-test
```

Use an `.exe` suffix for both drivers on Windows. The decoder checks cover independently generated JPEGs, truncation, restart order, malformed tables and pixel budgets. The progressive suite compares equivalent baseline and progressive rasters, including odd dimensions, different chroma sampling, separate and interleaved scans, refinement and restart markers. The encoder checks validate headers, sampling, quantization tables, byte stuffing, odd dimensions, padded rows and decoded pixels against Pillow.

The parser and decoder follow [ITU-T T.81](https://www.itu.int/rec/T-REC-T.81-199209-I/en). The implementation is available under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE).
