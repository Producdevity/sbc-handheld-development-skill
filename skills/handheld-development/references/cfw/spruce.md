# SpruceOS

Measured on a [Miyoo Flip](../device/miyoo-flip.md) ([RK3566](../soc/rk3566.md)) with 4.1.2
to 4.6.0; each fact names its build. 4.7.0 details come from source. CrossMix targets TrimUI
hardware and is a different firmware.

## Identify

The SD-card root is `/mnt/SDCARD`. SpruceOS 4.7.0 selects the Flip profile (aarch64, 640x480)
for CPU part `0xd05` unless `/etc/os-release` names dArkMoss.

## Access

Enable SSH under **Settings -> Additional Settings -> Network Settings -> Enable SSH** in
PyUI; older builds use an SSH app. Spruce stores the setting in
`/mnt/SDCARD/Saves/spruce/spruce-config.json`, and `networkservices.sh` starts Dropbear after
Wi-Fi connects. The `spruce` account's home is `/mnt/SDCARD`, so its key file is
`/mnt/SDCARD/.ssh/authorized_keys`. Verify permissions and batch-mode login.

| Build | SSH server |
|---|---|
| 4.1.2 | the vendor `/usr/sbin/dropbear -R` keeps port 22, and its host key changes on reboot |
| 4.4.2 and later | Spruce kills any other process on port 22 first; its wrapper runs commands with `sh -c` |
| 4.7.0 and later | host keys are in `/mnt/SDCARD/Saves/ssh/keys` |

### Changing host key on 4.1-4.3

Measured on 4.1.2; the repair applies to 4.1-4.3. `/etc/dropbear` links to the volatile `/var/run/dropbear`. Spruce's service tries to stop
`sshd` while the process is named `dropbear`, so its persistent `dropbearmulti` keys never
take over port 22. Do not hide the changed fingerprint with `StrictHostKeyChecking=no`, and
do not modify firmware startup without authorization.

When authorized to repair it:

1. Look for existing keys in `spruce/etc/ssh/keys` before generating any. Compare the public
   key from `dropbearmulti dropbearkey -y -f KEY_FILE` with the trusted fingerprint. Never
   copy or print the private key.
2. Back up `spruce/scripts/network/sshFunctions.sh` and `spruce/bin/SSH/dropbear-wrapper.sh`
   on the SD card.
3. Generate missing ED25519/RSA keys in `spruce/etc/ssh/keys`, then stop the vendor listener with
   `/etc/init.d/S50dropbear stop`. Stopping `sshd` does not release its port.
4. Start Spruce's `dropbearmulti dropbear` with explicit persistent `-r` paths and a separate
   `-P /var/run/dropbearmulti.pid`. Stop that listener by its verified PID; do not
   kill SSH sessions indiscriminately.
5. In the forced-command wrapper, use `exec /bin/sh -c "$SSH_ORIGINAL_COMMAND"` for
   non-interactive commands; unquoted `exec $SSH_ORIGINAL_COMMAND` breaks quoting and compound
   commands. Keep its SFTP branch.
6. Reboot. Verify strict batch-mode login with the same fingerprint, the SD-card listener on
   port 22 and correct command quoting.

Spruce updates can overwrite both scripts, which brings the temporary vendor key back while
the persistent key stays intact: recheck the script hashes before replacing a known-host
entry.

## Launch

Game and app launches belong to Spruce's `principal.sh` loop. PyUI writes a command to
`/tmp/cmd_to_run.sh` and exits; the loop validates and runs it, cleans up and starts PyUI
again. Prefer visible PyUI navigation. Do not run a port beside PyUI. The command file is
executable shell: write it only with explicit authorization and after inspecting the
installed loop.

### Remote PyUI handoff

Works on 4.3.3 and 4.6.0. Verify the installed `principal.sh`, `mainui.py` and
`devices/miyoo_trim_common.py` first; if they lack this contract, do not improvise a process
kill or a direct launch.

1. Confirm PyUI is idle, no game or installer is active, and `/tmp/cmd_to_run.sh` does not
   exist. Identify the exact main-mode PyUI PID; message windows can use the same executable.
2. Read the item's `config.json`. For an app such as PortMaster, reproduce `run_app`: change
   to its directory and invoke its configured launch script. For a port, reproduce `run_game`:
   invoke the `Emu/PORTS/config.json` launch path with the port's `.sh` as its argument. Keep
   the `/Emu/PORTS/../..` spelling: `standard_launch.sh` extracts the system name from `$0`.
3. Stage the shell-quoted command in a task-specific `/tmp` file, check it with `sh -n`, and
   set mode 700. Publish it with an exclusive hard link to `/tmp/cmd_to_run.sh`; never
   overwrite another queued command.
4. Wait until `/tmp/setting_cpu.lock` is absent. On 4.3.4 a TERM during PyUI's screensaver
   `set_powersave` leaves that lock behind; every later `set_performance` then returns early,
   and games run with one core until reboot.
5. Recheck the PyUI PID's command line. Send it TERM only when its installed `mainui.py`
   handles SIGTERM by exiting. Leave `principal.sh` running so it does the normal setup and
   owns the child process.
6. Verify the principal, firmware wrapper and port process chain and a current capture. After
   a normal exit, verify command-file removal and visible PyUI restoration. If the handoff
   fails, remove only this test's queued file, after checking its identity and whether the
   loop has consumed it.

Each run appends START/STOP events to `Saves/spruce/activity.jsonl`. The handoff launches
through the firmware loop; it does not prove physical menu navigation.

## Input

| Consumer | Accepts | Build |
|---|---|---|
| PyUI | only `/dev/input/event5`; a hot-plugged uinput controller does not navigate, even with the physical identity | 4.1.2 |
| PyUI | direct `sendevent` taps on `event5` give SDL button-down events without releases, so it repeats the navigation | 4.2.0 |
| PortMaster, older build | a uinput keyboard created before it starts, not one added later; its SDL layer ignores the physical-node events that `evtest` shows | 4.1.2 for the physical node, otherwise not recorded |
| PortMaster 2026.10.01-0433 | a hot-plugged `xbox360` semantic gamepad; ignores a uinput keyboard | 2026-10-29 |
| LÖVE patcher (`utils/patcher`) | also `input_event` writes to the physical `MIYOO Player1` (`BTN_EAST` 305 for A); its welcome dialog needs two A presses before the patch script starts | 4.3.4 |

- Do not automate PyUI by writing to its physical node. Use the remote handoff or physical
  navigation. [`frontend_tap.sh`](../../scripts/adapters/spruce/frontend_tap.sh) only releases
  every control after an interrupted test: `frontend_tap.sh HOST release-all`.
- For a launched SDL application, use a separate uinput controller and verify its mapping in
  that process. Read the Ports controller mode and the effective SDL database: the Flip's
  Nintendo mode maps `a:b1`, `b:b0`, `x:b3`, `y:b2` for the Xbox 360 GUID. Do not
  reuse another CFW's mapping.

### PortMaster dialogs

- Spruce enables PortMaster's Xbox A/B swap: A is `face.east`, B is `face.south`.
- Probe a harmless button first. The autoinstall dialog logs `PRESSED <name>` at DEBUG in
  `PortMaster/pugwash.txt`; the main GUI logs INFO only.
- If a port's `arch` is missing from the device capabilities, autoinstall stops at an
  "incompatible with your device" prompt with inverted buttons: A cancels (result 255, the zip
  stays queued), B resumes. The main GUI then shows a Spruce warning with a countdown: B
  quits, A confirms.
- Check PortMaster's TERM handler and exit controls independently of PyUI's.

## Capture

Use KMS capture through Spruce's bundled FFmpeg; `fbgrab` may see a stale or unused
framebuffer. [`capture_screen.sh`](../../scripts/capture_screen.sh) tries Spruce's installed
Flip helper (BGRA for ARGB), then a BGR0 KMS download for XRGB planes.

| Target | Result |
|---|---|
| XR24/XRGB8888 application (GreenOvercast, 4.5.6) | BGRA fails, BGR0 works |
| PortMaster 2026.10.01-0433 dialogs and the LÖVE patcher | KMS capture works |
| PortMaster, build not recorded | KMS and `fbgrab` return black while the process and log are healthy |
| armhf port through native EGL (4.6.0) | KMS and `fbgrab` return black |
| armhf port through SDL's KMSDRM driver (4.6.0) | KMS capture works |

A black capture with a healthy process is runtime evidence, not rendering proof.

## Audio

On the Flip, volume level 0 sets the ALSA `Playback Path` to `OFF` and leaves the `SPK`
percentage as it was; any other level opens the route again (4.5.7, `set_volume` in
`platform/tina-stock/Flip.sh`). `OFF` at level 0 is normal: do not set the route by hand.
The saved level, 0-20, is `.vol` in `/mnt/SDCARD/Saves/flip-system.json`.

## ARMHF runtime

Spruce gives 32-bit ports an armhf loader by overlaying `/usr` in
`spruce/flip/setup_32bit_libs.sh`. On 4.6.0 with firmware `20250627233124` (kernel 5.10.160),
`/proc/filesystems` has no `overlay`: the script logs "Overlay mount failed",
`/lib/ld-linux-armhf.so.3` and `/usr/lib32` are missing, and armhf binaries fail with "No such
file or directory". Check both paths before blaming a port. To try a fix without changing the
running system, use a private mount namespace (`busybox unshare -m --propagation private`).

The armhf `libmali.so.1.9.0` in `Persistent/.32bit_chroot/usr/lib` is a GBM build (it exports
`gbm_create_device`).

## Performance

- On 4.3.4 the Ports `Performance` mode puts cores 0-3 online at 1.8 GHz and sets the DMC to
  `dmc_ondemand`; the GPU stays on `simple_ondemand`. Read
  `/sys/devices/system/cpu/online` while the game runs, not in the menu.
- After `miyoo_inputd` restarts (PyUI's stick calibration does this), the `getevent` processes
  of `homebutton_watchdog.sh` and `buttons_watchdog.sh` lose `/dev/input/event5`, stay runnable
  and use about 93% of a core each until reboot. Game threads then wait 20-40% of the time for
  a CPU. Check other processes' CPU before attributing frame time; per-thread
  `/proc/PID/task/TID/schedstat` shows run and runqueue-wait time.

## Sources

- [Platform detection](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/helperFunctions.sh)
- [Miyoo Flip platform profile](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/platform/tina-stock/Flip.cfg)
- [Frontend and game loop](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/principal.sh)
- [Network services](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/network/networkservices.sh)
- [SSH implementation](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/network/sshFunctions.sh)
- [App documentation](https://github.com/spruceUI/spruceOS/wiki/13.-Using-Apps)
