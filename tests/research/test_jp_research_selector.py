import unittest
from types import SimpleNamespace

from module.research.assets import DETAIL_NEXT, RESEARCH_COST_CHECKER
from module.research.selector import ResearchSelector


class TestJpResearchDetect(unittest.TestCase):
    def test_scans_with_next_arrow_once_opened(self) -> None:
        selector = ResearchSelector.__new__(ResearchSelector)
        selector.config = SimpleNamespace(SERVER='jp')
        goto_calls = []
        clicks = []
        projects = iter(['P4', 'P5', 'P1', 'P2', 'P3'])
        selector.device = SimpleNamespace(
            click_record_clear=lambda: None,
            click=lambda button: clicks.append(str(button)),
        )
        selector.research_goto_detail = lambda index: goto_calls.append(index)
        selector._research_jp_detect = lambda: next(projects)
        selector.research_detail_quit = lambda: None
        appear_state = {}

        def loop(**kwargs):
            appear_state['values'] = iter([False, True])
            yield None
            yield None

        def appear(button, **kwargs):
            self.assertEqual(button, RESEARCH_COST_CHECKER)
            return next(appear_state['values'])

        selector.loop = loop
        selector.appear = appear

        selector.research_detect()

        self.assertEqual(goto_calls, [3])
        self.assertEqual(clicks, [str(DETAIL_NEXT)] * 4)
        self.assertEqual(selector.projects, ['P1', 'P2', 'P3', 'P4', 'P5'])


if __name__ == '__main__':
    unittest.main()
