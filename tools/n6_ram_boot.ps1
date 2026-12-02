param(
 [Parameter(Mandatory=$true)][string]$ImagePath,
 [Parameter(Mandatory=$true)][string]$ExpectedSha256,
 [Parameter(Mandatory=$true)][string]$RunPrefix
)
$ErrorActionPreference='Stop'
if($RunPrefix -notmatch '^N6-[A-Z0-9-]+$'){throw 'INVALID_PREFIX'}
if((Get-FileHash -LiteralPath $ImagePath).Hash -ne $ExpectedSha256){throw 'IMAGE_HASH_GATE'}
if((Get-Item -LiteralPath $ImagePath).Length -ge 16MB){throw 'IMAGE_SIZE_GATE'}
$fastboot='C:\local-tools\platform-tools\fastboot.exe'
$devices=@(& $fastboot devices)
if($LASTEXITCODE -ne 0 -or @($devices|Where-Object{$_ -match '\sfastboot$'}).Count -ne 1){throw 'DEVICE_COUNT_GATE'}
$product=(& $fastboot getvar product 2>&1|Out-String)
if($LASTEXITCODE -ne 0 -or $product -notmatch 'product: polaris'){throw 'PRODUCT_GATE'}
$unlock=(& $fastboot getvar unlocked 2>&1|Out-String)
if($LASTEXITCODE -ne 0 -or $unlock -notmatch 'unlocked: yes'){throw 'LOCK_GATE'}
$run=Join-Path (Get-Location) ('artifacts\'+$RunPrefix+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory $run|Out-Null
@('RAM-only; source and package review must already be completed.',('image='+$ImagePath),('SHA256='+$ExpectedSha256),$product,$unlock,(Get-Date -Format o))|Set-Content (Join-Path $run 'preflight.txt')
& $fastboot boot $ImagePath 2>&1|Tee-Object -FilePath (Join-Path $run 'fastboot-boot.txt')
if($LASTEXITCODE -ne 0){throw 'BOOT_FAILED'}
Set-Content -LiteralPath ('artifacts\'+$RunPrefix+'-current.txt') -Value $run
Write-Output ('EVIDENCE_DIR='+$run)
