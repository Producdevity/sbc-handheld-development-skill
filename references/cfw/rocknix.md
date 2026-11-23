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
