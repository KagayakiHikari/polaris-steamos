param(
 [Parameter(Mandatory=$true)][string]$ArtifactDir,
 [Parameter(Mandatory=$true)][string]$CommandFile,
 [string]$PortName='COM3',
 [string]$OutputName='capture.txt'
)
$ErrorActionPreference='Stop'
$body=Get-Content -LiteralPath $CommandFile -Raw
$nonce=[guid]::NewGuid().ToString('N')
$p=[System.IO.Ports.SerialPort]::new($PortName,115200,[System.IO.Ports.Parity]::None,8,[System.IO.Ports.StopBits]::One)
$p.DtrEnable=$false
$p.RtsEnable=$false
$p.WriteTimeout=1000
$cap=[Text.StringBuilder]::new()
try {
 $p.Open()
 $p.Write($body.Trim()+'; printf ''\n__DONE_'+$nonce+'__\n'''+"`r`n")
 $t=[Diagnostics.Stopwatch]::StartNew()
 while($t.Elapsed.TotalSeconds -lt 8) {
  [void]$cap.Append($p.ReadExisting())
  if($cap.Length -gt 49152) {throw 'CAPTURE_LIMIT_NO_MORE_TX'}
  if($cap.ToString() -match ('(?m)^__DONE_'+$nonce+'__\r?$')) {break}
  Start-Sleep -Milliseconds 20
 }
 $safe=[regex]::Replace($cap.ToString(),'(?i)\b((?:androidboot\.)?(?:serialno|imei|meid|cpuid))=[^\s]+','$1=[REDACTED]')
 Set-Content -LiteralPath (Join-Path $ArtifactDir $OutputName) -Value $safe
 Write-Output $safe
 if($safe -notmatch ('(?m)^__DONE_'+$nonce+'__\r?$')) {throw 'MISSING_COMPLETION_NO_MORE_TX'}
} finally {
 if($p.IsOpen) {$p.Close()}
 $p.Dispose()
}
