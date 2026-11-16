# KC1WNO AI CAT Control

A desktop app that helps newly licensed US amateur radio operators control their radio and stay inside their license privileges. Set frequency, mode, and power by hand, or ask a local AI assistant in plain English. Every change is checked against the FCC Part 97 rules before it reaches the radio.

If a change isn't allowed, the app refuses it and explains why:

>You: Tune to 14.250.000 MHz

>Agent: Frequency 14250000 Hz exceeds current operator permissions for the Technician class. Nearest permitted frequency is 28.300 MHz

The AI model runs on your own computer through [Ollama](https://ollama.com), and the app talks to the radio through [Hamlib](https://hamlib.github.io)'s `rigctld`. The assistant doesn't support a cloud service or API key at this time.

## Features

- **Live radio display:** frequency, mode, passband, and power, refreshed every second.
- **Manual controls:** frequency entry, a mode selector (USB, LSB, CW, FM, AM, PKTUSB), and a power setting from 0 to 100%.
- **License checks:** frequency, mode, and power are validated for your class (Novice, Technician, General, Advanced, or Extra) across 28 bands from 2200m to 1mm.
- **AI assistant:** reads and changes the radio through tools that go through the same license checks as the manual controls.
- **Quick commands:** common requests like `go to 14.260` or `cw` run instantly, without calling the AI model.
- **Automatic `rigctld` startup:** the app starts `rigctld` when it launches and stops it on exit. If something is already listening on the configured port, the app uses that instead.
- **Model fallback:** if the main AI model can't be loaded, the app switches to a second one.

The app has no transmit (PTT) control. It only changes frequency, mode, and power.

## Requirements

- [Hamlib](https://hamlib.github.io) for `rigctld` (`brew install hamlib` on macOS)
- [Ollama](https://ollama.com), which must be running when you start the app
- Python 3.14, if building from source
- A radio supported by Hamlib

## Getting started

### Download the app

Tagged versions publish a macOS `.dmg` and a Windows `.zip` on the [Releases page](https://github.com/TheSuperiorCoder/KC1WNO_AI_CAT_Control/releases). Hamlib and Ollama aren't bundled, so install them separately.

### Run from source

```bash
git clone https://github.com/TheSuperiorCoder/KC1WNO_AI_CAT_Control.git
cd KC1WNO_AI_CAT_Control
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 -m cat_control.main
```

The first launch creates your config file. It starts with the ARRL callsign W1AW, a Technician license, and the dummy radio, so you can try the app without any hardware. If the AI model isn't installed yet, the app downloads it first, and the window won't appear until that finishes.

If Ollama isn't running, the chat box is disabled, including quick commands. The manual controls still work.

## Configuration

Settings are stored in `config.json`, in a folder that depends on how you run the app:

| How you run it | Config path |
| --- | --- |
| Packaged app on macOS | `~/Library/Application Support/KC1WNO CAT Control/config.json` |
| Packaged app on Windows | `%APPDATA%\KC1WNO CAT Control\config.json` |
| From source on macOS | `~/Library/Application Support/Python/config.json` |
| From source on Windows| `%APPDATA%\KC1WNO CAT Control\Python\config.json` |

These are separate files, so a change to one doesn't affect the other. When run from source, the app prints the path it's using at startup. A `config.json` in the repository root is not read.

If the file doesn't exist, the app creates it from [config.example.json](config.example.json). Restart the app after editing it.

| Setting | Description |
| --- | --- |
| `callsign` | Your callsign, shown in the welcome message. |
| `license_class` | `Novice`, `Technician`, `General`, `Advanced`, or `Extra`. |
| `max_power_w` | Your radio's maximum output in watts. The power percentage is scaled to this. |
| `rigctld.host`, `rigctld.port`, `rigctld.timeout` | Where to reach `rigctld`, and the connection timeout in seconds. |
| `rigctld.path` | Optional. Full path to `rigctld`, if the app can't find it.  |
| `radio.hamlib_model` | Hamlib model number. `1` is the dummy radio. Run `rigctl -l` to find yours. |
| `radio.serial_port`, `radio.baud` | Your radio's serial port and speed. |
| `model`, `fallback_model` | Default Ollama model and backup for the assistant. The defaults are `qwen3.5:4b` and `llama3.2:3b`. Both settings are required. |

`grid_square`, `antenna_gain_dbd`, and `config_version` are in the example file, but the app doesn't use them at this time.

### Connect a real radio

1. Find your radio's model number with `rigctl -l`.
2. Set `radio.hamlib_model`, `radio.serial_port`, and `radio.baud`.
3. Set `callsign`, `license_class`, and `max_power_w` to match your station.
4. Restart the app.

## Usage

### Entering frequencies

| You type | Read as | Result |
| --- | --- | --- |
| `14.260` | MHz, with three decimals | 14.260 MHz |
| `14.260.000` | MHz.kHz.Hz | 14.260 MHz |
| `14260` | kHz (1,000 to 999,999) | 14.260 MHz |
| `14` | MHz (below 1,000) | 14.000 MHz |
| `14260000` | Hz (1,000,000 and above) | 14.260 MHz |

The use of three decimals is reccomended. See [Known limitations](#known-limitations).

### Using the chat box

These commands run instantly, denoted with the symbol ⚡ to the left of the response:

| Action | Examples |
| --- | --- |
| Tune | `14.260`, `go to 14.260`, `tune to 7.074`, `qsy 14.074.000` |
| Set mode | `usb`, `lsb`, `cw`, `fm`, `am`, `pktusb` |

Anything else goes to the AI assistant, such as `what frequency am I on?` or `set the power to 50 watts`.

## System Diagram

```text
Manual controls ──────────────┐
Quick commands ───────────────┼──> Station ──> Rig ──> rigctld ──> Radio
AI assistant (through Ollama) ┘       │
                                      └──> Rules engine (band plan JSON)
```

Manual controls, quick commands, and the assistant all change the radio through `Station`, which runs the rules engine first before executing a command. The AI model never decides what's legal. If it requests something that isn't allowed, the rules engine refuses it, and the assistant explains the reason to the operator.

The rules come from [band_plans/privelleges.json](band_plans/privelleges.json), which is based on FCC Part 97 regulations, namely 47 CFR 97.301, 97.303(h), 97.305, 97.307(f), and 97.313, current as of 2026-10-19. It covers the contiguous United States (ITU Region 2). More regions will be added in future releases.

## Project layout

| Path | Purpose |
| --- | --- |
| [main.py](main.py) | Entry point. |
| [cat_control/app.py](cat_control/app.py) | PySide6 main window. |
| [cat_control/station.py](cat_control/station.py) | Applies the rules to each change and handles quick commands. |
| [cat_control/rules.py](cat_control/rules.py) | Rules engine. |
| [cat_control/agent.py](cat_control/agent.py) | Ollama assistant and its radio tools. |
| [cat_control/agent_worker.py](cat_control/agent_worker.py) | Runs the assistant on a background thread. |
| [cat_control/rig.py](cat_control/rig.py) | `rigctld` network client. |
| [cat_control/rig_utils.py](cat_control/rig_utils.py) | Frequency and power parsing. |
| [cat_control/rigctld_manager.py](cat_control/rigctld_manager.py) | Finds, starts, and stops `rigctld`. |
| [cat_control/config.py](cat_control/config.py) | Loads and validates the config file. |
| [cat_control/resources/op_enums.py](cat_control/resources/op_enums.py) | License classes. |
| [band_plans/privelleges.json](band_plans/privelleges.json) | US band plan and privileges data.  |

## Development

### Tests

```bash
pytest
```

The suite has 73 tests covering the rules engine, `Station`, and frequency parsing. None of them need a radio.

The `testing/` folder is currently listed in `.gitignore`, so a fresh clone doesn't include the tests. Without them, `pytest` instead collects `cat_control/cat_control_test.py`, a manual script that needs a live `rigctld`, and stops with a connection error.

### Building

To build the macOS app locally:

```bash
source build_macos.sh --version <version> --skip-tests
```
Alternatively, you can do it manually using pyinstaller and hdutil:
```bash
pyinstaller --windowed --name "KC1WNO CAT Control" --osx-bundle-identifier com.kc1wno.catcontrol --add-data "band_plans:band_plans" --add-data "config.example.json:." main.py
```

followed by:

```bash
mkdir -p dmg_staging
cp -R "dist/KC1WNO CAT Control.app" dmg_staging/
ln -s /Applications dmg_staging/Applications
```

to create a temporary staging directory. Finally, to build the .dmg, run:

```bash
hdiutil create -volname "KC1WNO CAT Control" -srcfolder dmg_staging -ov -format UDZO "KC1WNO-CAT-Control.dmg"
```
## Known limitations

- **Frequencies need three decimals:** `14.26` is read as 1.426 MHz, not 14.260 MHz. This also affects the assistant, because it sends frequencies as numbers, so 14.260 becomes 14.26 and the app refuses it as out of band.
- **Some band changes need an extra step:** frequency and mode are checked one at a time, so going from USB on 14.250 to PKTUSB on 14.074 is refused in either order. Switch to CW first, then tune, then set PKTUSB.
- **Signal width isn't checked:** only the frequency you tune to is validated. USB at 14.349 MHz passes even though the signal extends past the top of the band.
- **Some limits aren't enforced:** EIRP limits, antenna gain, and location-specific rules listed in the band plan notes are not applied.
- **Power quick commands go to the AI model:** `50 w` is recognized but not handled as a quick command, so the assistant handles it instead.
- **Changes made on the radio aren't checked:** the rules only apply to changes made through this app.
- **UI** The UI is incredibly basic, limiting its functionality.

## Disclaimer

This is a learning aid and doesn't replace knowing the rules. As the licensee, you're responsible for every transmission, so when in doubt, verify your privileges against the current FCC regulations.

## License

[MIT](LICENSE)
