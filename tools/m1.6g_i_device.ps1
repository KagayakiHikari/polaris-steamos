$ErrorActionPreference = 'Stop'
$templatePath = Join-Path $PSScriptRoot 'm1.6g_f_device.ps1'
$code = [IO.File]::ReadAllText($templatePath)

$code = $code.Replace('M1.6G-F', 'M1.6G-I')
$code = $code.Replace('m1.6g-f-arch-scale-synthetic-entropy.log', 'm1.6g-i-compressed-input-bisection-3.log')
$code = $code.Replace('boot-m1.6g-f-arch-scale-synthetic-entropy.img', 'boot-m1.6g-i-compressed-bisection-3.img')
$code = $code.Replace('Arch-shaped deterministic synthetic entropy; exact M1.3B rescue; RAM-BOOT ONLY',
    'compressed-input bisection #3; nested G-H entropy prefixes; exact M1.3B rescue; RAM-BOOT ONLY')
$code = $code.Replace('$expectedSize = 560214016', '$expectedSize = 83808256')
$code = $code.Replace(
    "$expectedHash = 'ff199332788dce4035ead8a0eb14e2ce749ad0b200ce78bcfafb0fdc34f8205e'",
    "$expectedHash = 'a2e415c069097700efbecd39a91985c9e65867221092b6e51dc7882b4ad317a2'")
$code = $code.Replace('__M16GF_END_', '__M16GI_END_')
$code = $code.Replace(
    'M1.6G-I PASS — ARCH-SCALE SYNTHETIC ENTROPY / COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6G-I PASS — BISECTION #3 COMPRESSED-INPUT CONTROL REACHES RESCUE')
$code = $code.Replace(
    'M1.6G-I FAIL — ARCH-SCALE SYNTHETIC ENTROPY CONTROL ACCEPTED, NO USB/RESCUE OBSERVED',
    'M1.6G-I FAIL — BISECTION #3 COMPRESSED-INPUT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED')
$code = $code.Replace(
    'M1.6G-I INCONCLUSIVE — ABL REJECTED SYNTHETIC ENTROPY CONTROL',
    'M1.6G-I INCONCLUSIVE — ABL REJECTED BISECTION #3 CONTROL')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — REAL-CONTENT / SYNTHETIC-CONTENT CROSSOVER BISECTION',
    'recommended_next_only=M1.6G-J — COMPRESSED-INPUT SCALE BISECTION #4; exact_target_if_pass=104054250')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — COMPRESSED-INPUT SCALE BISECTION',
    'recommended_next_only=M1.6G-J — COMPRESSED-INPUT SCALE BISECTION #4; exact_target_if_fail=35536434')

$required = @(
    'boot-m1.6g-i-compressed-bisection-3.img',
    'm1.6g-i-compressed-input-bisection-3.log',
    '$expectedSize = 83808256',
    'a2e415c069097700efbecd39a91985c9e65867221092b6e51dc7882b4ad317a2',
    'M1.6G-I PASS — BISECTION #3 COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6G-I FAIL — BISECTION #3 COMPRESSED-INPUT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED'
)
foreach ($marker in $required) {
    if (-not $code.Contains($marker)) { throw "device template transformation missing: $marker" }
}
if ($code.Contains('boot-m1.6g-f-arch-scale-synthetic-entropy.img')) {
    throw 'stale G-F candidate name remains after transformation'
}

Invoke-Expression $code
