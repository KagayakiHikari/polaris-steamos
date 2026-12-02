$ErrorActionPreference = 'Stop'
$root = 'C:\polaris-project'
$obs = Join-Path $root 'artifacts\M1.7C-N2A-R4C-PC3A-R3-OBSERVER-V3'
$artifact = Join-Path $root 'artifacts\M1.7C-N2A-R4C-PC3A-R3-live-device-evidence.txt'
$log = Join-Path $root 'logs\m1.7c-n2a-r4c-pc3a-r3-live.log'
$utf8 = [Text.UTF8Encoding]::new($false)
function Record([string]$m) { [IO.File]::AppendAllText($log, "$((Get-Date).ToString('o'))|$m$([Environment]::NewLine)", $utf8); Write-Output $m }
function Ports {
    @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Class -eq 'Ports' -and $_.FriendlyName -match '\(COM\d+\)' -and $_.InstanceId -match 'VID_18D1&PID_D001' } | ForEach-Object {
        $com = if ($_.FriendlyName -match '\((COM\d+)\)') { $Matches[1] } else { $null }
        [pscustomobject]@{ DeviceID=$com; Name=$_.FriendlyName; PNPDeviceID=$_.InstanceId; Status=$_.Status }
    })
}
function Usb([string]$wantedPid) { @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -match "VID_18D1&PID_$wantedPid" }) }
function ReadUntil([IO.Ports.SerialPort]$p,[string]$marker,[int]$timeout) { $sb=[Text.StringBuilder]::new(); $sw=[Diagnostics.Stopwatch]::StartNew(); while($sw.ElapsedMilliseconds -lt $timeout){$x=$p.ReadExisting(); if($x){[void]$sb.Append($x); if($sb.ToString().Contains($marker)){break}}; Start-Sleep -Milliseconds 50}; $sw.Stop(); [pscustomobject]@{Text=$sb.ToString();Found=$sb.ToString().Contains($marker);Ms=$sw.ElapsedMilliseconds} }
function Open-Rescue([string]$device) { $p=[IO.Ports.SerialPort]::new($device,115200,[IO.Ports.Parity]::None,8,[IO.Ports.StopBits]::One); $p.Handshake=[IO.Ports.Handshake]::None; $p.DtrEnable=$true; $p.RtsEnable=$true; $p.Encoding=[Text.Encoding]::ASCII; $p.Open(); Start-Sleep -Milliseconds 300; [void]$p.ReadExisting(); return $p }
function Command([IO.Ports.SerialPort]$p,[string]$cmd,[string]$marker,[int]$timeout=10000) { $p.Write($cmd+"; echo $marker`n"); $r=ReadUntil $p $marker $timeout; Record ("cmd=$cmd marker=$marker found=$($r.Found)"); Record ("out="+($r.Text -replace 'androidboot\.serialno=\S+','androidboot.serialno=[serial-redacted]').TrimEnd()); return $r }

New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
Record 'TASK=M1.7C-N2A-R4C-PC3A-R3'
Record 'device_operation=one_ram_boot_already_completed_by_parent; transition_trigger=not_yet'
$deadline=(Get-Date).AddSeconds(30); $port=$null
while((Get-Date) -lt $deadline){
    $pnp=@(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Class -eq 'Ports' -and $_.InstanceId -match 'VID_18D1&PID_D001' })
    foreach($d in $pnp){ $com=$null; if(([string]$d.FriendlyName -match '\((COM\d+)\)')){$com=$Matches[1]}; if($com){$port=[pscustomobject]@{DeviceID=$com;Name=$d.FriendlyName;PNPDeviceID=$d.InstanceId;Status=$d.Status};break} }
    if($port){break}; Start-Sleep -Milliseconds 250
}
if(-not $port){Record 'STOP=target D001 COM not present'; exit 41}
Record "initial_usb=$((Usb 'D001' | Select-Object -ExpandProperty InstanceId) -join ',')"
Record "initial_com=$($port.DeviceID);name=$($port.Name)"
$health=Get-Content (Join-Path $obs 'observer-v3-health.log') -ErrorAction Stop
$fastA=Get-Content (Join-Path $obs 'observer-v3-fast-a.log') -ErrorAction Stop
$fastB=Get-Content (Join-Path $obs 'observer-v3-fast-b.log') -ErrorAction Stop
$ready=(($health -match 'FAST-A_ALIVE') -and ($health -match 'FAST-B_ALIVE') -and ($health -match 'ENRICHER_ALIVE') -and (($fastA -join "`n") -match 'PID_D001') -and (($fastB -join "`n") -match 'PID_D001'))
Record "observer_ready=$ready"
if(-not $ready){Record 'STOP=observer V3 readiness failed'; exit 42}
$serial=Open-Rescue $port.DeviceID
try {
    $wake=ReadUntil $serial '/ #' 5000; Record "initial_prompt=$($wake.Found)"
    $r=Command $serial 'echo RESCUE_ALIVE' '__R3_ALIVE__'; Record "initial_rescue_alive=$($r.Text -match 'RESCUE_ALIVE')"
    $r=Command $serial 'uname -r' '__R3_KERNEL__'; Record "initial_kernel=$($r.Text.Trim())"
    $r=Command $serial 'cat /run/m1.7c-state-supervisor.state' '__R3_STATE__'; Record "initial_state=$($r.Text.Trim())"
    $r=Command $serial 'echo PC3A_R3_INITIAL_D001_OK' '__R3_INITIAL__'; Record "initial_marker=$($r.Text -match 'PC3A_R3_INITIAL_D001_OK')"
    $r=Command $serial '/sbin/m1.7c-request-d004-acm-test' '__R3_TRIGGER__' 10000; Record "transition_accepted=$($r.Text -match 'TRANSITION_ACCEPTED')"; Record 'transition_trigger_count=1'
} finally { if($serial.IsOpen){$serial.Close()};$serial.Dispose() }
$triggerTime=Get-Date; Record "trigger_host_time=$($triggerTime.ToString('o'))"
$goneDeadline=(Get-Date).AddSeconds(20); $d004Seen=$false; $d001Gone=$false
while((Get-Date) -lt $goneDeadline){$d1=Usb 'D001';$d4=Usb 'D004'; if($d1.Count -eq 0){$d001Gone=$true};if($d4.Count -gt 0){$d004Seen=$true;Record "host_d004_snapshot=$($d4 | Select-Object Status,Class,FriendlyName,InstanceId | Out-String)";break};Start-Sleep -Milliseconds 100}
Record "host_d001_removed=$d001Gone;host_d004_seen=$d004Seen"
$returnDeadline=(Get-Date).AddSeconds(30);$recovered=$null
while((Get-Date) -lt $returnDeadline){$d1=Usb 'D001';$ps=Ports;if($d1.Count -gt 0 -and $ps.Count -eq 1){$recovered=$ps[0];break};Start-Sleep -Milliseconds 250}
if(-not $recovered){Record 'STOP=D001 recovery COM not observed';exit 43}
Record "recovered_com=$($recovered.DeviceID);recovered_usb=$((Usb 'D001' | Select-Object -ExpandProperty InstanceId)-join ',')"
$serial=Open-Rescue $recovered.DeviceID
try {
    $wake=ReadUntil $serial '/ #' 5000; Record "recovery_prompt=$($wake.Found)"
    $r=Command $serial 'echo RESCUE_ALIVE' '__R3_REC_ALIVE__'; Record "recovery_rescue_alive=$($r.Text -match 'RESCUE_ALIVE')"
    $r=Command $serial 'uname -r' '__R3_REC_KERNEL__'; Record "recovery_kernel=$($r.Text.Trim())"
    $r=Command $serial 'echo PC3A_R3_D001_RECOVERY_OK' '__R3_RECOVERY__'; Record "recovery_marker=$($r.Text -match 'PC3A_R3_D001_RECOVERY_OK')"
    $r=Command $serial 'cat /run/m1.7c-state-supervisor.state' '__R3_REC_STATE__'; Record "recovery_state=$($r.Text.Trim())"
    $r=Command $serial 'grep -E "D004|D001|HEARTBEAT|TRANSITION" /run/m1.7c-state-supervisor.log' '__R3_LOG__'; Record "supervisor_log=$($r.Text.Trim())"
    $r=Command $serial 'cat /run/m1.7c-transition.log' '__R3_TRANSITION_LOG__'; Record "transition_log=$($r.Text.Trim())"
    Start-Sleep -Seconds 30
    $r=Command $serial 'echo PC3A_R3_STABILITY_OK' '__R3_STABLE__'; Record "stability_marker=$($r.Text -match 'PC3A_R3_STABILITY_OK')"
    $r=Command $serial 'uname -r' '__R3_STABLE_KERNEL__'; Record "stability_kernel=$($r.Text.Trim())"
} finally { if($serial.IsOpen){$serial.Close()};$serial.Dispose() }
$post=Get-Content (Join-Path $obs 'observer-v3-timeline.log') -ErrorAction SilentlyContinue
Record "observer_timeline_lines=$($post.Count)"
Record 'safety=fastboot_boot=1;transition_trigger=1;flash=0;erase=0;format=0;reboot=0;EDL=0;UFS=0;persistent_write=0;driver_changes=0;network_changes=0'
Record 'LIVE_TEST_END'
"M1.7C-N2A-R4C-PC3A-R3 live evidence`nlog=$log`nobserver=$obs`ntrigger_count=1`nfastboot_boot_count=1`n" | Set-Content -LiteralPath $artifact -Encoding UTF8
