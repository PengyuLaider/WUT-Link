#Requires -Version 5.1
param([Parameter(Mandatory)][string]$InstallDir)
$ErrorActionPreference='Stop'
$tempRoot=[IO.Path]::GetTempPath().TrimEnd('\')
$fixture=Join-Path $tempRoot ('WutLink-UiApply-'+[guid]::NewGuid().ToString('N'))
$oldLocal=$env:LOCALAPPDATA
$oldContext=[Threading.SynchronizationContext]::Current
$shell=$null
function Invoke-FormButton($view,$name){
    $event=[Windows.RoutedEventArgs]::new([Windows.Controls.Primitives.ButtonBase]::ClickEvent)
    $view.FindName($name).RaiseEvent($event)
    $clock=[Diagnostics.Stopwatch]::StartNew()
    do {
        [Windows.Threading.Dispatcher]::CurrentDispatcher.Invoke([Action]{},[Windows.Threading.DispatcherPriority]::Background)
        Start-Sleep -Milliseconds 80
    } while(-not $view.FindName('Surface').IsEnabled -and $clock.Elapsed.TotalSeconds -lt 60)
    if(-not $view.FindName('Surface').IsEnabled){throw 'UI operation timed out.'}
}
try {
    $env:LOCALAPPDATA=$fixture
    Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
    [Threading.SynchronizationContext]::SetSynchronizationContext([Windows.Threading.DispatcherSynchronizationContext]::new([Windows.Threading.Dispatcher]::CurrentDispatcher))
    $a=[Reflection.Assembly]::LoadFrom((Join-Path $InstallDir 'WutLink.exe'))
    $secretAssembly=[Reflection.Assembly]::LoadFrom((Join-Path $InstallDir 'Wut.Wlan.dll'))
    $shell=[Activator]::CreateInstance($a.GetType('WutLink.Shell'),[object[]]@($false))
    $view=$shell.View; $shell.Navigate(1)
    $folder=Join-Path $fixture 'WutLink'
    $file=Join-Path $folder 'connection.json'
    Invoke-FormButton $view 'Apply'
    if([IO.File]::Exists($file) -or $view.FindName('Campus').Visibility -ne 'Visible'){throw 'Blank credentials should block automatic login.'}
    $view.FindName('Account').Text='synthetic-account'
    Invoke-FormButton $view 'Apply'
    if([IO.File]::Exists($file)){throw 'An account without a password started automatic login.'}
    $view.FindName('Recovery').IsChecked=$false
    $view.FindName('Password').Password='synthetic-password'
    $view.FindName('Wait').Text='39'
    $view.FindName('NewNet').Text='Fixture-5G'
    Invoke-FormButton $view 'Apply'
    if([IO.File]::Exists($file) -or $view.FindName('Backup').Visibility -ne 'Visible'){throw 'An unconfirmed private network was silently ignored.'}
    Invoke-FormButton $view 'AddNet'
    Invoke-FormButton $view 'Apply'
    if(-not [IO.File]::Exists($file)){ throw ('UI save failed: '+$view.FindName('Notice').Text) }
    $raw=[IO.File]::ReadAllText($file); $config=ConvertFrom-Json $raw
    if($raw -match 'synthetic-password|synthetic-account' -or $config.recover -or $config.profile.loginWaitSeconds -ne 39 -or $config.profile.backupSsids[0] -ne 'Fixture-5G'){throw 'GUI configuration or privacy mismatch.'}
    $secretType=$secretAssembly.GetType('WorkWifi.UserSecret')
    $decoded=$secretType::Open([string]$config.credential)
    try {
        if($decoded.UserName -cne 'synthetic-account' -or [Net.NetworkCredential]::new('',$decoded.Password).Password -cne 'synthetic-password'){throw 'Saved credential did not decrypt.'}
    } finally {$decoded.Dispose()}
    if($view.FindName('Password').Password.Length -ne 0){throw 'Password field was not cleared.'}
    if($view.FindName('PowerLabel').Text -ne '停止监控'){throw 'Power action did not switch immediately after saving.'}
    Invoke-FormButton $view 'StopMonitor'
    $workerType=$a.GetType('WutLink.Worker')
    if($workerType::Running){throw 'Stop button did not stop the isolated observer.'}
    if($view.FindName('PowerLabel').Text -ne '启动监控'){throw 'Power button did not return to the start action.'}
    Invoke-FormButton $view 'StopMonitor'
    if(-not $workerType::Running){throw 'Power button did not restart the isolated observer.'}
    Invoke-FormButton $view 'StopMonitor'
    if($workerType::Running){throw 'Power button did not stop the restarted observer.'}
    foreach($mode in 'dark','light'){
        $selector=[Activator]::CreateInstance($a.GetType('WutLink.Shell'),[object[]]@($true))
        $level=if($mode -eq 'dark'){24}else{76}
        $selector.SetTheme($mode,$true)
        $selector.View.FindName('Clarity').Value=$level
        $selector.View.Close()
        $again=[Activator]::CreateInstance($a.GetType('WutLink.Shell'),[object[]]@($true))
        $control=if($mode -eq 'dark'){'Dark'}else{'Light'}
        if(-not $again.View.FindName($control).IsChecked){throw 'Theme was not restored after reopen.'}
        if($again.View.FindName('Clarity').Value -ne $level){throw 'Glass level was not restored after reopen.'}
        $again.View.Close()
    }
    'PASS normal GUI save, encrypted dummy credentials, backup edit, background startup, password clearing, stop and theme persistence'
} finally {
    if($null -ne $shell){
        $workerType=$a.GetType('WutLink.Worker')
        if($workerType::Running){$workerType::Stop()}
        $shell.View.Close()
    }
    $env:LOCALAPPDATA=$oldLocal
    [Threading.SynchronizationContext]::SetSynchronizationContext($oldContext)
    $resolved=[IO.Path]::GetFullPath($fixture)
    if([IO.Directory]::Exists($resolved) -and [IO.Path]::GetDirectoryName($resolved) -ceq $tempRoot -and
       [IO.Path]::GetFileName($resolved) -match '^WutLink-UiApply-[a-f0-9]{32}$') { [IO.Directory]::Delete($resolved,$true) }
}
