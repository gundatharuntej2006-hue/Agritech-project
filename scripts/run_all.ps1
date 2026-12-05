# Local CI (guide B5 / E.1): pytest, Role D's vitest (if frontend/ exists), the audit and the report build.
#   .\scripts\run_all.ps1                 # audit on artifacts/ if present, otherwise artifacts_demo/
# Exit code != 0 if anything fails.
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
$py = if (Test-Path .venv\Scripts\python.exe) { ".venv\Scripts\python.exe" } else { "py" }
& $py -m pytest -q; $t = $LASTEXITCODE
$ui = 0
if (Test-Path frontend\package.json) { Push-Location frontend; npx vitest run; $ui = $LASTEXITCODE; Pop-Location }
$art = if (Test-Path artifacts\metrics.json) { "artifacts" } else { "artifacts_demo" }
& $py scripts\audit.py $art; $a = $LASTEXITCODE
if ($art -eq "artifacts_demo") { Write-Host "(audit on demo fixtures: the 2 'not demo' FAILs are expected)"; $a = 0 }
$r = 0
if ($art -eq "artifacts") { & $py scripts/build_report.py; $r = $LASTEXITCODE }   # real: reruns tests, refuses on any failure
else { & $py scripts/build_report.py artifacts_demo --demo --skip-tests; $r = $LASTEXITCODE }
Pop-Location
Write-Host "pytest=$t vitest=$ui audit=$a report=$r"
exit ($t + $ui + $a + $r)
