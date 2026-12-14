# Encoding

```
jpeg_encode(pixels: bytearray, width: int, height: int, channels: int, stride: int,
            quality: int = 85, subsample_420: bool = False) -> bytearray
```

The result is a new `bytearray` holding a complete JFIF file with one baseline scan and the standard Annex K Huffman tables.

| Argument | Rules |
|---|---|
| `pixels` | Gray8 or interleaved RGB8, top row first. At least `height * stride` bytes, including the padding of the last row. |
| `width`, `height` | 1 to 65535. |
| `channels` | 1 (grayscale) or 3 (RGB). There is no alpha input. |
| `stride` | Bytes from one row to the next, at least `width * channels`. Padding is skipped. |
| `quality` | 1 to 100. |
| `subsample_420` | `False` gives 4:4:4. `True` gives 4:2:0 and needs RGB input. |

Invalid arguments raise `ValueError` before anything is encoded.

## Save an RGB image

This program writes a 64 x 48 gradient to `gradient.jpg`.

```tigr
import fs
from jpeg import jpeg_encode

def main() -> None:
    width: int = 64
    height: int = 48
    pixels: bytearray = bytearray(width * height * 3)
    for y in range(height):
        for x in range(width):
            at: int = (y * width + x) * 3
            pixels[at] = u8(x * 4)
            pixels[at + 1] = u8(y * 5)
            pixels[at + 2] = u8(128)
    encoded: bytearray = jpeg_encode(pixels, width, height, 3, width * 3, 90, True)
    output: list[int] = []
    for octet in encoded:
        output.append(int(octet))
    fs.write_bytes("gradient.jpg", output)
    print(len(output) > 0)

main()
```

## Rows with padding

Pass the real row distance as `stride`. Here each 10-pixel grayscale row occupies 16 bytes.

```tigr
from jpeg import JpegInfo, jpeg_encode, jpeg_probe

def main() -> None:
    pixels: bytearray = bytearray(16 * 4)
    encoded: bytearray = jpeg_encode(pixels, 10, 4, 1, 16)
    data: list[int] = []
    for octet in encoded:
        data.append(int(octet))
    info: JpegInfo = jpeg_probe(data)
    print(info.width, info.height, info.components)    # 10 4 1

main()
```

## Re-encoding a decoded image

A `JpegImage` has no padding, so pass `image.width * image.channels` as the stride. Re-encoding is lossy and does not keep the original metadata.

```tigr
import fs
from jpeg import JpegImage, jpeg_decode, jpeg_encode

def main() -> None:
    image: JpegImage = jpeg_decode(fs.read_bytes("photo.jpg"))
    encoded: bytearray = jpeg_encode(image.pixels, image.width, image.height,
                                     image.channels, image.width * image.channels, 70)
    output: list[int] = []
    for octet in encoded:
        output.append(int(octet))
    fs.write_bytes("smaller.jpg", output)
    print(image.width, image.height)

main()
```
