param([string]$ArtifactDir = 'C:\polaris-project\artifacts\M1.7C-NETWORK-N5A-CONTINUE', [ValidateSet('00C','16','18R')][string]$StartStep='00C')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Ports
$planPath = Join-Path $ArtifactDir 'plan.json'
$expectedHash = '23F68CD8E25FBF3DE61BB93FFF24E092B7D5D8DFFE3628D94BC6E2C68393E1BF'
if((Get-FileHash -LiteralPath $planPath -Algorithm SHA256).Hash -ne $expectedHash) {throw 'UNREVIEWED_PLAN_NO_DEVICE_ACCESS'}
$plan = Get-Content -LiteralPath $planPath -Raw | ConvertFrom-Json
if($StartStep -eq '16') {$plan = @($plan | Select-Object -Skip 5)}
if($StartStep -eq '18R') {$plan = @($plan[5]) + @($plan | Select-Object -Skip 7)}
$nonce = [guid]::NewGuid().ToString('N')
$run = Join-Path $ArtifactDir ('run-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
[void](New-Item -ItemType Directory -Path $run)
$log = Join-Path $run 'capture.jsonl'
function Record($item) {
    $item | ConvertTo-Json -Depth 6 -Compress | Add-Content -LiteralPath $log -Encoding utf8
}
$port = [System.IO.Ports.SerialPort]::new('COM16',115200,[System.IO.Ports.Parity]::None,8,[System.IO.Ports.StopBits]::One)
$port.DtrEnable = $false
$port.RtsEnable = $false
$port.ReadTimeout = 100
$port.WriteTimeout = 1000
try {
    $port.Open()
    Record @{event='open';time=(Get-Date -Format o);port='COM16';dtr=$false;rts=$false;nonce=$nonce;plan_sha256=$expectedHash}
    foreach($s in $plan) {
        if ($s.step -notmatch '^\d{2}[A-Z]?$' -or $s.timeout -gt 8 -or $s.timeout -lt 1) {throw 'INVALID_PLAN'}
        $wrapper = '; _n5a_rc=$?; printf ''\n__N5A_' + $nonce + '_STEP_' + $s.step + '_DONE_RC_%s__\n'' "$_n5a_rc"' + "`r`n"
        $command = $s.body + $wrapper
        Record @{event='tx';step=$s.step;time=(Get-Date -Format o);body=$s.body;timeout_s=$s.timeout}
        $port.Write($command)
        $timer = [Diagnostics.Stopwatch]::StartNew()
        $capture = [Text.StringBuilder]::new()
        $match = $null
        while($timer.Elapsed.TotalSeconds -lt $s.timeout) {
            $chunk = $port.ReadExisting()
            if($chunk) {
                [void]$capture.Append($chunk)
                if($capture.Length -gt 12288) {throw 'CAPTURE_LIMIT_STOP_NO_MORE_TX'}
                $match = [regex]::Match($capture.ToString(),('(?m)^__N5A_'+$nonce+'_STEP_(\d{2}[A-Z]?)_DONE_RC_(\d+)__\r?$'))
                if($match.Success) {break}
            }
            Start-Sleep -Milliseconds 20
        }
        $result = $capture.ToString()
        $plain = [regex]::Replace($result,([char]27 + '\[[0-?]*[ -/]*[@-~]'),'')
        $valid = ($null -ne $match -and $match.Success -and $match.Groups[1].Value -eq $s.step -and $match.Groups[2].Value -eq '0')
        foreach($pattern in $s.required) { if($plain -notmatch $pattern) {$valid=$false} }
        # Input echo contains only the reviewed command, never the raw cmdline.
        if($s.step -eq '14R' -and $result -match '(?i)(serialno|imei|meid|macaddr|token|secret)=') {$valid=$false}
        Record @{event='rx';step=$s.step;time=(Get-Date -Format o);elapsed_ms=$timer.ElapsedMilliseconds;valid=$valid;captured=$result}
        Write-Output ($plain)
        if(-not $valid) {throw ('FAIL_STOP_STEP_'+$s.step+'_NO_MORE_TX')}
        Write-Output ('PASS_STEP_'+$s.step)
    }
    Record @{event='complete';time=(Get-Date -Format o)}
    Write-Output 'N5A_CONTINUATION_PASS'
} catch {
    Record @{event='stop';time=(Get-Date -Format o);reason=$_.Exception.Message}
    Write-Output ('STOP: '+$_.Exception.Message)
    exit 1
} finally {
    if($port.IsOpen) {$port.Close()}
    $port.Dispose()
    Write-Output ('EVIDENCE_DIR='+$run)
}
