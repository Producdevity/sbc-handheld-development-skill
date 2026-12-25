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

Treat PortMaster's `device_info.txt` as executable shell, not a read-only data file. Inspect the installed version before sourcing it: versions up to 0.1.15 write a report under `$HOME`, 0.2.x writes and reuses `device_info_<CFW>_<device>.env` in the PortMaster folder, and their SDL resolution probe depends on the active compositor environment. When its values are needed for diagnostics, run a temporary copy with `HOME` and `controlfolder` set to temporary folders and the frontend's measured SDL/Wayland environment. A plain SSH shell can otherwise return a fallback resolution that does not match the display.

## Frontend-owned launch

The normal proof path is:

```text
frontend selection -> firmware launcher -> PortMaster launcher -> application -> PortMaster cleanup -> frontend resume
```

Verify the process chain and the selected executable. Never infer success from the launcher process alone.

Prefer the frontend's own launch entry point over menu navigation. Screen capture and
injected keys are for end-to-end menu checks, or for firmware without an entry point.

| Firmware | Launch entry point |
|---|---|
| [muOS](cfw/muos.md#launch) | content loader; request files differ between releases |
| [KNULLI, Batocera](cfw/knulli.md#frontend-owned-launch) | EmulationStation HTTP API |
| [ROCKNIX](cfw/rocknix.md#launch-and-capture) | the same API, ROMs under `/storage/roms` |
| [AmberELEC](cfw/amberelec.md#launch) | EmulationStation HTTP API in HTTP-enabled builds |
| [SpruceOS](cfw/spruce.md#remote-pyui-handoff) | PyUI command handoff |
| [dArkOS](cfw/darkos.md#launch) | none verified: use the normal frontend |

ArkOS, dArkOS, dArkOSRE and other firmware are separate targets. PortMaster ships distinct
modules because audio, GPU, privilege, tty, frontend and filesystem behavior differ. Where no
launch entry point is proven, use visible frontend navigation or ask the user to launch the
item.

PortMaster's `mod_<CFW>.txt` is only one layer. Source PortMaster's active controls and module
instead of reconstructing its SDL, audio, governor and cleanup environment.

## Capture selection

Choose the method that captures the application actually being tested:

1. firmware-native screenshot helper;
2. compositor-native capture, such as `grim` under Sway;
3. `fbgrab` for a live fbdev target;
4. `ffmpeg` with its `fbdev` input when the framebuffer is readable;
5. a CFW-specific framebuffer helper with its required library environment;
6. application-owned readback only for renderer diagnostics.

Items 3 and 4 map `/dev/fb0`, which can crash
[RK3326 4.4 kernels](soc/rk3326.md#capture) during a launch or exit. Use
[`kms_shot.py`](../scripts/kms_shot.py) there. AmberELEC allows `fbgrab` outside launch and
exit.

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

The available method changes by firmware version; see the CFW page. muOS 2606.0 has PNG capture as `mufbset -g`; older builds may use the same name only for display-mode configuration. Check the installed command's help before using `-g`.

[`capture_screen.sh`](../scripts/capture_screen.sh) wraps the measured fbdev methods and Sway/`grim` for host-side use:

```sh
capture_screen.sh HOST evidence/current.png
```

It uses `mufbset` only when the installed command advertises `-g`. For Sway it reads `XDG_RUNTIME_DIR` and `WAYLAND_DISPLAY` only from a running compositor or EmulationStation process and verifies the socket before invoking `grim`. It refuses fbdev capture on RK3326 4.4 kernels other than AmberELEC's. It does not enable ROCKNIX's optional screenshot service or claim to support every compositor.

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
