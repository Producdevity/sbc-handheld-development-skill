# Contributing

Agents read this skill before every handheld task, so one wrong sentence costs
every later session time. Add only what you have verified, as briefly as the
surrounding text.

## What to add

- A quirk, path, mapping, tool behavior or limit you measured on a device or
  read in the source of the component that decides it.
- A correction of something the skill states wrongly. Replace or delete the
  wrong text; do not add a caveat beside it.

Leave out guesses, unexplained single observations and anything the skill or
its linked upstream documents already say.

## Confidence

- Reproduce the result on the device, or cite the deciding source file at a
  commit or release.
- Scope it to what you tested: device, CFW and build (for example "RG40XX-H,
  ROCKNIX 20260801"), plus the PortMaster version when it matters. Do not
  generalize to other devices or builds.

## Where

Use the most specific existing file under `skills/handheld-development/`:

- the device index: `references/devices.md`;
- one chip (CPU, GPU, drivers, display engine): `references/soc/<soc>.md`;
- one CFW (paths, frontend, launch, input, audio): `references/cfw/<cfw>.md`;
- one device, only what its chip and CFW pages do not cover:
  `references/device/<device>.md`;
- deployment, launch, capture and logs: `references/device-operations.md`;
- packaging and launcher rules: `references/portmaster.md`;
- controllers and injected input: `references/input-automation.md`;
- crashes and debuggers: `references/debugging.md`;
- performance and hardware claims: `references/verification.md`.

Put it in the section it belongs to; keep each file's structure. Link to a fact
on another page instead of repeating it.

## Report a device

A device or firmware missing from `references/devices.md` can be added without a
maintainer owning it. An agent may draft the entry; the person who ran the device
decides whether to submit it.

1. From the repository root, run
   `ssh HOST sh -s < skills/handheld-development/scripts/probe_handheld.sh`.
2. Add a row under **Reported** in `references/devices.md`:

   | Device | SoC | Firmware and build | What was run |
   |---|---|---|---|
   | Example X1 | RK3566 | muOS 2606.0 | one port launched from the frontend, sound and controls checked |

3. Add facts that differ from the chip and CFW pages to a device page. Name the build for
   each fact.
4. Remove serials, MAC and network addresses, host names, accounts and personal paths.
5. Open a pull request, or fill in the
   [device report form](https://github.com/Producdevity/sbc-handheld-development-skill/issues/new?template=device-report.yml).

Entries stay **reported** until a maintainer repeats the measurements, then move to
**Verified**.

## Writing

Short declarative sentences in the present tense: "key 312 is `guide`", not "key 312
was observed". Use a table for values that differ by build or device. Name the build next
to the fact or in the page's "Measured on" table. No filler, hedging or narrative.

## Check and commit

Run the checks in [README.md](README.md#validate), then commit one finding or
one coherent group per commit, for example `docs(cfw/rocknix): grim capture
socket`. Push or open a pull request only as the repository owner allows.
