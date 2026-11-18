# Sketch World Studio on http://localhost:3017 (does not touch other Reflex apps on 3000/8000).
$root = Resolve-Path "$PSScriptRoot\..\.."
$env:REFLEX_UPLOADED_FILES_DIR = Join-Path $root 'runtime\studio_uploads'
New-Item -ItemType Directory -Force $env:REFLEX_UPLOADED_FILES_DIR | Out-Null
if (-not (Test-Path "$PSScriptRoot\.venv")) {
    python -m venv --system-site-packages "$PSScriptRoot\.venv"
    & "$PSScriptRoot\.venv\Scripts\python.exe" -m pip install "reflex>=0.8"
}
Push-Location $PSScriptRoot
& "$PSScriptRoot\.venv\Scripts\python.exe" -m reflex run --env prod --frontend-port 3017 --backend-port 3017
Pop-Location
