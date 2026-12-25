# AmberELEC

Measured on an [R36S](../device/r36s.md) ([RK3326](../soc/rk3326.md)) with
prerelease-20250515 (kernel 4.4.189). Check the installed release and device profile
before using these paths on another device.

## Access

Enable SSH under **Main Menu -> Network Settings -> Enable SSH**. Official images use
`root` with the default password `amberelec`; upgraded 351ELEC installations may still
use `351elec`.

The root filesystem is read-only and `/storage` is persistent. Root's home is
`/storage`, so authorized keys belong under `/storage/.ssh` (`0700`, file `0600`).
Verify a batch-mode login.

`/storage/roms` is exFAT, so `rsync -a` fails every `chown` (exit 23) while still
copying the data. Use `rsync -rlt`.

The image enables a 384 MiB swapfile; record `/proc/swaps`.

## Launch

The normal chain is `EmulationStation -> /usr/bin/runemu.py -> port launcher`.

1. Probe `http://127.0.0.1:1234/caps` over SSH with a short timeout.
   [HTTP-enabled builds](https://github.com/AmberELEC/emulationstation/blob/e3846751ce50fdced1f2bbd7a5bb51f4da2e7007/es-app/src/services/HttpServerThread.cpp#L520)
   provide the calls below; verify them on other releases.
2. `GET /reloadgames`.
3. `POST /launch` with the absolute path `/storage/roms/ports/NAME.sh` as
   `text/plain`. The port starts through `runemu.py`.
4. After SIGTERM to the port, EmulationStation is DRM master again.

Find the port binary by `comm` (`ps -eo pid,comm`). `pgrep -f NAME` also matches
short-lived launcher helpers. BusyBox `pgrep -x NAME` compares argv0 with its path
(`./NAME`), so it finds nothing.

New ports may need **Start -> Game Settings -> Update Gamelists** before they appear.

The frontend service is `emustation.service`, not `emulationstation.service`. For an
explicitly authorized isolated test, use that unit's stop/start lifecycle, then verify
the unit, process and framebuffer. Do not launch EmulationStation directly.

## Capture

| Target | Method |
|---|---|
| Frontend | `fbgrab` |
| Fullscreen SDL GLES ports | `fbgrab`, at least 30 s after launch |
| SDL KMSDRM ports such as Unity | application readback; `/dev/fb0` keeps the console |

- Never run `fbgrab` during launch or exit: see
  [RK3326 capture](../soc/rk3326.md#capture).
- Presentation evidence for KMSDRM ports: `/sys/kernel/debug/dri/0/clients` (DRM
  master) and repeated `summary` reads (cycling scanout address).

## PortMaster

PortMaster is at `/storage/roms/ports/PortMaster`, with `/roms/ports/PortMaster` as an
alias. It reports `DEVICE_NAME=RG351MP` on an R36S.

One `BTN_EAST` press written to `GO-Super Gamepad` (`/dev/input/event2`, `a:b1` in
PortMaster's mapping) advances the patcher, which waits for A twice before patching.

PortMaster's launcher logs a failed attempt to restart the absent
`oga_events.service` on exit. EmulationStation stays active, so this is not a failed
restoration.

## Input

A generic keyboard arrow opens EmulationStation's input configuration instead of
navigating. The frontend accepts the
[`rk3326-go-super` profile](../soc/rk3326.md#go-super-gamepad), because it matches the
installed controller.

Compare `/storage/.config/emulationstation/es_input.cfg`, the legacy joystick maps and
SDL's live mapping. EmulationStation and a PortMaster application can assign different
actions to the same raw button. Keep each press and release in one bounded remote
action, and remove the cloned device before reporting success.

## Audio

Record `amixer sget Playback`, silence with `amixer -q sset Playback 0%` and restore the
recorded level afterwards. Do not change `Playback Path`.

## Long tests

- `screensaver.sh` watches the physical controller node. Its idle timeout can take CPU
  cores offline even while a patcher is busy, and virtual-pad input does not reset it.
  Waking restores cores 2 and 3 but leaves core 1 offline. Use physical-node activity
  for long tests and check the online CPU mask.
- After `global.screensavertime` (default 15 minutes) `screensaver.sh` sets `bl_power`
  to 1 and runs `powersave`, which took cores 1-3 offline and slowed a patcher setup
  about fivefold. It compares against the time in `/tmp/ssDate`: writing `date +%s`
  there every few seconds kept the screen and all cores on for 30 minutes without input.
- The power key suspends (`HandlePowerKey=suspend`).
- There is no `setsid`; detach long device jobs with `systemd-run`.
- High-rate physical-node replay can dominate a benchmark, because the watcher forks
  `date` for every event. Measure the watcher's CPU and the actual camera motion;
  neither the replay rate nor one injected axis event proves a held stick.

## Sources

- [AmberELEC network access and credentials](https://amberelec.org/guides/getting-to-know-amberelec.html#accessing-the-handheld-over-a-network)
- [AmberELEC menu reference](https://amberelec.org/guides/menus)
- [AmberELEC supported devices](https://github.com/AmberELEC/AmberELEC#supported-devices)
