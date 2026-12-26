"""Modifier values and mapping rules. No file, UI or USB dependencies."""
from dataclasses import dataclass, field
from modes import COLORS

OFF = (0, 0)


def pair(value):
    shift, mask = value
    if type(shift) is not int or type(mask) is not int or shift not in (0, 1, 2) or not 0 <= mask <= 127:
        raise ValueError("Invalid modifier selection")
    return shift, mask


@dataclass
class Mappings:
    send_all: bool = False
    shared: dict = field(default_factory=lambda: {m: OFF for m in COLORS})
    maps: dict = field(default_factory=lambda: {m: {} for m in COLORS})
    dirty: bool = False

    def edit(self, pid, mode, shift, mask):
        if mode not in COLORS:
            raise ValueError("Unknown mode")
        value = pair((shift, mask))
        if self.send_all:
            self.shared[mode] = value
        else:
            self.maps[mode][pid] = value
        self.dirty = True

    def share(self, on, pid):
        if on and not self.send_all:
            self.shared = {mode: self.maps[mode].get(pid, OFF) for mode in COLORS}
        self.send_all = bool(on)
        self.dirty = True

    def resolve(self, mode, sticks):
        return {pid: self.shared[mode] if self.send_all else self.maps[mode].get(pid, OFF)
                for pid, _ in sticks}

    def payload(self):
        return {'send_all': self.send_all, 'shared': self.shared.copy(),
                'modes': {mode: entries.copy() for mode, entries in self.maps.items()}}


def decode(saved):
    """Return send_all, shared and per-controller maps. Also reads both older formats."""
    modes = saved.get('modes', saved)
    send_all = bool(saved.get('send_all'))
    maps = {mode: {} for mode in COLORS}
    shared = {mode: OFF for mode in COLORS}
    for mode in COLORS:
        value = modes.get(mode, {})
        if isinstance(value, list):
            shared[mode] = pair(value)
            send_all = True
        else:
            maps[mode] = {str(pid).upper(): pair(item) for pid, item in value.items()}
    for mode, value in saved.get('shared', {}).items():
        if mode in shared:
            shared[mode] = pair(value)
    return Mappings(send_all, shared, maps)
