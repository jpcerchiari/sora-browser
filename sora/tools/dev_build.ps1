# Development build of Sora in build\src\out\Dev.
#
# out\Default is the official build (ThinLTO + PGO): each incremental build
# spends ~29 minutes linking chrome.dll. out\Dev uses the same args without
# them, as a component build, so a change relinks only the DLL it touches.
# The first run compiles everything (~74 CPU-hours here); later runs only what
# changed. Use out\Default for packaging and release testing.
#
#   powershell -File sora\tools\dev_build.ps1 [-Jobs 4] [-GenOnly] [-Targets chrome,sora_unittests]
param([int]$Jobs = 4, [switch]$GenOnly, [string[]]$Targets = @('chrome'))
# powershell -File passes 'a,b' as one string.
$Targets = @($Targets | ForEach-Object { $_ -split ',' })

$ErrorActionPreference = 'Stop'
$workspace = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$buildDir = Join-Path $workspace 'build'
$sourceTree = Join-Path $buildDir 'src'
$python = Join-Path $buildDir 'venv\Scripts\python.exe'
# gn.exe lives in out\Default; V8's metagen action looks it up on PATH.
$env:Path = "$(Split-Path -Parent $python);$(Join-Path $sourceTree 'third_party\ninja');$(Join-Path $sourceTree 'out\Default');$env:Path"
$env:TEMP = Join-Path $buildDir 'tmp'
$env:TMP = $env:TEMP
$env:vs2022_install = 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools'
$env:VSLANG = '1033'
$env:PYTHONUNBUFFERED = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$atlDirectory = Join-Path $buildDir 'msvc-atl\Contents\VC\Tools\MSVC\14.44.35207\atlmfc'
$env:SORA_LOCAL_ATL = $atlDirectory
$env:INCLUDE = "$(Join-Path $atlDirectory 'include');$env:INCLUDE"
$env:LIB = "$(Join-Path $atlDirectory 'lib\x64');$env:LIB"

Set-Location -LiteralPath $sourceTree

# The official args, minus what makes linking slow.
$overrides = [ordered]@{
  is_official_build  = 'false'
  is_component_build = 'true'
  chrome_pgo_phase   = '0'
  # Non-official builds turn PCH on, and clang 23 reads build/precompile.cc as
  # a module interface unit ("missing 'export module' declaration").
  enable_precompiled_headers = 'false'
}
$lines = Get-Content -LiteralPath 'out\Default\args.gn' |
  Where-Object { $_ -notmatch "^\s*($($overrides.Keys -join '|'))\s*=" }
$gnArgs = (@($lines) + ($overrides.GetEnumerator() | ForEach-Object { "$($_.Key)=$($_.Value)" })) -join "`n"

# build.py's runner loads vcvars and the local toolchain, as the official build.
function Invoke-SoraBuildStep {
  & $python -c "import build, os, sys; os.chdir(build._ROOT_DIR / 'build' / 'src'); build._run_build_process(*sys.argv[1:])" @args
  if ($LASTEXITCODE -ne 0) { throw "$($args -join ' ') failed ($LASTEXITCODE)" }
}

New-Item -ItemType Directory -Force 'out\Dev' | Out-Null
$argsFile = 'out\Dev\args.gn'
if (-not (Test-Path 'out\Dev\build.ninja') -or (Get-Content -Raw $argsFile) -ne "$gnArgs`n") {
  [IO.File]::WriteAllText((Join-Path $sourceTree $argsFile), "$gnArgs`n")
  Push-Location $workspace
  try { Invoke-SoraBuildStep 'out\Default\gn.exe' gen 'out\Dev' --fail-on-unused-args } finally { Pop-Location }
}
if ($GenOnly) { return }

Push-Location $workspace
try { Invoke-SoraBuildStep 'third_party\ninja\ninja.exe' -j $Jobs -C 'out\Dev' @Targets } finally { Pop-Location }
"Built $(Join-Path $sourceTree 'out\Dev\chrome.exe')"
