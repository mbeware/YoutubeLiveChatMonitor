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
    global LOG
    global CONFIG
    print(f"SubModule_ChatReader ({caller_module_name}) - Logging event to {caller_module_name}.{CONFIG.EVENTLOG}")
    LOG = logger.get_logger(__file__, logger.DEBUG, f"{caller_module_name}.{CONFIG.EVENTLOG}")


def start_commander(caller_module_name, config_name)
    global CONFIG
    global ALL_CONFIG
    print(f"Loading config from {MAIN_CONFIG_FILE}")
    ALL_CONFIG = readconfig(MAIN_CONFIG_FILE)
    CONFIG = ALL_CONFIG[config_name]
    start_logger(caller_module_name=caller_module_name)
    PROMPT = CONFIG.COMMAND_PREFIX
    
    

def commander(, message)
    pass

