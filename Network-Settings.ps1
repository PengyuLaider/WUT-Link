function Test-SameWifiSsid([string]$First, [string]$Second) {
    [string]::Equals($First, $Second, [StringComparison]::Ordinal)
}

function New-WorkWifiNetworkSettings {
    param(
        [string[]]$BackupSsids, [string]$BackupGroup = 'Backup',
        [string]$CampusSsid = 'WHUT-WLAN', [bool]$AutoLogin = $true,
        [ValidateRange(30, 300)][int]$LoginWaitSeconds = 120,
        [bool]$TryOtherSaved = $false,
        [ValidateSet('signal', 'list')][string]$BackupOrder = 'signal'
    )

    if ([string]::IsNullOrWhiteSpace($BackupGroup) -or $BackupGroup -ieq 'WHUT') {
        throw 'The backup network group needs a name distinct from WHUT.'
    }
    if ([string]::IsNullOrWhiteSpace($CampusSsid) -or [Text.Encoding]::UTF8.GetByteCount($CampusSsid) -gt 32 -or $CampusSsid -match '[\x00-\x1f\x7f]') {
        throw 'Enter a campus Wi-Fi name within the 32-byte SSID limit.'
    }

    $seen = [System.Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $names = @(foreach ($ssid in $BackupSsids) {
        if ([string]::IsNullOrEmpty($ssid)) { continue }
        if (Test-SameWifiSsid $ssid $CampusSsid) { throw 'The campus Wi-Fi is already included.' }
        if ([string]::IsNullOrWhiteSpace($ssid) -or [Text.Encoding]::UTF8.GetByteCount($ssid) -gt 32 -or $ssid -match '[\x00-\x1f\x7f]') {
            throw 'Enter a valid backup Wi-Fi name within the 32-byte SSID limit.'
        }
        if ($seen.Add($ssid)) { $ssid }
    })

    [pscustomobject][ordered]@{
        version = 1
        campusSsid = $CampusSsid
        autoLogin = $AutoLogin
        loginWaitSeconds = $LoginWaitSeconds
        backupSsids = $names
        backupOrder = $BackupOrder
        backupGroup = $BackupGroup
        tryOtherSaved = $TryOtherSaved
    }
}

function Read-WorkWifiNetworkSettings([string]$Path) {
    if (-not [IO.File]::Exists($Path)) { return (New-WorkWifiNetworkSettings) }

    ConvertTo-WorkWifiNetworkSettings (ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($Path)))
}

function ConvertTo-WorkWifiNetworkSettings($settings) {
    if ($null -eq $settings -or -not $settings.PSObject.Properties['backupSsids'] -or
        $settings.backupSsids -isnot [array] -or @($settings.backupSsids | Where-Object { $_ -isnot [string] }).Count) {
        throw 'wifi-settings.json must contain a backupSsids array of Wi-Fi names.'
    }
    $options = @{ BackupSsids = $settings.backupSsids }
    foreach ($key in @('version','campusSsid','autoLogin','loginWaitSeconds','backupOrder','backupGroup','tryOtherSaved')) {
        if (-not $settings.PSObject.Properties[$key]) { continue }
        $value = $settings.$key
        if ($key -in @('version','loginWaitSeconds')) {
            if ($value -isnot [int] -and $value -isnot [long]) { throw "Expected an integer for $key." }
        }
        elseif ($key -in @('autoLogin','tryOtherSaved')) {
            if ($value -isnot [bool]) { throw "Expected a boolean for $key." }
        }
        elseif ($value -isnot [string]) { throw "Expected text for $key." }
        if ($key -eq 'version') {
            if ($value -ne 1) { throw 'This network profile version is not supported.' }
        }
        else { $options[$key] = $value }
    }
    New-WorkWifiNetworkSettings @options
}
