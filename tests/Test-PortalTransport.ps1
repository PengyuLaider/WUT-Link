#Requires -Version 5.1
param([string]$AdapterPath=(Join-Path (Split-Path -Parent $PSScriptRoot) 'Whut-Portal.ps1'))
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
. $AdapterPath
$target=[uri]'http://172.30.21.100/tpl/whut/login.html?acip=fixture&ip=fixture'
if(-not (Test-WhutPortalUri $target)){throw 'Trusted campus portal rejected.'}
foreach($bad in 'http://example.invalid/tpl/whut/login.html','http://172.30.21.100:8080/tpl/whut/login.html','http://x@172.30.21.100/tpl/whut/login.html','http://172.30.21.100/other'){
    if(Test-WhutPortalUri ([uri]$bad)){ throw 'Unexpected portal accepted.' }
}
$responses=[Collections.Generic.Queue[string]]::new()
$responses.Enqueue('http://example.invalid/untrusted')
$responses.Enqueue($target.AbsoluteUri)
function Read-FixtureRedirect {
    if($args -notcontains '--interface' -or $args -notcontains '192.0.2.1' -or $args -notcontains '--noproxy'){throw 'Unbound portal discovery.'}
    $global:LASTEXITCODE=0
    $responses.Dequeue()
}
if ((Find-WhutPortalUri 'Read-FixtureRedirect' '192.0.2.1') -ne $target){throw 'Trusted redirect discovery failed.'}
$root=Join-Path ([IO.Path]::GetTempPath()) ('WutPortal-Fixture-'+[guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($root)
$report=Join-Path $root 'report.json'
$fixture=Join-Path $PSScriptRoot 'portal-transport-fixture.js'
$node=(Get-Command node -CommandType Application | Select-Object -First 1).Source
function Start-Process {
    param($FilePath,$ArgumentList,$WindowStyle,[switch]$PassThru)
    if([IO.Path]::GetFileName($FilePath) -ine 'msedge.exe' -or $ArgumentList -notcontains '--headless=new'){throw 'Unexpected authentication process request.'}
    $dirArg=$ArgumentList | Where-Object { $_ -like '--user-data-dir=*' } | Select-Object -First 1
    $directory=$dirArg.Substring('--user-data-dir='.Length).Trim('"')
    $info=[Diagnostics.ProcessStartInfo]::new($node,('"{0}" "{1}" "{2}"' -f $fixture,$directory,$report))
    $info.UseShellExecute=$false; $info.CreateNoWindow=$true
    [Diagnostics.Process]::Start($info)
}
$secure=[Security.SecureString]::new()
foreach($c in 'fixture-only-password'.ToCharArray()){$secure.AppendChar($c)}
$secure.MakeReadOnly()
try{
    $cred=[PSCredential]::new('transport-fixture',$secure)
    foreach($onCampus in $true,$false){
        [IO.File]::Delete($report)
        $clicked=Invoke-WhutPortalClick $target $cred { $onCampus }
        $events=ConvertFrom-Json ([IO.File]::ReadAllText($report))
        if($clicked -ne $onCampus -or $events.submitted -ne $onCampus -or -not $events.navigated -or
            $events.readyChecks -lt 2 -or -not $events.closed){throw 'Unexpected CDP exchange.'}
    }
    'PASS installed portal logic: trusted redirect, real HTTP/WebSocket transport, delayed form, dummy submission, SSID recheck and clean close; no browser or campus traffic'
}finally{
    $secure.Dispose(); [IO.File]::Delete($report); [IO.Directory]::Delete($root)
}
