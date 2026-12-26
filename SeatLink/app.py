import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
import json
from storage import write_json
from mappings import pair
from pathlib import Path
from bridge import Gate, Seat, listen
from modes import COLORS, RULES
from hidlink import Link, report, plugged_sticks
from manager import Manager
from diagnostic import Panel
from led_panel import Lighting
from leds import readings

CONFIG = Path(__file__).with_name('modifiers.json')
SAMPLES = [Seat('Pilot',op,'PilotSeat') for op in ('Flight','Mining','Combat','Salvage','Scanning')]
SAMPLES += [Seat('Gunner','Turret','UpperTurret'), Seat('Crew','Inactive'), Seat('On foot')]




def mapping_on(states):
    return any(shift or mask for shift, mask in states.values())


def sticks_for(saved, found=None, previous=None):
    return plugged_sticks(found, previous)


def saved_pids(modes, current):
    pids = list(current)
    if isinstance(modes, dict):
        for value in modes.values():
            if isinstance(value, dict):
                for pid in value:
                    key = str(pid).upper()
                    if key not in pids:
                        pids.append(key)
    return pids


def load_mode(value, pids):
    if isinstance(value, (list, tuple)):
        shared = pair(value)
        return {pid: shared for pid in pids}
    if isinstance(value, dict):
        states = {pid: (0, 0) for pid in pids}
        for pid, item in value.items():
            states[str(pid).upper()] = pair(item)
        return states
    raise ValueError('Invalid modifier mapping')


def split_saved(saved):
    if isinstance(saved, dict) and isinstance(saved.get('modes'), dict):
        return bool(saved.get('send_all')), saved['modes']
    return False, saved if isinstance(saved, dict) else {}

class App:
    def __init__(self,root,demo=False):
        self.root,self.demo = root,demo
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.gate = Gate()
        self.status = 'Disconnected'
        self.sample = 0
        self.manager = None if demo else Manager()
        self.link = Link()
        self.lighting = None
        self.samples = {}
        self.manual = None
        self.auto_pending = False
        self.retry_clear = 0
        self.armed = False
        self.rows = {}
        self.controls = []
        self.sticks = []
        self.maps = {}
        self.shared = {}
        self.editing = ''
        root.title('Star Seat Link   /   VKB HID')
        root.minsize(740, 520)
        root.protocol('WM_DELETE_WINDOW',self.close)
        root.bind('<Escape>', lambda _: self.release())
        outer = ttk.Frame(root,padding=12)
        outer.pack(fill='both',expand=True)
        if self.manager:
            header = ttk.Frame(outer)
            header.pack(fill='x')
            self.connection = ttk.Label(header,font=('Segoe UI',10,'bold'),wraplength=340)
            self.connection.pack(side='left')
            ttk.Button(header,text='Retry',command=self.manager.retry.set).pack(side='right')
            self.target = ttk.Label(outer,wraplength=530)
            self.target.pack(anchor='w',pady=5)
            self.tabs = ttk.Notebook(outer)
            self.tabs.pack(fill='both',expand=True)
            manual_frame = ttk.Frame(self.tabs)
            self.manual = Panel(manual_frame,self.link)
            self.tabs.add(manual_frame,text='  Manual  ')
            self.manager.worker.start()
        pane = ttk.Frame(self.tabs if self.manager else outer,padding=12)
        if self.manager:
            self.tabs.add(pane,text='  Star Citizen  ')
            lights = ttk.Frame(self.tabs)
            self.tabs.add(lights,text='  LED studio  ')
            self.lighting = Lighting(lights)
            self.page = self.tabs.select()
            self.tabs.bind('<<NotebookTabChanged>>',self.changed)
        else:
            pane.pack(fill='both',expand=True)
        bar = ttk.Frame(pane)
        bar.pack(fill='x')
        if demo:
            ttk.Label(bar,text='DEMO   /   Simulated seats • output disabled').pack(side='left')
        else:
            ttk.Label(bar,text='Game passphrase').pack(side='left')
            self.secret = ttk.Entry(bar,show='*',width=30)
            self.secret.pack(side='left',padx=10)
        ttk.Button(bar,text='Next seat' if demo else 'Connect',command=self.connect).pack(side='right')
        self.heading = tk.Label(pane,width=29,anchor='w',font=('Segoe UI',20,'bold'),bg='#102338',padx=16,pady=10)
        self.heading.pack(fill='x',pady=(16,0))
        self.detail = tk.Label(pane,anchor='w',bg='#102338',fg='white',padx=16,pady=8)
        self.detail.pack(fill='x')
        self.note = tk.StringVar(value='Monitor only • no output')
        grid = ttk.Frame(pane)
        grid.pack(fill='x',pady=12)
        saved = {}
        if CONFIG.exists():
            try:
                saved = json.loads(CONFIG.read_text('utf8'))
                if not isinstance(saved, dict):
                    raise ValueError('Invalid settings')
            except (KeyError,ValueError,TypeError,OSError,json.JSONDecodeError):
                saved = {}
                self.note.set('Invalid settings • all mappings off')
        send_all, modes = split_saved(saved)
        self.sticks = sticks_for(modes)
        pids = saved_pids(modes, [pid for pid,_ in self.sticks])
        try:
            for key in COLORS:
                self.maps[key] = load_mode(modes.get(key, (0, 0)), pids)
        except (KeyError,ValueError,TypeError):
            self.maps = {key: {pid: (0, 0) for pid in pids} for key in COLORS}
            send_all = False
            self.note.set('Invalid settings • all mappings off')
        first_pid = self.sticks[0][0] if self.sticks else ''
        saved_shared = saved.get('shared') if isinstance(saved, dict) else None
        try:
            if isinstance(saved_shared, dict):
                self.shared = {key: pair(saved_shared.get(key, (0, 0))) for key in COLORS}
            else:
                self.shared = {key: self.maps[key].get(first_pid, (0, 0)) for key in COLORS}
        except (KeyError,ValueError,TypeError):
            self.shared = {key: (0, 0) for key in COLORS}
            send_all = False
            self.note.set('Invalid settings • all mappings off')
        if modes and all(isinstance(modes.get(key), (list, tuple)) for key in COLORS if key in modes):
            send_all = True
            self.shared = {key: self.maps[key].get(first_pid, (0, 0)) for key in COLORS}
        pick = ttk.Frame(pane)
        pick.pack(fill='x', pady=(10,0), before=grid)
        ttk.Label(pick, text='Stick').pack(side='left')
        self.stick = ttk.Combobox(pick, values=[name for _, name in self.sticks], state='readonly', width=34)
        if self.sticks:
            self.stick.current(0)
        self.stick.pack(side='left', padx=8)
        self.stick.bind('<<ComboboxSelected>>', self.choose_stick)
        self.send_all = tk.BooleanVar(value=send_all)
        self.all_box = ttk.Checkbutton(pick, text='Send to all sticks', variable=self.send_all, command=self.toggle_all)
        self.all_box.pack(side='left', padx=8)
        self.controls.extend([self.stick, self.all_box])
        self.editing = first_pid
        for j,title in enumerate(['Mode','SHIFT']+['Sub '+str(n) for n in range(1,8)]):
            ttk.Label(grid,text=title).grid(row=0,column=j,padx=7,pady=4)
        for i,mode in enumerate(COLORS,1):
            ttk.Label(grid,text=mode,width=11).grid(row=i,column=0,sticky='w')
            combo = ttk.Combobox(grid,values=['Off','1','2'],state='readonly',width=5)
            combo.grid(row=i,column=1,pady=2)
            self.controls.append(combo)
            flags = []
            for bit in range(7):
                flag = tk.BooleanVar(value=False)
                check = ttk.Checkbutton(grid,variable=flag)
                check.grid(row=i,column=bit+2)
                flags.append(flag)
                self.controls.append(check)
            self.rows[mode]=(combo,flags)
        self.load_grid()
        if send_all or not self.sticks:
            self.stick.state(['disabled'])
        bar = ttk.Frame(pane)
        bar.pack(fill='x')
        self.arm = ttk.Button(bar,text='Enable automatic output',command=self.toggle)
        self.arm.pack(side='left')
        reset = ttk.Button(bar,text='Clear all shifts',command=self.clear)
        reset.pack(side='left',padx=8)
        if demo:
            reset.state(['disabled'])
            self.arm.state(['disabled'])
        ttk.Label(pane,text='The Stick list shows only plugged controllers. Switching tabs clears held output.').pack(anchor='w',pady=4)
        ttk.Button(bar,text='Save mappings',command=self.save).pack(side='right')
        ttk.Label(pane,textvariable=self.note,wraplength=515,foreground='#175775').pack(anchor='w',pady=10)
        self.tick()

    def refresh_sticks(self, devices):
        saved = {mode: self.maps.get(mode, {}) for mode in COLORS}
        previous = {pid: name for pid, name in self.sticks}
        updated = sticks_for(saved, devices, previous)
        if updated == self.sticks:
            return
        self.store_grid()
        for pid, _ in updated:
            for mode in COLORS:
                self.maps[mode].setdefault(pid, (0, 0))
        self.sticks = updated
        self.stick['values'] = [name for _, name in self.sticks]
        if not self.sticks:
            self.editing = ''
            self.stick.set('')
            if not self.armed:
                self.stick.state(['disabled'])
            self.load_grid()
            return
        if not self.armed and not self.send_all.get():
            self.stick.state(['!disabled'])
            self.stick.state(['readonly'])
        for index, (pid, _) in enumerate(self.sticks):
            if pid == self.editing:
                self.stick.current(index)
                break
        else:
            self.editing = self.sticks[0][0]
            self.stick.current(0)
            self.load_grid()

    def selected_pid(self):
        if not self.sticks:
            return ''
        index = self.stick.current()
        if index < 0:
            return self.sticks[0][0]
        return self.sticks[index][0]

    def read_grid(self):
        visible = {}
        for mode, (combo, flags) in self.rows.items():
            visible[mode] = (combo.current(), sum(1<<bit for bit,var in enumerate(flags) if var.get()))
        return visible

    def store_grid(self):
        visible = self.read_grid()
        if self.send_all.get():
            self.shared = visible
            return
        if not self.editing:
            return
        for mode, item in visible.items():
            self.maps[mode].setdefault(self.editing, (0, 0))
            self.maps[mode][self.editing] = item

    def load_grid(self):
        if self.send_all.get() or not self.editing:
            source = self.shared if self.send_all.get() else {mode: (0, 0) for mode in COLORS}
        else:
            source = {mode: self.maps[mode].get(self.editing, (0, 0)) for mode in COLORS}
        for mode, (combo, flags) in self.rows.items():
            shift, mask = source[mode]
            combo.current(shift)
            for bit, flag in enumerate(flags):
                flag.set(bool(mask & (1<<bit)))

    def choose_stick(self, _event=None):
        self.store_grid()
        self.editing = self.selected_pid()
        self.load_grid()

    def toggle_all(self):
        visible = self.read_grid()
        if self.send_all.get():
            if self.editing:
                for mode, item in visible.items():
                    self.maps[mode][self.editing] = item
            self.shared = dict(visible)
            if not self.armed:
                self.stick.state(['disabled'])
        else:
            self.shared = dict(visible)
            if not self.armed:
                self.stick.state(['!disabled'])
        self.load_grid()

    def settings(self,mode):
        self.store_grid()
        if self.send_all.get():
            item = self.shared[mode]
            return {pid: item for pid, _ in self.sticks}
        return {pid: self.maps[mode].get(pid, (0, 0)) for pid, _ in self.sticks}

    def save(self):
        try:
            self.store_grid()
            payload = {
                'send_all': bool(self.send_all.get()),
                'shared': {mode: list(self.shared[mode]) for mode in COLORS},
                'modes': {mode: {pid: list(item) for pid, item in self.maps[mode].items()} for mode in COLORS},
            }
            write_json(CONFIG, payload)
            self.note.set('Mappings saved on this computer')
        except OSError as err:
            self.note.set(str(err))

    def enable(self,value):
        self.armed = value
        for control in self.controls:
            control.state(['disabled' if value else '!disabled'])
        if not value and (self.send_all.get() or not self.sticks):
            self.stick.state(['disabled'])
        self.arm.config(text='Disable and clear' if value else 'Enable automatic output')

    def changed(self,event):
        if self.page != self.tabs.select():
            self.page = self.tabs.select()
            self.release()

    def release(self):
        if self.armed:
            self.enable(False)
            self.note.set('Automatic output disabled')
        if self.auto_pending:
            self.clear()
        if self.manual and self.manual.pending:
            self.manual.clear()

    def toggle(self):
        if self.armed:
            self.clear()
        elif not self.manager or not self.manager.ready or not self.manager.target_ok() or self.manual.pending or self.auto_pending:
            self.note.set('Connect the VKB controllers and clear any outstanding output first.')
        elif not any(mapping_on(self.settings(mode)) for mode in COLORS):
            self.note.set('Choose at least one SHIFT or SubSHIFT in the grid first.')
        elif messagebox.askokcancel('Enable HID output',
                'This sends each mode mapping to the chosen sticks. It may override existing modifiers. Release buttons first. Continue?'):
            self.enable(True)
            self.note.set('Enabled • awaiting stable telemetry')

    def clear(self,disarm=True):
        if disarm:
            self.enable(False)
        try:
            self.link.clear()
            self.auto_pending = False
            if self.manual and self.manual.pending:
                self.manual.highlight(None)
                self.manual.pending = False
                self.manual.status.set('Clear sent.')
            self.note.set('Clear sent' + (' • automatic output enabled' if self.armed else ''))
        except OSError as err:
            self.enable(False)
            self.auto_pending = True
            self.note.set(f'Clear failed • {err}')

    def close(self):
        self.release()
        if (self.auto_pending or (self.manual and self.manual.pending)) and not messagebox.askyesno(
                'Clear failed','Modifiers may still be active. Exit anyway?'):
            return
        self.stop.set()
        self.link.close()
        if self.lighting:
            self.lighting.close()
        self.root.withdraw()
        if self.manager:
            self.manager.shutdown()
        self.root.destroy()

    def connect(self):
        if self.demo:
            self.sample = (self.sample+1)%len(SAMPLES)
            return
        token = self.secret.get().strip()
        if not token or not token.isascii() or not token.isprintable():
            self.note.set('Paste your local telemetry passphrase.')
            return
        self.secret.delete(0,'end')
        self.stop.set()
        self.stop = stop = threading.Event()
        with self.lock:
            self.gate = Gate()
            self.status = 'Connecting'
            self.samples.clear()
        def publish(status,seat):
            with self.lock:
                if not stop.is_set():
                    self.status = status
                    if status!='Live':
                        self.samples.clear()
                    self.gate.observe(seat,time.monotonic())
        def on_frame(frame):
            data = readings(frame)
            with self.lock:
                if not stop.is_set():
                    now = time.monotonic()
                    self.samples.update({k:(value,now) for k,value in data.items()})
        threading.Thread(target=listen,args=(token,publish,stop),kwargs={'on_frame':on_frame},daemon=True).start()

    def tick(self):
        with self.lock:
            now = time.monotonic()
            if self.demo:
                self.gate.observe(SAMPLES[self.sample],now)
                self.status = 'Demo'
            fresh = now-self.gate.last<=2
            raw = self.gate.seat if fresh else None
            stable = self.gate.stable(now)
            current = {k:value for k,(value,t) in self.samples.items() if now-t<=2 and value}
            status = 'Stale' if not fresh and self.status=='Live' else self.status
        mode = stable.match(RULES) if stable else None
        self.heading.config(text=mode or ('Checking seat…' if raw and not stable else 'No matching mode'),
                            fg=COLORS.get(mode,'#bbcadd'))
        self.detail.config(text='   •   '.join([status]+([raw.key,raw.name[:36]] if raw else [])))
        if self.manager:
            m = self.manager
            detected = ', '.join(name for _,name in m.devices or []) or ('Scanning…' if m.devices is None else 'None')
            if isinstance(m.devices, list):
                self.refresh_sticks(m.devices)
                self.manual.refresh_sticks(m.devices)
            scope = 'all sticks' if self.send_all.get() else self.stick.get()
            self.target.config(text=f'Star Citizen  •  {scope}\nDetected  •  {detected}')
            ready = m.ready and m.target_ok()
            lost = not ready
            if lost and (self.armed or self.manual.active):
                self.release()
                self.note.set('Connection changed • automatic output disabled')
            pending = (self.auto_pending and not self.armed) or (self.manual.pending and not self.manual.active)
            if pending and ready and now >= self.retry_clear:
                self.retry_clear = now+2
                self.release()
            for button in self.manual.buttons.values():
                button.state(['disabled' if self.auto_pending else '!disabled'])
            msg = 'Clear pending • check modifiers' if pending else m.message
            self.connection.config(text=msg,foreground='#036652' if ready and not pending else '#924300')
        if self.armed:
            states = self.settings(mode) if mode else {}
            if mapping_on(states):
                self.auto_pending = True
                try:
                    if self.link.send_states(states):
                        parts = []
                        for pid, name in self.sticks:
                            shift, mask = states.get(pid, (0, 0))
                            if shift or mask:
                                parts.append(f'{name} SHIFT {shift or "off"} Sub {mask:#04x}')
                        self.note.set('Sent ' + '  •  '.join(parts) + '  •  unconfirmed')
                except OSError as err:
                    self.enable(False)
                    self.note.set(f'Link error • {err}')
            elif self.auto_pending:
                self.clear(disarm=False)
        if self.lighting:
            self.lighting.tick(self.manager.devices,current,now)
        self.root.after(200,self.tick)

if __name__=='__main__':
    import ctypes
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    mutex = kernel.CreateMutexW(None,True,'Local\\SeatLinkVKB')
    duplicate = ctypes.get_last_error()==183
    root = tk.Tk()
    if not mutex or duplicate:
        root.withdraw()
        messagebox.showinfo('Star Seat Link','Star Seat Link is already running.' if duplicate else 'Could not lock Star Seat Link.')
        root.destroy()
    else:
        app = App(root,'--demo' in sys.argv)
        if '--leds' in sys.argv and app.lighting:
            app.tabs.select(2)
            if '--base' in sys.argv:
                from leds import LEFT
                app.lighting.choose(LEFT)
        root.mainloop()
