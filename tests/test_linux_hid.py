import errno
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hid_common import HidrawError
from protocol import SettingsLink


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux hidraw transport")
class LinuxHidTests(unittest.TestCase):
    def setUp(self):
        from hidraw import Hidraw

        self.hid = Hidraw(SimpleNamespace(path=Path("/dev/hidraw7"), vid=0x30FA, pid=0x2350))

    def test_2350_waits_for_save_before_readback(self):
        waits = []
        with patch.object(self.hid, "set_feature"):
            SettingsLink(self.hid, 8, wait=waits.append).finish_configuration()
        self.assertEqual(waits, [0.05, 0.5])

    def test_feature_error_identifies_usb_timeout(self):
        self.hid._fd = 42
        self.hid._sizes = {7: 8}
        for error, expected in ((errno.ETIMEDOUT, "USB 응답 시간 초과"), (errno.EIO, "feature report 7")):
            with self.subTest(error=error), patch("hidraw._ioctl", side_effect=OSError(error, "USB error")):
                with self.assertRaisesRegex(HidrawError, expected):
                    self.hid.get_feature(7, 8)
