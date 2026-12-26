import tempfile
from pathlib import Path
import unittest
import tkinter as tk
from unittest.mock import Mock, patch
from manager import Manager
from app import App, Seat
import time

class ManagerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name, filename in [('app.CONFIG', 'modifiers.json'), ('led_panel.FILE', 'lighting.json')]:
            target = patch(name, Path(folder.name) / filename)
            target.start()
            self.addCleanup(target.stop)

    @patch("manager.enumerate_controllers")
    def test_ready_with_three_devices(self, listed):
        listed.return_value = [
            {"product_id": 0x0200, "product_string": "EVO R", "path": b"r", "usage_page": 1, "usage": 4},
            {"product_id": 0x0205, "product_string": "EVO L SEM", "path": b"l", "usage_page": 1, "usage": 4},
            {"product_id": 0x0201, "product_string": "EVO L", "path": b"t", "usage_page": 1, "usage": 4},
        ]
        m = Manager()
        m.sync()
        self.assertTrue(m.ready)
        self.assertTrue(m.target_ok())
        self.assertEqual(len(m.devices), 3)
        listed.return_value = []
        m.sync()
        self.assertFalse(m.ready)
        self.assertFalse(m.target_ok())

    @patch("hidlink.enumerate_controllers", return_value=[
        {"product_id": 0x0205, "product_string": "EVO L SEM", "path": b"l", "usage_page": 1, "usage": 4},
        {"product_id": 0x0200, "product_string": "EVO R", "path": b"r", "usage_page": 1, "usage": 4},
    ])
    @patch("app.Manager")
    @patch("app.Link")
    def test_switch_and_stale(self, link, manager, _listed):
        r = tk.Tk()
        r.withdraw()
        a = App(r)
        self.addCleanup(a.close)
        a.manager.devices = [("0205", "EVO L SEM"), ("0200", "EVO R")]
        a.manager.ready = True
        r.update()
        wire = link.return_value
        wire.send.assert_not_called()
        wire.clear.assert_not_called()
        a.manual.choose(0, 8)
        wire.send_states.assert_called_once_with({"0205": (0, 8), "0200": (0, 0)})
        a.tabs.select(1)
        r.update()
        wire.clear.assert_called_once()
        self.assertFalse(a.manual.pending)
        self.assertEqual([name for _, name in a.sticks], ["EVO L SEM", "EVO R"])
        a.refresh_sticks([("0205", "EVO L SEM")])
        self.assertEqual([name for _, name in a.sticks], ["EVO L SEM"])
        a.refresh_sticks([("0205", "EVO L SEM"), ("0200", "EVO R")])
        self.assertEqual([name for _, name in a.sticks], ["EVO L SEM", "EVO R"])
        a.stick.current(0)
        a.choose_stick()
        a.rows["Mining"][1][3].set(True)
        a.stick.current(1)
        a.choose_stick()
        a.rows["Mining"][0].current(1)
        a.enable(True)
        now = time.monotonic()
        for t in [now - 1.6, now]:
            a.gate.observe(Seat("Pilot", "Mining"), t)
        a.tick()
        self.assertTrue(a.auto_pending)
        wire.send_states.assert_called_with({"0205": (0, 8), "0200": (1, 0)})
        a.tick()
        self.assertTrue(a.armed and a.auto_pending)
        self.assertEqual(wire.clear.call_count, 1)
        a.gate.last = now - 3
        a.tick()
        self.assertFalse(a.auto_pending)
        self.assertEqual(wire.clear.call_count, 2)
        self.assertTrue(a.armed)
        a.tabs.select(0)
        r.update()
        self.assertFalse(a.armed)

    @patch("hidlink.enumerate_controllers", return_value=[
        {"product_id": 0x0205, "product_string": "EVO L SEM", "path": b"l", "usage_page": 1, "usage": 4},
        {"product_id": 0x0200, "product_string": "EVO R", "path": b"r", "usage_page": 1, "usage": 4},
    ])
    @patch("app.Manager")
    @patch("app.Link")
    def test_mapping_survives_unplug(self, link, manager, _listed):
        r = tk.Tk()
        r.withdraw()
        a = App(r)
        self.addCleanup(a.close)
        a.manager.devices = [("0205", "EVO L SEM"), ("0200", "EVO R")]
        a.manager.ready = True
        a.tabs.select(1)
        r.update()
        a.stick.current(1)
        a.choose_stick()
        a.rows["Mining"][0].current(2)
        a.rows["Mining"][1][0].set(True)
        a.refresh_sticks([("0205", "EVO L SEM")])
        self.assertEqual([name for _, name in a.sticks], ["EVO L SEM"])
        self.assertEqual(a.maps["Mining"]["0200"], (2, 1))
        a.refresh_sticks([("0205", "EVO L SEM"), ("0200", "EVO R")])
        a.stick.current(1)
        a.choose_stick()
        self.assertEqual(a.read_grid()["Mining"], (2, 1))

    @patch("hidlink.enumerate_controllers", return_value=[
        {"product_id": 0x0205, "product_string": "EVO L SEM", "path": b"l", "usage_page": 1, "usage": 4},
        {"product_id": 0x0200, "product_string": "EVO R", "path": b"r", "usage_page": 1, "usage": 4},
    ])
    @patch("app.Manager")
    @patch("app.Link")
    def test_send_all_sticks(self, link, manager, _listed):
        r = tk.Tk()
        r.withdraw()
        a = App(r)
        self.addCleanup(a.close)
        a.manager.devices = [("0205", "EVO L SEM"), ("0200", "EVO R")]
        a.manager.ready = True
        a.tabs.select(1)
        r.update()
        a.rows["Mining"][1][0].set(True)
        a.send_all.set(True)
        a.toggle_all()
        a.enable(True)
        now = time.monotonic()
        for t in [now - 1.6, now]:
            a.gate.observe(Seat("Pilot", "Mining"), t)
        a.tick()
        link.return_value.send_states.assert_called_with({"0205": (0, 1), "0200": (0, 1)})
