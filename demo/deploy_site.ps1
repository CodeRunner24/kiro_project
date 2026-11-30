# Build, check and publish the Sketch World site to Cloudflare Pages (project: sketch-world-frankenstein).
#   powershell -File demo/deploy_site.ps1 [-YouTube VIDEO_ID] [-SkipBuild]
# The token comes from $env:CLOUDFLARE_API_TOKEN or a hidden prompt. It is never written to disk.
param([string]$YouTube = "", [switch]$SkipBuild)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root "apps/studio/.venv/Scripts/python.exe"
$dist = Join-Path $root "runtime/site-dist"
$wrangler = Join-Path $root "runtime/frankenstein-demo/cloudflare-cli/node_modules/wrangler/bin/wrangler.js"

if (-not $SkipBuild) {
    $args = @("-u", (Join-Path $root "demo/build_site.py"))
    if ($YouTube) { $args += @("--youtube", $YouTube) }
    & $python @args
    if ($LASTEXITCODE -ne 0) { throw "Site build failed" }
}
& $python -u (Join-Path $root "demo/validate_site.py") --dir $dist
if ($LASTEXITCODE -ne 0) { throw "Site validation failed; not publishing" }

if (-not $env:CLOUDFLARE_API_TOKEN) {
    $secure = Read-Host "Cloudflare API token (Pages: Edit)" -AsSecureString
    $env:CLOUDFLARE_API_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}
$env:WRANGLER_SEND_METRICS = "false"
if (Test-Path $wrangler) {
    node $wrangler pages deploy $dist --project-name sketch-world-frankenstein --branch main --commit-dirty=true
} else {
    npx --yes wrangler@4 pages deploy $dist --project-name sketch-world-frankenstein --branch main --commit-dirty=true
}
if ($LASTEXITCODE -ne 0) { throw "Upload failed" }
Remove-Item Env:CLOUDFLARE_API_TOKEN
& $python -u (Join-Path $root "demo/validate_site.py") --url "https://sketch-world-frankenstein.pages.dev/"
