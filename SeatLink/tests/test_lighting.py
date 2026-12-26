import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
from seat_pb2 import TelemetryStreamResponse
from leds import readings,report,resolve,preset,OFF,GEAR,send
from led_panel import Lighting

class Lights(unittest.TestCase):
    def setUp(self):
        # Collect Tk fixtures on the main thread before starting a USB worker.
        import gc
        gc.collect()
        # The editor enumerates on construction, before tests supply their fixture.
        self.enterContext(patch('hidlink.enumerate_controllers', return_value=[]))

    def test_wire(self):
        frame = TelemetryStreamResponse()
        self.assertEqual(readings(frame),{})
        frame.actor.environment.breathable_atmosphere = False
        frame.vehicle.state.flight.instruments.atmospheric_density = .05
        s = frame.vehicle.state.flight.state
        for n,state in enumerate(GEAR,1):
            s.gear = n
            data = readings(TelemetryStreamResponse.FromString(frame.SerializeToString()))
            self.assertEqual(data['Landing gear'],state)
            self.assertEqual(data['Air at character'],'Unbreathable')
            self.assertEqual(data['Ship atmosphere'],'Density > 0')
        s.ClearField('gear')
        self.assertIsNone(readings(frame)['Landing gear'])
        self.assertEqual(resolve(preset(17,'Landing gear'),{}),OFF)

    def test_reports(self):
        payload = report('0205',{17:('Green','Steady'),18:('Red','Steady')})
        self.assertEqual(len(payload),129)
        self.assertEqual(payload[:16].hex(),'59a50a00000000021118000412005024')
        self.assertEqual(report('0200',{10:('Blue','Steady')})[8:12].hex(),'0a400104')
        with self.assertRaises(ValueError):
            report('0200',{17:OFF})

    @patch('leds.hid.device')
    @patch('leds.hid.enumerate')
    def test_duplicate(self,scan,device):
        scan.return_value = [{'usage_page':1,'usage':4}]*2
        with self.assertRaises(OSError):
            send('0205',{17:OFF})
        device.assert_not_called()

    @patch('leds.send')
    def test_editor(self,write):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as directory,patch('led_panel.FILE',Path(directory)/'test.json'):
            ui = Lighting(root)
            self.addCleanup(ui.close)
            devices = [('0200','Right'),('0205','Left')]
            ui.tick(devices,{},0)
            self.assertEqual(list(ui.device.cget('values')), ['Right', 'Left'])
            ui.choose(17)
            ui.source.set('Landing gear')
            ui.edit()
            ui.save(True)
            ui.device.current(0)
            ui.select_device()
            ui.source.set('Air at character')
            ui.edit()
            ui.save()
            data = {'Landing gear':'Down','Air at character':'Unbreathable'}
            ui.tick(devices,data,1)
            write.assert_not_called()
            ui.enabled.update(['0205','0200'])
            ui.tick(devices,data,2)
            ui.tick(devices,data,3)
            ui.tick(devices,{},5)
            ui.close()
            self.assertEqual(write.call_count,6)
            for pid,entries in [call.args for call in write.call_args_list[:2]]:
                expected = {10:('Red','Steady')} if pid=='0200' else dict.fromkeys([17,18,19],('Green','Steady'))
                self.assertEqual(entries,expected)
            for call in write.call_args_list[2:]:
                self.assertTrue(all(v==OFF for v in call.args[1].values()))


    @patch('led_panel.messagebox.askokcancel',return_value=True)
    @patch('leds.send')
    def test_pulse(self,write,confirm):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        ui = Lighting(root)
        devices = [('0205','Left')]
        ui.tick(devices,{},0)
        self.assertEqual(list(ui.device.cget('values')), ['Left'])
        ui.tick([('0205','Left')],{},0)
        ui.choose(13)
        ui.tick([('0200','Right'),('0205','Left')],{},0)
        self.assertEqual(list(ui.device.cget('values')), ['Right', 'Left'])
        ui.tick([('0205','Left')],{},0)
        self.assertEqual(list(ui.device.cget('values')), ['Left'])
        self.assertEqual(ui.pid, '0205')
        ui.identify()
        ui.choose(10)
        ui.tick(devices,{},ui.pulse[2]+1)
        ui.close()
        self.assertEqual([c.args for c in write.call_args_list],[('0205',{13:('Green','Steady')}),('0205',{13:OFF})])

    def test_base_channels(self):
        from leds import LEFT,RIGHT,output,split_legacy
        for pid in ('0200','0205'):
            red = ('Red','Steady')
            blue = ('Blue','Steady')
            for left,right,expected in [(red,OFF,1),(OFF,blue,0),(red,blue,4),(OFF,OFF,0)]:
                wire = report(pid,output({LEFT:left,RIGHT:right},0))
                self.assertEqual(wire[7:9],bytes([1,0]))
                self.assertEqual(wire[11]>>5,expected)
            blinking = {LEFT:('Red','Slow blink'),RIGHT:blue}
            self.assertEqual(output(blinking,0),{0:blue})
            self.assertEqual(output(blinking,.4),{0:('Both','Steady')})
        old = split_legacy({'0':['Ship lights',[['Red','Steady'],['Blue','Steady']]]})
        self.assertEqual(resolve(old[LEFT],{'Ship lights':'On'}),red)
        self.assertEqual(resolve(old[RIGHT],{'Ship lights':'Off'}),blue)

    @patch('leds.send')
    def test_linked_editor(self,write):
        from leds import LEFT,RIGHT,output
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as directory,patch('led_panel.FILE',Path(directory)/'lighting.json'):
            ui = Lighting(root)
            self.addCleanup(ui.close)
            ui.choose(LEFT)
            self.assertTrue(ui.join.get())
            ui.source.set('Landing gear')
            ui.edit()
            ui.rows[0][1].set(True)
            ui.rows[2][0].set(True)
            ui.rows[3][0].set(True)
            ui.rows[3][1].set(True)
            ui.preview(0)
            self.assertEqual(ui.test[1][RIGHT],('Blue','Steady'))
            ui.save()
            ui.choose(RIGHT)
            self.assertTrue(ui.rows[0][1].get())
            self.assertFalse(ui.rows[0][0].get())
            ui.linkbox.invoke()
            ui.source.set('Ship lights')
            ui.edit()
            ui.save()
            ui.choose(LEFT)
            ui.source.set('Air at character')
            ui.edit()
            ui.save()
            self.assertEqual(ui.active_rules('0205')[RIGHT][0],'Ship lights')
            self.assertEqual(ui.active_rules('0205')[LEFT][0],'Air at character')
            ui.linkbox.invoke()
            ui.save()
            ui2 = Lighting(root)
            self.addCleanup(ui2.close)
            ui2.choose(LEFT)
            self.assertTrue(ui2.join.get())
            for state,expected in zip(GEAR,['Blue','Off','Red','Both']):
                values = {i:resolve(rule,{'Landing gear':state}) for i,rule in ui2.active_rules('0205').items()}
                self.assertEqual(output(values,0)[0][0],expected)
            ui2.linkbox.invoke()
            self.assertEqual(ui2.source.get(),'Air at character')
            self.assertFalse(ui2.active_rules('0200'))
            write.assert_not_called()

    def test_rules_survive_unplug(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as directory, patch('led_panel.FILE', Path(directory)/'lighting.json'):
            ui = Lighting(root)
            self.addCleanup(ui.close)
            ui.tick([('0200','Right'),('0205','Left')], {}, 0)
            ui.device.current(0)
            ui.select_device()
            ui.choose(10)
            ui.source.set('Ship lights')
            ui.edit()
            ui.save()
            saved = dict(ui.rules['0200'])
            ui.tick([('0205','Left')], {}, 1)
            self.assertEqual(list(ui.device.cget('values')), ['Left'])
            self.assertEqual(ui.rules['0200'], saved)
            ui.tick([('0200','Right'),('0205','Left')], {}, 2)
            ui.device.current(0)
            ui.select_device()
            self.assertEqual(ui.pid, '0200')
            self.assertEqual(ui.rules['0200'], saved)
            self.assertEqual(ui.active_rules('0200')[10][0], 'Ship lights')

class DiagramTests(unittest.TestCase):
    def test_led_and_label_hits(self):
        import diagram
        from leds import lamps
        for pid in ('0200','0205'):
            self.assertEqual(set(diagram.layout(pid)),set(lamps(pid)))
            for i,(x,y,u,v,label) in diagram.layout(pid).items():
                self.assertEqual(diagram.hit(pid,x,y),i)
                self.assertEqual(diagram.hit(pid,u,v),i)
                self.assertEqual(diagram.render(pid,i,{},i).size,(480,480))
            self.assertIsNone(diagram.hit(pid,0,0))
