$ErrorActionPreference = 'Stop'
$templatePath = Join-Path $PSScriptRoot 'm1.6g_f_device.ps1'
$code = [IO.File]::ReadAllText($templatePath)

$code = $code.Replace('M1.6G-F', 'M1.6G-G')
$code = $code.Replace('m1.6g-f-arch-scale-synthetic-entropy.log', 'm1.6g-g-compressed-input-bisection-1.log')
$code = $code.Replace('boot-m1.6g-f-arch-scale-synthetic-entropy.img', 'boot-m1.6g-g-compressed-midpoint.img')
$code = $code.Replace('Arch-shaped deterministic synthetic entropy; exact M1.3B rescue; RAM-BOOT ONLY',
    'compressed-input midpoint #1; nested G-F entropy prefixes; exact M1.3B rescue; RAM-BOOT ONLY')
$code = $code.Replace('$expectedSize = 560214016', '$expectedSize = 288358400')
$code = $code.Replace(
    "$expectedHash = 'ff199332788dce4035ead8a0eb14e2ce749ad0b200ce78bcfafb0fdc34f8205e'",
    "$expectedHash = 'eeb76eff53b8a56c41495c3c715a1ea72e397c2a330c1e82eb19d55a43afdd49'")
$code = $code.Replace('__M16GF_END_', '__M16GG_END_')
$code = $code.Replace(
    'M1.6G-G PASS — ARCH-SCALE SYNTHETIC ENTROPY / COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6G-G PASS — MIDPOINT COMPRESSED-INPUT CONTROL REACHES RESCUE')
$code = $code.Replace(
    'M1.6G-G FAIL — ARCH-SCALE SYNTHETIC ENTROPY CONTROL ACCEPTED, NO USB/RESCUE OBSERVED',
    'M1.6G-G FAIL — MIDPOINT COMPRESSED-INPUT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED')
$code = $code.Replace(
    'M1.6G-G INCONCLUSIVE — ABL REJECTED SYNTHETIC ENTROPY CONTROL',
    'M1.6G-G INCONCLUSIVE — ABL REJECTED MIDPOINT COMPRESSED-INPUT CONTROL')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — REAL-CONTENT / SYNTHETIC-CONTENT CROSSOVER BISECTION',
    'recommended_next_only=M1.6G-H — COMPRESSED-INPUT SCALE BISECTION #2; exact_target_if_pass=410370228')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — COMPRESSED-INPUT SCALE BISECTION',
    'recommended_next_only=M1.6G-H — COMPRESSED-INPUT SCALE BISECTION #2; exact_target_if_fail=137811758')

$required = @(
    'boot-m1.6g-g-compressed-midpoint.img',
    'm1.6g-g-compressed-input-bisection-1.log',
    '$expectedSize = 288358400',
    "eeb76eff53b8a56c41495c3c715a1ea72e397c2a330c1e82eb19d55a43afdd49",
    'M1.6G-G PASS — MIDPOINT COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6G-G FAIL — MIDPOINT COMPRESSED-INPUT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED'
)
foreach ($marker in $required) {
    if (-not $code.Contains($marker)) { throw "device template transformation missing: $marker" }
}
if ($code.Contains('boot-m1.6g-f-arch-scale-synthetic-entropy.img')) {
    throw 'stale G-F candidate name remains after transformation'
}

Invoke-Expression $code
