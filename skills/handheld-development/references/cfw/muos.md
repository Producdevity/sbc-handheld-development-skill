# muOS

| Measured on | Build |
|---|---|
| RG35XX-H ([H700](../soc/h700.md)) | 2508.4 (`BUILD_ID=a55cdbe8`), 2606.0 (2026-11-13; `BUILD_ID=db2a3bd0`, 2026-12-06) |
| RG35XX-SP ([H700](../soc/h700.md)) | 2601.0 Jacaranda |

muOS changes its launch files, controller settings and cleanup functions between
releases. Find the installed build in the tables below; for another build, trace it
first.

## Paths by build

| | 2508.4 | 2601.0 | 2606.0 |
|---|---|---|---|
| Launch request | `/tmp/rom_go` | `/tmp/rom_go` | `/run/muos/content` |
| Governor | `/tmp/gov_go` | `/tmp/gov_go` | `/run/muos/governor` |
| Control scheme | `/tmp/con_go` | `/tmp/con_go` | `/run/muos/controller` |
| Quit handshake | `/tmp/safe_quit` | `/tmp/safe_quit` | `/run/muos/safe_quit` |
| Content configs, below `/opt/muos/share/info/` | `core/<System>/<Name>.cfg` | `content/<System>/<Name>.cfg` | `content/<System>/<Name>.cfg` |
| Layout setting | `settings/advanced/swap` | `settings/advanced/swap` | `settings/remap/layout` |
| External launcher | `ext-general.sh` | `ext-general.sh` | |

On 2606.0, writing `/tmp/rom_go` launches nothing.

## Launch

Launch through the frontend loop's content loader, which menu selection and
boot-to-last also use. `frontend.sh` runs `launch.sh` whenever the launch request is
non-empty. `muxfrontend` exits when the quit handshake file exists or on USR1/TERM; the
loop then runs the loader in the original `frontend.sh` and its environment, and
returns to the launcher afterwards.

The frontend writes `<Name>.cfg` on the item's first menu launch. The request is a copy of
that file, plus `<Name>.gov`/`.con` or the folder's `core.gov`/`core.con`. For 2508.4:

```sh
CFG="/opt/muos/share/info/core/Ports/<Name>.cfg"   # 2601.0: info/content
MUX=$(pidof muxfrontend)
[ -s "$CFG" ] && [ -n "$MUX" ] && [ ! -e /tmp/rom_go ] && ! pgrep -f "mux/launch.s[h]" >/dev/null || exit 1
cat "$CFG" >/tmp/rom_go
for T in gov con; do
	F="${CFG%.cfg}.$T"; [ -e "$F" ] || F="$(dirname "$CFG")/core.$T"
	[ -e "$F" ] && cat "$F" >"/tmp/${T}_go"
done
: >/tmp/safe_quit
kill -USR1 "$MUX"
```

On 2508.4 (RG35XX-H) this gives correct rendering and controls and a normal exit back to the
launcher. On 2606.0 write the config to `/run/muos/content`, `.gov` to
`/run/muos/governor` and `.con` to `/run/muos/controller`, create `/run/muos/safe_quit`,
and gate on `[ ! -s /run/muos/content ]`.

- `launch.sh` reads the request as name, core, assignment, two unused lines, launcher,
  root, subdir and file: the line order of an installed `<Name>.cfg` (2606.0).
- `launch.sh` clears the framebuffer, applies the governor and control scheme, and
  restores framebuffer mode, gptokeyb and rumble afterwards. Running a port's `.sh` from
  SSH skips all of that while `muxfrontend` keeps the display and input.
- Do not restart the loop with `FRONTEND stop`/`start` from SSH: the new `frontend.sh`
  inherits the SSH environment.
- Use `pidof muxfrontend`. BusyBox `pgrep -x` matches argv0, which is the full path, so
  `pgrep -x muxfrontend` (also used by `GET_FRONTEND_PIDS`) finds nothing.
- On 2601.0 (RG35XX-SP) `muxfrontend` sometimes ignores USR1 (main thread blocked in a
  futex). With `/tmp/rom_go` and `/tmp/safe_quit` staged, `kill -9` of `muxfrontend` lets
  `frontend.sh` run the loader.
- With the activity setting on (`settings/advanced/activity` = 1), `launch.sh` runs
  `track.sh`, which writes a play-time record `/run/muos/storage/info/track/<hash>.json`
  keyed by the content path below `ROMS/`, lowercased (`ports/codboz.sh` for
  `CODBOZ.sh`). Delete a test's record afterwards (2606.0).

After the launch:

1. Verify the frontend, launcher and application process chain and the installed
   artifact hash. `/opt/muos/config/boot/last_play` names the last launched content,
   which the frontend highlights after that content exits; do not trust the highlight.
2. Wait for a readiness signal: the process, a log marker or a changed frame.
3. Exit through the application when possible. Verify application exit, PortMaster
   cleanup, restored framebuffer mode and a responsive frontend; a returned launcher process
   does not prove restoration.

The [dispatcher](https://github.com/MustardOS/internal/blob/41c21d10127120ffc10a57ead83bbe01eb1625c7/script/var/boot.sh#L242-L268)
waits for `SAFE_QUIT` after its frontend child exits. If an isolated diagnostic stopped
that child, resuming the parent alone can leave it waiting: complete the installed
dispatcher's exit handshake during cleanup. Handshake paths vary by build.

## Controls

| | 2508.4, RG35XX-H | 2601.0, RG35XX-SP | 2606.0, RG35XX-H |
|---|---|---|---|
| Node named `muOS-Keys` | not recorded | `event1` | `event3` |
| Codes | not recorded | `a=304 b=305 x=307 y=306 l1=308 r1=309 l2=314 r2=315 select=310 start=311`, D-pad on ABS 16/17 | 304=`b`, 305=`a`, 308=`x`, 314=`back`, 315=`start`, 316=`guide`; D-pad `ABS_HAT0X`/`ABS_HAT0Y` |
| Code source | | `/opt/muos/device/config/input/code/{button,dpad}/` | system SDL 2.28.5 order; the `code/` directory does not exist (`db2a3bd0`) |
| SDL `guide` | | 312 (the Menu key) | 316 |

- Find the node by name before injecting; the event number changes between builds.
- On 2606.0 SDL numbers `muOS-Keys` buttons in ascending key-code order, not upstream's
  `BTN_JOYSTICK`-first order. The node's KEY bitmap in `/proc/bus/input/devices` lists its
  codes, not their roles.
- On 2601.0, `settings/advanced/swap=1` swaps the frontend actions relative to the code
  names: 305 confirms, 304 goes back, 307 runs the footer's Y action. Footer labels name
  actions, not codes. PortMaster's patcher on that device also takes 305 as A.
- Holding Back+Start (310+311 on 2601.0, 314+315 on 2606.0) makes gptokeyb exit the port to
  the frontend. On 2606.0 the exit also ends the injecting SSH session and leaves both keys
  held: release them from a new session.
- `muOS-Input-Source` lists handler `event1` on 2606.0 but has no `/dev/input/event1` node.
- `dpad_swap` switches the D-pad and stick in hardware or firmware. It is not the
  face-button layout.

### Which mapping applies

```text
physical control -> evdev event -> SDL raw joystick index -> controller database entry
  -> SDL GameController semantic -> frontend or PortMaster translation -> application action
```

muOS selects different controller databases for modern and retro layouts. The external
launcher can export an SDL mapping that PortMaster's `control.txt` then overwrites, so the
frontend and a port may use different mappings. Read the final application environment,
or run the SDL probe through the same launch chain. An SSH shell's environment and the
database symlink before launch do not show it.

The [frontend](https://github.com/MustardOS/frontend/blob/876f00d5499a2f6a5e76e52c2b711b478980feb2/common/platform/input.c)
accepts mapped SDL GameControllers and falls back to raw joysticks. A virtual controller
can be classified differently from the physical one or become an extra device.

### Injecting frontend input

On 2508.4, `muxfrontend` does not open uinput or evemu devices created after it started,
even with a matching name and capability set.

1. Use the node it already has open, `muOS-Keys`. 2508.4 ships `evemu-describe`,
   `evemu-device`, `evemu-record`, `evemu-play`, `evemu-event` and `evtest`; check other
   images with the capability probe.
2. Inject one press/release pair at a time with `--sync`, using codes recorded for that
   exact target, and check the visible result. Always send the release.
3. After the normal handoff, use the same node for the application only once the
   application has it open.
4. If the node is missing, not writable or not measured, use another supported input path
   or stop. Do not restart `muxfrontend` to make a virtual controller visible.

Grid layouts can remap navigation axes, and repeated events can advance several items: measure
single-step navigation separately from sustained gameplay axes. An SDL trace shows delivery to
that SDL consumer only, so also check that the frontend moved as intended.

A new `muxfrontend` process can open a clone created during gameplay. After an app exits,
identify the foreground consumer, check a fresh capture and remove app-only clones before
sending more input: an exit chord may close the whole app instead of returning to its
library.

## Capture

- `fbgrab` works on the measured builds, with two exceptions. On an RG35XX-SP build it
  captures the frontend but returns only black for a fullscreen GLES game: use an in-app
  capture there.
- A white `fbgrab` image (PortMaster's patcher on 2601.0, the idle frontend on 2606.0) has
  alpha 0 everywhere. Drop the alpha to see the screen:
  `ffmpeg -i in.png -vf format=rgb24 out.png`.
- A black first frame can be a normal startup frame: capture a bounded series.

## Audio

The volume buttons run `/opt/muos/script/device/audio.sh U` and `D`. The script sets the
PipeWire default sink with `wpctl` in `settings/advanced/incvolume` steps and saves the
level as `settings/general/volume`.

1. Source `/opt/muos/script/var/func.sh` (it also sets `XDG_RUNTIME_DIR` for `wpctl`) and
   record `GET_VAR config settings/general/volume`.
2. Silence with `/opt/muos/script/device/audio.sh 0`.
3. Before handing the device back, run `audio.sh <recorded level>` and check
   `wpctl get-volume @DEFAULT_AUDIO_SINK@`.

The RG35XX-H codec also exposes an `SPK` switch, the speaker amplifier. The buttons never
touch it, so switching it off leaves the speaker silent at every volume. Do not change it.

A plug in the 3.5 mm jack is visible in `/sys/kernel/debug/gpio`: on a 2601.0 RG35XX-SP
`Headphone detection` (gpio-259) goes from `lo` to `hi` and the speaker amplifier
(gpio-261) from `hi` to `lo`, while the `SPK` switch is left alone. If gpio-259 stays
`lo` with a plug in, the speaker keeps playing.

On 2606.0 `script/device/headphone.sh` polls that line and keeps a separate volume for
headphones: `/run/muos/headphones` marks them as active, and the levels are in
`/opt/muos/share/volume`, named by `fnv1a` of the output's name (with ` (Headphones)`).

## Governor

- `muhotkey` sets the CPU governor to `powersave` (480 MHz on H700) after
  `/opt/muos/config/settings/power/idle_display` seconds without input, also while a
  port runs: 120 on the RG35XX-SP's 2601.0, 1800 on the RG35XX-H's 2606.0. A long
  unattended job or benchmark then runs at about a third of its speed. Log the governor
  or `scaling_cur_freq` during such a run. Writing the former governor back to
  `policy0/scaling_governor` holds.
- The default governor differs too: `ondemand` on the RG35XX-SP's 2601.0, `schedutil`
  on the RG35XX-H's 2606.0. In one 20-minute game run on the SP, `ondemand` averaged
  1200 MHz and `schedutil` 1508 MHz, without fewer slow frames. Record both before
  comparing devices.

## Wi-Fi drops

On 2606.0 and 2601.0, `/opt/muos/script/web/keepalive.sh` pings the first DNS server and
8.8.8.8 once a minute, one packet each. When both fail it disconnects Wi-Fi, and that step
kills the script before it reconnects. A short internet outage takes the device offline
until someone reconnects it, while the game keeps running (RG35XX-H and RG35XX-SP,
2026-12-10).

- Check this before reading a lost SSH connection as a crash.
- Run whatever stops a long test on the device.
- Builds after 2606.0 check the Wi-Fi link instead of the internet
  ([0fd65db](https://github.com/MustardOS/internal/commit/0fd65dbe04), 2026-12-05).

## Two cards

With a second card mounted, PortMaster installs to `/mnt/sdcard/ports` and
`/mnt/sdcard/ROMS/Ports`, unless
`MUOS/PortMaster/config/muos_mmc_master_race.txt` exists (harbourmaster `config.py`, muOS
2508.4). `control.txt` sets `directory` from the launcher's real path, while `/mnt/union`
shows both cards' ports as one list. A file copied to the other card is not in `GAMEDIR`,
so setup errors should print the absolute folder they read.

## Trace another build

Record `/etc/os-release` and the board name, then read only the files that build uses:

- `/opt/muos/script/mux/frontend.sh`: the frontend loop and content-loader trigger;
- `/opt/muos/script/mux/launch.sh`: request parsing, launcher selection and cleanup;
- the assignment INI under `/opt/muos/share/info/assign/` and the external launcher,
  commonly under `/opt/muos/script/launch/`;
- the SDL environment function in `/opt/muos/script/var/func.sh`;
- PortMaster's `control.txt` and `mod_muOS.txt`, which records the foreground executable for
  some PortMaster integrations;
- the active controller database and its symlink target;
- the environments of the frontend and the launched application, filtered to SDL, audio,
  display and PortMaster variables.

Search for function and variable names. Do not dump `/opt/muos`, user storage or complete
process environments. Keep a sanitized record of the build, the script and SDL library
hashes, the controller database and layout setting, the evdev identity, the raw SDL indexes
and the capture method, and recheck it after every firmware or PortMaster update.

## Sources

- [MustardOS internal scripts](https://github.com/MustardOS/internal/tree/807c51e46c29c34f45e12c1a26f0212f06d2abb3/script)
  (uses the 2606.0 paths)
- [MustardOS control schemes](https://muos.dev/tour/modules/muxcontrol)
