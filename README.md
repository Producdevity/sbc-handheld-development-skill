# SBC Handheld Development Skill

An [Agent Skill](https://agentskills.io/specification) for developing, packaging,
debugging and testing native Linux ARM handheld apps and PortMaster ports.
It includes guidance for muOS, KNULLI, ROCKNIX, SpruceOS, dArkOS, AmberELEC and DuoDeck,
plus bounded input automation, screen capture, controller probes and validation
helpers. Support and test coverage depend on the actual device and firmware.

## Install

With the [skills CLI](https://github.com/vercel-labs/skills):

```sh
npx skills add Producdevity/sbc-handheld-development-skill --skill handheld-development
```

Use `--global` for a user-wide installation and `--agent codex` (or another
supported agent) to choose the destination. Omit those options for interactive
project installation. The installed skill stays named `handheld-development`.
Invoke it with `$handheld-development` or ask for Linux handheld port work.

The command follows the [official installation reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-add).

Only [`skills/handheld-development`](skills/handheld-development) is installed:
`SKILL.md`, references, helper scripts, examples and schemas. This README, the
contribution guide, tests and CI stay in the repository.

## Develop from a checkout

Clone the repository anywhere and link the skill folder into your agent's skills
directory, so agent and manual edits change the same files:

```sh
git clone https://github.com/Producdevity/sbc-handheld-development-skill.git
mkdir -p ~/.claude/skills
ln -s "$PWD/sbc-handheld-development-skill/skills/handheld-development" ~/.claude/skills/handheld-development
```

Move an existing `handheld-development` folder out of the skills directory
first. A dotfiles repository can hold the checkout as a submodule and track the
link. If the agent's sandbox needs a real directory, install with the skills CLI
instead of a link.

### Update an older checkout

`SKILL.md` used to sit in the repository root. If the checkout or submodule itself is
your `handheld-development` skill folder, the agent no longer finds the skill after a
pull: move the checkout elsewhere and link the skill folder as above.

## Report a device

[devices.md](skills/handheld-development/references/devices.md) lists the known handhelds. If
yours is missing, ask your agent to draft an entry, or follow
[Report a device](CONTRIBUTING.md#report-a-device).

## Requirements

Host helpers use Python 3.10+ (standard library only), POSIX shell and OpenSSH.
Native controller helpers need matching Linux/SDL2 development headers
and a suitable cross compiler. Handheld tools are discovered on the installed
firmware; this repository does not bundle binaries, drivers or game assets.

## Validate

From the repository root, with Python 3.10 or newer as `python3`:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python tools/validate_skill.py
python -m unittest discover -s tests -v
```

The checks cover metadata, local links, JSON syntax and host helper behavior.
CI also checks shell and Linux C syntax; hardware compatibility requires
project-specific device tests. Keep shared resources portable and retain
project-specific probes, paths and evidence in that project's ignored files.

## License

[MIT](LICENSE), preserving the license from the original
[Producdevity/dotfiles](https://github.com/Producdevity/dotfiles) source.
Third-party firmware, tools and documentation linked by the skill retain
their own licenses.
