$ErrorActionPreference = "Stop"
Write-Host "Building QueueSense.exe..." -ForegroundColor Cyan
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Unit tests failed" }

$workDir = Join-Path $env:TEMP "queuesense_pyi_build"
if (Test-Path $workDir) { Remove-Item -Recurse -Force $workDir }

pyinstaller --noconfirm --clean --distpath releases --workpath $workDir desktop/QueueSense.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

if (Test-Path $workDir) { Remove-Item -Recurse -Force $workDir -ErrorAction SilentlyContinue }
Copy-Item -Force ".\releases\QueueSense.exe" ".\releases\QueueSense-Windows-x64-Portable.exe"
Start-Sleep -Seconds 2

Write-Host "Verifying built executable..." -ForegroundColor Cyan
$p = Start-Process -FilePath ".\releases\QueueSense.exe" -ArgumentList "--headless-smoke" -Wait -PassThru
if ($p.ExitCode -ne 0) {
    throw "QueueSense.exe --headless-smoke failed with exit code $($p.ExitCode)"
}
Write-Host "Build & verification succeeded: releases\QueueSense.exe (ExitCode=$($p.ExitCode))" -ForegroundColor Green
