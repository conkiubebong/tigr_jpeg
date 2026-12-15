# Builds and runs tests/bench_jpeg.tg natively, then prints the Pillow / OpenCV reference.
#   powershell -NoProfile -File tests\bench_jpeg.ps1 [-Python <python.exe>]
param([string]$Daomai = 'daomai', [string]$Python = 'python')
Set-Location (Split-Path -Parent $PSScriptRoot)
New-Item -ItemType Directory -Force work | Out-Null
& $Python tests\bench_ref.py
& $Daomai build --path . tests/bench_jpeg.tg --release -o work/bench_jpeg.exe | Out-Host
& .\work\bench_jpeg.exe | Select-Object -Last 4
