import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from module.webui import setting
from module.webui.setting import State, manager_temp_dir


class TestManagerTempDir(unittest.TestCase):
    def test_darwin_uses_user_cache_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(setting.sys, 'platform', 'darwin'), \
                    patch.object(Path, 'home', return_value=Path(tmp)):
                path = manager_temp_dir()
            expected = Path(tmp) / 'Library' / 'Caches' / 'AzurLaneAutoScript' / 'tmp'
            self.assertEqual(path, str(expected))
            self.assertTrue(expected.is_dir())

    def test_manager_listener_is_created_under_stable_path(self) -> None:
        old_tempdir = tempfile.tempdir
        old_tmpdir = os.environ.get('TMPDIR')
        with tempfile.TemporaryDirectory() as tmp:
            stable = Path(tmp) / 'stable'
            stable.mkdir()
            with patch.object(setting, 'manager_temp_dir', return_value=str(stable)):
                State.init()
                try:
                    address = State.manager._address
                    self.assertEqual(os.path.commonpath([address, str(stable)]), str(stable))
                    self.assertTrue(os.path.exists(address), f'Missing listener: {address}')
                    shared = State.manager.dict()
                    shared['ok'] = 1
                    self.assertEqual(shared['ok'], 1)
                finally:
                    State.clearup()
                    time.sleep(0.1)
        self.assertEqual(tempfile.tempdir, old_tempdir)
        self.assertEqual(os.environ.get('TMPDIR'), old_tmpdir)


if __name__ == '__main__':
    unittest.main()
