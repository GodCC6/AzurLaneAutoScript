import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from module.map.camera import Camera


class FakeView:
    def __init__(self) -> None:
        self.left_edge = False
        self.right_edge = False
        self.lower_edge = False
        self.upper_edge = False
        self.center_loca = (5, 4)
        self.shape = np.array([10, 7])
        self.center_offset = np.array([0.5, 0.5])
        self.image = np.zeros((90, 160, 3), dtype=np.uint8)

    def predict(self) -> None:
        pass

    def show(self) -> None:
        pass


def make_camera(view):
    camera = Camera.__new__(Camera)
    camera.config = SimpleNamespace(
        MAP_ENSURE_EDGE_INSIGHT_CORNER='bottom',
        MAP_SWIPE_PREDICT=False,
        MAP_SWIPE_PREDICT_WITH_CURRENT_FLEET=True,
        MAP_SWIPE_PREDICT_WITH_SEA_GRIDS=False,
    )
    camera.view = view
    camera.map = SimpleNamespace(shape=(20, 20))
    camera.camera = (5, 5)
    camera.update = lambda: None
    camera.predict = lambda: None
    camera.show_camera = lambda: None
    return camera


class TestEnsureEdgeInsight(unittest.TestCase):
    def test_no_progress_stops_before_too_many_clicks(self) -> None:
        view = FakeView()
        camera = make_camera(view)
        calls = []

        def no_progress_swipe(vector):
            calls.append(tuple(vector))
            return True

        camera.map_swipe = no_progress_swipe

        with patch('module.map.camera.random_direction', return_value=(-1, 1)):
            record = camera.ensure_edge_insight(swipe_limit=(6, 5))

        self.assertEqual(calls, [(-6, 5), (-6, 5), (-6, 5)])
        self.assertEqual(len(calls), 3)
        self.assertEqual(record[-1], (-6, 5))

    def test_swipe_cap_stops_even_with_jittering_view(self) -> None:
        view = FakeView()
        camera = make_camera(view)
        calls = []

        def jitter_swipe(vector):
            calls.append(tuple(vector))
            if vector != (0, 0):
                view.center_offset = view.center_offset + 0.06
                view.image[::8, ::8] = view.image[::8, ::8] + 10
            return True

        camera.map_swipe = jitter_swipe

        with patch('module.map.camera.random_direction', return_value=(-1, 1)):
            camera.ensure_edge_insight(swipe_limit=(6, 5))

        self.assertLessEqual(len(calls), 8)
        self.assertEqual(set(calls), {(-6, 5)})

    def test_edge_seeking_still_swipes_until_edges_are_visible(self) -> None:
        view = FakeView()
        camera = make_camera(view)
        calls = []
        moved = 0

        def progress_swipe(vector):
            nonlocal moved
            calls.append(tuple(vector))
            if vector == (0, 0):
                return True
            moved += 1
            view.center_offset = view.center_offset + 0.1
            view.image[::8, ::8] = view.image[::8, ::8] + 5
            if moved >= 2:
                view.left_edge = True
                view.lower_edge = True
            return True

        camera.map_swipe = progress_swipe

        with patch('module.map.camera.random_direction', return_value=(-1, 1)):
            record = camera.ensure_edge_insight(swipe_limit=(6, 5))

        self.assertEqual(calls, [(-6, 5), (-6, 5), (0, 0)])
        self.assertEqual(record, [(-6, 5), (-6, 5), (-6, 5), (0, 0)])

    def test_unchanged_view_does_not_accumulate_camera(self) -> None:
        view = FakeView()
        previous = FakeView()
        camera = make_camera(view)
        camera._prev_view = previous
        camera._prev_swipe = np.array([-6, 0])

        camera._update_view_data()

        self.assertEqual(camera.camera, (5, 5))
        self.assertIsNone(camera._prev_view)
        self.assertIsNone(camera._prev_swipe)


if __name__ == '__main__':
    unittest.main()
