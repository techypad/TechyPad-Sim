"""Line-oriented JSON control surface for local tests."""

import json
import sys

from simulator import DeviceSimulator


def main():
    device = DeviceSimulator()
    for line in sys.stdin:
        try:
            request = json.loads(line)
            action = request["action"]
            if action == "write":
                device.process_output(bytes.fromhex(request["hex"]))
                result = {"ok": True}
            elif action == "read":
                report = device.read_ready()
                result = {"hex": report.hex() if report else None}
            elif action == "button":
                device.press_button(request["number"], request.get("pressed", True))
                result = {"ok": True}
            elif action == "encoder":
                device.turn_encoder(request.get("clockwise", True))
                result = {"ok": True}
            elif action == "advance":
                device.advance(request["milliseconds"])
                result = {"ok": True}
            elif action == "disconnect":
                device.disconnect()
                result = {"ok": True}
            elif action == "reconnect":
                device.reconnect()
                result = {"ok": True}
            elif action == "state":
                result = {"connected": device.connected, "profile_id": device.profile_id,
                          "profile_label": device.profile_label, "labels": device.labels,
                          "icons_loaded": [icon is not None for icon in device.icons]}
            else:
                raise ValueError("unknown action")
        except (ValueError, KeyError, TypeError) as error:
            result = {"error": str(error)}
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
