"""Scan connected VKB joysticks. Never launches VKB-Link or writes profiles."""
import threading
import time

from hidlink import labels, enumerate_controllers


class Manager:
    def __init__(self):
        self.ready = False
        self.message = "Scanning VKB controllers…"
        self.target = "All connected VKB controllers"
        self.pid = ""
        self.devices = None
        self.stop = threading.Event()
        self.retry = threading.Event()
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.process = None

    def sync(self):
        found = enumerate_controllers()
        self.devices = labels(found)
        if not found:
            self.ready = False
            self.pid = ""
            self.message = "No VKB joystick connected"
            return
        self.ready = True
        self.pid = self.devices[0][0] if len(self.devices) == 1 else ""
        names = ", ".join(name for _, name in self.devices)
        self.message = f"{len(found)} controller{'s' if len(found) != 1 else ''} ready • {names}"

    def run(self):
        while not self.stop.is_set():
            try:
                if self.retry.is_set():
                    self.retry.clear()
                self.sync()
            except (OSError, ValueError) as err:
                self.ready = False
                self.message = str(err)
            self.stop.wait(0.8)

    def target_ok(self):
        return bool(self.devices)

    def shutdown(self):
        self.stop.set()
        if self.worker.is_alive():
            self.worker.join(1)
