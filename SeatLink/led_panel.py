import json
from storage import write_json
import diagram
from pathlib import Path
import time
import tkinter as tk
from tkinter import ttk,messagebox
from leds import (NAMES,LAMPS,SIGNALS,PATTERNS,OFF,Writer,colors,lamps,
                  preset,resolve,validate,LEFT,RIGHT,split_legacy,output,phase_color)
from hidlink import plugged_sticks

FILE = Path(__file__).with_name('lighting.json')
NONE = 'Unassigned'

class Lighting:
    def __init__(self,parent):
        self.rules = {pid:{} for pid in NAMES}
        self.kept = {}
        self.note = tk.StringVar(value='Preview only • Choose a light to edit its Star Seat Link rules.')
        self.linked = {pid:True for pid in NAMES}
        self.pairs = {pid:{} for pid in NAMES}
        self.join = tk.BooleanVar()
        self.invalid = False
        if FILE.exists():
            try:
                stored = json.loads(FILE.read_text('utf8'))
                self.kept = {pid: entries for pid, entries in stored.items() if pid not in NAMES}
                for pid,entries in stored.items():
                    if pid not in NAMES:
                        continue
                    saved = entries.pop('_base',None)
                    entries.pop('_map',None)
                    self.linked[pid] = saved['linked'] if saved else not any(k in entries for k in ('0','-1','-2'))
                    if saved:
                        pair = {int(k):v for k,v in saved['rules'].items()}
                        if pair:
                            if set(pair)!={LEFT,RIGHT} or pair[LEFT][0]!=pair[RIGHT][0]:
                                raise ValueError('Invalid base pair')
                            for i,rule in pair.items():
                                validate(pid,i,rule)
                        self.pairs[pid] = pair
                    for key,rule in split_legacy(entries).items():
                        validate(pid,int(key),rule)
                        self.rules[pid][int(key)] = rule
            except (OSError,ValueError,TypeError,AttributeError,KeyError):
                self.rules = {pid:{} for pid in NAMES}
                self.pairs = {pid:{} for pid in NAMES}
                self.invalid = True
                self.note.set('Invalid lighting.json. Fix or rename this file before saving.')
        self.writer = Writer()
        self.enabled = set()
        self.last = {pid:{} for pid in NAMES}
        self.devices = []
        self.listed = []
        self.current = {}
        self.pid,self.i = '0205',17
        self.previous = None
        self.test = None
        self.pulse = None
        self.live = tk.BooleanVar()
        left = ttk.Frame(parent,padding=10)
        left.pack(side='left',fill='y')
        right = ttk.Frame(parent,padding=10)
        right.pack(side='left',fill='both',expand=True)
        self.device = ttk.Combobox(left,state='readonly',width=34)
        self.device.pack(fill='x',pady=(0,8))
        self.device.bind('<<ComboboxSelected>>',lambda _: self.select_device())
        self.canvas = tk.Canvas(left,width=diagram.W,height=diagram.H,bg=diagram.INK,highlightthickness=0)
        self.canvas.pack()
        self.diagram = diagram.Diagram(self.canvas,self.choose)
        self.switch = ttk.Checkbutton(left,text='Live LEDs on this controller',variable=self.live,command=self.toggle)
        self.switch.pack(anchor='w',pady=8)
        ttk.Button(left,text='Stop all LED output',command=self.stop).pack(fill='x')
        tools = ttk.Frame(left)
        tools.pack(fill='x',pady=6)
        self.color = ttk.Combobox(tools,width=9,state='readonly')
        self.color.pack(side='left',padx=(0,6))
        ttk.Button(tools,text='Test physical LED for 3s',command=self.identify).pack(side='left',fill='x',expand=True)
        ttk.Button(tools,text='Test both base lights for 3s',command=lambda:self.identify(True)).pack(side='right',padx=(6,0),fill='x',expand=True)
        self.summary = ttk.Label(left,wraplength=455)
        self.summary.pack(anchor='w',pady=6)
        self.title = ttk.Label(right,font=('Segoe UI',15,'bold'))
        self.title.pack(anchor='w')
        self.pick = ttk.Combobox(right,width=35,state='readonly')
        self.pick.pack(fill='x',pady=6)
        self.pick.bind('<<ComboboxSelected>>',lambda _: self.choose(lamps(self.pid)[self.pick.current()]))
        self.linkbox = ttk.Checkbutton(right,text='Link base lights to one source',variable=self.join,command=self.load_base)
        self.caption = ttk.Label(right,text='Telemetry source')
        self.caption.pack(anchor='w')
        self.source = ttk.Combobox(right,state='readonly',values=[NONE,*SIGNALS])
        self.source.pack(fill='x',pady=4)
        self.source.bind('<<ComboboxSelected>>',lambda _: self.edit())
        self.readout = ttk.Label(right,foreground='#126084',wraplength=310)
        self.readout.pack(anchor='w',pady=4)
        self.grid = ttk.Frame(right)
        self.grid.pack(fill='x')
        self.actions = ttk.Frame(right)
        self.actions.pack(fill='x',pady=8)
        self.save_button = ttk.Button(self.actions,text='Save LED',command=self.save)
        self.save_button.pack(side='left')
        self.group = ttk.Button(self.actions,text='Save to all 3 gear lights',command=lambda:self.save(True))
        self.group.pack(side='right')
        ttk.Label(right,textvariable=self.note,wraplength=300,foreground='#125876').pack(anchor='w',pady=6)
        ttk.Label(right,text='Star Seat Link rules only. Native VKBDevCfg events cannot be read here. Click a state to preview it. Live output follows saved rules only.',wraplength=305).pack(anchor='w')
        self.refresh_devices()
        self.select_device()

    def refresh_devices(self,devices=None):
        previous = {pid: name for pid, name in self.listed}
        listed = [(pid, name) for pid, name in plugged_sticks(devices, previous) if pid in NAMES]
        labels = [name for _,name in listed]
        if listed==self.listed and (self.device.get() or not listed):
            return
        self.listed = listed
        self.device.config(values=labels)
        if not listed:
            self.device.set('')
            self.device.state(['disabled'])
            return
        self.device.state(['!disabled'])
        self.device.state(['readonly'])
        pids = [pid for pid,_ in listed]
        if self.pid not in pids:
            self.pid = pids[0]
            self.device.current(0)
            self.select_device()
        else:
            self.device.current(pids.index(self.pid))

    def select_device(self):
        index = self.device.current()
        if 0<=index<len(self.listed):
            self.pid = self.listed[index][0]
        self.live.set(self.pid in self.enabled)
        self.pick.config(values=[LAMPS[i] if i<0 else f'#{i}   {LAMPS[i]}' for i in lamps(self.pid)])
        self.choose(17 if self.pid=='0205' else 10)

    def choose(self,i):
        keep_pair = self.i<0 and i<0 and self.join.get()
        self.i = i
        self.color.config(values=colors(i)[1:])
        self.color.current(0)
        self.pick.current(lamps(self.pid).index(i))
        if keep_pair:
            self.previous = None
            return
        self.title.config(text=LAMPS[i] if i<0 else f'{LAMPS[i]}   /   #{i}')
        self.group.state(['!disabled' if i>=17 else 'disabled'])
        self.linkbox.pack_forget()
        if i in (LEFT,RIGHT):
            self.linkbox.pack(before=self.caption,anchor='w',pady=3)
            self.join.set(self.linked[self.pid])
        else:
            self.join.set(False)
        self.load_base()

    def active_rules(self,pid):
        if not self.linked[pid]:
            return self.rules[pid]
        return {**{i:r for i,r in self.rules[pid].items() if i>=0},**self.pairs[pid]}

    def load_base(self):
        paired = self.join.get()
        if self.i<0:
            self.title.config(text='Base lights' if paired else LAMPS[self.i])
            self.note.set('Check either, both or neither for each state. Save to activate this mode.' if paired else
                          'Edit one light at a time. Each can use its own source. Save to activate this mode.')
        self.save_button.config(text='Save base pair' if paired else 'Save LED')
        rule = (self.pairs if paired else self.rules)[self.pid].get(self.i)
        self.source.set(rule[0] if rule else NONE)
        self.edit(rule)

    def edit(self,rule=None):
        self.test = None
        self.previous = None
        for child in self.grid.winfo_children():
            child.destroy()
        self.rows = []
        signal = self.source.get()
        if signal==NONE:
            ttk.Label(self.grid,text='No Star Seat Link assignment.\nSelect a source above to add one.').grid(pady=12)
            return
        if self.join.get():
            pair = self.pairs[self.pid] if rule else {}
            for col,title in enumerate(('Preview','Red','Blue','Pattern')):
                ttk.Label(self.grid,text=title).grid(row=0,column=col,padx=4,pady=4)
            for j,state in enumerate(SIGNALS[signal]):
                ttk.Button(self.grid,text=state,width=15,command=lambda index=j:self.preview(index)).grid(row=j+1,column=0,pady=2)
                flags = []
                for col,i in enumerate((LEFT,RIGHT),1):
                    flag = tk.BooleanVar(value=bool(pair and pair[i][1][j][0]!='Off'))
                    ttk.Checkbutton(self.grid,variable=flag,command=lambda index=j:self.preview(index)).grid(row=j+1,column=col)
                    flags.append(flag)
                pattern = ttk.Combobox(self.grid,values=PATTERNS,width=10,state='readonly')
                pattern.set(pair[LEFT][1][j][1] if pair else 'Steady')
                pattern.grid(row=j+1,column=3)
                pattern.bind('<<ComboboxSelected>>',lambda _,index=j:self.preview(index))
                self.rows.append((*flags,pattern))
            return
        _,rows = rule or preset(self.i,signal)
        for col,title in enumerate(('Preview','Color','Pattern')):
            ttk.Label(self.grid,text=title).grid(row=0,column=col,pady=4)
        for j,(state,(color,pattern)) in enumerate(zip(SIGNALS[signal],rows)):
            ttk.Button(self.grid,text=state,width=15,command=lambda index=j:self.preview(index)).grid(row=j+1,column=0,pady=2)
            row = []
            for col,options,value in [(1,colors(self.i),color),(2,PATTERNS,pattern)]:
                box = ttk.Combobox(self.grid,values=options,width=8 if col==1 else 10,state='readonly')
                box.set(value)
                box.grid(row=j+1,column=col,padx=2)
                box.bind('<<ComboboxSelected>>',lambda _,index=j:self.preview(index))
                row.append(box)
            self.rows.append(row)

    def preview(self,index):
        row = self.rows[index]
        values = self.pair_values(row) if self.join.get() else {self.i:tuple(box.get() for box in row)}
        self.test = (time.monotonic()+3,values)
        self.note.set('Diagram preview for 3 seconds • Save LED to keep edits.')

    @staticmethod
    def pair_values(row):
        red,blue,pattern = row
        return {LEFT:('Red' if red.get() else 'Off',pattern.get()),
                RIGHT:('Blue' if blue.get() else 'Off',pattern.get())}

    def save(self,group=False):
        if self.invalid:
            self.note.set('Repair lighting.json before saving.')
            return
        if self.pid in self.enabled:
            self.note.set('Stop live output for this controller before editing its rules.')
            return
        entries = self.rules[self.pid].copy()
        pair = self.pairs[self.pid].copy()
        linked = self.join.get() if self.i<0 else self.linked[self.pid]
        if self.join.get():
            pair = {}
            if self.rows:
                for i in (LEFT,RIGHT):
                    pair[i] = [self.source.get(),[list(self.pair_values(row)[i]) for row in self.rows]]
                    validate(self.pid,i,pair[i])
        for i in (() if self.join.get() else (17,18,19) if group else (self.i,)):
            if self.rows:
                entries[i] = [self.source.get(),[[box.get() for box in row] for row in self.rows]]
                validate(self.pid,i,entries[i])
            else:
                entries.pop(i,None)
        try:
            stored = {**self.kept, **{pid:{**rules,'_base':{'linked':self.linked[pid],'rules':self.pairs[pid]}}
                      for pid,rules in self.rules.items()}}
            stored[self.pid] = {**entries,'_base':{'linked':linked,'rules':pair}}
            write_json(FILE, stored)
            self.rules[self.pid] = entries
            self.pairs[self.pid] = pair
            self.linked[self.pid] = linked
            self.note.set('Saved locally • '+NAMES[self.pid])
            self.previous = None
        except OSError as err:
            self.note.set(str(err))

    def identify(self,both=False):
        if self.pulse or self.pid in self.enabled or self.devices.count(self.pid)!=1:
            self.note.set('Connect one matching stick and stop its live LEDs before testing.')
            return
        pid,i,color = self.pid,self.i,self.color.get()
        if both:
            i,color = 0,'Both'
        name = 'Both base lights' if both else LAMPS[i]
        if messagebox.askokcancel('Test '+NAMES[pid]+' • '+name,
                f'Send {color} for 3 seconds, then Off? The native LED rule may stay overridden until the controller is power cycled.'):
            self.pulse_color = color
            self.pulse = (pid,i,time.monotonic()+3)
            self.writer.queue.put((pid,output({i:(color,'Steady')},time.monotonic())))
            self.note.set('Physical test requested • '+name+' / '+color)

    def end_test(self):
        if self.pulse:
            pid,i,_ = self.pulse
            self.pulse = None
            self.writer.queue.put((pid,output({i:OFF},time.monotonic())))
            self.note.set('Test ended • Off requested. Power cycle to restore native rules if needed.')

    def toggle(self):
        if self.live.get():
            if self.pulse or not self.active_rules(self.pid) or self.devices.count(self.pid)!=1:
                self.note.set('Connect one matching controller and save a rule first.')
                self.live.set(False)
                return
            if messagebox.askokcancel('Enable live LEDs • '+NAMES[self.pid],
                'Send temporary USB LED overrides for saved rules on this controller? Native LED behavior may require a power cycle to return. Stop sends Off to used lights.'):
                self.enabled.add(self.pid)
                self.note.set('Following saved rules. USB output is not visually confirmed.')
            else:
                self.live.set(False)
        else:
            self.disable(self.pid)

    def disable(self,pid):
        self.enabled.discard(pid)
        if self.last[pid]:
            self.writer.queue.put((pid,dict.fromkeys(self.last[pid],OFF)))
            self.last[pid].clear()
        if self.pid==pid:
            self.live.set(False)
        self.note.set('Output stopped. Power cycle if needed to restore native behavior.')

    def stop(self):
        self.end_test()
        for pid in list(self.enabled):
            self.disable(pid)

    def close(self):
        self.stop()
        self.writer.close()

    def tick(self,devices,current,now):
        if self.pulse and now>=self.pulse[2]:
            self.end_test()
        self.current = current
        ids = [pid for pid,_ in devices or []]
        self.devices = ids
        self.refresh_devices(devices)
        while not self.writer.errors.empty():
            pid,msg = self.writer.errors.get()
            self.enabled.discard(pid)
            self.last[pid].clear()
            if self.pid==pid:
                self.live.set(False)
            self.note.set(NAMES[pid]+' USB error • '+msg)
        for pid in list(self.enabled):
            if ids.count(pid)!=1:
                self.disable(pid)
                continue
            active = {i:resolve(rule,current) for i,rule in self.active_rules(pid).items()
                      if rule[0] in current or max(0,i) in self.last[pid]}
            changes = {i:v for i,v in output(active,now).items() if self.last[pid].get(i)!=v}
            if changes:
                self.writer.queue.put((pid,changes))
                self.last[pid].update(changes)
        signal = self.source.get()
        self.readout.config(text='Latest reading  •  '+(current.get(signal) or 'Unavailable'))
        self.summary.config(text='Live  •  '+(', '.join(NAMES[pid] for pid in sorted(self.enabled)) or 'None'))
        if self.test and now>=self.test[0]:
            self.test = None
        values = {i:resolve(rule,current) for i,rule in self.active_rules(self.pid).items()}
        if self.test:
            values.update(self.test[1])
        phase = {i:phase_color(value,now) for i,value in values.items()}
        if self.pulse and self.pulse[0]==self.pid:
            if self.pulse[1]==0:
                phase.update({LEFT:'Red',RIGHT:'Blue'})
            else:
                phase[self.pulse[1]] = self.pulse_color
        key = (self.pid,self.i,phase)
        if key!=self.previous:
            self.diagram.update(self.pid,self.i,phase,tuple(self.active_rules(self.pid)))
            self.previous = key
