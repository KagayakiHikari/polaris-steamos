param(
    [Parameter(Mandatory=$true)][string]$BundlePath,
    [int]$Port = 18888,
    [int]$AcceptTimeoutSeconds = 90
)
$ErrorActionPreference = 'Stop'
$localAddress = [Net.IPAddress]::Parse('192.168.7.1')
$allowedPeer = '192.168.7.2'
$route = '/n8b-rndis-bundle.tar.gz'
$file = Get-Item -LiteralPath $BundlePath
if (-not $file.Exists -or $file.Length -le 0) { throw 'BUNDLE_MISSING_OR_EMPTY' }
$listener = [Net.Sockets.TcpListener]::new($localAddress, $Port)
$listener.Server.ExclusiveAddressUse = $true
$listener.Start(1)
Write-Output "N8B_HTTP_LISTENER_READY local=$localAddress`:$Port bytes=$($file.Length)"
try {
    $deadline = [DateTime]::UtcNow.AddSeconds($AcceptTimeoutSeconds)
    while (-not $listener.Pending()) {
        if ([DateTime]::UtcNow -ge $deadline) { throw 'HTTP_ACCEPT_TIMEOUT' }
        Start-Sleep -Milliseconds 100
    }
    $client = $listener.AcceptTcpClient()
    try {
        $peer = ([Net.IPEndPoint]$client.Client.RemoteEndPoint).Address.ToString()
        if ($peer -ne $allowedPeer) { throw "UNAUTHORIZED_PEER_$peer" }
        $client.ReceiveTimeout = 10000
        $client.SendTimeout = 180000
        $stream = $client.GetStream()
        $reader = [IO.StreamReader]::new($stream, [Text.Encoding]::ASCII, $false, 1024, $true)
        $request = $reader.ReadLine()
        $headerBytes = 0
        while ($true) {
            $line = $reader.ReadLine()
            if ($null -eq $line) { throw 'HTTP_HEADERS_TRUNCATED' }
            $headerBytes += $line.Length + 2
            if ($headerBytes -gt 8192) { throw 'HTTP_HEADERS_TOO_LARGE' }
            if ($line.Length -eq 0) { break }
        }
        if ($request -notmatch '^GET /n8b-rndis-bundle\.tar\.gz HTTP/1\.[01]$') { throw 'UNEXPECTED_HTTP_REQUEST' }
        $header = "HTTP/1.1 200 OK`r`nContent-Type: application/gzip`r`nContent-Length: $($file.Length)`r`nConnection: close`r`nCache-Control: no-store`r`n`r`n"
        $headerBuffer = [Text.Encoding]::ASCII.GetBytes($header)
        $stream.Write($headerBuffer, 0, $headerBuffer.Length)
        $input = [IO.File]::OpenRead($file.FullName)
        try {
            $buffer = New-Object byte[] (1024 * 1024)
            [long]$sent = 0
            while (($read = $input.Read($buffer, 0, $buffer.Length)) -gt 0) {
                $stream.Write($buffer, 0, $read)
                $sent += $read
            }
            $stream.Flush()
            if ($sent -ne $file.Length) { throw 'HTTP_TRANSFER_LENGTH_MISMATCH' }
            Write-Output "N8B_HTTP_TRANSFER_COMPLETE peer=$peer bytes=$sent"
        } finally { $input.Dispose(); $reader.Dispose(); $stream.Dispose() }
    } finally { $client.Dispose() }
} finally { $listener.Stop() }
