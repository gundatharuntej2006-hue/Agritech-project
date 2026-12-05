# Starts the API on :8000 (real artifacts/ if present, otherwise artifacts_demo/) and, if Role D's
# frontend exists, the UI on :5173. Run from anywhere:  .\scripts\run_dev.ps1
$root = Split-Path -Parent $PSScriptRoot
$py = if (Test-Path "$root\.venv\Scripts\python.exe") { "$root\.venv\Scripts\python.exe" } else { "py" }
$art = if (Test-Path "$root\artifacts\metrics.json") { "artifacts" } else { "artifacts_demo" }
if ($art -eq "artifacts_demo" -and -not (Test-Path "$root\artifacts_demo\metrics.json")) {
    & $py "$root\scripts\make_demo_artifacts.py"
}
Write-Host "API serves $art"
Start-Process powershell -WorkingDirectory $root -ArgumentList "-NoExit", "-Command",
    "`$env:ARTIFACT_DIR='$art'; & '$py' -m uvicorn backend.app.main:app --reload --port 8000"
if (Test-Path "$root\frontend\package.json") {
    Start-Process powershell -WorkingDirectory "$root\frontend" -ArgumentList "-NoExit", "-Command", "npm run dev"
}
Write-Host "API docs http://localhost:8000/docs   UI http://localhost:5173"
