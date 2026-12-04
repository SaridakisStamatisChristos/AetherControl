$ErrorActionPreference = 'Stop'
$py = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if ($args.Count -eq 0) { & $py -m aethercontrol studio } else { & $py -m aethercontrol @args }
exit $LASTEXITCODE
