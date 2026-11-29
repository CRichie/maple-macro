import threading
import unittest
from unittest.mock import patch

import macro


class Backend:
    def __init__(self):
        self.commands = []
        self.closed = False

    def send(self, command):
        self.commands.append(command)

    def close(self):
        self.closed = True


class HidPressTests(unittest.TestCase):
    def test_tour_stay_runs_actions_and_ends_on_time(self):
        obj = object.__new__(macro.Macro)
        obj.stop = threading.Event()
        now = [0.0]
        actions = []
        obj.stop.wait = lambda seconds: (now.__setitem__(0, now[0] + seconds) or False)
        obj.random_action = lambda cfg: (actions.append(now[0]) or now.__setitem__(0, now[0] + 0.1) or True)
        cfg = {'press_max': 0.2, 'action_min': 0.5, 'action_max': 0.5}
        with patch.object(macro.time, 'monotonic', side_effect=lambda: now[0]):
            self.assertTrue(obj.stay_with_actions(cfg, 2.0))
        self.assertGreaterEqual(len(actions), 3)
        self.assertAlmostEqual(now[0], 2.0)

    def test_tour_stay_stops_without_further_actions(self):
        obj = object.__new__(macro.Macro)
        obj.stop = threading.Event()
        obj.random_action = lambda cfg: (obj.stop.set() or False)
        with patch.object(macro.time, 'monotonic', return_value=0):
            self.assertFalse(obj.stay_with_actions({'press_max': 0.2}, 2))

    def test_stop_during_hold_releases_key(self):
        obj = object.__new__(macro.Macro)
        obj.stop = threading.Event()
        obj.backend = Backend()
        obj.stop.wait = lambda _: (obj.stop.set() or True)
        self.assertFalse(obj.press(65, 0.1))
        self.assertEqual(obj.backend.commands, ['down 65', 'up'])

    def test_backend_closed_after_loop_failure(self):
        obj = object.__new__(macro.Macro)
        obj.stop = threading.Event()
        obj.backend_ready = lambda: None
        errors = []
        obj.report_backend_failure = errors.append
        obj.run = lambda cfg: (_ for _ in ()).throw(RuntimeError('test error'))
        backend = Backend()
        with patch.object(macro, 'HidBackend', return_value=backend):
            obj.run_with_backend({})
        self.assertTrue(backend.closed)
        self.assertTrue(obj.stop.is_set())
        self.assertEqual(errors, ['test error'])


if __name__ == '__main__':
    unittest.main()
