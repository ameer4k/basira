# Saves the Gemini API key from the clipboard into .env (git-ignored), then clears the clipboard.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$k = (Get-Clipboard | Out-String).Trim()
if ($k.Length -lt 30 -or $k -match '\s') {
    Write-Host "Clipboard does not contain an API key. Copy it in AI Studio (aistudio.google.com/apikey) first."
    exit 1
}
$lines = @()
if (Test-Path .env) { $lines = @(Get-Content .env | Where-Object { $_ -notmatch '^GEMINI_API_KEY=' }) }
$lines += "GEMINI_API_KEY=$k"
[System.IO.File]::WriteAllLines((Join-Path (Get-Location) ".env"), $lines)   # UTF-8 without BOM
Set-Clipboard -Value " "
Write-Host "Key saved to .env (length $($k.Length)); clipboard cleared."
