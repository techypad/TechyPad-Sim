"""Small, deterministic model of TechyPad's USB HID report payloads."""

from collections import deque


class ProtocolError(ValueError):
    pass


def make_output(command, slot=0, chunk=0, payload=b""):
    if len(payload) > 59:
        raise ProtocolError("payload exceeds 59 bytes")
    return bytes((0, command, slot, chunk)) + len(payload).to_bytes(2, "little") + payload.ljust(59, b"\0")


class DeviceSimulator:
    def __init__(self, response_delay_ms=0):
        self.response_delay_ms = response_delay_ms
        self.now_ms = 0
        self.connected = True
        self.filesystem_mounted = True
        self.profile_id = ""
        self.profile_label = ""
        self.labels = [""] * 9
        self.icons = [None] * 9
        self._incoming = [None] * 9
        self._received = [0] * 9
        self._pending = deque()
        self.drop_next_response = False
        self.events = []
        self.battery = 100
        self.playing = False
        self.muted = False
        self.brightness = 0

    def _queue(self, data):
        if self.drop_next_response:
            self.drop_next_response = False
        else:
            self._pending.append((self.now_ms + self.response_delay_ms, data.ljust(64, b"\0")))

    def read_ready(self):
        if not self.connected or not self._pending or self._pending[0][0] > self.now_ms:
            return None
        return self._pending.popleft()[1]

    def advance(self, milliseconds):
        if milliseconds < 0:
            raise ValueError("time cannot go backwards")
        self.now_ms += milliseconds

    def disconnect(self):
        self.connected = False
        self._pending.clear()
        self._incoming = [None] * 9

    def reconnect(self):
        self.connected = True

    def press_button(self, number, pressed=True, toggle=0):
        if not 1 <= number <= 9:
            raise ValueError("button must be 1 through 9")
        self._emit(bytes((0x01, number, 0 if pressed else 1, toggle)))

    def turn_encoder(self, clockwise=True):
        self._emit(bytes((0x02, 1 if clockwise else 2)))

    def press_encoder(self):
        self._emit(b"\x03")

    def _emit(self, data):
        if not self.connected:
            raise ProtocolError("device disconnected")
        self._queue(data)

    def process_output(self, report):
        if not self.connected:
            raise ProtocolError("device disconnected")
        if len(report) != 65 or report[0] != 0:
            raise ProtocolError("expected 65-byte host report with zero report ID")
        command, slot, chunk = report[1:4]
        length = int.from_bytes(report[4:6], "little")
        if length > 59:
            raise ProtocolError("declared payload exceeds 59 bytes")
        payload = report[6:6 + length]
        if command in (0x10, 0x11, 0x12, 0x14, 0x15):
            raise ProtocolError("certificate, firmware update and factory reset are unsupported")
        if command == 0x0E:
            encoded = self.profile_label.encode("utf-8")[:32]
            self._queue(bytes((0x0E, int(self.filesystem_mounted))) + encoded)
        elif command == 0x13:
            self.profile_id = payload[:36].decode("utf-8", errors="replace")
        elif command == 0x05:
            value = payload.decode("utf-8", errors="replace")
            if slot == 0:
                self.profile_label = value
            elif 1 <= slot <= 9:
                self.labels[slot - 1] = value
            else:
                raise ProtocolError("invalid label slot")
        elif command == 0x09:
            if slot >= 9:
                raise ProtocolError("invalid icon slot")
            if chunk == 0xFF:
                self.icons[slot] = None
                self.labels[slot] = ""
            self._incoming[slot] = bytearray(8192)
            self._received[slot] = 0
        elif command == 0x02:
            if slot >= 9 or self._incoming[slot] is None:
                raise ProtocolError("icon data without begin")
            offset = chunk * 59
            if offset + length > 8192:
                raise ProtocolError("icon chunk exceeds 8192 bytes")
            self._incoming[slot][offset:offset + length] = payload
            self._received[slot] = max(self._received[slot], offset + length)
        elif command == 0x03:
            if slot >= 9:
                raise ProtocolError("invalid icon slot")
            if self._incoming[slot] is not None and self._received[slot] >= 8192:
                self.icons[slot] = bytes(self._incoming[slot])
            self._incoming[slot] = None
            self._received[slot] = 0
        elif command == 0x06:
            self.battery = payload[0] if payload else self.battery
        elif command == 0x08:
            self.brightness = payload[0] if payload else self.brightness
        elif command == 0x0A:
            self.playing = bool(payload[0]) if payload else False
        elif command == 0x0C:
            self.muted = bool(payload[0]) if payload else False
        elif command in (0x04, 0x07, 0x0B, 0x0D, 0x0F, 0x16):
            self.events.append((command, slot, chunk, payload))
        else:
            raise ProtocolError(f"unsupported command 0x{command:02x}")
