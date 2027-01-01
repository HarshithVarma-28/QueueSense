$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path "packages\dist" | Out-Null

Write-Host "Building Python Wheel & Source Distribution..." -ForegroundColor Cyan
python -m pip wheel --no-deps --wheel-dir packages\dist .
if ($LASTEXITCODE -ne 0) { throw "Wheel build failed" }

Write-Host "Building ESP32 Firmware & Hardware Kit ZIP..." -ForegroundColor Cyan
Compress-Archive -Path firmware,hardware,simulation,README.md,LICENSE -DestinationPath "packages\dist\QueueSense-Firmware.zip" -Force

Write-Host "Built packages in packages\dist:" -ForegroundColor Green
Get-ChildItem packages\dist | Select-Object Name, Length
