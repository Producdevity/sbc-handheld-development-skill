# ROCKNIX

| Measured on | Build |
|---|---|
| RG40XX-H ([H700](../soc/h700.md)) | 20260801 (kernel 7.0.11, Mesa 26.1.2), 20261101 (kernel 7.2.0, Mesa 26.2.4) |
| [RG DS](../device/rg-ds.md) ([RK3568](../soc/rk3566.md)) | 20261101 (`cefc1433`, kernel 7.2.11), 20261214 (`next` nightly, `19769260`, kernel 7.3.5) |

`/storage` is persistent and the root image is read-only. ROMs are commonly under
`/storage/roms`.

EmulationStation runs under Sway in releases up to 20261202. `next` replaced Sway
with KWin on 2026-12-05 ([#3682](https://github.com/ROCKNIX/distribution/pull/3682)),
so recheck every Sway, `grim` and socket detail below on later builds. 20261214 on the
RG DS runs KWin with no `sway`, `swaymsg` or `grim`; capture it with
[`kwin-screenshot`](../device/rg-ds.md#second-screen-on-rocknix-kwin-20261214).

## Launch and capture

- [`emulationstation-next`](https://github.com/ROCKNIX/emulationstation-next/blob/f6c542872e3850c5f432929ead219547a897cd4a/es-app/src/services/HttpServerThread.cpp)
  serves KNULLI's loopback API. Follow
  [the KNULLI steps](knulli.md#frontend-owned-launch) with the installed ROM path.
  `GET /reloadgames` makes a newly copied port launchable.
- A `/launch` sent while a game runs is queued and starts when that game exits (RG DS,
  20261101).
- `GET /emukill` does nothing: EmulationStation runs
  `batocera-es-swissknife --emukill`, which the image does not ship. The quit hotkey
  (`/usr/bin/input_sense` `execute_kill`) sends the signal a launcher registered with
  `set_kill` (`-9 azahar` for Azahar), otherwise SIGTERM to the processes under
  `runemu.sh`. Running that same kill returns to EmulationStation (RG DS,
  20261101).
- PortMaster's `mod_ROCKNIX.txt` calls `portmaster_sway_fullscreen.sh` when present.
  Keep `pm_platform_helper` in the launcher; do not reproduce Sway rules. Under KWin
  (20261214) the script does nothing.
- Capture fullscreen GLES games with `grim`, using
  `XDG_RUNTIME_DIR=/var/run/0-runtime-dir WAYLAND_DISPLAY=wayland-1`. Probe for the
  screenshot helper and compositor socket first; a framebuffer tool is not automatically valid for a composited application.
- `/usr/bin/paste` is not coreutils: it uploads its input to dpaste.com. Never pipe data
  to it; join lines with `tr` or `awk`.
- To test another emulator binary through the frontend, `mount --bind` it over the
  stock one (for example `/usr/bin/azahar`) and launch normally. `umount` restores the
  stock binary.

## Controls

On the RG40XX-H (20260801) the pad is `H700 Gamepad` (`/dev/input/event3`), and A is `BTN_EAST`
under PortMaster's mapping (`a:b1`). One press written to that node advances
PortMaster's patcher, which waits for A twice before patching and once after it
finishes. Ending the finished patcher's `love` process continues the launcher the same
way.

### Stick centre

On the RG DS the built-in controls reach applications only through InputPlumber's
virtual DualSense (054c:0ce6); the `adc-joystick` source node moves to
`/dev/inputplumber/sources/`. Up to 20261101 ROCKNIX has no per-unit stick calibration: the kernel
driver reports raw ADC values against the device tree's `abs-range` (15..940 on the
RG DS), and InputPlumber centres each axis at that range's midpoint, read once when
it opens the source. A stick resting off that midpoint is slower on one side in every
application.

From 20261202 InputPlumber's RG DS map sets `auto_center: true`: each axis is centred on
its value when InputPlumber opens the source, or on the midpoint if that value is more
than 25 % of half the range away.

`EVIOCSABS` on the source node changes the range; restart InputPlumber afterwards.

1. Measure each axis's travel by rotating the stick. Nominal limits need not match it
   (one RG DS right stick: vertical travel 31..850, rest 533).
2. Use `rest ± s`, with `s` slightly under the distance from rest to the nearer
   measured end.
3. For an inverted axis (`abs-range` high..low) the driver flips raw values against
   the current absinfo `min + max`. Centre that axis on
   `old min + old max - reported rest`.

`EVIOCGABS` polling of the source reports current values while InputPlumber holds it.

Units in `/storage/.config/system.d` persist, and `systemctl enable` links them there.
A oneshot ordered `Before=inputplumber.service` can apply ranges at boot.

## Audio

Boot restores the volume from `audio.volume` in
`/storage/.config/system/configs/system.cfg` (`/usr/lib/autostart/common/050-audio`);
`wpctl set-volume` alone does not persist. Record and restore both. When a port is
silent, check `amixer sget Master` and `wpctl get-volume @DEFAULT_AUDIO_SINK@` for a
mute flag; a system mute also persists across reboots.

## GPU driver

| SoC | Drivers in the image |
|---|---|
| H700 | Panfrost only; `next` images since 2026-12-11 also have libmali |
| RK3326, RK3566, RK3576, RK3588, S922X | libmali and Panfrost |

Where both ship, `gpudriver --start` applies the `gpu.driver` setting at boot by
swapping kernel modules and bind-mounting libraries, so a change needs a reboot. It
bind-mounts `/dev/null` over the Vulkan ICD JSON of the driver that is not selected;
the image also ships Mesa's PanVK ICD. Ports read `/usr/bin/gpudriver` and name the
driver they need in the README or a `pm_message`.

On the RG DS, 20261214 (2026-12-18):

- `gpudriver panfrost` or `gpudriver libmali` only stores `gpu.driver`;
  `/usr/lib/autostart/common/003-gpudriver` loads it at the next boot.
- `gpudriver` with no argument prints the stored driver, and stores `libmali` when none
  is set.
- `lsmod` shows the loaded driver: `panfrost` or `mali_kbase`.

## Kernel

| Option | RK3566 20261101 | H700, same commit |
|---|---|---|
| `CONFIG_USER_NS` | off: unprivileged bubblewrap sandboxes (Steam's pressure-vessel, Flatpak) cannot start | on |
| `CONFIG_KEXEC` | off | |
| `CONFIG_HID_STEAM`, `CONFIG_USBIP_CORE` | off | |
| `CONFIG_HIDRAW`, `CONFIG_UHID` | | off |
| uprobe/kprobe events | none on the RG DS: `perf probe` fails | |

Source: [`linux.aarch64.conf`](https://github.com/ROCKNIX/distribution/blob/cefc14339a4ae18c02bb69888f27835e50664b60/projects/ROCKNIX/devices/RK3566/linux/linux.aarch64.conf).

On the RG DS `perf record -p` works; samples in JIT code report as `[JIT] tid N`.

A hard hang leaves no logs on 20261101: `CONFIG_PSTORE_RAM` is off and the journal is
RAM-only. Keep diagnostics in a flushed file under `/storage`.

## Azahar

Measured on the RG DS with Azahar `219d743` (20261101); newer images ship 2127.x.

- The status bar shows speed, FPS and frame time only when `fullscreen=false` in
  `/storage/.config/azahar/qt-config.ini`. Read it from a `grim` capture, then restore
  the file.
- Azahar ignores a `qt-config.ini` value while `<key>\default=true`. Set
  `<key>\default=false` too, and confirm the value in `/var/log/azahar_log.txt`.
  `/usr/bin/start_azahar.sh` rewrites the keys it manages (including
  `async_shader_compilation`) from the EmulationStation settings on every launch.
- ROCKNIX and upstream release binaries are stripped. A symbol build of the shipped
  commit with ROCKNIX's patches
  (`projects/ROCKNIX/packages/emulators/standalone/azahar-sa/patches/`), built in a
  `debian:trixie` arm64 container with `-g1`, runs on the device's Qt 6.10 at stock
  speed.
- Upstream 2127.0 (`4a147c5`) needs ROCKNIX patch 0003 (Wayland surface release), or it
  aborts on an empty surface-format list. With 0003 it dies with SIGSEGV in libmali's
  shader compiler (`cmpbe_v2_compile_multiple_shaders`) from `GraphicsPipeline::Build`
  when Mario Kart 7 boots, with either shader generator and a clean Khronos validation
  log.
  - Cause: the null descriptors Azahar uses since
    [#2545](https://github.com/azahar-emu/azahar/pull/2545). g29p1 advertises
    `nullDescriptor`, but its compiler crashes on them.
  - Fix: do not enable `VK_EXT_robustness2` on ARM drivers up to g29p1
    ([#2868](https://github.com/azahar-emu/azahar/pull/2868)). Mario Kart 7, Super
    Mario 3D Land, Ocarina of Time 3D and Luigi's Mansion: Dark Moon then run from an
    empty shader cache. Without it, use `219d743` for measurements.
