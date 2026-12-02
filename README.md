# Polaris native ARM64 Linux gaming port

English · [简体中文](README.zh-CN.md)

This project brings up a native ARM64 Linux gaming environment on the Xiaomi Mi MIX 2S (Polaris, Snapdragon 845). The goal is to run Gamescope, x86-64 translation, Steam, and Proton. Steam Big Picture, Steam Input, and Proton games still need validation on the phone.

## Start here

- [Current validation baseline](docs/CURRENT_BASELINE.md) records what has been tested and the scope of each result.
- [Evidence index](docs/PROJECT_EVIDENCE_INDEX.md) points to experiments, failure records, and frozen artifacts.
- [Porting architecture](docs/PORTING_ARCHITECTURE.md) covers device support, dependency validation, builds, and evidence.
- [Polaris board profile](boards/polaris/profile.json) describes the hardware and known entry points. Older scripts do not read this reference profile automatically.
- [N37 Steam startup diagnosis](docs/N37_STEAM_R15_R16_BISECT_RESULTS_20261106.md) documents the USB disconnect during Steam startup.

Historical experiment reports are preserved in their original language, primarily Chinese. The [publication notes](PUBLICATION.md) describe what is included and identify the upstream revisions.

## Device operations

Follow [AGENTS.md](AGENTS.md). The default test setup boots from RAM, mounts the NFS root read-only, and writes temporary files under `/run`. Freeze and review artifacts before testing, change one variable at a time, and stop at the first failing step. Flashing, erasing, formatting, EDL, partition changes, and bootloader state changes require separate authorization.

Some historical experiments used persistent writes. Their records include file snapshots, diffs, and SHA-256 checksums. Original test artifacts are kept in the local archive.

## License

Original project content uses the [MIT license](LICENSE). The [Linux kernel changes](kernel/COPYING) and [Gamescope changes](gamescope/LICENSE) retain their upstream licenses.
