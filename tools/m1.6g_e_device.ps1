$ErrorActionPreference = 'Stop'
$taskRoot = 'C:\polaris-project'
$fastboot = 'C:\local-tools\platform-tools\fastboot.exe'
$candidate = Join-Path $taskRoot 'artifacts\M1.6G-E\boot-m1.6g-e-full-arch-proven-rescue.img'
$logPath = Join-Path $taskRoot 'logs\m1.6g-e-full-arch-proven-rescue-crossover.log'
$utf8 = [Text.UTF8Encoding]::new($false)
$lock = [IO.File]::Open($logPath, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::Write)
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
    $stdoutTask = $process.StandardOutput.ReadToEndAsync()
    $stderrTask = $process.StandardError.ReadToEndAsync()
    $process.WaitForExit()
    $timer.Stop()
    $shownOut = $stdoutTask.Result
    if ($RedactDevices) { $shownOut = $shownOut -replace '(?m)^\S+(?=\s+fastboot)', '[serial-redacted]' }
    Record ('command=fastboot ' + ($Arguments -join ' '))
    Record ('stdout=' + $shownOut.TrimEnd())
    Record ('stderr=' + $stderrTask.Result.TrimEnd())
    Record ('exit_code=' + $process.ExitCode + '; duration_ms=' + $timer.ElapsedMilliseconds)
    $result = [pscustomobject]@{ Out=$stdoutTask.Result; Err=$stderrTask.Result; ExitCode=$process.ExitCode; DurationMs=$timer.ElapsedMilliseconds }
    $process.Dispose()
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

Record ('M1.6G-E started=' + (Get-Date -Format o))
Record 'mode=full real Arch CRC32 XZ first member + exact proven M1.3B rescue; RAM-BOOT ONLY'

$expectedSize = 556650496
$expectedHash = '3d546278d93bf330598fc72208cd3846ef7ade3b033d791589ace1eb927cb7bc'
$expectedFastbootHash = 'e1b1537a9f5e73c746a96f6f2fe3461477320867a4206b7ece138ac1aeef5300'
$expectedFastbootVersion = 'fastboot version 35.0.2-12147458'
$expectedKernel = '7.1.0-rc1-sdm845-g85f1df2a4ec7'
$expectedFirstMember = 'e32b48afdeb6862b971a8faefc2a92ed2efb2044520336cd9cd80021a8c70507'
$expectedRescue = '7cf368584d08d09b93cb89aeac4e9f7304839aaf1edb6da9de1f17cde9801443'

$fastbootVersion = (& $fastboot --version | Select-Object -First 1)
$fastbootHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $fastboot).Hash.ToLower()
Record "fastboot_version=$fastbootVersion; fastboot_sha256=$fastbootHash"
if ($fastbootVersion -ne $expectedFastbootVersion -or $fastbootHash -ne $expectedFastbootHash) {
    Record 'STOP: fastboot identity mismatch'
    exit 0
}

$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
Record "candidate_size=$size; candidate_sha256=$hash"
if ($size -ne $expectedSize -or $hash -ne $expectedHash) {
    Record 'STOP: candidate identity mismatch'
    exit 0
}

$baselineUsb = Current-TargetUsb
Record ('baseline_target_usb_count=' + $baselineUsb.Count)
if ($baselineUsb.Count -ne 0) {
    Record 'STOP: target VID_18D1:PID_D001 already present before boot'
    exit 0
}

$devices = Run-Fastboot @('devices') -RedactDevices
$deviceLines = @($devices.Out -split '\r?\n' | Where-Object { $_.Trim() })
if ($devices.ExitCode -ne 0 -or $deviceLines.Count -ne 1 -or $deviceLines[0] -notmatch '^\S+\s+fastboot\s*$') {
    Record 'READY FOR M1.6G-E DEVICE TEST — USER MUST ENTER FASTBOOT'
    Record 'fastboot_boot=0; flash=0; erase=0; format=0; reboot=0; EDL=0; UFS_mount=0; UFS_write=0'
    exit 0
}

$product = Run-Fastboot @('getvar','product')
$unlocked = Run-Fastboot @('getvar','unlocked')
$secure = Run-Fastboot @('getvar','secure')
$maximum = Run-Fastboot @('getvar','max-download-size')
$all = $product.Out + $product.Err + $unlocked.Out + $unlocked.Err + $secure.Out + $secure.Err + $maximum.Out + $maximum.Err
if ($all -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?product:\s*polaris\s*$' -or
    $all -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?unlocked:\s*yes\s*$' -or
    $all -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?secure:\s*yes\s*$') {
    Record 'STOP: device identity/security gate failed'
    exit 0
}
if (($maximum.Out + $maximum.Err) -notmatch '(?mi)^\s*(?:\(bootloader\)\s*)?max-download-size:\s*(0x[0-9a-f]+|[0-9]+)\s*$') {
    Record 'STOP: max-download-size unavailable'
    exit 0
}
$maxRaw = $Matches[1]
$maxBytes = if ($maxRaw.StartsWith('0x', [StringComparison]::OrdinalIgnoreCase)) { [Convert]::ToInt64($maxRaw.Substring(2), 16) } else { [Int64]::Parse($maxRaw) }
if ($size -ge $maxBytes) {
    Record "STOP: candidate_size=$size is not below max_download_size=$maxBytes"
    exit 0
}
Record "preflight=PASS; exactly_one_device=yes; product=polaris; unlocked=yes; secure=yes; max_download_size=$maxBytes"

$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
Record "final_candidate_size=$size; final_candidate_sha256=$hash; first_member_sha256=$expectedFirstMember; rescue_sha256=$expectedRescue"
if ($size -ne $expectedSize -or $hash -ne $expectedHash) {
    Record 'STOP: final candidate identity mismatch'
    exit 0
}

Record 'ACTION=ONE RAM-ONLY FASTBOOT BOOT; persistent_writes=none'
$boot = Run-Fastboot @('boot', $candidate)
$bootText = $boot.Out + $boot.Err
if ($boot.ExitCode -ne 0 -or $bootText -notmatch 'Sending[^\r\n]*OKAY' -or $bootText -notmatch 'Booting[^\r\n]*OKAY') {
    Record 'M1.6G-E INCONCLUSIVE — ABL REJECTED FULL REAL ARCH CROSSOVER IMAGE'
    Record 'fastboot_boot=1; flash=0; erase=0; format=0; reboot=0; EDL=0; UFS_mount=0; UFS_write=0; persistent_device_write=0; boot_partition_modified=no'
    exit 0
}

$timer = [Diagnostics.Stopwatch]::StartNew()
$firstUsb = $null
$port = $null
$seenUsb = $false
$nextProgress = 60
while ($timer.Elapsed.TotalSeconds -lt 600) {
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
    if ($timer.Elapsed.TotalSeconds -ge $nextProgress) {
        Record ('observation_elapsed_s=' + [math]::Round($timer.Elapsed.TotalSeconds, 3) + '; target_usb_seen=' + $seenUsb + '; COM=absent')
        $nextProgress += 60
    }
    $remaining = 600000 - $timer.ElapsedMilliseconds
    if ($remaining -gt 0) { Start-Sleep -Milliseconds ([int][math]::Min(2000, $remaining)) }
}
$timer.Stop()
Record ('observation_duration_s=' + [math]::Round($timer.Elapsed.TotalSeconds, 3))

$rescuePass = $false
$kernelOk = $false
$identityOk = $false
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
            'uname -a',
            'cat /proc/cmdline',
            'cat /run/usb-debug.log',
            'ls -l /etc/os-release',
            'ls -l /usr/bin/pacman',
            'ls -l /usr/lib/systemd/systemd',
            'ls -l /bin/sh',
            'readlink /bin',
            'readlink /bin/sh',
            'cat /etc/os-release',
            'cat /proc/meminfo',
            'dmesg | tail -n 200'
        )
        $allFound = $wake.Found
        for ($index = 0; $index -lt $commands.Count; $index++) {
            $marker = "__M16GE_END_$index`__"
            $serial.Write($commands[$index] + "; echo $marker`n")
            $capture = Read-Until $serial $marker 20000
            $shown = $capture.Text -replace 'androidboot\.serialno=\S+', 'androidboot.serialno=[serial-redacted]'
            Record ('serial_command=' + $commands[$index])
            Record ('serial_output=' + $shown.TrimEnd())
            Record ('serial_marker_found=' + $capture.Found + '; duration_ms=' + $capture.DurationMs)
            $allFound = $allFound -and $capture.Found
            if ($commands[$index] -eq 'uname -a' -and $capture.Text -match [regex]::Escape($expectedKernel)) { $kernelOk = $true }
            if ($commands[$index] -eq 'cat /run/usb-debug.log' -and $capture.Text -match 'rescue') { $identityOk = $true }
        }
        $rescuePass = $allFound -and $kernelOk -and $identityOk
    } finally {
        if ($serial.IsOpen) { $serial.Close() }
        $serial.Dispose()
    }
}

if ($rescuePass) {
    Record 'M1.6G-E PASS — FULL REAL ARCH CRC32 XZ + PROVEN RESCUE REACHES RESCUE'
    Record 'recommended_next_only=M1.7A — PROVEN BUSYBOX RESCUE → ARCH USERSPACE HANDOFF DESIGN'
} elseif ($port -or $seenUsb) {
    Record 'M1.6G-E UNVERIFIED — TARGET USB/COM OBSERVED BUT RESCUE ACCEPTANCE CRITERIA NOT FULLY MET'
} else {
    Record 'M1.6G-E FAIL — FULL REAL ARCH FIRST MEMBER + PROVEN RESCUE ACCEPTED, NO USB/RESCUE OBSERVED'
    Record 'recommended_next_only=M1.6G-F — LARGE COMPRESSED-INPUT / SYNTHETIC ENTROPY STRESS CONTROL'
}
Record 'fastboot_boot=1; flash=0; erase=0; format=0; reboot=0; EDL=0; UFS_mount=0; UFS_write=0; persistent_device_write=0; boot_partition_modified=no'
Record ('finished=' + (Get-Date -Format o))
