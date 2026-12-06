Set-Location -Path $PSScriptRoot
$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) { & py -3 cai-dat.py @args } else { & python cai-dat.py @args }
