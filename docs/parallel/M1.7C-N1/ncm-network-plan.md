# M1.7C-N1 — static NCM network plan

Address plan, with no DHCP:

| Endpoint | Address |
| --- | --- |
| Windows NCM adapter | 192.168.7.1/24 |
| Polaris usb0 | 192.168.7.2/24 |

There is no default gateway and no DNS configuration. The intended scope is a direct host/device link only. NCM MAC addresses are fixed locally administered values recorded in composite-gadget-design.md.

The PowerShell setup requires an explicit InterfaceAlias and verifies a unique present USB PnP identity beginning VID_18D1&PID_D002. It refuses pre-existing 192.168.7.1 addresses/routes, does not choose the first Ethernet adapter, writes only to ActiveStore, and records ownership for exact teardown. Both setup and removal default to dry-run; neither script was executed.

The N1 init keeps ACM available whether NCM module/configuration fails or usb0 IP configuration fails. D001 is the ACM-only rescue identity; D002 distinguishes the ACM+NCM experiment. Host-side NCM driver support is not confirmed on the current Windows 10 installation, so the address script is prepared but not yet actionable.

Correction to the older S4B summary: Windows 10 NCM host support is not confirmed for this PC. Microsoft's current USB class matrix names the in-box `UsbNcm.sys` support for Windows 11 / Server 2022, while a Factory OS guide says Windows 10 May 2019+ can host NCM. Locally, Windows 10 Pro build 19045 has `C:\Windows\INF\UsbNcm.inf`, but `C:\Windows\System32\drivers\UsbNcm.sys` is absent. Do not install a driver or infer support; later confirmation requires D002 enumeration in an explicitly authorized live stage.
