# Tigr JPEG module map

| Path | Responsibility |
| --- | --- |
| `jpeg/__init__.tg` | Public `jpeg` import |
| `jpeg/_headers.tg` | Frame geometry, component descriptors and metadata inspection |
| `jpeg/_stream.tg` | Markers, bounded segments and entropy bit input |
| `jpeg/_entropy.tg` | Quantization tables, canonical Huffman decoding and signed amplitudes |
| `jpeg/_transform.tg` | Baseline block decoding and integer inverse DCT |
| `jpeg/_decode.tg` | Scan sequencing, restart handling and plane storage |
| `jpeg/_scan.tg` | Shared scan selectors, MCU geometry and restart validation |
| `jpeg/_progressive.tg` | Spectral selection, coefficient refinement and packed coefficient storage |
| `jpeg/_render.tg` | Chroma interpolation and packed grayscale or RGB output |
| `jpeg/_encode.tg`, `jpeg/_encode_samples.tg` | Encoding API, JFIF headers, MCU order, RGB conversion and chroma downsampling |
| `jpeg/_forward.tg` | Fixed-point forward DCT and quantization |
| `jpeg/_encode_stream.tg`, `jpeg/_encode_tables.tg` | Canonical Huffman encoding, marker output and Annex K tables |
| `tests/driver.tg`, `tests/check.py` | Native interface, reference checks and malformed inputs |
| `tests/check_progressive.py` | Progressive and baseline comparisons, scripted scans and malformed progression |
| `tests/encode_driver.tg`, `tests/check_encode.py` | Native encoder conformance and invalid argument checks |

| `jpeg/docs/` | User documentation; [index](docs/README.md) |
| `jpeg/LICENSE-MIT`, `jpeg/LICENSE-APACHE` | Licence texts |

The codec is independent of other Tigr modules. Pillow is a test dependency.
