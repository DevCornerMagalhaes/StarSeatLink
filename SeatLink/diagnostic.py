"""Standalone manual HID modifier test. No telemetry or profile writes."""
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
from hidlink import Link, report, plugged_sticks


class Panel:
    def __init__(self, root, link):
        self.root, self.link = root, link
        self.pending = False
        self.active = None
        self.buttons = {}
        self.sticks = []
        self.editing = ""
        if isinstance(root, tk.Tk):
            root.title("Star Seat Link  |  Native modifiers")
            root.protocol("WM_DELETE_WINDOW", self.close)
        frame = ttk.Frame(root, padding=12)
        frame.pack(fill="both", expand=True)
        self.live = tk.BooleanVar(root, value=True)
        self.send_all = tk.BooleanVar(root, value=False)
        self.status = tk.StringVar(root, "Ready. No modifier sent.")
        self.hex = tk.StringVar(root, "Choose a modifier to see its packet.")
        def line(widget):
            widget.pack(fill="x", pady=3)
        line(ttk.Label(frame, text="Manual modifier latch", font=("Segoe UI",16,"bold")))
        line(ttk.Label(frame, text="Direct HID  /  report 0x58  /  pick a plugged controller or send to all"))
        pick = ttk.Frame(frame)
        line(pick)
        ttk.Label(pick, text="Stick").pack(side="left")
        self.stick = ttk.Combobox(pick, values=[], state="readonly", width=34)
        self.stick.pack(side="left", padx=8)
        self.stick.bind("<<ComboboxSelected>>", self.choose_stick)
        self.all_box = ttk.Checkbutton(pick, text="Send to all sticks", variable=self.send_all, command=self.toggle_all)
        self.all_box.pack(side="left", padx=8)
        line(ttk.Button(frame, text="Check controllers without sending data", command=self.probe))
        line(ttk.Label(frame, text="Click to hold indefinitely. Click again to clear.\nA different selection replaces all modifier bits. Release buttons first."))
        line(ttk.Label(frame, text="Raw numbers. On this EVO R, sS4 triggered native sS3."))
        self.arm = ttk.Checkbutton(frame, text="Live output", variable=self.live, command=self.toggle_output)
        self.held = tk.StringVar(root, "No selection")
        line(self.arm)
        line(ttk.Label(frame, textvariable=self.held, font=("Segoe UI",12,"bold"), foreground="#075d88"))
        for prefix, count in (("SHIFT",2),("SubSHIFT",7)):
            row = ttk.Frame(frame)
            line(row)
            for i in range(count):
                args = (i+1,0) if count==2 else (0,1<<i)
                button = ttk.Button(row, text=f"{prefix} {i+1}", command=lambda a=args:self.choose(*a))
                self.buttons[args] = button
                button.grid(row=i//4,column=i%4,sticky="ew",padx=2,pady=3)
            for col in range(min(count,4)):
                row.columnconfigure(col,weight=1)
        line(ttk.Button(frame, text="Clear all modifiers   (Esc)", command=self.clear))
        line(ttk.Label(frame, textvariable=self.hex, font=("Consolas",12)))
        line(ttk.Label(frame, textvariable=self.status, wraplength=520))
        line(ttk.Label(frame, text="Recent HID sends (local time)"))
        self.history = tk.Listbox(frame, height=3, font=("Consolas",10), width=51)
        line(self.history)
        line(ttk.Label(frame, text="HID delivery does not confirm a hardware change."))
        if isinstance(root, tk.Tk):
            root.bind("<Escape>", lambda e:self.clear() if self.pending else None)
            self.root.after(800, self.poll)
        self.refresh_sticks()

    def poll(self):
        if not self.pending:
            self.refresh_sticks()
        try:
            self.root.after(800, self.poll)
        except tk.TclError:
            pass

    def refresh_sticks(self, devices=None):
        previous = {pid: name for pid, name in self.sticks}
        updated = plugged_sticks(devices, previous)
        if updated == self.sticks:
            return
        if self.pending:
            self.clear()
        self.sticks = updated
        self.stick["values"] = [name for _, name in self.sticks]
        if not self.sticks:
            self.editing = ""
            self.stick.set("")
            self.stick.state(["disabled"])
            return
        if not self.send_all.get():
            self.stick.state(["!disabled"])
            self.stick.state(["readonly"])
        for index, (pid, _) in enumerate(self.sticks):
            if pid == self.editing:
                self.stick.current(index)
                break
        else:
            self.editing = self.sticks[0][0]
            self.stick.current(0)

    def selected_pid(self):
        if not self.sticks:
            return ""
        index = self.stick.current()
        if index < 0:
            return self.sticks[0][0]
        return self.sticks[index][0]

    def targets(self, shift, subs):
        chosen = self.selected_pid()
        states = {}
        for pid, _ in self.sticks:
            if self.send_all.get() or pid == chosen:
                states[pid] = (shift, subs)
            else:
                states[pid] = (0, 0)
        return states

    def choose_stick(self, _event=None):
        if self.pending:
            self.clear()
        self.editing = self.selected_pid()

    def toggle_all(self):
        if self.pending:
            self.clear()
        if self.send_all.get():
            self.stick.state(["disabled"])
        elif self.sticks:
            self.stick.state(["!disabled"])
            self.stick.state(["readonly"])

    def record(self, shift, subs):
        label = f"SHIFT {shift}" if shift else (f"sS{subs.bit_length()}" if subs else "Clear")
        stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        scope = "all" if self.send_all.get() else (self.stick.get() or "none")
        self.history.insert("end", f"{stamp}  {label:7}  {scope}  {report(shift,subs)[:8].hex(' ').upper()}")
        if self.history.size() > 50:
            self.history.delete(0)
        self.history.see("end")

    def probe(self):
        if self.pending:
            return
        try:
            self.refresh_sticks()
            found = self.sticks
            if not found:
                self.status.set("No VKB joystick connected.")
                return
            names = ", ".join(f"{name} ({pid})" for pid, name in found)
            self.status.set(f"{len(found)} controller(s): {names}. No data sent.")
        except OSError as e:
            self.status.set(str(e))

    def toggle_output(self):
        if self.pending:
            self.clear()
        else:
            self.status.set("Ready. No modifier sent." if self.live.get() else "Preview only. No packets sent.")

    def highlight(self, active):
        self.active = active
        for key, button in self.buttons.items():
            button.state(["pressed" if key == active else "!pressed"])
        if active:
            self.held.set("Latched request  -  " + self.buttons[active].cget("text"))
        else:
            self.held.set("No selection")

    def choose(self, shift, subs):
        if self.pending and self.active is None:
            self.status.set("State unknown. Retry Clear before selecting a modifier.")
            return
        if self.active == (shift,subs):
            self.clear()
            return
        self.hex.set(report(shift,subs)[:8].hex(" ").upper())
        if not self.live.get():
            self.status.set("Preview only. No packets sent.")
            return
        self.refresh_sticks()
        if not self.sticks:
            self.status.set("Wait for a connected VKB controller.")
            return
        if hasattr(self.link,"manager") and not (self.link.manager.ready and self.link.manager.target_ok()):
            self.status.set("Wait for a connected VKB controller.")
            return
        self.pending = True
        try:
            if self.link.send_states(self.targets(shift, subs)):
                self.record(shift,subs)
            self.highlight((shift,subs))
            scope = "all sticks" if self.send_all.get() else self.stick.get()
            self.status.set(f"Holding on {scope} until you switch, clear, disable live output or close.")
        except OSError as e:
            self.clear()
            self.status.set(f"Send failed: {e}. {self.status.get()}")

    def clear(self):
        self.hex.set(report(0,0)[:8].hex(" ").upper())
        if not self.pending and not self.live.get():
            self.status.set("Preview only. No packets sent.")
            return
        self.highlight(None)
        try:
            self.link.clear()
        except OSError as e:
            self.pending = True
            self.held.set("State unknown - retry Clear")
            self.status.set(f"Clear failed. {e}")
            return
        self.pending = False
        self.record(0,0)
        self.status.set("Clear sent." if self.live.get() else "Clear sent. Preview only.")

    def close(self):
        if self.pending:
            self.clear()
            if self.pending and not messagebox.askyesno("Clear failed","Modifiers may still be active. Exit anyway?"):
                return
        self.link.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    Panel(root, Link())
    root.mainloop()
