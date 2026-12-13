param([switch]$NoBrowser)
# 启动水文测报网站：容器 + 入库程序 + Web + 浏览器
$ErrorActionPreference = "Continue"
$WORK = "D:\1.3.9\deepseek-harness\default-workspace"
$PY = "C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$URL = "http://127.0.0.1:8080"

function Test-Container($name) {
    $out = docker inspect -f "{{.State.Running}}" $name 2>$null
    return ($out -eq "true")
}

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  巩乃斯河上游流域水文自动测报系统" -ForegroundColor Cyan
Write-Host "  正在启动：数据库 / MQTT / 网站" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

Set-Location $WORK

Write-Host "[1/4] 检查 Docker 容器..." -ForegroundColor Yellow
foreach ($c in @("kunes-pg", "kunes-emqx")) {
    if (Test-Container $c) {
        Write-Host "  [OK] $c 已运行" -ForegroundColor Green
    } else {
        docker start $c 2>$null | Out-Null
        Start-Sleep -Seconds 2
        if (Test-Container $c) {
            Write-Host "  [OK] $c 已启动" -ForegroundColor Green
        } else {
            Write-Host "  [!] $c 未运行，请先启动 Docker Desktop 后重试" -ForegroundColor Red
        }
    }
}

Write-Host ""
Write-Host "[2/4] 结束旧的网站与入库进程..." -ForegroundColor Yellow
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -like "*ingest.py*" -or $_.CommandLine -like "*webapp\app.py*" -or $_.CommandLine -like "*keepalive.py*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1
Write-Host "  [OK]" -ForegroundColor Green

Write-Host ""
Write-Host "[3/4] 启动入库程序与网站..." -ForegroundColor Yellow
Start-Process -FilePath $PY -ArgumentList "work\kunes_iot\bridge\ingest.py" `
    -WorkingDirectory $WORK -WindowStyle Hidden `
    -RedirectStandardOutput "$WORK\work\kunes_iot\ingest.out.log" `
    -RedirectStandardError "$WORK\work\kunes_iot\ingest.err.log"
Start-Process -FilePath $PY -ArgumentList "work\kunes_iot\simulator\keepalive.py" `
    -WorkingDirectory $WORK -WindowStyle Hidden `
    -RedirectStandardOutput "$WORK\work\kunes_iot\keepalive.out.log" `
    -RedirectStandardError "$WORK\work\kunes_iot\keepalive.err.log"
Start-Process -FilePath $PY -ArgumentList "work\kunes_iot\webapp\app.py" `
    -WorkingDirectory $WORK -WindowStyle Hidden `
    -RedirectStandardOutput "$WORK\work\kunes_iot\web.log" `
    -RedirectStandardError "$WORK\work\kunes_iot\web.err.log"

$ok = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "$URL/login" -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
        if ($r.StatusCode -eq 200) { $ok = $true; break }
    } catch { }
}
if ($ok) {
    Write-Host "  [OK] 网站已启动：$URL" -ForegroundColor Green
} else {
    Write-Host "  [!] 网站未启动成功，请查看 work\kunes_iot\web.err.log" -ForegroundColor Red
}

Write-Host ""
if (-not $NoBrowser) {
    Write-Host "[4/4] 打开浏览器..." -ForegroundColor Yellow
    Start-Process $URL
}

Write-Host ""
Write-Host "登录账号：admin / admin123" -ForegroundColor White
Write-Host "EMQX 管理台：http://127.0.0.1:18083  (admin / Kunes@2026)" -ForegroundColor White
Write-Host "局域网访问：http://192.168.1.11:8080" -ForegroundColor White
Write-Host ""
Write-Host "如需停止，请运行“停止水文测报网站.bat”" -ForegroundColor Gray
Start-Sleep -Seconds 4
