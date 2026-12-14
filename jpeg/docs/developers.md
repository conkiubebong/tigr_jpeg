# Developing

## How the code is organised

The public names are re-exported by [`__init__.tg`](../__init__.tg). The [module map](../MODULE_MAP.md) lists every file.

```mermaid
flowchart LR
    subgraph Decoding
        A[markers and tables] --> B{frame type}
        B -->|baseline| C[blocks and inverse DCT]
        B -->|progressive| D[coefficient scans] --> C
        C --> E[chroma interpolation and colour conversion]
    end
    subgraph Encoding
        F[RGB to YCbCr, chroma downsampling] --> G[forward DCT and quantization] --> H[Huffman coding and markers]
    end
```

The parser and decoder follow [ITU-T T.81](https://www.itu.int/rec/T-REC-T.81-199209-I/en).

## Tests

The tests build two native drivers and compare them with Pillow, which is only a test dependency. Run from the repository root.

```sh
daomai build tests/driver.tg --release --strict --path . -o jpeg-test
daomai build tests/encode_driver.tg --release --strict --path . -o jpeg-encode-test
python3 -m pip install Pillow==13.0.0
python3 tests/check.py ./jpeg-test
python3 tests/check_progressive.py ./jpeg-test
python3 tests/check_encode.py ./jpeg-encode-test ./jpeg-test
```

On Windows, give both drivers an `.exe` suffix.

- `check.py` compares independently generated JPEGs and rejects truncated data, bad restart order, malformed tables and exceeded pixel budgets.
- `check_progressive.py` compares equivalent baseline and progressive images, including odd dimensions, different chroma sampling, separate and interleaved scans, refinement and restart markers.
- `check_encode.py` checks headers, sampling, quantization tables, byte stuffing, odd dimensions, padded rows and decoded pixels.
