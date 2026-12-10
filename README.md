# TechyPad device simulator

A small local model of TechyPad's USB HID messages for repeatable host-side tests. It has no dependencies outside Python 3 and does not access USB, Bluetooth, firmware flash, certificates, keys, or the network.

## Try it

```powershell
python -m unittest discover -s tests -v
python gui.py
python cli.py
```

The window shows nine clickable keys, encoder controls, connection state and device events. Keyboard shortcuts: `1`–`9` for keys, left/right arrows for encoder turns, Enter for encoder press. The host-report box accepts a complete 65-byte hex report so you can preview labels and profile data. It does not load or change TechyPad's real button configuration.

The CLI accepts one JSON object per line and prints one JSON result per line. For example:

```json
{"action":"button","number":1}
{"action":"read"}
{"action":"state"}
```

`write` accepts a 65-byte host report as hex. `read` returns a 64-byte device report as hex or `null`. Other actions are `encoder`, `advance`, `disconnect`, and `reconnect`. Tests can import `DeviceSimulator` and `make_output` directly for deterministic virtual time and delayed or dropped responses.

The model follows the USB HID report layout in TechyPad's `core/HIDDevice.cpp` and `TechyPad_Firmware/usb_hid.cpp`: one report-ID byte followed by a 64-byte command report from host to device; 64-byte input reports in the other direction. It supports nine buttons, encoder events, status replies, labels, profile IDs, and 64×64 RGB565 icon transfers.

## Full app development test

Build the Windows app with `TECHYPAD_SIMULATOR_BUILD=ON`, then run `TechyPadSimulator.exe --simulate-device <path-to-this-repo>/gui.py` (replace the placeholder with your local path). The app starts this GUI as a child process and exchanges report bytes over a local pipe. Keys 1–9 and the encoder reach the app's input parser. Saved actions are suppressed in this development build. The **Arm one website test on key 1** button enables a single unsaved attempt to open `https://techypad.in` on the next key 1 press. `--simulator-smoke` checks all inputs; `--simulator-smoke-website` checks the URL handoff separately.

**Limits:** This is a protocol model, not a virtual USB device. It bypasses the physical certificate handshake in the explicit development build only. Certificate reads, firmware updates, factory reset, and the special music-art slot are deliberately unsupported. It cannot prove real hardware timing, recovery, security configuration, browser page rendering, or firmware installation.

## Open source and verification

The complete simulator source, GUI, protocol model, tests, and logo asset are in this repository under the MIT license. No compiled binary, firmware image, signing key, production credential, or private app source is required to run the standalone simulator. Run `python -m unittest discover -s tests -v` to reproduce the model checks. The TechyPad name and logo identify the project; the license does not grant trademark rights.
