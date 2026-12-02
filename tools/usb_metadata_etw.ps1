param(
    [Parameter(Mandatory=$true)][ValidateSet('Start','Stop')][string]$Action,
    [string]$RunDir,
    [string]$Root = 'C:\polaris-project\artifacts\N37-USB-META-ETW'
)

# Metadata-only USB ETW capture. No FullDataBusTrace keyword anywhere:
# records enumeration/state/error events without packet payloads, so
# ACM serial data, RNDIS frames and HID input payloads are never captured.

$ErrorActionPreference = 'Stop'
$session = 'POLARIS_USB_META_ETW'

function Invoke-Logman([string[]]$Arguments) {
    $output = & logman.exe @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) { throw "logman $($Arguments -join ' ') failed: $($output -join ' | ')" }
    return $output
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Run this script in an elevated PowerShell window.'
}

if ($Action -eq 'Start') {
    if ($RunDir) { throw 'RunDir is only used with Stop.' }
    & logman.exe query -n $session *> $null
    if ($LASTEXITCODE -eq 0) { throw "ETW session $session already exists; inspect it before starting another." }

    $RunDir = Join-Path $Root ('run-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    $null = New-Item -ItemType Directory -Path $RunDir -Force -ErrorAction Stop
    $etl = Join-Path $RunDir 'usb-meta.etl'
    $state = [ordered]@{
        Session = $session
        RunDir = $RunDir
        StartedLocal = [DateTimeOffset]::Now.ToString('o')
        TraceBase = $etl
        Providers = @(
            'Microsoft-Windows-USB-USBXHCI',
            'Microsoft-Windows-USB-UCX',
            'Microsoft-Windows-USB-USBHUB3',
            'Microsoft-Windows-USB-USBPORT',
            'Microsoft-Windows-USB-USBHUB'
        )
        Keywords = 'Default only - FullDataBusTrace intentionally absent'
        PayloadPolicy = 'metadata-only: no packet payloads, no serial/RNDIS/HID data'
    }
    $created = $false
    try {
        Invoke-Logman -Arguments @('create','trace','-n',$session,'-o',$etl,'-nb','128','640','-bs','128') | Out-Null
        $created = $true
        foreach ($provider in $state.Providers) {
            Invoke-Logman -Arguments @('update','trace','-n',$session,'-p',$provider) | Out-Null
        }
        Invoke-Logman -Arguments @('start','-n',$session) | Out-Null
        $state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $RunDir 'capture-state.json') -Encoding UTF8
        Write-Output "ETW_STARTED $RunDir"
    } catch {
        if ($created) {
            & logman.exe stop -n $session *> $null
            & logman.exe delete -n $session *> $null
        }
        throw
    }
    return
}

if (-not $RunDir) { throw 'Stop requires the RunDir returned by Start.' }
$statePath = Join-Path $RunDir 'capture-state.json'
if (-not (Test-Path -LiteralPath $statePath -PathType Leaf)) { throw "Missing capture state: $statePath" }
$state = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
if ($state.Session -ne $session -or $state.RunDir -ne $RunDir) { throw 'Capture state does not match the requested run.' }
Invoke-Logman -Arguments @('stop','-n',$session) | Out-Null
Invoke-Logman -Arguments @('delete','-n',$session) | Out-Null
$files = @(Get-ChildItem -LiteralPath $RunDir -File | Where-Object { $_.Name -like '*.etl' -or $_.Name -like '*.etl.*' })
if ($files.Count -eq 0) { throw "Trace stopped but no ETL was found in $RunDir" }
$result = [ordered]@{
    StartedLocal = $state.StartedLocal
    StoppedLocal = [DateTimeOffset]::Now.ToString('o')
    Files = @($files | ForEach-Object {
        [ordered]@{ Name = $_.Name; Bytes = $_.Length; Sha256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash }
    })
}
$result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $RunDir 'capture-result.json') -Encoding UTF8
Write-Output "ETW_STOPPED $RunDir"
