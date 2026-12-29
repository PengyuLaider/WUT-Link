#Requires -Version 5.1
param([Parameter(Mandatory)][string]$AuditDir,[string]$Version='3.0.0')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$bundle=Join-Path $root "WUT-Link-$Version-Setup.zip"
$release=Join-Path $AuditDir 'release'
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::ExtractToDirectory($bundle,$release)
$msi=Join-Path $release "WUT-Link-$Version.msi"
$setup=Join-Path $release 'WUT-Link-Setup.exe'
if((Get-FileHash $msi).Hash -cne (Get-FileHash (Join-Path $root "WUT-Link-$Version.msi")).Hash){throw 'Package mismatch.'}
$report=Join-Path $AuditDir 'setup-commands.json'
$p=Start-Process -FilePath $setup -ArgumentList @('--inspect',('"{0}"' -f $report)) -WindowStyle Hidden -PassThru -Wait
if($p.ExitCode -ne 0){throw 'Setup hash inspection failed.'}
$info=ConvertFrom-Json ([IO.File]::ReadAllText($report))
if($info.sha256 -cne (Get-FileHash $msi).Hash -or $info.machineVerb -cne 'runas' -or
   $info.engine -ine (Join-Path ([Environment]::SystemDirectory) 'msiexec.exe') -or
   $info.machineArguments -notmatch 'ALLUSERS=1 MSIINSTALLPERUSER=""' -or $info.userArguments -notmatch 'ALLUSERS=2 MSIINSTALLPERUSER=1'){throw 'Setup scope or payload binding failed.'}
'PASS published ZIP, SHA-256 binding and Windows runas command'
$a=[Reflection.Assembly]::LoadFrom($setup)
$flags=[Reflection.BindingFlags]'NonPublic,Static'
$setupView=$a.GetType('WutLink.Setup').GetMethod('CreateView',$flags).Invoke($null,$null)
if(-not $setupView.FindName('User').IsChecked -or $setupView.FindName('Machine').IsChecked){throw 'Scope selection default is incorrect.'}
$frame=[Windows.Controls.Border]::new()
$frame.Resources.MergedDictionaries.Add($setupView.Resources)
$frame.SetResourceReference([Windows.Documents.TextElement]::ForegroundProperty,'Ink')
$frame.SetValue([Windows.Documents.TextElement]::FontFamilyProperty,$setupView.FontFamily)
$frame.SetValue([Windows.Documents.TextElement]::FontSizeProperty,$setupView.FontSize)
$inner=$setupView.Content
$setupView.Content=$null
$frame.Child=$inner
$size=[Windows.Size]::new(528,402)
$frame.Measure($size);$frame.Arrange([Windows.Rect]::new($size));$frame.UpdateLayout()
$preview=[Windows.Media.Imaging.RenderTargetBitmap]::new(528,402,96,96,[Windows.Media.PixelFormats]::Pbgra32)
$preview.Render($frame)
$encoder=[Windows.Media.Imaging.PngBitmapEncoder]::new()
$encoder.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($preview))
$stream=[IO.File]::Create((Join-Path $AuditDir 'setup.png'))
try{$encoder.Save($stream)}finally{$stream.Dispose()}
$frame.Child=$null
$setupView.Content=$inner
$setupView.FindName('Machine').IsChecked=$true
if($setupView.FindName('User').IsChecked){throw 'Scope controls not exclusive.'}
$setupView.Close()
'PASS setup window and scope selection, off-screen'

# Simulate the command-line properties *before* the Installer opens each package.
# Only cost the paths; no install transaction is started and no elevation is requested.
function Verify-Scope($mode){
    $copy=Join-Path $AuditDir ("scope-"+$mode+".msi")
    [IO.File]::Copy($msi,$copy)
    $engine=New-Object -ComObject WindowsInstaller.Installer
    if($mode -eq 'machine'){
        $db=$engine.OpenDatabase($copy,1)
        $q=[char]96
        foreach($sql in @(
            ("UPDATE {0}Property{0} SET {0}Value{0}='1' WHERE {0}Property{0}='ALLUSERS'" -f $q),
            ("DELETE FROM {0}Property{0} WHERE {0}Property{0}='MSIINSTALLPERUSER'" -f $q)
        )){
            $v=$db.OpenView($sql);$v.Execute();$v.Close();[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($v)
        }
        $db.Commit();[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($db)
    }
    $session=$engine.OpenPackage($copy,1)
    try{
        foreach($action in 'CostInitialize','FileCost','CostFinalize'){if($session.DoAction($action) -ne 1){throw "Installer costing failed at $action"}}
        $install=$session.TargetPath('INSTALLDIR').TrimEnd('\')
        $startup=$session.TargetPath('StartupFolder').TrimEnd('\')
        $menu=$session.TargetPath('ProgramMenuFolder').TrimEnd('\')
        if($mode -eq 'machine'){
            $base=[Environment]::GetFolderPath('ProgramFilesX86');if(-not $base){$base=[Environment]::GetFolderPath('ProgramFiles')}
            $expectedStart=[Environment]::GetFolderPath('CommonStartup');$expectedMenu=[Environment]::GetFolderPath('CommonPrograms')
            if($session.Property('ALLUSERS') -ne '1'){throw 'Not a machine installation context.'}
        }else{
            $base=Join-Path $env:LOCALAPPDATA 'Programs';$expectedStart=[Environment]::GetFolderPath('Startup');$expectedMenu=[Environment]::GetFolderPath('Programs')
        }
        if($install -ine (Join-Path $base 'WUT Link') -or $startup -ine $expectedStart -or $menu -ine $expectedMenu){
            throw "Unexpected destinations for $mode : $install | $startup | $menu"
        }
        "PASS Windows Installer $mode program, Start menu and login startup destinations"
    }finally {
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($session)
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($engine)
        [IO.File]::Delete($copy)
    }
}
Verify-Scope 'user'
Verify-Scope 'machine'
