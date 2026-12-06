# Start the API and the demo page with a hosted model (OpenRouter) instead of the local one.
# For the video only. The project default (.env) stays on the local Ollama model, and every
# reported result was produced by the local model.
#
# Needs a line  OPENROUTER_API_KEY=...  in .env (the file is not committed).
#
#   .\scripts\start_demo.ps1
#   .\scripts\start_demo.ps1 -Model "some/other-model"

param([string]$Model = "anthropic/claude-haiku-5.5")

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$hasKey = (Get-Content "$root\.env" -ErrorAction SilentlyContinue) -match '^\s*OPENROUTER_API_KEY\s*=\s*\S+'
if (-not $hasKey -and -not $env:OPENROUTER_API_KEY) {
    Write-Error "OPENROUTER_API_KEY is missing. Add the line OPENROUTER_API_KEY=... to .env, then run again."
    exit 1
}

$env:PYTHONPATH = "src"
$env:PAPERFINDER_LLM_API = "openai"
$env:PAPERFINDER_LLM_BASE_URL = "https://openrouter.ai/api/v1"
$env:PAPERFINDER_LLM_MODEL = $Model
$env:PAPERFINDER_LLM_API_KEY_ENV = "OPENROUTER_API_KEY"
$env:PAPERFINDER_LLM_MAX_TOKENS = "4000"   # Haiku answers are longer than the local model's; 1500 truncates the JSON

# stop anything left over from an earlier start
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*paperfinder.api:app*' -or $_.CommandLine -like '*demo_ui.py*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep 1

$py = "$root\.venv\Scripts\python.exe"
Start-Process $py -ArgumentList "-m uvicorn paperfinder.api:app --port 8000" -WindowStyle Minimized
Start-Process $py -ArgumentList "scripts\demo_ui.py" -WindowStyle Minimized
Start-Sleep 4
Write-Host "Model: $Model (hosted, OpenRouter)"
Write-Host "Demo page: http://127.0.0.1:8001/"
