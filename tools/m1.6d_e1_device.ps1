$ErrorActionPreference = 'Stop'
$taskRoot = 'C:\polaris-project'
$fastboot = 'C:\local-tools\platform-tools\fastboot.exe'
$candidate = Join-Path $taskRoot 'artifacts\m1.3b\boot-m1.3b-firstboot.img'
$logPath = Join-Path $taskRoot 'logs\m1.6d-e1-positive-control.log'
$utf8 = [Text.UTF8Encoding]::new($false)
$lock = [IO.File]::Open($logPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
$lock.Dispose()

function Record([string]$Message) {
    [IO.File]::AppendAllText($logPath, $Message + [Environment]::NewLine, $utf8)
    Write-Host $Message
}

function Run-Fastboot([string[]]$Arguments, [switch]$RedactDevices) {
    $psi = [Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $fastboot
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    foreach ($arg in $Arguments) { [void]$psi.ArgumentList.Add($arg) }
    $process = [Diagnostics.Process]::new()
    $process.StartInfo = $psi
    $timer = [Diagnostics.Stopwatch]::StartNew()
    [void]$process.Start()
    $stdout = $process.StandardOutput.ReadToEndAsync()
    $stderr = $process.StandardError.ReadToEndAsync()
    $process.WaitForExit()
    $timer.Stop()
    $result = [pscustomobject]@{
        Out=$stdout.Result; Err=$stderr.Result; ExitCode=$process.ExitCode; DurationMs=$timer.ElapsedMilliseconds
    }
    $shownOut = $result.Out
    if ($RedactDevices) { $shownOut = $shownOut -replace '(?m)^\S+(?=\s+fastboot)', '[serial-redacted]' }
    Record ('command=fastboot ' + ($Arguments -join ' '))
    Record ('stdout=' + $shownOut.TrimEnd())
    Record ('stderr=' + $result.Err.TrimEnd())
    Record ('exit_code=' + $result.ExitCode + '; duration_ms=' + $result.DurationMs)
    $process.Dispose()
    return $result
}

function Read-SerialUntil([IO.Ports.SerialPort]$Port, [string]$Marker, [int]$TimeoutMs) {
    $text = [Text.StringBuilder]::new()
    $timer = [Diagnostics.Stopwatch]::StartNew()
    while ($timer.ElapsedMilliseconds -lt $TimeoutMs) {
        $chunk = $Port.ReadExisting()
        if ($chunk) {
            [void]$text.Append($chunk)
            if ($text.ToString().Contains($Marker)) { break }
        }
        Start-Sleep -Milliseconds 50
    }
    $timer.Stop()
    return [pscustomobject]@{ Text=$text.ToString(); Found=$text.ToString().Contains($Marker); DurationMs=$timer.ElapsedMilliseconds }
}

function Record-CurrentObserverBaseline {
    $ports = @(Get-CimInstance Win32_SerialPort -ErrorAction SilentlyContinue)
    $usb = @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -match 'VID_18D1&PID_D001|VID_18D1&PID_D00D' })
    $targetUsb = @($usb | Where-Object { $_.InstanceId -match 'VID_18D1&PID_D001' })
    Record '--- baseline Win32_SerialPort ---'
    Record (($ports | Select-Object DeviceID,Name,PNPDeviceID,Status | Format-Table -AutoSize | Out-String).Trim())
    Record '--- baseline relevant PnP ---'
    Record (($usb | Select-Object Status,Class,FriendlyName,InstanceId | Format-Table -AutoSize | Out-String).Trim())
    return [pscustomobject]@{ Ports=$ports; Usb=$usb; TargetUsb=$targetUsb }
}

Record ('M1.6D-E1; started=' + (Get-Date -Format o))
$expectedSize = 13918208
$expectedHash = '361d00a566795b6b39527243be31c9669ea68dd4c7425e41e147bba390a363a3'
$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
Record "artifact_size=$size; artifact_sha256=$hash"
if ($size -ne $expectedSize -or $hash -ne $expectedHash) {
    Record 'M1.3B BASELINE ARTIFACT CHANGED'
    exit 0
}
Record 'artifact_integrity=PASS'

$baseline = Record-CurrentObserverBaseline
if (@($baseline.TargetUsb).Count -gt 0) {
    Record 'STALE_TARGET_VID_18D1_PID_D001_OR_FASTBOOT_PRESENT_AT_BASELINE'
    Record 'STOP_BEFORE_BOOT; OBSERVER_BASELINE_NOT_CLEAN'
    exit 0
}
Record 'baseline_target_usb_absent=yes'

$devices = Run-Fastboot -Arguments @('devices') -RedactDevices
$lines = @($devices.Out -split '\r?\n' | Where-Object { $_.Trim() })
if ($devices.ExitCode -ne 0 -or $lines.Count -ne 1 -or $lines[0] -notmatch '^\S+\s+fastboot\s*$') {
    Record 'boot_count=0; flash_count=0; erase_count=0; format_count=0; ufs_mount=0; ufs_write=0'
    Record 'READY FOR POSITIVE-CONTROL DEVICE TEST'
    Record 'USER MUST ENTER FASTBOOT'
    exit 0
}
$product = Run-Fastboot -Arguments @('getvar', 'product')
$unlocked = Run-Fastboot -Arguments @('getvar', 'unlocked')
$secure = Run-Fastboot -Arguments @('getvar', 'secure')
$maximum = Run-Fastboot -Arguments @('getvar', 'max-download-size')
$preflightText = $product.Out+$product.Err+$unlocked.Out+$unlocked.Err+$maximum.Out+$maximum.Err
if ($product.ExitCode -ne 0 -or $preflightText -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?product:\s*polaris\s*$') { throw 'Product gate failed' }
if ($unlocked.ExitCode -ne 0 -or $preflightText -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?unlocked:\s*yes\s*$') { throw 'Unlock gate failed' }
if ($maximum.ExitCode -ne 0 -or ($maximum.Out+$maximum.Err) -notmatch '(?mi)^\s*(?:\(bootloader\)\s*)?max-download-size:\s*(0x[0-9a-f]+|[0-9]+)\s*$') { throw 'max-download-size gate failed' }
$maxRaw = $Matches[1]
if ($maxRaw.StartsWith('0x', [StringComparison]::OrdinalIgnoreCase)) { $maxBytes = [Convert]::ToInt64($maxRaw.Substring(2), 16) }
else { $maxBytes = [Int64]::Parse($maxRaw) }
if ($size -ge $maxBytes) { throw "Candidate $size is not below max-download-size $maxBytes" }
Record "preflight=PASS; exactly_one_device=yes; product=polaris; unlocked=yes; max_download_size=$maxBytes"

$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
Record "final_artifact_size=$size; final_artifact_sha256=$hash"
if ($size -ne $expectedSize -or $hash -ne $expectedHash) { throw 'Final artifact changed before boot' }

Record 'ACTION=ONE M1.3B POSITIVE CONTROL RAM BOOT; PERSISTENT_WRITE_COMMANDS=NONE'
$boot = Run-Fastboot -Arguments @('boot', $candidate)
if ($boot.ExitCode -ne 0 -or ($boot.Out+$boot.Err) -notmatch 'Sending[^\r\n]*OKAY' -or ($boot.Out+$boot.Err) -notmatch 'Booting[^\r\n]*OKAY') {
    Record 'M1.6D-E1 FAIL — PROVEN BASELINE NOW REJECTED BY ABL'
    Record 'boot_count=1; flash_count=0; erase_count=0; format_count=0; ufs_mount=0; ufs_write=0'
    exit 0
}

$observationTimer = [Diagnostics.Stopwatch]::StartNew()
$firstAppearance = $null
$foundPort = $null
$seenUsb = $false
$nextProgress = 30
while ($observationTimer.Elapsed.TotalSeconds -lt 300) {
    $ports = @(Get-CimInstance Win32_SerialPort -ErrorAction SilentlyContinue |
        Where-Object { $_.PNPDeviceID -match 'VID_18D1&PID_D001' })
    $usb = @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -match 'VID_18D1&PID_D001' })
    if ($usb.Count -gt 0 -and -not $seenUsb) {
        $seenUsb = $true
        $firstAppearance = [math]::Round($observationTimer.Elapsed.TotalSeconds, 3)
        Record "USB_SEEN elapsed_s=$firstAppearance"
        Record (($usb | Select-Object Status,Class,FriendlyName,InstanceId | Format-Table -AutoSize | Out-String).Trim())
    }
    if ($ports.Count -eq 1) { $foundPort = $ports[0]; break }
    if ($ports.Count -gt 1) { throw 'Multiple matching ACM ports; refusing ambiguous connection' }
    if ($observationTimer.Elapsed.TotalSeconds -ge $nextProgress) {
        Record ('observation_elapsed_s=' + [math]::Round($observationTimer.Elapsed.TotalSeconds, 3) + '; ACM=absent; target_usb_seen=' + $seenUsb)
        $nextProgress += 30
    }
    $remaining = 300000 - $observationTimer.ElapsedMilliseconds
    if ($remaining -gt 0) { Start-Sleep -Milliseconds ([int][math]::Min(2000, $remaining)) }
}
$observationTimer.Stop()
Record ('observation_duration_s=' + [math]::Round($observationTimer.Elapsed.TotalSeconds, 3))

$rescuePass = $false
if ($foundPort) {
    Record ('ACM_PORT=' + $foundPort.DeviceID + '; name=' + $foundPort.Name + '; first_appearance_s=' + $firstAppearance)
    $serial = [IO.Ports.SerialPort]::new($foundPort.DeviceID, 115200, [IO.Ports.Parity]::None, 8, [IO.Ports.StopBits]::One)
    $serial.Handshake = [IO.Ports.Handshake]::None
    $serial.DtrEnable = $true
    $serial.RtsEnable = $true
    $serial.Encoding = [Text.Encoding]::ASCII
    try {
        $serial.Open()
        Start-Sleep -Milliseconds 300
        $initial = $serial.ReadExisting()
        Record ('serial_initial=' + $initial.TrimEnd())
        $serial.Write("`n")
        $wake = Read-SerialUntil -Port $serial -Marker '/ #' -TimeoutMs 5000
        Record ('serial_wake=' + $wake.Text.TrimEnd())
        $commands = @('uname -a', 'cat /proc/cmdline', 'cat /run/usb-debug.log')
        $captures = @{}
        $allMarkers = $true
        for ($i=0; $i -lt $commands.Count; $i++) {
            $marker = "__M1E1_END_$i`__"
            $serial.Write($commands[$i] + "; echo $marker`n")
            $capture = Read-SerialUntil -Port $serial -Marker $marker -TimeoutMs 15000
            $shown = $capture.Text -replace 'androidboot\.serialno=\S+', 'androidboot.serialno=[serial-redacted]'
            Record ('serial_command=' + $commands[$i])
            Record ('serial_output=' + $shown.TrimEnd())
            Record ('serial_marker_found=' + $capture.Found + '; duration_ms=' + $capture.DurationMs)
            $captures[$commands[$i]] = $capture.Text
            if (-not $capture.Found) { $allMarkers = $false; break }
        }
        $rescuePass = $wake.Found -and $allMarkers -and
            $captures['uname -a'] -match '7\.1\.0-rc1-sdm845-g85f1df2a4ec7' -and
            $captures['cat /proc/cmdline'] -match 'rdinit=/init'
        if ($captures.ContainsKey('cat /run/usb-debug.log') -and $captures['cat /run/usb-debug.log'] -notmatch 'ttyGS0 ready') {
            Record 'usb_debug_log_present_but_ttyGS0_marker_not_found'
        }
    } finally {
        if ($serial.IsOpen) { $serial.Close() }
        $serial.Dispose()
    }
}
if ($rescuePass) {
    Record 'M1.6D-E1 PASS — M1.3B POSITIVE CONTROL REPRODUCED'
} elseif ($foundPort -or $seenUsb) {
    Record 'TARGET USB/COM OBSERVED; RESCUE SHELL OR KERNEL IDENTITY UNVERIFIED'
} else {
    Record 'M1.6D-E1 FAIL — PROVEN BASELINE NO LONGER PRODUCES OBSERVED USB/RESCUE'
}
Record 'boot_count=1; flash_count=0; erase_count=0; format_count=0; ufs_mount=0; ufs_write=0; boot_partition_modified=no'
Record ('finished=' + (Get-Date -Format o))
