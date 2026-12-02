# M1.7C-N1R2 Windows RNDIS inbox audit

Offline audit only; no device was connected or changed.

Observed on the Windows 10 host:

| File | Result | Size | SHA-256 / version |
|---|---|---:|---|
| `C:\Windows\INF\netrndis.inf` | present | 8232 | `f9c117d921c783280bff9d96a4fbf05073b28abce181959623b106f4a58176f9` |
| `C:\Windows\System32\drivers\rndismp.sys` | present | 37376 | `10.0.19041.4291`, `b3d92de6f26bf8c6b6f974fbe2052a46de1b6e984143fb9fff590e6b7c258f2a` |
| `C:\Windows\System32\drivers\usb8023.sys` | present | 24064 | `10.0.19041.4291`, `11d4dab49846ad1b141e3d23173afc7e79456a937fa82bf88f1b0e76ff3d2` |
| `C:\Windows\INF\usb8023.inf` | absent | — | — |
| `C:\Windows\INF\rndismp.inf` | absent | — | — |

`netrndis.inf` is a Microsoft template. It defines `ms_rndisusb` and
`ms_rndisusb6`, and is consumed by vendor or composite INFs with
`include=netrndis.inf` and `needs=usbrndis6.ndi`. It does not directly contain
an `USB\VID_18D1&PID_D004` match. Therefore the expected result is
**INF-assisted / not yet proven automatic** for the custom composite function.

The previously observed D003 failure remains a Windows NCM child binding
failure and is not evidence that RNDIS will bind.
