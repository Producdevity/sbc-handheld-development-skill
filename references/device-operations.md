# Device operations

Use capability probes, not assumptions. An SSH alias identifies a host, not its current CFW, device, storage layout, frontend state, or installed PortMaster version.

## Read-only discovery

Collect only what the task needs:

- `/etc/os-release`, kernel, architecture, libc, and ELF interpreter;
- device-tree compatible strings and PortMaster `device_info` output;
- mounted ROM roots and filesystem type;
- PortMaster location/version and active `control.txt`/CFW module;
- frontend, compositor, audio server, and application process tree;
- `/proc/bus/input/devices`, relevant `/sys/class/input` capabilities, and `/dev/uinput` availability;
- framebuffer/DRM nodes and installed capture utilities;
- application launcher, log, config, save, and installed binary hashes;
- `readelf`, `ldd`, debugger, tracing, and performance-tool availability.

Do not collect home directories, shell environments, SSH material, Wi-Fi profiles, tokens, account data, or full network addresses in a general probe. Sanitize serials, MAC addresses, and incidental identifiers before retaining evidence.

[probe_handheld.sh](../scripts/probe_handheld.sh) provides a conservative stdout-only baseline. Extend a project copy only when a task needs more evidence; do not turn the global probe into a dump of every file on the device.

Treat PortMaster's `device_info.txt` as executable shell, not a read-only data file. Inspect the installed version before sourcing it: current versions write a report under `$HOME`, and their SDL resolution probe depends on the active compositor environment. When its values are needed for diagnostics, use a temporary `HOME` and the frontend's measured SDL/Wayland environment. A plain SSH shell can otherwise return a fallback resolution that does not match the display.

## Frontend-owned launch

The normal proof path is:

```text
frontend selection -> firmware launcher -> PortMaster launcher -> application -> PortMaster cleanup -> frontend resume
```

Verify the process chain and the selected executable. Never infer success from the launcher process alone.

Prefer the frontend's own launch entry point over menu navigation: the
EmulationStation API on KNULLI, Batocera, ROCKNIX and AmberELEC; the content
loader on muOS; the PyUI command handoff on SpruceOS. Each CFW profile below
covers its entry point. Screen capture and injected keys are for end-to-end
menu checks, or for firmware without an entry point such as dArkOS FCAMOD.

### muOS

muOS launch and controller internals change between releases. Before launching,
navigating, or injecting input, read [the muOS profile](cfw/muos.md) and trace
the installed scripts. Do not reproduce a remembered request file, controller
setting, or handoff path from another version.

`mod_muOS.txt` records the foreground executable for some PortMaster integrations, but it is only one layer. Source PortMaster's active controls and module instead of reconstructing its SDL, audio, governor, and cleanup environment.

### KNULLI and Batocera-derived systems

Read [the KNULLI profile](cfw/knulli.md) for its measured frontend lifecycle,
SSH service, persistence boundary, and generated SDL environment. Batocera
derivatives share ancestry, not necessarily the same scripts or paths; inspect
the installed system rather than applying the KNULLI profile wholesale.

### ROCKNIX

ROCKNIX commonly runs EmulationStation under Sway. Its
[`emulationstation-next`](https://github.com/ROCKNIX/emulationstation-next/blob/f6c542872e3850c5f432929ead219547a897cd4a/es-app/src/services/HttpServerThread.cpp)
serves the same loopback `/launch` API as KNULLI; follow the KNULLI steps with
the installed ROM path (commonly `/storage/roms`). PortMaster's `mod_ROCKNIX.txt` calls `portmaster_sway_fullscreen.sh` when present; keep `pm_platform_helper` in the launcher rather than reproducing Sway rules.

Probe for the active screenshot helper and compositor socket. A framebuffer tool is not automatically valid for a Sway-composited application.

Measured on RG40XX-H, ROCKNIX 20260801 (kernel 7.0.11, Panfrost, Mesa 26.1.2):
- `GET /reloadgames` makes a newly copied port launchable.
- `grim` captured fullscreen GLES games with `XDG_RUNTIME_DIR=/var/run/0-runtime-dir WAYLAND_DISPLAY=wayland-1`.
- PortMaster's patcher waits for A twice before patching and once after it finishes. Ending the finished patcher's `love` process continues the launcher the same way.
- A is `BTN_EAST` on `H700 Gamepad` (`/dev/input/event3`) under PortMaster's mapping (`a:b1`). Writing one press to that node advanced the patcher.
- The H700 image ships Panfrost only: no `/usr/bin/gpudriver`, `/usr/lib/mali` or `mali_kbase` module (H700 `GRAPHIC_DRIVERS="panfrost"` in ROCKNIX's device options). Allwinner's Mali-G31 r20p0 libmali, as muOS and KNULLI ship it, is an fbdev build with no Wayland or GBM backend, so it cannot run under ROCKNIX's Sway. On SoCs that ship libmali too (RK3326, RK3566, RK3576, RK3588, S922X), `gpudriver --start` applies the `gpu.driver` setting at boot by swapping kernel modules and bind-mounting libraries, so a change needs a reboot. Ports read `/usr/bin/gpudriver` and name the driver they need in the README or a `pm_message`.
- On 20261101 (kernel 7.2.0, Mesa 26.2.4), `echo 1 > /sys/devices/platform/soc/1800000.gpu/profiling` (0 after boot) adds `drm-engine-{fragment,vertex-tiler}` (ns) and `drm-cycles-*` to `/proc/PID/fdinfo/FD` of each Panfrost client, Sway included. Queued jobs overlap, so the totals can exceed wall time: compare stages as ratios. Write 0 afterwards.
- On 20261101 a hard hang leaves no logs: `CONFIG_PSTORE_RAM` is off and the journal is RAM-only. Keep diagnostics in a flushed file under `/storage`.
- RG DS (RK3568: the chip's OTP, `od -A d -t x1 -N 4 /sys/bus/nvmem/devices/rockchip-otp0/nvmem`, reads `52 4b 35 68`; ROCKNIX builds it from its RK3566 image, so `/etc/os-release` says `HW_DEVICE="RK3566"`; 20261101) runs libmali (module `mali_kbase` from `mali-bifrost/`, kbase r54p2, userspace g29p1) under Sway. It has two 640x480 outputs: EmulationStation uses DSI-2 and DSI-1 stays powered off. `/storage/.config/sway/config` moves windows titled `Secondary`, `Sub`, `Bottom`, `Screen 2`, `GamePad` or `[w2]` to DSI-1 and powers it on, so a port opens its second screen by window title. Sway's socket is `/var/run/0-runtime-dir/sway-ipc.0.sock`.
- On RG DS an SDL window titled `Secondary` mapped to DSI-1, and Sway kept DSI-1 powered while that window existed. Sway lays the outputs side by side: DSI-2 at x 0-640, DSI-1 at x 640-1280. Each screen has its own Goodix touch panel (`0416:038f`), both on seat1, with calibration matrices `[0.5,0,0,0,1,0]` (DSI-2) and `[0.5,0,0.5,0,1,0]` (DSI-1). Events written to the DSI-1 panel's evdev node reached the SDL window on DSI-1 as finger events in that window's coordinates. `grim -o DSI-1` or `grim -o DSI-2`, in the environment used for `grim` above, captures one screen. Plain `grim` captures both as one 1280x480 image and fails while DSI-1 is off. A second window on its own GL context with swap interval 0 left the main screen's frame rate unchanged.
- On RG DS, libmali's Vulkan (`vulkaninfo`: API 1.3.303, driver g29p1) has only `VK_KHR_wayland_surface` and `VK_KHR_display` for presentation: no xcb or xlib surface, so an X11 client under Xwayland cannot present Vulkan with it. It advertises `VK_EXT_robustness2` (`nullDescriptor` true, `robustBufferAccess2` false), but null descriptors crash its shader compiler (see the Azahar notes in [the ROCKNIX profile](cfw/rocknix.md)). It also has geometry and tessellation shaders, transform feedback, `VK_EXT_image_drm_format_modifier` and dma-buf import; it lacks `VK_EXT_physical_device_drm`, `VK_EXT_depth_clip_enable`, `textureCompressionBC`, `depthClamp`, `fillModeNonSolid`, `shaderClipDistance` and `descriptorIndexing`. The image also ships Mesa's PanVK ICD; `gpudriver` bind-mounts `/dev/null` over the ICD JSON of the driver that is not selected. g29p1 is the newest Mali-G52 Linux build in Rockchip's mirror (`JeffyCN/mirrors`, branch `libmali-next`, checked 2026-11-26), and ROCKNIX's RK3566 package uses it; X11 builds (`x11-gbm`, `x11-wayland-gbm`) exist only for the older g24p0 on branch `libmali`. Mesa's PanVK enables `robustness2` and `nullDescriptor` only from arch 10 (Valhall), so Bifrost G31 and G52 have neither (Mesa main, `panvk_vX_physical_device.c`, checked 2026-11-26); gamescope requests `nullDescriptor` when it creates its Vulkan device (`rendervulkan.cpp`).
- ROCKNIX's RK3566 kernel config ([`devices/RK3566/linux/linux.aarch64.conf`](https://github.com/ROCKNIX/distribution/blob/cefc14339a4ae18c02bb69888f27835e50664b60/projects/ROCKNIX/devices/RK3566/linux/linux.aarch64.conf), 20261101, kernel 7.2.11 on the RG DS) has `CONFIG_USER_NS`, `CONFIG_KEXEC`, `CONFIG_HID_STEAM` and `CONFIG_USBIP_CORE` off, so unprivileged bubblewrap sandboxes (Steam's pressure-vessel, Flatpak) cannot start and kexec is unavailable. The H700 config at the same commit has `CONFIG_USER_NS` on and `CONFIG_HIDRAW`/`CONFIG_UHID` off. The RG DS boots from the SD card through `/flash/extlinux/extlinux.conf` (FDT `rk3568-anbernic-rg-ds.dtb`, `console=ttyS2,1500000`); both the eMMC and the SD card carry an `RKNS` loader at sector 64.
- RG DS boots a non-ROCKNIX rootfs (Arch Linux ARM, measured 2026-11-26) from a GPT card with sectors 64-32767 of ROCKNIX's `RK3566 Specific` 20261101 image, an `extlinux.conf` naming the device tree, and no initramfs (`root=PARTUUID=...`), on kernel.org 7.2.11 with that release's RK3566 patches, config, device tree and `panel-generic-dsi`. The SD card is `mmcblk1`, the eMMC `mmcblk0`. `panfrost` binds `fde60000.gpu` with no device tree change (`mali-g52 id 0x7402`, render-only `card1` and `renderD128`); `rockchip-drm` is `card0` with `DSI-1` and `DSI-2` connected. systemd-repart (Arch Linux ARM, 2026-11) discards GPT free space when it grows a partition (`Successfully discarded gap at beginning of disk`): with `first-lba` below 32768 it erased the SD card's loader at sectors 64-32767 to `0xff` on first boot, and the next boot fell through to Android on the eMMC. Set the GPT's first usable LBA to the first partition's start (32768) so the loader is outside it.
- With that rootfs (Mesa 26.3.1, gamescope 3.17.0, measured 2026-11-26), PanVK offers the G52 (arch 7) only with `PAN_I_WANT_A_BROKEN_VULKAN_DRIVER=1`, and has no memory type that is both `HOST_COHERENT` and `HOST_CACHED`. Bifrost's uniform buffer descriptor counts 16-byte entries in 12 bits (`src/panfrost/genxml/v7.xml`, Mesa 26.3.1), and the release build does not mask the value: gamescope's `VK_WHOLE_SIZE` bind of its 8 MiB upload buffer composited black frames until the range was capped. A CPU capture of the primary plane reads the live buffer, so pause the client first or a moving picture shows bands from several frames.
- Same rootfs (2026-11-26): `rockchip-drm` reports `DRM_CAP_SYNCOBJ` 0; the Panfrost nodes report syncobjs but no timeline syncobjs. On DSI-2, gamescope's client buffer (AFBC `XR24`) scans out directly from `Cluster1-win0`, scaled by the display; the `Smart1-win0` primary takes no AFBC. Stock gamescope 3.17.0 keeps a transparent full-screen overlay layer in DRM sessions, which this stack rejects, so every frame is composited (fullscreen `glxgears` about 20 fps with the GPU on `simple_ondemand`, 60 fps without the layer). liftoff logs the rejection once and then caches it; raise `log_liftoff` and `log_drm` to `debug` with `gamescopectl` before the client starts. A client using AFBC scanout cannot be read by a CPU plane capture.
- Same rootfs: the touch panel of DSI-2 is `platform-fe5c0000.i2c`, DSI-1's is `platform-fe5e0000.i2c` (ROCKNIX's calibration udev script with the Sway layout above). gamescope maps every I2C touchscreen to the screen it drives, so both panels act on it; udev `LIBINPUT_IGNORE_DEVICE=1` on the other panel's `ID_PATH` stops that and leaves its evdev node readable. Events written to a panel's evdev node reach X clients in gamescope with exact coordinates. gamescope starts Xwayland with `-noTouchPointerEmulation`: in passthrough mode a core-only X11 client gets nothing unless `--xwayland-force-touch-pointer-emulation` is set.
- Same rootfs (2026-11-26): VOP2 `video_port0` (DSI-1) and `video_port1` (DSI-2) each have a primary of their own (`Smart0`, `Smart1`), and the `Cluster0`/`Cluster1` planes take only AFBC. gamescope's DRM master fd could lease DSI-1's connector and CRTC with `Smart0` and `Cluster0` to itself: both panels then ran a 640x480 client at about 60 fps, each on direct scanout from a Cluster plane (CPU-composited or linear buffers on the leased side were not tested).
- Same rootfs (2026-11-26): killing a rendering PanVK client can log `panfrost ... Unhandled Page fault` (`TRANSLATION_FAULT_3`) in that client's address space. PanVK's JM submit leaves device-wide buffers (shader descriptor and shader code pools among them) out of `bo_handles`; on file close, kernel 7.2.11 releases handles before it stops jobs and keeps only listed buffers mapped. 40 `vkcube` kills under gamescope with forced composition: 6 and 8 faults, 0 with an `LD_PRELOAD` shim listing every live buffer. No GPU reset or job timeout in the log. To find a faulting buffer, enable dynamic debug on `panfrost_mmu_unmap` and `panfrost_mmu_as_get` and count faults from the journal (the lines wrap `dmesg`).
- gamescope 3.17.0: `gamescopectl screenshot <path> <type>` sends gamescope only the path, so the capture is always the default `base_plane_only` type and never shows Steam overlays (checked on the DuoDeck RG DS, 2026-11-26). For every layer, set the root property `GAMESCOPECTRL_DEBUG_REQUEST_SCREENSHOT` (CARDINAL) to 3 on gamescope's first X server; it writes `/tmp/gamescope.png` and deletes the property when done.
- DuoDeck RG DS (Mesa 26.3.1, gamescope 3.17.0, 2026-11-26): the Panfrost `profiling` switch is `/sys/bus/platform/devices/fde60000.gpu/profiling`; with it on, gamescope's composite shows as `vertex-tiler` (compute) time on its own fd. PanVK offers no timestamp queries, so gamescope's `log_composite_timing debug` only logs `queue family 0 has no timestamp support`. `/sys/kernel/debug/dri/1/gems` lists each client's buffers with Mesa's labels (format, extent, modifier), which shows a game's render-target sizes without touching it. On this panel the root property `GAMESCOPE_COLOR_MANAGEMENT_DISABLE` = 1 (CARDINAL, first X server) changed no captured pixel and cut gamescope's two-layer composite from 35% to 22% of GPU time. `SteamClient.Apps.SetAppResolutionOverride(appid, "480x360")` (CDP, SharedJSContext) gave a Proton game a 480x360 window at its next `RunGame`; its AFBC buffer stayed on `Cluster1` with the display scaling it ("Default" restores it). gamescope runs as `gamescope-wl` (`pgrep -x gamescope` finds nothing). With `GAMESCOPE_LIFTOFF_CACHE_DISABLE=1` and `gamescopectl log_liftoff debug`, libliftoff logs each plane it tried per frame; layers whose format or modifier a plane lacks are skipped without a kernel test commit. Steam's X server allocates its window buffers AFBC, which only the RK3568 `Cluster` planes scan out. `PAN_MESA_DEBUG=noafbc` on that Xwayland (via a `WLR_XWAYLAND` wrapper) stops Steam signing in: its AFBC DRI3 buffers fail to import (X error 11). Proton 11.0 ARM64 there: DXVK rejects the Mali-G52 (no `fillModeNonSolid`), so Proton's launcher gamepad helper xalia gets no display from DXGI and exits (`No displays available` in a `PROTON_LOG=1` log); with `PROTON_USE_WINED3D=1` it stays running and the D-pad moves its cursor in the Hotline Miami launcher.
- RG DS, ROCKNIX 20261214 (2026-12-18): `gpudriver panfrost` or `gpudriver libmali` only stores `gpu.driver`; `/usr/lib/autostart/common/003-gpudriver` loads it at the next boot. `gpudriver` with no argument prints the stored driver, and stores `libmali` when none is set. `lsmod` shows the loaded one (`panfrost` or `mali_kbase`). The compositor is KWin (`kwin_wayland`); `sway`, `swaymsg` and `grim` are not installed. `kwin-screenshot --screen DSI-1 FILE` (or `DSI-2`) saves one screen as a 640x480 PNG through KWin's D-Bus screenshot API and works from a plain SSH shell; without `--screen` it saves only the active window.
- RG DS sleep (`s2idle`, kernel 7.2.11 with ROCKNIX's device tree, 2026-12-10): only the PMIC and lid nodes have `wakeup-source`, so gamepad buttons do not wake it; adding the property to the `gpio-keys-control` buttons does. The `rk805-pwrkey` wakeup count stays 0 by design; count presses from `rk805_pwrkey_fall` in `/proc/interrupts`.
- Boot restores the volume from `audio.volume` in `/storage/.config/system/configs/system.cfg` (`/usr/lib/autostart/common/050-audio`); `wpctl set-volume` alone does not persist. Record and restore both. Check `amixer sget Master` and `wpctl get-volume @DEFAULT_AUDIO_SINK@` for a mute flag when a port is silent; a system mute also persisted across reboots.

### SpruceOS on Miyoo Flip

Read [the SpruceOS Miyoo Flip profile](cfw/spruce.md) for its PyUI lifecycle,
SSH behavior, capture limitations, and frontend input adapter. Do not apply it
to CrossMix or a Miyoo Mini Flip.

### AmberELEC

Read [the AmberELEC profile](cfw/amberelec.md) for its SSH persistence,
`emustation.service` lifecycle, measured R36S/RG351MP identity mismatch, and
RK3326 controller profile.

### ArkOS, dArkOS, dArkOSRE, and other CFWs

Treat these as separate targets. PortMaster ships distinct modules because audio, GPU, privilege, tty, frontend, and filesystem behavior differ. Do not merge dArkOS variants or infer ArkOS behavior from them. When no supported remote-launch API is proven, use visible frontend navigation or ask the user to launch the item.

For dArkOS, read [the dArkOS profile](cfw/darkos.md). It covers firmware identity, the EmulationStation service, PortMaster versions, RK3326 input and audio controls. Verify those details on the installed image; do not apply them to another ArkOS variant by name alone.

For ROCKNIX, read [the ROCKNIX profile](cfw/rocknix.md) for InputPlumber stick centring, persistent units, stopping standalone emulators and profiling Azahar.

## Capture selection

Choose the method that captures the application actually being tested:

1. firmware-native screenshot helper;
2. compositor-native capture, such as `grim` under Sway;
3. `fbgrab` for a live fbdev target;
4. `ffmpeg` with its `fbdev` input when the framebuffer is readable (not on
   [RK3326 4.4 kernels](cfw/darkos.md#capture), where mapping it can crash the kernel);
5. a CFW-specific framebuffer helper with its required library environment;
6. application-owned readback only for renderer diagnostics.

Verify that the output exists, is non-empty, has current timestamps, and depicts the intended state. A black image may mean a blank framebuffer while another plane or compositor contains the game.

Framebuffer alpha bytes are not necessarily meaningful transparency. Some
`fbgrab` builds write them into the PNG alpha channel as zero or low values,
making a valid capture appear transparent. The shared capture helper converts
every 8-bit RGB/RGBA PNG to opaque RGB with host-side Python before returning it.
For captures acquired through another path, run `scripts/normalize_png.py`
before showing or publishing them. Discard the unused alpha; compositing onto
a background would darken the original pixels. Inspect the normalized image
and show it with an absolute-path Markdown image embed.

Treat capture-process completion and image validity as separate checks. An
FFmpeg single-frame capture can write a complete PNG before the process exits.
Use a bounded timeout and a unique output path; verify decoding and freshness
before accepting or rejecting the image.

For repeated diagnostics on a proven live fbdev source, a read-only copy of
the active framebuffer page followed by host-side encoding avoids probe and
encoder overhead. Check dimensions, pixel layout, stride and mapping bounds,
and verify that the active page offset stayed unchanged during the copy.
This is not a substitute for identifying the active compositor or DRM plane.

An immediate black capture can also be a normal startup frame. If the process chain is healthy, take a short bounded series of delayed captures before changing launch or capture methods. Record each timestamp; do not silently discard the early frame.

The available method changes by firmware version. `fbgrab` worked on specific muOS and KNULLI H700 builds; on an RG35XX-SP muOS build it captured the frontend but only black for a fullscreen GLES game, so use an in-app capture there. Older muOS builds exposed PNG capture as `mufbset -g`, while current builds may use the same name only for display-mode configuration. Check the installed command's help before using `-g`. ROCKNIX uses Sway-aware handling. SpruceOS on Miyoo Flip provides a KMS/FFmpeg screenshot helper.

[`capture_screen.sh`](../scripts/capture_screen.sh) wraps the measured fbdev methods and Sway/`grim` for host-side use:

```sh
capture_screen.sh HOST evidence/current.png
```

It uses `mufbset` only when the installed command advertises `-g`. For Sway it reads `XDG_RUNTIME_DIR` and `WAYLAND_DISPLAY` only from a running compositor or EmulationStation process and verifies the socket before invoking `grim`. It does not enable ROCKNIX's optional screenshot service or claim to support every compositor.

## Logs and process evidence

- Prefer the port's `log.txt` or application-owned log.
- Capture the frontend-to-app process tree with timestamps.
- Record exit status and confirm frontend restoration.
- Use `journalctl` only for the relevant unit/time window.
- Bound `strace`, `perf`, packet capture, and verbose logs by duration and file size.
- Never enable per-frame or per-packet logging for a long run unless sampling is the experiment.

For short performance runs, record the process and thread IDs before sampling. `/proc/PID/task/*/stat`, `/proc/PID/status`, and `/proc/PID/smaps_rollup` are widely available, but their fields and permissions still need probing. In `stat`, the name in parentheses may contain spaces; split after the last `)` before counting fields (per-thread `majflt` and CPU time come from there). Frame timing may come from a renderer swap hook, application instrumentation, or timestamped captures; record which clock and layer produced it.

## Safe deployment

Before copying:

1. identify the exact target root and existing installation;
2. compare local and installed hashes;
3. identify user-owned configs, saves, APK/game data, credentials, and logs;
4. stage the new files beside the destination, except in folders the frontend scans for games;
5. replace only project-owned files;
6. verify hashes and permissions after installation, then remove staged copies and backups.

Frontends list files in their ROM and ports folders as entries: muOS showed a leftover `Party Board (Starlet).sh.prev` in `ROMS/Ports` as a second "Party Board" game. Keep launcher backups and staged copies outside those folders.

A test install must not link into a user's install. A BioShock test folder that symlinked the installed binary and game data ran from the installed folder, because the loader resolves its root from the real path of its executable. It loaded and rewrote the user's working save. Copy the files, or set the root explicitly. Before the first launch, confirm from a log line that saves and config resolve inside the test folder.

[`hash_tree.py`](../scripts/hash_tree.py) creates a sorted SHA-256 manifest that includes files, directories, and symlinks:

```sh
python3 hash_tree.py /path/to/data --output before.json
python3 hash_tree.py /path/to/data --compare before.json
```

Use it to prove which files changed during setup or an update. Keep a separate backup for file contents, ownership, permissions, and extended attributes.

Stopping a test app: SDL turns SIGTERM into a quit event, and a stalled
shutdown keeps the process alive until its own exit path. Send TERM, wait about
15 s, then KILL; harness steps that wait for the process to go must do the same.
Over SSH, `pgrep -f` or `ps | grep` patterns also match the remote shell's own
command line, including paths in it, so a kill loop can end its own session:
use a bracket pattern (`[n]ame`) whose text appears nowhere else in the command.
Do not edit a shell script while a running `sh` reads it; write a new file.

Use existing task authorization for scoped test-app stops and frontend
restoration. Removing installations, resetting user/setup state, touching
unrelated processes or changing firmware needs separate authorization when
outside that scope. Keep temporary tools under the target's `/tmp` or the
app's directory; system-package installation follows the skill's authorization
rules. On many CFWs `/tmp` is RAM-backed tmpfs: keep only small helpers there,
remove test binaries and fixtures after use, and record `MemAvailable` before
memory-sensitive runs so leftover files cannot skew them.

Verifying a flashed SD card on a Mac (macOS 27.0, 2026-11-26): macOS mounts a
new FAT partition as soon as `dd` closes the disk and changes it (FAT header,
`.fseventsd`, `.Spotlight-V100`), so a whole-image read-back fails. Compare the
raw bytes outside that partition and check its files by checksum after mounting.
