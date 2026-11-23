param(
    [ValidateSet('Build','Setup','Visuals','ImportAssets','ImportCharacter','ImportVariants','GhostMaterial','Test','Play','Capture','Drawings','BridgeMeasure')][string]$Action = 'Play',
    [string]$EngineRoot = $env:SKETCHWORLD_ENGINE_ROOT,
    [string]$MeasureDir = '',
    # ImportVariants: choose the model set and the JSON report path (default Validation\import_variants.json)
    [ValidateSet('variants','graveyard','world_dressing')][string]$ImportSet = 'variants',
    [string]$ImportOut = ''
)
if (-not $EngineRoot) { $EngineRoot = 'D:\epic\UE_5.8' }
$projectDir = Split-Path -Parent $PSScriptRoot
$projectFile = Join-Path $projectDir 'SketchWorld.uproject'
$validationDir = Join-Path $projectDir 'Validation'
New-Item -ItemType Directory -Path $validationDir -Force | Out-Null
$timer = [Diagnostics.Stopwatch]::StartNew()
$drawingsDir = [IO.Path]::GetFullPath((Join-Path $projectDir '..\..\experiments\sketch_revision\artifacts\unreal'))
Write-Host "Action: $Action | Project: $projectFile"
if ($Action -eq 'BridgeMeasure' -and ([string]::IsNullOrWhiteSpace($MeasureDir) -or -not (Test-Path -LiteralPath $MeasureDir -PathType Container))) {
    # R-20: without a measurement folder the probe test only logs 'nothing measured' and would pass.
    Write-Host "BridgeMeasure needs -MeasureDir <existing folder with *.json scenes>; got '$MeasureDir'"
    exit 1
}
switch ($Action) {
    'Build' { & "$EngineRoot\Engine\Build\BatchFiles\Build.bat" SketchWorldEditor Win64 Development $projectFile -WaitMutex -NoHotReloadFromIDE }
    'Setup' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -run=pythonscript "-script=$PSScriptRoot\setup_demo.py" -unattended -nop4 -NullRHI -nosound "-abslog=$validationDir\setup.log" }
    'Visuals' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -run=pythonscript "-script=$PSScriptRoot\setup_visuals.py" -unattended -nop4 -NullRHI -nosound "-abslog=$validationDir\visuals.log" }
    'ImportCharacter' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -run=pythonscript "-script=$PSScriptRoot\import_character.py" -unattended -nop4 -NullRHI -nosound "-abslog=$validationDir\import_character.log" }
    'GhostMaterial' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -run=pythonscript "-script=$PSScriptRoot\make_ghost_material.py" -unattended -nop4 -NullRHI -nosound "-abslog=$validationDir\ghost_material.log" }
    'ImportVariants' { $env:SKETCH_IMPORT_SET = $ImportSet; $env:SKETCH_IMPORT_OUT = $ImportOut; & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -run=pythonscript "-script=$PSScriptRoot\import_variants.py" -unattended -nop4 -NullRHI -nosound "-abslog=$validationDir\import_variants.log" }
    'ImportAssets' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -run=pythonscript "-script=$PSScriptRoot\import_assets.py" -unattended -nop4 -NullRHI -nosound "-abslog=$validationDir\import_assets.log" }
    'Test' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -unattended -nop4 -NullRHI -nosound '-ExecCmds=Automation RunTests SketchWorld.MVP' '-TestExit=Automation Test Queue Empty' "-ReportExportPath=$validationDir\Automation" "-abslog=$validationDir\tests.log" }
    'BridgeMeasure' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile -unattended -nop4 -NullRHI -nosound '-ExecCmds=Automation RunTests SketchWorld.R20' '-TestExit=Automation Test Queue Empty' "-SketchBridgeMeasureDir=$MeasureDir" "-ReportExportPath=$validationDir\AutomationR20" "-abslog=$validationDir\bridge_measure.log" }
    'Play' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor.exe" $projectFile /Game/SketchWorld/Maps/Demo -game -windowed -ResX=1280 -ResY=960 }
    'Capture' { & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile /Game/SketchWorld/Maps/Demo -game -windowed -ResX=1280 -ResY=960 -unattended -nosound -SketchWalkProbe "-SketchCaptureDir=$validationDir" "-abslog=$validationDir\capture.log" }
    'Drawings' {
        New-Item -ItemType Directory -Path $drawingsDir -Force | Out-Null
        & "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $projectFile /Game/SketchWorld/Maps/Demo -game -windowed -ResX=1280 -ResY=960 -unattended -nosound '-SketchBaseline=drawing_a.json' '-SketchRevision=drawing_b.json' "-SketchCaptureDir=$drawingsDir" "-abslog=$drawingsDir\capture.log"
    }
}
$code = $LASTEXITCODE
if ($Action -eq 'Test' -and $code -eq 0) {
    $reportPath = Join-Path $validationDir 'Automation\index.json'
    if (-not (Test-Path -LiteralPath $reportPath)) { $code = 1 }
    else {
        $report = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
        if ($report.failed -gt 0 -or $report.notRun -gt 0 -or $report.inProcess -gt 0 -or $report.tests.Count -lt 1) { $code = 1 }
    }
}
if ($Action -eq 'BridgeMeasure') {
    # R-20: the probe test must have run and passed (the report is written even when the exit code is 0).
    $reportPath = Join-Path $validationDir 'AutomationR20\index.json'
    if (-not (Test-Path -LiteralPath $reportPath)) { $code = 1 }
    else {
        $report = Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
        if ($report.failed -gt 0 -or $report.tests.Count -lt 1) { $code = 1 }
    }
}
if ($Action -eq 'Drawings' -and $code -eq 0) {
    $captureText = Get-Content -LiteralPath (Join-Path $drawingsDir 'capture.log') -Raw
    if ($captureText -notmatch 'SketchWorld Scene r1' -or $captureText -notmatch 'SketchWorld Scene r2') { $code = 1 }
    foreach ($name in @('baseline_unreal.png','revision_unreal.png')) {
        if (-not (Test-Path -LiteralPath (Join-Path $drawingsDir $name))) { $code = 1 }
    }
}
Write-Host "Completed: $Action | elapsed $([math]::Round($timer.Elapsed.TotalSeconds,2)) seconds | exit $code"
exit $code
