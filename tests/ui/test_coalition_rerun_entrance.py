import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from module.base.utils import load_image
from module.campaign.campaign_event import CampaignEvent
from module.coalition.assets import VERITAS_FROM_MAIN_WHITE
from module.config import server
from module.config.config_manual import ManualConfig
from module.ui.page import page_coalition, page_main_white


def main_image(with_veritas):
    """The white main page, optionally with the VERITAS rerun icon at its asset area."""
    image = load_image(page_main_white.check_button.file)
    if with_veritas:
        icon = load_image(VERITAS_FROM_MAIN_WHITE.file)
        x1, y1, x2, y2 = VERITAS_FROM_MAIN_WHITE.area
        image[y1:y2, x1:x2] = icon[y1:y2, x1:x2]
    return image


class CoalitionReplay:
    has_cached_image = True

    def __init__(self, with_veritas):
        self.image = main_image(with_veritas)
        self.clicks = []
        self.screenshots = 0

    def stuck_record_add(self, button):
        pass

    def app_is_running(self):
        return True

    def get_orientation(self):
        pass

    def click(self, button):
        self.clicks.append(button)
        self.image = load_image(page_coalition.check_button.file)

    def screenshot(self):
        self.screenshots += 1
        if not self.clicks:
            raise AssertionError('No coalition entrance click happened')


def make_ui(device):
    ui = CampaignEvent.__new__(CampaignEvent)
    ui.interval_timer = {}
    ui._anr_wait_count = 0
    config = SimpleNamespace(SERVER='jp', BUTTON_OFFSET=ManualConfig.BUTTON_OFFSET,
                             Emulator_ControlMethod='MaaTouch', Emulator_ScreenshotMethod='ADB_nc')
    return ui, config


class TestCoalitionRerunEntrance(unittest.TestCase):
    def test_the_veritas_icon_on_the_white_main_is_used(self):
        self.addCleanup(server.set_server, server.server)
        server.set_server('jp')
        device = CoalitionReplay(with_veritas=True)
        ui, config = make_ui(device)

        with patch.multiple(ui, create=True, device=device, config=config):
            arrived = ui.ui_goto_coalition()

        self.assertTrue(arrived)
        self.assertEqual([str(button) for button in device.clicks], ['VERITAS_FROM_MAIN_WHITE'])

    def test_a_missing_entrance_returns_false_without_clicking(self):
        self.addCleanup(server.set_server, server.server)
        server.set_server('jp')
        device = CoalitionReplay(with_veritas=False)
        ui, config = make_ui(device)

        with patch.multiple(ui, create=True, device=device, config=config):
            arrived = ui.ui_goto_coalition()

        self.assertFalse(arrived)
        self.assertEqual(device.clicks, [])