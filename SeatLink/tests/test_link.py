import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock, patch
import threading
import time
from types import SimpleNamespace
import bridge as b
from seat_pb2 import ActorState, TelemetryStreamResponse

class Tests(unittest.TestCase):
    def test_mapping(self):
        rules = {'Pilot':'flight.cfg','Pilot / Mining':'mine.cfg'}
        for mode, expected in [(7,'mine.cfg'),(2,'flight.cfg'),(99,None)]:
            self.assertEqual(b.decode(ActorState(locomotion=3,crew_role=1,operator_mode=mode)).match(rules),expected)
        self.assertEqual(b.decode(ActorState(locomotion=1,crew_role=1)),b.Seat('On foot'))
        self.assertIsNone(b.decode(ActorState(locomotion=3,operator_mode=7)).match(rules))
        self.assertEqual(b.decode(ActorState(locomotion=3,crew_role=3,operator_mode=11)).key,'Crew / Salvage')

    def test_gate(self):
        g = b.Gate()
        pilot = b.Seat('Pilot')
        g.observe(pilot,0)
        self.assertIsNone(g.stable(1.8))
        g.observe(pilot,1.6)
        self.assertEqual(g.stable(1.7),pilot)
        self.assertIsNone(g.stable(4))
        g.observe(pilot,4)
        self.assertIsNone(g.stable(4))
        g.observe(b.Seat('Crew'),4.5)
        self.assertIsNone(g.stable(4.5))

    def test_stream(self):
        received, auth = [], []
        stop = threading.Event()
        def stream(request,context):
            auth.append(dict(context.invocation_metadata()).get('authorization'))
            # Independent wire fixture: actor.state, seated gunner, seat A, turret
            yield bytes.fromhex('32 0b 12 09 08 03 10 02 1a 01 41 28 04')
            yield bytes.fromhex('4a 02 08 02')
        def publish(status,seat):
            received.append((status,seat))
            if status=='Waiting for gameplay':
                stop.set()
        server = b.grpc.server(ThreadPoolExecutor(2))
        server.add_generic_rpc_handlers((b.grpc.method_handlers_generic_handler(
            'sc.game.telemetry.v1.GameTelemetryService',
            {'TelemetryStream':b.grpc.unary_stream_rpc_method_handler(stream)}),))
        port = server.add_insecure_port('127.0.0.1:0')
        server.start()
        try:
            worker = threading.Thread(target=b.listen,args=('sample',publish,stop,f'127.0.0.1:{port}'),daemon=True)
            worker.start()
            worker.join(3)
            self.assertEqual(auth,['Bearer sample'])
            self.assertIn(('Live',b.Seat('Gunner','Turret','A')),received)
            self.assertIn(('Waiting for gameplay',None),received)
        finally:
            stop.set()
            server.stop(0)


    def test_roles_and_modes(self):
        from modes import RULES
        for role,op,target in [('Pilot','Flight','Flight'),('Pilot','Mining','Mining'),
                               ('Pilot','Missile','Combat'),('Crew','Salvage','Salvage'),
                               ('Gunner','Turret','Turret'),('Unknown role','Turret',None)]:
            self.assertEqual(b.Seat(role,op).match(RULES),target)

    def test_range(self):
        from hidlink import report
        for args in [(0,128),(3,0),(-1,0)]:
            with self.assertRaises(ValueError):
                report(*args)
