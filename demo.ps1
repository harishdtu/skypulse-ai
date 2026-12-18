param([switch]$Voice,[switch]$Smoke)
Set-Location $PSScriptRoot
$options = @('--execute','--delay','1')
if ($Voice) { $options += @('--voice','.venv/vosk-model-small-en-us-0.15','--ptt') }
if ($Smoke) { $options += '--smoke' }
& .\.venv\Scripts\python.exe -m skypulse @options
exit $LASTEXITCODE
