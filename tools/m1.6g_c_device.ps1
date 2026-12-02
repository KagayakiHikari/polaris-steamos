$ErrorActionPreference = 'Stop'

# Derive the already reviewed one-shot G-B observer.  This wrapper changes
# only the stage identity, candidate identity, size, and final classifications.
$source = Join-Path $PSScriptRoot 'm1.6g_b_device.ps1'
$code = Get-Content -LiteralPath $source -Raw

foreach ($pair in @(
    @('M1.6G-B', 'M1.6G-C'),
    @('m1.6g-b', 'm1.6g-c'),
    @('1.5 GiB', 'exact Arch-size'),
    @('m1.6g-c-1.5g-xz-output-stress.log', 'm1.6g-c-exact-arch-size-output-control.log'),
    @('boot-m1.6g-c-xz-1.5g-output-stress.img', 'boot-m1.6g-c-exact-arch-size-output-control.img'),
    @('$expectedSize = 14159872', '$expectedSize = 14233600'),
    @('$expectedHash = ''b4d926feffe64445807eff986eabe0a7d3fdfe7e5a8e2ec051c15a21950cd1ca''', '$expectedHash = ''f31daa1bd1f6e0e91947f9336bb5496b4c4ff0359726014c2218e20447399f1b'''),
    @('$expectedLargeSize = 1610612736', '$expectedLargeSize = 2120911360'),
    @('M1.6G-C PASS — exact Arch-size XZ DECOMPRESSED-OUTPUT CONTROL REACHES RESCUE', 'M1.6G-C PASS — EXACT ARCH-SIZE XZ OUTPUT CONTROL REACHES RESCUE'),
    @('M1.6G-C UNVERIFIED — TARGET USB/COM OBSERVED BUT RESCUE ACCEPTANCE CRITERIA NOT FULLY MET', 'M1.6G-C UNVERIFIED — TARGET USB/COM OBSERVED BUT RESCUE ACCEPTANCE CRITERIA NOT FULLY MET'),
    @('M1.6G-C FAIL — exact Arch-size XZ OUTPUT-STRESS CONTROL ACCEPTED, NO USB/RESCUE OBSERVED', 'M1.6G-C FAIL — EXACT ARCH-SIZE XZ OUTPUT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED'),
    @('recommended_next_only=M1.6G-C — 2.0 GiB CONTROLLED XZ OUTPUT-STRESS TEST', 'recommended_next_only=M1.6G-D — HIGH-ENTRY-COUNT / METADATA-STRESS CONTROL'),
    @('recommended_next_only=M1.6G-C — 1.25 GiB CONTROLLED XZ OUTPUT-STRESS TEST', 'recommended_next_only=M1.6G-D — 1.75 GiB INTERMEDIATE OUTPUT-STRESS CONTROL')
)) {
    $old = $pair[0]
    $new = $pair[1]
    if (-not $code.Contains($old)) { throw "refusing transform: missing $old" }
    $code = $code.Replace($old, $new)
}

if (-not $code.Contains("boot-m1.6g-c-exact-arch-size-output-control.img")) { throw 'candidate transform failed' }
if (-not $code.Contains('$expectedLargeSize = 2120911360')) { throw 'large-file size transform failed' }

& ([scriptblock]::Create($code))
