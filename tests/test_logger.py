import logging
import os
import tempfile
import unittest
from pathlib import Path

from logger import colors, logger as yt_logger


class TestLogger(unittest.TestCase):
    def _cleanup_logger(self, log: logging.Logger):
        for handler in list(log.handlers):
            handler.close()
            log.removeHandler(handler)

    def test_get_logger_writes_to_explicit_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "test.log"
            logger_name = f"test_explicit_{id(self)}"
            log = yt_logger.get_logger(logger_name, yt_logger.INFO, str(log_path))
            try:
                self.assertEqual(log.level, yt_logger.INFO)
                log.info("hello log")
                log.debug("ignored debug")
                for h in log.handlers:
                    h.flush()
                content = log_path.read_text(encoding="utf-8")
                self.assertIn("hello log", content)
                self.assertNotIn("ignored debug", content)
                self.assertIn(logger_name, content)
            finally:
                self._cleanup_logger(log)

    def test_get_logger_default_filename_uses_logger_name(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_cwd = os.getcwd()
            os.chdir(tmpdir)
            logger_name = f"default_logger_{id(self)}"
            log = yt_logger.get_logger(logger_name, yt_logger.DEBUG)
            try:
                log.debug("default file entry")
                for h in log.handlers:
                    h.flush()
                expected = Path(tmpdir) / f"{logger_name}.log"
                self.assertTrue(expected.exists())
                self.assertIn("default file entry", expected.read_text(encoding="utf-8"))
            finally:
                self._cleanup_logger(log)
                os.chdir(old_cwd)


class TestColors(unittest.TestCase):
    def test_ansi_color_constants_defined(self):
        for attr in (
            "HEADER",
            "OKBLUE",
            "OKCYAN",
            "OKGREEN",
            "WARNING",
            "FAIL",
            "ENDC",
            "BOLD",
            "UNDERLINE",
        ):
            value = getattr(colors, attr)
            self.assertIsInstance(value, str)
            self.assertTrue(value.startswith("\033["))


if __name__ == "__main__":
    unittest.main()
