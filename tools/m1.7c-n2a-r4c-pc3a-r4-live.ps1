$ErrorActionPreference = 'Stop'
$root = 'C:\polaris-project'
$observerScript = Join-Path $root 'artifacts\pc3a-observer-v3.1.ps1'
$observerDir = Join-Path $root 'artifacts\M1.7C-N2A-R4C-PC3A-R4-OBSERVER-V31-R1'
$stopFile = Join-Path $observerDir 'STOP'
$artifactDir = Join-Path $root 'artifacts\M1.7C-N2A-R4C-PC3A-R4'
$logPath = Join-Path $root 'logs\m1.7c-n2a-r4c-pc3a-r4-live.log'
$timelinePath = Join-Path $artifactDir 'host-pnp-timeline.jsonl'
$utf8 = [Text.UTF8Encoding]::new($false)
$observerParent = $null
$serial = $null
$triggerCount = 0
function Rec([string]$s) { [IO.File]::AppendAllText($logPath, "$(Get-Date -Format o)|$s$([Environment]::NewLine)", $utf8); Write-Output $s }
function ReadUntil([IO.Ports.SerialPort]$p,[string]$marker,[int]$timeoutMs) { $sb=[Text.StringBuilder]::new();$sw=[Diagnostics.Stopwatch]::StartNew();while($sw.ElapsedMilliseconds -lt $timeoutMs){$v=$p.ReadExisting();if($v){[void]$sb.Append($v);if($sb.ToString().Contains($marker)){break}};Start-Sleep -Milliseconds 35};$sw.Stop();[pscustomobject]@{Text=$sb.ToString();Found=$sb.ToString().Contains($marker);Ms=$sw.ElapsedMilliseconds} }
function OpenPort([string]$name) { $p=[IO.Ports.SerialPort]::new($name,115200,[IO.Ports.Parity]::None,8,[IO.Ports.StopBits]::One);$p.Handshake=[IO.Ports.Handshake]::None;$p.DtrEnable=$true;$p.RtsEnable=$true;$p.Encoding=[Text.Encoding]::ASCII;$p.ReadTimeout=100;$p.WriteTimeout=1000;$p.Open();Start-Sleep -Milliseconds 250;[void]$p.ReadExisting();$p }
function SendCmd([IO.Ports.SerialPort]$p,[string]$cmd,[string]$marker,[int]$timeoutMs=8000) { $p.Write($cmd+"; echo $marker`n");$r=ReadUntil $p $marker $timeoutMs;Rec "SERIAL_CMD=$cmd;marker=$marker;found=$($r.Found);elapsed_ms=$($r.Ms)";Rec ("SERIAL_OUTPUT="+($r.Text -replace 'androidboot\.serialno=\S+','androidboot.serialno=[serial-redacted]').TrimEnd());$r }
function Get-UsbSnapshot {
    $dev=@(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like 'USB\VID_18D1*' -or ($_.Class -eq 'Ports' -and $_.FriendlyName -match '\(COM\d+\)') } | ForEach-Object { [pscustomobject]@{status=$_.Status;class=$_.Class;name=$_.FriendlyName;instance=$_.InstanceId;timestamp=(Get-Date -Format o)} })
    $json=[pscustomobject]@{timestamp=(Get-Date -Format o);devices=$dev}|ConvertTo-Json -Depth 6 -Compress
    [IO.File]::AppendAllText($timelinePath,$json+[Environment]::NewLine,$utf8)
    $dev
}
function FindD001Port { @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Class -eq 'Ports' -and $_.InstanceId -match 'VID_18D1&PID_D001' -and $_.FriendlyName -match '\((COM\d+)\)' } | ForEach-Object { [pscustomobject]@{Name=$Matches[1];FriendlyName=$_.FriendlyName;InstanceId=$_.InstanceId;Status=$_.Status} }) }
function FindAnyPhonePort { @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.Class -eq 'Ports' -and $_.InstanceId -match 'VID_18D1' -and $_.FriendlyName -match '\((COM\d+)\)' } | ForEach-Object { [pscustomobject]@{Name=$Matches[1];FriendlyName=$_.FriendlyName;InstanceId=$_.InstanceId;Status=$_.Status} }) }
New-Item -ItemType Directory -Force -Path $observerDir,$artifactDir,(Split-Path $logPath) | Out-Null
if(Test-Path -LiteralPath $stopFile){Remove-Item -LiteralPath $stopFile -Force}
Rec 'TASK=M1.7C-N2A-R4C-PC3A-R4'
Rec 'FASTBOOT_BOOT_COUNT=1 (already executed once by parent turn); transition_trigger_count=0'
try {
    $observerParent=Start-Process -FilePath 'powershell.exe' -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$observerScript`" -Mode Observe -OutputDir `"$observerDir`" -StopFile `"$stopFile`" -PollMs 100" -WindowStyle Hidden -PassThru
    Rec "OBSERVER_START=$(Get-Date -Format o);PARENT_PID=$($observerParent.Id)"
    $deadline=(Get-Date).AddSeconds(45);$d001=$null
    while((Get-Date) -lt $deadline){$d001=FindD001Port|Select-Object -First 1;if($d001){$fa=Get-Content (Join-Path $observerDir 'observer-v3.1-fast-a.log') -ErrorAction SilentlyContinue -Raw;$fb=Get-Content (Join-Path $observerDir 'observer-v3.1-fast-b.log') -ErrorAction SilentlyContinue -Raw;$ha=Get-Content (Join-Path $observerDir 'observer-v3.1-health-a.log') -ErrorAction SilentlyContinue -Raw;$hb=Get-Content (Join-Path $observerDir 'observer-v3.1-health-b.log') -ErrorAction SilentlyContinue -Raw;$he=Get-Content (Join-Path $observerDir 'observer-v3.1-health-enricher.log') -ErrorAction SilentlyContinue -Raw;if($fa -match 'PID_D001' -and $fa -match 'COM3' -and $fb -match 'PID_D001' -and $fb -match 'COM3' -and $ha -match 'A_ALIVE' -and $hb -match 'B_ALIVE' -and $he -match 'ENRICHER_ALIVE'){break}};Start-Sleep -Milliseconds 150}
    if(-not $d001 -or $fa -notmatch 'PID_D001' -or $fb -notmatch 'PID_D001' -or $ha -notmatch 'A_ALIVE' -or $hb -notmatch 'B_ALIVE' -or $he -notmatch 'ENRICHER_ALIVE'){Rec 'STOP=initial D001 or observer readiness failed';exit 51}
    Rec "INITIAL_D001=$($d001.InstanceId);COM=$($d001.Name);status=$($d001.Status)"
    Rec "FAST_A_PID=$([regex]::Match($ha,'A_START[^\r\n]*PID=(\d+)').Groups[1].Value);FAST_B_PID=$([regex]::Match($hb,'B_START[^\r\n]*PID=(\d+)').Groups[1].Value);ENRICHER_PID=$([regex]::Match($he,'ENRICHER_START[^\r\n]*PID=(\d+)').Groups[1].Value)"
    $serial=OpenPort $d001.Name
    $r=SendCmd $serial 'echo RESCUE_ALIVE' '__R4_ALIVE__';if(-not $r.Found -or $r.Text -notmatch 'RESCUE_ALIVE'){Rec 'STOP=rescue alive check failed';exit 52}
    $r=SendCmd $serial 'uname -r' '__R4_KERNEL__';if(-not $r.Found -or $r.Text -notmatch '7\.1\.0-rc1-sdm845-g85f1df2a4ec7'){Rec 'STOP=kernel check failed';exit 53}
    $r=SendCmd $serial 'cat /run/m1.7c-state-supervisor.state' '__R4_STATE__';if(-not $r.Found -or $r.Text -notmatch 'D001_READY'){Rec 'STOP=initial state not D001_READY';exit 54}
    $r=SendCmd $serial 'echo PC3A_R4_INITIAL_D001_OK' '__R4_INITIAL__';if(-not $r.Found){Rec 'STOP=initial shell check failed';exit 55}
    $r=SendCmd $serial 'cat /run/m1.7c-state-supervisor.log' '__R4_HB__';Rec "INITIAL_STATE_LOG_HEARTBEAT_MARKER=$($r.Text -match 'HEARTBEAT')"
    $samples=Get-UsbSnapshot;Rec "HOST_INITIAL_USB_SNAPSHOT=$($samples|ConvertTo-Json -Compress -Depth 5)"
    $faAlive=Get-Content (Join-Path $observerDir 'observer-v3.1-health-a.log') -Raw;$fbAlive=Get-Content (Join-Path $observerDir 'observer-v3.1-health-b.log') -Raw
    $faPid=[int]([regex]::Match($faAlive,'A_START[^\r\n]*PID=(\d+)').Groups[1].Value);$fbPid=[int]([regex]::Match($fbAlive,'B_START[^\r\n]*PID=(\d+)').Groups[1].Value);$enPid=[int]([regex]::Match($he,'ENRICHER_START[^\r\n]*PID=(\d+)').Groups[1].Value)
    if(-not(Get-Process -Id $faPid -ErrorAction SilentlyContinue) -or -not(Get-Process -Id $fbPid -ErrorAction SilentlyContinue) -or -not(Get-Process -Id $enPid -ErrorAction SilentlyContinue)){Rec 'STOP=observer process not alive';exit 56}
    $gateTime=Get-Date
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $observerScript -Mode Gate -OutputDir $observerDir
    $gateExit=$LASTEXITCODE;$gateLine=Get-Content (Join-Path $observerDir 'observer-v3.1-gate.log') -ErrorAction SilentlyContinue | Select-Object -Last 1
    Rec "TRIGGER_GATE_EXIT=$gateExit;line=$gateLine"
    if($gateExit -ne 0 -or $gateLine -notmatch '^TRIGGER_GATE_PASS'){Rec 'STOP=TRIGGER_GATE_FAIL;DO_NOT_TRIGGER';exit 57}
    $gatePassTime=[DateTimeOffset]::Parse(($gateLine -split ' ',3)[1]).LocalDateTime
    $serial.Write('/sbin/m1.7c-request-d004-acm-test; echo __R4_TRIGGER__' + "`n");$triggerStart=Get-Date;$triggerCount=1
    Rec "TRIGGER_COMMAND_START=$($triggerStart.ToString('o'));gate_to_trigger_ms=$([math]::Round(($triggerStart-$gatePassTime).TotalMilliseconds,1));trigger_count=1"
    $tr=ReadUntil $serial '__R4_TRIGGER__' 1500;Rec "TRIGGER_RESPONSE_FOUND=$($tr.Found);TRANSITION_ACCEPTED=$($tr.Text -match 'TRANSITION_ACCEPTED');OUTPUT=$($tr.Text.Trim())"
    $serial.Close();$serial.Dispose();$serial=$null
    $transitionEnd=(Get-Date).AddSeconds(35);$sawD001Removal=$false;$snapHistory=New-Object System.Collections.Generic.List[object];$d004Start=$null;$d004End=$null;$acmStart=$null;$acmEnd=$null;$d001Return=$null;$recovered=$null
    while((Get-Date)-lt $transitionEnd){$now=Get-Date;$snap=Get-UsbSnapshot;$snapHistory.Add([pscustomobject]@{time=$now;devices=$snap});$hasD1=@($snap|Where-Object{$_.instance -match 'PID_D001'}).Count -gt 0;$d4=@($snap|Where-Object{$_.instance -match 'PID_D004'});$acm=@($snap|Where-Object{$_.instance -match 'PID_D004' -and $_.class -eq 'Ports'});if(-not $hasD1){$sawD001Removal=$true};if($d4.Count -gt 0){if(-not $d004Start){$d004Start=$now};$d004End=$now};if($acm.Count -gt 0){if(-not $acmStart){$acmStart=$now};$acmEnd=$now};if($hasD1 -and $sawD001Removal){$d001Return=$now;$recovered=FindD001Port|Select-Object -First 1;if($recovered){break}};Start-Sleep -Milliseconds 120}
    Rec "HOST_D001_REMOVAL=$sawD001Removal;D004_PARENT_FIRST=$($d004Start.ToString('o'));D004_PARENT_LAST=$($d004End.ToString('o'));D004_PARENT_DURATION_MS=$(if($d004Start){[math]::Round(($d004End-$d004Start).TotalMilliseconds,1)}else{'NOT_OBSERVED'})"
    Rec "D004_ACM_FIRST=$($acmStart.ToString('o'));D004_ACM_LAST=$($acmEnd.ToString('o'));D004_ACM_DURATION_MS=$(if($acmStart){[math]::Round(($acmEnd-$acmStart).TotalMilliseconds,1)}else{'NOT_OBSERVED'});D001_RETURN=$($d001Return.ToString('o'))"
    if(-not $recovered){Rec 'STOP=D001 recovery COM not observed';exit 58}
    Rec "RECOVERED_COM=$($recovered.Name);INSTANCE=$($recovered.InstanceId)"
    $serial=OpenPort $recovered.Name
    $r=ReadUntil $serial '/ #' 5000;Rec "RECOVERY_PROMPT=$($r.Found)"
    $r=SendCmd $serial 'echo RESCUE_ALIVE' '__R4_REC_ALIVE__';Rec "RECOVERY_RESCUE_ALIVE=$($r.Text -match 'RESCUE_ALIVE')"
    $r=SendCmd $serial 'uname -r' '__R4_REC_KERNEL__';Rec "RECOVERY_KERNEL=$($r.Text.Trim())"
    $r=SendCmd $serial 'echo PC3A_R4_D001_RECOVERY_OK' '__R4_RECOVERY__';Rec "RECOVERY_MARKER=$($r.Text -match 'PC3A_R4_D001_RECOVERY_OK')"
    $r=SendCmd $serial 'cat /run/m1.7c-state-supervisor.state' '__R4_REC_STATE__';Rec "RECOVERY_STATE=$($r.Text.Trim())"
    $r=SendCmd $serial 'cat /run/m1.7c-state-supervisor.log' '__R4_STATE_LOG__'
    $r=SendCmd $serial 'cat /run/m1.7c-transition.log' '__R4_TRANSITION_LOG__';if(-not $r.Found){$r=SendCmd $serial 'cat /run/m1.7c-state-supervisor.log' '__R4_TRANSITION_FALLBACK__'}
    Start-Sleep -Seconds 30
    $r=SendCmd $serial 'echo PC3A_R4_STABILITY_OK' '__R4_STABLE__';Rec "STABILITY_MARKER=$($r.Found -and $r.Text -match 'PC3A_R4_STABILITY_OK')"
    $r=SendCmd $serial 'uname -r' '__R4_STABLE_KERNEL__'
    $final=Get-UsbSnapshot;Rec "FINAL_USB=$($final|ConvertTo-Json -Compress -Depth 5)"
} finally {
    if($serial -and $serial.IsOpen){$serial.Close()};if($serial){$serial.Dispose()}
    if($observerParent -and -not $observerParent.HasExited){New-Item -ItemType File -Force -Path $stopFile|Out-Null;Rec "STOP_REQUEST=$(Get-Date -Format o)";$observerParent.WaitForExit(10000)|Out-Null}
}
$ha=Get-Content (Join-Path $observerDir 'observer-v3.1-health-a.log') -Raw;$hb=Get-Content (Join-Path $observerDir 'observer-v3.1-health-b.log') -Raw;$he=Get-Content (Join-Path $observerDir 'observer-v3.1-health-enricher.log') -Raw
Rec "FAST_A_EXIT=$([regex]::Match($ha,'EXIT_REASON=[^\r\n]+').Value)";Rec "FAST_B_EXIT=$([regex]::Match($hb,'EXIT_REASON=[^\r\n]+').Value)";Rec "ENRICHER_EXIT=$([regex]::Match($he,'EXIT_REASON=[^\r\n]+').Value)"
Rec "SAFETY=fastboot_boot=1;transition_trigger=$triggerCount;flash=0;erase=0;format=0;reboot=0;EDL=0;UFS=0;persistent_device_write=0;driver_changes=0;network_changes=0"
Rec 'LIVE_TEST_END'
