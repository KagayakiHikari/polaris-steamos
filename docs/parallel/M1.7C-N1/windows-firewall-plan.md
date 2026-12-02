# M1.7C-N1 — Windows firewall scripts

setup-ncm-firewall.ps1 and remove-ncm-firewall.ps1 are in artifacts/M1.7C-N1/host/.

The intended inbound allow is TCP local port 2049, local address 192.168.7.1, remote 192.168.7.0/24, on the required explicit USB VID_18D1&PID_D002 InterfaceAlias only. It does not enable Internet Connection Sharing, bridge interfaces, disable firewall profiles, or open all adapters.

Setup refuses a same-name existing rule and requires the exact NCM adapter/address. Removal checks rule name and direction/action/enabled state, protocol/port, local/remote addresses, and interface filter before deleting. Both default to dry-run and require -Apply plus elevation to mutate. Neither was executed.
