# Troubleshooting

All codec errors are `ValueError`. Common messages:

| Message | Cause |
|---|---|
| `invalid JPEG start of image` | The data does not begin with `FF D8`; it is probably not a JPEG. |
| `JPEG image exceeds the pixel budget` | `width * height` is larger than `max_pixels`. |
| `unsupported JPEG coding mode` | The frame is not baseline (SOF0) or progressive (SOF2), for example extended, lossless or arithmetic. |
| `JPEG decode requires known height and one or three 8-bit components` | CMYK or YCCK, a sample depth other than 8, or deferred height. |
| `unsupported JPEG marker` | A segment the decoder does not handle, such as arithmetic conditioning or a deferred line count. |
| `unsupported JPEG Adobe color transform` | The Adobe marker asks for a transform other than RGB or YCbCr. |
| `invalid JPEG 8-bit quantization table` | The file has a 16-bit or malformed quantization table. |
| `JPEG scan data is incomplete` | The image ended before every component had a scan. |
| `JPEG input contains a value outside octet range` | A list element is not in 0 to 255. |
| `invalid JPEG source stride or storage` | Encoding: `stride` is under `width * channels`, or `pixels` is shorter than `height * stride`. |
| `JPEG 4:2:0 requires RGB8 input` | Encoding: `subsample_420` was requested for grayscale. |

Truncated files raise an error; there is no partial decode.

## The picture is rotated

EXIF orientation is not read. Rotate the pixels yourself if your files rely on it.
