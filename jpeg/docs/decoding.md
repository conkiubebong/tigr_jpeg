# Decoding and probing

Both functions take the whole file as a `list[int]` of bytes, which is what `fs.read_bytes` returns.

## Probe the header

`jpeg_probe(data: list[int]) -> JpegInfo` stops after validating the first frame header. It does not decode pixels or look at the scan data, so a successful probe does not mean the file will decode.

| Field | Meaning |
|---|---|
| `width`, `height` | Dimensions in pixels. A height of 0 means the height is deferred. |
| `components` | Number of colour components. |
| `sample_depth` | Bits per sample, 2 to 16. |
| `frame_marker` | Low octet of the SOF marker: `0xC0` baseline, `0xC2` progressive. |

This program expects a file named `photo.jpg` in the current directory.

```tigr
import fs
from jpeg import JpegInfo, jpeg_probe

def main() -> None:
    info: JpegInfo = jpeg_probe(fs.read_bytes("photo.jpg"))
    print(info.width, info.height, info.components, info.sample_depth, info.frame_marker)

main()
```

The probe also reads frame types that `jpeg_decode` rejects, so check `frame_marker` if you need to know in advance.

## Decode to pixels

`jpeg_decode(data: list[int], max_pixels: int = 16777216) -> JpegImage`

| Field | Meaning |
|---|---|
| `width`, `height` | Dimensions in pixels. |
| `channels` | 1 (grayscale) or 3 (RGB order). |
| `pixels` | `bytearray` of `width * height * channels` bytes, row by row with no padding. |

```tigr
import fs
from jpeg import JpegImage, jpeg_decode

def main() -> None:
    try:
        image: JpegImage = jpeg_decode(fs.read_bytes("photo.jpg"), 4000000)
        print(image.width, image.height, image.channels)
        print("first sample", int(image.pixels[0]))
    except ValueError as error:
        print("cannot decode:", str(error))

main()
```

## Limiting memory

`max_pixels` caps `width * height`. It is checked when the frame header is read, before the sample buffers are allocated, and an image over the limit raises `ValueError`. The default is 16777216 (4096 x 4096). Set it to what your program can afford when the input is untrusted. A limit below 1 is rejected.

The input itself is already in memory as a list, so limit the file size separately if that matters.

## What the decoder handles

- Transmitted quantization and Huffman tables (8-bit quantizers only), byte stuffing and restart markers.
- Chroma subsampling, with JFIF-style interpolation when upsampling.
- Progressive files: spectral selection and successive approximation scans are accumulated, and the image is returned once the end-of-image marker is reached. There is no partial or preview output.
- Colour: three-component files are converted from YCbCr to RGB. Files marked Adobe RGB, or using the component names `R`, `G`, `B`, are read as RGB when they have no JFIF header.
- `APPn` and comment segments other than the JFIF and Adobe markers are skipped. EXIF orientation is therefore not applied.

Invalid or incomplete data raises `ValueError`; see [Troubleshooting](troubleshooting.md). Sample values can differ slightly from other decoders such as libjpeg, and more so on very narrow subsampled images, where the chroma interpolation differs.
