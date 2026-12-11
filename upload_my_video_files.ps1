Add-Type -AssemblyName System.Windows.Forms
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Pick-File($title, $filter) {
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = $title
    $dlg.Filter = $filter
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        return $dlg.FileName
    }
    return ""
}

Write-Host "=== 1. Apni Script (.txt) select karein (Cancel dabayein agar skip karna ho) ===" -ForegroundColor Cyan
$txtPath = Pick-File "Select Script (.txt)" "Text Scripts (*.txt)|*.txt|All files (*.*)|*.*"

Write-Host "=== 2. Apna Voiceover (.mp3/.wav/.m4a) select karein (Cancel dabayein agar AI voice use karni ho) ===" -ForegroundColor Cyan
$audPath = Pick-File "Select Voiceover Audio" "Audio Files (*.mp3;*.wav;*.m4a;*.aac;*.ogg;*.flac;*.opus;*.webm)|*.mp3;*.wav;*.m4a;*.aac;*.ogg;*.flac;*.opus;*.webm|All files (*.*)|*.*"

if (-not $txtPath -and -not $audPath) {
    Write-Host "Koi file select nahi hui — kuch upload nahi kiya." -ForegroundColor Yellow
    exit 0
}

$inDir = Join-Path $PSScriptRoot "inputs"
# Clean old uploaded script/audio/storyboard files before adding the new video inputs
Get-ChildItem -Path $inDir -File | Where-Object {
    $_.Name -notin @(".gitkeep", "README.md") -and (
        ($txtPath -and ($_.Extension -in ".txt", ".json")) -or
        ($audPath -and ($_.Extension -in ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus", ".webm"))
    )
} | Remove-Item -Force

if ($txtPath) {
    # Remove stale storyboard/blueprint so the new uploaded .txt is always used cleanly
    Get-ChildItem -Path $inDir -Filter "*.json" -File | Remove-Item -Force
    Copy-Item -LiteralPath $txtPath -Destination (Join-Path $inDir "script.txt") -Force
    Write-Host "[OK] Copied Script -> inputs\script.txt" -ForegroundColor Green
}

if ($audPath) {
    $ext = [System.IO.Path]::GetExtension($audPath).ToLower()
    Copy-Item -LiteralPath $audPath -Destination (Join-Path $inDir "voiceover$ext") -Force
    Write-Host "[OK] Copied Voice  -> inputs\voiceover$ext" -ForegroundColor Green
}

Write-Host ""
Write-Host "GitHub par push ho raha hai..." -ForegroundColor Cyan
git pull --rebase origin main
git add -A inputs/
$pending = git status --porcelain inputs/
if ($pending) {
    git commit -m "Upload creator script and voiceover from PC"
    git push origin main
    Write-Host ""
    Write-Host "SUCCESS! Files GitHub inputs/ mein upload ho gayi hain." -ForegroundColor Green
} else {
    Write-Host "Files pehle se GitHub par up-to-date hain." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Ab GitHub -> Actions -> Step 2 -> Run workflow mein yeh settings rakhein:" -ForegroundColor White
if ($txtPath) { Write-Host "  script_mode : upload_inputs_txt" -ForegroundColor Green } else { Write-Host "  script_mode : from_voiceover (ya ai_generate)" -ForegroundColor Yellow }
if ($audPath) { Write-Host "  voice_mode  : uploaded_in_inputs" -ForegroundColor Green } else { Write-Host "  voice_mode  : gemini_tts" -ForegroundColor Yellow }
