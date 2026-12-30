<#
Compares DataCard Auditor with asking a language model directly.

    powershell -ExecutionPolicy Bypass -File scripts\compare_with_llm.ps1
    powershell -ExecutionPolicy Bypass -File scripts\compare_with_llm.ps1 -Resume evaluation\verdicts\<folder>

It asks for your API key without showing it. The key is kept only in this window's memory while
the script runs. It is never saved, printed or passed on a command line. Nothing is sent until you
have seen the size of the run and typed yes.
#>
param(
    [string]$BaseUrl = 'https://openrouter.ai/api/v1',
    [string]$Model = 'openai/gpt-oss-120b',
    [double]$SecondsBetweenRequests = 3.5,
    [string]$Resume = ''
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$python = '.venv\Scripts\python.exe'
$manifest = 'evaluation\benchmark\v1.2-short\manifest.json'

if (-not (Test-Path $manifest)) {
    Write-Host 'The checked benchmark does not exist yet. Finish and export the 40 claims first.'
    exit 1
}

Write-Host "Provider: $BaseUrl"
Write-Host "Model:    $Model"
Write-Host 'Size:     about 108 requests, 0.25 to 0.5 million tokens in and up to 0.9 million out.'
Write-Host 'Your provider charges for this unless the model is free. Check its current price first.'
Write-Host ''
$secure = Read-Host 'Paste your API key (it stays hidden)' -AsSecureString
if ($secure.Length -eq 0) { Write-Host 'No key entered. Nothing was sent.'; exit 1 }

$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $env:DATACARD_LLM_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    $env:DATACARD_LLM_BASE_URL = $BaseUrl
    $env:DATACARD_LLM_MODEL = $Model
    $env:DATACARD_LLM_MIN_REQUEST_INTERVAL = $SecondsBetweenRequests.ToString([Globalization.CultureInfo]::InvariantCulture)

    $answer = Read-Host 'Type yes to test the key with one short request and then start the comparison'
    if ($answer -ne 'yes') { Write-Host 'Stopped. Nothing was sent.'; exit 1 }

    & $python -m datacard_auditor.llm.connectivity
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    $options = @('-m', 'datacard_auditor.verdict_eval', '--manifest', $manifest, '--conditions', 'A,C,D', '--live', '--allow-dirty')
    if ($Resume) { $options += @('--resume', $Resume) }
    & $python $options
    exit $LASTEXITCODE
}
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    Remove-Item Env:DATACARD_LLM_API_KEY -ErrorAction SilentlyContinue
}
