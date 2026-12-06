# SpruceOS on Miyoo Flip

Do not confuse the Miyoo Flip with the Miyoo Mini Flip. SpruceOS and CrossMix
are also not interchangeable profiles: CrossMix targets TrimUI hardware, while
Miyoo Flip adaptations changed device paths, display handling, and
configuration. Detect the installed firmware and inspect its lifecycle.

## Target and remote access

SpruceOS 4.7.0 selects the Flip profile (aarch64, 640x480) for CPU part `0xd05`
(RK3566) unless `/etc/os-release` names dArkMoss. Its SD-card root is
`/mnt/SDCARD`. Verify these markers rather than inferring them from a hostname.

Spruce persists network-service settings in
`/mnt/SDCARD/Saves/spruce/spruce-config.json`. When SSH is enabled,
`networkservices.sh` starts Dropbear after Wi-Fi connects. The `spruce` account
uses `/mnt/SDCARD` as its home, so its persistent key file is
`/mnt/SDCARD/.ssh/authorized_keys`. Verify effective permissions and batch-mode
login. Current PyUI exposes the toggle under **Settings -> Additional Settings
-> Network Settings -> Enable SSH**; older builds used an SSH app.

On a measured SpruceOS 4.1.2 Flip, the vendor init script launched
`/usr/sbin/dropbear -R` with `/etc/dropbear` linked to volatile
`/var/run/dropbear`, causing the host key to change after reboot. The Spruce
service attempted to stop `sshd`, while the process was named `dropbear`, so its
persistent `dropbearmulti` keys did not take over port 22. Treat this as a
versioned observation. Do not hide a changed fingerprint with
`StrictHostKeyChecking=no` or modify firmware startup without authorization.

These repair steps apply to SpruceOS 4.1-4.3. From v4.4.2, Spruce kills any
other process on port 22 before starting its own server, and its wrapper runs
commands with `sh -c`. From v4.7.0, host keys are in
`/mnt/SDCARD/Saves/ssh/keys`.

When authorized to repair this, check for existing persistent keys before
generating replacements. A later Flip check found the earlier trusted ED25519
key intact but both SSH scripts reverted, so replacing the Mac's known-host
entry would have trusted the temporary server instead of fixing the cause.

- Compare the public key from `dropbearmulti dropbearkey -y -f KEY_FILE` with
  the trusted fingerprint. Never copy or print the private key.
- Back up `spruce/scripts/network/sshFunctions.sh` and
  `spruce/bin/SSH/dropbear-wrapper.sh` on the SD card.
- Generate missing ED25519/RSA keys in `spruce/etc/ssh/keys`, then stop the
  vendor listener with `/etc/init.d/S50dropbear stop`. Stopping `sshd` does not
  release its port on this build.
- Start Spruce's `dropbearmulti dropbear` with explicit persistent `-r` paths
  and a separate `-P /var/run/dropbearmulti.pid`. Stop that listener by its
  verified PID, not by killing SSH sessions indiscriminately.
- In the forced-command wrapper, use `exec /bin/sh -c "$SSH_ORIGINAL_COMMAND"`
  for non-interactive commands; unquoted `exec $SSH_ORIGINAL_COMMAND` breaks
  quoting and compound commands. Preserve its SFTP branch.
- Reboot and verify strict batch-mode login with the same fingerprint, the
  SD-card listener owning port 22, and correct command quoting. Spruce updates
  can overwrite these scripts; recheck their hashes if the problem returns.

## Frontend-owned launch and capture

Normal game and app launches belong to Spruce's `principal.sh` loop. PyUI
writes a command to `/tmp/cmd_to_run.sh` and exits; the loop validates and runs
it, cleans up, and starts PyUI again. Prefer visible PyUI navigation. Do not run
a port beside PyUI or write the command file without explicit authorization and
inspection of the installed loop; it contains executable shell.

### Remote PyUI handoff

When virtual input cannot reach PyUI, use its command handoff after verifying
the installed `principal.sh`, `mainui.py`, and `devices/miyoo_trim_common.py`.
Startup and return to PyUI were verified on SpruceOS 4.3.3 on 2026-09-07:

1. Confirm PyUI is idle, no game or installer is active, and
   `/tmp/cmd_to_run.sh` does not exist. Identify the exact main-mode PyUI PID;
   message windows can use the same executable.
2. Read the item's `config.json`. For an app such as PortMaster, reproduce
   `run_app`: change to its directory and invoke its configured launch script.
   For a port, reproduce `run_game`: invoke the `Emu/PORTS/config.json` launch
   path with the port's `.sh` as its argument. Preserve the `/Emu/PORTS/../..`
   spelling: `standard_launch.sh` extracts the system name from `$0`.
3. Stage the shell-quoted command in a task-specific `/tmp` file, check it with
   `sh -n`, and set mode 700. Publish it using an exclusive hard link to
   `/tmp/cmd_to_run.sh`; never overwrite another queued command.
4. Recheck the PyUI PID's command line. Only when its installed `mainui.py`
   handles SIGTERM by exiting, send TERM to that PID. Leave `principal.sh`
   running so it performs the normal setup and owns the child process. First
   wait until `/tmp/setting_cpu.lock` is absent: on 4.3.4, a TERM during PyUI's
   screensaver `set_powersave` left that lock behind, and every later
   `set_performance` returned early, so games ran with one core until reboot.
5. Verify the principal -> firmware wrapper -> port process chain and a current
   capture. After normal application exit, verify command-file removal and
   visible PyUI restoration. If handoff fails, remove only this test's queued
   file after checking its identity and whether the loop has consumed it.

The same handoff worked on SpruceOS 4.6.0. Each run appends START/STOP events
to `Saves/spruce/activity.jsonl`.

This launches an item through the firmware loop; it does not prove physical
menu navigation. It needs no persistent frontend modification. If the installed
scripts lack this contract, do not improvise a process kill or a direct launch.

Create any needed virtual input device before launching PortMaster: the
measured SDL GUI did not open a keyboard added after startup. Check its TERM
handler and exit controls independently of PyUI's. PortMaster 2026.10.01-0433
(2026-10-29) ignored a uinput keyboard but opened a hot-plugged `xbox360`
semantic gamepad. Spruce enables PortMaster's Xbox A/B swap: A is `face.east`,
B is `face.south`. On SpruceOS 4.3.4 the LÖVE patcher (`utils/patcher`) also
accepted `input_event` writes to the physical `MIYOO Player1` device (BTN_EAST
305 for A); its welcome dialog needs two A presses before the patch script
starts. Probe a harmless button first; the autoinstall dialog logs
`PRESSED <name>` at DEBUG in `PortMaster/pugwash.txt` (the main GUI logs INFO
only). If a port's `arch` is missing from the device capabilities, autoinstall
stops at an "incompatible with your device" prompt with inverted buttons: A
cancels (result 255, zip stays queued), B resumes. The main GUI then shows a
Spruce warning with a countdown; B quits, A confirms.

### Capture

For screenshots, prefer KMS capture through Spruce's bundled FFmpeg. The
generic `fbgrab` may see a stale or unused framebuffer.
[`capture_screen.sh`](../../scripts/capture_screen.sh) tries Spruce's installed
Flip helper (BGRA for ARGB), then a BGR0 KMS download for XRGB planes. On
SpruceOS 4.5.6, GreenOvercast used XR24/XRGB8888: BGRA failed, BGR0 succeeded.
PortMaster can own DRM directly; on the measured build both KMS capture and
`fbgrab` returned black while the process and initialization log were healthy.
That is runtime evidence, not rendering proof. With PortMaster 2026.10.01-0433,
KMS capture showed its dialogs and the LÖVE patcher.

## ARMHF runtime

Spruce gives 32-bit ports an armhf loader by overlaying `/usr` in
`spruce/flip/setup_32bit_libs.sh`. On a SpruceOS 4.6.0 Flip with firmware
`20250627233124` (kernel 5.10.160), `/proc/filesystems` had no `overlay`, the
script logged "Overlay mount failed", and `/lib/ld-linux-armhf.so.3` and
`/usr/lib32` were missing, so armhf binaries failed with "No such file or
directory". Check both paths before blaming a port. To try a fix without
changing the running system, use a private mount namespace
(`busybox unshare -m --propagation private`).

The armhf `libmali.so.1.9.0` in `Persistent/.32bit_chroot/usr/lib` is a GBM
build (it exports `gbm_create_device`). On that Flip, a port presenting through
native EGL ran while KMS and `fbgrab` captures stayed black; through SDL's
KMSDRM driver, KMS capture showed the game.

## Performance measurements

On 4.3.4, the Ports `Performance` mode put cores 0-3 online at 1.8 GHz and set
the DMC to `dmc_ondemand`; the GPU stayed on `simple_ondemand`. Check
`/sys/devices/system/cpu/online` while the game runs, not in the menu.

Check other processes' CPU before attributing frame time. After `miyoo_inputd`
restarted (PyUI's stick calibration does this), the `getevent` processes of
`homebutton_watchdog.sh` and `buttons_watchdog.sh` had lost
`/dev/input/event5`, stayed runnable, and used about 93% of a core each until
reboot. The game's threads then waited 20-40% of the time for a CPU. Per-thread
`/proc/PID/task/TID/schedstat` shows run and runqueue-wait time.

Under memory thrash (Miyoo Flip, 1 GB) SSH connections drop or stall; wrap
remote calls in `timeout` and retry, and fetch run output as one archive.

## PyUI input recovery

On the measured 4.1.2 build, PyUI read input only from `/dev/input/event5`. A
hot-plugged uinput controller did not navigate the frontend even when it copied
the physical controller identity.

```sh
frontend_tap.sh HOST release-all
```

The Flip has Nintendo-style printed labels: `face.south` is its printed B and
`face.east` its printed A.

On the measured build, `evtest` observed these events while PortMaster was
running, but PortMaster's SDL controller layer did not act on them. A transient
uinput keyboard did reach PortMaster. Keep frontend, evdev, SDL, and
application-action claims separate.

On a measured 4.2.0 build, direct `sendevent` taps on `event5` produced SDL
button-down events without matching releases. PyUI then processed the held
state as repeated navigation. Do not automate PyUI by writing to its physical
input node. [`frontend_tap.sh`](../../scripts/adapters/spruce/frontend_tap.sh)
is retained only to release every control after an interrupted or older test.
Use the verified remote handoff above when available, otherwise physical
frontend navigation. For a launched SDL application, use a separate uinput
controller and verify its mapping in that process. Read the Ports controller
mode and the effective SDL database: this Flip's Nintendo mode maps `a:b1`,
`b:b0`, `x:b3`, `y:b2` for the Xbox 360 GUID. Do not reuse another CFW's mapping.

Sources:

- [SpruceOS platform detection](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/helperFunctions.sh)
- [SpruceOS Miyoo Flip platform profile](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/platform/tina-stock/Flip.cfg)
- [SpruceOS frontend and game loop](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/principal.sh)
- [SpruceOS network services](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/network/networkservices.sh)
- [SpruceOS SSH implementation](https://github.com/spruceUI/spruceOS/blob/v4.7.0/spruce/scripts/network/sshFunctions.sh)
- [SpruceOS app documentation](https://github.com/spruceUI/spruceOS/wiki/13.-Using-Apps)
- [Miyoo Flip RK3566 hardware research](https://github.com/Zetarancio/Miyoo-Flip-Mainline-Linux-Reverse-Engineering)
- [Surwish Miyoo Flip adaptation](https://github.com/Surwish/Surwish-Miyoo-Flip)
