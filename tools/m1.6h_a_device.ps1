$ErrorActionPreference = 'Stop'
$templatePath = Join-Path $PSScriptRoot 'm1.6g_f_device.ps1'
$code = [IO.File]::ReadAllText($templatePath)

$code = $code.Replace('M1.6G-F', 'M1.6H-A')
$code = $code.Replace('m1.6g-f-arch-scale-synthetic-entropy.log', 'm1.6h-a-large-ramdisk-retention-control.log')
$code = $code.Replace('boot-m1.6g-f-arch-scale-synthetic-entropy.img', 'boot-m1.6h-a-large-ramdisk-zero-tail.img')
$code = $code.Replace('Arch-shaped deterministic synthetic entropy; exact M1.3B rescue; RAM-BOOT ONLY',
    'G-I-sized ramdisk; exact G-D tiny XZ; exact M1.3B rescue; zero tail; RAM-BOOT ONLY')
$code = $code.Replace('$expectedSize = 560214016', '$expectedSize = 83808256')
$code = $code.Replace(
    "$expectedHash = 'ff199332788dce4035ead8a0eb14e2ce749ad0b200ce78bcfafb0fdc34f8205e'",
    "$expectedHash = '9d42f9eda239fd507b4262dae116e9fd9ba4531d43866274b20c2597e8b8c514'")
$code = $code.Replace('__M16GF_END_', '__M16HAA_END_')
$code = $code.Replace(
    'M1.6H-A PASS — ARCH-SCALE SYNTHETIC ENTROPY / COMPRESSED-INPUT CONTROL REACHES RESCUE',
    'M1.6H-A PASS — G-I-SIZED RAMDISK WITH TINY XZ REACHES RESCUE')
$code = $code.Replace(
    'M1.6H-A FAIL — ARCH-SCALE SYNTHETIC ENTROPY CONTROL ACCEPTED, NO USB/RESCUE OBSERVED',
    'M1.6H-A FAIL — G-I-SIZED RAMDISK WITH TINY XZ ACCEPTED, NO USB/RESCUE OBSERVED')
$code = $code.Replace(
    'M1.6H-A INCONCLUSIVE — ABL REJECTED SYNTHETIC ENTROPY CONTROL',
    'M1.6H-A INCONCLUSIVE — ABL REJECTED G-I-SIZED ZERO-TAIL CONTROL')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — REAL-CONTENT / SYNTHETIC-CONTENT CROSSOVER BISECTION',
    'recommended_next_only=M1.6H-B — XZ INPUT-WORK CONTROL WITH SMALL DECOMPRESSED OUTPUT')
$code = $code.Replace(
    'recommended_next_only=M1.6G-G — COMPRESSED-INPUT SCALE BISECTION',
    'recommended_next_only=M1.6H-B — ZERO-TAIL RAMDISK SIZE BISECTION / BOOT MEMORY-LAYOUT ANALYSIS')
$code = $code.Replace(
    'recommended_next_only=M1.6H-A — REAL-CONTENT / SYNTHETIC-CONTENT CROSSOVER BISECTION',
    'recommended_next_only=M1.6H-B — XZ INPUT-WORK CONTROL WITH SMALL DECOMPRESSED OUTPUT')
$code = $code.Replace(
    'recommended_next_only=M1.6H-A — COMPRESSED-INPUT SCALE BISECTION',
    'recommended_next_only=M1.6H-B — ZERO-TAIL RAMDISK SIZE BISECTION / BOOT MEMORY-LAYOUT ANALYSIS')

$required = @(
    'boot-m1.6h-a-large-ramdisk-zero-tail.img',
    'm1.6h-a-large-ramdisk-retention-control.log',
    '$expectedSize = 83808256',
    '9d42f9eda239fd507b4262dae116e9fd9ba4531d43866274b20c2597e8b8c514',
    'M1.6H-A PASS — G-I-SIZED RAMDISK WITH TINY XZ REACHES RESCUE',
    'M1.6H-A FAIL — G-I-SIZED RAMDISK WITH TINY XZ ACCEPTED, NO USB/RESCUE OBSERVED',
    'M1.6H-A INCONCLUSIVE — ABL REJECTED G-I-SIZED ZERO-TAIL CONTROL'
)
foreach ($marker in $required) {
    if (-not $code.Contains($marker)) { throw "device template transformation missing: $marker" }
}
if ($code.Contains('boot-m1.6g-f-arch-scale-synthetic-entropy.img')) {
    throw 'stale G-F candidate name remains after transformation'
}

Invoke-Expression $code
