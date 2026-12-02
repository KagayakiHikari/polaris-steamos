# M1.7C-N1 — Windows NCM to WSL2 NFSv4 topology

Intended flow:

Polaris usb0 192.168.7.2 → USB NCM → Windows NCM adapter 192.168.7.1 → TCP/2049 listener bound only to 192.168.7.1 → Windows portproxy → current Ubuntu-24.04 WSL2 IPv4:2049 → Linux NFSv4 server.

WSL2 NAT gives the distribution its own virtual IPv4; Microsoft documents forwarding to the WSL IP using netsh interface portproxy. The prepared script resolves hostname -I dynamically and refuses zero, multiple, loopback, or link-local candidates. It never binds 0.0.0.0, never overwrites an existing listener, checks that IP Helper is already running, and has exact-address teardown.

The current WSL kernel reports CONFIG_NFSD=m and CONFIG_NFSD_V4=y, and nfsd.ko exists for the running WSL kernel. The server userland tools rpc.nfsd, exportfs, and mount.nfs are absent; nfs-kernel-server is not installed. No package installation was performed. Host NFS activation therefore requires a separately approved package install and later service/export validation.

NFS client traffic is planned as NFSv4.1 over TCP 2049 only. This avoids an NFSv3 client path that depends on separate rpcbind/mountd client connections and dynamic auxiliary ports. The Windows listener is explicitly 192.168.7.1:2049; the WSL destination is the current WSL NAT IPv4 on port 2049.

Critical unresolved topology item: Windows portproxy creates a separate TCP leg. The source address and source port observed by the WSL server are not assumed to equal the phone address. They must be measured in a later approved live test before writing the exact export client /32 or deciding whether insecure is necessary.

Host scripts are preparation only. No Windows interface, route, firewall, IP Helper service, portproxy, WSL service, or package state was changed.
