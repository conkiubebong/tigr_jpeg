# tigr-jpeg documentation

- [Decoding and probing](decoding.md): read dimensions, decode to pixels, limit memory.
- [Encoding](encoding.md): pixel layout, quality, subsampling.
- [Platforms and compiler](platforms.md): what is tested and what is needed for ARM.
- [Troubleshooting](troubleshooting.md): error messages and their causes.
- [Developing](developers.md): how the code is organised and how to run the tests.

## Scope

| Supported | Not supported |
|---|---|
| Decoding 8-bit baseline (SOF0) and progressive (SOF2) Huffman JPEG, 1 or 3 components | CMYK and YCCK, arithmetic coding, lossless, extended sequential (SOF1), deferred height |
| Encoding baseline JFIF from Gray8 or RGB8 | Progressive encoding, custom tables, writing metadata such as EXIF |
| Reading a frame header | Reading EXIF or other metadata |

The [module map](../MODULE_MAP.md) lists each source file.
