$ErrorActionPreference = 'Stop'
$templatePath = Join-Path $PSScriptRoot 'm1.6g_f_device.ps1'
$code = [IO.File]::ReadAllText($templatePath)

$code = $code.Replace('M1.6G-F', 'M1.6H-B')
$code = $code.Replace('m1.6g-f-arch-scale-synthetic-entropy.log', 'm1.6h-b-48mib-ramdisk-boundary.log')
$code = $code.Replace('boot-m1.6g-f-arch-scale-synthetic-entropy.img', 'boot-m1.6h-b-48mib-zero-tail.img')
$code = $code.Replace('Arch-shaped deterministic synthetic entropy; exact M1.3B rescue; RAM-BOOT ONLY',
    '48 MiB same-family zero-tail ramdisk; exact G-D tiny XZ; exact M1.3B rescue; RAM-BOOT ONLY')
$code = $code.Replace('$expectedSize = 560214016', '$expectedSize = 62435328')
$code = $code.Replace(
    "$expectedHash = 'ff199332788dce4035ead8a0eb14e2ce749ad0b200ce78bcfafb0fdc34f8205e'",
    "$expectedHash = '786bfa26de7ddd87e8427be43b114084c88b625869a24f82c8d03b53e7dc0655'")
$code = $code.Replace('__M16GF_END_', '__M16HBB_END_')
$code = $code.Replace(
    'M1.6H-B PASS — ARCH-SCALE SYNTHETIC ENTROPY / COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6H-B PASS — 48 MiB SAME-FAMILY ZERO-TAIL RAMDISK REACHES RESCUE')
$code = $code.Replace(
    'M1.6H-B FAIL — ARCH-SCALE SYNTHETIC ENTROPY CONTROL ACCEPTED, NO USB/RESCUE OBSERVED',
    'M1.6H-B FAIL — 48 MiB SAME-FAMILY ZERO-TAIL RAMDISK ACCEPTED, NO USB/RESCUE OBSERVED')
$code = $code.Replace(
    'M1.6H-B INCONCLUSIVE — ABL REJECTED SYNTHETIC ENTROPY CONTROL',
    'M1.6H-B INCONCLUSIVE — ABL REJECTED 48 MiB SAME-FAMILY CONTROL')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — REAL-CONTENT / SYNTHETIC-CONTENT CROSSOVER BISECTION',
    'recommended_next_only=M1.6H-C — SAME-FAMILY ZERO-TAIL SIZE BISECTION; target_ramdisk=61017407')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — COMPRESSED-INPUT SCALE BISECTION',
    'recommended_next_only=M1.6H-C — 47 MiB SAME-FAMILY BOUNDARY CONTROL; target_ramdisk=49283072')

$required = @(
    'boot-m1.6h-b-48mib-zero-tail.img',
    'm1.6h-b-48mib-ramdisk-boundary.log',
    '$expectedSize = 62435328',
    '786bfa26de7ddd87e8427be43b114084c88b625869a24f82c8d03b53e7dc0655',
    'M1.6H-B PASS — 48 MiB SAME-FAMILY ZERO-TAIL RAMDISK REACHES RESCUE',
    'M1.6H-B FAIL — 48 MiB SAME-FAMILY ZERO-TAIL RAMDISK ACCEPTED, NO USB/RESCUE OBSERVED',
    'M1.6H-B INCONCLUSIVE — ABL REJECTED 48 MiB SAME-FAMILY CONTROL'
)
foreach ($marker in $required) {
    if (-not $code.Contains($marker)) { throw "device template transformation missing: $marker" }
}
if ($code -match 'M1\.6G-F|M1\.6G-G|boot-m1\.6g-f|m1\.6g-f-arch') {
    throw 'stale G-series text remains after transformation'
}

Invoke-Expression $code
