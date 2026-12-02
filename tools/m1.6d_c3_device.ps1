$ErrorActionPreference = 'Stop'
$taskRoot = 'C:\polaris-project'
$fastboot = 'C:\local-tools\platform-tools\fastboot.exe'
$candidate = Join-Path $taskRoot 'artifacts\m1.6d-c3\boot-m1.6d-c3-128m-control.img'
$logPath = Join-Path $taskRoot 'logs\m1.6d-c3-128m-boundary.log'
$utf8 = [Text.UTF8Encoding]::new($false)
# CreateNew prevents a second invocation from attempting another boot.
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
    $p = [Diagnostics.Process]::new()
    $p.StartInfo = $psi
    $timer = [Diagnostics.Stopwatch]::StartNew()
    [void]$p.Start()
    $stdout = $p.StandardOutput.ReadToEndAsync()
    $stderr = $p.StandardError.ReadToEndAsync()
    $p.WaitForExit()
    $timer.Stop()
    $result = [pscustomobject]@{ Out=$stdout.Result; Err=$stderr.Result; ExitCode=$p.ExitCode; DurationMs=$timer.ElapsedMilliseconds }
    $shown = $result.Out
    if ($RedactDevices) { $shown = $shown -replace '(?m)^\S+(?=\s+fastboot)', '[serial-redacted]' }
    Record ('command=fastboot ' + ($Arguments -join ' '))
    Record ('stdout=' + $shown.TrimEnd())
    Record ('stderr=' + $result.Err.TrimEnd())
    Record ('exit_code=' + $result.ExitCode + '; duration_ms=' + $result.DurationMs)
    $p.Dispose()
    return $result
}
Record ('M1.6D-C3; started=' + (Get-Date -Format o))
Record 'offline_verification=PASS; target_ramdisk=134217728; cpio_size=132406784; padding=270; rescue_offset=132407054'
$size = (Get-Item -LiteralPath $candidate).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $candidate).Hash.ToLower()
if ($size -ne 146321408 -or $hash -ne '87e9b4c7f5ac35b2200dac0aac1bb4994033aa810dd0cd5264bfc1ea82a1c57b') { throw 'Candidate size/hash mismatch' }
if ($size -ge 805306368) { throw 'Candidate exceeds preflight limit' }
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
if ($product.ExitCode -ne 0 -or ($product.Out+$product.Err) -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?product:\s*polaris\s*$') { throw 'Product gate failed' }
if ($unlocked.ExitCode -ne 0 -or ($unlocked.Out+$unlocked.Err) -notmatch '(?m)^\s*(?:\(bootloader\)\s*)?unlocked:\s*yes\s*$') { throw 'Unlock gate failed' }
Record 'preflight=PASS; exactly_one_device=yes; product=polaris; unlocked=yes'
Record 'ACTION=ONE RAM BOOT; PERSISTENT_WRITE_COMMANDS=NONE; boot_attempt_committed=1'
$boot = Run-Fastboot -Arguments @('boot', $candidate)
$observationTimer = [Diagnostics.Stopwatch]::StartNew()
if ($boot.ExitCode -ne 0 -or ($boot.Out+$boot.Err) -notmatch 'Sending[^\r\n]*OKAY' -or ($boot.Out+$boot.Err) -notmatch 'Booting[^\r\n]*OKAY') {
    Record 'M1.6D-C3 FAIL AT FASTBOOT/ABL'
    exit 0
}
$nextProgress = 30
$seenUsb = $false
$foundPort = $null
while ($observationTimer.Elapsed.TotalSeconds -lt 300) {
    $ports = @(Get-CimInstance Win32_SerialPort | Where-Object { $_.PNPDeviceID -match 'VID_18D1&PID_D001' })
    $usb = @(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_18D1&PID_D001' })
    if ($usb.Count -gt 0 -and -not $seenUsb) {
        $seenUsb = $true
        Record ('USB_SEEN elapsed_s=' + [math]::Round($observationTimer.Elapsed.TotalSeconds, 3))
        Record (($usb | Select-Object Status,Class,FriendlyName | Format-Table -AutoSize | Out-String).Trim())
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
if ($foundPort) {
    Record ('ACM_PORT=' + $foundPort.DeviceID + '; name=' + $foundPort.Name)
    Record 'RESCUE_VERIFICATION_PENDING'
} elseif ($seenUsb) {
    Record 'TARGET_USB_SEEN_BUT_NO_COM; RESCUE_UNVERIFIED'
} else {
    Record 'M1.6D-C3 FAIL — 128 MiB RAMDISK ALSO FAILS'
}
Record 'boot_count=1; flash_count=0; erase_count=0; boot_partition_modified=no; ufs_mount_write=no'
Record ('finished=' + (Get-Date -Format o))
