# N27 — Stage 7 speaker gate review for Steam/Proton sound

Date: 2026-10-06. Host-only evidence review of [N25 audio readiness](N25_AUDIO_STAGE7_READINESS_20261006.md) and the TAS probe candidate（本地归档）. No device, serial, NFS, firmware service, module, amplifier, PCM, or playback action was performed. The probe candidate and earlier reports remain unchanged.

## Gate decision

**Stage 7 remains NOT VERIFIED; the N25 TAS probe is HOLD. Steam/Proton game sound is therefore not established.** Existing results prove separate lower layers in separate boots. They do not prove a complete audio path in the current RAM-root boot, a speaker-facing ALSA PCM, or audible output from a game.

The next useful step is evidence closure before another device experiment: establish a board-specific safe TAS reset and supply sequence, and resolve the exact firmware provenance/license and calibration applicability. The present source set cannot justify enabling an amplifier or its suspected rails. If those points cannot be closed from a schematic, OEM documentation, or a known-working Polaris implementation, stop and report the missing board-level evidence rather than testing GPIOs or rails experimentally.

## What has actually passed

- **ADSP and Q6:** N14 reports scoped mapper/APR/Q6/DAI registration and a 60-second hold in boot `00000000-0000-4000-8000-000000000008`. N15 rebuilt ADSP→QRTR-SMD→mapper→Q6/DAI in its own boot `00000000-0000-4000-8000-00000000000a`. These are registration/transport results, not an AFE-to-speaker PCM data-flow test.
- **ALSA front end:** N15 registered the CPU-only MultiMedia1 card and playback/capture PCM character devices. No PCM was opened. Its DT has no speaker backend, codec, amplifier, or speaker route, so this does not provide a speaker-capable endpoint.
- **SLIMbus and WCD codec:** N17/N18 demonstrated NGD/controller behavior; N18 read WCD934x chip ID and created MFD children. N19 bound the WCD codec, registered seven DAIs and observed its IFD logical address in a 60-second hold. N19 explicitly had no sound card and loaded no Q6/machine-card modules. This is a codec-registration result, not a complete card or speaker path.
- **Candidate board route:** N25 readiness reconciles a source candidate for Q6 AFE `QUATERNARY_MI2S_RX` → `q6routing` → TAS2559 ASI1. The bridge comes from closed, unmerged Linux MR !35, checked against selected frozen B4 sources. It is not a tested machine link or an applied compatible patch.

The above evidence comes from different boots and component scopes. Do not combine it into a claim that ADSP→Q6→ALSA→TAS works as one chain.

## Blocking findings in the proposed TAS probe

The N25 overlay enables I2C5/SE5 and creates TAS2559/TAS2560 clients. That is active: the driver resets the parts, performs I2C/register operations, and requests firmware. The fail-closed module keeps `enable(true)` rejected and checks mute/gain readback, but its software mute state is reached only after reset and device communication. It does not make unknown power or reset behavior safe.

The current source evidence leaves these concrete items open:

1. **Board power and reset contract:** the DTS has TAS reset GPIOs 14/25, but no reviewed electrical polarity, measured effect, or safe sequence for this handset. The frozen TAS driver/DT has no regulator acquisition. Overlay rails GPIO31/32 are named and consumed as “Ultrasound Power”; no reviewed source connects them to this TAS pair or the loudspeaker. Do not toggle GPIO31/32 or infer they power the amp.
2. **Firmware identity and calibration:** the saved public `tas2559_uCDSP.bin` parses structurally, but is not established as the exact stock/historical package and redistribution licensing is unresolved. Static parsing does not prove hardware CRC acceptance or that the default program/configuration is calibrated for this device. Android calibration files are inventoried, but the frozen driver's need for them is not established.
3. **Backend compatibility:** no tested speaker machine card/DAI link exists. The Linux candidate fixup is 48 kHz, two-channel S16_LE; vendor configuration describes 48 kHz, two-channel S24_LE. The machine setup has unchecked `set_fmt` results in this path, while TAS does not implement `set_fmt` or `set_sysclk`. The actual selected parameters and clock/format contract remain unknown.
4. **Output acceptance:** no speaker PCM capability/accepted `hw_params`, bounded low-level playback, or physical audible-speaker confirmation is present. A successful muted TAS probe would only establish the driver's probe/readback scope; it would not pass this gate.

## Smallest next diagnostic

1. Close the safety and provenance questions offline using exact Polaris board documentation/source. Record reset polarity/effect, amp supply ownership and ordering, firmware bytes/source/license, and whether board calibration is required. Do not treat the 5 V overlay rails as TAS supplies without an explicit source.
2. If those checks produce a complete safe contract, have the root reviewer decide whether to authorize the already isolated **mute-only** probe in a fresh RAM boot. Before any load, recheck that boot's image, boot ID, kernel, active DT, and provider/module hashes; the R5 identity in N25 is archived evidence, not proof of a later boot. Keep the machine/backend and PCM absent for this probe; stop at the first firmware, I2C, reset, readiness, mute, or gain mismatch.
3. Only after probe safety and a board-specific backend are separately reviewed should a new one-variable candidate test card/backend registration and actual PCM capabilities. Playback is a later gate: require confirmed safe rails/reset/mute sequencing, agreed format/clock and level controls, a bounded low-level signal, and physical confirmation. Do not use a game launch as the first audio test.

For the Steam/Proton milestone, Stage 7 should be marked passed only after the Linux speaker PCM path is validated and audible output is confirmed at a controlled level. Then test Steam/Proton application routing separately; none of the reviewed audio artifacts records an end-to-end game audio run. The Steam gaming stages document is not evidence that stage-7 sound is available.

## Evidence references

- [N14 Q6 DAI result](N14_PD_MAPPER_Q6_DAI_RESULT_20261004.md): scoped Q6/DAI registration; explicitly no card/PCM/speaker.
- [N15 MultiMedia1 result](N15_Q6_MM1_PCM_CARD_RESULT_20261004.md): CPU-only front-end/PCM nodes; no playback or hardware backend.
- [N17 NGD result](N17_SLIMBUS_NGD_RESULT_20261004.md), [N18 WCD MFD result](N18_WCD934X_MFD_LIVE_RESULT_20261004.md), [N19 WCD codec result](N19_WCD934X_CODEC_RESULT_20261004.md): distinct controller/MFD/codec scopes and boot identities.
- [N25 stage-7 readiness](N25_AUDIO_STAGE7_READINESS_20261006.md): source reconciliation, unresolved DAI/clock/format/supply/firmware points, and hold decision.
- N25 probe candidate（本地归档）: exact overlay/module candidate, hashes, fail-closed behavior, and runtime hold.
- [Steam gaming stages 8–11](N25_STEAM_GAMING_STAGES_8_TO_11_20261006.md): later application/game integration scope; not a substitute for stage-7 speaker evidence.
