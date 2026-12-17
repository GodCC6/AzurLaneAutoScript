import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from module.base.button import Button
from module.base.utils import load_image
from module.combat.auto_search_combat import AutoSearchCombat
from module.config.config_manual import ManualConfig
from module.exception import CampaignEnd
from module.ui.page import page_campaign


class DefeatReplay:
    has_cached_image = True

    def __init__(self) -> None:
        self.image = load_image(str(Path(__file__).with_name('fixtures') / 'jp_defeat.png'))
        self.clicks = []
        self.screenshot_interval = None

    def stuck_record_add(self, button: Button) -> None:
        pass

    def stuck_record_clear(self) -> None:
        pass

    def click_record_clear(self) -> None:
        pass

    def screenshot_interval_set(self, interval=None) -> None:
        self.screenshot_interval = interval

    def app_is_running(self) -> bool:
        return True

    def get_orientation(self) -> None:
        pass

    def click(self, button: Button) -> None:
        left, top, right, bottom = button.button
        if not (516 <= left < right <= 740 and 589 <= top < bottom <= 643):
            raise AssertionError(f'Clicked outside the defeat Back button: {button.button}')
        self.clicks.append(button)
        # Clicking Back leaves the defeat overlay and returns to the campaign page.
        self.image = load_image(page_campaign.check_button.file)

    def screenshot(self) -> None:
        if not self.clicks:
            raise AssertionError('JP defeat blocked auto search combat without clicking Back')


def make_combat(device):
    ui = AutoSearchCombat.__new__(AutoSearchCombat)
    ui.interval_timer = {}
    ui._anr_wait_count = 0
    config = SimpleNamespace(
        SERVER='jp', BUTTON_OFFSET=ManualConfig.BUTTON_OFFSET,
        Emulator_ControlMethod='MaaTouch', Emulator_ScreenshotMethod='ADB_nc',
        Submarine_Fleet=False, Fleet_Fleet1Mode='combat_auto', Fleet_Fleet2Mode='combat_auto',
    )
    common = dict(
        device=device, config=config, create=True,
        handle_combat_automation_confirm=lambda: False,
        handle_story_skip=lambda: False,
        handle_vote_popup=lambda: False,
        handle_submarine_call=lambda *args, **kwargs: False,
        handle_combat_auto=lambda *args, **kwargs: False,
        handle_combat_manual=lambda *args, **kwargs: False,
        handle_popup_confirm=lambda *args, **kwargs: False,
        handle_urgent_commission=lambda *args, **kwargs: False,
        handle_guild_popup_cancel=lambda: False,
        handle_mission_popup_ack=lambda: False,
        is_in_auto_search_menu=lambda: False,
        _handle_auto_search_menu_missing=lambda: False,
        is_combat_executing=lambda: False,
        is_auto_search_running=lambda: False,
        submarine_call_reset=lambda: None,
        combat_auto_reset=lambda: None,
        combat_manual_reset=lambda: None,
    )
    return ui, patch.multiple(ui, **common)


class TestDefeatAutoSearch(unittest.TestCase):
    def test_defeat_overlay_is_dismissed_in_auto_search_combat(self) -> None:
        device = DefeatReplay()
        ui, multiple = make_combat(device)
        loops = iter((iter([]), iter([None])))

        with multiple:
            with patch.object(ui, 'loop', side_effect=lambda **kwargs: next(loops)):
                with self.assertRaises(CampaignEnd):
                    ui.auto_search_combat_execute(emotion_reduce=False, fleet_index=1)

        self.assertEqual([str(button) for button in device.clicks], ['JP_DEFEAT_BACK'])
        # After Back the campaign page is recognized again, so the campaign loop can recover.
        with multiple:
            page = ui.ui_get_current_page(skip_first_screenshot=True)
        self.assertIs(page, page_campaign)

    def test_defeat_overlay_is_dismissed_in_auto_search_combat_status(self) -> None:
        device = DefeatReplay()
        ui, multiple = make_combat(device)

        with multiple:
            with patch.object(ui, 'loop', side_effect=lambda **kwargs: iter([None])):
                with self.assertRaises(CampaignEnd):
                    ui.auto_search_combat_status()

        self.assertEqual([str(button) for button in device.clicks], ['JP_DEFEAT_BACK'])


if __name__ == '__main__':
    unittest.main()
