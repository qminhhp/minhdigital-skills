Set-Location -Path $PSScriptRoot
$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) { & py -3 install.py @args } else { & python install.py @args }
