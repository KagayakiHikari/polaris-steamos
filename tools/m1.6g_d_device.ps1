$ErrorActionPreference = 'Stop'

# Derive the reviewed one-shot G-B observer and change only the candidate,
# expected identity, rescue checks, and stage classification.  This observer
# never executes the intentionally zeroed Arch regular files.
$source = Join-Path $PSScriptRoot 'm1.6g_b_device.ps1'
$code = Get-Content -LiteralPath $source -Raw

foreach ($pair in @(
    @('M1.6G-B', 'M1.6G-D'),
    @('m1.6g-b', 'm1.6g-d'),
    @('1.5 GiB', 'Arch-shaped zero-content'),
    @('m1.6g-d-1.5g-xz-output-stress.log', 'm1.6g-d-arch-shaped-zero-content.log'),
    @('boot-m1.6g-d-xz-1.5g-output-stress.img', 'boot-m1.6g-d-arch-shaped-zero-content.img'),
    @('$expectedSize = 14159872', '$expectedSize = 15097856'),
    @('$expectedHash = ''b4d926feffe64445807eff986eabe0a7d3fdfe7e5a8e2ec051c15a21950cd1ca''', '$expectedHash = ''7416cd70c07eae0f09d924a60bc301df125265865904e38640e4c3b859603767'''),
    @('$expectedLargeSize = 1610612736', '$expectedLargeSize = 0'),
    @('            ''ls -l /largecontrol.bin'',', ''),
    @('$largeOk = $false', '$largeOk = $true'),
    @('M1.6G-D PASS — Arch-shaped zero-content XZ DECOMPRESSED-OUTPUT CONTROL REACHES RESCUE', 'M1.6G-D PASS — ARCH-SHAPED ZERO-CONTENT INITRAMFS REACHES RESCUE'),
    @('M1.6G-D FAIL — Arch-shaped zero-content XZ OUTPUT-STRESS CONTROL ACCEPTED, NO USB/RESCUE OBSERVED', 'M1.6G-D FAIL — ARCH-SHAPED ZERO-CONTENT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED'),
    @('recommended_next_only=M1.6G-C — 2.0 GiB CONTROLLED XZ OUTPUT-STRESS TEST', 'recommended_next_only=M1.6G-E — LARGE COMPRESSED-INPUT / ENTROPY STRESS CONTROL'),
    @('recommended_next_only=M1.6G-C — 1.25 GiB CONTROLLED XZ OUTPUT-STRESS TEST', 'recommended_next_only=M1.6G-E — ARCH-STRUCTURE PREFIX / ENTRY-COUNT BISECTION')
)) {
    $old = $pair[0]
    $new = $pair[1]
    if (-not $code.Contains($old)) { throw "refusing transform: missing $old" }
    $code = $code.Replace($old, $new)
}

if (-not $code.Contains('boot-m1.6g-d-arch-shaped-zero-content.img')) { throw 'candidate transform failed' }
if (-not $code.Contains('$expectedSize = 15097856')) { throw 'image size transform failed' }
if (-not $code.Contains('M1.6G-D PASS — ARCH-SHAPED ZERO-CONTENT INITRAMFS REACHES RESCUE')) { throw 'classification transform failed' }

& ([scriptblock]::Create($code))
