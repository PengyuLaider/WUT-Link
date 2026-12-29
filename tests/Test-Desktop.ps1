#Requires -Version 5.1
param([Parameter(Mandatory)][string]$InstallDir, [string]$PreviewDirectory)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$a=[Reflection.Assembly]::LoadFrom((Join-Path $InstallDir 'WutLink.exe'))
$shell=[Activator]::CreateInstance($a.GetType('WutLink.Shell'),[object[]]@($false))
$view=$shell.View
function Require($ok,$message){ if(-not $ok){ throw $message } }
$saved=$a.GetType('CampusWifi.WifiProfile')::Load((Join-Path $InstallDir 'WHUT-default.json'))
Require ($view.FindName('Campus').Visibility -eq 'Visible') 'Fresh users should start at the campus form.'
Require ($view.FindName('Account').Text.Length -eq 0 -and $view.FindName('Password').Password.Length -eq 0) 'Pre-filled login.'
Require ($saved.Campus -ceq 'WHUT-WLAN' -and $saved.Backups.Count -eq 0 -and -not $saved.OtherSaved) 'Unexpected default network rules.'
Require ($shell.Draft().ToJson() -ceq $saved.ToJson()) 'UI defaults differ from the public profile.'
Require (-not $view.FindName('KeepUuRemote').IsChecked) 'Remote client monitoring must be opt-in.'
Require ($view.FindName('UuAtLogon').IsChecked -and $view.FindName('AtLogon').IsChecked) 'Login settings have different defaults.'
$view.FindName('UuAtLogon').IsChecked=$false
Require (-not $view.FindName('AtLogon').IsChecked) 'Login setting did not sync from UU page.'
$view.FindName('AtLogon').IsChecked=$true
Require ($view.FindName('UuAtLogon').IsChecked) 'Login setting did not sync from settings page.'
$view.FindName('KeepUuRemote').IsChecked=$true
Require ($view.FindName('QuickUu').IsChecked) 'UU dashboard switch did not mirror settings.'
$view.FindName('QuickLogin').IsChecked=$false
Require (-not $view.FindName('AutoLogin').IsChecked -and -not $view.FindName('Password').IsEnabled) 'Quick login setting was not synchronized.'
$view.FindName('QuickLogin').IsChecked=$true
$view.FindName('ObserveMode').IsChecked=$true
Require (-not $view.FindName('Recovery').IsChecked) 'Observe mode still recovers.'
$view.FindName('Recovery').IsChecked=$true
Require ($view.FindName('AutoMode').IsChecked) 'Auto mode switch did not synchronize.'
$view.FindName('Clarity').Value=28
Require ($view.FindName('ClarityPercent').Text -eq '28%') 'Glass level did not update.'
$view.FindName('Clarity').Value=55
$click=[Windows.Controls.Primitives.ButtonBase]::ClickEvent
$view.FindName('ThemeQuick').RaiseEvent([Windows.RoutedEventArgs]::new($click))
Require ($view.FindName('Light').IsChecked -or $view.FindName('Dark').IsChecked) 'Theme quick switch failed.'
$view.FindName('Fold').RaiseEvent([Windows.RoutedEventArgs]::new($click))
Require ($view.FindName('RailColumn').Width.Value -eq 76) 'Navigation did not collapse.'
$view.FindName('Fold').RaiseEvent([Windows.RoutedEventArgs]::new($click))
$view.FindName('GoBackup').RaiseEvent([Windows.RoutedEventArgs]::new($click))
Require ($view.FindName('Backup').Visibility -eq 'Visible') 'Backup shortcut did not navigate.'
$view.FindName('UuPath').Text='C:\Program Files\NetEase\GameViewer\GameViewer.exe'
Require ($shell.ExportJson() -notmatch 'GameViewer|uuLauncher|keepUuRemote') 'Local client settings were exported.'
$saved.Backups.Add('Home-5G'); $saved.Backups.Add('Home-2G')
$saved.BackupGroup='Personal-Fixture'
$shell.Populate($saved)
Require ($shell.Draft().ToJson() -ceq $saved.ToJson()) 'Profile editor lost data.'
$view.FindName('Account').Text='fixture-user'
$view.FindName('Password').Password='fixture-secret'
$shared=$shell.ExportJson()
Require ($shared -notmatch 'Home-|Personal-Fixture|fixture-secret|fixture-user') 'The default export leaked a private setting.'
Require ((ConvertFrom-Json $shared).backupSsids.Count -eq 0) 'Unexpected exported networks.'
$view.FindName('ExportNetworks').IsChecked=$true
Require ($shell.ExportJson() -ceq $saved.ToJson()) 'Explicit backup export failed.'
$view.FindName('Account').Clear(); $view.FindName('Password').Clear()
$shell.Populate($saved)
Require (-not $view.FindName('ExportNetworks').IsChecked) 'The sharing choice persisted on import.'
foreach($n in 0..4){
    $shell.Navigate($n)
    $page=$view.FindName(@('Overview','Campus','Backup','Settings','Remote')[$n])
    Require ($page.Visibility -eq 'Visible') 'Page navigation failed.'
}
$remote=[Collections.Generic.Dictionary[string,object]]::new()
$remote['state']='Running'
$remote['lastStart']='2026-01-01T08:38:00+08:00'
$remote['launches']=1
$shell.ShowRemote($remote,$true,$true,[DateTimeOffset]::MinValue,'Running')
Require ($view.FindName('UuState').Text -ceq '运行中' -and $view.FindName('PauseUu').IsEnabled) 'Missing running or pause control.'
$shell.ShowRemote($remote,$true,$true,[DateTimeOffset]::Now.AddHours(1),'Running')
Require ($view.FindName('UuState').Text -ceq '已暂停' -and $view.FindName('PauseUu').Content -ceq '立即恢复') 'Pause state not shown.'
$shell.ShowRemote($remote,$true,$true,[DateTimeOffset]::MinValue,'Running')
$shell.Navigate(0)
$sample=[Collections.Generic.Dictionary[string,object]]::new()
function Show-Sample([hashtable]$fields){
    $sample.Clear()
    $sample['updatedAt']='2026-01-01T10:32:45+08:00'
    $sample['failoverEnabled']=$true
    foreach($entry in $fields.GetEnumerator()){ $sample[$entry.Key]=$entry.Value }
    $shell.ShowStatus($sample,$true,'')
}
function Check-Labels($type,$access,$work){
    Require ($view.FindName('NetworkType').Text -ceq $type) "Network type should be $type."
    Require ($view.FindName('InternetAccess').Text -ceq $access) "Internet access should be $access."
    Require ($view.FindName('WorkStatus').Text -ceq $work) "Work status should be $work."
}
$campus=@{ssid='WHUT-WLAN';state='Online';networkScope='intranet';internetOnline=$true;workMode=$true}
$homeSample=@{ssid='Home-5G';state='Online';networkScope='external';internetOnline=$true;workMode=$true}
Show-Sample $campus; Check-Labels '校园内网' '可上网' '工作网络'
Require ($view.FindName('StatusTitle').Text -eq '已联网') 'Campus online badge is incorrect.'
Show-Sample @{ssid='WHUT-WLAN';state='WaitingForCampusLogin';networkScope='intranet';internetOnline=$false;workMode=$true}
Check-Labels '校园内网' '暂不可用' '工作网络'
Require ($view.FindName('StatusTitle').Text -eq '等待校园网认证') 'Campus login state was lost.'
Show-Sample $homeSample; Check-Labels '外网' '可上网' '工作网络'
Show-Sample @{ssid='Home-2G';state='NoInternet';networkScope='external';internetOnline=$false;workMode=$true}
Check-Labels '外网' '暂不可用' '工作网络'
Show-Sample @{ssid='WHUT-WLAN-Guest';state='WaitingForWorkWifi';networkScope='external';workMode=$false}
Check-Labels '外网' '未检测' '普通网络'
Show-Sample @{ssid='';state='Switching';switchingTo='WHUT-WLAN';internetOnline=$false;workMode=$false}
Check-Labels '—' '—' '—'
Show-Sample @{ssid='';state='Disconnected';internetOnline=$false;workMode=$false}
Check-Labels '—' '—' '—'
# The old worker may still be finishing a cycle during a 2.0.0 upgrade.
Show-Sample @{ssid='Configured-Campus';state='CheckingInternet';networkGroup='WHUT';workMode=$true}
Check-Labels '校园内网' '未检测' '工作网络'
Show-Sample @{ssid='Home-2G';state='Online';networkGroup='Home';internetOnline=$true;workMode=$true}
Check-Labels '外网' '可上网' '工作网络'
$shell.ShowStatus($null,$false,'WHUT-WLAN'); Check-Labels '校园内网' '未检测' '工作网络'
$shell.ShowStatus($null,$false,'whut-wlan'); Check-Labels '外网' '未检测' '普通网络'
$shell.ShowStatus($null,$false,''); Check-Labels '—' '—' '—'
foreach($band in $saved.Backups){Require ($saved.WorkLabel($band,$null) -eq '工作网络') 'Configured backup lost its work status.'}
Show-Sample $campus
$shell.AddRates(2048,1048576)
Require ($view.FindName('DownUnit').Text -eq 'KB/s' -and $view.FindName('UpUnit').Text -eq 'MB/s') 'Rate unit scaling failed.'
Show-Sample $homeSample
Require ($view.FindName('DownValue').Text -eq '—' -and $view.FindName('UpValue').Text -eq '—') 'Traffic carried over to a different network.'
Show-Sample $campus
$view.FindName('Notice').Text='配置已保存，关闭窗口后监控会继续运行。'
Require ($view.FindName('CurrentSsid').Text -eq 'WHUT-WLAN') 'SSID display failed.'
$content=$view.Content
$cards=$view.FindName('Transfer')
$pageViewport=$view.FindName('PageScroll')
$view.Content=$null
$frame=[Windows.Controls.Border]::new()
$frame.Resources.MergedDictionaries.Add($view.Resources)
$frame.SetResourceReference([Windows.Documents.TextElement]::ForegroundProperty,'Ink')
$frame.SetValue([Windows.Documents.TextElement]::FontFamilyProperty,$view.FontFamily)
$frame.SetValue([Windows.Documents.TextElement]::FontSizeProperty,$view.FontSize)
$frame.Child=$content
$screens=[ordered]@{
    overview=0; 'overview-dark'=0; external=0; campus=1; 'campus-dark'=1
    backup=2; 'backup-light'=2; settings=3; 'settings-dark'=3
    'uu-remote'=4; 'uu-remote-dark'=4; compact=0; waiting=0
}
foreach($screen in $screens.Keys) {
    # Palette changes address the named Window controls, so reattach for this step.
    $frame.Child=$null; $view.Content=$content
    $mode=if($screen -in 'external','backup' -or $screen.EndsWith('-dark')){'dark'}else{'light'}
    $shell.SetTheme($mode,$false)
    $shell.Navigate($screens[$screen])
    if($screen -eq 'external'){Show-Sample $homeSample}
    elseif($screen -eq 'waiting'){
        Show-Sample $homeSample
        Show-Sample @{ssid='WHUT-WLAN';state='WaitingForCampusLogin';detail='Submitted';networkScope='intranet';internetOnline=$false;workMode=$true}
        foreach($i in 0..29){$shell.AddRates(0,0)}
    }else{Show-Sample $campus}
    if($screen -in 'overview','overview-dark','external','compact'){
        # Deterministic test fixture. The shipping client only uses real adapter counters.
        $down=@(2,3,3.4,8,6.3,5.9,3.2,3.8,8.1,10,6.9,6.2,8,5.8,4.7,5.3,11.4,15.8,12.3,8.6,9,5.3,5.8,10.4,8.8,12.2,15.1,10.6,11.7,12.64)
        $up=@(1,2,4,3.9,3,2,2.1,2.8,6,5.8,11,4.4,3.6,5.1,3.1,7.1,6.3,7.5,4.6,4.8,7.3,8.1,12.6,9,7.4,6.9,4.8,6.7,4.9,3.82)
        foreach($i in 0..29){$shell.AddRates($down[$i]*1MB,$up[$i]*1MB)}
    }
    $view.FindName('Notice').Text=if($screens[$screen] -eq 1){'填写本人的校园网账号和密码，再保存并启动。'}else{'已加载此 Windows 用户的配置。'}
    if($screens[$screen] -eq 2){$view.FindName('Networks').SelectedIndex=1}
    $view.Content=$null; $frame.Child=$content
    $size=if($screen -eq 'compact'){[Windows.Size]::new(760,650)}else{[Windows.Size]::new(1100,720)}
    $frame.Measure($size); $frame.Arrange([Windows.Rect]::new($size)); $frame.UpdateLayout()
    if($screen -in 'overview','overview-dark','external'){
        $layers=[Windows.Media.VisualTreeHelper]::GetDrawing($cards.Children[0]).Children
        $frost=@($layers | Where-Object {$_ -is [Windows.Media.GeometryDrawing] -and $_.Brush -is [Windows.Media.ImageBrush]})
        Require ($frost.Count -gt 0 -and $frost[0].Brush.Viewbox.Width -lt 1) 'Glass slice not ready at first render.'
        Require ($pageViewport.ScrollableHeight -lt 2) 'Overview needs scrolling at the default size.'
    }
    $image=[Windows.Media.Imaging.RenderTargetBitmap]::new($size.Width,$size.Height,96,96,[Windows.Media.PixelFormats]::Pbgra32)
    $image.Render($frame)
    if($PreviewDirectory) {
        $name="$screen.png"
        $encoder=[Windows.Media.Imaging.PngBitmapEncoder]::new()
        $encoder.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($image))
        $stream=[IO.File]::Create((Join-Path $PreviewDirectory $name))
        try{$encoder.Save($stream)}finally{$stream.Dispose()}
    }
}
$frame.Child=$null; $view.Content=$content
$small=[Windows.Size]::new(720,475)
foreach($n in 0..4){
    $shell.Navigate($n)
    $view.Content=$null; $frame.Child=$content
    $frame.Measure($small);$frame.Arrange([Windows.Rect]::new($small));$frame.UpdateLayout()
    $frame.Child=$null; $view.Content=$content
    Require ($view.FindName('Apply').ActualWidth -ge 80) 'Primary action is clipped.'
    Require ($view.FindName('RailColumn').ActualWidth -eq 76) 'Sidebar not compact on narrow screens.'
    Require ($view.FindName('PageScroll').ExtentWidth -le ($view.FindName('PageScroll').ViewportWidth+1)) 'Page is clipped horizontally.'
}
$view.Close()
'PASS campus/external type, internet and work labels, UU Remote opt-in, pause/resume, both themes, five views and compact layout'
