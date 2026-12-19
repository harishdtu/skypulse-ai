param(
 [ValidateSet("offline","voice","human","human-fast","live","visual","external","bench","check","smoke")]
 [string]$Mode="offline",
 [int]$Budget=0,
 [int]$Mic=-1,
 [ValidateSet('us','in')][string]$Accent='us'
)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$python=".\.venv\Scripts\python.exe"
$model=".venv/vosk-model-small-en-us-0.15"
if ($Accent -eq "in") {$model=".venv/vosk-model-small-en-in-0.4"}
if (!(Test-Path $python)) {throw "Create .venv with Python 3.13 first. See README."}
& $python -c "import tkinter,PIL,aiohttp,sounddevice,vosk,skypulse"
if ($LASTEXITCODE) {throw "Install requirements-win.txt first."}
$options=@("-m","skypulse","--execute","--trace")
switch ($Mode) {
 "check" {
   & $python -m pip check
   if ($LASTEXITCODE) {exit $LASTEXITCODE}
   Write-Output "Vosk model available: $(Test-Path $model)"
   Write-Output "Key configured: $([bool]$env:GEMINI_API_KEY)"
   exit 0
 }
 "external" {& $python -m skypulse.external; exit $LASTEXITCODE}
 "bench" {
   & $python -m skypulse.bench
   if ($LASTEXITCODE) {exit $LASTEXITCODE}
   & $python -m skypulse.experiments 5
   exit $LASTEXITCODE
 }
 "smoke" {$options+="--smoke"}
 {$_ -in @("voice","human","human-fast")} {
   if (!(Test-Path $model)) {throw "Install Vosk model as shown in README."}
   $options+=@("--voice",$model,"--ptt")
   if ($Mic -ge 0) {$options+=@("--mic",$Mic)}
   if ($Mode -eq "human-fast") {$options+=@("--guide","--delay","0.05")}
   if ($Mode -eq "human") {$options+=@("--guide","--delay","2")}
 }
 {$_ -in @("live","visual")} {
   if (!$env:GEMINI_API_KEY -or $Budget -lt 1) {throw "Set GEMINI_API_KEY and approve an explicit -Budget."}
   $options+=@("--live","--budget",$Budget)
   if ($Mode -eq "visual") {$options+="--guide"}
 }
}
if ($Mode -notin @("human","human-fast")) {$options+=@("--delay","1")}
& $python @options
exit $LASTEXITCODE
