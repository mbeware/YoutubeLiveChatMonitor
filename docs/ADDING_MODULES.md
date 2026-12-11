# Adding Modules & Prefix Handlers

YTChatMon is designed so new behaviors can be added without modifying `YTChatMon.py` or `YTChatMon_Submodule_ChatReader.py`. Each module runs as its own process, reads its configuration section from `YTChatMon.toml`, and registers a callback with `chatreader(...)`.

## 1. Create the Module Script

By convention, module scripts live in the repository root and are named `YTChatMon_Module_<Name>.py`.

Your module should:
1. Read `YTChatMon.toml` via `readconfig("YTChatMon.toml")`.
2. Initialize logging via `logger.get_logger`.
3. Accept `--streamid` via `argparse` (falling back to `ALL_CONFIG["GLOBAL"]["STREAMID"]`).
4. Define a message handler function `handle_message(message)` that receives a `pytchat` chat item.
5. Start listening by calling `chatreader(handle_message, ARGS.streamid, "<ModuleName>")`.

### Starter Template (with Prefix Matching)

Below is a complete starter template for a module that only reacts to messages starting with a configured prefix (such as `!ping` or `:maple_leaf:`):

```python
import argparse
from pathlib import Path

from logger import logger
from YTChatMon_Submodule_ChatReader import chatreader
from YTChatMon_Submodule_Configfile import ConfigObject, readconfig

MAIN_CONFIG_FILE = "YTChatMon.toml"
CONFIG = None
LOG = None
ALL_CONFIG: ConfigObject


def handle_message(message):
    prefix = CONFIG.COMMAND_PREFIX
    text = message.message.strip()

    if not text.startswith(prefix):
        return

    command_body = text[len(prefix):].strip()
    parts = command_body.split()
    if not parts:
        return

    command = parts[0].lower()
    args = parts[1:]

    if command == "ping":
        LOG.info(f"Ping received from {message.author.name}: {args}")
        print(f"Pong -> {message.author.name}")


def main():
    global CONFIG, LOG, ALL_CONFIG

    ALL_CONFIG = readconfig(MAIN_CONFIG_FILE)
    CONFIG = ALL_CONFIG.MyPrefixModule
    LOG = logger.get_logger(__file__, logger.DEBUG, CONFIG.EVENTLOG)

    parser = argparse.ArgumentParser(description="Example prefix module")
    parser.add_argument("--streamid", help="Start monitoring the live stream")
    args = parser.parse_args()

    streamid = args.streamid or str(ALL_CONFIG["GLOBAL"]["STREAMID"])
    chatreader(handle_message, streamid, "MyPrefixModule")


if __name__ == "__main__":
    print(f"Module_MyPrefixModule - Version : {Path('version.txt').read_text()}")
    main()
```

## 2. Register the Module in `YTChatMon.toml`

Add your module name to `[MODULES].MODULE_LIST` and add a matching `[<ModuleName>]` table containing at least `EXECUTABLE`:

```toml
[MODULES]
MODULE_LIST = ["TTSbot", "LogMessages", "MyPrefixModule"]

[MyPrefixModule]
EXECUTABLE = "YTChatMon_Module_MyPrefixModule.py"
EVENTLOG = "YTChatMon_Module_MyPrefixModule.log"
COMMAND_PREFIX = "!"
```

When you run `python3 YTChatMon.py`, it will automatically launch `YTChatMon_Module_MyPrefixModule.py --streamid <STREAM_ID>` alongside your other enabled modules.

## 3. Useful `message` Attributes

`pytchat` passes chat items with the following commonly used attributes:

- `message.message`: Raw chat message text (YouTube custom/standard emojis appear as `:name:` tokens).
- `message.author.name`: Author display handle (e.g., `@username`).
- `message.author.isChatOwner` / `isChatModerator` / `isChatSponsor`: Author role booleans provided by `pytchat`.
- `message.timestamp`: Unix timestamp in milliseconds (used by `ChatReader` for deduplication).
- `message.datetime`: Formatted timestamp string.

## 4. Testing Your New Module

Write offline unit tests under `tests/` by invoking your handler function directly with lightweight fake message objects (e.g. `types.SimpleNamespace(message="!ping", author=SimpleNamespace(name="@alice"), timestamp=1000, datetime="2026-01-01 00:00:00")`) and mocking `chatreader` and `readconfig` in `main()` tests.
