# 停止水文测报网站
param([switch]$WithContainers)

$ErrorActionPreference = "Continue"
Write-Host "正在停止网站与入库程序..." -ForegroundColor Yellow
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -like "*ingest.py*" -or $_.CommandLine -like "*webapp\app.py*" -or $_.CommandLine -like "*keepalive.py*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Write-Host "  [OK] 已停止" -ForegroundColor Green

if ($WithContainers) {
    Write-Host "正在停止容器..." -ForegroundColor Yellow
    docker stop kunes-emqx 2>$null | Out-Null
    docker stop kunes-pg 2>$null | Out-Null
    Write-Host "  [OK] 容器已停止" -ForegroundColor Green
}
