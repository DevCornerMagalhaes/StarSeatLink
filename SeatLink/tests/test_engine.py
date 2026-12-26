import json
import queue
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from bridge import Seat
from engine import Engine
from leds import LEFT, OFF, RIGHT
from lights import Lights
import web

L, R = ('0205', 'EVO L SEM'), ('0200', 'EVO R')


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.manager = SimpleNamespace(devices=[L, R])
        self.link = Mock()
        self.writer = SimpleNamespace(queue=queue.Queue(), errors=queue.SimpleQueue(), close=lambda: None)
        self.engine = self.build()

    def build(self, demo=False):
        lights = Lights(lambda *_: None, self.folder / 'lighting.json', self.writer, demo)
        engine = Engine(demo, None if demo else self.manager, self.link, lights, self.folder / 'modifiers.json')
        engine.tick(0)
        self.link.reset_mock()
        return engine

    def seat(self, now, seat=Seat('Pilot', 'Mining')):
        self.engine.gate.observe(seat, now - 1.6)
        self.engine.gate.observe(seat, now)
        self.engine.tick(now)

    def writes(self):
        found = []
        while not self.writer.queue.empty():
            found.append(self.writer.queue.get())
        return found


class GameTests(Base):
    def test_each_stick_gets_its_own_mapping(self):
        self.engine.set_mapping('0205', 'Mining', 0, 8)
        self.engine.set_mapping('0200', 'Mining', 1, 0)
        self.engine.arm()
        self.seat(10)
        self.link.send_states.assert_called_once_with({'0205': (0, 8), '0200': (1, 0)})
        self.seat(10.2)
        self.assertGreaterEqual(self.link.send_states.call_count, 1)
        self.link.send_states.assert_called_with({'0205': (0, 8), '0200': (1, 0)})
        self.engine.tick(13)  # Stale telemetry releases but stays armed.
        self.link.clear.assert_called_once()
        self.assertTrue(self.engine.armed)

    def test_send_all_copies_the_visible_stick(self):
        self.engine.set_mapping('0200', 'Mining', 2, 1)
        self.engine.set_send_all(True, '0200')
        self.engine.arm()
        self.seat(10)
        self.link.send_states.assert_called_once_with({'0205': (2, 1), '0200': (2, 1)})
        self.engine.clear()
        self.engine.set_send_all(False)
        self.assertEqual(self.engine.settings('Mining'), {'0205': (0, 0), '0200': (2, 1)})

    def test_arming_needs_a_mapping_and_locks_editing(self):
        self.engine.arm()
        self.assertFalse(self.engine.armed)
        self.engine.set_mapping('0205', 'Mining', 0, 1)
        self.engine.arm()
        self.engine.set_mapping('0205', 'Mining', 0, 2)
        self.assertEqual(self.engine.maps['Mining']['0205'], (0, 1))
        self.engine.open_page('leds')
        self.assertFalse(self.engine.armed)
        self.link.clear.assert_called_once()

    def test_failed_send_disarms_and_retries_clear(self):
        self.engine.set_mapping('0205', 'Mining', 0, 1)
        self.engine.arm()
        self.link.send_states.side_effect = OSError('usb')
        self.link.clear.side_effect = [OSError('usb'), None]
        self.seat(10)
        self.assertFalse(self.engine.armed)
        self.engine.tick(10.1)
        self.assertTrue(self.engine.auto_pending)
        self.engine.tick(11)
        self.assertEqual(self.link.clear.call_count, 1)
        self.engine.tick(12.2)
        self.assertFalse(self.engine.auto_pending)

    def test_mapping_survives_unplug_and_restart(self):
        self.engine.set_mapping('0200', 'Mining', 2, 1)
        self.manager.devices = [L]
        self.engine.tick(1)
        self.assertEqual([pid for pid, _ in self.engine.sticks], ['0205'])
        self.engine.save_mappings()
        self.manager.devices = [L, R]
        self.engine.tick(2)
        self.assertEqual(self.engine.settings('Mining')['0200'], (2, 1))
        self.assertEqual(self.build().settings('Mining')['0200'], (2, 1))

    def test_old_and_invalid_files(self):
        path = self.folder / 'modifiers.json'
        path.write_text(json.dumps({'Mining': [1, 3]}))
        self.assertEqual(self.build().settings('Mining'), {'0205': (1, 3), '0200': (1, 3)})
        path.write_text('{broken')
        self.assertEqual(self.build().settings('Mining')['0205'], (0, 0))
        self.assertEqual((self.folder / 'modifiers.invalid.json').read_text(), '{broken')

    def test_send_all_without_a_stick_keeps_the_shared_map(self):
        path = self.folder / 'modifiers.json'
        path.write_text(json.dumps({'Mining': [1, 3]}))
        engine = self.build()
        self.manager.devices = []
        engine.tick(1)
        engine.set_send_all(False)
        engine.set_send_all(True, '')
        self.assertEqual(engine.shared['Mining'], (1, 3))

    def test_losing_every_stick_disarms(self):
        self.engine.set_mapping('0205', 'Mining', 0, 1)
        self.engine.arm()
        self.manager.devices = []
        self.engine.tick(1)
        self.assertFalse(self.engine.armed)


class ManualTests(Base):
    def test_target_toggle_and_replace(self):
        self.engine.manual_target('0200', False)
        self.engine.manual_choose(0, 2)
        self.link.send_states.assert_called_with({'0205': (0, 0), '0200': (0, 2)})
        self.engine.manual_choose(1, 0)
        self.link.send_states.assert_called_with({'0205': (0, 0), '0200': (1, 0)})
        self.link.clear.assert_not_called()
        self.engine.manual_choose(1, 0)
        self.link.clear.assert_called_once()
        self.engine.manual_target('0200', True)
        self.engine.manual_choose(0, 64)
        self.link.send_states.assert_called_with({'0205': (0, 64), '0200': (0, 64)})

    def test_live_off_never_sends(self):
        self.engine.manual_output(False)
        self.engine.manual_choose(0, 1)
        self.assertEqual(self.engine.manual_active, (0, 1))
        self.link.send_states.assert_not_called()

    def test_failed_clear_blocks_exit_and_new_choices(self):
        self.engine.manual_choose(0, 1)
        self.link.clear.side_effect = OSError('offline')
        self.assertFalse(self.engine.close())
        self.engine.manual_choose(0, 2)
        self.assertEqual(self.link.send_states.call_count, 1)
        self.link.clear.side_effect = None
        self.assertTrue(self.engine.close())

    def test_unplug_clears_a_held_modifier(self):
        self.engine.manual_choose(0, 1)
        self.manager.devices = [R]
        self.engine.tick(1)
        self.link.clear.assert_called_once()
        self.assertEqual(self.engine.manual_pid, '0200')

    def test_startup_clears_a_leftover_modifier(self):
        lights = Lights(lambda *_: None, self.folder / 'lighting.json', self.writer, False)
        engine = Engine(False, self.manager, self.link, lights, self.folder / 'modifiers.json')
        self.assertTrue(engine.startup_clear)
        engine.tick(0)
        self.link.clear.assert_called()
        self.assertFalse(engine.startup_clear)

    def test_identical_sticks_refuse_output(self):
        self.manager.devices = [R, ('0200', 'EVO R again')]
        self.engine.tick(1)
        self.engine.manual_choose(0, 1)
        self.link.send_states.assert_not_called()
        self.assertTrue(self.engine.duplicates)

    def test_demo_never_touches_usb(self):
        demo = self.build(demo=True)
        demo.set_mapping('0205', 'Flight', 0, 1)
        demo.arm()
        demo.manual_choose(0, 1)
        demo.lights.test('0205', 17, 'Green')
        demo.lights.live('0205', True)
        demo.tick(5)
        demo.save_mappings()
        demo.lights.save('0205', 17, None, [])
        demo.release()
        self.assertIsNone(demo.manual_active)
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertEqual(self.link.method_calls, [])
        self.assertEqual(self.writes(), [])


class LightTests(Base):
    def test_live_follows_rule_and_turns_off(self):
        lights = self.engine.lights
        lights.save('0205', 17, 'Landing gear', [['Off', 'Steady'], ['Amber', 'Slow blink'], ['Green', 'Steady'],
                                                 ['Amber', 'Slow blink']], True)
        lights.live('0205', True)
        for _ in range(2):
            lights.tick(['0205', '0200'], {'Landing gear': 'Down'}, 1)
        self.assertEqual(self.writes(), [('0205', dict.fromkeys((17, 18, 19), ('Green', 'Steady')))])
        lights.tick(['0200'], {'Landing gear': 'Down'}, 2)
        self.assertEqual(self.writes(), [('0205', dict.fromkeys((17, 18, 19), OFF))])
        self.assertFalse(lights.enabled)

    def test_base_pair_round_trip(self):
        rows = [[False, True, 'Steady'], [True, True, 'Fast blink'], [True, False, 'Steady'], [False, False, 'Steady']]
        self.engine.lights.save_pair('0200', 'Landing gear', rows)
        again = self.build().lights
        self.assertTrue(again.linked['0200'])
        self.assertEqual(again.active_rules('0200')[LEFT][1][2], ['Red', 'Steady'])
        self.assertEqual(again.active_rules('0200')[RIGHT][1][0], ['Blue', 'Steady'])

    def test_bad_rule_is_rejected(self):
        with self.assertRaises(ValueError):
            self.engine.lights.save('0200', 17, 'Ship lights', [['Green', 'Steady'], ['Off', 'Steady']])
        self.assertFalse((self.folder / 'lighting.json').exists())

    def test_physical_test_ends_with_off(self):
        self.engine.lights.test('0205', 13, 'Green')
        self.engine.lights.tick(['0205'], {}, self.engine.lights.pulse[3] + 1)
        self.assertEqual(self.writes(), [('0205', {13: ('Green', 'Steady')}), ('0205', {13: OFF})])


class WebTests(Base):
    def test_page_only_calls_known_actions(self):
        html = web.page()
        self.assertNotIn('/*SCRIPT*/', html)
        called = set(re.findall(r"act\('(\w+)'", html))
        known = web.ENGINE_ACTIONS | {'led_' + name for name in web.LED_ACTIONS}
        self.assertLessEqual(called, known)
        ids = set(re.findall(r'id="([\w-]+)"', html))
        self.assertLessEqual(set(re.findall(r"\$\('#([\w-]+)", html)), ids)

    def test_api_is_json_and_rejects_bad_calls(self):
        api = web.Api(self.engine)
        json.dumps(api.boot())
        state = json.loads(json.dumps(api.act('set_mapping', ['0205', 'Mining', 0, 5])))
        self.assertEqual(state['maps']['Mining']['0205'], [0, 5])
        for call in [('shutdown', []), ('set_mapping', ['0205', 'Mining', 9, 0]), ('led_store', []),
                     ('set_mapping', 'bad')]:
            self.assertEqual(api.act(*call)['note']['level'], 'bad')
        self.engine.halt()
        api.act('manual_choose', [0, 1])
        self.link.send_states.assert_not_called()


if __name__ == '__main__':
    unittest.main()
