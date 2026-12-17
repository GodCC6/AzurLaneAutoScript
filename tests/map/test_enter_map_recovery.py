import unittest
from types import SimpleNamespace
from unittest.mock import patch

import module.base.timer as timer_module
from module.exception import GameStuckError
from module.map.map_operation import MapOperation


class FakeButton:
    def __init__(self, name):
        self.name = name
        self._match_init = False

    def __str__(self):
        return self.name


class FakeStat:
    def new(self, **kwargs):
        return self

    def __enter__(self):
        return None

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeDevice:
    def __init__(self, entry_map, clock):
        self.entry_map = entry_map
        self.clock = clock
        self.clicks = []

    def screenshot(self):
        self.clock.now += 10

    def click(self, button):
        name = str(button)
        self.clicks.append(name)
        self.entry_map.on_click(name)


class EntryMapReplay:
    """
    Simulate a stage entry where the FLEET_PREPARATION click may fail to start the stage.
    """

    def __init__(self, launch_outcome):
        self.launch_outcome = launch_outcome
        self.screen = 'stage'
        self.stage_clicks = 0
        self.fleet_clicks = 0
        self.false_stage_matches = 0

    def on_click(self, name):
        if name == '13-4':
            self.stage_clicks += 1
            self.screen = 'map_prep'
        elif name == 'MAP_PREPARATION':
            self.screen = 'fleet_prep'
        elif name == 'FLEET_PREPARATION':
            self.fleet_clicks += 1
            if self.launch_outcome == 'success':
                self.screen = 'auto_search'
            elif self.launch_outcome == 'miss_once':
                self.screen = 'auto_search' if self.fleet_clicks >= 2 else 'stage'
            elif self.launch_outcome == 'miss_always':
                self.screen = 'stage'
            elif self.launch_outcome == 'unknown_screen':
                self.screen = 'unknown'

    def make_operation(self, clock):
        op = MapOperation.__new__(MapOperation)
        op.config = SimpleNamespace(
            MAP_HAS_MODE_SWITCH=False, campaign_name='campaign_13_4',
            StopCondition_MapAchievement='non_stop', DropRecord_CombatRecord='combat_record',
        )
        op.device = FakeDevice(self, clock)
        op.stat = FakeStat()
        op.map_clear_percentage_prev = -1
        op.map_clear_percentage_timer = timer_module.Timer(0.3, count=1)
        op.map_is_auto_search = True

        op.is_in_map = lambda: False
        op.is_in_stage_page = lambda: self.screen == 'stage'
        op.appear = lambda button, **kwargs: str(button) == 'FLEET_PREPARATION' and self.screen == 'fleet_prep'
        op.handle_map_mode_switch = lambda mode: True
        op.handle_map_preparation = lambda: FakeButton('MAP_PREPARATION') if self.screen == 'map_prep' else None
        op.map_get_info = lambda: None
        op.handle_map_walk_speedup = lambda: None
        op.handle_fast_forward = lambda: None
        op.handle_auto_search = lambda: None
        op.triggered_map_stop = lambda: False
        op.handle_2x_book_setting = lambda **kwargs: None
        op.fleet_preparation = lambda: None
        op.handle_auto_submarine_call_disable = lambda: None
        op.handle_auto_search_setting = lambda: None
        op.handle_auto_search_continue = lambda: False
        op.handle_retirement = lambda: False
        op.handle_use_data_key = lambda: False
        op.handle_submarine_support_popup = lambda: False
        op.handle_combat_low_emotion = lambda: False
        op.handle_urgent_commission = lambda drop=None: False
        op.handle_2x_book_popup = lambda: False
        op.handle_story_skip = lambda: False
        op.is_auto_search_running = lambda: self.screen == 'auto_search'
        op.is_combat_loading = lambda: False
        op.is_combat_executing = lambda: False

        def appear_then_click(button, **kwargs):
            if self.screen == 'stage' and str(button) == '13-4':
                op.device.click(button)
                return True
            if self.screen == 'unknown':
                self.false_stage_matches += 1
            return False

        op.appear_then_click = appear_then_click
        return op


class TestEnterMapRecovery(unittest.TestCase):
    def run_enter(self, outcome):
        clock = SimpleNamespace(now=0.0)
        replay = EntryMapReplay(outcome)
        op = replay.make_operation(clock)
        with patch.object(timer_module, 'time', lambda: clock.now):
            result = op.enter_map(FakeButton('13-4'), mode='hard', skip_first_screenshot=False)
        return result, replay

    def test_transient_missed_start_is_retried(self) -> None:
        result, replay = self.run_enter('miss_once')

        self.assertTrue(result)
        self.assertEqual(replay.stage_clicks, 2)
        self.assertEqual(replay.fleet_clicks, 2)

    def test_persistent_missed_start_requests_game_restart(self) -> None:
        with self.assertRaises(GameStuckError):
            self.run_enter('miss_always')

    def test_unknown_screen_does_not_click_stage_again(self) -> None:
        clock = SimpleNamespace(now=0.0)
        replay = EntryMapReplay('unknown_screen')
        op = replay.make_operation(clock)
        with patch.object(timer_module, 'time', lambda: clock.now):
            with self.assertRaises(GameStuckError):
                op.enter_map(FakeButton('13-4'), mode='hard', skip_first_screenshot=False)
        self.assertEqual(replay.stage_clicks, 1)
        self.assertEqual(replay.false_stage_matches, 0)


if __name__ == '__main__':
    unittest.main()
