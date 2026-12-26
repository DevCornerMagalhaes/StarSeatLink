"""Direct VKB modifier output. Same 64-byte HID report VKB-Link writes to one Target."""
import hid
from mappings import pair

VID = 0x231D
REPORT_ID = 0x58
REPORT_LEN = 64
JOYSTICK_USAGES = (4, 5, 8)


def report(shift, subs):
    shift, subs = pair((shift, subs))
    data = bytearray(REPORT_LEN)
    data[0] = REPORT_ID
    data[1] = 0xA5
    data[2] = 0x0D
    data[3] = shift
    data[4] = subs
    return bytes(data)


def pid_key(item):
    return f"{item['product_id']:04X}"


def enumerate_controllers():
    found = []
    for item in hid.enumerate(VID, 0):
        if item.get("usage_page") == 1 and item.get("usage") in JOYSTICK_USAGES:
            found.append(item)
    found.sort(key=lambda item: (item.get("product_id", 0), item.get("path") or b""))
    return found


def labels(devices):
    return [(pid_key(item), (item.get("product_string") or "VKB").strip())
            for item in devices]


def unique_sticks(pairs):
    counts = {}
    for _, name in pairs:
        counts[name] = counts.get(name, 0) + 1
    shown = []
    for pid, name in pairs:
        label = f"{name} ({pid})" if counts[name] > 1 else name
        shown.append((pid, label))
    return shown


def usable_name(pid, name, previous=None):
    name = (name or "").strip()
    old = ((previous or {}).get(pid) or "").strip()
    if name and name not in ("VKB", pid):
        return name
    if old and old not in ("VKB", pid):
        return old
    return name or old or pid


def plugged_sticks(found=None, previous=None):
    if found is None:
        try:
            found = labels(enumerate_controllers())
        except OSError:
            found = []
    elif not isinstance(found, list):
        found = []
    previous = previous or {}
    pairs = []
    seen = set()
    for pid, name in found:
        if pid in seen:
            continue
        pairs.append((pid, usable_name(pid, name, previous)))
        seen.add(pid)
    return unique_sticks(pairs)


class Link:
    """Open every VKB joystick collection and write modifier bitmaps."""

    def __init__(self):
        self.handles = {}
        self.last = {}
        self.devices = []

    def refresh(self):
        current = enumerate_controllers()
        paths = {item["path"] for item in current}
        for path in list(self.handles):
            if path not in paths:
                self._close_path(path)
        for path in list(self.last):
            if path not in paths:
                self.last.pop(path, None)
        self.devices = current
        return current

    def send(self, shift, subs):
        devices = self.refresh()
        return self._apply({item["path"]: (shift, subs) for item in devices})

    def send_states(self, states):
        devices = self.refresh()
        pids = [pid_key(item) for item in devices]
        if len(pids) != len(set(pids)):
            raise OSError("Two identical sticks are connected. Unplug one.")
        assignments = {item["path"]: states.get(pid_key(item), (0, 0)) for item in devices}
        return self._apply(assignments)

    def _apply(self, assignments):
        devices = self.devices
        if not devices:
            self.close()
            raise ConnectionError("No VKB joystick connected")
        errors = []
        wrote = 0
        changed = False
        for item in devices:
            path = item["path"]
            data = report(*assignments[path])
            try:
                device = self.handles.get(path)
                if device is None:
                    device = hid.device()
                    device.open_path(path)
                    self.handles[path] = device
                written = device.write(data)
                if written != len(data):
                    raise OSError(f"Incomplete HID write ({written}/{len(data)})")
                self.last[path] = data
                wrote += 1
                changed = True
            except (OSError, ValueError, RuntimeError) as err:
                self._close_path(path)
                name = (item.get("product_string") or pid_key(item)).strip()
                errors.append(f"{name}: {err}")
        if errors:
            self.last.clear()
            raise OSError("HID write failed • " + " | ".join(errors))
        if wrote != len(devices):
            self.last.clear()
            raise OSError("HID write missed a controller")
        return changed

    def clear(self):
        try:
            self.last.clear()
            if not self.refresh() and not self.handles:
                return
            self.send(0, 0)
        finally:
            self.close()

    def close(self):
        for path in list(self.handles):
            self._close_path(path)
        self.last.clear()

    def _close_path(self, path):
        device = self.handles.pop(path, None)
        self.last.pop(path, None)
        if device is not None:
            try:
                device.close()
            except OSError:
                pass
