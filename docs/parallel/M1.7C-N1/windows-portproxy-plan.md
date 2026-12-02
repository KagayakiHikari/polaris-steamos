# M1.7C-N1 — Windows portproxy scripts

setup-nfs-portproxy.ps1 and remove-nfs-portproxy.ps1 are in artifacts/M1.7C-N1/host/.

The listener is TCP 192.168.7.1:2049 only. Its destination is Ubuntu-24.04's current WSL2 IPv4:2049 from hostname -I. Setup first checks the NCM address-ownership marker, active listen address, IP Helper service state, dynamic WSL IP, and all v4-to-v4/v6 bindings at the same endpoint. It refuses any pre-existing endpoint instead of rewriting it. Teardown requires the exact saved WSL IPv4 and verifies the live mapping before deleting it.

Both scripts are dry-run by default. Only an explicit later -Apply can mutate portproxy state; the script will not start IP Helper, enable forwarding globally, bind 0.0.0.0, reset portproxy, or change another listener. Neither script was executed.

The parser treats a `netsh interface portproxy dump` row without an explicit `protocol=` token as TCP, matching Microsoft's documented limitation that portproxy supports TCP only. If the field is present, it is parsed and must still match the owned TCP mapping before teardown.

Microsoft's WSL networking guidance documents WSL2's distinct virtual IPv4 and portproxy forwarding; the current WSL IP can change across restarts, hence runtime resolution and explicit teardown/recreation are required.
