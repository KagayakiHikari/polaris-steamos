# M1.7C-N1R — Windows composite driver evidence boundary

The saved N2A PnP record captured parent Hardware IDs, service, provider, INF and status. It did not capture `CompatibleIds`, USB descriptor bytes, interface count, or a `USB\COMPOSITE` child identity. Therefore `usbccgp` selection is **not confirmed**.

The parent was healthy under Xiaomi `oem8.inf`/WinUSB, while zero child interfaces were observed. Both device descriptor/configuration failure and host binding/driver selection remain possible. The N2A result must not be reduced to “Windows NCM unsupported”.
