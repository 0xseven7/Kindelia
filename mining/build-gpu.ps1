$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$nvcc = (Get-Command nvcc.exe -ErrorAction Stop).Source
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vs) { throw 'MSVC C++ build tools not found' }
$vcvars = Join-Path $vs 'VC\Auxiliary\Build\vcvars64.bat'
$compiler = Get-ChildItem (Join-Path $vs 'VC\Tools\MSVC') -Directory | Sort-Object Name -Descending | Select-Object -First 1
$ccbin = Join-Path $compiler.FullName 'bin\Hostx64\x64'
New-Item -ItemType Directory -Force (Join-Path $root 'build') | Out-Null
$lines = @('@echo off', "call `"$vcvars`" >nul", 'if errorlevel 1 exit /b 1', "`"$nvcc`" --use-local-env -ccbin `"$ccbin`" -O3 -arch=sm_86 -std=c++17 `"$PSScriptRoot\miner.cu`" -o `"$root\build\kindelia-gpu.exe`"")
$script = Join-Path $root 'build\compile-gpu.cmd'
$lines | Set-Content -LiteralPath $script -Encoding ascii
& cmd.exe /c $script
if ($LASTEXITCODE -ne 0) { throw 'CUDA build failed' }
