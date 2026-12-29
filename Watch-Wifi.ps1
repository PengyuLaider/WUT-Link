#Requires -Version 5.1
[CmdletBinding()]
param([switch]$EnableFailover, [ValidatePattern('^[a-f0-9]{32}$')][string]$InstanceKey)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$dataDirectory = Join-Path $env:LOCALAPPDATA 'WorkWifiFailover'
if ($InstanceKey) { $dataDirectory = Join-Path $env:LOCALAPPDATA 'WutLink' }
$statusPath = Join-Path $dataDirectory 'status.json'
$logPath = Join-Path $dataDirectory 'wifi.log'
$curl = Join-Path ([Environment]::SystemDirectory) 'curl.exe'
$utf8 = [System.Text.UTF8Encoding]::new($false)
$clock = [System.Diagnostics.Stopwatch]::StartNew()
$pollSeconds = 3
$probeIntervalSeconds = 8
$requiredProbeFailures = 3
$disconnectGraceSeconds = 6
$connectionTimeoutSeconds = 24
$retryDelaySeconds = 90
$lastStatus = $null
$lastStatusAt = -60

. (Join-Path $PSScriptRoot 'Whut-Portal.ps1')
. (Join-Path $PSScriptRoot 'Network-Settings.ps1')
if ($InstanceKey) {
    $userConfig = ConvertFrom-Json -InputObject ([IO.File]::ReadAllText((Join-Path $dataDirectory 'connection.json')))
    $networkSettings = ConvertTo-WorkWifiNetworkSettings $userConfig.profile
} else {
    $networkSettings = Read-WorkWifiNetworkSettings (Join-Path $PSScriptRoot 'wifi-settings.json')
}
$campusLoginGraceSeconds = $networkSettings.loginWaitSeconds

function Test-WifiSession {
    if (-not $InstanceKey) { return $true }
    try {
        return [IO.File]::Exists((Join-Path $PSScriptRoot 'WutLink.exe')) -and
            [IO.File]::ReadAllText((Join-Path $dataDirectory 'run.id')) -ceq $InstanceKey
    } catch [IO.IOException] { return $false }
}

function Write-WifiLog([string]$Message) {
    $line = '{0:o} {1}' -f [DateTimeOffset]::Now, $Message
    Write-Host $line
    try {
        $logFile = Get-Item -LiteralPath $logPath -ErrorAction SilentlyContinue
        if ($null -ne $logFile -and $logFile.Length -ge 512KB) {
            Move-Item -LiteralPath $logPath -Destination "$logPath.1" -Force
        }
        [IO.File]::AppendAllText($logPath, "$line`r`n", $utf8)
    }
    catch [IO.IOException], [UnauthorizedAccessException] {
        Write-Warning $_.Exception.GetBaseException().Message
    }
}

function Get-WorkGroup([string]$Ssid) {
    if (Test-SameWifiSsid $Ssid $networkSettings.campusSsid) { return 'WHUT' }
    if ([Array]::IndexOf($networkSettings.backupSsids, $Ssid) -ge 0) { return $networkSettings.backupGroup }
}

function Set-WifiStatus {
    param(
        [string]$State,
        $Ssid,
        [Nullable[bool]]$InternetOnline,
        $TargetSsid,
        $Detail
    )

    $group = Get-WorkGroup $Ssid
    $scope = $null
    if ($Ssid) {
        $scope = if ($group -ceq 'WHUT') { 'intranet' } else { 'external' }
    }
    $status = [ordered]@{
        workMode = $null -ne $group
        ssid = $Ssid
        networkGroup = if ($group) { $group } else { $null }
        networkScope = $scope
        internetOnline = $InternetOnline
        state = $State
        switchingTo = $TargetSsid
        detail = $Detail
        failoverEnabled = [bool]$EnableFailover
        processId = $PID
    }
    if ($InstanceKey) { $status.instanceKey = $InstanceKey }
    $summary = ConvertTo-Json -InputObject $status -Compress
    $changed = -not [string]::Equals($summary, $script:lastStatus, [StringComparison]::Ordinal)
    $now = $clock.Elapsed.TotalSeconds
    if (-not $changed -and $now - $script:lastStatusAt -lt 60) { return }

    $status['updatedAt'] = [DateTimeOffset]::Now.ToString('o')
    try {
        $pendingPath = "$statusPath.tmp"
        [IO.File]::WriteAllText($pendingPath, (ConvertTo-Json -InputObject $status), $utf8)
        if ([IO.File]::Exists($statusPath)) {
            [IO.File]::Replace($pendingPath, $statusPath, [NullString]::Value)
        }
        else {
            [IO.File]::Move($pendingPath, $statusPath)
        }
    }
    catch [IO.IOException], [UnauthorizedAccessException] {
        Write-Warning $_.Exception.GetBaseException().Message
        return
    }
    $script:lastStatus = $summary
    $script:lastStatusAt = $now
    if ($changed) {
        Write-WifiLog ((@($State, $Ssid, $TargetSsid, $Detail) | Where-Object { $_ }) -join ' | ')
    }
}

function Get-WifiSourceAddresses([guid]$AdapterId) {
    $adapterIds = @($AdapterId.ToString('B'), $AdapterId.ToString('D'))
    $adapter = [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() |
        Where-Object { $_.Id -in $adapterIds } | Select-Object -First 1
    if ($null -eq $adapter) { return }

    $adapter.GetIPProperties().UnicastAddresses | Where-Object {
        $_.DuplicateAddressDetectionState -eq 'Preferred' -and
        -not [Net.IPAddress]::IsLoopback($_.Address) -and
        -not $_.Address.IsIPv6LinkLocal -and
        -not $_.Address.ToString().StartsWith('169.254.')
    }
}

function Test-WifiInternet([guid]$AdapterId) {
    $addresses = Get-WifiSourceAddresses $AdapterId
    foreach ($family in @('InterNetwork', 'InterNetworkV6')) {
        $source = $addresses | Where-Object { $_.Address.AddressFamily -eq $family } | Select-Object -First 1
        if ($null -eq $source) { continue }

        $ipOption = '--ipv4'
        $microsoftProbe = 'http://www.msftconnecttest.com/connecttest.txt'
        if ($family -eq 'InterNetworkV6') {
            $ipOption = '--ipv6'
            $microsoftProbe = 'http://ipv6.msftconnecttest.com/connecttest.txt'
        }
        $options = @('-q', '--silent', '--noproxy', '*', $ipOption,
            '--interface', $source.Address.ToString(), '--connect-timeout', '2', '--max-time', '3')

        $response = & $curl @options --max-filesize 1024 --header 'Cache-Control: no-cache' --write-out '\n%{http_code}' $microsoftProbe
        if ($LASTEXITCODE -eq 0 -and ($response -join "`n") -cmatch '\AMicrosoft Connect Test\s*\n200\s*\z') {
            return $true
        }

        $code = & $curl @options --head --output NUL --write-out '%{http_code}' 'https://www.baidu.com/'
        if ($LASTEXITCODE -eq 0 -and $code -match '\A[23][0-9]{2}\z') {
            return $true
        }
    }
    return $false
}

function Get-WifiAdapter([guid]$AdapterId) {
    $wlan.GetAdapters() | Where-Object Id -eq $AdapterId | Select-Object -First 1
}

function Start-WhutSignIn([guid]$AdapterId) {
    $source = Get-WifiSourceAddresses $AdapterId | Where-Object { $_.Address.AddressFamily -eq 'InterNetwork' } |
        Select-Object -First 1
    if ($null -eq $source) { return 'WaitingRedirect' }
    $portal = Find-WhutPortalUri $curl $source.Address.ToString()
    if ($null -eq $portal) { return 'WaitingRedirect' }

    $stillOnCampus = {
        $current = Get-WifiAdapter $AdapterId
        (Test-WifiSession) -and $null -ne $current -and (Test-SameWifiSsid $current.Ssid $networkSettings.campusSsid)
    }
    if (-not (& $stillOnCampus)) { return 'WaitingRedirect' }
    if (-not $networkSettings.autoLogin) { return 'ManualLogin' }

    $credentialPath = Join-Path $dataDirectory 'whut-credential.xml'
    if ($InstanceKey) {
        if (-not $userConfig.credential) { return 'NoCredential' }
    } elseif (-not [IO.File]::Exists($credentialPath)) { return 'NoCredential' }
    $credential = $null
    try {
        if ($InstanceKey) {
            $protected = [WorkWifi.UserSecret]::Open($userConfig.credential)
            try { $credential = [PSCredential]::new($protected.UserName,$protected.Password.Copy()) }
            finally { $protected.Dispose() }
        }
        else { $credential = Import-Clixml -LiteralPath $credentialPath }
        if (Invoke-WhutPortalClick $portal $credential $stillOnCampus) {
            Write-WifiLog 'Campus sign-in button clicked. Checking internet connectivity.'
            return 'Submitted'
        }
    }
    catch { Write-WifiLog 'Automatic campus sign-in could not be submitted.' }
    finally { if ($credential -is [PSCredential]) { $credential.Password.Dispose() } }
    return 'SignInUnavailable'
}

function Get-RecoveryCandidates([guid]$AdapterId, [string]$LastSsid, $CurrentSsid) {
    $sourceGroup = Get-WorkGroup $LastSsid
    $visible = @($wlan.GetAvailableNetworks($AdapterId))
    # At cold start, a visible configured network establishes the work location.
    if (-not $LastSsid -and -not ($visible | Where-Object { Get-WorkGroup $_.Ssid })) { return }
    $visible | Where-Object {
        ((Get-WorkGroup $_.Ssid) -or $networkSettings.tryOtherSaved) -and -not (Test-SameWifiSsid $_.Ssid $CurrentSsid)
    } | Sort-Object @{ Expression = {
            $group = Get-WorkGroup $_.Ssid
            if (-not $group) { return 3 }
            if ($sourceGroup -eq 'WHUT') { return [int]($group -eq 'WHUT') }
            return [int]($group -ne 'WHUT')
        } },
        @{ Expression = { Test-SameWifiSsid $_.Ssid $LastSsid } },
        @{ Expression = {
            if ($networkSettings.backupOrder -eq 'list') { return [Array]::IndexOf($networkSettings.backupSsids, $_.Ssid) }
            return 0
        } },
        @{ Expression = 'SignalQuality'; Descending = $true }
}

function Invoke-WifiRecovery($Adapter, [string]$LastSsid) {
    $adapterId = $Adapter.Id
    $expectedSsid = $Adapter.Ssid
    $sourceGroup = Get-WorkGroup $LastSsid
    $candidates = @(Get-RecoveryCandidates $adapterId $LastSsid $expectedSsid)
    if (-not ($candidates | Where-Object { (Get-WorkGroup $_.Ssid) -ne $sourceGroup })) {
        # Allow a scan to refresh Windows' cached list after a confirmed outage.
        try {
            $wlan.Scan($adapterId)
            Start-Sleep -Seconds 5
            $candidates = @(Get-RecoveryCandidates $adapterId $LastSsid $expectedSsid)
        }
        catch {
            Write-WifiLog ('Could not refresh available Wi-Fi. {0}' -f $_.Exception.GetBaseException().Message)
        }
        $current = Get-WifiAdapter $adapterId
        if ($null -ne $current -and (Get-WorkGroup $current.Ssid) -and (Test-WifiInternet $adapterId)) {
            return
        }
    }
    if ($candidates.Count -eq 0) {
        Write-WifiLog 'No eligible visible Wi-Fi with a saved Windows profile is available.'
        return
    }

    $attemptedSsids = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($candidate in $candidates) {
        if (-not (Test-WifiSession)) { return }
        $current = Get-WifiAdapter $adapterId
        if ($null -eq $current -or $current.State -notin @('Connected', 'Disconnected')) { return }
        if ($current.State -eq 'Connected' -and -not (Test-SameWifiSsid $current.Ssid $expectedSsid)) { return }
        if ((Test-SameWifiSsid $current.Ssid $candidate.Ssid) -or -not $attemptedSsids.Add($candidate.Ssid)) { continue }

        Set-WifiStatus -State 'Switching' -Ssid $current.Ssid -InternetOnline $false -TargetSsid $candidate.Ssid
        try {
            $wlan.Connect($adapterId, $candidate)
        }
        catch {
            Write-WifiLog ('Connection request for {0} failed. {1}' -f $candidate.Ssid, $_.Exception.GetBaseException().Message)
            continue
        }

        $previousSsid = $current.Ssid
        $deadline = $clock.Elapsed.TotalSeconds + $connectionTimeoutSeconds
        do {
            if (-not (Test-WifiSession)) { return }
            Start-Sleep -Seconds $pollSeconds
            $current = Get-WifiAdapter $adapterId
            if ($null -eq $current -or $current.State -eq 'NotReady') { return }
            if ($current.State -ne 'Connected') {
                Set-WifiStatus -State 'Switching' -InternetOnline $false -TargetSsid $candidate.Ssid
                continue
            }
            if (Test-SameWifiSsid $current.Ssid $candidate.Ssid) {
                $expectedSsid = $candidate.Ssid
                if (-not (Get-WorkGroup $candidate.Ssid)) { $script:otherJoined = $candidate.Ssid }
                Set-WifiStatus -State 'Switching' -Ssid $current.Ssid -TargetSsid $candidate.Ssid
                if (Test-SameWifiSsid $current.Ssid $networkSettings.campusSsid) {
                    # Let the regular monitor handle the campus web sign-in window.
                    return $current.Ssid
                }
                if (Test-WifiInternet $adapterId) {
                    $confirmed = Get-WifiAdapter $adapterId
                    if ($null -ne $confirmed -and (Test-SameWifiSsid $confirmed.Ssid $candidate.Ssid)) {
                        Set-WifiStatus -State 'Online' -Ssid $confirmed.Ssid -InternetOnline $true
                        return $confirmed.Ssid
                    }
                    return
                }
            }
            elseif (-not (Test-SameWifiSsid $current.Ssid $previousSsid)) {
                # Windows or the user selected a different network during the attempt.
                return
            }
        } while ($clock.Elapsed.TotalSeconds -lt $deadline)

        Write-WifiLog ('No internet connection verified on {0} during this attempt.' -f $candidate.Ssid)
    }
}

[void][IO.Directory]::CreateDirectory($dataDirectory)
try {
    $instanceLock = [IO.File]::Open((Join-Path $dataDirectory 'watch.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
}
catch [IO.IOException] {
    throw "Could not lock $dataDirectory. Check whether WorkWifiFailover is already running."
}

$wlan = $null
$uuMonitor = $null
try {
    if (-not (Test-Path -LiteralPath $curl -PathType Leaf)) {
        throw "Windows curl.exe is needed for internet checks. Expected $curl."
    }
    if (-not ('WorkWifi.WlanClient' -as [type])) {
        if ($InstanceKey) { Add-Type -Path (Join-Path $PSScriptRoot 'Wut.Wlan.dll') }
        else { Add-Type -Path (Join-Path $PSScriptRoot 'WlanClient.cs') }
    }

    $trackedId = [guid]::Empty
    $otherJoined = $null
    $lastSsid = $null
    $linkLostAt = $null
    $failedProbes = 0
    $internetOnline = $null
    $campusLoginUntil = $null
    $campusAction = 'WaitingRedirect'
    $nextSignInAt = 0
    $nextProbeAt = 0
    $nextRecoveryAt = 0

    if ($InstanceKey) {
        if (-not (Test-WifiSession)) { return }
        # Optional and local to this Windows user. The independent timer also
        # runs during Wi-Fi recovery, long portal waits and observation mode.
        if ($userConfig.PSObject.Properties['keepUuRemote'] -and
            $userConfig.keepUuRemote -is [bool] -and $userConfig.keepUuRemote) {
            $launcher = ''
            if ($userConfig.PSObject.Properties['uuLauncher']) { $launcher = [string]$userConfig.uuLauncher }
            try { $uuMonitor = [WorkWifi.UuMonitor]::new($dataDirectory, $InstanceKey, $launcher) }
            catch { Write-WifiLog 'UU Remote monitoring is unavailable. Wi-Fi monitoring continues.' }
        }
        [IO.File]::WriteAllText((Join-Path $dataDirectory 'ready.id'), $InstanceKey)
    }

    while ($true) {
        if (-not (Test-WifiSession)) { break }
        try {
            if ($null -eq $wlan) { $wlan = [WorkWifi.WlanClient]::new() }
            $adapters = @($wlan.GetAdapters())
            $tracked = $adapters | Where-Object Id -eq $trackedId | Select-Object -First 1
            $active = $tracked
            if ($null -eq $active -or (-not (Get-WorkGroup $active.Ssid) -and
                (-not $otherJoined -or -not (Test-SameWifiSsid $active.Ssid $otherJoined)))) {
                $active = $adapters | Where-Object { Get-WorkGroup $_.Ssid } | Select-Object -First 1
            }
            $now = $clock.Elapsed.TotalSeconds
            $recoveryAdapter = $null

            if ($null -ne $active) {
                if ($active.Id -ne $trackedId -or -not (Test-SameWifiSsid $active.Ssid $lastSsid) -or $null -ne $linkLostAt) {
                    $failedProbes = 0
                    $internetOnline = $null
                    $campusLoginUntil = $null
                    $campusAction = 'WaitingRedirect'
                    $nextProbeAt = 0
                }
                $trackedId = $active.Id
                $lastSsid = $active.Ssid
                if (Get-WorkGroup $active.Ssid) { $otherJoined = $null }
                $linkLostAt = $null

                $probeDue = $now -ge $nextProbeAt
                if ($probeDue) {
                    $nextProbeAt = $now + $probeIntervalSeconds
                    $internetOnline = Test-WifiInternet $active.Id
                    $confirmed = Get-WifiAdapter $active.Id
                    if ($null -eq $confirmed -or -not (Test-SameWifiSsid $confirmed.Ssid $active.Ssid)) {
                        $failedProbes = 0
                        $nextProbeAt = 0
                        Start-Sleep -Seconds $pollSeconds
                        continue
                    }
                    if ($internetOnline) {
                        $failedProbes = 0
                        $campusLoginUntil = $null
                        $campusAction = 'WaitingRedirect'
                        $nextRecoveryAt = 0
                    }
                    else {
                        $failedProbes = [Math]::Min($failedProbes + 1, $requiredProbeFailures)
                    }
                }

                if ($internetOnline) {
                    Set-WifiStatus -State 'Online' -Ssid $active.Ssid -InternetOnline $true
                }
                elseif ($failedProbes -ge $requiredProbeFailures) {
                    $isCampusWifi = Test-SameWifiSsid $active.Ssid $networkSettings.campusSsid
                    # A device-limit eviction can keep the association alive for several
                    # probes before the first redirect. Allow the full grace window.
                    if ($isCampusWifi -and $null -eq $campusLoginUntil) {
                        $campusLoginUntil = $clock.Elapsed.TotalSeconds + $campusLoginGraceSeconds
                    }
                    if ($isCampusWifi -and $probeDue -and $EnableFailover -and
                        $campusAction -in @('WaitingRedirect','Cooldown')) {
                        if ($clock.Elapsed.TotalSeconds -lt $nextSignInAt) {
                            $campusAction = 'Cooldown'
                        } else {
                            if ($campusAction -eq 'Cooldown') {
                                $campusLoginUntil = $clock.Elapsed.TotalSeconds + $campusLoginGraceSeconds
                            }
                            $campusAction = Start-WhutSignIn $active.Id
                            if ($campusAction -in @('Submitted','SignInUnavailable')) {
                                $nextSignInAt = $clock.Elapsed.TotalSeconds + 300
                                $campusLoginUntil = $clock.Elapsed.TotalSeconds + $campusLoginGraceSeconds
                            }
                        }
                    }
                    if ($isCampusWifi -and $null -ne $campusLoginUntil -and $clock.Elapsed.TotalSeconds -lt $campusLoginUntil) {
                        Set-WifiStatus -State 'WaitingForCampusLogin' -Ssid $active.Ssid -InternetOnline $false `
                            -Detail $campusAction
                    }
                    else {
                        Set-WifiStatus -State 'NoInternet' -Ssid $active.Ssid -InternetOnline $false
                        if ($probeDue) { $recoveryAdapter = $active }
                    }
                }
                else {
                    Set-WifiStatus -State 'CheckingInternet' -Ssid $active.Ssid
                }
            }
            elseif ($null -ne $tracked -and -not $tracked.Ssid -and $tracked.State -notin @('NotReady', 'AdHoc') -and
                -not ($adapters | Where-Object { $_.Id -ne $trackedId -and $_.State -eq 'Connected' })) {
                if ($null -eq $linkLostAt) { $linkLostAt = $now }
                Set-WifiStatus -State 'Disconnected' -InternetOnline $false
                if ($tracked.State -eq 'Disconnected' -and $now - $linkLostAt -ge $disconnectGraceSeconds) {
                    $recoveryAdapter = $tracked
                }
            }
            else {
                $trackedId = [guid]::Empty
                $lastSsid = $null
                $otherJoined = $null
                $linkLostAt = $null
                $nextRecoveryAt = 0
                $idle = @($adapters | Where-Object State -eq 'Disconnected')
                if ($EnableFailover -and $idle.Count -gt 0 -and -not ($adapters | Where-Object { $_.State -notin @('Disconnected','NotReady') })) {
                    $selected = $idle[0]
                    if ($idle.Count -gt 1) {
                        foreach ($candidateAdapter in $idle) {
                            $nearby = @($wlan.GetAvailableNetworks($candidateAdapter.Id) | ForEach-Object { $_.Ssid })
                            if ([Array]::IndexOf($nearby, $networkSettings.campusSsid) -ge 0) { $selected = $candidateAdapter; break }
                            if ($nearby | Where-Object { [Array]::IndexOf($networkSettings.backupSsids, $_) -ge 0 }) { $selected = $candidateAdapter }
                        }
                    }
                    $trackedId = $selected.Id
                    $linkLostAt = $now
                    Set-WifiStatus -State 'Disconnected' -InternetOnline $false
                }
                else {
                    $outside = $adapters | Where-Object State -eq 'Connected' | Select-Object -First 1
                    if ($null -ne $outside) { Set-WifiStatus -State 'WaitingForWorkWifi' -Ssid $outside.Ssid }
                    else { Set-WifiStatus -State 'WaitingForWorkWifi' }
                }
            }

            if ($EnableFailover -and $null -ne $recoveryAdapter -and $clock.Elapsed.TotalSeconds -ge $nextRecoveryAt) {
                $joinedSsid = $null
                try {
                    $joinedSsid = Invoke-WifiRecovery $recoveryAdapter $lastSsid
                }
                catch {
                    Write-WifiLog ('Failover attempt interrupted. {0}' -f $_.Exception.GetBaseException().Message)
                }
                $nextProbeAt = 0
                if ($joinedSsid) {
                    $lastSsid = $joinedSsid
                    $linkLostAt = $null
                    $failedProbes = 0
                    $internetOnline = $null
                    $campusLoginUntil = $null
                    $campusAction = 'WaitingRedirect'
                    $nextRecoveryAt = 0
                }
                else {
                    $nextRecoveryAt = $clock.Elapsed.TotalSeconds + $retryDelaySeconds
                }
            }
        }
        catch {
            if ($null -ne $wlan) { $wlan.Dispose(); $wlan = $null }
            $failedProbes = 0
            $nextProbeAt = 0
            Set-WifiStatus -State 'MonitorError' -Detail $_.Exception.GetBaseException().Message
        }
        Start-Sleep -Seconds $pollSeconds
    }
}
catch {
    Set-WifiStatus -State 'MonitorError' -Detail $_.Exception.GetBaseException().Message
    throw
}
finally {
    if ($null -ne $uuMonitor) { $uuMonitor.Dispose() }
    if ($null -ne $wlan) { $wlan.Dispose() }
    $instanceLock.Dispose()
}
