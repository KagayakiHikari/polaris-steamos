param([switch]$Ensure,[string]$EvidenceDirectory='C:\polaris-project\artifacts\N9-CONTINUE-20261002')
$ErrorActionPreference='Stop'
$pidPath=Join-Path $EvidenceDirectory 'wsl-keepalive-windows.pid'
$process=$null
if(Test-Path -LiteralPath $pidPath) {
    $taskPid=[int](Get-Content -LiteralPath $pidPath -Raw)
    $candidate=Get-CimInstance Win32_Process -Filter "ProcessId=$taskPid"
    if($candidate -and $candidate.Name -eq 'wsl.exe' -and $candidate.CommandLine -match 'Ubuntu-24.04.*sleep.*infinity') {$process=$candidate}
}
if(-not $process -and $Ensure) {
    $started=Start-Process -FilePath 'wsl.exe' -ArgumentList @('-d','Ubuntu-24.04','-u','root','--','/usr/bin/sleep','infinity') -WindowStyle Hidden -PassThru
    Set-Content -LiteralPath $pidPath -Value $started.Id
    $process=Get-CimInstance Win32_Process -Filter "ProcessId=$($started.Id)"
}
if(-not $process) {throw 'NFS_KEEPALIVE_ABSENT: run with -Ensure before a phone NFS session.'}
$snapshot=& wsl.exe -d Ubuntu-24.04 -u root -- sh -lc 'printf "BOOT_ID="; cat /proc/sys/kernel/random/boot_id; printf "UPTIME="; cat /proc/uptime; ps -eo pid,args | grep "[s]leep infinity"; systemctl is-active nfs-server; cat /proc/net/rpc/nfsd | head -n 3'
if($LASTEXITCODE -ne 0 -or ($snapshot|Out-String) -notmatch '(?m)^active\r?$') {throw 'NFS_SERVER_NOT_ACTIVE'}
$snapshot | Set-Content -LiteralPath (Join-Path $EvidenceDirectory ('wsl-health-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.txt'))
$snapshot
'KEEPALIVE_WINDOWS_PID='+$process.ProcessId
