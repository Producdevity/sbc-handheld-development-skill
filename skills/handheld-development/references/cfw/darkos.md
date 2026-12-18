# dArkOS

Measured on an [R36S](../device/r36s.md) ([RK3326](../soc/rk3326.md)). dArkOS, dArkOSRE
and ArkOS are separate targets: do not apply these details to another variant by name
alone.

## Identity

`/etc/os-release` can identify the Debian userland instead of dArkOS. Correlate it with
the boot theme title, the device tree, the installed frontend and PortMaster's device
information. An R36S image can keep the RG351MP software profile; record both.

## Launch

dArkOS has no verified launch API, so launch ports from the normal frontend. KNULLI's
HTTP service may not exist here. FCAMOD's
[startup code](https://github.com/christianhaitian/EmulationStation-fcamod/blob/c4809d8ef33159385a2d516b4b3aec832f4ce2e8/es-app/src/views/ViewController.cpp)
selects a system or game list and does not launch a named port. Its `game-start` and
`game-end` scripts are notifications, not a launch API. Check the installed
fork and version first.

For repeated application tests, use an authorized isolated stop/restore of
`emulationstation.service`:

- Inspect the unit and its `ExecStart` wrapper, and read the complete configured launch
  command: governor, priority, audio and lifecycle wrappers can surround the port
  script. A bare SSH invocation skips them and does not prove normal behavior.
- Preserve the normal account and environment. Do not start a second EmulationStation.
- Verify restoration. Shutdown text left in the framebuffer does not mean the OS
  powered off.
- Keep the launch recipe in the project's ignored files, and use the normal frontend
  for integration checks.

## Menu navigation

Use a bounded input sequence and check arrival, not a capture after every button. The
frontend's
[input handler](https://github.com/christianhaitian/EmulationStation-fcamod/blob/c4809d8ef33159385a2d516b4b3aec832f4ce2e8/es-core/src/InputManager.cpp)
uses SDL joystick events with its own bindings and axis thresholds, so an evdev
injector that works in a game can still fail here. If navigation is ignored, check the
frontend's loaded SDL, input backend, configuration and observed values before
retrying.

The system carousel follows the theme: vertical carousels use Up/Down, horizontal ones
Left/Right. The Epic Noir theme is vertical on the R36S, so ignored Left/Right there is
not an input failure.

## Frontend memory

EmulationStation stays resident while a port runs. On an R36S (dArkOS 02012026,
896 MB, no swap) its RSS was 478 MB after three hours in the menu and 176 MB after
`systemctl restart emulationstation`. It frees memory at a launch, but less each time:
120 MB stayed during the first launch after a restart, 265 MB during the second.
Record its RSS with memory results and test a repeated launch, not only the first.

## PortMaster and storage

Check both `/opt/system/Tools/PortMaster` and the ROM-volume installation. Follow the
selected `control.txt` into `device_info.txt` and `funcs.txt` before judging which
helpers it provides; they need not be defined in `control.txt`. A missing CFW module
alone does not prove an incompatible installation. Fix it through PortMaster's own
initialization or update, not with device-specific replacements in every port.

`/opt/system/Tools` may be a bind mount from the same partition as `/roms`, not extra
storage. Use `findmnt` or `lsblk` when calculating setup space.

## Input and audio

See the RK3326 page for the
[GO-Super Gamepad](../soc/rk3326.md#go-super-gamepad) and the
[RK817 audio controls](../soc/rk3326.md#audio). Verify the IDs, axes and the frontend's
input configuration before using the profile, and inspect the ALSA controls before
muting.

## Capture

Do not use `fbgrab` or `ffmpeg -f fbdev` on the RK3326 4.4 kernel. Both map `/dev/fb0`,
and a capture during a display mode change oopsed in `rockchip_fbdev_mmap`. The stuck
process then blocked `ps` and `pgrep`, and the device did not come back from a reboot
over SSH. Reading `/dev/fb0` with `dd` is safe but returned a black frame while
EmulationStation was on screen.

Use [`kms_shot.py`](../../scripts/kms_shot.py), which maps the DRM scan-out buffer
instead. It captured EmulationStation on a measured R36S; run it as root, outside
display mode changes:

```sh
sudo timeout 10 python3 -I /tmp/kms_shot.py /tmp/frame.raw   # prints width height pitch bpp
ffmpeg -f rawvideo -pix_fmt bgr0 -s 640x480 -i frame.raw frame.png   # on the host
```

## EGL library selection

The frontend can select Mali directly with `SDL_VIDEO_EGL_DRIVER=libEGL.so`, while
`libEGL.so.1` resolves to GLVND. The two keep separate current-display state. A port
that loads EGL functions itself must use the same implementation as SDL; otherwise SDL
creates its window, and guest-context setup reports no current EGL display. Inspect the
resolved library paths before changing drivers or bundling replacements.
