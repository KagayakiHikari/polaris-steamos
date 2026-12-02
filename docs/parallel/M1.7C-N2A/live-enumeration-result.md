# M1.7C-N2A — live enumeration result

Date: 2026-09-22. Exactly one RAM-only candidate boot; no persistent device
write and no host network modification.

## Observed

- Fastboot gate: one device, `product: polaris`, `unlocked: yes`.
- Candidate: 14,311,424 bytes, SHA-256
  `0a7edbfef01e98e0fc56c47bb7c4323c589a2117d956df1f4812e101fe839ea2`.
- Fastboot accepted the image: Sending/Booting `OKAY`, exit 0, host duration
  426 ms.
- D002 parent appeared at approximately 5.039 seconds as
  `Android ADB Interface`, with `CM_PROB_NONE`, service `WinUSB`.
- No D002 COM/ACM interface appeared.
- No NCM, Remote NDIS, or new Ethernet adapter appeared.
- The device-side `usb0`, kernel log, ConfigFS state, UDC state, and rescue
  shell were not readable because the ACM channel was absent.

## Interpretation

The bootloader accepted the candidate, but composite ACM+NCM live enumeration
was not demonstrated. Because the debug channel was also absent, the run is
classified as the prescribed safety-stop case; no retry was made and the
proven M1.3B D001 fallback remains available for a separately authorized
future session.

## Safety

`fastboot boot=1`; `flash=0`; `erase=0`; `format=0`; `reboot=0`; `UFS=0`;
persistent device write `0`; Windows network configuration `0`; firewall
changes `0`; portproxy changes `0`; package installation `0`.
