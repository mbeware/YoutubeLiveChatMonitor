import tempfile
import unittest
from pathlib import Path

from YTChatMon_Submodule_Configfile import ConfigObject, config2object, readconfig


class TestConfigObject(unittest.TestCase):
    def test_attribute_and_dict_access(self):
        cfg = ConfigObject({"STREAMID": "abc123"})
        self.assertEqual(cfg.STREAMID, "abc123")
        self.assertEqual(cfg["STREAMID"], "abc123")

        cfg.NEW_KEY = "hello"
        self.assertEqual(cfg["NEW_KEY"], "hello")
        self.assertEqual(cfg.NEW_KEY, "hello")

    def test_missing_attribute_raises_attribute_error(self):
        cfg = ConfigObject({"a": 1})
        with self.assertRaises(AttributeError):
            _ = cfg.does_not_exist

    def test_config2object_recursive_conversion(self):
        raw = {
            "top": {
                "nested": {"value": 42},
                "entries": ["a", "b"],
            },
            "flag": True,
        }
        converted = config2object(raw)
        self.assertIsInstance(converted, ConfigObject)
        self.assertIsInstance(converted.top, ConfigObject)
        self.assertIsInstance(converted.top.nested, ConfigObject)
        self.assertEqual(converted.top.nested.value, 42)
        self.assertEqual(converted.top.entries, ["a", "b"])
        self.assertTrue(converted.flag)

    def test_dict_method_names_require_subscript_access(self):
        cfg = config2object({"items": ["x", "y"]})
        self.assertTrue(callable(cfg.items))
        self.assertEqual(cfg["items"], ["x", "y"])


class TestReadConfig(unittest.TestCase):
    def test_readconfig_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            readconfig("/nonexistent/path/to/YTChatMon.toml")

    def test_readconfig_loads_temp_toml(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "sample.toml"
            cfg_path.write_text(
                '[MODULES]\nMODULE_LIST = ["TTSbot"]\n\n[GLOBAL]\nSTREAMID = "xyz789"\n',
                encoding="utf-8",
            )
            cfg = readconfig(str(cfg_path))
            self.assertEqual(cfg.MODULES.MODULE_LIST, ["TTSbot"])
            self.assertEqual(cfg.GLOBAL.STREAMID, "xyz789")

    def test_readconfig_loads_full_project_schema(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "YTChatMon.toml"
            cfg_path.write_text(
                (
                    '[MODULES]\nMODULE_LIST = ["TTSbot", "LogMessages"]\n\n'
                    '[GLOBAL]\nSTREAMID = "wXxDFWgvTpw"\n\n'
                    '[YTChatMon]\nEVENTLOG = "YtChatMonEvent.log"\n\n'
                    '[TTSbot]\nEXECUTABLE = "YTChatMon_Module_TTSbot.py"\n\n'
                    '[LogMessages]\nEXECUTABLE = "YTChatMon_Module_LogMessages.py"\n'
                ),
                encoding="utf-8",
            )
            cfg = readconfig(str(cfg_path))
            self.assertIn("MODULES", cfg)
            self.assertIn("GLOBAL", cfg)
            self.assertIn("TTSbot", cfg)
            self.assertIn("LogMessages", cfg)
            self.assertEqual(cfg.TTSbot.EXECUTABLE, "YTChatMon_Module_TTSbot.py")
            self.assertEqual(cfg.LogMessages.EXECUTABLE, "YTChatMon_Module_LogMessages.py")


if __name__ == "__main__":
    unittest.main()
