$ErrorActionPreference = 'Stop'
$templatePath = Join-Path $PSScriptRoot 'm1.6g_f_device.ps1'
$code = [IO.File]::ReadAllText($templatePath)

$code = $code.Replace('M1.6G-F', 'M1.6G-H')
$code = $code.Replace('m1.6g-f-arch-scale-synthetic-entropy.log', 'm1.6g-h-compressed-input-bisection-2.log')
$code = $code.Replace('boot-m1.6g-f-arch-scale-synthetic-entropy.img', 'boot-m1.6g-h-compressed-bisection-2.img')
$code = $code.Replace('Arch-shaped deterministic synthetic entropy; exact M1.3B rescue; RAM-BOOT ONLY',
    'compressed-input bisection #2; nested G-G entropy prefixes; exact M1.3B rescue; RAM-BOOT ONLY')
$code = $code.Replace('$expectedSize = 560214016', '$expectedSize = 152133632')
$code = $code.Replace(
    "$expectedHash = 'ff199332788dce4035ead8a0eb14e2ce749ad0b200ce78bcfafb0fdc34f8205e'",
    "$expectedHash = 'd20cbc8f46dc36059ef082a8704f2f0cec995d146373e15eaa5f146b3f83e537'")
$code = $code.Replace('__M16GF_END_', '__M16GH_END_')
$code = $code.Replace(
    'M1.6G-H PASS — ARCH-SCALE SYNTHETIC ENTROPY / COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6G-H PASS — BISECTION #2 COMPRESSED-INPUT CONTROL REACHES RESCUE')
$code = $code.Replace(
    'M1.6G-H FAIL — ARCH-SCALE SYNTHETIC ENTROPY CONTROL ACCEPTED, NO USB/RESCUE OBSERVED',
    'M1.6G-H FAIL — BISECTION #2 COMPRESSED-INPUT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED')
$code = $code.Replace(
    'M1.6G-H INCONCLUSIVE — ABL REJECTED SYNTHETIC ENTROPY CONTROL',
    'M1.6G-H INCONCLUSIVE — ABL REJECTED BISECTION #2 CONTROL')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — REAL-CONTENT / SYNTHETIC-CONTENT CROSSOVER BISECTION',
    'recommended_next_only=M1.6G-I — COMPRESSED-INPUT SCALE BISECTION #3; exact_target_if_pass=206329574')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — COMPRESSED-INPUT SCALE BISECTION',
    'recommended_next_only=M1.6G-I — COMPRESSED-INPUT SCALE BISECTION #3; exact_target_if_fail=69698192')

$required = @(
    'boot-m1.6g-h-compressed-bisection-2.img',
    'm1.6g-h-compressed-input-bisection-2.log',
    '$expectedSize = 152133632',
    'd20cbc8f46dc36059ef082a8704f2f0cec995d146373e15eaa5f146b3f83e537',
    'M1.6G-H PASS — BISECTION #2 COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6G-H FAIL — BISECTION #2 COMPRESSED-INPUT CONTROL ACCEPTED, NO USB/RESCUE OBSERVED'
)
foreach ($marker in $required) {
    if (-not $code.Contains($marker)) { throw "device template transformation missing: $marker" }
}
if ($code.Contains('boot-m1.6g-f-arch-scale-synthetic-entropy.img')) {
    throw 'stale G-F candidate name remains after transformation'
}

Invoke-Expression $code
