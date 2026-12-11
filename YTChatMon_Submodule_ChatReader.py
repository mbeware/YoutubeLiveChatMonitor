"""Shared YouTube Live chat reader built on top of ``pytchat``."""

from logger import logger, colors
from pathlib import Path
import pytchat
from typing import Callable
from YTChatMon_Submodule_Configfile import readconfig, ConfigObject

MODULE_FOLDER = Path(__file__).resolve().parent
CONFIG = None
LOG: logger.Logger
ARGS = None
ALL_CONFIG: ConfigObject
MAIN_CONFIG_FILE = "YTChatMon.toml"


def start_logger(caller_module_name):
    """Initialize config and file logger for the calling module's chat reader."""
    global CONFIG
    global LOG
    global ARGS
    global ALL_CONFIG
    print(f"Loading config from {MAIN_CONFIG_FILE}")
    ALL_CONFIG = readconfig(MAIN_CONFIG_FILE)
    CONFIG = ALL_CONFIG.ChatReader

    print(f"SubModule_ChatReader ({caller_module_name}) - Logging event to {caller_module_name}.{CONFIG.EVENTLOG}")
    LOG = logger.get_logger(__file__, logger.DEBUG, f"{caller_module_name}.{CONFIG.EVENTLOG}")


def chatreader2(message_handler: Callable, streamid, caller_module_name):
    """Poll live chat for ``streamid`` and forward new messages to ``message_handler``.

    Returns ``99`` if the chat is not live initially, or ``88`` if ``pytchat``
    raises an error when checking stream status after exiting the poll loop.
    """
    global LOG
    print(f"SubModule_CHatReader - chatreader for ({caller_module_name}) started")
    start_logger(caller_module_name)
    chat = pytchat.create(video_id=streamid)
    ots = 0
    if chat.is_alive():
        while chat.is_alive():
            chatdata = chat.get()
            if chatdata:
                items = chatdata.items  # type: ignore

                for message in items:
                    if message.timestamp > ots:
                        message_handler(message)
                        ots = message.timestamp

        try:
            chat.raise_for_status()
        except Exception as e:  # type: ignore
            LOG.info("chatreader2 - chat data finished")
            LOG.critical(f"{caller_module_name} - SubModule_ChatReader2 - {type(e)}, {str(e)}")
            print(f"{colors.WARNING}** Error - Send this and all the logs to mbeware ****************{colors.ENDC}")
            print(f"SubModule_ChatReader2 - {type(e)}, {str(e)}")
            print(f"{colors.WARNING}*****************************************************************{colors.ENDC}")
            return 88
    return 99


def chatreader(message_handler: Callable, streamid, caller_module_name):
    """Run ``chatreader2`` in a resilient loop until the stream ends or is interrupted."""
    m = f"{colors.WARNING}{caller_module_name} - chatreader - escapted chatreader2, but recaptured in chatreader. sending execution back to charreader2{colors.ENDC}"
    while True:
        try:
            rc = chatreader2(message_handler=message_handler, streamid=streamid, caller_module_name=caller_module_name)
            if rc == 99:
                print(f"{colors.OKBLUE} Program ended because chat is not live anymore. ")
                break

            LOG.debug(m)
            print(f"{colors.WARNING}** Error - Send this and all the logs to mbeware ****************{colors.ENDC}")
            print(m)
            print(f"{colors.WARNING}*****************************************************************{colors.ENDC}")

        except KeyboardInterrupt:
            print(
                f'{colors.OKBLUE}** CTRL-C - you are breaking up with me? fine, just kill me then. What do you mean by {colors.BOLD}"that is what is going to ha{colors.ENDC}{colors.OKBLUE}/{colors.FAIL}PROCESS TERMINATED{colors.OKGREEN} ;-){colors.ENDC}'
            )
            break
        except Exception as e:
            LOG.critical(f"{caller_module_name} - SubModule_ChatReader - {type(e)}, {str(e)}")
            print(f"{colors.WARNING}** Error - Send this and all the logs to mbeware ****************{colors.ENDC}")
            print(f"SubModule_ChatReader - {type(e)}, {str(e)}")
            print(f"{colors.WARNING}*****************************************************************{colors.ENDC}")
