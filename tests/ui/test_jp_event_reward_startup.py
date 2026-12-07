import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from module.base.utils import load_image
from module.config import server
from module.config.config_manual import ManualConfig
from module.ui.page import page_main, page_reward
from module.ui.ui import UI


class RewardReplay:
    has_cached_image = True

    def __init__(self, next_page) -> None:
        self.image = load_image(str(Path(__file__).with_name('fixtures') / 'jp_event_reward.png'))
        self.next_page = next_page
        self.clicks = []
        self.screenshots = 0

    def stuck_record_add(self, button) -> None:
        pass

    def app_is_running(self) -> bool:
        return True

    def get_orientation(self) -> None:
        pass

    def click(self, button) -> None:
        self.clicks.append(button)
        # The 2026.12.03 page is a full-screen reward list. Only the back arrow is safe;
        # anything in the upper-right toggles `今日はこれ以上表示しない`.
        left, top, right, bottom = button.button
        if right > 900:
            raise AssertionError(f'Clicked the upper-right checkbox area: {button.button}')
        self.image = load_image(self.next_page.check_button.file)

    def screenshot(self) -> None:
        self.screenshots += 1
        if self.screenshots > 10:
            raise AssertionError('The reward page was not handled, ui_goto kept polling')
        if not self.clicks:
            raise AssertionError('The reward page was not handled, no click happened')


def make_ui(device):
    ui = UI.__new__(UI)
    config = SimpleNamespace(SERVER='jp', BUTTON_OFFSET=ManualConfig.BUTTON_OFFSET,
                             Emulator_ControlMethod='MaaTouch', Emulator_ScreenshotMethod='ADB_nc')
    ui.interval_timer = {}
    ui._anr_wait_count = 0
    return ui, config


class TestJpEventRewardStartup(unittest.TestCase):
    def test_reward_page_is_left_through_the_back_arrow(self) -> None:
        self.addCleanup(server.set_server, server.server)
        server.set_server('jp')
        device = RewardReplay(page_main)
        ui, config = make_ui(device)

        with patch.multiple(ui, create=True, device=device, config=config):
            page = ui.ui_get_current_page()

        self.assertIs(page, page_main)
        self.assertEqual([str(button) for button in device.clicks], ['EVENT_LIST_REWARD_BACK'])

    def test_reward_page_is_left_inside_ui_goto(self) -> None:
        # The 2026-12-07 halt stack was ui_ensure -> ui_goto, not ui_get_current_page.
        self.addCleanup(server.set_server, server.server)
        server.set_server('jp')
        device = RewardReplay(page_reward)
        ui, config = make_ui(device)

        with patch.multiple(ui, create=True, device=device, config=config):
            ui.ui_goto(page_reward)

        self.assertIs(ui.ui_current, page_reward)
        self.assertEqual([str(button) for button in device.clicks], ['EVENT_LIST_REWARD_BACK'])