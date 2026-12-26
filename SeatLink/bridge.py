"""Read-only local Star Citizen seat telemetry."""
import time
from dataclasses import dataclass
import grpc
from seat_pb2 import TelemetryStreamResponse

RPC = '/sc.game.telemetry.v1.GameTelemetryService/TelemetryStream'
ROLES = {1:'Pilot', 2:'Gunner', 3:'Crew'}
MODES = {1:'Inactive', 2:'Flight', 3:'Combat', 4:'Turret', 5:'Missile',
         6:'Scanning', 7:'Mining', 8:'Quantum navigation', 9:'Refuel', 11:'Salvage'}
RULES = ['On foot', 'EVA'] + [key for role in ROLES.values()
    for key in [role] + [role+' / '+mode for mode in MODES.values()]]

@dataclass(frozen=True)
class Seat:
    role: str
    mode: str = ''
    name: str = ''

    @property
    def key(self):
        return self.role + (' / '+self.mode if self.mode else '')

    def match(self, rules):
        if self.key not in RULES:
            return None
        return rules.get(self.key) or rules.get(self.role)

def decode(state):
    if state.locomotion in (1, 2):
        return Seat({1:'On foot', 2:'EVA'}[state.locomotion])
    if state.locomotion != 3:
        return None
    return Seat(ROLES.get(state.crew_role, 'Unknown role'),
                MODES.get(state.operator_mode, 'Unknown mode' if state.operator_mode else ''),
                state.seat_name)

def listen(secret, publish, stop, endpoint='127.0.0.1:2942',on_frame=None):
    while not stop.is_set():
        publish('Connecting…', None)
        try:
            with grpc.insecure_channel(endpoint, options=[('grpc.enable_http_proxy',0)]) as channel:
                call = channel.unary_stream(RPC, response_deserializer=TelemetryStreamResponse.FromString)
                playing = True
                for frame in call(b'', metadata=(('authorization','Bearer '+secret),)):
                    if stop.is_set():
                        return
                    if frame.HasField('game'):
                        playing = frame.game.state == 3
                    if on_frame and playing:
                        on_frame(frame)
                    if not playing:
                        publish('Waiting for gameplay', None)
                    elif frame.actor.HasField('state'):
                        publish('Live', decode(frame.actor.state))
            publish('Stream closed', None)
        except grpc.RpcError as err:
            if err.code() in (grpc.StatusCode.UNAUTHENTICATED, grpc.StatusCode.PERMISSION_DENIED):
                publish('Check passphrase and reconnect', None)
                return
            publish('Retrying • '+err.code().name, None)
        except ValueError:
            publish('Invalid passphrase', None)
            return
        stop.wait(3)

class Gate:
    """Require recent, continuous observations before offering any files."""
    def __init__(self):
        self.seat = None
        self.last = self.since = float('-inf')

    def observe(self, seat, now):
        if seat != self.seat or now-self.last > 2:
            self.since = now
        self.seat, self.last = seat, now

    def stable(self, now):
        return self.seat if now-self.last <= 2 and self.last-self.since >= 1.5 else None
