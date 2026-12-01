# Measures a Chromium-based browser's memory with a fixed set of tabs.
#
# Starts the browser with a fresh temporary profile, opens the URLs, waits,
# then sums the private working set of every process of that profile, by
# process type. Only processes started with that profile are counted or
# closed, so a browser the user has open is left alone.
#
#   powershell -File sora\tools\measure_memory.ps1 -Exe <chrome.exe> [-Label x]
#       [-Wait 60] [-Extra '--flag', '--other'] [-Urls a, b]
param(
  [Parameter(Mandatory)][string]$Exe,
  [string]$Label = '',
  [int]$Wait = 60,
  [string[]]$Extra = @(),
  [string[]]$Urls = @(
    'https://en.wikipedia.org/wiki/Brazil',
    'https://github.com/chromium/chromium',
    'https://www.youtube.com/',
    'https://www.reddit.com/r/programming/',
    'https://news.ycombinator.com/',
    'https://developer.mozilla.org/en-US/docs/Web/JavaScript',
    'https://stackoverflow.com/questions',
    'https://www.bbc.com/news',
    'https://www.amazon.com/',
    'https://docs.python.org/3/'
  )
)

$ErrorActionPreference = 'Stop'
$profileDir = Join-Path $env:TEMP ("sora-mem-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
$arguments = @("--user-data-dir=$profileDir", '--no-first-run',
               '--no-default-browser-check') + $Extra + $Urls
$browser = Start-Process -FilePath $Exe -ArgumentList $arguments -PassThru
Start-Sleep -Seconds $Wait

$mine = Get-CimInstance Win32_Process -Filter "Name = 'chrome.exe'" |
  Where-Object { $_.CommandLine -and $_.CommandLine.Contains($profileDir) }
$private = @{}
Get-CimInstance Win32_PerfFormattedData_PerfProc_Process |
  ForEach-Object { $private[[int]$_.IDProcess] = [long]$_.WorkingSetPrivate }

$rows = foreach ($process in $mine) {
  $type = if ($process.CommandLine -match '--type=([a-z-]+)') { $Matches[1] } else { 'browser' }
  if ($type -eq 'renderer' -and $process.CommandLine -match '--extension-process') { $type = 'extension' }
  if ($type -eq 'utility' -and $process.CommandLine -match '--utility-sub-type=([\w.]+)') {
    $type = 'utility:' + ($Matches[1] -split '\.')[-1]
  }
  [pscustomobject]@{ Type = $type; MB = [math]::Round($private[[int]$process.ProcessId] / 1MB, 1) }
}

$total = ($rows | Measure-Object MB -Sum).Sum
"== $Label  processes=$(@($rows).Count)  private MB=$([math]::Round($total))"
$rows | Group-Object Type | Sort-Object { -($_.Group | Measure-Object MB -Sum).Sum } |
  ForEach-Object { "  {0,-28} n={1,-3} {2,7:N0} MB" -f $_.Name, $_.Count, ($_.Group | Measure-Object MB -Sum).Sum }

$mine | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 3
Remove-Item -Recurse -Force $profileDir -ErrorAction SilentlyContinue
