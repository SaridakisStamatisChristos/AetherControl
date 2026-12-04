param([string]$OfflineWheelhouse)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
python -m venv (Join-Path $root '.venv')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$py = Join-Path $root '.venv/Scripts/python.exe'
if ($OfflineWheelhouse) {
  & $py -m pip install --no-index --find-links $OfflineWheelhouse "$root[studio]"
} else { & $py -m pip install "$root[studio]" }
exit $LASTEXITCODE
