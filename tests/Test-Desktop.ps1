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
foreach($n in 0..3){
    $shell.Navigate($n)
    $page=$view.FindName(@('Overview','Campus','Backup','Settings')[$n])
    Require ($page.Visibility -eq 'Visible') 'Page navigation failed.'
}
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
$view.FindName('Notice').Text='配置已保存，关闭窗口后监控会继续运行。'
Require ($view.FindName('CurrentSsid').Text -eq 'WHUT-WLAN') 'SSID display failed.'
$content=$view.Content
$view.Content=$null
$frame=[Windows.Controls.Border]::new()
$frame.Resources.MergedDictionaries.Add($view.Resources)
$frame.SetResourceReference([Windows.Documents.TextElement]::ForegroundProperty,'Ink')
$frame.SetValue([Windows.Documents.TextElement]::FontFamilyProperty,$view.FontFamily)
$frame.SetValue([Windows.Documents.TextElement]::FontSizeProperty,$view.FontSize)
$frame.Child=$content
foreach($screen in 'overview','external','campus','backup','settings') {
    # Palette changes address the named Window controls, so reattach for this step.
    $frame.Child=$null; $view.Content=$content
    $mode=if($screen -in 'external','backup'){'dark'}else{'light'}
    $shell.SetTheme($mode,$false)
    $shell.Navigate(@{overview=0;external=0;campus=1;backup=2;settings=3}[$screen])
    if($screen -eq 'external'){Show-Sample $homeSample}else{Show-Sample $campus}
    $view.FindName('Notice').Text=if($screen -in 'campus','backup'){'填写本人的校园网账号和密码，再保存并启动。'}else{'已加载此 Windows 用户的配置。'}
    if($screen -eq 'backup'){$view.FindName('Networks').SelectedIndex=1}
    $view.Content=$null; $frame.Child=$content
    $size=[Windows.Size]::new(944,680)
    $frame.Measure($size); $frame.Arrange([Windows.Rect]::new($size)); $frame.UpdateLayout()
    $image=[Windows.Media.Imaging.RenderTargetBitmap]::new(944,680,96,96,[Windows.Media.PixelFormats]::Pbgra32)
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
foreach($n in 0..3){
    $shell.Navigate($n);$content.Measure($small);$content.Arrange([Windows.Rect]::new($small));$content.UpdateLayout()
    Require ($view.FindName('Apply').ActualWidth -ge 80) 'Primary action is clipped.'
}
$view.Close()
'PASS campus/external type, internet and work labels across 12 display states, both themes, four views and compact layout'
