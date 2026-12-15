# Runs every test of tigr_jpeg from a clean checkout.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tests\run_tests.ps1 [-Daomai PATH] [-Python PATH]
# driver.tg and encode_driver.tg are drivers: the check*.py scripts run them and compare the
# results with Pillow. Needs Python 3 with Pillow (python -m pip install Pillow==13.0.0).
param([string]$Daomai = 'daomai', [string]$Python = '')
$root = Split-Path $PSScriptRoot -Parent

# The first interpreter that can import Pillow. "python" on Windows may be only the Store alias.
$candidates = @($Python)
if ($Python -eq '') {
    $candidates = @('python', 'python3')
    if ($env:LOCALAPPDATA) {
        $candidates += @(Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python3*\python.exe') -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
    }
}
$interpreter = ''
foreach ($c in $candidates) {
    if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { continue }
    try { $found = & $c -c "import importlib.util as u; print(u.find_spec('PIL') is not None)" 2>$null } catch { continue }
    if ($found -eq 'True') { $interpreter = $c; break }
}
if ($interpreter -eq '') { Write-Host 'FAILED: no Python with Pillow found; pass -Python PATH'; exit 1 }

$out = Join-Path ([IO.Path]::GetTempPath()) ('tigr_jpeg-tests-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $out | Out-Null
$env:PYTHONDONTWRITEBYTECODE = '1'
$failed = 0

$decoder = Join-Path $out 'jpeg-test.exe'
$encoder = Join-Path $out 'jpeg-encode-test.exe'
& $Daomai build (Join-Path $PSScriptRoot 'driver.tg') --release --strict --path $root -o $decoder
if ($LASTEXITCODE -ne 0) { Write-Host 'FAILED driver.tg (build)'; $failed++ }
& $Daomai build (Join-Path $PSScriptRoot 'encode_driver.tg') --release --strict --path $root -o $encoder
if ($LASTEXITCODE -ne 0) { Write-Host 'FAILED encode_driver.tg (build)'; $failed++ }

if ($failed -eq 0) {
    & $interpreter (Join-Path $PSScriptRoot 'check.py') $decoder --work $out
    if ($LASTEXITCODE -ne 0) { Write-Host 'FAILED check.py'; $failed++ }
    & $interpreter (Join-Path $PSScriptRoot 'check_progressive.py') $decoder --work $out
    if ($LASTEXITCODE -ne 0) { Write-Host 'FAILED check_progressive.py'; $failed++ }
    & $interpreter (Join-Path $PSScriptRoot 'check_encode.py') $encoder $decoder --work $out
    if ($LASTEXITCODE -ne 0) { Write-Host 'FAILED check_encode.py'; $failed++ }
}

Remove-Item -Recurse -Force $out
if ($failed -gt 0) { Write-Host "FAILED: $failed step(s)"; exit 1 }
Write-Host 'ALL TESTS PASSED'
exit 0
