"""LED rules and live output without a UI. Same lighting.json format as the classic window."""
import json
from storage import write_json
import time
from leds import (NAMES, LAMPS, OFF, LEFT, RIGHT, Writer, lamps, colors, output,
                  resolve, split_legacy, validate)
from paths import settings

TEST_SECONDS = 3


class Lights:
    def __init__(self, note, file=None, writer=None, demo=False):
        self.note = note
        self.file = file or settings('lighting.json', readonly=demo)
        self.demo = demo
        self.invalid = False
        self.reset()
        self.load()
        self.writer = writer or Writer()
        self.enabled = set()
        self.off_due = {}
        self.retry_after = {}
        self.last = {pid: {} for pid in NAMES}
        self.devices = []
        self.pulse = None

    def reset(self):
        self.rules = {pid: {} for pid in NAMES}
        self.pairs = {pid: {} for pid in NAMES}
        self.linked = {pid: True for pid in NAMES}

    def load(self):
        if not self.file.exists():
            return
        try:
            for pid, entries in json.loads(self.file.read_text('utf8')).items():
                saved = entries.pop('_base', None)
                self.linked[pid] = saved['linked'] if saved else not any(k in entries for k in ('0', '-1', '-2'))
                if saved:
                    pair = {int(k): v for k, v in saved['rules'].items()}
                    self.check_pair(pid, pair)
                    self.pairs[pid] = pair
                for i, rule in split_legacy(entries).items():
                    validate(pid, i, rule)
                    self.rules[pid][i] = rule
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            self.reset()
            self.invalid = True
            self.note('Invalid lighting.json. Fix or rename this file before saving.', 'bad')

    @staticmethod
    def check_pair(pid, pair):
        if not pair:
            return
        if set(pair) != {LEFT, RIGHT} or pair[LEFT][0] != pair[RIGHT][0]:
            raise ValueError('Invalid base pair')
        for i, rule in pair.items():
            validate(pid, i, rule)

    def active_rules(self, pid):
        if not self.linked[pid]:
            return self.rules[pid]
        return {**{i: r for i, r in self.rules[pid].items() if i >= 0}, **self.pairs[pid]}

    def online(self, pid):
        return self.devices.count(pid) == 1

    def save(self, pid, i, signal, rows, group=False):
        """Save one light, or the three gear lights together. No signal removes the rule."""
        entries = self.rules[pid].copy()
        for lamp in ((17, 18, 19) if group else (i,)):
            if signal:
                rule = [signal, [list(row) for row in rows]]
                validate(pid, lamp, rule)
                entries[lamp] = rule
            else:
                entries.pop(lamp, None)
        self.store(pid, entries, self.pairs[pid], False if i < 0 else self.linked[pid])

    def save_pair(self, pid, signal, rows):
        """Save both base lights from one source. Rows are red on, blue on, pattern."""
        pair = {}
        if signal:
            pair = {LEFT: [signal, [['Red' if red else 'Off', pattern] for red, _, pattern in rows]],
                    RIGHT: [signal, [['Blue' if blue else 'Off', pattern] for _, blue, pattern in rows]]}
        self.check_pair(pid, pair)
        self.store(pid, self.rules[pid], pair, True)

    def store(self, pid, entries, pair, linked):
        if self.demo:
            self.note('Demo mode does not change your saved settings.', 'warn')
            return
        if self.invalid:
            self.note('Repair lighting.json before saving.', 'bad')
            return
        if pid in self.enabled:
            self.note('Stop live LEDs on this controller before editing its rules.', 'warn')
            return
        stored = {key: {**rules, '_base': {'linked': self.linked[key], 'rules': self.pairs[key]}}
                  for key, rules in self.rules.items()}
        stored[pid] = {**entries, '_base': {'linked': linked, 'rules': pair}}
        try:
            write_json(self.file, stored)
        except OSError as err:
            self.note(str(err), 'bad')
            return
        self.rules[pid], self.pairs[pid], self.linked[pid] = entries, pair, linked
        self.note('LED rules saved', 'good')

    def test(self, pid, i, color, both=False):
        if self.demo:
            self.note('Demo mode never writes to the controllers.', 'warn')
            return
        if self.pulse or pid in self.enabled or not self.online(pid):
            self.note('Connect this stick and stop its live LEDs before testing.', 'warn')
            return
        if both:
            i, color = 0, 'Both'
        elif i not in lamps(pid) or color not in colors(i):
            raise ValueError('Unsupported LED test')
        now = time.monotonic()
        self.off_due.pop(pid, None)
        self.retry_after.pop(pid, None)
        self.pulse = (pid, i, color, now + TEST_SECONDS)
        self.writer.queue.put((pid, output({i: (color, 'Steady')}, now)))
        self.note(f'Testing {"both base lights" if both else LAMPS[i]} for {TEST_SECONDS} seconds', 'good')

    def end_test(self):
        if self.pulse:
            pid, i, _, _ = self.pulse
            self.pulse = None
            self.writer.queue.put((pid, output({i: OFF}, time.monotonic())))
            self.note('Test ended. Power cycle the stick if its native light does not return.')

    def live(self, pid, on):
        if not on:
            self.disable(pid)
        elif self.demo:
            self.note('Demo mode never writes to the controllers.', 'warn')
        elif self.pulse or not self.active_rules(pid) or not self.online(pid):
            self.note('Connect this stick and save at least one LED rule first.', 'warn')
        else:
            self.off_due.pop(pid, None)
            self.retry_after.pop(pid, None)
            self.enabled.add(pid)
            self.note('Live LEDs on. They follow the saved rules.', 'good')

    def disable(self, pid):
        if pid in self.enabled:
            self.enabled.discard(pid)
            self.note('Live LEDs off. Power cycle the stick if its native lights do not return.')
        pending = self.last[pid]
        if pending:
            self.off_due[pid] = dict.fromkeys(pending, OFF)
            self.writer.queue.put((pid, self.off_due[pid]))
            self.last[pid].clear()

    def stop(self):
        self.end_test()
        for pid in list(self.enabled):
            self.disable(pid)

    def close(self):
        self.stop()
        self.writer.close()

    def tick(self, pids, current, now):
        self.devices = pids
        if self.pulse and now >= self.pulse[3]:
            self.end_test()
        while not self.writer.errors.empty():
            pid, message = self.writer.errors.get()
            self.enabled.discard(pid)
            if pid in self.off_due:
                self.retry_after[pid] = now + 2
            else:
                self.last[pid].clear()
            self.note(f'{NAMES[pid]} USB error: {message}', 'bad')
        for pid, due in list(self.retry_after.items()):
            if now >= due and self.online(pid):
                self.writer.queue.put((pid, self.off_due[pid]))
                del self.retry_after[pid]
        for pid in list(self.enabled):
            if not self.online(pid):
                self.disable(pid)
                continue
            active = {i: resolve(rule, current) for i, rule in self.active_rules(pid).items()
                      if rule[0] in current or max(0, i) in self.last[pid]}
            changes = {i: v for i, v in output(active, now).items() if self.last[pid].get(i) != v}
            if changes:
                self.writer.queue.put((pid, changes))
                self.last[pid].update(changes)

    def snapshot(self, current):
        state = {}
        for pid in NAMES:
            values = {i: resolve(rule, current) for i, rule in self.active_rules(pid).items()}
            if self.pulse and self.pulse[0] == pid:
                _, i, color, _ = self.pulse
                values.update({LEFT: ('Red', 'Steady'), RIGHT: ('Blue', 'Steady')} if i == 0
                              else {i: (color, 'Steady')})
            state[pid] = {'rules': self.rules[pid], 'pairs': self.pairs[pid], 'linked': self.linked[pid],
                          'live': pid in self.enabled, 'testing': bool(self.pulse and self.pulse[0] == pid),
                          'assigned': list(self.active_rules(pid)), 'values': values}
        return state
