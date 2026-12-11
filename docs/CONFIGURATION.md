# Configuration Reference

All runtime configuration lives in `YTChatMon.toml` in the project root, alongside user-specific TTS state in `chatuser_config.toml` and the voice pool in `LimitedEnglishVoices.txt`.

## `YTChatMon.toml`

### `[MODULES]`

| Key | Type | Description |
| --- | --- | --- |
| `MODULE_LIST` | `list[str]` | Names of module sections to launch from `YTChatMon.py`. Each entry must have a matching `[<name>]` table with an `EXECUTABLE` key. |

Example:
```toml
[MODULES]
MODULE_LIST = ["TTSbot", "LogMessages"]
```

### `[GLOBAL]`

| Key | Type | Description |
| --- | --- | --- |
| `STREAMID` | `str` | Default YouTube stream/video ID used when `--streamid` is not passed on the command line. |

### `[YTChatMon]`

| Key | Type | Description |
| --- | --- | --- |
| `EVENTLOG` | `str` | Log file path used by `YTChatMon.py`. |

### `[ChatReader]`

| Key | Type | Description |
| --- | --- | --- |
| `EVENTLOG` | `str` | Suffix appended to `<caller_module_name>.` for chat reader logs (e.g., `TTSbot.ChatReader.log`). |
| `ERROR` | `str` | Flag present in config (`"True"`). |

### `[TTSbot]`

| Key | Type | Description |
| --- | --- | --- |
| `EXECUTABLE` | `str` | Script filename launched by `YTChatMon.py` (`"YTChatMon_Module_TTSbot.py"`). |
| `EVENTLOG` | `str` | Log file path for `TTSbot` events (`"YTChatMon_Module_TTSbot.log"`). |
| `TTSBOT_LOG` | `str` | Log filename setting in config. |
| `ENGLISH_VOICE_LIST` | `str` | Path (relative to module directory) to newline-separated `edge_tts` voice names (`"LimitedEnglishVoices.txt"`). |
| `CHATUSER_CONFIG_FILE` | `str` | Path to persistent per-user TTS config (`"chatuser_config.toml"`). |
| `PRESENTATION_VOICE` | `str` | `edge_tts` voice used to speak `"<TTSname>  says"` announcements. |
| `PRESENTATION_PITCH` | `str` | Pitch for presentation audio (e.g., `"+0Hz"`). |
| `PRESENTATION_RATE` | `str` | Speaking rate for presentation audio (e.g., `"+15%"`). |
| `PRESENTATION_VOLUME` | `str` | Volume adjustment for presentation audio (e.g., `"+0%"`). |
| `USER_PITCH_DEFAULT` | `str` | Default pitch assigned to newly seen chat users (e.g., `"+0Hz"`). |
| `USER_RATE_DEFAULT` | `str` | Default rate assigned to newly seen chat users (e.g., `"+15%"`). |
| `USER_DEFAULT_VOLUME` | `str` | Default volume assigned to newly seen chat users (e.g., `"+0%"`). |
| `BEEP` | `str` | `"Enabled"` to play a beep after long silences; any other value disables it. |
| `BEEP_SOUND` | `str` | Path to the beep audio file (`"beep.mp3"`). |
| `BEEP_RESET_DELAY` | `int`/`float` | Seconds of silence before playing the beep (`20`). |
| `BEEP_PAUSE` | `int`/`float` | Minimum seconds to pause after starting the beep before speaking (`1`). |
| `REMOVE_DUPLICATE_WORDS` | `str` | `"emojii_only"` (collapse consecutive `:emoji:` tokens), `"all"` (collapse all consecutive duplicate words), or `"Disabled"`. |
| `COMMAND_PREFIX` | `str` | Prefix reserved for TTSbot commands (e.g., `":speech_bubble:"`). |

### `[predefined_users]`

Overrides defaults when a user is first added to `chatuser_config.toml`. Each entry is a 5-element array:

```toml
[predefined_users]
# username (without leading @) = [TTSname, voice, rate, pitch, volume]
mbeware = ["em beware", "en-GB-RyanNeural", "None", "None", "None"]
```

Use `"None"` for any element that should keep its default/randomly assigned value.

> [!NOTE]
> `[predefined_users]` overrides are applied when a user is **first created** and saved to `chatuser_config.toml`. To re-apply overrides for an already saved user, remove or update their section in `chatuser_config.toml`.

### `[LogMessages]`

| Key | Type | Description |
| --- | --- | --- |
| `EXECUTABLE` | `str` | Script filename launched by `YTChatMon.py` (`"YTChatMon_Module_LogMessages.py"`). |
| `EVENTLOG` | `str` | Log file path for `LogMessages` events. |
| `MESSAGE_LOGFILE` | `str` | Output file where chat messages are appended. |
| `COMMAND_MESSAGE` | `str` | Reserved config option (`"Enabled"`). |

### `[BotCommander]`, `[Commander_TTSbot]`, `[Commander_TTSbot_commands]` (WIP)

Reserved configuration tables for `YTChatMon_Submodule_Commander.py`:
- `[BotCommander].CommanderList`: List of commander targets (e.g., `["TTSbot", "ActionBot"]`).
- `[Commander_TTSbot].COMMAND_PREFIX`: Trigger prefix for TTSbot commands (e.g., `":maple_leaf:"`).
- `[Commander_TTSbot_commands]`: Mapping from chat command names (e.g., `MuteMe`) to handler identifiers (e.g., `MuteUser`).

## `chatuser_config.toml`

Automatically managed by `YTChatMon_Module_TTSbot.py`. Each table key is the YouTube handle without the leading `@`:

```toml
[mbeware]
name = "mbeware"
TTSname = "em beware"
voice = "en-GB-RyanNeural"
rate = "+15%"
pitch = "+0Hz"
volume = "+0%"
```
