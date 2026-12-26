"""Integration boundaries for the WebView, storage and device queues."""
import os
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from mappings import Mappings, decode
from paths import settings
from storage import write_json
from tests.test_engine import Base
from web_api import Api


class PersistenceTests(unittest.TestCase):
    def test_shared_and_independent_are_distinct(self):
        m = Mappings()
        m.edit('0200', 'Mining', 0, 8)
        m.share(True, '0200')
        m.edit('0205', 'Mining', 1, 0)
        restored = decode(m.payload())
        self.assertEqual(restored.shared['Mining'], (1, 0))
        self.assertEqual(restored.maps['Mining'], {'0200': (0, 8)})

    def test_incomplete_write_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'lighting.json'
            path.write_text('{}')
            with self.assertRaises(TypeError):
                write_json(path, {'invalid': object()})
            self.assertEqual(path.read_text(), '{}')
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_demo_does_not_migrate_old_files(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, APPDATA=root), patch.object(sys, 'frozen', True, create=True):
            old = Path(root) / 'Seat Link' / 'lighting.json'
            old.parent.mkdir()
            old.write_text('{}')
            self.assertEqual(settings(old.name, readonly=True), old)
            self.assertFalse((Path(root) / 'Star Seat Link').exists())
            self.assertEqual(settings(old.name).read_text(), '{}')


class BoundaryTests(Base):
    def test_release_waits_for_inflight_output(self):
        started, resume, clearing = threading.Event(), threading.Event(), threading.Event()
        api = Api(self.engine)

        def delayed_write(states):
            started.set()
            if not resume.wait(4):
                raise AssertionError('Write did not resume')

        def release():
            clearing.set()
            return api.act('release', [])

        self.link.send_states.side_effect = delayed_write
        with ThreadPoolExecutor(2) as pool:
            send = pool.submit(api.act, 'manual_choose', [0, 8])
            self.assertTrue(started.wait(2))
            stop = pool.submit(release)
            try:
                self.assertTrue(clearing.wait(2))
                self.link.clear.assert_not_called()
            finally:
                resume.set()
            send.result(timeout=3)
            self.assertIsNone(stop.result(timeout=3)['manual']['active'])
        self.link.clear.assert_called_once()
        self.assertFalse(self.engine.manual_pending)

    def test_failed_led_stop_waits_for_unique_device(self):
        lights = self.engine.lights
        lights.last['0200'] = {10: ('Blue', 'Steady')}
        lights.disable('0200')
        expected = self.writes()
        lights.writer.errors.put(('0200', 'gone'))
        lights.tick([], {}, 1)
        lights.tick(['0200'], {}, 1.5)
        lights.tick(['0200','0200'], {}, 4)
        self.assertFalse(self.writes())
        lights.tick(['0200'], {}, 5)
        lights.tick(['0200'], {}, 8)
        self.assertEqual(self.writes(), expected)

    def test_bad_page_cannot_break_view(self):
        response = Api(self.engine).act('open_page', ['missing'])
        self.assertEqual(response['page'], 'game')
        self.assertEqual(response['note']['level'], 'bad')

    def test_demo_does_not_connect(self):
        demo = self.build(demo=True)
        with patch('engine.threading.Thread') as thread:
            Api(demo).act('connect', ['test'])
            thread.assert_not_called()

    def test_bad_file_is_never_copied_by_demo(self):
        path = self.folder / 'modifiers.json'
        path.write_text('{')
        self.build(demo=True)
        self.assertEqual(list(self.folder.iterdir()), [path])
