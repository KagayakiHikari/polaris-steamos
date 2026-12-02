param(
    [Parameter(Mandatory = $true)][string]$PortName,
    [Parameter(Mandatory = $true)][string]$RawPath,
    [Parameter(Mandatory = $true)][string]$CommandPath,
    [Parameter(Mandatory = $true)][string]$PromptRegex,
    [Parameter(Mandatory = $true)][int]$BaudRate,
    [string]$CompletionMarker = 'PRE_MANIFEST_COMPLETE',
    [int]$TimeoutSeconds = 1800
)

$ErrorActionPreference = 'Stop'
$formatName = 'm1.7b-s3h3a-raw-v1'
$marker = $CompletionMarker
$writer = $null
$serial = $null
$footerWritten = $false
$exitCode = 0
$rxBytes = 0L
$seq = 0
$markerSeen = $false
$afterMarker = ''
$markerTail = ''
$sessionStart = [DateTime]::UtcNow.ToString('o')
$sessionId = [Guid]::NewGuid().ToString('N')

function Write-RawEvent([System.IO.Stream]$Stream, [System.Text.UTF8Encoding]$Encoding, [hashtable]$Event) {
    $json = $Event | ConvertTo-Json -Compress -Depth 6
    $bytes = $Encoding.GetBytes($json + "`n")
    $Stream.Write($bytes, 0, $bytes.Length)
    $Stream.Flush($true)
}

try {
    if ($TimeoutSeconds -lt 1) { throw 'TimeoutSeconds must be positive.' }
    if ([string]::IsNullOrWhiteSpace($PromptRegex)) { throw 'PromptRegex must be supplied and reviewed.' }
    if ([string]::IsNullOrWhiteSpace($CompletionMarker) -or $CompletionMarker -notmatch '^[A-Za-z0-9_]+$') { throw 'CompletionMarker must be a non-empty ASCII protocol token.' }
    if (!(Test-Path -LiteralPath $CommandPath -PathType Leaf)) { throw "Command file not found: $CommandPath" }
    $rawFullPath = [System.IO.Path]::GetFullPath($RawPath)
    $rawDirectory = [System.IO.Path]::GetDirectoryName($rawFullPath)
    if (!(Test-Path -LiteralPath $rawDirectory -PathType Container)) { throw "Raw output directory must already exist: $rawDirectory" }
    if (Test-Path -LiteralPath $rawFullPath) { throw "Refusing to overwrite raw capture: $rawFullPath" }

    $commandSourceBytes = [System.IO.File]::ReadAllBytes([System.IO.Path]::GetFullPath($CommandPath))
    if ($commandSourceBytes -contains [byte]0 -or ($commandSourceBytes | Where-Object { $_ -gt 127 }).Count -gt 0) {
        throw 'Command file must be NUL-free ASCII.'
    }
    $commandText = [System.Text.Encoding]::ASCII.GetString($commandSourceBytes)
    $commandText = [regex]::Replace($commandText, "`r?`n", "`r`n")
    if (!$commandText.EndsWith("`r`n")) { $commandText += "`r`n" }
    $commandBytes = [System.Text.Encoding]::ASCII.GetBytes($commandText)

    # CreateNew plus WriteThrough prevents accidental overwrite and opens the
    # durable raw destination before opening COM or transmitting any command.
    $utf8 = [System.Text.UTF8Encoding]::new($false)
    $writer = [System.IO.FileStream]::new(
        $rawFullPath,
        [System.IO.FileMode]::CreateNew,
        [System.IO.FileAccess]::Write,
        [System.IO.FileShare]::Read,
        4096,
        [System.IO.FileOptions]::WriteThrough
    )
    Write-RawEvent $writer $utf8 @{
        type = 'session_start'; format = $formatName; session_id = $sessionId
        started_utc = $sessionStart; port = $PortName; baud_rate = $BaudRate
        encoding_assumption = 'Raw bytes stored as base64; ASCII protocol tokens used only for end-marker detection.'
        command_sha256 = ([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($commandBytes))).Replace('-', '').ToLowerInvariant()
    }

    Add-Type -AssemblyName System.IO.Ports
    $serial = [System.IO.Ports.SerialPort]::new($PortName, $BaudRate, [System.IO.Ports.Parity]::None, 8, [System.IO.Ports.StopBits]::One)
    $serial.ReadTimeout = 250
    $serial.WriteTimeout = 5000
    $serial.Open()

    $serial.Write($commandBytes, 0, $commandBytes.Length)
    $seq++
    Write-RawEvent $writer $utf8 @{
        type = 'tx'; seq = $seq; host_utc = [DateTime]::UtcNow.ToString('o')
        length = $commandBytes.Length; data_b64 = [Convert]::ToBase64String($commandBytes)
    }

    $buffer = New-Object byte[] 4096
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $completed = $false
    while (!$completed) {
        if ($clock.Elapsed.TotalSeconds -ge $TimeoutSeconds) { throw "Capture timed out after $TimeoutSeconds seconds." }
        try {
            $count = $serial.Read($buffer, 0, $buffer.Length)
        }
        catch [System.TimeoutException] {
            continue
        }
        if ($count -le 0) { continue }

        $received = New-Object byte[] $count
        [Array]::Copy($buffer, 0, $received, 0, $count)
        $seq++
        Write-RawEvent $writer $utf8 @{
            type = 'rx'; seq = $seq; host_utc = [DateTime]::UtcNow.ToString('o')
            offset = $rxBytes; length = $count; data_b64 = [Convert]::ToBase64String($received)
        }
        $rxBytes += $count

        # Lossy ASCII decoding is only a monitor; the original exact bytes are
        # already base64-encoded and flushed to the raw file above.
        $ascii = [System.Text.Encoding]::ASCII.GetString($received)
        if (!$markerSeen) {
            $candidate = $markerTail + $ascii
            $markerIndex = $candidate.IndexOf($marker, [StringComparison]::Ordinal)
            if ($markerIndex -ge 0) {
                $markerSeen = $true
                $afterMarker = $candidate.Substring($markerIndex + $marker.Length)
            }
            if ($candidate.Length -gt 64) { $markerTail = $candidate.Substring($candidate.Length - 64) }
            else { $markerTail = $candidate }
        }
        else {
            $afterMarker += $ascii
        }
        if ($markerSeen -and [regex]::IsMatch($afterMarker, $PromptRegex)) { $completed = $true }
    }

    Write-RawEvent $writer $utf8 @{
        type = 'session_end'; session_id = $sessionId; ended_utc = [DateTime]::UtcNow.ToString('o'); status = 'complete'
        rx_bytes = $rxBytes; completion_marker_observed = $true; prompt_observed = $true
        reason = "$CompletionMarker followed by configured prompt regex"
    }
    $footerWritten = $true
    Write-Output "RAW_CAPTURE_COMPLETE=$rawFullPath"
    Write-Output "RX_BYTES=$rxBytes"
}
catch {
    $exitCode = 2
    [Console]::Error.WriteLine("RAW_CAPTURE_INCOMPLETE: $($_.Exception.Message)")
    if ($null -ne $writer -and !$footerWritten) {
        try {
            Write-RawEvent $writer $utf8 @{
                type = 'session_end'; session_id = $sessionId; ended_utc = [DateTime]::UtcNow.ToString('o'); status = 'incomplete'
                rx_bytes = $rxBytes; completion_marker_observed = $markerSeen; prompt_observed = $false
                reason = $_.Exception.Message
            }
            $footerWritten = $true
        }
        catch { [Console]::Error.WriteLine("RAW_FOOTER_WRITE_FAILED: $($_.Exception.Message)") }
    }
}
finally {
    if ($null -ne $serial) {
        if ($serial.IsOpen) { $serial.Close() }
        $serial.Dispose()
    }
    if ($null -ne $writer) {
        $writer.Flush($true)
        $writer.Dispose()
    }
}

if ($exitCode -ne 0) { exit $exitCode }
