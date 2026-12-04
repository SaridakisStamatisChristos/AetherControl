param([string]$OfflineWheelhouse)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
python -m venv (Join-Path $root '.venv')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$py = Join-Path $root '.venv/Scripts/python.exe'
if ($OfflineWheelhouse) {
  & $py (Join-Path $root 'scripts/verify_wheelhouse.py') $OfflineWheelhouse
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
  & $py -m pip install --disable-pip-version-check --no-index --find-links $OfflineWheelhouse --constraint (Join-Path $OfflineWheelhouse 'requirements.txt') 'aethercontrol[studio]==1.0.0rc1'
} else {
  $tag = & $py -c 'import sys; print(f"{sys.platform}-py{sys.version_info.major}{sys.version_info.minor}")'
  $constraints = Join-Path $root "requirements/$tag.txt"
  if (Test-Path $constraints) { & $py -m pip install --disable-pip-version-check --constraint $constraints "$root[studio]" }
  else { & $py -m pip install --disable-pip-version-check "$root[studio]" }
}
exit $LASTEXITCODE
