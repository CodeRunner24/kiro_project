param([int]$Port = 17841)
$ErrorActionPreference = 'Stop'
Write-Host "Rota Atolyesi: http://127.0.0.1:$Port/"
& python -u (Join-Path $PSScriptRoot 'server.py') --port $Port
exit $LASTEXITCODE
