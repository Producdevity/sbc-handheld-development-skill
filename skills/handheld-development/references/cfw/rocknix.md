# ROCKNIX device notes

Measured on an Anbernic RG DS (RK3568), ROCKNIX `next` build `cefc1433` (2026-11-01).

## Stick centre

The built-in controls reach applications only through InputPlumber's virtual
DualSense (054c:0ce6); the `adc-joystick` source node moves to
`/dev/inputplumber/sources/`. ROCKNIX has no per-unit stick calibration. The
kernel driver reports raw ADC values against the device tree's `abs-range`
(15..940 on the RG DS), and InputPlumber centres each axis at that range's
midpoint, read once when it opens the source. A stick resting off that midpoint
is slower on one side in every application.

`EVIOCSABS` on the source node changes the range; restart InputPlumber
afterwards. Measure each axis's travel by rotating the stick; nominal limits
need not match it (one RG DS right stick: vertical travel 31..850, rest 533). Use
`rest ± s`, with `s` slightly under the distance from rest to the nearer
measured end. For an inverted
axis (`abs-range` high..low), the driver flips raw values against the current
absinfo `min + max`. Centre that axis on `old min + old max - reported rest`.
`EVIOCGABS` polling of the source reports current values while InputPlumber
holds it.

Units in `/storage/.config/system.d` persist, and `systemctl enable` links them
there. A oneshot ordered `Before=inputplumber.service` can apply ranges at boot.

## Standalone emulators (Azahar)

Measured on the same RG DS, Azahar `219d743` as shipped by ROCKNIX:
- `GET /emukill` does nothing on ROCKNIX: EmulationStation runs `batocera-es-swissknife --emukill`, which the image does not ship.
- The quit hotkey (`/usr/bin/input_sense` `execute_kill`) sends the signal a launcher registered with `set_kill` (`-9 azahar` for Azahar); otherwise SIGTERM to the processes under `runemu.sh`. Running that same kill returns to EmulationStation.
- A `/launch` sent while a game runs is queued and starts when that game exits.
- The kernel has no uprobe/kprobe events, so `perf probe` fails. `perf record -p` works; samples in JIT code report as `[JIT] tid N`.
- Azahar's status bar shows speed, FPS and frame time only when `fullscreen=false` in `/storage/.config/azahar/qt-config.ini`; read it from a `grim` capture. Restore the file afterwards.
- GPU load: `/sys/kernel/debug/mali0/dvfs_utilization` reports cumulative `busy_time`/`idle_time` in ns; busy% is Δbusy / (Δbusy + Δidle) over the window. Read the clock from `/sys/class/devfreq/fde60000.gpu/cur_freq` (200–800 MHz).
- To test another emulator binary through the frontend, `mount --bind` it over `/usr/bin/azahar` (the root image is read-only) and launch normally; `umount /usr/bin/azahar` restores the stock binary.
- ROCKNIX and upstream release binaries are stripped. A symbol build of the shipped commit with ROCKNIX's three patches (`projects/ROCKNIX/packages/emulators/standalone/azahar-sa/patches/`) built in a `debian:trixie` arm64 container with `-g1` runs on the device's Qt 6.10 at stock speed.
- Upstream 2127.0 (`4a147c5`) needs ROCKNIX patch 0003 (Wayland surface release), or it aborts on an empty surface-format list. With 0003 it SIGSEGVs in libmali's shader compiler (`cmpbe_v2_compile_multiple_shaders`) from `GraphicsPipeline::Build` at Mario Kart 7 boot, with either shader generator and a clean Khronos validation log. The cause is the null descriptors Azahar uses since [#2545](https://github.com/azahar-emu/azahar/pull/2545): g29p1 advertises `nullDescriptor` but its compiler crashes on them. Not enabling `VK_EXT_robustness2` on ARM drivers up to g29p1 ([#2868](https://github.com/azahar-emu/azahar/pull/2868)) made Mario Kart 7, Super Mario 3D Land, Ocarina of Time 3D and Luigi's Mansion: Dark Moon run from an empty shader cache. Without that change, use `219d743` for measurements.
- Azahar ignores a `qt-config.ini` value while `<key>\default=true`; set `<key>\default=false` too, and confirm the value in `/var/log/azahar_log.txt`. `/usr/bin/start_azahar.sh` rewrites the keys it manages (including `async_shader_compilation`) from ES settings on every launch.
