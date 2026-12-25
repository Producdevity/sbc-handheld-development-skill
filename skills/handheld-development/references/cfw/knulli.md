# KNULLI and Batocera

| Measured on | Build |
|---|---|
| RG40XX-H ([H700](../soc/h700.md)) | KNULLI Scarab 2026-05-11 (kernel 4.9.170, SDL 2.32.8) |

`/etc/os-release` calls this build `Batocera.linux 42`, with `OS_NAME="knulli"`.
`knulli-version` prints the KNULLI build.

Batocera derivatives share ancestry, not scripts or paths, and nothing here was measured on
Batocera itself. Services, storage filesystems and frontend helpers also vary between KNULLI
releases: inspect the installed one.

## Frontend-owned launch

EmulationStation serves a loopback API on port 1234
([source](https://github.com/knulli-cfw/batocera-emulationstation/blob/f7c5ae103815761ccd34bc55b021c6e150442c96/es-app/src/services/HttpServerThread.cpp#L564);
Batocera and ROCKNIX's `emulationstation-next` carry the same handlers). Endpoints can
differ between releases, so probe first. Over SSH:

1. `curl -s -m 3 http://127.0.0.1:1234/isIdle` must return `[ true ]`.
2. After installing or renaming an item, `GET /reloadgames`. It runs asynchronously on the
   UI thread.
3. `curl -s -m 5 -d '/userdata/roms/ports/<Name>.sh' http://127.0.0.1:1234/launch`.
   The body must equal a loaded gamelist entry's full or relative path. A match launches
   through the normal launcher. An unknown path gets an empty reply and launches nothing.
   For a name with an apostrophe, send the path on stdin with `-d @-`.
4. Confirm with `GET /runningGame` and the process tree. Exit through the application;
   `GET /emukill` is the fallback.

### Gamelist edits

With `SaveGamelistsOnExit` on (default), `/reloadgames` first writes unsaved metadata
(play counts after a launch) over `gamelist.xml`
([`deleteSystems`](https://github.com/knulli-cfw/batocera-emulationstation/blob/f7c5ae103815761ccd34bc55b021c6e150442c96/es-app/src/SystemData.cpp#L1223);
ROCKNIX's fork does the same) and replaces a hand edit of that entry. Reload once, edit the
file, then reload again.

An SSH install gets no cover or description: PortMaster's installer merges the port's
`gameinfo.xml` into the gamelist.

### Frontend service

Some builds provide `/etc/init.d/S31emulationstation` with `stop`, `start`, `suspend` and
`resume`. Inspect it before an explicitly authorized isolated test, and never start
`emulationstation` directly. A successful `start` return does not prove restoration: wait
for the normal process chain and a responsive frontend.

## Access

From Scarab on, SSH is a service under **System Settings -> Services**. The account is
`root` and the default password is `linux`; Security settings show the effective password,
and security enforcement can change it.

On Scarab 2026-05-11 (RG40XX-H), Dropbear reads `/root/.ssh/authorized_keys` from the
volatile root overlay, and a key under `/userdata/system/.ssh` is not active after boot. A
user service under `/userdata/system/services` can copy the persistent key into the live
root directory with `0700`/`0600` modes. On another build, first inspect the Dropbear
process, `/root/.ssh` and `/userdata/system/.ssh`. Where `/root/.ssh` resolves into
`/userdata`, install the key there directly.

- Do not run `knulli-save-overlay` to keep a key: it persists unrelated root changes too.
- exFAT cannot keep Unix modes on the persistent copy, so verify permissions on the live
  one.
- Test batch-mode login immediately and after reboot. Another SD card or userdata device
  has separate SSH state.

## Storage

User data is under `/userdata`; system changes outside it are lost unless deliberately
preserved. On the measured RG40XX-H `/userdata` is exFAT through FUSE. Run `sync` after restoring
launchers or deleting staged files, or a hang can revert them. A large delete can fail with
an I/O error on one file and succeed on retry: check what remains.

## Controls

Codes of the built-in controller (`Anbernic RG40XX-H Controller`, `event1`):

| SDL name in a port | Code | SDL index |
|---|---|---|
| `a` | 305 | 4 |
| `back` | 310 | 9 |
| `start` | 311 | 10 |
| `guide` | 312 | 11 |

- SDL index = code − 301 for 304-316. EmulationStation's `es_input.cfg` pairs each `id`
  (index) with its `code`.
- EmulationStation's own `a` is 304, not 305.
- 316 is the right stick click, not `guide`.
- Holding 310+311 makes gptokeyb2 exit the port.
- evemu is absent. `input_event` records written to `event1` reach EmulationStation, the
  PortMaster LÖVE patcher and SDL ports.

KNULLI's launcher can generate `SDL_GAMECONTROLLERCONFIG`. Preserve the final value through
PortMaster and read it from the application's process environment; an SSH shell does not
show what the application inherited.

## Capture

`fbgrab` captures a fullscreen GLES port. Its loading frames are black.

## Audio

Volume goes through `knulli-audio setSystemVolume`, which sets the PulseAudio default sink.

1. Record `knulli-audio getSystemVolume`.
2. Silence with `knulli-audio setSystemVolume 0`.
3. Restore the recorded level before handing the device back.

Do not use its `mute` action, which sets a separate sink mute flag, and do not toggle codec
switches. On the RG40XX-H the speaker plays while the codec's `SPK` switch reads off: the
`h700` startup branch of `/usr/bin/knulli-audio` configures the DAC output mixers and
`LINEOUT` and never sets `SPK`. Read the installed script before interpreting switch states.

## Sources

- [KNULLI SSH](https://knulli.org/configure/ssh/)
- [KNULLI networking and security](https://knulli.org/configure/networking/)
- [KNULLI patches and overlays](https://knulli.org/configure/patches-and-overlays/)
- [KNULLI storage partitioning](https://knulli.org/guides/partitioning/)
