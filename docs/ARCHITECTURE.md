# Architecture Overview

YoutubeLiveChatMonitor uses a **multi-process, shared-submodule architecture**. Rather than dynamically importing plugins into a single Python process, the launcher (`YTChatMon.py`) reads the list of active modules from `YTChatMon.toml` and runs each module in its own OS process.

## High-Level Flow

```text
YTChatMon.toml
     │
     ▼
YTChatMon.py (main)
  ├─ reads [MODULES].MODULE_LIST
  └─ spawns subprocess per module: python3 <EXECUTABLE> --streamid <STREAM_ID>
        │
        ├──► YTChatMon_Module_TTSbot.py
        │       ├─ loads voices (LimitedEnglishVoices.txt) & users (chatuser_config.toml)
        │       ├─ caches beep.mp3
        │       └─ calls chatreader(TTSmessage, streamid, "TTSbot")
        │             └─ pytchat stream ──► TTSmessage(message) ──► edge_tts + ffplay
        │
        └──► YTChatMon_Module_LogMessages.py
                └─ calls chatreader(log_message, streamid, "LogMessages")
                      └─ pytchat stream ──► log_message(message) ──► MESSAGE_LOGFILE
```

## Core Components

### 1. Launcher (`YTChatMon.py`)

- Loads `YTChatMon.toml` via `readconfig("YTChatMon.toml")`.
- Initializes its event log at `[YTChatMon].EVENTLOG`.
- Resolves the target YouTube stream ID in priority order:
  1. `--streamid` CLI flag
  2. `[GLOBAL].STREAMID` in `YTChatMon.toml`
  3. Hardcoded fallback `"PCOOSewAYMc"`
- Iterates over `[MODULES].MODULE_LIST`, resolves `ALL_CONFIG[module]["EXECUTABLE"]`, and spawns each module via `subprocess.Popen(["/usr/bin/env", "python3", executable, "--streamid", streamid])`.
- Waits for all child processes to finish; on `KeyboardInterrupt` or unexpected exception, kills any still-running child processes in `finally`.

### 2. Configuration Submodule (`YTChatMon_Submodule_Configfile.py`)

- `ConfigObject(dict)`: Subclasses `dict` so nested TOML tables support both key lookup (`cfg["TTSbot"]["BEEP"]`) and attribute access (`cfg.TTSbot.BEEP`). Missing attributes raise `AttributeError`.
- `config2object(config)`: Recursively converts nested dictionaries into `ConfigObject` instances.
- `readconfig(config_filename)`: Opens the TOML file in binary mode, parses it with `tomlkit.load`, and returns the root `ConfigObject` (or raises `FileNotFoundError` if missing).

### 3. Chat Reader Submodule (`YTChatMon_Submodule_ChatReader.py`)

- Exposes `chatreader(message_handler, streamid, caller_module_name)` and `chatreader2(...)`.
- Creates a `pytchat.create(video_id=streamid)` stream and polls `chat.get()` while `chat.is_alive()` is true.
- Deduplicates messages using `ots` (old timestamp): only messages where `message.timestamp > ots` are passed to `message_handler(message)`, after which `ots` is updated.
- Return codes from `chatreader2`:
  - `99`: `chat.is_alive()` was `False` initially (stream ended or offline). `chatreader` prints a notice and exits the retry loop cleanly.
  - `88`: `chat.raise_for_status()` raised an exception after exiting the `while chat.is_alive()` loop. `chatreader` logs the issue and restarts `chatreader2`.
- `KeyboardInterrupt` exits the `chatreader` loop cleanly.

### 4. TTSbot Module (`YTChatMon_Module_TTSbot.py`)

Processes each incoming `pytchat` message in `TTSmessage(message)`:

1. **Author lookup (`get_author_info`)**:
   - Strips the leading `@` from `message.author.name`.
   - For first-time users, pops a voice from `ALLVOICES` (reloading `LimitedEnglishVoices.txt` if empty), derives `TTSname` by replacing `_` with spaces, applies default pitch/rate/volume, overlays any `[predefined_users]` entry from `YTChatMon.toml`, saves to `chatuser_config.toml`, and pre-generates `"<TTSname>  says"` audio via `edge_tts`.
2. **Inactivity beep (`check_beep`)**:
   - If `CONFIG.BEEP == "Enabled"` and `time.perf_counter() - LASTTIME > CONFIG.BEEP_RESET_DELAY`, plays `BEEP_AUDIO` (`beep.mp3`) via `ffplay` and sleeps for the remainder of `BEEP_PAUSE`.
3. **Speaker transition**:
   - If `LASTUSER != user_info.name`, attaches the cached `"<TTSname>  says"` presentation bytes so the audio stream plays `"<TTSname>  says"` before the message body.
4. **Duplicate word/emoji compression (`remove_duplicate_words`)**:
   - Normalizes `::` into `: :` and collapses consecutive identical tokens depending on `REMOVE_DUPLICATE_WORDS`:
     - `"emojii_only"`: collapses consecutive `:emoji:` tokens (e.g., `:snake: :snake:` -> `2 :snake:`).
     - `"all"`: collapses all consecutive identical words/tokens.
     - `"Disabled"` (or any other value): leaves message text unchanged.
5. **Audio streaming (`generate_and_play_audio`)**:
   - Opens an `ffplay -nodisp -autoexit -loglevel quiet -i pipe:0` subprocess, writes presentation bytes (if any), streams `edge_tts.Communicate` audio chunks into `stdin`, and updates `LASTTIME`.

### 5. LogMessages Module (`YTChatMon_Module_LogMessages.py`)

- Initializes `YTChatMon.toml` `[LogMessages]` config and logger.
- Calls `chatreader(log_message, ARGS.streamid, "LogMessages")`.
- `log_message(message)` appends one line per message to `CONFIG.MESSAGE_LOGFILE`:
  ```text
  <message.datetime> <message.timestamp> [<message.author.name>]- <message.message>
  ```

### 6. Commander Submodule (`YTChatMon_Submodule_Commander.py`) — Work in Progress

`YTChatMon.toml` already defines `[BotCommander]`, `[Commander_TTSbot]`, and `[Commander_TTSbot_commands]` (with `COMMAND_PREFIX = ":maple_leaf:"`), intended to let modules inspect messages starting with a configured prefix and dispatch commands (`MuteMe`, `UnmuteMe`, `ChangeMyVoice`, `SpeakAll`, `SpeakPrefix`).

> [!IMPORTANT]
> `YTChatMon_Submodule_Commander.py` is currently an incomplete stub containing placeholder syntax (`def start_commander(...)` and `def commander(, message)`). It is not yet wired into `TTSbot` or `LogMessages`.

### 7. Logging Utilities (`logger/`)

- `logger/logger.py`: `get_logger(logger_name, level=DEBUG, log_filename="")` creates a `logging.Logger` writing formatted entries (`%(asctime)s - %(name)s - %(levelname)s - %(message)s`) to `log_filename` (defaulting to `<logger_name>.log`).
- `logger/colors.py`: Provides ANSI escape constants (`HEADER`, `OKBLUE`, `OKCYAN`, `OKGREEN`, `WARNING`, `FAIL`, `ENDC`, `BOLD`, `UNDERLINE`) for console output.
