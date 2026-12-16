#Requires -Version 5.1
# Isolated regression tests. The WLAN client, internet, portal and clock are local fixtures.
param([string]$InstalledDir)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$source = Split-Path -Parent $PSScriptRoot
$tempRoot = [IO.Path]::GetTempPath().TrimEnd('\')
$testRoot = Join-Path $tempRoot ('CampusWifi-Recovery-' + [guid]::NewGuid().ToString('N'))
$settingsDir = Join-Path $testRoot 'app'
$dataDir = Join-Path $testRoot 'WorkWifiFailover'
if ($InstalledDir) { $source=$InstalledDir; $dataDir=Join-Path $testRoot 'WutLink' }
$originalLocal = $env:LOCALAPPDATA
if ('WorkWifi.WlanClient' -as [type]) { throw 'Use a fresh Windows PowerShell process for this test.' }
[void][IO.Directory]::CreateDirectory($settingsDir)
[void][IO.Directory]::CreateDirectory($dataDir)
try {
    $env:LOCALAPPDATA = $testRoot
    Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
namespace FixtureWifi {
  public class SimNetwork { public string Ssid; public int SignalQuality; }
  public class SimAdapter { public Guid Id; public string Ssid; public string State; }
  public sealed class WlanClient : IDisposable {
    public static string Current;
    public static string[] Visible, Online, Reject;
    public static List<string> Attempts = new List<string>();
    public static List<double> Times = new List<double>();
    public static int Clicks, OffCampusAttempts;
    public static double Now;
    public static readonly Guid Id = Guid.NewGuid();
    public SimAdapter[] GetAdapters() {
      return new[]{new SimAdapter {Id=Id, Ssid=Current, State=String.IsNullOrEmpty(Current)?"Disconnected":"Connected"}};
    }
    public SimNetwork[] GetAvailableNetworks(Guid id) {
      var list=new List<SimNetwork>();
      for(int i=0;i<Visible.Length;i++) list.Add(new SimNetwork {Ssid=Visible[i],SignalQuality=99-i});
      return list.ToArray();
    }
    public void Scan(Guid id) {}
    public void Connect(Guid id, SimNetwork n) {
      Attempts.Add(n.Ssid); Times.Add(Now);
      if(Array.IndexOf(Reject,n.Ssid)>=0) throw new InvalidOperationException("simulated association failure");
      Current=n.Ssid;
    }
    public void Dispose() {}
  }
}
'@
    foreach ($name in 'Network-Settings.ps1','Whut-Portal.ps1') {
        [IO.File]::Copy((Join-Path $source $name), (Join-Path $settingsDir $name))
    }
    if ($InstalledDir) {
        Add-Type -Path (Join-Path $source 'Wut.Wlan.dll')
        [IO.File]::Copy((Join-Path $source 'WutLink.exe'),(Join-Path $settingsDir 'WutLink.exe'))
    } else { [IO.File]::Copy((Join-Path $source 'WlanClient.cs'),(Join-Path $settingsDir 'WlanClient.cs')) }
    $watch = [IO.File]::ReadAllText((Join-Path $source 'Watch-Wifi.ps1'))
    $constructor='[WorkWifi.WlanClient]::new()'
    if ($watch.IndexOf($constructor) -lt 0 -or $watch.IndexOf($constructor) -ne $watch.LastIndexOf($constructor)) { throw 'Expected one WLAN constructor.' }
    $watch=$watch.Replace($constructor,'[FixtureWifi.WlanClient]::new()')
    $seam = '    $trackedId = [guid]::Empty'
    $index = $watch.IndexOf($seam, [StringComparison]::Ordinal)
    if ($index -lt 0) { throw 'Monitor fixture initialization point missing.' }
    $watch = $watch.Insert($index, @'
    $clock = [pscustomobject]@{Elapsed=[pscustomobject]@{TotalSeconds=0.0}}
    function Start-Sleep([double]$Seconds) {
        $clock.Elapsed.TotalSeconds += $Seconds
        [FixtureWifi.WlanClient]::Now = $clock.Elapsed.TotalSeconds
        foreach ($at in $scenario.EvictAt) {
            if ($clock.Elapsed.TotalSeconds -eq $at) { [FixtureWifi.WlanClient]::Online = @() }
        }
        if ($scenario.DropAt -gt 0 -and $clock.Elapsed.TotalSeconds -ge $scenario.DropAt) {
            [FixtureWifi.WlanClient]::Current = ''
            $scenario.DropAt = 0
        }
    }
    function Test-WifiInternet([guid]$AdapterId) {
        return [FixtureWifi.WlanClient]::Current -cin [FixtureWifi.WlanClient]::Online
    }
    function Get-WifiSourceAddresses([guid]$AdapterId) {
        [pscustomobject]@{Address=[Net.IPAddress]::Loopback}
    }
    function Find-WhutPortalUri { if ($clock.Elapsed.TotalSeconds -lt $scenario.RedirectAt) {return}; return [uri]'http://172.30.21.100/tpl/whut/login.html?acip=fixture&ip=fixture' }
    function Invoke-WhutPortalClick($portal, $credential, $check) {
        if (-not [string]::Equals([FixtureWifi.WlanClient]::Current,$networkSettings.campusSsid,[StringComparison]::Ordinal)) { [FixtureWifi.WlanClient]::OffCampusAttempts++; throw 'off-campus login attempt' }
        if (-not (& $check) -or $credential.UserName -cne 'offline-fixture' -or $credential.GetNetworkCredential().Password -cne 'x') { throw 'unexpected login attempt' }
        [FixtureWifi.WlanClient]::Clicks++
        if ($scenario.LoginWorks) { [FixtureWifi.WlanClient]::Online += [FixtureWifi.WlanClient]::Current }
        return $true
    }

'@)
    $mainLoop = '    while ($true) {'
    if ($watch.IndexOf($mainLoop) -lt 0 -or $watch.IndexOf($mainLoop) -ne $watch.LastIndexOf($mainLoop)) { throw 'Main monitor loop changed.' }
    $watch = $watch.Replace($mainLoop, '    while ($clock.Elapsed.TotalSeconds -lt $scenario.Duration) {')
    $testWatch = Join-Path $settingsDir 'Watch-Wifi.ps1'
    [IO.File]::WriteAllText($testWatch, $watch)
    $secure = [Security.SecureString]::new(); $secure.AppendChar('x'); $secure.MakeReadOnly()
    try {
        if ($InstalledDir) { $fake=[WorkWifi.UserSecret]::Seal('offline-fixture',$secure) }
        else { $fake = [Management.Automation.PSSerializer]::Serialize([PSCredential]::new('offline-fixture',$secure)) }
    }
    finally { $secure.Dispose() }
    if (-not $InstalledDir) { [IO.File]::WriteAllText((Join-Path $dataDir 'whut-credential.xml'), $fake) }

    function Check-Scenario {
        param($Name, $Initial, [string[]]$Available, [string[]]$Internet, [string[]]$Expected,
            $Final, [int]$Clicks, [bool]$Work, [switch]$LoginWorks, [switch]$OnlyListed, [string[]]$Reject=@(), [switch]$Signal,
            [int]$DropAt=0, [string]$Campus='Campus-Test', [string[]]$Backups=@('Preferred','Second'),
            [int]$Duration=118, [int[]]$EvictAt=@(), [int]$RedirectAt=0, [string]$ExpectedState)
        $scenario = @{EvictAt=$EvictAt; RedirectAt=$RedirectAt; LoginWorks=$LoginWorks.IsPresent; Duration=$Duration; DropAt=$DropAt}
        $profile = @{version=1; campusSsid=$Campus; autoLogin=$true; loginWaitSeconds=30;
            backupSsids=$Backups; backupOrder='list'; tryOtherSaved=(-not $OnlyListed)}
        if ($Signal) { $profile.backupOrder = 'signal' }
        [IO.File]::WriteAllText((Join-Path $settingsDir 'wifi-settings.json'), (ConvertTo-Json $profile))
        [FixtureWifi.WlanClient]::Current=$Initial; [FixtureWifi.WlanClient]::Visible=$Available
        [FixtureWifi.WlanClient]::Online=$Internet; [FixtureWifi.WlanClient]::Reject=$Reject
        [FixtureWifi.WlanClient]::Clicks=0; [FixtureWifi.WlanClient]::OffCampusAttempts=0
        [FixtureWifi.WlanClient]::Attempts.Clear(); [FixtureWifi.WlanClient]::Times.Clear()
        if ($InstalledDir) {
            $key=[guid]::NewGuid().ToString('N')
            [IO.File]::WriteAllText((Join-Path $dataDir 'run.id'),$key)
            $config=ConvertTo-Json @{version=1;profile=$profile;credential=$fake;recover=$true;atLogon=$true} -Depth 6
            [IO.File]::WriteAllText((Join-Path $dataDir 'connection.json'),$config)
            & $testWatch -EnableFailover -InstanceKey $key 6>$null
        } else { & $testWatch -EnableFailover 6>$null }
        $s = ConvertFrom-Json ([IO.File]::ReadAllText((Join-Path $dataDir 'status.json')))
        $expectedScope = if (-not $Final) { $null } elseif ([string]::Equals($Final,$Campus,[StringComparison]::Ordinal)) { 'intranet' } else { 'external' }
        if ($s.networkScope -cne $expectedScope -or [FixtureWifi.WlanClient]::OffCampusAttempts -ne 0 -or
            ($ExpectedState -and $s.state -cne $ExpectedState)) {
            throw "$Name failed for scope/state: $($s.networkScope) / $($s.state)"
        }
        if ($s.state -in 'WaitingForCampusLogin','NoInternet' -and $false -ne $s.internetOnline) { throw "$Name had unexpected internet reachability." }
        $attempts = [FixtureWifi.WlanClient]::Attempts -join ','
        if ($attempts -cne ($Expected -join ',') -or [FixtureWifi.WlanClient]::Clicks -ne $Clicks -or
            [string]$s.ssid -cne $Final -or $s.workMode -ne $Work -or ($Final -cin [FixtureWifi.WlanClient]::Online -and
            $s.state -ne 'WaitingForWorkWifi' -and $s.internetOnline -ne $true)) {
            throw "$Name failed: state=$($s.state), SSID=$($s.ssid), work=$($s.workMode), connects=$attempts, clicks=$([FixtureWifi.WlanClient]::Clicks)"
        }
        if ($Initial -eq 'Campus-Test' -and $Clicks -gt 0 -and $Expected.Count -gt 0 -and [FixtureWifi.WlanClient]::Times[0] -lt 48) {
            throw 'Recovery interrupted the campus authentication window.'
        }
        "PASS $Name"
    }
    Check-Scenario 'actual submit branch rechecks external access' 'Campus-Test' @('Preferred') @() @() 'Campus-Test' 1 $true -LoginWorks
    Check-Scenario 'timeout, explicit list outranks signal and other saved' 'Campus-Test' @('Other','Second','Preferred') @('Preferred') @('Preferred') 'Preferred' 1 $true
    Check-Scenario 'two failed backups, then other saved Wi-Fi' 'Campus-Test' @('Other','Second','Preferred') @('Other') @('Preferred','Second','Other') 'Other' 1 $false
    Check-Scenario 'other saved disabled' 'Campus-Test' @('Other') @('Other') @() 'Campus-Test' 1 $true -OnlyListed
    Check-Scenario 'already online campus keeps its connection' 'Campus-Test' @('Preferred') @('Campus-Test') @() 'Campus-Test' 0 $true
    Check-Scenario 'campus association failure at cold start' '' @('Other','Second','Campus-Test','Preferred') @('Preferred') @('Campus-Test','Preferred') 'Preferred' 0 $true -Reject @('Campus-Test')
    Check-Scenario 'manual unrelated Wi-Fi left connected' 'Personal' @('Campus-Test') @('Personal') @() 'Personal' 0 $false
    Check-Scenario 'healthy backup stays in place' 'Second' @('Campus-Test') @('Second') @() 'Second' 0 $true
    Check-Scenario 'signal order for two backup bands' 'Campus-Test' @('Second','Preferred') @('Second') @('Second') 'Second' 1 $true -Signal
    Check-Scenario 'backup link drops, recover through campus' 'Second' @('Preferred','Campus-Test') @('Second','Campus-Test') @('Campus-Test') 'Campus-Test' 0 $true -DropAt 15
    Check-Scenario 'cold start outside configured network coverage' '' @('Other') @('Other') @() '' 0 $false
    $whut=@{Campus='WHUT-WLAN';Backups=@('Home-5G','Home-2G')}
    Check-Scenario 'remote workstation evicted, portal appears later' 'WHUT-WLAN' @('Home-5G') @('WHUT-WLAN','Home-5G') @() 'WHUT-WLAN' 1 $true @whut -EvictAt 15 -RedirectAt 48 -LoginWorks -ExpectedState 'Online'
    Check-Scenario 'remote host remains on intranet without fallback' 'WHUT-WLAN' @('Other') @('WHUT-WLAN') @() 'WHUT-WLAN' 1 $true @whut -OnlyListed -EvictAt 15 -Duration 420 -ExpectedState 'NoInternet'
    Check-Scenario 'second eviction has a cooldown' 'WHUT-WLAN' @() @('WHUT-WLAN') @() 'WHUT-WLAN' 1 $true @whut -EvictAt @(15,72) -LoginWorks -OnlyListed -Duration 174 -ExpectedState 'NoInternet'
    Check-Scenario 'WHUT awaiting login is intranet' 'WHUT-WLAN' @() @() @() 'WHUT-WLAN' 1 $true @whut -Duration 30 -ExpectedState 'WaitingForCampusLogin'
    Check-Scenario 'working Home 5 GHz is external' 'Home-5G' @() @('Home-5G') @() 'Home-5G' 0 $true @whut -ExpectedState 'Online'
    Check-Scenario 'Home 2.4 GHz without internet is external' 'Home-2G' @() @() @() 'Home-2G' 0 $true @whut -ExpectedState 'NoInternet'
    Check-Scenario 'campus-like guest SSID is external' 'WHUT-WLAN-Guest' @() @() @() 'WHUT-WLAN-Guest' 0 $false @whut -ExpectedState 'WaitingForWorkWifi'
    $differentName='WHUT'+[char]0x00AD+'-WLAN'
    Check-Scenario 'SSID equality uses exact characters' $differentName @() @() @() $differentName 0 $false @whut -ExpectedState 'WaitingForWorkWifi'
} finally {
    $env:LOCALAPPDATA = $originalLocal
    $resolved = [IO.Path]::GetFullPath($testRoot)
    if ([IO.Path]::GetDirectoryName($resolved) -eq $tempRoot -and [IO.Path]::GetFileName($resolved) -match '^CampusWifi-Recovery-[a-f0-9]{32}$') {
        [IO.Directory]::Delete($resolved,$true)
    }
}
