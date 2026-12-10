# KNULLI device operations

Inspect the installed release before using a remembered Batocera or KNULLI
path. Services, persistence, storage filesystems, and frontend helpers vary
between releases.

## Frontend-owned launch

KNULLI's EmulationStation fork serves a loopback API on port 1234
([source](https://github.com/knulli-cfw/batocera-emulationstation/blob/f7c5ae103815761ccd34bc55b021c6e150442c96/es-app/src/services/HttpServerThread.cpp#L564);
Batocera and ROCKNIX's `emulationstation-next` carry the same handlers). Over
SSH:

1. `curl -s -m 3 http://127.0.0.1:1234/isIdle` must return `[ true ]`.
2. After installing or renaming an item, `GET /reloadgames`; it runs
   asynchronously on the UI thread. With `SaveGamelistsOnExit` on (default) it
   first writes unsaved metadata (play counts after a launch) over
   `gamelist.xml`
   ([`deleteSystems`](https://github.com/knulli-cfw/batocera-emulationstation/blob/f7c5ae103815761ccd34bc55b021c6e150442c96/es-app/src/SystemData.cpp#L1223);
   ROCKNIX's fork does the same), replacing a hand edit of that entry. Reload
   once, edit the file, then reload again. An SSH install gets no
   cover or description: PortMaster's installer merges the port's
   `gameinfo.xml` into the gamelist.
3. `curl -s -m 5 -d '/userdata/roms/ports/<Name>.sh' http://127.0.0.1:1234/launch`.
   The body must equal a loaded gamelist entry's full or relative path. A match
   is launched on the UI thread through the normal launcher. An unknown path
   gets an empty reply and launches nothing.
4. Confirm with `GET /runningGame` and the process tree. Exit through the
   application; `GET /emukill` is the fallback.

Probe the installed build first: the API is compiled in, but endpoints can
differ between releases.

Some builds provide `/etc/init.d/S31emulationstation` with `stop`, `start`,
`suspend`, and `resume` actions. Inspect that script before an explicitly
authorized isolated test. Never start `emulationstation` directly. A successful
`start` return is not restoration proof; wait for the normal process chain and
responsive frontend.

## SSH and persistence

Starting with Scarab, SSH is a service enabled under **System Settings ->
Services**. The documented account is `root`. The default password is `linux`,
but Security settings expose the effective password and security enforcement
can change it.

KNULLI keeps user data under `/userdata`; system changes outside it are not
persistent unless deliberately preserved. On the measured RG40XX-H build
`/userdata` is exFAT through FUSE: run `sync` after restoring launchers or
deleting staged files, or a hang can revert them. A large delete there failed once
with an I/O error on one file and succeeded on retry; check what remains. Before installing an authorized key,
inspect both `/root/.ssh` and `/userdata/system/.ssh`. Do not assume one resolves
to the other.

On a measured Scarab 2026-05-11 RG40XX-H build, Dropbear read
`/root/.ssh/authorized_keys` from the volatile root overlay. A key under
`/userdata/system/.ssh` was not active after boot. That build needed a narrow
user service under `/userdata/system/services` to copy the persistent key into
the live root directory and apply `0700`/`0600` modes. Do not generalize that
workaround: first inspect the installed Dropbear process and filesystem layout.

Do not run `knulli-save-overlay` merely to retain a key. It persists unrelated
root changes as well. On builds where `/root/.ssh` resolves into `/userdata`,
install the key there directly. An exFAT userdata filesystem cannot preserve
Unix modes on the persistent source, so verify permissions on the live copy.
Test batch-mode login immediately and after reboot. A different SD card or
selected userdata device has separate SSH state.

## Controller environment

KNULLI's launcher can generate `SDL_GAMECONTROLLERCONFIG`. Preserve the final
value through PortMaster and inspect the application's process environment when
controller semantics matter. A mapping observed in an SSH shell is not proof
of what the application inherited.

On a measured Batocera 42 RG40XX-H build, evemu was absent; `input_event`
records written to the built-in controller's evdev node (`event1`) reached
EmulationStation, the PortMaster LÖVE patcher and SDL ports. ES's
`es_input.cfg` pairs each SDL button index (`id`) with its evdev `code`: SDL
`a` in PortMaster's generated `/tmp/gamecontrollerdb.txt` was index 4, code 305,
while ES's own `a` was 304. `fbgrab` captured a fullscreen GLES port on that
build; its loading frames were black. On Scarab 2026-05-11 (SDL 2.32.8), `guide`
was index 11: key 312 reached a port as SDL `guide`; 316 did not. There
`sdl2-jstest -e 0` showed SDL index = code − 301 for 304–312: `back` 310 (9),
`start` 311 (10). Holding 310+311 made gptokeyb2 exit the port.

## Silence audio

The volume path is `knulli-audio setSystemVolume`, which sets the PulseAudio
default sink. Record `knulli-audio getSystemVolume`, silence with
`knulli-audio setSystemVolume 0`, and restore the recorded level before handing
the device back. Its `mute` action sets a separate sink mute flag; do not use
it, and do not toggle codec switches. On a measured RG40XX-H build the speaker
played while the codec's `SPK` switch read off: the `h700` startup branch of
`/usr/bin/knulli-audio` configures the DAC output mixers and `LINEOUT` and never
sets `SPK`. Read the installed script before interpreting switch states.

Official references:

- [KNULLI SSH](https://knulli.org/configure/ssh/)
- [KNULLI networking and security](https://knulli.org/configure/networking/)
- [KNULLI patches and overlays](https://knulli.org/configure/patches-and-overlays/)
- [KNULLI storage partitioning](https://knulli.org/guides/partitioning/)
