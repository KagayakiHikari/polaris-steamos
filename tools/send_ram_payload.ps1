param(
 [Parameter(Mandatory=$true)][string]$FilePath,
 [Parameter(Mandatory=$true)][string]$ExpectedSha256,
 [string]$Address='192.168.7.2',
 [ValidateRange(1024,65535)][int]$Port=18889
)
$ErrorActionPreference='Stop'
if ($ExpectedSha256 -notmatch '^[a-fA-F0-9]{64}$') { throw 'INVALID_HASH' }
$item=Get-Item -LiteralPath $FilePath
if ($item.PSIsContainer -or $item.Length -gt 32MB) { throw 'PAYLOAD_SIZE_GATE' }
if ((Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash -ne $ExpectedSha256) { throw 'HASH_GATE' }
$client=[Net.Sockets.TcpClient]::new()
try {
 if (-not $client.ConnectAsync($Address,$Port).Wait(5000)) { throw 'CONNECT_TIMEOUT' }
 $client.SendTimeout=15000
 $client.ReceiveTimeout=15000
 $stream=$client.GetStream()
 $input=[IO.File]::OpenRead($item.FullName)
 try { $input.CopyTo($stream,1048576); $stream.Flush() } finally { $input.Dispose() }
 $client.Client.Shutdown([Net.Sockets.SocketShutdown]::Send)
 # Wait for the nc receiver to finish, rather than racing the next device hash.
 # EOF is a transport-completion signal, not a substitute for device SHA256.
 $buffer=[byte[]]::new(1024)
 $received=0
 while (($count=$stream.Read($buffer,0,$buffer.Length)) -gt 0) {
  $received += $count
  if ($received -gt 4096) { throw 'UNEXPECTED_RECEIVER_RESPONSE' }
 }
 "SENT_RECEIVER_CLOSED bytes=$($item.Length) SHA256=$ExpectedSha256 DEVICE_HASH_STILL_REQUIRED"
} finally { $client.Dispose() }
