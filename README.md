# tigr-jpeg

JPEG for Tigr, written in Tigr with no system codec: read frame headers, decode baseline and progressive Huffman JPEG to Gray8 or RGB8, and encode baseline JPEG.

## Install

No version has been released yet. Use a checkout of this repository: pass it with `--path`, or copy the `jpeg/` directory into your project's `modules/` directory.

```
daomai build app.tg --path path/to/tigr-jpeg
```

## Quick start

```tigr
from jpeg import JpegImage, jpeg_decode, jpeg_encode

def main() -> None:
    pixels: bytearray = bytearray(8 * 8)                  # one black Gray8 tile
    encoded: bytearray = jpeg_encode(pixels, 8, 8, 1, 8)
    data: list[int] = []
    for octet in encoded:
        data.append(int(octet))
    image: JpegImage = jpeg_decode(data)
    print(image.width, image.height, image.channels)      # 8 8 1

main()
```

The decoder and the probe take a `list[int]` of bytes (0 to 255); pixels and encoded output are `bytearray`.

## Imports

| Import | Gives | Pages |
|---|---|---|
| `jpeg` | `jpeg_probe`, `jpeg_decode`, `jpeg_encode`, `JpegInfo`, `JpegImage` | [Decoding](jpeg/docs/decoding.md), [Encoding](jpeg/docs/encoding.md) |

Full index: [jpeg/docs/README.md](jpeg/docs/README.md). Licence: [MIT](jpeg/LICENSE-MIT) or [Apache-2.0](jpeg/LICENSE-APACHE).
