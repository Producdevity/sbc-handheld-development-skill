# DuoDeck (Arch Linux ARM and gamescope)

Measured on the [RG DS](../device/rg-ds.md) with Mesa 26.3.1, gamescope 3.17.0 and kernel
7.2.11, 2026-11-26. GPU, Vulkan and display-plane behaviour:
[RK3566 and RK3568](../soc/rk3566.md). The overlay layer, the liftoff log, the DSI-1 lease
and the Touch section were measured on a plain Arch Linux ARM rootfs with these versions;
recheck them on a DuoDeck image.

## gamescope

- The process is `gamescope-wl`; `pgrep -x gamescope` finds nothing.
- Stock gamescope keeps a transparent full-screen overlay layer in DRM sessions.
  This display stack rejects it, so every frame is composited: fullscreen `glxgears`
  runs at about 20 fps with the GPU on `simple_ondemand`, and at 60 fps without the
  layer.
- liftoff logs a rejection once and then caches it. Raise `log_liftoff` and
  `log_drm` to `debug` with `gamescopectl` before the client starts. With
  `GAMESCOPE_LIFTOFF_CACHE_DISABLE=1`, `log_liftoff debug` logs each plane tried per
  frame. Layers whose format or modifier a plane lacks are skipped without a kernel
  test commit.
- gamescope's DRM master fd can lease DSI-1's connector and CRTC with `Smart0` and
  `Cluster0` to itself. Both panels then run a 640x480 client at about 60 fps, each on
  direct scanout from a Cluster plane. CPU-composited and linear buffers on the
  leased side are untested.
- On this panel the root property `GAMESCOPE_COLOR_MANAGEMENT_DISABLE` = 1
  (CARDINAL, first X server) changes no captured pixel and cuts the two-layer
  composite from 35% to 22% of GPU time.

## Touch

gamescope maps every I2C touchscreen to the screen it drives, so both panels act on
it. udev `LIBINPUT_IGNORE_DEVICE=1` on the other panel's `ID_PATH` stops that and
leaves its evdev node readable. Events written to a panel's evdev node reach X
clients with exact coordinates.

gamescope starts Xwayland with `-noTouchPointerEmulation`. In passthrough mode a
core-only X11 client gets no touch unless `--xwayland-force-touch-pointer-emulation`
is set.

## Capture

`gamescopectl screenshot <path> <type>` sends only the path, so the capture is always
the default `base_plane_only` type and never shows Steam overlays. For every layer,
set the root property `GAMESCOPECTRL_DEBUG_REQUEST_SCREENSHOT` (CARDINAL) to 3 on
gamescope's first X server. It writes `/tmp/gamescope.png` and deletes the property
when done.

## GPU time

- With [Panfrost profiling](../verification.md#panfrost-gpu-time) on, gamescope's
  composite shows as `vertex-tiler` (compute) time on its own fd.
- PanVK has no timestamp queries, so `log_composite_timing debug` only logs
  `queue family 0 has no timestamp support`.
- `/sys/kernel/debug/dri/1/gems` lists each client's buffers with Mesa's labels
  (format, extent, modifier). It shows a game's render-target sizes without touching
  the game.

## Steam and Proton

- `SteamClient.Apps.SetAppResolutionOverride(appid, "480x360")` (CDP,
  SharedJSContext) gives a Proton game a 480x360 window at its next `RunGame`. Its
  AFBC buffer stays on `Cluster1` and the display scales it. `"Default"` restores it.
- Steam's X server allocates its window buffers AFBC, which only the `Cluster` planes
  scan out. `PAN_MESA_DEBUG=noafbc` on that Xwayland (through a `WLR_XWAYLAND`
  wrapper) stops Steam signing in: its AFBC DRI3 buffers fail to import (X error 11).
- Proton 11.0 ARM64: DXVK rejects the Mali-G52 (no `fillModeNonSolid`), so the
  launcher gamepad helper xalia gets no display from DXGI and exits
  (`No displays available` in a `PROTON_LOG=1` log). With `PROTON_USE_WINED3D=1` it
  stays running, and the D-pad moves its cursor in the Hotline Miami launcher.

## PortMaster

PortMaster's Mono runtime and its full controller database both fail here: see
[dependencies](../portmaster.md#dependencies-and-runtimes) and
[controls](../portmaster.md#controls).
