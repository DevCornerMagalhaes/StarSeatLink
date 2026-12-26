import tkinter as tk
import unittest
from unittest.mock import Mock, patch
from diagnostic import Panel
from hidlink import report

DEVICES = [
    {"product_id": 0x0205, "product_string": "EVO L SEM", "path": b"l", "usage_page": 1, "usage": 4},
    {"product_id": 0x0200, "product_string": "EVO R", "path": b"r", "usage_page": 1, "usage": 4},
]


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.link = Mock()
        patcher = patch("hidlink.enumerate_controllers", return_value=DEVICES)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.ui = Panel(self.root, self.link)

    def test_preview(self):
        self.ui.arm.invoke()
        self.ui.choose(0, 1)
        self.assertEqual(self.ui.hex.get(), "58 A5 0D 00 01 00 00 00")
        self.ui.clear()
        self.link.send.assert_not_called()
        self.link.send_states.assert_not_called()
        self.link.clear.assert_not_called()

    def test_ss3_history_matches_wire(self):
        self.ui.live.set(True)
        self.ui.choose(0, 4)
        self.link.send_states.assert_called_once_with({"0205": (0, 4), "0200": (0, 0)})
        self.assertIn("sS3", self.ui.history.get(0))
        self.assertTrue(self.ui.history.get(0).endswith("58 A5 0D 00 04 00 00 00"))
        self.ui.clear()
        self.assertEqual(self.ui.history.size(), 2)
        self.assertTrue(self.ui.history.get(1).endswith("58 A5 0D 00 00 00 00 00"))

    def test_clear_retry(self):
        self.ui.live.set(True)
        self.ui.choose(0, 1)
        self.link.clear.side_effect = [OSError("offline"), None]
        self.ui.clear()
        self.assertTrue(self.ui.pending)
        self.ui.clear()
        self.assertFalse(self.ui.pending)

    def test_subshift_buttons_on_wire(self):
        frame = self.root.winfo_children()[0]
        buttons = {w.cget("text"): w for row in frame.winfo_children()
                   for w in row.winfo_children() if w.winfo_class() == "TButton"}
        for n, mask in enumerate((1, 2, 4, 8, 16, 32, 64), 1):
            with self.subTest(n=n):
                self.link.reset_mock()
                self.ui.live.set(True)
                self.ui.pending = False
                self.ui.active = None
                buttons[f"SubSHIFT {n}"].invoke()
                self.link.send_states.assert_called_once_with({"0205": (0, mask), "0200": (0, 0)})
                self.assertTrue(self.ui.pending)
                self.ui.clear()
                self.link.clear.assert_called()

    def test_disable_clears(self):
        self.ui.choose(2, 0)
        self.ui.arm.invoke()
        self.link.clear.assert_called_once()
        self.assertFalse(self.ui.pending)
        self.assertFalse(self.ui.live.get())

    def test_hold_switch_and_toggle(self):
        self.ui.buttons[0, 8].invoke()
        self.assertEqual(self.ui.active, (0, 8))
        self.ui.buttons[1, 0].invoke()
        self.assertEqual(self.ui.active, (1, 0))
        self.ui.buttons[1, 0].invoke()
        self.assertFalse(self.ui.pending)
        self.assertTrue(self.ui.live.get())
        self.assertEqual(
            [call.args[0] for call in self.link.send_states.call_args_list],
            [{"0205": (0, 8), "0200": (0, 0)}, {"0205": (1, 0), "0200": (0, 0)}])
        self.link.clear.assert_called()

    @patch("hidlink.enumerate_controllers", return_value=[
        {"product_id": 0x0200, "product_string": "EVO R", "path": b"r", "usage_page": 1, "usage": 4},
        {"product_id": 0x0205, "product_string": "EVO L SEM", "path": b"l", "usage_page": 1, "usage": 4},
    ])
    def test_probe_lists_controllers(self, _):
        self.ui.probe()
        self.assertIn("2 controller", self.ui.status.get())
        self.assertIn("0200", self.ui.status.get())
        self.link.send_states.assert_not_called()
        self.assertEqual(report(0, 1)[:5], bytes.fromhex("58 A5 0D 00 01"))

    def test_send_all_and_selected_stick(self):
        self.ui.stick.current(1)
        self.ui.choose_stick()
        self.ui.choose(0, 2)
        self.link.send_states.assert_called_with({"0205": (0, 0), "0200": (0, 2)})
        self.ui.clear()
        self.link.reset_mock()
        self.ui.send_all.set(True)
        self.ui.toggle_all()
        self.ui.choose(1, 0)
        self.link.send_states.assert_called_with({"0205": (1, 0), "0200": (1, 0)})
