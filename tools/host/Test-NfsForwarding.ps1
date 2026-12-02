param(
    [Parameter(Mandatory=$true)][System.Net.IPAddress]$ListenAddress,
    [Parameter(Mandatory=$true)][System.Net.IPAddress]$ForwardAddress,
    [ValidateRange(1,65535)][int]$Port=2049
)
$ErrorActionPreference='Stop'
# Read-only gate: a configured portproxy rule is insufficient without a listener.
$address=$ListenAddress.ToString()
$target=$ForwardAddress.ToString()
$local=@(Get-NetIPAddress -AddressFamily IPv4 -IPAddress $address -ErrorAction SilentlyContinue)
$listeners=@(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
$registry='HKLM:\SYSTEM\CurrentControlSet\Services\PortProxy\v4tov4\tcp'
$valueName=$address+'/'+$Port
$actual=$null
if(Test-Path -LiteralPath $registry) {
    $values=Get-ItemProperty -LiteralPath $registry
    $property=$values.PSObject.Properties[$valueName]
    if($null -ne $property){$actual=[string]$property.Value}
}
$addressReady=@($local | Where-Object AddressState -eq 'Preferred').Count -gt 0
$listenerReady=@($listeners | Where-Object {$_.LocalAddress -eq $address -or $_.LocalAddress -eq '0.0.0.0'}).Count -gt 0
$mappingReady=$actual -eq ($target+'/'+$Port)
$result=[ordered]@{
    schema_version=1
    read_only=$true
    listen_address=$address
    forward_address=$target
    port=$Port
    address_preferred=$addressReady
    mapping_matches=$mappingReady
    actual_mapping=$actual
    listener_present=$listenerReady
    passed=($addressReady -and $mappingReady -and $listenerReady)
    scope='Windows forwarding gate only; does not prove backend NFS or mount success'
}
$result | ConvertTo-Json
if(-not $result.passed){exit 1}
