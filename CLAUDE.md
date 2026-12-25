# CLAUDE.md

Guidance for AI assistants working in this repository.

A Python 3.12 asyncio service that links a Rako lighting bridge to Home Assistant over MQTT. It runs as a Docker container.

## Read first

- `DOCS.md`: the guide for non-technical users, shown in the app. Keep it free of jargon, with one action per step.
- `docs/known-issues.md`: confirmed bugs. Check here before diagnosing something new.
- `docs/development.md`: startup, code map, how to run the tests, what they do not cover
- `docs/protocol.md`: Rako message formats, checked against Rako's documents and live traffic
- `docs/blinds.md`: **required before touching blinds or covers**
- `docs/mqtt.md` and `docs/home-assistant.md`: topics, payloads and entities
- `CLAUDE.local.md` (not in git): details of the live installation, if present

`docs/archive/` is history. It describes features that do not exist, so do not use it as a source.

## Rules

- This repository is public. Keep addresses, room names and credentials of real installations out of it; put them in `CLAUDE.local.md`.
- For protocol questions, use Rako's documents (`docs/vendor/README.md`) and captured traffic, not older notes in this repository.
- `home-assistant/` holds local source checkouts, is ignored by git and is not part of this project.
- Rebuilding replaces `rakomqtt:latest`. Tag the current image first, as described in `docs/docker.md`.
- When behaviour changes, update the matching document. When a known issue is fixed, remove it from `docs/known-issues.md`.
- In documentation, state only what has been checked, and say when something is untested.

## Things that are easy to get wrong

- The level cache holds scene presets, not current levels.
- `STOP` means "fade button released". It does not stop a blind; scene 3 does.
- Channels typed "Blinds" in rooms of another type are not blinds. Never send them scene 3: it could switch a valve or light on.
- Before a release, run `test/integration/run.sh` (see `docs/development.md`).
- Status message checksums leave out the length byte; command checksums include it.
- Cover state must be `open`, `closed`, `opening`, `closing` or `stopped`, or JSON with a `value_template`.
- MQTT discovery and state messages are retained, so old ones outlive code changes.
