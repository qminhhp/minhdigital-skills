Set-Location -Path $PSScriptRoot
$py = $null
foreach ($c in @("python", "py")) {
  if (Get-Command $c -ErrorAction SilentlyContinue) {
    & $c -c "import sys" 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $py = $c; break }
  }
}
if (-not $py) { Write-Host "Chua co Python chay duoc (python.exe cua Microsoft Store khong tinh). Tai Python tai python.org, tick Add Python to PATH, mo lai cua so lenh roi chay lai."; exit 1 }
& $py cai-dat.py @args
exit $LASTEXITCODE
