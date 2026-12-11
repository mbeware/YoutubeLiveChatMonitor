import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import YTChatMon_Module_TTSbot as ttsbot
from YTChatMon_Submodule_Configfile import ConfigObject


class TestRemoveDuplicateWords(unittest.TestCase):
    def test_emoji_only_mode(self):
        self.assertEqual(
            ttsbot.remove_duplicate_words("The gift was a trap :snake: :snake:", only_emojii=True),
            "The gift was a trap 2 :snake:",
        )
        self.assertEqual(
            ttsbot.remove_duplicate_words(":time::time::time:", only_emojii=True),
            "3 :time:",
        )
        self.assertEqual(
            ttsbot.remove_duplicate_words("ABC ABC ABC", only_emojii=True),
            "ABC ABC ABC",
        )
        self.assertEqual(
            ttsbot.remove_duplicate_words(":aaa: :bbb: :aaa: :bbb:", only_emojii=True),
            ":aaa: :bbb: :aaa: :bbb:",
        )

    def test_all_words_mode(self):
        self.assertEqual(
            ttsbot.remove_duplicate_words("ABC ABC ABC ABC", only_emojii=False),
            "4 ABC",
        )
        self.assertEqual(
            ttsbot.remove_duplicate_words(":aaa: :aaa: :bbb: :bbb:", only_emojii=False),
            "2 :aaa: 2 :bbb:",
        )
        self.assertEqual(ttsbot.remove_duplicate_words("   ", only_emojii=False), "   ")
        self.assertEqual(ttsbot.remove_duplicate_words("", only_emojii=True), "")


class TestTTSbotStateAndConfig(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.tmppath = Path(self.tmpdir.name)
        self.voices_file = self.tmppath / "voices.txt"
        self.voices_file.write_text("en-US-AriaNeural \nen-GB-RyanNeural\n", encoding="utf-8")
        self.users_file = self.tmppath / "users.toml"
        self.beep_file = self.tmppath / "beep.mp3"
        self.beep_file.write_bytes(b"FAKEBEEP")

        ttsbot.USERS = {}
        ttsbot.USER_PRESENTATION = {}
        ttsbot.ALLVOICES = []
        ttsbot.ALLVOICES_CACHE = []
        ttsbot.LASTUSER = ""
        ttsbot.LASTTIME = 0
        ttsbot.BEEP_AUDIO = b""
        ttsbot.LOG = MagicMock()
        ttsbot.CONFIG = ConfigObject(
            {
                "ENGLISH_VOICE_LIST": str(self.voices_file),
                "CHATUSER_CONFIG_FILE": str(self.users_file),
                "PRESENTATION_VOICE": "en-US-AriaNeural",
                "PRESENTATION_RATE": "+15%",
                "PRESENTATION_PITCH": "+0Hz",
                "PRESENTATION_VOLUME": "+0%",
                "USER_PITCH_DEFAULT": "+0Hz",
                "USER_RATE_DEFAULT": "+15%",
                "USER_DEFAULT_VOLUME": "+0%",
                "BEEP": "Enabled",
                "BEEP_SOUND": str(self.beep_file),
                "BEEP_RESET_DELAY": 20,
                "BEEP_PAUSE": 1,
                "REMOVE_DUPLICATE_WORDS": "emojii_only",
                "EVENTLOG": "tts.log",
            }
        )
        ttsbot.ALL_CONFIG = ConfigObject(
            {
                "GLOBAL": ConfigObject({"STREAMID": "cfg_stream"}),
                "TTSbot": ttsbot.CONFIG,
                "predefined_users": ConfigObject(
                    {
                        "mbeware": ["em beware", "en-GB-RyanNeural", "None", "+5Hz", "None"],
                    }
                ),
            }
        )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_load_voicenames_strips_and_caches(self):
        with patch.object(ttsbot, "MODULE_FOLDER", self.tmppath):
            ttsbot.CONFIG.ENGLISH_VOICE_LIST = "voices.txt"
            ttsbot.load_voicenames()
            self.assertEqual(ttsbot.ALLVOICES, ["en-US-AriaNeural", "en-GB-RyanNeural"])
            self.assertEqual(ttsbot.ALLVOICES_CACHE, ["en-US-AriaNeural", "en-GB-RyanNeural"])

            # Modify ALLVOICES and ensure cache repopulates it without re-reading file
            ttsbot.ALLVOICES.clear()
            self.voices_file.unlink()
            ttsbot.load_voicenames()
            self.assertEqual(ttsbot.ALLVOICES, ["en-US-AriaNeural", "en-GB-RyanNeural"])

    def test_save_and_load_users_roundtrip(self):
        users = {
            "alice": ttsbot.User_Info(
                name="alice",
                TTSname="alice",
                voice="en-US-AriaNeural",
                rate="+15%",
                pitch="+0Hz",
                volume="+0%",
            )
        }
        ttsbot.save_users(users, self.users_file)
        loaded = ttsbot.load_users(self.users_file)
        self.assertEqual(loaded, users)

    def test_load_users_missing_file_returns_empty_dict(self):
        self.assertEqual(ttsbot.load_users(self.tmppath / "missing.toml"), {})

    def test_get_author_info_creates_persists_and_reloads_voices(self):
        ttsbot.ALLVOICES = ["en-US-AriaNeural"]
        ttsbot.ALLVOICES_CACHE = ["en-US-AriaNeural", "en-GB-RyanNeural"]

        with patch("YTChatMon_Module_TTSbot.generate_audio", return_value=b"PRES") as gen_mock:
            info = ttsbot.get_author_info("@john_doe")

        self.assertEqual(info.name, "john_doe")
        self.assertEqual(info.TTSname, "john doe")
        self.assertEqual(info.voice, "en-US-AriaNeural")
        self.assertEqual(ttsbot.ALLVOICES, ["en-US-AriaNeural", "en-GB-RyanNeural"])
        self.assertEqual(ttsbot.USER_PRESENTATION["john_doe"], b"PRES")
        gen_mock.assert_called_once()
        # Verify persisted on disk
        loaded = ttsbot.load_users(self.users_file)
        self.assertIn("john_doe", loaded)

        # Second call returns cached user without regenerating presentation
        with patch("YTChatMon_Module_TTSbot.generate_audio") as gen_mock2:
            info_again = ttsbot.get_author_info("@john_doe")
        self.assertEqual(info_again, info)
        gen_mock2.assert_not_called()

    def test_get_author_info_applies_predefined_user_overrides(self):
        ttsbot.ALLVOICES = ["en-US-AriaNeural", "en-US-GuyNeural"]
        ttsbot.ALLVOICES_CACHE = list(ttsbot.ALLVOICES)

        with patch("YTChatMon_Module_TTSbot.generate_audio", return_value=b"PRES"):
            info = ttsbot.get_author_info("@mbeware")

        self.assertEqual(info.TTSname, "em beware")
        self.assertEqual(info.voice, "en-GB-RyanNeural")
        self.assertEqual(info.rate, "+15%")  # "None" keeps USER_RATE_DEFAULT
        self.assertEqual(info.pitch, "+5Hz")
        self.assertEqual(info.volume, "+0%")  # "None" keeps USER_DEFAULT_VOLUME

    def test_read_TTSuserconfig_loads_existing_and_removes_used_voices(self):
        existing = {
            "alice": ttsbot.User_Info(
                name="alice",
                TTSname="alice",
                voice="en-US-AriaNeural",
                rate="+15%",
                pitch="+0Hz",
                volume="+0%",
            )
        }
        ttsbot.save_users(existing, self.users_file)
        ttsbot.ALLVOICES = ["en-US-AriaNeural", "en-GB-RyanNeural"]
        ttsbot.ALLVOICES_CACHE = list(ttsbot.ALLVOICES)

        with patch("YTChatMon_Module_TTSbot.generate_audio", return_value=b"ALICE_PRES"):
            ttsbot.read_TTSuserconfig()

        self.assertEqual(ttsbot.USERS, existing)
        self.assertEqual(ttsbot.ALLVOICES, ["en-GB-RyanNeural"])
        self.assertEqual(ttsbot.USER_PRESENTATION["alice"], b"ALICE_PRES")

    def test_cache_beep_and_check_beep(self):
        ttsbot.cache_beep()
        self.assertEqual(ttsbot.BEEP_AUDIO, b"FAKEBEEP")

        ttsbot.LASTTIME = 0.0
        with (
            patch("YTChatMon_Module_TTSbot.time.perf_counter", side_effect=[25.0, 25.2]),
            patch("YTChatMon_Module_TTSbot.play_audio") as play_mock,
            patch("YTChatMon_Module_TTSbot.time.sleep") as sleep_mock,
        ):
            ttsbot.check_beep()

        play_mock.assert_called_once_with(b"FAKEBEEP")
        sleep_mock.assert_called_once()
        self.assertAlmostEqual(sleep_mock.call_args[0][0], 0.8, places=5)

    def test_check_beep_skips_when_within_delay(self):
        ttsbot.LASTTIME = 10.0
        with (
            patch("YTChatMon_Module_TTSbot.time.perf_counter", return_value=15.0),
            patch("YTChatMon_Module_TTSbot.play_audio") as play_mock,
            patch("YTChatMon_Module_TTSbot.time.sleep") as sleep_mock,
        ):
            ttsbot.check_beep()

        play_mock.assert_not_called()
        sleep_mock.assert_not_called()

    def test_ttsmessage_presentation_and_duplicate_removal(self):
        user = ttsbot.User_Info(
            name="alice",
            TTSname="alice",
            voice="en-US-AriaNeural",
            rate="+15%",
            pitch="+0Hz",
            volume="+0%",
        )
        ttsbot.USERS["alice"] = user
        ttsbot.USER_PRESENTATION["alice"] = b"ALICE_SAYS"
        ttsbot.CONFIG.BEEP = "Disabled"

        msg1 = SimpleNamespace(author=SimpleNamespace(name="@alice"), message="hi :wave: :wave:")
        msg2 = SimpleNamespace(author=SimpleNamespace(name="@alice"), message="again :wave: :wave:")

        with (
            patch("YTChatMon_Module_TTSbot.generate_and_play_audio") as play_mock,
            patch("YTChatMon_Module_TTSbot.time.perf_counter", side_effect=[100.0, 105.0]),
        ):
            ttsbot.TTSmessage(msg1)
            ttsbot.TTSmessage(msg2)

        self.assertEqual(play_mock.call_count, 2)
        first_kwargs = play_mock.call_args_list[0].kwargs
        second_kwargs = play_mock.call_args_list[1].kwargs
        self.assertEqual(first_kwargs["TTStext"], "hi 2 :wave:")
        self.assertEqual(first_kwargs["presentation"], b"ALICE_SAYS")
        self.assertEqual(second_kwargs["TTStext"], "again 2 :wave:")
        self.assertIsNone(second_kwargs["presentation"])
        self.assertEqual(ttsbot.LASTTIME, 105.0)

    def test_ttsmessage_disabled_duplicate_removal(self):
        ttsbot.USERS["alice"] = ttsbot.User_Info(
            name="alice",
            TTSname="alice",
            voice="en-US-AriaNeural",
            rate="+15%",
            pitch="+0Hz",
            volume="+0%",
        )
        ttsbot.USER_PRESENTATION["alice"] = b"PRES"
        ttsbot.CONFIG.BEEP = "Disabled"
        ttsbot.CONFIG.REMOVE_DUPLICATE_WORDS = "Disabled"

        msg = SimpleNamespace(author=SimpleNamespace(name="@alice"), message=":wave: :wave:")
        with (
            patch("YTChatMon_Module_TTSbot.generate_and_play_audio") as play_mock,
            patch("YTChatMon_Module_TTSbot.time.perf_counter", return_value=10.0),
        ):
            ttsbot.TTSmessage(msg)

        self.assertEqual(play_mock.call_args.kwargs["TTStext"], ":wave: :wave:")

    def test_main_initializes_and_starts_chatreader(self):
        with (
            patch("YTChatMon_Module_TTSbot.readconfig", return_value=ttsbot.ALL_CONFIG),
            patch("YTChatMon_Module_TTSbot.logger.get_logger", return_value=MagicMock()),
            patch("YTChatMon_Module_TTSbot.load_voicenames") as lv_mock,
            patch("YTChatMon_Module_TTSbot.read_TTSuserconfig") as ru_mock,
            patch("YTChatMon_Module_TTSbot.cache_beep") as cb_mock,
            patch("YTChatMon_Module_TTSbot.chatreader") as cr_mock,
            patch.object(sys, "argv", ["YTChatMon_Module_TTSbot.py", "--streamid", "live_id"]),
            patch("builtins.print"),
        ):
            ttsbot.main()

        lv_mock.assert_called_once()
        ru_mock.assert_called_once()
        cb_mock.assert_called_once()
        cr_mock.assert_called_once_with(ttsbot.TTSmessage, "live_id", "TTSbot")


if __name__ == "__main__":
    unittest.main()
