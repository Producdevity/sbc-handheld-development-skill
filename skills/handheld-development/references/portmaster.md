# PortMaster work

Use the current upstream `PortMaster-New` instructions, PortMaster website documentation, `PortMaster-GUI` source, and recent accepted ports of the same engine/runtime. Installed CFW files win when they differ from upstream source.

Read [PortMaster-New's AGENTS.md](https://github.com/PortsMaster/PortMaster-New/blob/main/AGENTS.md) and [CONTRIBUTING.md](https://github.com/PortsMaster/PortMaster-New/blob/main/CONTRIBUTING.md) before writing any code. Check "What may be ported" first: it decides whether the port is accepted at all and whether it goes to [PortMaster-MV-New](https://github.com/PortsMaster-MV/PortMaster-MV-New) instead. Reviewers reject AI-built ports that break these rules without discussion.

## Package contract

A new port normally has this shape:

```text
ports/<name>/
  port.json
  README.md
  gameinfo.xml
  cover.jpg or cover.png
  screenshot.jpg or screenshot.png
  Port Name.sh
  <name>/
    licenses/
```

Follow the exact current schema and builder rather than copying this sketch literally. Check:

- port and payload directory names as in AGENTS.md's port layout (new ports: lowercase, no separators) and a correctly named top-level launcher;
- `gameinfo.xml`, `port.json`, README, cover, and screenshot agreement, with image sizes from AGENTS.md's pre-PR checklist;
- flat license files for every bundled or linked component;
- LF line endings for `.sh`, `.ini` and `.gptk` files;
- no `.DS_Store`, nested duplicate payload, `.gitkeep`, build cache, or source-control metadata;
- no raw file over the current PortMaster size limit; `tools/build_data.py` splits larger files into `.part.NNN` chunks (50 MB by default);
- exact architecture, resolution, availability, and runtime metadata. PortMaster hides a port whose `min_glibc` is newer than the device's glibc, and hides `exp: true` ports unless the user shows experimental ports; set `min_glibc` as CONTRIBUTING.md describes;
- launcher committed as mode 644; repair executable bits for shipped target binaries at launch when needed;
- launcher and patcher scripts free of one-CFW paths such as `/mnt/mmc`, `/storage/roms` or `ROMS/Ports`: derive paths from `$directory` and the game directory;
- scripts no longer than recent accepted ports of the same type, with a reason for every non-standard line.

Check out only the port with `tools/pmsetup.sh` and build test zips with `tools/build_release.py --quick-build <port>`, as CONTRIBUTING.md describes. `build_release.py --do-check` fails on errors and on any warning, such as a genre outside PortMaster's list. It does not check image sizes, CRLF, symlinks, licenses or the size limit, and PR CI runs a script that is not in the repository, so run AGENTS.md's pre-PR checklist yourself. Do not hand-build a zip if the project already integrates those tools.

Run [pmcheck](https://github.com/PortsMaster/pmcheck), the PortMaster team's packaging checker, on the test zip and, with `--pr`, on the port's source folder before submitting. Fetch the current version each time, and check each finding against the rule it cites.

## Launcher contract

Use the established control-folder discovery. Then:

1. source `control.txt`;
2. set flags needed by the CFW module, such as `PORT_32BIT`, before sourcing `mod_${CFW_NAME}.txt`;
3. source only documented PortMaster helpers;
4. call `get_controls`;
5. derive the game directory from `/$directory/ports/...`;
6. redirect only the app's own HOME/XDG/save paths, and only after `get_controls`: `control.txt` and `get_controls` read files under `$HOME`;
7. export `SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"` for SDL game-controller consumers;
8. use `$GPTOKEYB2` for the exit chord and, with a `<portdir>.ini`, for key translation; classic `$GPTOKEYB` with a `.gptk` stays only in ports that already use it;
9. call `pm_platform_helper` immediately before launching the executable;
10. wait for the application and end through `pm_finish`.

muOS's `control.txt` derives `$directory` from the launcher's own path (PortMaster 2026.06.23), so a test launcher has to be on the SD card; from `/tmp` the paths are wrong.

PortMaster's patcher (`PATCHER_FILE`) shows a dialogue and starts the script after A is pressed twice, and waits for A at the end. The script inherits the signal mask of SDL's threads, which blocks HUP, INT, QUIT, PIPE, ALRM, TERM, CHLD, WINCH, VTALRM and PROF: closing the patcher only shows as a failing write to stdout.

Do not add a competing trap or broad `pkill` cleanup. PortMaster owns gptokeyb cleanup and CFW-specific finalization.

Use `$ESUDO` instead of hardcoding `sudo`. Use `bind_directories` or `bind_files` when PortMaster supplies them; symlinks are not reliable on every exFAT-backed home or ROM volume.

## Dependencies and runtimes

- Prefer the exact PortMaster runtime key when an official runtime provides the dependency.
- Do not bundle SDL2, GPU drivers, libc, or other core system libraries.
- Bundle a library only after `readelf`/`ldd` and target evidence show that supported CFWs do not provide a compatible one.
- Record provenance and license terms for patches, runtimes, libraries, and assets.
- Keep 32-bit and 64-bit dependencies separate and verify the interpreter and symbol-version requirements.
- PortMaster's Mono runtime (`mono-sgen`) exports about 15,000 LLVM symbols. A Mesa that loads `libLLVM` binds to them and Mono ports crash with SIGSEGV in `SDL_CreateWindow` (DuoDeck, Arch Mesa 26.3.1, PortMaster 2026.11.17). A Mesa built with `-Dllvm=disabled` runs them.
- PortMaster's `renpy_8.3.4` runtime is not the official build: Python 3.12.8, Cython 3.0.11, `config.gl_enable = False`, so games draw in software (130 to 175 ms per frame on an RG35XX-SP). Its compiled part is from a Ren'Py commit of February or March 2025 and reads `config.mipmap`, which its 8.3.4 Python files lack; the GL renderer works once that is set (`renpy.config.mipmap = True`) together with `gl_enable`. `renpy_8.1.3` has the official 8.1.3 Python files with a separately built `librenpython.so`, and uses the GPU.
- `renpy_8.1.3`'s `librenpython.so` is linked to `libGL.so.1` but takes no symbols from it. SpruceOS 4.7.0 on the Miyoo Flip has only a 32-bit one, so ports on that runtime do not start there; an empty 64-bit library with that soname, last in `LD_LIBRARY_PATH`, is enough. `renpy_8.3.4` does not need it.
- For an in-game settings menu or a performance overlay (fps, frame time, CPU/GPU load, temperatures), use [sbc-port-overlay](https://github.com/Producdevity/sbc-port-overlay). It is a static C library with a C ABI: the port passes SDL events to it and calls it right before each buffer swap. Integration: [docs/api.md](https://github.com/Producdevity/sbc-port-overlay/blob/master/docs/api.md). An engine the port does not build but that loads the system SDL2, such as PortMaster's `renpy_8.1.3`, gets it from the preload shim ([docs/api.md](https://github.com/Producdevity/sbc-port-overlay/blob/master/docs/api.md#preload-shim)). Producdevity's ports include the overlay by default; in other projects add it only when the user asks.

## Controls

`get_controls` and the frontend-generated SDL database are the compatibility layer. Do not replace them with device-model hardcoding.

When `get_controls` does not know the controller it puts the whole `gamecontrollerdb.txt` (460 KB) into `SDL_GAMECONTROLLERCONFIG`, and `exec` fails because Linux limits one environment string to 128 KiB (DuoDeck, PortMaster 2026.11.17). Keep only the connected controllers' lines in the CFW module.

Use native SDL game-controller input when the application supports it. Use gptokeyb2 for keyboard/mouse translation, controller emulation, text entry, or a managed exit chord. A `.ini` (gptokeyb2) or `.gptk` (classic gptokeyb) mapping describes the game's logical actions. The firmware and PortMaster provide the physical-device mapping.

gptokeyb2 creates virtual input devices only with `-c <file>.ini` (keyboard and mouse) or `-x` (keyboard, mouse and a controller). Without either it only watches for the exit chord: Start plus `HOTKEY`, which is Back unless set; PortMaster's `control.txt` sets `l3` or `guide` on some RK3326 devices. Classic gptokeyb creates a device only with `-c`, `xbox360`, `textinput` or `TEXTINPUTINTERACTIVE=Y`.

The gptokeyb2 exit chord (`process_kill` in gptokeyb2 `src/util.c`, commit 647b46f) sends SIGKILL at once: `pkill -9` on the process name, or `kill -9` per `pgrep -f` match with `-X` or `NO_PKILL`. The game cannot save on the way out, so save as it plays. `pkill` without `-f` matches the 15-character kernel process name, so keep the binary name within 15 characters. Classic gptokeyb (`doKillMode` in gptokeyb `src/util.cpp`, commit 5b1284e) runs `pkill -f`, waits 3 s, then `pkill -9`.

Launchers start `$GPTOKEYB2 "name.aarch64"` (or `$GPTOKEYB`), so `pgrep -f name.aarch64` also matches gptokeyb. Match the game itself with `^./name.aarch64`.

## Development deploys

Prefer two explicit paths:

- **Release-install test:** build the real PortMaster archive and queue it in the CFW's discovered autoinstall directory. Open PortMaster from the frontend to process it. Calling `harbourmaster install` over SSH skips the launcher's post-install hooks. On muOS, `PortMaster.sh` then runs `muos/image_smash.txt`, which converts harbourmaster's `<Name>-pre.*` catalogue copies into the `<Name>.png` box art and previews that muOS shows. After an SSH install, run that hook, or the same conversion for the installed port only.
- **Fast development sync:** stage files with temporary names, validate destination roots, preserve user game data/config/saves/logs, then rename atomically where the filesystem supports it.

Do not use `rsync --delete` without narrow excludes for user-owned data. Do not treat a direct file sync as proof that a fresh PortMaster installation works.

### Resolve the autoinstall queue

PortMaster's launcher defines the queues, normally `$controlfolder/autoinstall`
and `/$directory/ports/autoinstall`. CFWs supply installation and storage defaults;
the installed launcher is authoritative. Common control-folder queues are:

| Firmware/integration | Common autoinstall directory |
| --- | --- |
| KNULLI | `/userdata/system/.local/share/PortMaster/autoinstall` |
| muOS | `/mnt/mmc/MUOS/PortMaster/autoinstall` |
| ROCKNIX / AmberELEC | `/roms/ports/PortMaster/autoinstall` (often also accessible under `/storage/roms`) |
| ArkOS / dArkOS variants | `/roms/tools/PortMaster/autoinstall`, the second-card `/roms2/tools` equivalent, or `/opt/system/Tools/PortMaster/autoinstall` |
| SpruceOS on Miyoo Flip | `/mnt/SDCARD/Persistent/portmaster/PortMaster/autoinstall` |

Use [resolve_portmaster_autoinstall.sh](../scripts/resolve_portmaster_autoinstall.sh)
for bounded, read-only discovery on the target:

```sh
ssh -o BatchMode=yes -o ConnectTimeout=8 HOST sh -s < "$SKILL_DIR/scripts/resolve_portmaster_autoinstall.sh"
```

It checks known installation directories for a readable `control.txt` next to
`harbourmaster` (muOS 2601.0 also has a copy of `control.txt` alone in
`/roms/ports/PortMaster`), treats
symlink/bind-mount aliases of the same installation as one, and returns its
existing writable `autoinstall` queue. It does not source `control.txt`, run
device-info probes, create directories, or launch anything. Multiple distinct
installations fail instead of selecting an arbitrary one. If the queue is
missing, initialize PortMaster through the firmware frontend.

Discovery stays in this skill. Resolve the queue for the chosen host, then pass
the result explicitly to a project deploy script that accepts
`PORTMASTER_AUTOINSTALL`:

```sh
host=YOUR_SSH_HOST
queue=$(ssh -o BatchMode=yes -o ConnectTimeout=8 "$host" sh -s \
  < "$SKILL_DIR/scripts/resolve_portmaster_autoinstall.sh") || exit 1
PORTMASTER_AUTOINSTALL="$queue" scripts/deploy.sh "$host" build/bioshock.zip
```

Keep discovery and deployment as separate commands so failed discovery stops
before uploading. Project scripts validate the supplied destination and upload;
they do not need the skill installed, a copied resolver, or a host-to-path
configuration file. Keep firmware defaults and discovery logic here rather
than duplicating them in individual ports.

An explicit absolute queue argument to the resolver bypasses discovery for
custom layouts or another queue supported by the installed launcher. Validate
any supplied destination before interpolating it into an SSH command. Keep
actual device-specific exceptions in project-local notes rather than adding
generated files to global dotfiles.

The [upstream generic launcher](https://github.com/PortsMaster/PortMaster-GUI/blob/main/PortMaster/PortMaster.sh)
selects the control folder; [its shared launch hooks](https://github.com/PortsMaster/PortMaster-GUI/blob/main/PortMaster/utils/pm_launch.txt)
define the default queues. Firmware-specific launchers may override them.

### SpruceOS

SpruceOS's PortMaster integration is unofficial and its own documentation describes port compatibility as hit-or-miss. On Miyoo Flip, the current launcher keeps PortMaster under `/mnt/SDCARD/Persistent/portmaster`, ports under `/mnt/SDCARD/Roms/ports`, and starts ports with `HOME=/mnt/SDCARD/Saves/flip/home`. It replaces generated `control.txt` files when PortMaster starts, so change the source integration or the port itself, not a generated copy. From 4.5.6 PortMaster's standard launcher header works there without a Spruce branch. Verify input, architecture, libraries, and frontend return on the device before claiming support.

## Submission matrix

Test the CFW Tests and Resolution Tests checklists in PortMaster-New's [PR template](https://github.com/PortsMaster/PortMaster-New/blob/main/.github/PULL_REQUEST_TEMPLATE.md), and fill in its Authorship & Testing section, marking the parts an AI wrote. At minimum distinguish:

- aarch64 and armhf;
- glibc and older-kernel limitations;
- muOS, KNULLI, ROCKNIX, AmberELEC, ArkOS, dArkOS variants, and other declared CFWs;
- 640x480, widescreen, square, rotated, and external-display behavior;
- no-stick, one-stick, and two-stick devices where controls depend on them.

Unsupported combinations belong in metadata and user documentation, backed by a concrete limitation.

## Current primary sources

- <https://portmaster.games/contribute/>
- <https://portmaster.games/contribute/porting/packaging/>
- [gptokeyb](https://github.com/PortsMaster/gptokeyb)
- [PortMaster-New agent instructions](https://github.com/PortsMaster/PortMaster-New/blob/main/AGENTS.md) and [contributing guide](https://github.com/PortsMaster/PortMaster-New/blob/main/CONTRIBUTING.md)
- [pmcheck](https://github.com/PortsMaster/pmcheck)
- [gptokeyb2](https://github.com/PortsMaster/gptokeyb2)
- [PortMaster-GUI `control.txt`](https://github.com/PortsMaster/PortMaster-GUI/blob/main/PortMaster/control.txt)
- [PortMaster-GUI `funcs.txt`](https://github.com/PortsMaster/PortMaster-GUI/blob/main/PortMaster/funcs.txt)
- [PortMaster-GUI CFW modules](https://github.com/PortsMaster/PortMaster-GUI/tree/main/PortMaster) (`mod_${CFW_NAME}.txt`)

Read these from the public upstream repositories rather than assuming a local checkout exists. For reproducible work, record the upstream commit and use commit-pinned links in validation notes.
