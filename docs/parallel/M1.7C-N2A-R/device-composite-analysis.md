# M1.7C-N2A-R — device composite analysis

Observed host evidence proves that the device exposed a valid D003 composite descriptor sufficient for Windows to create:

- a `USB Composite Device` parent using `usbccgp`;
- an ACM interface child;
- a CDC NCM interface child.

Therefore the UDC bind and descriptor-level composite enumeration reached the host. ACM completed normally. The NCM interface reached Windows but failed host driver installation.

The device RAM log could not be retrieved: D001 did not return after the 45-second window, and the D003 ACM port did not respond to the read-only log command. Consequently `u_ether`/`usb_f_ncm` return codes, ConfigFS return codes, `usb0` existence, and device-side fallback markers remain unobserved. Device implementation is not classified as failed; the evidence is **descriptor/UDC composite observed, runtime log incomplete**.
