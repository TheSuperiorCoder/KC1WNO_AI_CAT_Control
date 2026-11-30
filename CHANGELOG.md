# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-11-30
Added a PTT button, fixed various Rig bugs when getting/setting PTT state.

## [0.1.0] - 2026-11-30
Tested on Yaesu FT-710, confirmed that the MacOS app works on real hardware.

## [0.1.0-alpha.2] - 2026-11-16
Added minor features.

### Added

- AI Agent can now search the band plan to make recommendations. It can be done both for the operator's current class (from the config file), and any hypothetical class too.
- Updated documentation.

## [0.1.0-alpha.1] - 2026-11-06

First release.

### Added

- Desktop app for controlling a radio through Hamlib's `rigctld`, with a live display of frequency, mode, passband, and power, refreshed every second.
- Manual controls for frequency entry, mode selection (USB, LSB, CW, FM, AM, PKTUSB), and power from 0 to 100%.
- FCC Part 97 license checks for frequency, mode, and power, covering Novice, Technician, General, Advanced, and Extra classes across 28 bands from 2200m to 1mm. Refused changes explain why and suggest the nearest permitted frequency.
- Local AI assistant, run through Ollama, that reads and changes the radio using tools that go through the same license checks as the manual controls.
- Quick commands such as `go to 14.260` or `cw`, which run instantly without calling the AI model.
- Flexible frequency entry in MHz, kHz, or Hz (for example `14.260`, `14.260.000`, `14260`, `14260000`).
- Automatic `rigctld` startup on launch and shutdown on exit. An existing listener on the configured port is reused.
- Fallback AI model (`llama3.2:3b`) used when the main model (`qwen3.5:4b`) can't be loaded.
- JSON config file, created from `config.example.json` on first launch, with the callsign, license class, maximum power, `rigctld` connection, radio, and model settings. The default setup uses the dummy radio, so the app can be tried without hardware.
- macOS `.dmg` and Windows `.exe` packaging, built by GitHub Actions.
- README with setup, configuration, and usage instructions.

### Known limitations

- No transmit (PTT) control. The app only changes frequency, mode, and power.
- Requires Ollama to be running. Without it, the chat box (including quick commands) is disabled, but the manual controls still work.
- `grid_square`, `antenna_gain_dbd`, and `config_version` appear in the example config but aren't used.
- Hamlib and Ollama aren't bundled with the packaged app and must be installed separately.

[0.1.0]: https://github.com/TheSuperiorCoder/KC1WNO_AI_CAT_Control/releases/tag/v0.1.0-alpha.1
