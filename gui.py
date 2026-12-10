"""Interactive local TechyPad device mock with optional development app pipe."""

import tkinter as tk
from pathlib import Path
import json
import queue
import sys
import threading

from simulator import DeviceSimulator, ProtocolError


BG = "#0B1018"
PANEL = "#121B27"
SHELL = "#1C2735"
KEY = "#253344"
KEY_HOVER = "#30445A"
KEY_DOWN = "#176C8A"
LINE = "#35495E"
TEXT = "#F1F6FA"
MUTED = "#9AAEC0"
CYAN = "#45D1E8"
GREEN = "#74D6A1"
RED = "#F28B82"


class SimulatorWindow:
    def __init__(self, root, pipe_mode=False):
        self.root = root
        self.device = DeviceSimulator()
        self.pressed = set()
        self.pipe_mode = pipe_mode
        self.commands = queue.Queue()
        root.title("TechyPad  ·  Device Simulator")
        root.configure(bg=BG)
        root.geometry("940x720")
        root.minsize(810, 640)

        header = tk.Frame(root, bg=BG, padx=24, pady=18)
        header.pack(fill="x")
        logo_path = Path(__file__).parent / "assets" / "techypad.png"
        try:
            logo = tk.PhotoImage(file=logo_path)
            scale = max(1, (max(logo.width(), logo.height()) + 43) // 44)
            self.logo = logo.subsample(scale)
            tk.Label(header, image=self.logo, bg=BG).pack(side="left")
        except tk.TclError:
            tk.Label(header, text="TP", font=("Segoe UI", 19, "bold"),
                     bg=CYAN, fg=BG, width=3).pack(side="left")
        tk.Label(header, text="TechyPad", font=("Segoe UI", 20, "bold"),
                 bg=BG, fg=TEXT).pack(side="left", padx=(14, 12))
        tk.Label(header, text="DEVICE SIMULATOR", font=("Segoe UI", 9, "bold"),
                 bg=BG, fg=CYAN).pack(side="left", pady=(8, 0))
        self.connection_badge = tk.Label(header, font=("Segoe UI", 10, "bold"),
                                         bg=BG, fg=GREEN)
        self.connection_badge.pack(side="right")

        body = tk.Frame(root, bg=BG, padx=24)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        shell = tk.Frame(body, bg=SHELL, padx=22, pady=20,
                         highlightbackground=LINE, highlightthickness=1)
        shell.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        shell.columnconfigure((0, 1, 2), weight=1, uniform="keys")
        shell.rowconfigure((1, 2, 3), weight=1, uniform="keys")

        screen = tk.Frame(shell, bg="#07111B", padx=18, pady=14,
                          highlightbackground="#315A6E", highlightthickness=1)
        screen.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 18))
        tk.Label(screen, text="PROFILE", font=("Segoe UI", 8, "bold"),
                 bg="#07111B", fg=CYAN).pack(anchor="w")
        self.profile_name = tk.Label(screen, text="No profile loaded",
                                     font=("Segoe UI", 17, "bold"), bg="#07111B", fg=TEXT)
        self.profile_name.pack(anchor="w", pady=(3, 2))
        self.screen_detail = tk.Label(screen, font=("Segoe UI", 9),
                                      bg="#07111B", fg=MUTED)
        self.screen_detail.pack(anchor="w")

        self.keys = []
        for index in range(9):
            tile = tk.Canvas(shell, width=145, height=105, bg=KEY, highlightbackground=LINE,
                             highlightthickness=1, cursor="hand2", takefocus=1)
            tile.grid(row=1 + index // 3, column=index % 3, sticky="nsew",
                      padx=5, pady=5)
            tile.bind("<ButtonPress-1>", lambda event, n=index + 1: self.press(n))
            tile.bind("<ButtonRelease-1>", lambda event, n=index + 1: self.release(n))
            tile.bind("<Enter>", lambda event, n=index + 1: self.paint_key(n, hover=True))
            tile.bind("<Leave>", lambda event, n=index + 1: self.paint_key(n))
            tile.bind("<Configure>", lambda event, n=index + 1: self.paint_key(n))
            self.keys.append(tile)

        side = tk.Frame(body, bg=PANEL, padx=20, pady=20,
                        highlightbackground=LINE, highlightthickness=1)
        side.grid(row=0, column=1, sticky="nsew")
        side.columnconfigure(0, weight=1)
        tk.Label(side, text="CONTROLS", font=("Segoe UI", 9, "bold"),
                 bg=PANEL, fg=CYAN).pack(anchor="w")
        self.connection_button = tk.Button(side, command=self.toggle_connection,
                                           font=("Segoe UI", 10, "bold"), relief="flat",
                                           bg=KEY, fg=TEXT, activebackground=KEY_HOVER,
                                           activeforeground=TEXT, pady=9, cursor="hand2")
        self.connection_button.pack(fill="x", pady=(12, 18))
        if pipe_mode:
            tk.Button(side, text="Arm one website test on key 1",
                      command=self.arm_website, relief="flat",
                      font=("Segoe UI", 10, "bold"), bg=KEY, fg=TEXT,
                      activebackground=KEY_HOVER, activeforeground=TEXT,
                      cursor="hand2", pady=9).pack(fill="x", pady=(0, 18))

        tk.Label(side, text="ENCODER", font=("Segoe UI", 9, "bold"),
                 bg=PANEL, fg=CYAN).pack(anchor="w")
        encoder = tk.Frame(side, bg=PANEL)
        encoder.pack(fill="x", pady=(10, 16))
        for label, action in (("↶", lambda: self.encoder(False)),
                              ("PRESS", self.encoder_press),
                              ("↷", lambda: self.encoder(True))):
            tk.Button(encoder, text=label, command=action, relief="flat",
                      font=("Segoe UI", 10, "bold"), bg=KEY, fg=TEXT,
                      activebackground=KEY_HOVER, activeforeground=TEXT,
                      cursor="hand2", pady=9).pack(side="left", expand=True, fill="x", padx=2)

        tk.Label(side, text="HOST REPORT · 65-BYTE HEX", font=("Segoe UI", 9, "bold"),
                 bg=PANEL, fg=CYAN).pack(anchor="w")
        self.report_entry = tk.Entry(side, bg="#08121D", fg=TEXT, insertbackground=TEXT,
                                     relief="flat", font=("Consolas", 9))
        self.report_entry.pack(fill="x", ipady=8, pady=(10, 6))
        tk.Button(side, text="Apply report", command=self.apply_report, relief="flat",
                  font=("Segoe UI", 10, "bold"), bg="#176C8A", fg=TEXT,
                  activebackground="#2085A7", activeforeground=TEXT,
                  cursor="hand2", pady=8).pack(fill="x")

        tk.Label(side, text="DEVICE EVENTS", font=("Segoe UI", 9, "bold"),
                 bg=PANEL, fg=CYAN).pack(anchor="w", pady=(22, 8))
        self.event_log = tk.Text(side, width=30, height=7, state="disabled", wrap="word",
                                 bg="#08121D", fg=MUTED, relief="flat",
                                 font=("Consolas", 9), padx=10, pady=8)
        self.event_log.pack(fill="both", expand=True)
        tk.Label(side, text="App test connection · no USB" if pipe_mode else
                 "Local model only · no USB or app connection",
                 font=("Segoe UI", 9), bg=PANEL, fg=MUTED).pack(anchor="w", pady=(15, 0))

        footer = tk.Label(root, text="Click a key or press 1–9  •  ←/→ turn encoder  •  Enter presses encoder",
                          bg=BG, fg=MUTED, font=("Segoe UI", 9), pady=15)
        footer.pack()
        for number in range(1, 10):
            root.bind(str(number), lambda event, n=number: self.shortcut(event, self.press, n))
            root.bind(f"<KeyRelease-{number}>", lambda event, n=number: self.shortcut(event, self.release, n))
        root.bind("<Left>", lambda event: self.shortcut(event, self.encoder, False))
        root.bind("<Right>", lambda event: self.shortcut(event, self.encoder, True))
        root.bind("<Return>", lambda event: self.shortcut(event, self.encoder_press))
        self.refresh()
        self.log("Simulator ready")
        if pipe_mode:
            threading.Thread(target=self.read_commands, daemon=True).start()
            root.after(20, self.poll_commands)
            self.send({"type": "ready"})
            if "--smoke" in sys.argv[1:]:
                root.after(3000, self.smoke_test)
            if "--smoke-website" in sys.argv[1:]:
                root.after(3000, self.smoke_website)

    def send(self, message):
        if self.pipe_mode:
            print(json.dumps(message, separators=(",", ":")), flush=True)

    def arm_website(self):
        if self.device.connected:
            self.send({"type": "arm_website"})
            self.log("Key 1 armed once for https://techypad.in")

    def smoke_test(self):
        if not self.device.connected:
            self.log("Smoke test skipped: device disconnected")
            return
        for number in range(1, 10):
            self.press(number)
            self.release(number)
        self.encoder(True)
        self.encoder(False)
        self.encoder_press()

    def smoke_website(self):
        if self.device.connected:
            self.arm_website()
            self.root.after(100, lambda: (self.press(1), self.release(1)))

    def read_commands(self):
        for line in sys.stdin:
            self.commands.put(line)
        self.commands.put(None)

    def poll_commands(self):
        while not self.commands.empty():
            line = self.commands.get_nowait()
            if line is None:
                self.device.disconnect()
                self.log("App closed")
                self.refresh()
                return
            try:
                message = json.loads(line)
                if message.get("type") != "write" or not isinstance(message.get("hex"), str):
                    raise ProtocolError("unsupported app message")
                self.device.process_output(bytes.fromhex(message["hex"]))
                self.flush_reports()
                self.refresh()
            except (ValueError, TypeError, ProtocolError) as error:
                self.send({"type": "error", "message": str(error)[:160]})
                self.log(f"App report rejected: {error}")
        self.root.after(20, self.poll_commands)

    def flush_reports(self):
        if self.pipe_mode:
            while (report := self.device.read_ready()) is not None:
                self.send({"type": "report", "hex": report.hex()})

    def paint_key(self, number, hover=False):
        tile = self.keys[number - 1]
        tile.configure(bg=KEY_DOWN if number in self.pressed else KEY_HOVER if hover else KEY)
        tile.delete("all")
        width = max(tile.winfo_width(), 80)
        height = max(tile.winfo_height(), 80)
        label = self.device.labels[number - 1].strip() or f"KEY {number:02d}"
        label = label[:18] + "…" if len(label) > 19 else label
        tile.create_text(15, 14, anchor="nw", text=f"{number:02d}",
                         font=("Segoe UI", 9, "bold"), fill=CYAN)
        tile.create_text(width // 2, height // 2 + 5, text=label,
                         font=("Segoe UI", 12, "bold"), fill=TEXT,
                         width=width - 24, justify="center")
        tile.create_line(15, height - 13, width - 15, height - 13,
                         fill=CYAN if number in self.pressed else LINE, width=2)

    def shortcut(self, event, action, *args):
        if event.widget is not self.report_entry:
            action(*args)

    def refresh(self):
        online = self.device.connected
        self.connection_badge.configure(text="●  CONNECTED" if online else "●  DISCONNECTED",
                                         fg=GREEN if online else RED)
        self.connection_button.configure(text="Disconnect device" if online else "Reconnect device")
        self.profile_name.configure(text=self.device.profile_label or "No profile loaded")
        self.screen_detail.configure(text=f"Battery {self.device.battery}%  ·  "
                                           f"{'Playing' if self.device.playing else 'Paused'}  ·  "
                                           f"{'Muted' if self.device.muted else 'Audio on'}")
        for number in range(1, 10):
            self.paint_key(number)

    def log(self, message):
        self.event_log.configure(state="normal")
        self.event_log.insert("end", message + "\n")
        self.event_log.see("end")
        self.event_log.configure(state="disabled")

    def press(self, number):
        if number in self.pressed:
            return
        try:
            self.device.press_button(number)
        except ProtocolError as error:
            self.log(str(error))
            return
        self.pressed.add(number)
        self.paint_key(number)
        self.log(f"Key {number} pressed · input report queued")
        self.flush_reports()

    def release(self, number):
        if number not in self.pressed:
            return
        self.pressed.remove(number)
        if self.device.connected:
            self.device.press_button(number, False)
            self.log(f"Key {number} released · input report queued")
            self.flush_reports()
        self.paint_key(number)

    def encoder(self, clockwise):
        try:
            self.device.turn_encoder(clockwise)
            self.log(f"Encoder {'clockwise' if clockwise else 'counterclockwise'} · input report queued")
            self.flush_reports()
        except ProtocolError as error:
            self.log(str(error))

    def encoder_press(self):
        try:
            self.device.press_encoder()
            self.log("Encoder pressed · input report queued")
            self.flush_reports()
        except ProtocolError as error:
            self.log(str(error))

    def toggle_connection(self):
        if self.device.connected:
            self.device.disconnect()
            self.pressed.clear()
            self.log("Device disconnected; pending reports cleared")
        else:
            self.device.reconnect()
            self.log("Device reconnected")
        self.send({"type": "state", "connected": self.device.connected})
        self.refresh()

    def apply_report(self):
        try:
            report = bytes.fromhex(self.report_entry.get().strip())
            self.device.process_output(report)
            self.log(f"Host report 0x{report[1]:02X} applied")
            self.flush_reports()
            self.report_entry.delete(0, "end")
            self.refresh()
        except (ValueError, ProtocolError, IndexError) as error:
            self.log(f"Report rejected: {error}")


def main():
    root = tk.Tk()
    SimulatorWindow(root, pipe_mode="--pipe" in sys.argv[1:])
    root.mainloop()


if __name__ == "__main__":
    main()
