#Requires -Version 5.1
# No client is launched. All action delegates and timing are synthetic.
param([Parameter(Mandatory)][string]$InstallDir,[switch]$CheckInstalledClient)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
Add-Type -Path (Join-Path $InstallDir 'Wut.Wlan.dll')
$assembly=[Reflection.Assembly]::LoadFrom((Join-Path $InstallDir 'WutLink.exe'))
$connection=$assembly.GetType('WutLink.Connection')
$worker=$assembly.GetType('WutLink.Worker')

function Assert-RemoteResult($Value,$Expected,[string]$Context){
    if ($Value -cne $Expected) {throw "$Context returned '$Value', expected '$Expected'"}
}
$script:calls=0
$start=[Func[string]]{ $script:calls++; return 'Starting' }
$policy=[WorkWifi.UuRestartPolicy]::new()
Assert-RemoteResult ($policy.Poll(0,'Running',$start)) 'Running' 'Tray client'
Assert-RemoteResult ($policy.Poll(10,'Missing',$start)) 'Confirming' 'First miss'
Assert-RemoteResult ($policy.Poll(20,'Running',$start)) 'Running' 'Self restart'
Assert-RemoteResult $script:calls 0 'Do not duplicate'
Assert-RemoteResult ($policy.Poll(30,'Missing',$start)) 'Confirming' 'Exit'
Assert-RemoteResult ($policy.Poll(39,'Missing',$start)) 'Confirming' 'Too soon'
Assert-RemoteResult ($policy.Poll(40,'Missing',$start)) 'Starting' 'Recovery'
Assert-RemoteResult ($policy.Poll(50,'Missing',$start)) 'Cooldown' 'Slow start'
Assert-RemoteResult $script:calls 1 'Only one request'
Assert-RemoteResult ($policy.Poll(60,'Running',$start)) 'Running' 'Recheck'
Assert-RemoteResult ($policy.Poll(80,'Missing',$start)) 'Cooldown' 'Crash loop'
Assert-RemoteResult ($policy.Poll(100,'Missing',$start)) 'Starting' 'Second start'
Assert-RemoteResult ($policy.Poll(110,'Missing',$start)) 'Cooldown' 'Second cooldown'
Assert-RemoteResult ($policy.Poll(160,'Missing',$start)) 'Starting' 'Third start'
Assert-RemoteResult ($policy.Poll(230,'Missing',$start)) 'Limited' 'At most three starts in ten minutes'
Assert-RemoteResult $policy.RetryIn 410 'Wait until oldest start expires'
Assert-RemoteResult ($policy.Poll(640,'Missing',$start)) 'Starting' 'Retry after ten minutes'
Assert-RemoteResult $policy.Launches 4 'Launch count'
'PASS normal operation, tray, two misses, slow startup and crash limits'

$policy=[WorkWifi.UuRestartPolicy]::new()
$script:calls=0
foreach($state in 'Paused','Unknown','Running'){
    Assert-RemoteResult ($policy.Poll(0,'Missing',$start)) 'Confirming' 'First miss'
    Assert-RemoteResult ($policy.Poll(12,$state,$start)) $state 'Suppressed'
}
Assert-RemoteResult $script:calls 0 'Paused, unreadable or active session'
Assert-RemoteResult ($policy.Poll(30,'Missing',$start)) 'Confirming' 'Resume'
Assert-RemoteResult ($policy.Poll(40,'Missing',[Func[string]]{return 'Running'})) 'Running' 'Final process recheck'
Assert-RemoteResult $policy.Launches 0 'Final check cancelled'
Assert-RemoteResult ($policy.Poll(50,'Missing',$start)) 'Confirming' 'New miss'
Assert-RemoteResult ($policy.Poll(60,'Missing',[Func[string]]{return 'Untrusted'})) 'Untrusted' 'Signature failure'
Assert-RemoteResult $policy.Launches 0 'Invalid target not launched'
Assert-RemoteResult ($policy.Poll(70,'Missing',$start)) 'Cooldown' 'No repeated verification'
Assert-RemoteResult ($policy.Poll(130,'Missing',[Func[string]]{throw 'fixture'})) 'Failed' 'Start error'
Assert-RemoteResult $policy.Launches 0 'Start error must not count as running'
foreach($path in 'relative\GameViewer.exe','\\example.invalid\share\GameViewer.exe','C:\Windows\cmd.exe','C:\Client\GameViewer.exe -v','C:\Client\GameViewerService.exe','C:\Client\GameViewerServer.exe','C:\Client\GameViewer.exe:extra'){
    Assert-RemoteResult ([WorkWifi.UuClient]::Normalize($path)) '' 'Reject wrong client or path'
}
'PASS pause, resume, session changes, invalid paths, signature failure and launch errors'

$oldLocal=$env:LOCALAPPDATA
$dir=Join-Path ([IO.Path]::GetTempPath()) ('WutLink-Uu-'+[guid]::NewGuid().ToString('N'))
$env:LOCALAPPDATA=$dir
$monitor=$null
try {
    [void][IO.Directory]::CreateDirectory($worker::Data)
    $config=$connection::Load()
    Assert-RemoteResult $config.KeepUuRemote $false 'Default disabled'
    $legacy=$config.Serialize()|ConvertFrom-Json
    $legacy.PSObject.Properties.Remove('keepUuRemote')
    $legacy.PSObject.Properties.Remove('uuLauncher')
    $worker::AtomicWrite($worker::ConfigPath,($legacy|ConvertTo-Json -Depth 6))
    $migrated=$connection::Load()
    Assert-RemoteResult $migrated.KeepUuRemote $false 'Old config stays disabled'
    $migrated.KeepUuRemote=$true
    $migrated.UuLauncher='C:\Fixture\GameViewer.exe'
    $worker::AtomicWrite($worker::ConfigPath,$migrated.Serialize())
    $saved=$connection::Load()
    Assert-RemoteResult $saved.KeepUuRemote $true 'Enabled persisted'
    Assert-RemoteResult $saved.UuLauncher 'C:\Fixture\GameViewer.exe' 'Custom launcher persisted'
    if ($saved.Profile.ToJson() -match 'GameViewer|keepUuRemote|uuLauncher'){throw 'Private path in exported network rules'}
    $worker::PauseUu($true)
    if(([WorkWifi.UuMonitor]::PauseUntil($worker::Data)-[DateTimeOffset]::Now).TotalMinutes -lt 59){throw 'Pause missing'}
    $key=[guid]::NewGuid().ToString('N')
    $worker::AtomicWrite((Join-Path $worker::Data 'run.id'),$key)
    $state=Join-Path $worker::Data 'uu-status.json'
    $monitor=[WorkWifi.UuMonitor]::new($worker::Data,$key,'invalid')
    for($i=0;$i -lt 100 -and -not [IO.File]::Exists($state);$i++){Start-Sleep -Milliseconds 50}
    $record=ConvertFrom-Json ([IO.File]::ReadAllText($state))
    Assert-RemoteResult $record.state 'Paused' 'Actual timer paused'
    Assert-RemoteResult $record.launches 0 'Paused timer'
    Assert-RemoteResult $record.instanceKey $key 'Isolated status'
    $monitor.Dispose(); $monitor=$null
    # Exercise the actual installed Wi-Fi worker, never with a real target.
    $saved.Recover=$false
    $saved.AtLogon=$true
    $saved.UuLauncher='invalid'
    $saved.Profile.Campus='Fixture-Observer'
    $worker::Apply($saved,$false)
    for($i=0;$i -lt 100 -and $null -eq $worker::UuStatus();$i++){Start-Sleep -Milliseconds 50}
    $current=$worker::UuStatus()
    Assert-RemoteResult ($worker::Field($current,'state')) 'Paused' 'Background integration'
    if($worker::Field($current,'instanceKey') -eq $key){throw 'Stale monitor state'}
    $worker::Stop()
    if ($worker::Running -or $null -ne $worker::UuStatus()){throw 'Monitor continued after stop'}
    $saved.KeepUuRemote=$false
    $worker::Apply($saved,$false)
    Start-Sleep -Milliseconds 500
    if ($null -ne $worker::UuStatus()) {throw 'Opt-out unexpectedly started the timer'}
    $worker::Stop()
    $worker::PauseUu($false)
    Assert-RemoteResult ([WorkWifi.UuMonitor]::PauseUntil($worker::Data)) ([DateTimeOffset]::MinValue) 'Resume'
    $worker::Forget()
    if(Test-Path -LiteralPath $state){throw 'Status was not cleared'}
    'PASS local settings, legacy migration, no export, one-hour pause, installed worker, opt-out and cleanup'
} finally {
    if($null -ne $monitor){$monitor.Dispose()}
    if($worker::Running){$worker::Stop()}
    $env:LOCALAPPDATA=$oldLocal
    $resolved=[IO.Path]::GetFullPath($dir)
    if ([IO.Path]::GetDirectoryName($resolved) -eq [IO.Path]::GetTempPath().TrimEnd('\') -and
        [IO.Path]::GetFileName($resolved) -match '^WutLink-Uu-[a-f0-9]{32}$' -and [IO.Directory]::Exists($resolved)){
        [IO.Directory]::Delete($resolved,$true)
    }
}
if ($CheckInstalledClient) {
    $detected=[WorkWifi.UuClient]::FindLauncher()
    if(-not [WorkWifi.UuClient]::Verify($detected)){throw 'No verified client detected'}
    "PASS detected and verified installed NetEase client, current session $([WorkWifi.UuClient]::Observe())"
}
