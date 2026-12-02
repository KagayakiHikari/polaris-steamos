$ErrorActionPreference = 'Stop'
$taskRoot = 'C:\polaris-project'
$fastboot = 'C:\local-tools\platform-tools\fastboot.exe'
$candidate = Join-Path $taskRoot 'artifacts\M1.6D-C4\boot-m1.6d-c4-64m-control.img'
$logPath = Join-Path $taskRoot 'logs\m1.6d-c4-64m-boundary.log'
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

Record ('M1.6D-C4; started=' + (Get-Date -Format o))
Record 'offline_verification=PASS; target_ramdisk=67108864; cpio_size=65297920; padding=270; rescue_offset=65298190'
$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
if ($size -ne 79212544 -or $hash -ne '52473999812cb29f164ea9680161805c79ded9c625043d538176e10ec3f29531') {
    throw 'Candidate size/hash mismatch'
}
Record "candidate_size=$size; candidate_sha256=$hash"

$devices = Run-Fastboot -Arguments @('devices') -RedactDevices
$lines = @($devices.Out -split '\r?\n' | Where-Object { $_.Trim() })
if ($devices.ExitCode -ne 0 -or $lines.Count -ne 1 -or $lines[0] -notmatch '^\S+\s+fastboot\s*$') {
    Record 'boot_count=0; flash_count=0; erase_count=0; boot_partition_modified=no; ufs_mount_write=no'
    Record 'READY FOR DEVICE TEST — USER MUST ENTER FASTBOOT'
    exit 0
}
$product = Run-Fastboot -Arguments @('getvar', 'product')
$unlocked = Run-Fastboot -Arguments @('getvar', 'unlocked')
$maximum = Run-Fastboot -Arguments @('getvar', 'max-download-size')
if ($product.ExitCode -ne 0 -or ($product.Out+$product.Err) -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?product:\s*polaris\s*$') {
    throw 'Product gate failed'
}
if ($unlocked.ExitCode -ne 0 -or ($unlocked.Out+$unlocked.Err) -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?unlocked:\s*yes\s*$') {
    throw 'Unlock gate failed'
}
$maxText = $maximum.Out + $maximum.Err
if ($maximum.ExitCode -ne 0 -or $maxText -notmatch '(?mi)^\s*(?:\(bootloader\)\s*)?max-download-size:\s*(0x[0-9a-f]+|[0-9]+)\s*$') {
    throw 'max-download-size gate failed'
}
$maxRaw = $Matches[1]
if ($maxRaw.StartsWith('0x', [StringComparison]::OrdinalIgnoreCase)) {
    $maxBytes = [Convert]::ToInt64($maxRaw.Substring(2), 16)
} else {
    $maxBytes = [Int64]::Parse($maxRaw)
}
if ($size -ge $maxBytes) { throw "Candidate $size is not below max-download-size $maxBytes" }
Record "preflight=PASS; exactly_one_device=yes; product=polaris; unlocked=yes; max_download_size=$maxBytes"
Record 'ACTION=ONE RAM BOOT; PERSISTENT_WRITE_COMMANDS=NONE; boot_attempt_committed=1'

$boot = Run-Fastboot -Arguments @('boot', $candidate)
$observationTimer = [Diagnostics.Stopwatch]::StartNew()
if ($boot.ExitCode -ne 0 -or ($boot.Out+$boot.Err) -notmatch 'Sending[^\r\n]*OKAY' -or
    ($boot.Out+$boot.Err) -notmatch 'Booting[^\r\n]*OKAY') {
    Record 'M1.6D-C4 FAIL AT FASTBOOT/ABL'
    Record 'boot_count=1; flash_count=0; erase_count=0; boot_partition_modified=no; ufs_mount_write=no'
    exit 0
}

$nextProgress = 30
$seenUsb = $false
$foundPort = $null
while ($observationTimer.Elapsed.TotalSeconds -lt 300) {
    $ports = @(Get-CimInstance Win32_SerialPort -ErrorAction SilentlyContinue |
        Where-Object { $_.PNPDeviceID -match 'VID_18D1&PID_D001' })
    $usb = @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -match 'VID_18D1&PID_D001' })
    if ($usb.Count -gt 0 -and -not $seenUsb) {
        $seenUsb = $true
        Record ('USB_SEEN elapsed_s=' + [math]::Round($observationTimer.Elapsed.TotalSeconds, 3))
        Record (($usb | Select-Object Status,Class,FriendlyName | Format-Table -AutoSize | Out-String).Trim())
    }
    if ($ports.Count -eq 1) { $foundPort = $ports[0]; break }
    if ($ports.Count -gt 1) { throw 'Multiple matching ACM ports; refusing ambiguous connection' }
    if ($observationTimer.Elapsed.TotalSeconds -ge $nextProgress) {
        Record ('observation_elapsed_s=' + [math]::Round($observationTimer.Elapsed.TotalSeconds, 3) +
            '; ACM=absent; target_usb_seen=' + $seenUsb)
        $nextProgress += 30
    }
    $remaining = 300000 - $observationTimer.ElapsedMilliseconds
    if ($remaining -gt 0) { Start-Sleep -Milliseconds ([int][math]::Min(2000, $remaining)) }
}
$observationTimer.Stop()
Record ('observation_duration_s=' + [math]::Round($observationTimer.Elapsed.TotalSeconds, 3))

$rescueVerified = $false
if ($foundPort) {
    Record ('ACM_PORT=' + $foundPort.DeviceID + '; name=' + $foundPort.Name)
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
        Start-Sleep -Milliseconds 200
        $wake = $serial.ReadExisting()
        Record ('serial_wake=' + $wake.TrimEnd())
        $commands = @(
            'uname -a',
            'cat /proc/cmdline',
            'cat /run/usb-debug.log',
            'ls -l /largecontrol.bin',
            'cat /proc/meminfo'
        )
        $allMarkers = $true
        $captures = @{}
        for ($i=0; $i -lt $commands.Count; $i++) {
            $marker = "__M1C4_END_$i`__"
            $serial.Write($commands[$i] + "; echo $marker`n")
            $capture = Read-SerialUntil -Port $serial -Marker $marker -TimeoutMs 15000
            $shown = $capture.Text -replace 'androidboot\.serialno=\S+', 'androidboot.serialno=[serial-redacted]'
            Record ('serial_command=' + $commands[$i])
            Record ('serial_output=' + $shown.TrimEnd())
            Record ('serial_marker_found=' + $capture.Found + '; duration_ms=' + $capture.DurationMs)
            $captures[$commands[$i]] = $capture.Text
            if (-not $capture.Found) { $allMarkers = $false; break }
        }
        $rescueVerified = $allMarkers -and
            $captures['uname -a'] -match '7\.1\.0-rc1-sdm845-g85f1df2a4ec7' -and
            $captures['cat /proc/cmdline'] -match 'rdinit=/init' -and
            $captures['cat /run/usb-debug.log'] -match 'ttyGS0 ready' -and
            $captures['ls -l /largecontrol.bin'] -match '(?m)\s65297408\s' -and
            $captures['cat /proc/meminfo'] -match '(?m)^MemTotal:'
    } finally {
        if ($serial.IsOpen) { $serial.Close() }
        $serial.Dispose()
    }
}

if ($rescueVerified) {
    Record 'M1.6D-C4 PASS — 64 MiB RAMDISK WORKS'
} elseif ($foundPort -or $seenUsb) {
    Record 'TARGET USB/COM OBSERVED; RESCUE IDENTITY UNVERIFIED'
} else {
    Record '未观察到目标 USB/COM；Linux 执行位置未确认'
    Record 'M1.6D-C4 FAIL — 64 MiB RAMDISK USB/RESCUE NOT OBSERVED'
}
Record 'boot_count=1; flash_count=0; erase_count=0; boot_partition_modified=no; ufs_mount_write=no'
Record ('finished=' + (Get-Date -Format o))
