# M1.7C-N1 — frozen USB gadget network module audit

Audit date: 2026-09-22. This is an offline build-tree audit; no phone or UFS access.

Frozen source commit: 85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8

Frozen release: 7.1.0-rc1-sdm845-g85f1df2a4ec7

Frozen configuration SHA-256: e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678. It exactly matches artifacts/m1.1b/config.snapshot.

| Kconfig symbol | Frozen value | Meaning for this candidate |
| --- | --- | --- |
| CONFIG_USB_CONFIGFS | m | ConfigFS gadget core is supplied by libcomposite.ko; there is no separate usb_f_configfs.ko in this tree. |
| CONFIG_USB_CONFIGFS_ACM | y | ACM ConfigFS function support is enabled. |
| CONFIG_USB_CONFIGFS_NCM | y | NCM ConfigFS function support is enabled. |
| CONFIG_USB_F_NCM | m | usb_f_ncm.ko is required. |
| CONFIG_USB_U_ETHER | m | u_ether.ko is required. |
| CONFIG_USB_CONFIGFS_ECM | y | ECM ConfigFS support is enabled, but ECM is not part of this candidate. |
| CONFIG_USB_F_ECM | m | ECM module is not needed for this candidate. |
| CONFIG_USB_CONFIGFS_RNDIS | y | RNDIS ConfigFS support is enabled, but RNDIS is not part of this candidate. |
| CONFIG_USB_F_RNDIS | m | RNDIS module is not needed for this candidate. |
| CONFIG_USB_LIBCOMPOSITE | m | libcomposite.ko is required. |
| CONFIG_USB_U_SERIAL | m | u_serial.ko is required by ACM. |
| CONFIG_USB_F_ACM | m | usb_f_acm.ko is required. |

The required module set, measured on the frozen build outputs, is:

| Module | Size | SHA-256 | vermagic | modinfo depends |
| --- | ---: | --- | --- | --- |
| libcomposite.ko | 1,141,584 | 498ed862a8bef5974b3867ed33bea932bca36579115aafacb695308f5cc8b9cf | 7.1.0-rc1-sdm845-g85f1df2a4ec7 SMP preempt mod_unload aarch64 | — |
| u_serial.ko | 359,984 | f0a45259e0f9805804c6bdae5b9c34166bd331262f3adc8dd4cb9c060bd6c37f | 7.1.0-rc1-sdm845-g85f1df2a4ec7 SMP preempt mod_unload aarch64 | libcomposite |
| usb_f_acm.ko | 308,040 | 2aa77e1373be623e58a3c194a4abc8a62d8383421e0c23449df73625417756da | 7.1.0-rc1-sdm845-g85f1df2a4ec7 SMP preempt mod_unload aarch64 | libcomposite,u_serial |
| u_ether.ko | 576,568 | bed93a7995180332589ddd3f9e7105335354b38f7a8c834987e3952948831369 | 7.1.0-rc1-sdm845-g85f1df2a4ec7 SMP preempt mod_unload aarch64 | libcomposite |
| usb_f_ncm.ko | 542,768 | 129994331e925ab05fe9c63ec9e1891af3efcbf32b188521d3bccc6d0610884f | 7.1.0-rc1-sdm845-g85f1df2a4ec7 SMP preempt mod_unload aarch64 | libcomposite,u_ether |

The two missing network modules were built only from the frozen source and config with clang 18.1.3, in a separate module output directory. The module build did not change .config, kernel Image.gz-dtb, DTB, or tracked source. The frozen kernel image remains SHA-256 48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408.

Planned explicit insmod order: libcomposite, u_serial, usb_f_acm, u_ether, usb_f_ncm. This follows the measured module dependencies; depmod is not required for the hand-written init.

The exact-release module set is complete. A kernel config or Image rebuild is not required.
