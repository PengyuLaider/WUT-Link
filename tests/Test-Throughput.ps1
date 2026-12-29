#Requires -Version 5.1
param([Parameter(Mandatory)][string]$InstallDir)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
# Only read the current connection and OS byte counters. No scan, connection, HTTP or speed test.
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$app=[Reflection.Assembly]::LoadFrom((Join-Path $InstallDir 'WutLink.exe'))
$lib=[Reflection.Assembly]::LoadFrom((Join-Path $InstallDir 'Wut.Wlan.dll'))
$radio=[Activator]::CreateInstance($lib.GetType('WorkWifi.WlanClient'))
try {
    $adapter=$radio.GetAdapters() | Where-Object { $_.State -eq 'Connected' -and $_.Ssid } | Select-Object -First 1
    if(-not $adapter){throw 'Please run the optional counter test with a connected WLAN adapter.'}
    $source=$app.GetType('WutLink.Shell+Counters')
    $before=$source::Read($adapter.Ssid)
    Start-Sleep -Milliseconds 2100
    $after=$source::Read($adapter.Ssid)
    if($null -eq $before -or $null -eq $after -or $before.Adapter -ne $adapter.Id -or $after.Adapter -ne $adapter.Id){throw 'No matching wireless counters.'}
    if($before.Tick -ge $after.Tick -or $before.In -gt $after.In -or $before.Out -gt $after.Out){throw 'Invalid counter interval.'}
    if($null -ne $source::Read('')){throw 'Disconnected adapter returned counters.'}
    'PASS current WLAN matched by GUID, two read-only samples and disconnected state'
} finally { $radio.Dispose() }
