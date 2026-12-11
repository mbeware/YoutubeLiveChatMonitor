import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import YTChatMon_Module_LogMessages as log_mod
from YTChatMon_Submodule_Configfile import ConfigObject


class TestLogMessages(unittest.TestCase):
    def test_log_message_appends_formatted_lines(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            logfile = Path(tmpdir) / "replay.txt"
            log_mod.CONFIG = ConfigObject({"MESSAGE_LOGFILE": str(logfile)})

            msg1 = SimpleNamespace(
                datetime="2026-01-01 10:00:00",
                timestamp=1000,
                author=SimpleNamespace(name="@alice"),
                message="hello world",
            )
            msg2 = SimpleNamespace(
                datetime="2026-01-01 10:00:05",
                timestamp=1005,
                author=SimpleNamespace(name="@bob"),
                message="second message",
            )

            log_mod.log_message(msg1)
            log_mod.log_message(msg2)

            lines = logfile.read_text(encoding="utf-8").splitlines()
            self.assertEqual(
                lines,
                [
                    "2026-01-01 10:00:00 1000 [@alice]- hello world",
                    "2026-01-01 10:00:05 1005 [@bob]- second message",
                ],
            )

    def test_main_uses_cli_streamid_and_starts_chatreader(self):
        cfg = ConfigObject(
            {
                "GLOBAL": ConfigObject({"STREAMID": "cfg_id"}),
                "LogMessages": ConfigObject({"EVENTLOG": "lm.log", "MESSAGE_LOGFILE": "replay.txt"}),
            }
        )
        with (
            patch("YTChatMon_Module_LogMessages.readconfig", return_value=cfg),
            patch("YTChatMon_Module_LogMessages.logger.get_logger", return_value=MagicMock()),
            patch("YTChatMon_Module_LogMessages.chatreader") as cr_mock,
            patch.object(sys, "argv", ["YTChatMon_Module_LogMessages.py", "--streamid", "cli_stream"]),
            patch("builtins.print"),
        ):
            log_mod.main()

        cr_mock.assert_called_once_with(log_mod.log_message, "cli_stream", "LogMessages")

    def test_main_uses_config_streamid_when_cli_omitted(self):
        cfg = ConfigObject(
            {
                "GLOBAL": ConfigObject({"STREAMID": "cfg_id"}),
                "LogMessages": ConfigObject({"EVENTLOG": "lm.log", "MESSAGE_LOGFILE": "replay.txt"}),
            }
        )
        with (
            patch("YTChatMon_Module_LogMessages.readconfig", return_value=cfg),
            patch("YTChatMon_Module_LogMessages.logger.get_logger", return_value=MagicMock()),
            patch("YTChatMon_Module_LogMessages.chatreader") as cr_mock,
            patch.object(sys, "argv", ["YTChatMon_Module_LogMessages.py"]),
            patch("builtins.print"),
        ):
            log_mod.main()

        cr_mock.assert_called_once_with(log_mod.log_message, "cfg_id", "LogMessages")


if __name__ == "__main__":
    unittest.main()
