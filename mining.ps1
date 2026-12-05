$ErrorActionPreference = 'Stop'
$python = Get-ChildItem "$env:USERPROFILE\.pyenv\pyenv-win\versions\*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
if ($python) { $exe = $python.FullName } else { $exe = (Get-Command python -ErrorAction Stop).Source }
& $exe "$PSScriptRoot\mining\manage.py" @args
exit $LASTEXITCODE
