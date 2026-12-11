import sys
import unittest
from unittest.mock import MagicMock, patch

import YTChatMon
from YTChatMon_Submodule_Configfile import ConfigObject


class TestYTChatMonLauncher(unittest.TestCase):
    def setUp(self):
        self.cfg = ConfigObject(
            {
                "MODULES": ConfigObject({"MODULE_LIST": ["TTSbot", "LogMessages"]}),
                "GLOBAL": ConfigObject({"STREAMID": "cfg_stream_id"}),
                "YTChatMon": ConfigObject({"EVENTLOG": "yt.log"}),
                "TTSbot": ConfigObject({"EXECUTABLE": "YTChatMon_Module_TTSbot.py"}),
                "LogMessages": ConfigObject({"EXECUTABLE": "YTChatMon_Module_LogMessages.py"}),
            }
        )
        YTChatMon.ALL_CONFIG = self.cfg
        YTChatMon.LOG = MagicMock()

    def test_start_all_modules_spawns_and_waits(self):
        proc1 = MagicMock()
        proc1.poll.return_value = 0
        proc1.wait.return_value = 0

        proc2 = MagicMock()
        proc2.poll.return_value = 0
        proc2.wait.return_value = 0

        with patch("YTChatMon.subprocess.Popen", side_effect=[proc1, proc2]) as popen_mock:
            YTChatMon.start_all_modules("stream_xyz")

        self.assertEqual(popen_mock.call_count, 2)
        popen_mock.assert_any_call(
            ["/usr/bin/env", "python3", "YTChatMon_Module_TTSbot.py", "--streamid", "stream_xyz"]
        )
        popen_mock.assert_any_call(
            ["/usr/bin/env", "python3", "YTChatMon_Module_LogMessages.py", "--streamid", "stream_xyz"]
        )
        proc1.wait.assert_called_once()
        proc2.wait.assert_called_once()
        proc1.kill.assert_not_called()
        proc2.kill.assert_not_called()

    def test_start_all_modules_kills_running_processes_on_keyboard_interrupt(self):
        proc1 = MagicMock()
        proc1.wait.side_effect = KeyboardInterrupt()
        proc1.poll.return_value = None

        proc2 = MagicMock()
        proc2.poll.return_value = 0

        with patch("YTChatMon.subprocess.Popen", side_effect=[proc1, proc2]), patch("builtins.print"):
            YTChatMon.start_all_modules("stream_xyz")

        proc1.kill.assert_called_once()
        proc2.kill.assert_not_called()

    def test_start_all_modules_kills_running_processes_on_exception(self):
        proc1 = MagicMock()
        proc1.wait.side_effect = RuntimeError("boom")
        proc1.poll.return_value = None

        proc2 = MagicMock()
        proc2.poll.return_value = None

        with patch("YTChatMon.subprocess.Popen", side_effect=[proc1, proc2]), patch("builtins.print"):
            YTChatMon.start_all_modules("stream_xyz")

        proc1.kill.assert_called_once()
        proc2.kill.assert_called_once()
        YTChatMon.LOG.critical.assert_called_once()

    def test_main_prefers_cli_streamid(self):
        with (
            patch("YTChatMon.readconfig", return_value=self.cfg),
            patch("YTChatMon.logger.get_logger", return_value=MagicMock()),
            patch("YTChatMon.start_all_modules") as start_mock,
            patch.object(sys, "argv", ["YTChatMon.py", "--streamid", "cli_id"]),
            patch("builtins.print"),
        ):
            YTChatMon.main()

        start_mock.assert_called_once_with("cli_id")

    def test_main_uses_config_streamid_when_cli_omitted(self):
        with (
            patch("YTChatMon.readconfig", return_value=self.cfg),
            patch("YTChatMon.logger.get_logger", return_value=MagicMock()),
            patch("YTChatMon.start_all_modules") as start_mock,
            patch.object(sys, "argv", ["YTChatMon.py"]),
            patch("builtins.print"),
        ):
            YTChatMon.main()

        start_mock.assert_called_once_with("cfg_stream_id")

    def test_main_uses_hardcoded_fallback_when_no_streamid(self):
        del self.cfg["GLOBAL"]["STREAMID"]
        with (
            patch("YTChatMon.readconfig", return_value=self.cfg),
            patch("YTChatMon.logger.get_logger", return_value=MagicMock()),
            patch("YTChatMon.start_all_modules") as start_mock,
            patch.object(sys, "argv", ["YTChatMon.py"]),
            patch("builtins.print"),
        ):
            YTChatMon.main()

        start_mock.assert_called_once_with("PCOOSewAYMc")


if __name__ == "__main__":
    unittest.main()
