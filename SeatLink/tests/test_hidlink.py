import unittest
from unittest.mock import Mock, patch
from hidlink import Link, report


def device(pid, path, name):
    return {"product_id": pid, "path": path, "product_string": name,
            "usage_page": 1, "usage": 4}


class HidLinkTests(unittest.TestCase):
    def test_report_layout(self):
        data = report(2, 0x41)
        self.assertEqual(len(data), 64)
        self.assertEqual(data[:8], bytes.fromhex("58 A5 0D 02 41 00 00 00"))
        self.assertEqual(data[8:], bytes(56))
        self.assertEqual(report(0, 0)[:5], bytes.fromhex("58 A5 0D 00 00"))

    def test_range(self):
        for args in [(0, 128), (3, 0), (-1, 0)]:
            with self.assertRaises(ValueError):
                report(*args)

    @patch("hidlink.hid.device")
    @patch("hidlink.enumerate_controllers")
    def test_broadcasts_to_every_controller(self, listed, factory):
        listed.return_value = [
            device(0x0200, b"right", "EVO R"),
            device(0x0205, b"left", "EVO L SEM"),
            device(0x0201, b"third", "EVO L"),
        ]
        handles = {}

        def make():
            handle = Mock()
            handle.write.side_effect = lambda data: len(data)
            handles[len(handles)] = handle
            return handle

        factory.side_effect = make
        link = Link()
        self.assertTrue(link.send(0, 1))
        self.assertTrue(link.send(0, 1))
        self.assertEqual(factory.call_count, 3)
        payload = report(0, 1)
        for handle in handles.values():
            handle.write.assert_called_with(payload)
        link.clear()
        clear = report(0, 0)
        for handle in handles.values():
            handle.write.assert_called_with(clear)
            handle.close.assert_called()

    @patch("hidlink.hid.device")
    @patch("hidlink.enumerate_controllers")
    def test_send_states_can_split_left_and_right(self, listed, factory):
        listed.return_value = [
            device(0x0200, b"right", "EVO R"),
            device(0x0205, b"left", "EVO L SEM"),
        ]
        handles = {}

        def make():
            handle = Mock()
            handle.write.side_effect = lambda data: len(data)
            handles[len(handles)] = handle
            return handle

        factory.side_effect = make
        link = Link()
        self.assertTrue(link.send_states({"0205": (1, 0), "0200": (0, 4)}))
        writes = [handle.write.call_args[0][0] for handle in handles.values()]
        self.assertEqual(sorted(payload[:5] for payload in writes), [
            bytes.fromhex("58 A5 0D 00 04"),
            bytes.fromhex("58 A5 0D 01 00"),
        ])
        self.assertTrue(link.send_states({"0205": (1, 0), "0200": (0, 4)}))
        self.assertTrue(link.send_states({"0205": (0, 1)}))
        last = [handle.write.call_args[0][0][:5] for handle in handles.values()]
        self.assertEqual(sorted(last), [
            bytes.fromhex("58 A5 0D 00 00"),
            bytes.fromhex("58 A5 0D 00 01"),
        ])

    @patch("hidlink.hid.device")
    @patch("hidlink.enumerate_controllers")
    def test_identical_pids_are_refused(self, listed, factory):
        listed.return_value = [device(0x0200, b"a", "EVO R"), device(0x0200, b"b", "EVO R")]
        with self.assertRaisesRegex(OSError, "identical"):
            Link().send_states({"0200": (0, 1)})
        factory.assert_not_called()

    @patch("hidlink.enumerate_controllers", return_value=[])
    def test_missing_controllers(self, _):
        with self.assertRaisesRegex(ConnectionError, "No VKB"):
            Link().send(0, 1)
        Link().clear()
