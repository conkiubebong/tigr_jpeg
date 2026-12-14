# Platforms and compiler

The module is pure Tigr and depends on no other module and no system codec.

The [conformance workflow](../../.github/workflows/conformance.yml) cross-builds the test programs for six targets and is set up to run the reference tests on four of them:

| Target | Built by the workflow | Tests run by the workflow |
|---|---|---|
| Windows x64 | yes | yes |
| Linux x64 | yes | yes |
| macOS x64 | yes | yes |
| macOS arm64 | yes | yes |
| Android arm64 | yes | no |
| Android armv7 | yes | no |

`update.json` lists no verified targets yet, because no version has been released.

## Compiler

For ARM targets use a DaoMai compiler that includes the ARM buffer operations from Tigr commit `5b61942` or later.
