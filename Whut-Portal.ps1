function Test-WhutPortalUri([uri]$PortalUri) {
    $null -ne $PortalUri -and $PortalUri.IsAbsoluteUri -and
        $PortalUri.Scheme -in @('http', 'https') -and $PortalUri.IsDefaultPort -and
        $PortalUri.Host -eq '172.30.21.100' -and -not $PortalUri.UserInfo -and
        $PortalUri.AbsolutePath -ceq '/tpl/whut/login.html'
}

function Find-WhutPortalUri([string]$CurlPath, [string]$SourceAddress) {
    $options = @('-q', '--silent', '--noproxy', '*', '--ipv4', '--interface', $SourceAddress,
        '--connect-timeout', '2', '--max-time', '3', '--output', 'NUL', '--write-out', '%{redirect_url}')
    foreach ($probe in @('http://www.msftconnecttest.com/connecttest.txt', 'http://1.1.1.1/')) {
        $location = ((& $CurlPath @options $probe) -join '').Trim()
        $uri = $null
        if ($LASTEXITCODE -eq 0 -and [uri]::TryCreate($location, [UriKind]::Absolute, [ref]$uri) -and
            (Test-WhutPortalUri $uri) -and $uri.Query -match '[?&]acip=[^&]+' -and
            $uri.Query -match '[?&](?:userip|ip)=[^&]+') {
            return $uri
        }
    }
}

function Invoke-WhutBrowserCommand {
    param(
        [Net.WebSockets.ClientWebSocket]$Socket,
        [string]$Method,
        [hashtable]$Parameters,
        [Threading.CancellationToken]$Cancellation
    )
    $message = @{ id = 1; method = $Method }
    if ($null -ne $Parameters) { $message['params'] = $Parameters }
    $data = [Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject $message -Depth 8 -Compress))
    $segment = [ArraySegment[byte]]::new($data)
    $Socket.SendAsync($segment, [Net.WebSockets.WebSocketMessageType]::Text, $true, $Cancellation).GetAwaiter().GetResult() | Out-Null

    $buffer = [byte[]]::new(8192)
    $segment = [ArraySegment[byte]]::new($buffer)
    $stream = [IO.MemoryStream]::new()
    try {
        do {
            $stream.SetLength(0)
            do {
                $part = $Socket.ReceiveAsync($segment, $Cancellation).GetAwaiter().GetResult()
                if ($part.MessageType -eq 'Close') { throw 'The authentication browser closed.' }
                $stream.Write($buffer, 0, $part.Count)
            } until ($part.EndOfMessage)
            $reply = [Text.Encoding]::UTF8.GetString($stream.ToArray()) | ConvertFrom-Json
        } until ($reply.PSObject.Properties['id'] -and $reply.id -eq 1)
        if ($reply.PSObject.Properties['error']) { throw 'The browser could not complete the portal action.' }
        return $reply.result
    }
    finally {
        $stream.Dispose()
    }
}

function Invoke-WhutPortalClick {
    param([uri]$PortalUri, [PSCredential]$Credential, [scriptblock]$StillOnCampus)

    if (-not (Test-WhutPortalUri $PortalUri)) { throw 'The WHUT portal address was not recognized.' }
    $programFolders = @([Environment]::GetFolderPath('ProgramFilesX86'), [Environment]::GetFolderPath('ProgramFiles'))
    $edgePath = $programFolders | Where-Object { $_ } | ForEach-Object {
        Join-Path $_ 'Microsoft\Edge\Application\msedge.exe'
    } | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if (-not $edgePath) { throw 'Microsoft Edge is needed for automatic portal submission.' }

    $profileRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
    $profile = Join-Path $profileRoot ('WorkWifi-Edge-' + [guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($profile)
    $browser = $null
    $socket = $null
    $client = $null
    $deadline = [Threading.CancellationTokenSource]::new([TimeSpan]::FromSeconds(18))
    try {
        $arguments = @('--headless=new', '--no-first-run', '--no-default-browser-check', '--no-proxy-server',
            '--disable-background-networking', '--remote-debugging-address=127.0.0.1',
            '--remote-debugging-port=0', ('--user-data-dir="{0}"' -f $profile), 'about:blank')
        $browser = Start-Process -FilePath $edgePath -ArgumentList $arguments -WindowStyle Hidden -PassThru
        $portFile = Join-Path $profile 'DevToolsActivePort'
        $port = 0
        do {
            $deadline.Token.ThrowIfCancellationRequested()
            if ($browser.HasExited) { throw 'Edge closed before the portal was opened.' }
            if ([IO.File]::Exists($portFile)) {
                $lines = @(Get-Content -LiteralPath $portFile -ErrorAction SilentlyContinue)
                if ($lines.Count -gt 0 -and [int]::TryParse($lines[0], [ref]$port) -and $port -ge 1 -and $port -le 65535) {
                    break
                }
            }
            Start-Sleep -Milliseconds 200
        } while ($true)

        Add-Type -AssemblyName System.Net.Http
        $handler = [Net.Http.HttpClientHandler]::new()
        $handler.UseProxy = $false
        $handler.AllowAutoRedirect = $false
        $client = [Net.Http.HttpClient]::new($handler)
        $client.Timeout = [TimeSpan]::FromSeconds(4)
        $tabs = $client.GetStringAsync("http://127.0.0.1:$port/json/list").GetAwaiter().GetResult() | ConvertFrom-Json
        $page = $tabs | Where-Object type -eq 'page' | Select-Object -First 1
        if ($null -eq $page) { throw 'Could not open an Edge page for authentication.' }
        $webSocket = [uri]$page.webSocketDebuggerUrl
        if ($webSocket.Scheme -ne 'ws' -or $webSocket.Host -ne '127.0.0.1' -or $webSocket.Port -ne $port) {
            throw 'The browser debugging address was not local.'
        }
        $socket = [Net.WebSockets.ClientWebSocket]::new()
        $socket.Options.Proxy = $null
        $socket.ConnectAsync($webSocket, $deadline.Token).GetAwaiter().GetResult() | Out-Null
        $null = Invoke-WhutBrowserCommand $socket 'Page.navigate' @{ url = $PortalUri.AbsoluteUri } $deadline.Token

        $portalPath = ConvertTo-Json -InputObject $PortalUri.GetLeftPart([UriPartial]::Path) -Compress
        $findForm = @'
function findLoginForm(expected) {
    if (location.origin + location.pathname !== expected) return null;
    const account = document.getElementById('username');
    const password = document.getElementById('password');
    const submit = document.getElementById('login-account');
    const code = document.getElementById('codeNumber');
    const visible = element => element && element.getClientRects().length > 0 &&
        getComputedStyle(element).visibility !== 'hidden';
    if (!visible(account) || !visible(password) || !visible(submit) || visible(code) ||
        password.type !== 'password' || typeof window.checkForm !== 'function') return null;
    return { account, password, submit };
}
'@
        $readyExpression = "(() => { $findForm return Boolean(findLoginForm($portalPath)); })()"
        do {
            $ready = Invoke-WhutBrowserCommand $socket 'Runtime.evaluate' @{
                expression = $readyExpression; returnByValue = $true
            } $deadline.Token
            if ($ready.result.PSObject.Properties['value'] -and $ready.result.value -eq $true) { break }
            $deadline.Token.ThrowIfCancellationRequested()
            Start-Sleep -Milliseconds 300
        } while ($true)

        if (-not (& $StillOnCampus)) { return $false }
        $values = ConvertTo-Json -InputObject @{
            account = $Credential.UserName
            password = $Credential.GetNetworkCredential().Password
        } -Compress
        $click = @'
const form = findLoginForm(expected);
if (!form) return false;
form.account.value = values.account;
form.password.value = values.password;
form.account.dispatchEvent(new Event('input', { bubbles: true }));
form.password.dispatchEvent(new Event('input', { bubbles: true }));
form.submit.click();
return true;
'@
        $result = Invoke-WhutBrowserCommand $socket 'Runtime.evaluate' @{
            expression = "((expected, values) => { $findForm $click })($portalPath, $values)"
            returnByValue = $true
        } $deadline.Token
        if (-not $result.result.PSObject.Properties['value'] -or $result.result.value -ne $true) { return $false }
        Start-Sleep -Seconds 4
        return $true
    }
    finally {
        if ($null -ne $socket) {
            if ($socket.State -eq 'Open') {
                $close = [Threading.CancellationTokenSource]::new([TimeSpan]::FromSeconds(2))
                try { $null = Invoke-WhutBrowserCommand $socket 'Browser.close' $null $close.Token } catch { }
                finally { $close.Dispose() }
            }
            $socket.Dispose()
        }
        if ($null -ne $client) { $client.Dispose() }
        $deadline.Dispose()
        if ($null -ne $browser) {
            if (-not $browser.WaitForExit(2000)) { Stop-Process -InputObject $browser -Force -ErrorAction SilentlyContinue }
            $browser.Dispose()
        }
        $resolvedProfile = Resolve-Path -LiteralPath $profile -ErrorAction SilentlyContinue
        if ($null -ne $resolvedProfile -and $resolvedProfile.ProviderPath -eq $profile -and
            [IO.Path]::GetDirectoryName($resolvedProfile.ProviderPath) -eq $profileRoot.TrimEnd('\') -and
            [IO.Path]::GetFileName($profile) -match '^WorkWifi-Edge-[a-f0-9]{32}$') {
            Remove-Item -LiteralPath $resolvedProfile.ProviderPath -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}
