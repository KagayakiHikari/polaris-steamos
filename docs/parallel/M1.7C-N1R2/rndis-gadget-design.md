# M1.7C-N1R2 gadget design

Default `/init` remains D001 ACM-only and loads only the proven ACM module
closure. It never loads RNDIS and never creates a network interface.

`/sbin/m1.7c-test-rndis` is manual-only. It loads `u_ether.ko` and
`usb_f_rndis.ko`, removes the D001 gadget, creates D004, and links:

```text
acm.usb0 -> functions/acm.usb0
rndis.usb0 -> functions/rndis.usb0
```

The fixed diagnostic MACs are:

```text
device: 02:00:00:00:00:03
host:   02:00:00:00:00:04
```

The planned device-side test address is `192.168.7.2/24`; it is commented in
the helper and is not executed during offline preparation.
