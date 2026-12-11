from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import YTChatMon_Submodule_ChatReader as chat_reader


def _make_msg(timestamp: int, text: str, author: str = "@user"):
    return SimpleNamespace(
        timestamp=timestamp,
        message=text,
        author=SimpleNamespace(name=author),
        datetime="2026-01-01 12:00:00",
    )


class TestChatReader(unittest.TestCase):
    def setUp(self):
        chat_reader.LOG = MagicMock()

    def test_chatreader2_returns_99_when_chat_not_alive(self):
        fake_chat = MagicMock()
        fake_chat.is_alive.return_value = False
        handler = MagicMock()

        with (
            patch("YTChatMon_Submodule_ChatReader.start_logger"),
            patch("YTChatMon_Submodule_ChatReader.pytchat.create", return_value=fake_chat),
            patch("builtins.print"),
        ):
            rc = chat_reader.chatreader2(handler, "stream123", "TestMod")

        self.assertEqual(rc, 99)
        handler.assert_not_called()

    def test_chatreader2_filters_old_timestamps_and_dispatches_new(self):
        m1 = _make_msg(100, "first")
        m2 = _make_msg(100, "duplicate ts")
        m3 = _make_msg(90, "older ts")
        m4 = _make_msg(200, "second")

        fake_chat = MagicMock()
        # First call: if chat.is_alive(); second & third: while loop; fourth: exit while
        fake_chat.is_alive.side_effect = [True, True, True, False]
        fake_chat.get.side_effect = [
            SimpleNamespace(items=[m1, m2]),
            SimpleNamespace(items=[m3, m4]),
        ]

        received = []
        with (
            patch("YTChatMon_Submodule_ChatReader.start_logger"),
            patch("YTChatMon_Submodule_ChatReader.pytchat.create", return_value=fake_chat),
            patch("builtins.print"),
        ):
            rc = chat_reader.chatreader2(received.append, "stream123", "TestMod")

        self.assertEqual(rc, 99)
        self.assertEqual([m.message for m in received], ["first", "second"])
        fake_chat.raise_for_status.assert_called_once()

    def test_chatreader2_returns_88_when_raise_for_status_errors(self):
        fake_chat = MagicMock()
        fake_chat.is_alive.side_effect = [True, False]
        fake_chat.raise_for_status.side_effect = RuntimeError("stream ended abnormally")

        with (
            patch("YTChatMon_Submodule_ChatReader.start_logger"),
            patch("YTChatMon_Submodule_ChatReader.pytchat.create", return_value=fake_chat),
            patch("builtins.print"),
        ):
            rc = chat_reader.chatreader2(MagicMock(), "stream123", "TestMod")

        self.assertEqual(rc, 88)
        chat_reader.LOG.critical.assert_called_once()

    def test_chatreader_stops_on_99(self):
        with (
            patch("YTChatMon_Submodule_ChatReader.chatreader2", return_value=99) as cr2,
            patch("builtins.print"),
        ):
            chat_reader.chatreader(MagicMock(), "stream123", "TestMod")

        cr2.assert_called_once()

    def test_chatreader_retries_after_88_and_stops_on_99(self):
        with (
            patch("YTChatMon_Submodule_ChatReader.chatreader2", side_effect=[88, 99]) as cr2,
            patch("builtins.print"),
        ):
            chat_reader.chatreader(MagicMock(), "stream123", "TestMod")

        self.assertEqual(cr2.call_count, 2)
        chat_reader.LOG.debug.assert_called_once()

    def test_chatreader_handles_keyboard_interrupt(self):
        with (
            patch("YTChatMon_Submodule_ChatReader.chatreader2", side_effect=KeyboardInterrupt),
            patch("builtins.print"),
        ):
            chat_reader.chatreader(MagicMock(), "stream123", "TestMod")

    def test_chatreader_recovers_from_unexpected_exception(self):
        with (
            patch("YTChatMon_Submodule_ChatReader.chatreader2", side_effect=[ValueError("oops"), 99]) as cr2,
            patch("builtins.print"),
        ):
            chat_reader.chatreader(MagicMock(), "stream123", "TestMod")

        self.assertEqual(cr2.call_count, 2)
        chat_reader.LOG.critical.assert_called_once()


if __name__ == "__main__":
    unittest.main()
