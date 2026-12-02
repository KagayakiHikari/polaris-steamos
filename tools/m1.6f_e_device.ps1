$ErrorActionPreference = 'Stop'
$root = 'C:\polaris-project'
$fastboot = 'C:\local-tools\platform-tools\fastboot.exe'
$candidate = Join-Path $root 'artifacts\M1.6F-E\boot-m1.6f-e-minimal-arch-dependency-control.img'
$log = Join-Path $root 'logs\m1.6f-e-minimal-arch-dependency-control.log'
$utf8 = [Text.UTF8Encoding]::new($false)
$lock = [IO.File]::Open($log, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
$lock.Dispose()

function Record([string]$Message) {
    [IO.File]::AppendAllText($log, $Message + [Environment]::NewLine, $utf8)
    Write-Host $Message
}

function Run-Fastboot([string[]]$Arguments, [switch]$RedactDevices) {
    $psi = [Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $fastboot
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.Arguments = (($Arguments | ForEach-Object { '"' + $_ + '"' }) -join ' ')
    $p = [Diagnostics.Process]::new()
    $p.StartInfo = $psi
    $timer = [Diagnostics.Stopwatch]::StartNew()
    [void]$p.Start()
    $so = $p.StandardOutput.ReadToEndAsync()
    $se = $p.StandardError.ReadToEndAsync()
    $p.WaitForExit()
    $timer.Stop()
    $shown = $so.Result
    if ($RedactDevices) { $shown = $shown -replace '(?m)^\S+(?=\s+fastboot)', '[serial-redacted]' }
    Record ('command=fastboot ' + ($Arguments -join ' '))
    Record ('stdout=' + $shown.TrimEnd())
    Record ('stderr=' + $se.Result.TrimEnd())
    Record ('exit_code=' + $p.ExitCode + '; duration_ms=' + $timer.ElapsedMilliseconds)
    $result = [pscustomobject]@{ Out=$so.Result; Err=$se.Result; ExitCode=$p.ExitCode; DurationMs=$timer.ElapsedMilliseconds }
    $p.Dispose()
    return $result
}

function Read-Until([IO.Ports.SerialPort]$Port, [string]$Marker, [int]$TimeoutMs) {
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
    [pscustomobject]@{ Text=$text.ToString(); Found=$text.ToString().Contains($Marker); DurationMs=$timer.ElapsedMilliseconds }
}

function Current-TargetPorts {
    @(Get-CimInstance Win32_SerialPort -ErrorAction SilentlyContinue |
        Where-Object { $_.PNPDeviceID -match 'VID_18D1&PID_D001' })
}

function Current-TargetUsb {
    @(Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue |
        Where-Object { $_.InstanceId -match 'VID_18D1&PID_D001' })
}

Record ('M1.6F-E started=' + (Get-Date -Format o))
Record 'mode=single-variable /proc + /sys only; RAM-BOOT ONLY'
$expectedSize = 13914112
$expectedHash = '45b002afb01ab7d7482d11439b38e1eb8989beb84dec9882ba2c0b35f7e356d5'
$fastbootHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $fastboot).Hash.ToLower()
Record "fastboot_version=$((& $fastboot --version | Select-Object -First 1)); fastboot_sha256=$fastbootHash"
$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
Record "candidate_size=$size; candidate_sha256=$hash"
if ($size -ne $expectedSize -or $hash -ne $expectedHash) { Record 'STOP: candidate identity mismatch'; exit 0 }

$baselineUsb = Current-TargetUsb
Record ('baseline_target_usb_count=' + $baselineUsb.Count)
if ($baselineUsb.Count -ne 0) { Record 'STOP: target USB baseline not clean'; exit 0 }

$devices = Run-Fastboot @('devices') -RedactDevices
$deviceLines = @($devices.Out -split '\r?\n' | Where-Object { $_.Trim() })
if ($devices.ExitCode -ne 0 -or $deviceLines.Count -ne 1 -or $deviceLines[0] -notmatch '^\S+\s+fastboot\s*$') {
    Record 'READY FOR M1.6F-E DEVICE TEST — USER MUST ENTER FASTBOOT'
    Record 'boot_count=0; flash=0; erase=0; format=0; reboot=0; EDL=0; UFS_mount=0; UFS_write=0'
    exit 0
}

$product = Run-Fastboot @('getvar','product')
$unlocked = Run-Fastboot @('getvar','unlocked')
$secure = Run-Fastboot @('getvar','secure')
$maximum = Run-Fastboot @('getvar','max-download-size')
$all = $product.Out + $product.Err + $unlocked.Out + $unlocked.Err + $secure.Out + $secure.Err + $maximum.Out + $maximum.Err
if ($all -notmatch '(?m)^\s*product:\s*polaris\s*$' -or
    $all -notmatch '(?m)^\s*unlocked:\s*yes\s*$' -or
    $all -notmatch '(?m)^\s*secure:\s*yes\s*$') {
    Record 'STOP: device identity/security gate failed'; exit 0
}
if ($all -notmatch '(?mi)^\s*max-download-size:\s*(0x[0-9a-f]+|[0-9]+)\s*$') {
    Record 'STOP: max-download-size unavailable'; exit 0
}
$maxRaw = $Matches[1]
$maxBytes = if ($maxRaw.StartsWith('0x', [StringComparison]::OrdinalIgnoreCase)) {
    [Convert]::ToInt64($maxRaw.Substring(2), 16)
} else { [Int64]::Parse($maxRaw) }
if ($size -ge $maxBytes) { Record "STOP: candidate_size=$size is not below max_download_size=$maxBytes"; exit 0 }
Record "preflight=PASS; exactly_one_device=yes; product=polaris; unlocked=yes; secure=yes; max_download_size=$maxBytes"

$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
Record "final_candidate_size=$size; final_candidate_sha256=$hash"
if ($size -ne $expectedSize -or $hash -ne $expectedHash) { Record 'STOP: final identity mismatch'; exit 0 }

Record 'ACTION=ONE RAM-ONLY FASTBOOT BOOT; persistent_writes=none'
$boot = Run-Fastboot @('boot', $candidate)
if ($boot.ExitCode -ne 0 -or ($boot.Out + $boot.Err) -notmatch 'Sending[^\r\n]*OKAY' -or ($boot.Out + $boot.Err) -notmatch 'Booting[^\r\n]*OKAY') {
    Record 'M1.6F-E INCONCLUSIVE — ABL REJECTED MINIMAL DEPENDENCY CONTROL'
    Record 'boot_count=1; flash=0; erase=0; format=0; reboot=0; EDL=0; UFS_mount=0; UFS_write=0'
    exit 0
}

$timer = [Diagnostics.Stopwatch]::StartNew()
$firstUsb = $null
$port = $null
$seenUsb = $false
while ($timer.Elapsed.TotalSeconds -lt 300) {
    $usb = Current-TargetUsb
    $ports = Current-TargetPorts
    if ($usb.Count -gt 0 -and -not $seenUsb) {
        $seenUsb = $true
        $firstUsb = [math]::Round($timer.Elapsed.TotalSeconds, 3)
        Record "target_usb_seen_elapsed_s=$firstUsb"
        Record (($usb | Select-Object Status,Class,FriendlyName,InstanceId | Format-Table -AutoSize | Out-String).Trim())
    }
    if ($ports.Count -eq 1) { $port = $ports[0]; break }
    if ($ports.Count -gt 1) { Record 'STOP: multiple target COM ports'; break }
    $remaining = 300000 - $timer.ElapsedMilliseconds
    if ($remaining -gt 0) { Start-Sleep -Milliseconds ([int][math]::Min(2000, $remaining)) }
}
$timer.Stop()
Record ('observation_duration_s=' + [math]::Round($timer.Elapsed.TotalSeconds, 3))

$rescuePass = $false
if ($port) {
    Record ('ACM_PORT=' + $port.DeviceID + '; name=' + $port.Name + '; first_usb_s=' + $firstUsb)
    $serial = [IO.Ports.SerialPort]::new($port.DeviceID, 115200, [IO.Ports.Parity]::None, 8, [IO.Ports.StopBits]::One)
    $serial.Handshake = [IO.Ports.Handshake]::None
    $serial.DtrEnable = $true
    $serial.RtsEnable = $true
    $serial.Encoding = [Text.Encoding]::ASCII
    try {
        $serial.Open()
        Start-Sleep -Milliseconds 300
        [void]$serial.ReadExisting()
        $serial.Write("`n")
        $wake = Read-Until $serial '/ #' 5000
        Record ('shell_wake_found=' + $wake.Found)
        $commands = @(
            'uname -a', 'cat /proc/cmdline', 'cat /run/usb-debug.log',
            'ls -ld /proc', 'ls -ld /sys', 'ls -l /largecontrol.bin',
            'ls -l /init', 'ls -l /mix2s/busybox'
        )
        $allFound = $wake.Found
        $largeOk = $false
        foreach ($index in 0..($commands.Count - 1)) {
            $marker = "__M1E_END_$index__"
            $serial.Write($commands[$index] + "; echo $marker`n")
            $capture = Read-Until $serial $marker 15000
            $shown = $capture.Text -replace 'androidboot\.serialno=\S+', 'androidboot.serialno=[serial-redacted]'
            Record ('serial_command=' + $commands[$index])
            Record ('serial_output=' + $shown.TrimEnd())
            Record ('serial_marker_found=' + $capture.Found)
            $allFound = $allFound -and $capture.Found
            if ($commands[$index] -eq 'uname -a' -and $capture.Text -match '7\.1\.0-rc1-sdm845-g85f1df2a4ec7') { $kernelOk = $true }
            if ($commands[$index] -eq 'ls -l /largecontrol.bin' -and $capture.Text -match '\s4096\s') { $largeOk = $true }
        }
        $rescuePass = $allFound -and $kernelOk -and $largeOk
    } finally {
        if ($serial.IsOpen) { $serial.Close() }
        $serial.Dispose()
    }
}

if ($rescuePass) {
    Record 'M1.6F-E PASS — MINIMAL ARCH DEPENDENCY CONTROL REACHES RESCUE'
} elseif ($port -or $seenUsb) {
    Record 'TARGET USB/COM OBSERVED; rescue identity or shell criteria not fully verified'
} else {
    Record "M1.6F-E FAIL $([char]0x2014) MINIMAL ARCH DEPENDENCY CONTROL ACCEPTED, NO USB/RESCUE OBSERVED"
}
Record 'boot_count=1; flash=0; erase=0; format=0; reboot=0; EDL=0; UFS_mount=0; UFS_write=0; persistent_device_write=0; boot_partition_modified=no'
Record ('finished=' + (Get-Date -Format o))
