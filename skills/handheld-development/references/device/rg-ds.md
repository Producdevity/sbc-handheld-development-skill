# Anbernic RG DS

[RK3568](../soc/rk3566.md), two 640x480 screens, each with its own touch panel.

## Screens and touch

| | DSI-2 (main) | DSI-1 (second) |
|---|---|---|
| Display controller | `video_port1` | `video_port0` |
| Touch panel (Goodix `0416:038f`, seat1) | `platform-fe5c0000.i2c` | `platform-fe5e0000.i2c` |
| Position in ROCKNIX's Sway | x 0-640 | x 640-1280 |
| Sway touch calibration | `[0.5,0,0,0,1,0]` | `[0.5,0,0.5,0,1,0]` |

On the Arch Linux ARM rootfs, `rockchip-drm` is `card0` with `DSI-1` and `DSI-2`.

## Second screen on ROCKNIX (Sway, 20261101)

- EmulationStation uses DSI-2, and DSI-1 stays powered off. Sway powers it on for a
  window titled `Secondary`, `Sub`, `Bottom`, `Screen 2`, `GamePad` or `[w2]`
  (`/storage/.config/sway/config`) and keeps it on while that window exists. A port
  opens its second screen by window title; SDL windows titled `Secondary` work.
- Sway's socket is `/var/run/0-runtime-dir/sway-ipc.0.sock`.
- Events written to the DSI-1 panel's evdev node reach the SDL window on DSI-1 as
  finger events in that window's coordinates.
- `grim -o DSI-1` or `grim -o DSI-2`, in
  [the ROCKNIX `grim` environment](../cfw/rocknix.md#launch-and-capture), captures
  one screen. Plain `grim` captures both as one 1280x480 image and fails while
  DSI-1 is off.
- A second window on its own GL context with swap interval 0 leaves the main
  screen's frame rate unchanged.

## Second screen on ROCKNIX (KWin, 20261214)

- The compositor is KWin (`kwin_wayland`); `sway`, `swaymsg` and `grim` are not
  installed.
- `kwin-screenshot --screen DSI-1 FILE` (or `DSI-2`) saves one screen as a 640x480 PNG
  through KWin's D-Bus screenshot API and works from a plain SSH shell. Without
  `--screen` it saves only the active window.

## Sleep

ROCKNIX 20261101 (kernel 7.2.11) sleeps in `s2idle`; 20261214 selects `deep`
(`/sys/power/mem_sleep`). On 20261101 only the PMIC and lid nodes have `wakeup-source`, so
gamepad buttons do not wake it; adding the property to the `gpio-keys-control` buttons does.
The `rk805-pwrkey` wakeup count stays 0 by design; count presses from `rk805_pwrkey_fall` in
`/proc/interrupts`.

## Controls

ROCKNIX passes the built-in controls through InputPlumber's virtual DualSense, and
the stick centre can be off: see [stick centre](../cfw/rocknix.md#stick-centre).

## Boot and other systems

- ROCKNIX boots from the SD card through `/flash/extlinux/extlinux.conf` (FDT
  `rk3568-anbernic-rg-ds.dtb`, `console=ttyS2,1500000`). The eMMC and the SD card
  both carry an `RKNS` loader at sector 64.
- A non-ROCKNIX rootfs (Arch Linux ARM, 2026-11-26) boots from a GPT card with
  sectors 64-32767 of ROCKNIX's `RK3566 Specific` 20261101 image, an
  `extlinux.conf` naming the device tree, and no initramfs (`root=PARTUUID=...`). Its
  kernel is kernel.org 7.2.11 with that release's RK3566 patches, config, device tree
  and `panel-generic-dsi`. There the SD card is `mmcblk1` and the eMMC `mmcblk0`; on any
  other system check with `lsblk` before writing.
- systemd-repart (Arch Linux ARM, 2026-11) discards GPT free space when it grows a
  partition (`Successfully discarded gap at beginning of disk`). With `first-lba`
  below 32768 it erases the SD card's loader at sectors 64-32767 to `0xff` on first
  boot, and the next boot falls through to Android on the eMMC. Set the GPT's first
  usable LBA to the first partition's start (32768), which leaves the loader outside
  it.

## Firmware

- [ROCKNIX](../cfw/rocknix.md), measured on 20261101 and 20261214.
- [DuoDeck](../cfw/duodeck.md), measured 2026-11-26 to 2026-12-07.
