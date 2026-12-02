$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.IO.Ports
$dir='C:\polaris-project\artifacts\M1.7C-NETWORK-N5B'
$run=Join-Path $dir ('handoff-'+(Get-Date -Format yyyyMMdd-HHmmss))
[void](New-Item -ItemType Directory -Path $run)
$log=Join-Path $run 'capture.jsonl'
$nonce=[guid]::NewGuid().ToString('N')
$port=[System.IO.Ports.SerialPort]::new('COM16',115200,[System.IO.Ports.Parity]::None,8,[System.IO.Ports.StopBits]::One)
$port.DtrEnable=$false;$port.RtsEnable=$false;$port.WriteTimeout=1000
function Record($v) {$v|ConvertTo-Json -Depth 5 -Compress|Add-Content -LiteralPath $log -Encoding utf8}
function Receive-Expected($step,$patterns,$timeoutSec) {
    $watch=[Diagnostics.Stopwatch]::StartNew();$capture=[Text.StringBuilder]::new();$ok=$false
    while($watch.Elapsed.TotalSeconds -lt $timeoutSec) {
        $s=$port.ReadExisting()
        if($s) {
            [void]$capture.Append($s)
            if($capture.Length -gt 24576) {throw 'CAPTURE_LIMIT_NO_MORE_TX'}
            $plain=[regex]::Replace($capture.ToString(),([char]27+'\[[0-?]*[ -/]*[@-~]'),'')
            $ok=$true
            foreach($pat in $patterns) {if($plain -notmatch $pat){$ok=$false}}
            if($ok -and $step -eq 'EXEC') {
                $start=[regex]::Match($plain,('(?m)^N5B_EXEC_BEGIN_'+$nonce+'\r?$'))
                if(-not $start.Success){$ok=$false} else {
                    $fresh=$plain.Substring($start.Index+$start.Length)
                    $p1=$fresh.IndexOf('N5B_PID1_SYSTEMD')
                    $bd=$fresh.IndexOf('N5B_BLOCK_DELTA_ZERO')
                    $sh=$fresh.IndexOf('N5B_SHELL_READY')
                    if($p1 -lt 0 -or $bd -le $p1 -or $sh -le $bd){$ok=$false}
                }
            }
            if($ok){break}
        }
        Start-Sleep -Milliseconds 20
    }
    Record @{event='rx';step=$step;time=(Get-Date -Format o);elapsed_ms=$watch.ElapsedMilliseconds;valid=$ok;captured=$capture.ToString()}
    Write-Output $plain
    if(-not $ok){throw ('EXPECTED_OUTPUT_MISSING_'+$step+'_NO_MORE_TX')}
}
function Probe($step,$body,$patterns) {
    $marker='__N5B_'+$nonce+'_'+$step+'_RC_'
    $tx=$body+'; _n5b_rc=$?; printf ''\n'+$marker+'%s__\n'' "$_n5b_rc"' + "`r`n"
    Record @{event='tx';step=$step;body=$body;time=(Get-Date -Format o)}
    $port.Write($tx)
    Receive-Expected $step (@($patterns)+@('(?m)^'+$marker+'0__\r?$')) 8
}
try {
    $port.Open()
    Record @{event='open';time=(Get-Date -Format o);nonce=$nonce}
    Probe 'PRE' '( set -e; test "$(readlink /proc/1/exe)" = /usr/bin/bash; test ! -e /etc/initrd-release; test "$(readlink /run/systemd/system/default.target)" = /run/systemd/system/n5b-minimal.target; /usr/bin/bash /run/n5b/block-check.sh; ps -p 1 -o pid,sid,tpgid,tty; printf ''N5B_EXEC_GATE_OK\n'' )' @('N5B_BLOCK_DELTA_ZERO','N5B_EXEC_GATE_OK','(?m)^\s+1\s+0\s+-1\s+\?')
    $begin='N5B_EXEC_BEGIN_'+$nonce
    $tx='export HOME=/run/n5b SYSTEMD_COLORS=0 SYSTEMD_PAGER=cat; unset SYSTEMD_UNIT_PATH SYSTEMD_GENERATOR_PATH SYSTEMD_ENVIRONMENT_GENERATOR_PATH; printf ''\n'+$begin+'\n''; exec /usr/lib/systemd/systemd --system --log-color=no --show-status=no --log-target=console' + "`r`n"
    Record @{event='tx';step='EXEC';body=$tx;time=(Get-Date -Format o)}
    $port.Write($tx)
    Receive-Expected 'EXEC' @(('(?m)^'+$begin+'\r?$'),'(?m)^N5B_PID1_SYSTEMD\r?$','(?m)^N5B_BLOCK_DELTA_ZERO\r?$','(?m)^N5B_SHELL_READY\r?$') 20
    Probe 'POST1' '( set -e; readlink /proc/1/exe; ps -p 1 -o pid,comm; /usr/bin/timeout 5s /usr/bin/systemctl --no-pager show n5b-minimal.target n5b-tty.service -p Id -p LoadState -p ActiveState -p SubState -p MainPID; printf ''N5B_POST1_OK\n'' )' @('/usr/lib/systemd/systemd','Id=n5b-minimal.target','Id=n5b-tty.service','ActiveState=active','SubState=running','N5B_POST1_OK')
    Probe 'POST2' '( set -e; /usr/bin/timeout 5s /usr/bin/systemctl --no-pager --no-legend list-units --state=running; cat /sys/fs/cgroup/cgroup.controllers; /usr/bin/bash /run/n5b/block-check.sh; printf ''N5B_POST2_OK\n'' )' @('n5b-tty.service','N5B_BLOCK_DELTA_ZERO','N5B_POST2_OK')
    Probe 'POST3' '( set -e; awk ''$2=="/" || $2=="/run" || $2=="/sys/fs/cgroup" {print}'' /proc/mounts; ip -brief -4 addr show dev usb0; printf ''N5B_FINAL_HEALTH_OK\n'' )' @(' / nfs4 ro,','tmpfs /run tmpfs rw,',' /sys/fs/cgroup cgroup2 ','192\.168\.7\.2/24','N5B_FINAL_HEALTH_OK')
    Record @{event='complete';time=(Get-Date -Format o)}
    Write-Output 'N5B_SYSTEMD_HANDOFF_PASS'
} catch {
    Record @{event='stop';reason=$_.Exception.Message;time=(Get-Date -Format o)}
    Write-Output ('STOP: '+$_.Exception.Message)
    exit 1
} finally {
    if($port.IsOpen){$port.Close()};$port.Dispose()
    Write-Output ('EVIDENCE_DIR='+$run)
}
