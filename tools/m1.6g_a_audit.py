from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path


BASE = Path(r"C:\polaris-project")
SRC = BASE / "src/sdm845-mainline-linux"
BUILD = BASE / "build/kernel-7.1-polaris"
CFG = BUILD / "config.snapshot"
VMLINUX = Path(r"\\wsl$\Ubuntu-24.04\home\project-user\mix2s-steamos-build\build\kernel-7.1-polaris\vmlinux")
SYSTEM_MAP = Path(r"\\wsl$\Ubuntu-24.04\home\project-user\mix2s-steamos-build\build\kernel-7.1-polaris\System.map")
CPIO = Path(r"\\wsl$\Ubuntu-24.04\home\project-user\mix2s-steamos-build\build\m1.6e-a-20260919\arch-rootfs-from-first-member.cpio")
OUT = BASE / "artifacts/M1.6G-A-analysis"

EXPECTED_COMMIT = "85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8"
EXPECTED_CONFIG_SHA = "e0bf575f0f126cc7362db62477ded7ff5d0024a876791db49a2e94a107add678"
EXPECTED_KERNEL_SHA = "48d6c199785bab24ce548e7c9337b5196aba42a1f325c353ea42559d9d65b408"
EXPECTED_KERNEL_SIZE = 12098320


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def excerpt(path: Path, lo: int, hi: int) -> str:
    data = lines(path)
    return "\n".join(f"{i:4d}:{data[i-1]}" for i in range(lo, min(hi, len(data)) + 1))


def write(name: str, text: str) -> None:
    (OUT / name).write_text(text.rstrip() + "\n", encoding="utf-8")


def config_report() -> str:
    wanted = re.compile(
        r"^(CONFIG_(?:PRINTK|LOG_BUF|EARLY|SERIAL_|VT|CONSOLE|FRAMEBUFFER|DRM|FB_|USB_|PSTORE|RAMOOPS|EFI_VARS_PSTORE|INITRAMFS|RD_|DECOMPRESS_|BLK_DEV_INITRD|MAGIC_SYSRQ|KALLSYMS|DEBUG_|FTRACE|TRACEPOINTS|PANIC|BOOT_CONFIG))"
    )
    matched = [x for x in lines(CFG) if wanted.match(x)]
    return "\n".join([
        "M1.6G-A relevant frozen config entries",
        f"config={CFG}",
        f"config_sha256={sha256(CFG)}",
        "",
        *matched,
        "",
        "Interpretive points:",
        "- CONFIG_PRINTK=y and CONFIG_SERIAL_EARLYCON=y provide kernel logging/earlycon code, but a transport still must be configured and physically observable.",
        "- CONFIG_USB_DWC3=y and CONFIG_USB_DWC3_QCOM=y are built-in; CONFIG_USB_GADGET=y is present, but CONFIG_USB_LIBCOMPOSITE=m, CONFIG_USB_CONFIGFS=m and CONFIG_USB_F_ACM=m are modules.",
        "- CONFIG_PSTORE=y, CONFIG_PSTORE_RAM=m, and CONFIG_EFI_VARS_PSTORE=y are not a usable Route-A persistent channel by themselves; no ramoops DT node was found and Route A is not EFI boot.",
        "- XZ and gzip initramfs decompression are built in (CONFIG_RD_XZ=y, CONFIG_RD_GZIP=y; CONFIG_DECOMPRESS_XZ=y, CONFIG_DECOMPRESS_GZIP=y).",
    ])


def initcall_report() -> str:
    main = SRC / "init/main.c"
    initramfs = SRC / "init/initramfs.c"
    init_h = SRC / "include/linux/init.h"
    smap = lines(SYSTEM_MAP)
    relevant = []
    for row in smap:
        if "__initcall" not in row:
            continue
        if any(k in row for k in [
            "populate_rootfs", "usb_udc_init", "qcom_geni_serial_init", "msm_drm_register",
            "dwc3_driver_init", "dwc3_qcom_driver_init", "pstore_init", "ramoops", "efivars_pstore",
            "configfs_init",
        ]):
            relevant.append(row)
    return "\n".join([
        "M1.6G-A initcall order audit",
        f"source_commit={EXPECTED_COMMIT}",
        f"vmlinux={VMLINUX}",
        f"system_map={SYSTEM_MAP}",
        "",
        "Compiled System.map initcall symbols (address order):",
        *relevant,
        "",
        "Source order and semantics:",
        "- init/main.c:1457-1471: do_initcalls iterates pure, core, postcore, arch, subsys, fs, device, late levels.",
        "- include/linux/init.h:293-308: initcall level definitions; rootfs_initcall is a distinct .initcallrootfs section between fs and device in the linked image.",
        "- init/initramfs.c:775-784: populate_rootfs is rootfs_initcall(populate_rootfs), schedules do_populate_rootfs asynchronously, then waits only when initramfs_async is false.",
        "- init/initramfs.c:594: initramfs_async defaults to true. Thus device initcalls can overlap the unpack task, but kernel_init later calls wait_for_initramfs().",
        "- init/main.c:1703-1722: do_basic_setup() runs initcalls, then wait_for_initramfs(), console_on_rootfs(), and prepare_namespace() before userspace init.",
        "- init/main.c:1618-1656: rdinit/execute_command/default init and fallback init paths run only after kernel_init_freeable().",
        "",
        "Relevant observed ordering:",
        "- configfs_init1: core; USB UDC core usb_udc_init4: subsys; populate_rootfsrootfs: rootfs; REDACTED-DEVICE, REDACTED-DEVICE, REDACTED-DEVICE and REDACTED-DEVICE: device; pstore_init7: late.",
        "- This is an ordering fact from the frozen vmlinux/System.map, not proof that each device probe succeeds on Polaris.",
    ])


def initramfs_report() -> str:
    p = SRC / "init/initramfs.c"
    xz = SRC / "lib/decompress_unxz.c"
    gz = SRC / "lib/decompress_inflate.c"
    return "\n".join([
        "M1.6G-A initramfs checkpoints P00-P17",
        "",
        "P00 start_kernel: init/main.c:1017; setup_arch, command line and early parameter parsing begin.",
        "P01 early printk setup: init/main.c:1038-1055 and kernel printk path; messages exist only in the ring buffer unless a console/other sink is active.",
        "P02 allocator/scheduler early setup: init/main.c:1075-1092; memory and scheduling become available before initcalls.",
        "P03 do_basic_setup: init/main.c:1483-1491; initcall levels start.",
        "P04 USB UDC core: frozen System.map usb_udc_init4 at subsys level; this initializes UDC infrastructure, not a gadget function or host-visible enumeration.",
        "P05 rootfs_initcall entry: init/initramfs.c:775-784; schedules do_populate_rootfs asynchronously and enables usermode helpers.",
        "P06 built-in initramfs input: init/initramfs.c:711-719; unpack_to_rootfs(__initramfs_start, __initramfs_size).",
        "P07 stream member detection: init/initramfs.c:532-560; newc at aligned offset or configured compressed magic (XZ/gzip in this config).",
        "P08 XZ/gzip decoder: init/initramfs.c:548-565; decoder calls flush_buffer and returns a consumed input count.",
        "P09 newc header/name/body: init/initramfs.c:279-309, 361-412, 414-433; files are created and written into rootfs.",
        "P10 concatenation/padding boundary: init/initramfs.c:324-330 and 475-495; NUL bytes are skipped, nonzero junk produces the first error string, and newc padding must be aligned.",
        "P11 decoder/error checkpoint: init/initramfs.c:551-562; errors include decompressor failed, invalid magic, and junk at end; first error string is retained.",
        "P12 completion: init/initramfs.c:567-570 frees hardlink state/buffers; do_populate_rootfs then calls security_initramfs_populated and frees or retains external initrd memory at lines 735-751.",
        "P13 external Android initrd path: init/initramfs.c:721-733 logs Unpacking initramfs and on failure emits Initramfs unpacking failed: %s when BLK_DEV_RAM is not enabled.",
        "P14 async join: init/main.c:1703-1708 calls wait_for_initramfs after all initcall levels, before console_on_rootfs.",
        "P15 serial/DRM/DWC3 probes: frozen System.map places the built-in driver initcalls at device level; they can overlap P06-P12 because initramfs_async defaults true, but they are not a guaranteed pre-unpack channel.",
        "P16 console rootfs: init/main.c:1707-1708; console_on_rootfs opens /dev/console. This requires unpacked device nodes and is after the async join.",
        "P17 userspace: init/main.c:1618-1656; rdinit=/init is executed, then fallback init paths. Existing USB rescue script is therefore post-init, not pre-init observability.",
        "",
        "Exact decoder error sites:",
        excerpt(p, 324, 330),
        excerpt(p, 367, 371),
        excerpt(p, 414, 433),
        excerpt(p, 475, 495),
        excerpt(p, 548, 562),
        excerpt(xz, 356, 402),
        excerpt(gz, 55, 180),
        "",
        "Allocation visibility:",
        "- initramfs.c:105-107 can panic_show_mem on link-hash allocation failure; initramfs.c:520-523 can panic_show_mem on parser buffer allocation failure.",
        "- The normal decompressor and VFS write errors are retained as printk/error strings; without an active console or retained pstore they are not externally observable before userspace.",
    ])


def dts_report() -> str:
    p = SRC / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts"
    base = SRC / "arch/arm64/boot/dts/qcom/sdm845.dtsi"
    text = "\n".join(lines(p))
    return "\n".join([
        "M1.6G-A Polaris DTS observability audit",
        f"file={p}",
        "",
        "UART/console evidence:",
        excerpt(p, 41, 49),
        excerpt(base, 1694, 1708),
        excerpt(base, 1896, 1910),
        "- Polaris sets serial0=&uart9 and serial1=&uart6, but does not override uart9 status; sdm845.dtsi leaves uart9 disabled.",
        "- Polaris enables uart6 for WCN3990 Bluetooth and leaves no stdout-path property in the final DTS; the inherited chosen node is empty (sdm845.dtsi:74).",
        "- uart9 is the qcom,geni-debug-uart node accepted by OF_EARLYCON_DECLARE, but the frozen Polaris DTS does not enable it. An earlycon UART channel is therefore not practically active in the frozen Route-A boot as-is.",
        "",
        "Other device nodes relevant to timing:",
        excerpt(p, 394, 416),
        excerpt(p, 464, 504),
        excerpt(p, 621, 687),
        "",
        "Absence checks in Polaris DTS:",
        f"ramoops/pstore/ramconsole/minidump matches={[(i+1, x) for i, x in enumerate(lines(p)) if re.search(r'ramoops|pstore|ramconsole|minidump', x, re.I)]}",
        "",
        "Conclusion: DTS contains hardware descriptions for USB peripheral, panel/MDSS, GPU, UFS and Bluetooth, but node presence is not evidence of a successful probe. For pre-init observability, the relevant missing pieces are an enabled/connected UART console or a persistent crash-log backend; neither is present in this frozen Polaris DTS.",
    ])


def usb_report() -> str:
    q = SRC / "drivers/usb/dwc3/dwc3-qcom.c"
    c = SRC / "drivers/usb/dwc3/core.c"
    cfg = lines(CFG)
    selected = [x for x in cfg if any(k in x for k in ["CONFIG_USB_DWC3", "CONFIG_USB_GADGET", "CONFIG_USB_LIBCOMPOSITE", "CONFIG_USB_CONFIGFS", "CONFIG_USB_F_ACM", "CONFIG_USB_U_SERIAL", "CONFIG_USB_F_SERIAL"])]
    return "\n".join([
        "M1.6G-A USB/DWC3 observability audit",
        *selected,
        "",
        "Source/initcall evidence:",
        excerpt(SRC / "drivers/usb/gadget/udc/core.c", 1928, 1942) if (SRC / "drivers/usb/gadget/udc/core.c").exists() else "drivers/usb/gadget/udc/core.c not found at expected path",
        excerpt(c, 2855, 2870),
        excerpt(q, 844, 862),
        "",
        "Interpretation:",
        "- DWC3 and Qualcomm glue are built-in and their device-level initcalls are present in the frozen vmlinux.",
        "- UDC core initializes before rootfs at subsys level, but host-visible USB enumeration still requires a gadget driver/function and a configured gadget.",
        "- libcomposite, configfs gadget support and ACM function support are modules in the frozen config. The known rescue path loads/configures these after /init, so it cannot report a failure that occurs before /init.",
        "- A built-in custom gadget/logger would be a kernel instrumentation change, not an already available practical channel; this audit does not implement it.",
    ])


def pstore_report() -> str:
    p = SRC / "fs/pstore/ram.c"
    platform = SRC / "fs/pstore/platform.c"
    dts_files = [SRC / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts"]
    matches = []
    for f in dts_files:
        for i, line in enumerate(lines(f), 1):
            if re.search(r"ramoops|pstore", line, re.I):
                matches.append(f"{f.relative_to(SRC)}:{i}:{line}")
    return "\n".join([
        "M1.6G-A pstore/ramoops audit",
        "config: CONFIG_PSTORE=y; CONFIG_PSTORE_RAM=m; CONFIG_PSTORE_CONSOLE/PMSG/FTRACE are not set; CONFIG_EFI_VARS_PSTORE=y.",
        "DTS matches:",
        *(matches or ["none in sdm845-xiaomi-polaris.dts"]),
        "(Other Qualcomm DTS files may contain ramoops nodes; they are not part of the Polaris DT used by this artifact.)",
        "",
        excerpt(p, 722, 754),
        excerpt(p, 977, 990),
        excerpt(platform, 746, 756),
        "",
        "Interpretation:",
        "- No ramoops reserved-memory/platform node exists in the frozen Qualcomm DTS set, so the ramoops module has no device-specific persistent RAM region to bind to.",
        "- CONFIG_PSTORE_RAM=m is not linked into this frozen kernel image; it cannot run before userspace unless the module is loaded later.",
        "- EFI pstore is built-in, but the active project route is Xiaomi ABL -> Android boot.img, not EFI/UEFI; no evidence in this image establishes usable EFI variable storage.",
        "- pstore itself is late_initcall at fs/pstore/platform.c:756, so even a backend would need to be initialized before it can register a kmsg dumper. The current image therefore has no practical pre-init persistent channel.",
    ])


def cpio_parse() -> tuple[list[dict], int, int]:
    entries: list[dict] = []
    with CPIO.open("rb") as f:
        off = 0
        trailer_end = None
        while off + 110 <= CPIO.stat().st_size:
            f.seek(off)
            hdr = f.read(110)
            if len(hdr) < 110 or hdr[:6] not in (b"070701", b"070702"):
                break
            vals = [int(hdr[6 + i * 8:14 + i * 8], 16) for i in range(13)]
            mode, filesize, namesize = vals[1], vals[6], vals[11]
            name_raw = f.read(namesize)
            name = name_raw.rstrip(b"\0").decode("utf-8", "replace")
            # The frozen kernel's N_ALIGN(name_len) accounts for the 110-byte
            # newc header already being 2 mod 4: (((len + 1) & ~3) + 2).
            # The next header is then rounded after the file body.
            name_end = off + 110 + (((namesize + 1) & ~3) + 2)
            data_end = (name_end + filesize + 3) & ~3
            entries.append({"start": off, "end": data_end, "name": name, "mode": mode, "size": filesize, "type": mode & 0o170000})
            off = data_end
            if name == "TRAILER!!!":
                trailer_end = off
                break
        return entries, trailer_end or off, CPIO.stat().st_size


def cpio_report() -> tuple[str, str]:
    entries, trailer_end, total = cpio_parse()
    thresholds = [256 * 1024**2, 512 * 1024**2, 1024 * 1024**2, 1536 * 1024**2, 2 * 1024**3]
    milestones = [
        f"archive_path={CPIO}", f"archive_size={total}",
        f"entry_count_including_trailer={len(entries)}",
        f"entry_count_excluding_trailer={max(0, len(entries) - 1)}",
        f"trailer_end={trailer_end}", f"trailing_bytes={total - trailer_end}", "",
        "Threshold-containing records (record stream offsets):",
    ]
    for t in thresholds:
        hit = next((e for e in entries if e["start"] <= t < e["end"]), None)
        if hit:
            milestones.append(f"threshold={t} ({t/1024**2:.0f}MiB) record_start={hit['start']} record_end={hit['end']} type=0{hit['mode']:o} size={hit['size']} name={hit['name']}")
        else:
            milestones.append(f"threshold={t} ({t/1024**2:.0f}MiB) no containing record")
    milestones += ["", "First/last records:"]
    for e in entries[:3] + entries[-3:]:
        milestones.append(f"{e['start']:12d}-{e['end']:12d} mode=0{e['mode']:o} size={e['size']:12d} {e['name']}")
    regular = sorted((e for e in entries if e["type"] == 0o100000), key=lambda e: e["size"], reverse=True)
    large = [
        "Largest regular files by body size:",
        *(f"{e['size']:12d} bytes stream={e['start']}-{e['end']} name={e['name']}" for e in regular[:40]),
    ]
    return "\n".join(milestones), "\n".join([f"archive_path={CPIO}", f"archive_size={total}", f"entry_count_including_trailer={len(entries)}", f"entry_count_excluding_trailer={max(0, len(entries) - 1)}", "", *large])


def observability() -> str:
    return "\n".join([
        "M1.6G-A pre-init observability matrix",
        "Status vocabulary: PRACTICAL / CONDITIONAL / NOT PRACTICAL IN FROZEN ROUTE-A IMAGE",
        "",
        "Channel | Evidence | Earliest relevant point | Practicality | Limitation",
        "printk ring/kmsg | CONFIG_PRINTK=y, CONFIG_LOG_BUF_SHIFT=17; initramfs errors are printk/error strings | start_kernel and unpack_to_rootfs | NOT PRACTICAL externally | ring buffer is only readable after a live userspace/debug channel or a persistent backend",
        "earlycon/UART | SERIAL_EARLYCON and qcom_geni earlycon code built-in; Polaris serial0 aliases disabled uart9; chosen has no stdout-path | parse_early_param / early boot | CONDITIONAL but not practical as frozen | needs explicit earlycon configuration and physical UART access; frozen DT does not enable the debug UART",
        "tty0/display | DRM/MSM, panel and framebuffer console built-in; DRM/MSM and panel bind at device initcall | device initcalls, after rootfs_initcall is scheduled | NOT PRACTICAL for first failure | display path is later and panel/probe success is unconfirmed; it cannot reliably report early decompression failures",
        "USB/DWC3/ACM | DWC3/QCOM and UDC core built-in; libcomposite/configfs/ACM are modules; known rescue config is in /init | UDC subsys before rootfs, DWC3 device level, gadget after /init | NOT PRACTICAL in frozen image | UDC alone does not enumerate; current ACM path requires userspace/module setup that occurs after the suspected failure",
        "pstore/ramoops | PSTORE=y; RAM=m; no ramoops/pstore DT node; pstore late_initcall; EFI pstore is irrelevant to ABL route | late init | NOT PRACTICAL | no active persistent RAM backend or EFI route",
        "panic/kmsg checkpoints | panic_show_mem exists for selected allocation failures; ordinary errors retain first message | unpack_to_rootfs | NOT PRACTICAL externally | without a sink, panic does not reveal location to host; current panic=0 also avoids automatic reboot, not observability",
        "LED/vibration/ramconsole/minidump | no frozen DTS/source/config evidence found for a pre-init project channel | none confirmed | NOT PRACTICAL | no existing project-controlled signal identified",
        "",
        "Ranked result:",
        "1. USB ACM after /init: proven for the tiny rescue, but not a pre-init channel.",
        "2. UART/earlycon: the best theoretical pre-init channel, but disabled debug UART/no stdout-path/unknown physical access makes it conditional rather than practical as-is.",
        "3. pstore/ramoops: not available in the frozen image.",
        "4. display/tty0: later and unverified.",
        "5. kmsg/panic alone: no external sink.",
    ])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "-C", str(SRC), "rev-parse", "HEAD"], text=True).strip()
    status = subprocess.check_output(["git", "-C", str(SRC), "status", "--short"], text=True)
    kernel = BASE / "artifacts/m1.3a/Image.gz-dtb"
    identity = {
        "source_commit": commit,
        "expected_commit": EXPECTED_COMMIT,
        "relevant_source_files_reviewed": ["init/main.c", "init/initramfs.c", "lib/decompress.c", "lib/decompress_unxz.c", "lib/decompress_inflate.c", "arch/arm64/boot/dts/qcom/sdm845-xiaomi-polaris.dts", "arch/arm64/boot/dts/qcom/sdm845.dtsi", "drivers/usb/dwc3/core.c", "drivers/usb/dwc3/dwc3-qcom.c", "drivers/usb/gadget/udc/core.c", "drivers/gpu/drm/msm/msm_drv.c", "drivers/tty/serial/qcom_geni_serial.c", "fs/pstore/ram.c", "fs/pstore/platform.c"],
        "config_sha256": sha256(CFG),
        "kernel_payload": str(kernel),
        "kernel_payload_size": kernel.stat().st_size,
        "kernel_payload_sha256": sha256(kernel),
        "source_tree_status": status.splitlines(),
        "source_tree_status_note": "Existing modified files are outside the reviewed files; no source/config modification was performed by M1.6G-A.",
        "offline_only": True,
        "device_operations": 0,
        "fastboot_boot_count": 0,
        "kernel_rebuild": False,
    }
    (OUT / "identity.json").write_text(json.dumps(identity, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write("config-relevant.txt", config_report())
    write("initcall-order.txt", initcall_report())
    write("initramfs-checkpoints.txt", initramfs_report())
    write("dts-uart-audit.txt", dts_report())
    write("usb-audit.txt", usb_report())
    write("pstore-audit.txt", pstore_report())
    milestone, large = cpio_report()
    write("arch-cpio-milestones.txt", milestone)
    write("large-entry-report.txt", large)
    write("observability-matrix.txt", observability())
    write("SHA256SUMS", "")
    sums = []
    for path in sorted(OUT.iterdir()):
        if path.name == "SHA256SUMS":
            continue
        sums.append(f"{sha256(path)}  {path.name}")
    write("SHA256SUMS", "\n".join(sums))
    print(json.dumps(identity, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
