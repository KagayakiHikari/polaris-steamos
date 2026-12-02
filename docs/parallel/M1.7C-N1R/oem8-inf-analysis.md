# M1.7C-N1R — oem8.inf audit

Audited read-only from `C:\Windows\INF\oem8.inf`.

- Size: `243329` bytes.
- SHA-256: `5C9197A898C0C3CAF1BD84EACEF26C0AA66D098AE19B139D7BE0760B07A04F39`.
- Header: `Class=AndroidUsbDeviceClass`, Xiaomi Technology, Inc., `DriverVer=11/03/2016,16.0.0000.00000`.
- Exact parent matches: line 67 and line 1690: `%SingleAdbInterface% = USB_Install, USB\VID_18D1&PID_D002`.
- Install path includes `winusb.inf`, `WINUSB.NT`, and `WinUSB_ServiceInstall` with `WinUSB.sys`.
- No `USB\VID_18D1&PID_D002&MI_xx` child match was present in this INF.

Conclusion: the OEM INF can claim the D002 parent. It does not by itself explain why no ACM or NCM child PDO was created.
