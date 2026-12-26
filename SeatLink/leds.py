"""Temporary HID lighting only. Device maps and report format referenced in README."""
import math
import hid
import queue
import threading
from modes import COLORS, RULES
from bridge import decode
import devices

NAMES = {'0200':'Right EVO', '0205':'Left EVO + SEM'}
LEFT,RIGHT = -1,-2  # Local UI keys only. Never transmitted.
LAMPS = {LEFT:'Base left · red',RIGHT:'Base right · blue',10:'Grip oval',11:'Grip dot',12:'A1',13:'A2',14:'B1',15:'B2',16:'B3',
         17:'Gear left',18:'Gear center',19:'Gear right'}
PALETTE = dict(Off='#364659',Red='#ff4c54',Green='#38e898',Amber='#ffad32',Blue='#428cff',
               Cyan='#39e3ff',White='#ffffff',Purple='#bb70ff',Yellow='#ffe534')
PATTERNS = ('Steady','Slow blink','Fast blink')
GEAR = ('Up','Deploying','Down','Retracting')
SIGNALS = {'Landing gear':GEAR,'Air at character':('Breathable','Unbreathable'),
           'Ship atmosphere':('Density > 0','Zero density'),'Ship lights':('On','Off'),
           'VTOL':GEAR,'Landed':('Yes','No'),'Seat mode':tuple(COLORS)}
DEFAULTS = {'Landing gear':['Off','Amber','Green','Amber'],'Air at character':['Green','Red'],
            'Ship atmosphere':['Cyan','Off'],'Seat mode':['White','Blue','Red','Amber','Green','Purple','Cyan','Yellow']}

def lamps(pid):
    return tuple(i for i in LAMPS if i<=11 or pid=='0205') if pid in NAMES else ()

def colors(i):
    return {LEFT:('Off','Red'),RIGHT:('Off','Blue'),10:tuple(PALETTE),11:('Off','Red')}.get(i,('Off','Green','Red','Amber'))

def preset(i,signal):
    states = SIGNALS[signal]
    palette = colors(i)
    desired = DEFAULTS.get(signal,DEFAULTS['Landing gear'] if signal=='VTOL' else ['Green','Off'])
    if len(palette)==2:
        if signal=='Air at character' and palette[1]=='Red':
            desired = ['Off','Red']
        elif signal=='Seat mode':
            desired = [palette[1] if c==palette[1] else 'Off' for c in desired]
    return [signal,[[color if color in palette else palette[1],'Slow blink' if state in ('Deploying','Retracting') else 'Steady']
                    for state,color in zip(states,desired)]]

def validate(pid,i,rule):
    signal,rows = rule
    if i not in lamps(pid) or len(rows)!=len(SIGNALS[signal]) or any(
            color not in colors(i) or pattern not in PATTERNS for color,pattern in rows):
        raise ValueError('Invalid LED mapping')

def readings(frame):
    data = {}
    if frame.actor.HasField('environment'):
        data['Air at character'] = 'Breathable' if frame.actor.environment.breathable_atmosphere else 'Unbreathable'
    if frame.actor.HasField('state'):
        data['Seat mode'] = decode(frame.actor.state)
        if data['Seat mode']:
            data['Seat mode'] = data['Seat mode'].match(RULES)
    if frame.vehicle.HasField('state'):
        v = frame.vehicle.state
        data['Ship lights'] = 'On' if v.lights_enabled else 'Off'
        if v.flight.HasField('state'):
            s = v.flight.state
            data['Landed'] = 'Yes' if s.is_landed else 'No'
            for label,value in [('Landing gear',s.gear),('VTOL',s.vtol)]:
                data[label] = GEAR[value-1] if 1<=value<=4 else None
        if v.flight.HasField('instruments'):
            density = v.flight.instruments.atmospheric_density
            data['Ship atmosphere'] = ('Density > 0' if density else 'Zero density') if math.isfinite(density) and density>=0 else None
    return data

OFF = ('Off','Steady')
def resolve(rule,current):
    signal,rows = rule
    state = current.get(signal)
    return tuple(rows[SIGNALS[signal].index(state)]) if state in SIGNALS[signal] else OFF

def split_legacy(entries):
    result = {int(k):v for k,v in entries.items()}
    if 0 in result:
        signal,rows = result.pop(0)
        for key,color in ((LEFT,'Red'),(RIGHT,'Blue')):
            result.setdefault(key,[signal,[[c if c==color else 'Off',p] for c,p in rows]])
    return result

def phase_color(value,now):
    color,pattern = value
    return color if pattern=='Steady' or int(now*(3 if pattern=='Slow blink' else 5))%2 else 'Off'

def output(values,now):
    # Always recompute both channels together. The wire format has one flash field.
    result = dict(values)
    if LEFT in result or RIGHT in result:
        red = phase_color(result.pop(LEFT,OFF),now)=='Red'
        blue = phase_color(result.pop(RIGHT,OFF),now)=='Blue'
        result[0] = (('Off','Blue','Red','Both')[int(blue)+2*int(red)],'Steady')
    return result

RGB = {'Red':5,'Green':40,'Blue':320,'White':365,'Cyan':360,'Amber':21,'Purple':323,'Yellow':45}

def block(pid,i,color,pattern):
    kind = devices.kind(pid,i)
    allowed = ('Off','Blue','Red','Both') if kind=='br' else palette(pid,i)
    if i<0 or color not in allowed or pattern not in PATTERNS or not devices.carries(pid,i):
        raise ValueError('Unsupported LED request')
    mode = a = b = 0
    if color!='Off':
        if kind=='rgb':
            a = RGB[color]
        elif kind=='gr':
            mode,a,b = {'Green':(0,24,0),'Red':(1,0,40),'Amber':(4,24,40)}[color]
        elif kind=='br' and color=='Both':
            mode,a,b = 4,511,511
        elif kind=='br' and color=='Red':
            mode,b = 1,365
        else:
            a = 365
    flash = PATTERNS.index(pattern)+1 if color!='Off' or kind=='gr' else 0
    return bytes([i])+(a | b<<9 | flash<<18 | mode<<21).to_bytes(3,'little')

def palette(pid,i):
    kind = devices.kind(pid,i)
    return {LEFT:('Off','Red'),RIGHT:('Off','Blue'),'rgb':tuple(PALETTE),'mono':('Off','Red'),
            'gr':('Off','Green','Red','Amber'),'br':('Off','Blue','Red','Both')}[kind if kind!='split' else i]

def suggest(pid,i,signal):
    states = SIGNALS[signal]
    options = palette(pid,i)
    desired = DEFAULTS.get(signal,DEFAULTS['Landing gear'] if signal=='VTOL' else ['Green','Off'])
    if len(options)==2:
        if signal=='Air at character' and options[1]=='Red':
            desired = ['Off','Red']
        elif signal=='Seat mode':
            desired = [options[1] if c==options[1] else 'Off' for c in desired]
    return [signal,[[color if color in options else options[1],'Slow blink' if state in ('Deploying','Retracting') else 'Steady']
                    for state,color in zip(states,desired)]]

def check(pid,i,rule,key=None):
    signal,rows = rule
    if i not in devices.shown(pid,key) or len(rows)!=len(SIGNALS[signal]) or any(
            color not in palette(pid,i) or pattern not in PATTERNS for color,pattern in rows):
        raise ValueError('Invalid LED mapping')

def report(pid,values):
    if not devices.known(pid) or not values or not all(devices.carries(pid,i) and i>=0 for i in values):
        raise ValueError('Unexpected LED or controller')
    data = bytes([0x59,0xA5,10,0,0,0,0,len(values)])
    return (data+b''.join(block(pid,i,*v) for i,v in values.items())).ljust(129,b'\0')

def send(pid,values):
    payload = report(pid,values)
    matches = [x for x in hid.enumerate(0x231d,int(pid,16)) if x['usage_page']==1 and x['usage']==4]
    if len(matches)!=1:
        raise OSError('Missing or duplicate controller')
    device = hid.device()
    try:
        device.open_path(matches[0]['path'])
        if device.send_feature_report(payload)!=len(payload):
            raise OSError('Incomplete LED transfer')
    finally:
        device.close()

class Writer:
    """One ordered USB writer, separate from the modifier and telemetry loops."""
    def __init__(self):
        self.queue = queue.Queue()
        self.errors = queue.SimpleQueue()
        self.worker = threading.Thread(target=self.run,daemon=True)
        self.worker.start()

    def run(self):
        while True:
            item = self.queue.get()
            if item is None:
                return
            pid,values = item
            try:
                send(pid,values)
            except (OSError,ValueError,RuntimeError) as error:
                self.errors.put((pid,str(error)))

    def close(self):
        self.queue.put(None)
        self.worker.join(2)
