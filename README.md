# YoutubeLiveChatMonitor

YTChatMon is a modular Python bot for monitoring YouTube Live chat streams in real time. A central launcher spawns independent module processes configured in `YTChatMon.toml`, and each module subscribes to incoming chat messages through a shared chat-reader submodule to trigger actions such as text-to-speech playback (`TTSbot`), chat transcript logging (`LogMessages`), and prefix-driven command handling (`Commander`, currently in progress).

## Features

- **Process-isolated module runner (`YTChatMon.py`)**: Reads `[MODULES].MODULE_LIST` from `YTChatMon.toml` and launches each enabled module as a separate Python subprocess with `--streamid`.
- **Shared YouTube chat reader (`YTChatMon_Submodule_ChatReader.py`)**: Uses `pytchat` to poll live chat, deduplicates messages by timestamp (`message.timestamp > ots`), automatically recovers from transient `chatreader2` errors, and stops cleanly when the chat is no longer live.
- **Text-to-Speech module (`YTChatMon_Module_TTSbot.py`)**:
  - Speaks incoming chat messages using `edge-tts` and `ffplay`.
  - Assigns each new user a voice from `LimitedEnglishVoices.txt` (rotating through the list when exhausted) and persists user settings to `chatuser_config.toml`.
  - Supports `[predefined_users]` overrides in `YTChatMon.toml` for custom spoken names (`TTSname`), voices, rates, pitches, and volumes.
  - Pre-generates `"<TTSname>  says"` announcement clips and only plays them when the active speaker changes.
  - Optionally plays a notification sound (`beep.mp3`) after `BEEP_RESET_DELAY` seconds of inactivity, followed by a short pause (`BEEP_PAUSE`).
  - Collapses repeated emojis (`emojii_only`) or repeated consecutive words (`all`) into `"<count> <token>"` before synthesis.
- **Message logging module (`YTChatMon_Module_LogMessages.py`)**: Appends formatted chat lines (`<datetime> <timestamp> [<author.name>]- <message>`) to `MESSAGE_LOGFILE`.
- **Extensible module & prefix design**: New modules follow a lightweight CLI + `chatreader` callback pattern, and `YTChatMon_Submodule_Commander.py` (WIP) lays the groundwork for prefix-triggered commands configured under `[BotCommander]` and `[Commander_<Module>]`.

> [!NOTE]
> If your chat has more than ~10–20 active viewers sending messages rapidly, TTS playback will fall behind because messages are synthesized and played sequentially.

## Requirements

- Python 3.12+ (uses `tomllib` / `tomlkit`, `dataclasses`, and modern typing)
- `ffmpeg` / `ffplay` installed and available on `PATH` (used by `TTSbot` to play audio streams and `beep.mp3`)
- Python packages listed in `requirements.txt`:
  - `pytchat`
  - `tomlkit`
  - `edge_tts`

## Installation

1. Clone the repository and enter the project directory:
   ```bash
   git clone <repository-url>
   cd YoutubeLiveChatMonitor
   ```
2. Install Python dependencies (a virtual environment is recommended):
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Verify `ffplay` is available if you use `TTSbot`:
   ```bash
   ffplay -version
   ```

## Quick Start

1. Review `YTChatMon.toml` and enable the modules you want under `[MODULES]`:
   ```toml
   [MODULES]
   MODULE_LIST = ["TTSbot", "LogMessages"]

   [GLOBAL]
   STREAMID = "wXxDFWgvTpw"
   ```
2. Run the main launcher with a YouTube video/stream ID (the value after `v=` in `https://www.youtube.com/watch?v=<STREAM_ID>`):
   ```bash
   python3 YTChatMon.py --streamid <STREAM_ID>
   ```
   If `--streamid` is omitted, `YTChatMon.py` falls back to `[GLOBAL].STREAMID` in `YTChatMon.toml`.
3. You can also run an individual module directly for testing or standalone use:
   ```bash
   python3 YTChatMon_Module_TTSbot.py --streamid <STREAM_ID>
   python3 YTChatMon_Module_LogMessages.py --streamid <STREAM_ID>
   ```
4. Press `Ctrl+C` to stop `YTChatMon.py` and terminate all running child module processes.

## Project Layout

| Path | Role |
| --- | --- |
| `YTChatMon.py` | Main entry point; reads `YTChatMon.toml` and spawns configured modules |
| `YTChatMon_Submodule_Configfile.py` | TOML loader (`readconfig`) and dict/attribute wrapper (`ConfigObject`) |
| `YTChatMon_Submodule_ChatReader.py` | `pytchat` polling loop with timestamp deduplication and error recovery |
| `YTChatMon_Submodule_Commander.py` | Work-in-progress prefix command dispatcher (currently an incomplete stub) |
| `YTChatMon_Module_TTSbot.py` | Text-to-speech module using `edge-tts` and `ffplay` |
| `YTChatMon_Module_LogMessages.py` | Plain-text chat message logger module |
| `logger/logger.py` | File logger factory (`get_logger`) |
| `logger/colors.py` | ANSI terminal color constants |
| `YTChatMon.toml` | Primary configuration file for all modules and submodules |
| `chatuser_config.toml` | Persisted per-user TTS voice, rate, pitch, volume, and spoken name |
| `LimitedEnglishVoices.txt` | List of Edge TTS English voice identifiers assigned to new users |
| `tests/` | Automated `unittest` suite (offline, mocked I/O and network) |
| `docs/` | Architecture, configuration reference, and module authoring guides |

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md) — Process model, data flow, and submodule contracts
- [Configuration Reference](docs/CONFIGURATION.md) — Every section and key in `YTChatMon.toml` and `chatuser_config.toml`
- [Adding Modules & Prefix Handlers](docs/ADDING_MODULES.md) — Step-by-step guide and starter template for new modules

## Running Tests

The test suite uses Python's built-in `unittest` framework and mocks external services (`pytchat`, `edge_tts`, and `ffplay`):

```bash
python3 -m unittest discover -s tests -v
```
