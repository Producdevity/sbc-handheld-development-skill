# Devices

Find the device, then read its SoC page, its CFW page and its device page if it has one.

| Status | Meaning |
|---|---|
| verified | measured on the hardware with the listed builds |
| source | chip read from a device tree; nothing measured |
| reported | submitted by a user, not yet verified |

A status covers the listed builds only. Confirm the chip on the device with
`tr '\0' '\n' </proc/device-tree/compatible`.

## Verified

| Device | SoC | Measured firmware | Device page |
|---|---|---|---|
| Anbernic RG35XX-H | [H700](soc/h700.md) | [muOS](cfw/muos.md) 2508.4, 2606.0 | |
| Anbernic RG35XX-SP | [H700](soc/h700.md) | [muOS](cfw/muos.md) 2601.0 | |
| Anbernic RG40XX-H | [H700](soc/h700.md) | [KNULLI](cfw/knulli.md) Scarab 2026-05-11, [Batocera](cfw/knulli.md) 42, [ROCKNIX](cfw/rocknix.md) 20260801 and 20261101 | |
| Anbernic RG DS | [RK3568](soc/rk3566.md) | [ROCKNIX](cfw/rocknix.md) 20261101 and 20261214, [DuoDeck](cfw/duodeck.md) 2026-11/12 | [rg-ds](device/rg-ds.md) |
| Miyoo Flip | [RK3566](soc/rk3566.md) | [SpruceOS](cfw/spruce.md) 4.1.2 to 4.6.0 | [miyoo-flip](device/miyoo-flip.md) |
| R36S | [RK3326](soc/rk3326.md) | [AmberELEC](cfw/amberelec.md) prerelease-20250515, [dArkOS](cfw/darkos.md) | [r36s](device/r36s.md) |

## Source

| SoC | Devices |
|---|---|
| [H700](soc/h700.md) | Anbernic RG28XX, RG34XX, RG34XX-SP, RG35XX 2024, RG35XX Plus, RG35XX Pro, RG40XX-V, RG CubeXX, RG SP |
| [RK3326](soc/rk3326.md) | Anbernic RG351M, RG351V; BatleXP G350; GameForce Chi; GameKiddy GKD Pixel 2 (RK3326S); MagicX XU Mini M, XU10; ODROID-GO Advance, Super; Powkiddy RGB10, RGB10X, RGB20S; R33S; R36S EE clone |
| [RK3566](soc/rk3566.md) | Anbernic RG353P, RG353PS, RG353V, RG353VS, RG503, RG ARC-D, RG ARC-S; Powkiddy RGB10 Max 3, RGB20SX, RGB30, RK2023, X55 |
| [RK3568](soc/rk3566.md) | Anbernic RG DS Plus |

Device trees: [ROCKNIX](https://github.com/ROCKNIX/distribution/tree/0f1d94dfd7b871a1ba0ca9f3fe3f90e952739558/projects/ROCKNIX/devices),
[Linux 7.2 Rockchip](https://github.com/torvalds/linux/tree/v7.2/arch/arm64/boot/dts/rockchip).

## Reported

| Device | SoC | Firmware and build | What was run |
|---|---|---|---|

## Unlisted device or firmware

1. Run [`probe_handheld.sh`](../scripts/probe_handheld.sh) for a read-only baseline.
2. Match the chip with the `compatible` strings on the SoC pages. A matching SoC page covers
   the CPU, the GPU and its drivers. It does not cover screens, controls, paths or kernels.
3. Match the firmware with `/etc/os-release` and PortMaster's `CFW_NAME`. A matching CFW page
   covers the frontend, launch and storage. Recheck input codes and volume paths.
4. Treat everything else as unknown and measure it.
5. When the work is done, offer the user a drafted entry: see
   [Share a device](#share-a-device).

## Share a device

Draft a **reported** entry for the user from the probe output and what the work measured:

- a row under Reported: device, SoC, firmware and build, one line on what was run;
- a device page only for facts that differ from the SoC and CFW pages;
- leave out serials, MAC and network addresses, host names, accounts and personal paths.

Show the draft to the user. Open a pull request or issue only when they say so. The format is
in [CONTRIBUTING.md](https://github.com/Producdevity/sbc-handheld-development-skill/blob/master/CONTRIBUTING.md#report-a-device).
A maintainer moves an entry to Verified after repeating the measurements.
