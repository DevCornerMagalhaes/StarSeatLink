"""Only explicit commands cross the WebView boundary."""
import base64
import io
import diagram
from leds import PALETTE, PATTERNS, SIGNALS, palette, suggest
from modes import COLORS
import devices

ENGINE_ACTIONS = {'set_mapping', 'set_send_all', 'save_mappings', 'arm', 'clear', 'release', 'open_page',
                  'manual_choose', 'manual_target', 'manual_output', 'connect', 'disconnect', 'next_sample'}
LED_ACTIONS = {'save', 'save_pair', 'test', 'live', 'stop', 'choose_map'}


def art(pid):
    data = io.BytesIO()
    diagram.background(pid).save(data, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(data.getvalue()).decode()


def board(pid, key):
    lamps = devices.shown(pid, key)
    drawn = pid in ('0200', '0205') and key == devices.default_profile(pid)
    return {'lamps': lamps, 'names': {i: devices.label(pid, i, key) for i in lamps},
            'colors': {i: palette(pid, i) for i in lamps},
            'presets': {i: {signal: suggest(pid, i, signal)[1] for signal in SIGNALS} for i in lamps},
            'gear': devices.gear(pid, key), 'paired': devices.paired(pid),
            'title': devices.profile_name(pid, key),
            'layout': diagram.layout(pid) if drawn else None, 'art': art(pid) if drawn else None}


class Api:
    """Only boot, state and act are reachable. The engine is not stored on this object."""
    def __init__(self, engine):
        self._engine = engine

    def boot(self):
        return {'modes': COLORS, 'signals': SIGNALS, 'patterns': PATTERNS, 'palette': PALETTE,
                'boards': {pid: {key: board(pid, key) for key in devices.profiles(pid)} for pid in devices.DEVICES},
                'maps': {pid: [{'id': key, 'name': devices.profile_name(pid, key)} for key in devices.profiles(pid)]
                         for pid in devices.DEVICES}}

    def state(self):
        return self._engine.snapshot()

    def act(self, name, args):
        engine = self._engine
        with engine.lock:
            try:
                if engine.halted:
                    raise ValueError('Star Seat Link is closing')
                if not isinstance(name, str) or not isinstance(args, list):
                    raise ValueError('Bad action arguments')
                if name in ENGINE_ACTIONS:
                    getattr(engine, name)(*args)
                elif name.startswith('led_') and name[4:] in LED_ACTIONS:
                    getattr(engine.lights, name[4:])(*args)
                else:
                    raise ValueError(f'Unknown action {name}')
            except Exception as err:
                engine.note(f'Rejected: {err}', 'bad')
            return engine.snapshot()
