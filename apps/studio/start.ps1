param(
    [ValidateRange(1,65535)][int]$Port = 3017,
    [string]$PythonExe = ''
)
$root = Resolve-Path "$PSScriptRoot\..\.."
if (-not $env:REFLEX_UPLOADED_FILES_DIR) { $env:REFLEX_UPLOADED_FILES_DIR = Join-Path $root 'runtime\studio_uploads' }
New-Item -ItemType Directory -Force $env:REFLEX_UPLOADED_FILES_DIR | Out-Null
if (-not [Environment]::GetEnvironmentVariable('UE-LocalDataCachePath')) {
    $cache = Join-Path $root 'runtime\ue_ddc'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath', $cache)
}
if ($PythonExe) {
    $PythonExe = (Resolve-Path -LiteralPath $PythonExe -ErrorAction Stop).Path
} else {
    $PythonExe = "$PSScriptRoot\.venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $PythonExe)) {
        python -m venv --system-site-packages "$PSScriptRoot\.venv"
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $PythonExe -m pip install -r "$PSScriptRoot\requirements.txt"
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
}
Push-Location $PSScriptRoot
try {
    & $PythonExe -m reflex run --env prod --frontend-port $Port --backend-port $Port
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
