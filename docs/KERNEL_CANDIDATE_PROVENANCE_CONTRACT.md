# Kernel candidate provenance gate

This is a review contract, not an implemented build service. Apply it to future board ports as well as Polaris. A kernel release string or Git HEAD alone does not identify a binary built from an uncommitted source snapshot.

## Required identity

Record the base commit, source archive hash, ordered patch hashes, final affected-file hashes, complete configuration hash, toolchain versions, build metadata, output hashes, and packing-tool identity. Preserve unsuccessful build attempts in separate output directories. Never build a new experiment over the authoritative frozen output.

Device identity belongs in a board manifest. Keep the kernel change, board DTB, firmware/module closure and initramfs identities separate. RAM boot permission does not authorize persistent storage writes.

## Baseline reconstruction

For an experiment that promises only a configuration change, first prove the source being built includes the accepted baseline's fixes. Check cumulative patches and actual source files; applying patches successfully does not establish that the source is identical to the accepted baseline. An old build directory may have been reused by later builds, so its directory name is not a version identifier.

Where frozen source identity cannot otherwise be established, rebuild a control with the original configuration and frozen compiler/build metadata, then compare its Image and compressed kernel hashes with the accepted artifact. If the control differs, identify the difference before packaging a device candidate. A mismatch is HOLD, not permission to assume equivalence.

## Experiment delta

Record the complete olddefconfig diff, including automatically selected Kconfig dependencies. Distinguish the intended control from its required dependency closure. For CFS bandwidth, enabling CFS_BANDWIDTH also selects GROUP_SCHED_BANDWIDTH; this must appear in the review rather than being described as a literally one-line configuration diff.

Check module ABI and closure against the candidate kernel. Matching release/vermagic alone is insufficient evidence of compatibility. Account explicitly for any rebuilt modules or changed ramdisk. Compare DTB, command line, header fields and ramdisk contents against the baseline; explain every difference. Preserve board-specific image size limits.

## Runtime acceptance

After artifact review, validate the existing boot, USB, systemd, battery and cooling baseline before the experiment. Prove the intended control works on the running kernel: for a CPU budget, read the actual workload cgroup's cpu.max and record worker membership, not only systemd's requested CPUQuota property. Missing or mismatched control must stop before workload launch.

Archive boot identity, raw observations, stop reason, workload status and restoration status. Building a candidate is host readiness; booting it is not acceptance; a completed bounded test is not a product-wide performance or safety certification.

## Polaris example discovered during N29

The stable N20 image reuses the N6-B5 compressed kernel, inherited from the B2/B3 cumulative patch, B4 diagnostic patch and B5 panel-order fix. The B5 panel driver is built in. The base commit's clean archive omits these patches. The N6-B4 output directory was also used for the B5 build, so its path name cannot prove a B4-only source state. N29 stopped the incomplete-source candidate build before any device boot and is establishing the control reconstruction gate.
