param(
    [Parameter(Mandatory=$true)][string]$OutFile,
    [double]$IntervalSeconds = 2,
    [double]$DurationSeconds = 0,
    [int]$HeartbeatPolls = 30
)

# Bounded USB enumeration watcher. Records only device metadata
# (instance id, class, friendly name, status, problem code) - never
# serial/RNDIS/HID payloads. Writes JSONL transitions plus heartbeats.
# No admin required.

$ErrorActionPreference = 'Stop'
$watch = @{}

function Get-UsbSnapshot {
    $rows = @{}
    $serial = @(Get-CimInstance Win32_SerialPort -ErrorAction SilentlyContinue)
    foreach ($d in $serial) {
        $rows[$d.PNPDeviceID] = [ordered]@{ class='Ports'; name=$d.Name; status=$d.Status; problem=$null }
    }
    $pnp = @(Get-PnpDevice -ErrorAction SilentlyContinue | Where-Object {
        $_.InstanceId -match 'VID_18D1' -or
        ($_.Class -in @('USB','USBDevice','Ports','Net','Bluetooth','HIDClass','IMAGE') -and $_.Problem -ne 0) -or
        ($_.InstanceId -match 'USB\\' -and $_.Problem -ne 0)
    })
    foreach ($d in $pnp) {
        $rows[$d.InstanceId] = [ordered]@{ class=$d.Class; name=$d.FriendlyName; status="$($d.Status)"; problem=$d.Problem }
    }
    return $rows
}

function Write-Event([string]$type, $data) {
    $line = [ordered]@{ t=[DateTimeOffset]::Now.ToString('o'); type=$type; data=$data }
    ($line | ConvertTo-Json -Compress -Depth 4) | Add-Content -LiteralPath $OutFile -Encoding UTF8
}

$dir = Split-Path -Parent $OutFile
if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }

$watch = Get-UsbSnapshot
Write-Event 'initial' @($watch.GetEnumerator() | ForEach-Object { [ordered]@{ id=$_.Key } + $_.Value })

$start = Get-Date
$poll = 0
Write-Output "WATCH_STARTED $OutFile"
try {
    while ($true) {
        Start-Sleep -Seconds $IntervalSeconds
        $poll++
        if ($DurationSeconds -gt 0 -and ((Get-Date) - $start).TotalSeconds -ge $DurationSeconds) {
            Write-Event 'duration_end' @{ polls=$poll }
            break
        }
        $now = Get-UsbSnapshot
        foreach ($id in $now.Keys) {
            if (-not $watch.ContainsKey($id)) {
                Write-Event 'arrived' ([ordered]@{ id=$id } + $now[$id])
            } elseif (($now[$id].status -ne $watch[$id].status) -or ($now[$id].problem -ne $watch[$id].problem) -or ($now[$id].name -ne $watch[$id].name)) {
                Write-Event 'changed' ([ordered]@{ id=$id; before=$watch[$id]; after=$now[$id] })
            }
        }
        foreach ($id in $watch.Keys) {
            if (-not $now.ContainsKey($id)) {
                Write-Event 'removed' ([ordered]@{ id=$id } + $watch[$id])
            }
        }
        $watch = $now
        if (($poll % $HeartbeatPolls) -eq 0) {
            Write-Event 'heartbeat' @{ poll=$poll; devices=$watch.Count }
        }
    }
} finally {
    Write-Event 'stopped' @{ polls=$poll; devices=$watch.Count }
    Write-Output "WATCH_STOPPED $OutFile"
}
