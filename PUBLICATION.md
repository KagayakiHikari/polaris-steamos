# Publication notes

English · [简体中文](PUBLICATION.zh-CN.md) · [Back to the README](README.md)

This repository contains documentation, configuration, tools, and selected source changes for the Xiaomi Mi MIX 2S (Polaris) port. Original test artifacts are kept in a local archive. Device addresses, boot identifiers, and local paths shown in the public records have been replaced with examples. Check paths and configuration before running historical scripts. Follow [AGENTS.md](AGENTS.md) for device writes.

The Linux kernel baseline is [sdm845-mainline/linux](https://gitlab.com/sdm845-mainline/linux) at commit `85f1df2a4ec71d7a91dd95a7a49f889d1595ffa8`. This repository includes changes from N6-B3, N6-B4, and N6-B5 and a historical B4 build configuration. A byte-for-byte rebuild of the frozen boot image has yet to be verified from these files.

The Gamescope change is based on [ValveSoftware/gamescope](https://github.com/ValveSoftware/gamescope) at commit `6867f509874f9bc52e12d6f4c4596cdf0d5be6b4`. Original project content uses the [MIT license](LICENSE). The [Linux kernel changes](kernel/COPYING) and [Gamescope changes](gamescope/LICENSE) retain their upstream licenses.
