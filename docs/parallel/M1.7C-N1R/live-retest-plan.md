# M1.7C-N1R — future live retest boundary

This package is offline-only and has not been booted. Any live test requires a new explicit authorization and a fresh Fastboot preflight. The first live test must use one RAM-only `fastboot boot`, preserve D001/COM rescue, and stop if that channel is absent. Only after rescue identity is confirmed may the manual helper be invoked.

The retest must capture Windows parent and child PnP records, Compatible IDs if available, USB interface/descriptor evidence, and the two runtime logs. It must not modify Windows drivers, firewall, routes, portproxy, UFS, or persistent phone partitions.
