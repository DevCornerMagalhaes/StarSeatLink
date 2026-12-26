"""Star Seat Link state without a UI. The window calls its methods and draws snapshot()."""
from collections import deque
from datetime import datetime
import threading
import time
from bridge import Gate, Seat, listen
from hidlink import Link, plugged_sticks, report
from leds import readings
import devices
from lights import Lights
from manager import Manager
from modes import COLORS, RULES
from mappings import OFF, pair
from paths import settings
from storage import read_mappings, write_json

SAMPLES = [Seat('Pilot', op, 'PilotSeat') for op in ('Flight', 'Mining', 'Combat', 'Salvage', 'Scanning')]
SAMPLES += [Seat('Gunner', 'Turret', 'UpperTurret'), Seat('Crew', 'Inactive'), Seat('On foot')]
DEMO_DEVICES = [('0205', 'VKBsim Gladiator EVO L SEM'), ('0200', 'VKBsim Gladiator EVO R')]
DEMO_READINGS = {'Landing gear': 'Down', 'Ship lights': 'On', 'Landed': 'Yes', 'VTOL': 'Up',
                 'Air at character': 'Breathable', 'Ship atmosphere': 'Density > 0'}


def describe(shift, mask):
    parts = [f'SHIFT {shift}'] if shift else []
    parts += [f'Sub {bit + 1}' for bit in range(7) if mask & (1 << bit)]
    return ' + '.join(parts) or 'Off'


class Engine:
    def __init__(self, demo=False, manager=None, link=None, lights=None, config=None):
        # The worker, WebView commands and close must serialize the entire
        # modifier write and state transition. No release mid-transfer.
        self.lock = threading.RLock()
        self.demo = demo
        self.config = config or settings('modifiers.json', readonly=demo)
        self.message = {'id': 0, 'text': '', 'level': 'info'}
        self.manager = manager or (None if demo else Manager())
        self.link = link or Link()
        self.lights = lights or Lights(self.note, demo=demo)
        self.running = threading.Event()
        self.stop = threading.Event()
        self.gate = Gate()
        self.status = 'Demo' if demo else 'Disconnected'
        self.sample = 0
        self.samples = {}
        self.sticks = []
        self.names = {}
        self.page = 'game'
        self.armed = False
        self.auto_pending = False
        self.halted = False
        self.startup_clear = not demo
        self.duplicates = False
        self.retry_clear = 0
        self.manual_again = 0
        self.loop_error = ''
        self.sent = {}
        self.checked = 0
        self.manual_pid = ''
        self.manual_all = False
        self.manual_live = True
        self.manual_active = None
        self.manual_pending = False
        self.history = deque(maxlen=50)
        self.mapping = read_mappings(self.config, self.note, demo)

    @property
    def maps(self):
        return self.mapping.maps

    @property
    def shared(self):
        return self.mapping.shared

    # Lifecycle

    def start(self):
        if self.manager:
            self.manager.worker.start()
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while not self.running.wait(0.1):
            try:
                self.tick()
            except Exception as err:  # Keep the loop alive so a held modifier can still be cleared.
                text = f'Internal error: {err}'
                if text != self.loop_error:
                    self.loop_error = text
                    self.note(text, 'bad')

    def halt(self):
        with self.lock:
            self.halted = True

    def resume(self):
        with self.lock:
            self.halted = False

    def close(self):
        """Release everything. Returns False when a clear failed and modifiers may still be on."""
        with self.lock:
            self.halted = True
            self.release()
            return not (self.auto_pending or self.manual_pending)

    def shutdown(self):
        self.running.set()
        self.stop.set()
        with self.lock:
            self.link.close()
            self.lights.close()
        if self.manager:
            self.manager.shutdown()

    def note(self, text, level='info'):
        self.message = {'id': self.message['id'] + 1, 'text': text, 'level': level}

    # Mappings

    def set_mapping(self, pid, mode, shift, mask):
        if self.armed:
            self.note('Stop automatic output before editing.', 'warn')
            return
        if self.mapping.send_all or pid in dict(self.sticks):
            self.mapping.edit(pid, mode, shift, mask)

    def set_send_all(self, on, pid=''):
        """Turning it on starts from the grid that is on screen, as before."""
        if self.armed:
            self.note('Stop automatic output before editing.', 'warn')
            return
        if on and not self.mapping.send_all and pid not in dict(self.sticks):
            self.note('Connect a stick before sending the visible mapping to all sticks.', 'warn')
            return
        self.mapping.share(on, pid)

    def settings(self, mode):
        return self.mapping.resolve(mode, self.sticks)

    def save_mappings(self):
        if self.demo:
            self.note('Demo mode does not change your saved settings.', 'warn')
            return
        try:
            write_json(self.config, self.mapping.payload())
        except OSError as err:
            self.note(str(err), 'bad')
            return
        self.mapping.dirty = False
        self.note('Mappings saved', 'good')

    # Output

    def arm(self):
        if self.demo:
            self.note('Demo mode never writes to the controllers.', 'warn')
        elif self.duplicates:
            self.note('Two identical sticks are connected. Unplug one.', 'warn')
        elif not self.sticks or self.manual_pending or self.auto_pending or self.startup_clear:
            self.note('Connect a controller and clear any held output first.', 'warn')
        elif not any(any(value) for mode in COLORS for value in self.settings(mode).values()):
            self.note('Choose at least one SHIFT or SubSHIFT first.', 'warn')
        else:
            self.armed = True
            self.note('Automatic output on. Waiting for stable telemetry.', 'good')

    def clear(self, disarm=True):
        if disarm:
            self.armed = False
        if self.demo:
            self.manual_active = None
            self.manual_pending = False
            return
        self.manual_active = None
        if not self.sticks and not self.sent and not self.auto_pending and not self.manual_pending:
            self.note('Nothing to release. No VKB stick is connected.', 'warn')
            return
        try:
            self.link.clear()
        except OSError as err:
            self.armed = False
            self.auto_pending = True
            self.note(f'Clear failed, modifiers may still be on: {err}', 'bad')
            return
        self.auto_pending = self.manual_pending = False
        self.startup_clear = False
        self.sent = {}
        self.record('all', 0, 0)

    def release(self):
        if self.armed or self.auto_pending or self.manual_pending:
            self.clear()
        self.manual_active = None

    def record(self, scope, shift, mask):
        self.history.appendleft({'time': datetime.now().strftime('%H:%M:%S.%f')[:-3], 'scope': scope,
                                 'label': describe(shift, mask) if shift or mask else 'Clear',
                                 'hex': report(shift, mask)[:8].hex(' ').upper()})

    def open_page(self, page):
        if page not in ('game', 'manual', 'leds'):
            raise ValueError('Unknown page')
        if page != self.page:
            was = self.armed
            self.page = page
            self.release()
            if was and not self.armed:
                self.note('Automatic output is off. Turn it on again on the Star Citizen tab.', 'warn')

    # Manual

    def manual_choose(self, shift, mask):
        value = pair((shift, mask))
        if self.halted:
            return
        if self.duplicates:
            self.note('Two identical sticks are connected. Unplug one.', 'warn')
        elif self.armed or self.auto_pending or self.startup_clear:
            self.note('Automatic output is active or waiting to clear.', 'warn')
        elif self.manual_pending and self.manual_active is None:
            self.note('State unknown. Clear before choosing a modifier.', 'warn')
        elif self.manual_active == value:
            self.clear()
        elif not self.sticks:
            self.note('No controller connected.', 'warn')
        elif self.demo or not self.manual_live:
            self.manual_active = value
        else:
            states = {pid: value if self.manual_all or pid == self.manual_pid else OFF for pid, _ in self.sticks}
            self.manual_pending = True
            try:
                self.link.send_states(states)
            except OSError as err:
                self.clear()
                self.note(f'Send failed: {err}', 'bad')
                return
            self.manual_active = value
            self.sent = states
            self.manual_again = time.monotonic() + 1
            self.record('all' if self.manual_all else self.names[self.manual_pid], *value)

    def manual_target(self, pid, everyone):
        self.manual_off()
        self.manual_all = bool(everyone)
        if pid in dict(self.sticks):
            self.manual_pid = pid

    def manual_output(self, on):
        self.manual_off()
        self.manual_live = bool(on)

    def manual_off(self):
        if self.manual_pending:
            self.clear()
        self.manual_active = None

    # Telemetry

    def connect(self, secret):
        if self.demo:
            self.note('Demo uses simulated telemetry.', 'warn')
            return
        token = secret.strip()
        if not token or not token.isascii() or not token.isprintable():
            self.note('Paste the Game Telemetry Passphrase from Star Citizen options.', 'warn')
            return
        self.disconnect()
        self.stop = stop = threading.Event()
        self.status = 'Connecting…'

        def publish(status, seat):
            with self.lock:
                if not stop.is_set():
                    self.status = status
                    if status != 'Live':
                        self.samples.clear()
                    self.gate.observe(seat, time.monotonic())

        def on_frame(frame):
            data = readings(frame)
            with self.lock:
                if not stop.is_set():
                    now = time.monotonic()
                    self.samples.update({key: (value, now) for key, value in data.items()})

        threading.Thread(target=listen, args=(token, publish, stop), kwargs={'on_frame': on_frame},
                         daemon=True).start()

    def disconnect(self):
        self.stop.set()
        self.gate = Gate()
        self.samples.clear()
        self.status = 'Disconnected'

    def next_sample(self):
        self.sample = (self.sample + 1) % len(SAMPLES)

    def observe(self, now):
        """Return the raw seat, the matched mode and the fresh readings."""
        if self.demo:
            seat = SAMPLES[self.sample]
            mode = seat.match(RULES)
            return seat, mode, {**DEMO_READINGS, 'Seat mode': mode}
        stable = self.gate.stable(now)
        return (self.gate.seat if now - self.gate.last <= 2 else None,
                stable.match(RULES) if stable else None,
                {key: value for key, (value, at) in self.samples.items() if now - at <= 2 and value})

    # Loop

    def refresh_sticks(self, devices):
        pids = [pid for pid, _ in devices]
        self.duplicates = len(pids) != len(set(pids))
        updated = plugged_sticks(devices, self.names)
        changed = {pid for pid, _ in updated} != {pid for pid, _ in self.sticks}
        self.sticks = updated
        self.names.update(updated)
        if self.duplicates and (self.armed or self.manual_pending):
            self.clear()
            self.note('Two identical sticks are connected. Output stopped.', 'bad')
        if self.startup_clear and self.sticks and not self.demo and not self.auto_pending:
            self.clear()
            if not self.auto_pending:
                self.note('Modifiers cleared. A previous session may have left one on.', 'warn')
        if changed:
            if self.manual_pending and self.manual_active:
                self.clear()
                self.note('Controllers changed. Held modifier cleared.', 'warn')
            pids = [pid for pid, _ in updated]
            if self.manual_pid not in pids:
                self.manual_pid = pids[0] if pids else ''

    def tick(self, now=None):
        with self.lock:
            now = time.monotonic() if now is None else now
            devices = DEMO_DEVICES if self.demo else self.manager.devices
            if devices is not None:
                self.refresh_sticks(devices)
            _, mode, current = self.observe(now)
            if self.armed and not self.sticks:
                self.release()
                self.note('Controllers disconnected. Automatic output is off.', 'bad')
            unresolved = (self.auto_pending and not self.armed) or (self.manual_pending and not self.manual_active)
            if unresolved and self.sticks and now >= self.retry_clear:
                self.retry_clear = now + 2
                self.clear()
            if self.armed and not self.halted and not self.duplicates:
                self.follow(mode, now)
            elif (self.manual_pending and self.manual_active and not self.halted
                  and not self.demo and self.manual_live and now >= self.manual_again):
                self.manual_again = now + 1
                try:
                    self.link.send_states(self.sent)
                except OSError as err:
                    self.clear()
                    self.note(f'Send failed: {err}', 'bad')
            self.lights.tick([pid for pid, _ in devices or []], current, now)

    def follow(self, mode, now):
        states = self.settings(mode) if mode else {}
        if not any(any(value) for value in states.values()):
            if self.auto_pending:
                self.clear(disarm=False)
            return
        self.checked = now
        self.auto_pending = True
        try:
            wrote = self.link.send_states(states)
        except OSError as err:
            self.armed = False
            self.note(f'Send failed. Automatic output is off: {err}', 'bad')
            return
        if wrote:
            for pid, value in states.items():
                if value != self.sent.get(pid, OFF):
                    self.record(self.names[pid], *value)
        self.sent = states

    def status_text(self, fresh):
        if not fresh and self.status == 'Live':
            return 'No recent game data'
        if self.status.startswith('Retrying • UNAVAILABLE'):
            return 'Game not found, retrying'
        if self.status == 'Stream closed':
            return 'Game disconnected, retrying'
        if self.status in ('Check passphrase and reconnect', 'Invalid passphrase'):
            return 'Passphrase refused'
        return self.status

    # View

    def snapshot(self):
        with self.lock:
            now = time.monotonic()
            seat, mode, current = self.observe(now)
            fresh = self.demo or now - self.gate.last <= 2
            return {
                'demo': self.demo, 'page': self.page, 'note': self.message,
                'scanning': not self.demo and self.manager.devices is None,
                'sticks': [{'pid': pid, 'name': name, 'leds': devices.known(pid),
                            'live': pid in self.lights.enabled,
                            'output': describe(*self.sent.get(pid, OFF))} for pid, name in self.sticks],
                'status': self.status_text(fresh),
                'connected': not self.demo and self.status not in ('Disconnected', 'Invalid passphrase',
                                                                   'Check passphrase and reconnect',
                                                                   'Passphrase refused'),
                'duplicates': self.duplicates,
                'mode': mode, 'checking': bool(seat and not mode and seat.match(RULES)),
                'seat': seat.key if seat else '', 'seat_name': seat.name if seat else '', 'readings': current,
                'armed': self.armed, 'unresolved': not self.armed and self.auto_pending,
                'send_all': self.mapping.send_all, 'shared': self.shared, 'maps': self.maps, 'dirty': self.mapping.dirty,
                'manual': {'pid': self.manual_pid, 'all': self.manual_all, 'live': self.manual_live,
                           'active': self.manual_active,
                           'hex': report(*(self.manual_active or OFF))[:8].hex(' ').upper(),
                           'history': list(self.history)[:12]},
                'lights': self.lights.snapshot(current),
            }
