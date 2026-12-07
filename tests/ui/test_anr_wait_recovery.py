import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from module.base.utils import load_image
from module.config import server
from module.config.config_manual import ManualConfig
from module.ui.page import page_main
from module.ui.ui import UI


class AnrReplay:
    has_cached_image = True

    def __init__(self) -> None:
        self.image = load_image(str(Path(__file__).with_name('fixtures') / 'anr_wait.png'))
        self.clicks = []

    def stuck_record_add(self, button) -> None:
        pass

    def app_is_running(self) -> bool:
        return True

    def get_orientation(self) -> None:
        pass

    def click(self, button) -> None:
        self.clicks.append(button)
        left, top, right, bottom = button.button
        if not (305 <= left < right <= 505 and 425 <= top < bottom <= 490):
            raise AssertionError(f'Clicked outside the ANR Wait row: {button.button}')
        self.image = load_image(page_main.check_button.file)

    def screenshot(self) -> None:
        if not self.clicks:
            raise AssertionError('The ANR dialog was not handled, no click happened')


def make_ui(device):
    ui = UI.__new__(UI)
    ui.interval_timer = {}
    ui._anr_wait_count = 0
    config = SimpleNamespace(SERVER='jp', BUTTON_OFFSET=ManualConfig.BUTTON_OFFSET,
                             Emulator_ControlMethod='MaaTouch', Emulator_ScreenshotMethod='ADB_nc')
    return ui, config


class TestAnrRecovery(unittest.TestCase):
    def test_wait_is_clicked_and_the_page_is_detected_afterwards(self) -> None:
        self.addCleanup(server.set_server, server.server)
        server.set_server('jp')
        device = AnrReplay()
        ui, config = make_ui(device)

        with patch.multiple(ui, create=True, device=device, config=config):
            page = ui.ui_get_current_page()

        self.assertIs(page, page_main)
        self.assertEqual([str(button) for button in device.clicks], ['ANR_WAIT'])

    def test_wait_is_not_clicked_after_the_bounded_number_of_attempts(self) -> None:
        self.addCleanup(server.set_server, server.server)
        server.set_server('jp')
        device = AnrReplay()
        ui, config = make_ui(device)
        ui._anr_wait_count = 3

        with patch.multiple(ui, create=True, device=device, config=config):
            ui.ui_additional()

        self.assertEqual([str(button) for button in device.clicks if str(button) == 'ANR_WAIT'], [])