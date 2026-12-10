import unittest

from simulator import DeviceSimulator, ProtocolError, make_output


class DeviceSimulatorTests(unittest.TestCase):
    def test_status_and_profile(self):
        device = DeviceSimulator()
        device.process_output(make_output(0x13, payload=b"profile-1"))
        device.process_output(make_output(0x05, payload=b"Work"))
        device.process_output(make_output(0x0E))
        report = device.read_ready()
        self.assertEqual(len(report), 64)
        self.assertEqual(report[:6], b"\x0e\x01Work")
        self.assertEqual(device.profile_id, "profile-1")

    def test_buttons_and_encoder(self):
        device = DeviceSimulator()
        device.press_button(9)
        self.assertEqual(device.read_ready()[:3], b"\x01\x09\x00")
        device.press_button(9, False)
        self.assertEqual(device.read_ready()[:3], b"\x01\x09\x01")
        device.turn_encoder(False)
        self.assertEqual(device.read_ready()[:2], b"\x02\x02")
        with self.assertRaises(ValueError):
            device.press_button(10)

    def test_icon_complete_and_partial(self):
        device = DeviceSimulator()
        icon = bytes(range(256)) * 32
        device.process_output(make_output(0x09, slot=0))
        for index, offset in enumerate(range(0, len(icon), 59)):
            device.process_output(make_output(0x02, slot=0, chunk=index, payload=icon[offset:offset + 59]))
        device.process_output(make_output(0x03, slot=0))
        self.assertEqual(device.icons[0], icon)
        device.process_output(make_output(0x09, slot=0))
        device.process_output(make_output(0x02, slot=0, payload=b"partial"))
        device.process_output(make_output(0x03, slot=0))
        self.assertEqual(device.icons[0], icon)
        device.process_output(make_output(0x09, slot=0, chunk=0xFF))
        self.assertIsNone(device.icons[0])

    def test_delay_drop_and_disconnect(self):
        device = DeviceSimulator(response_delay_ms=7)
        device.drop_next_response = True
        device.process_output(make_output(0x0E))
        self.assertIsNone(device.read_ready())
        device.process_output(make_output(0x0E))
        device.advance(6)
        self.assertIsNone(device.read_ready())
        device.advance(1)
        self.assertEqual(device.read_ready()[0], 0x0E)
        device.disconnect()
        with self.assertRaises(ProtocolError):
            device.process_output(make_output(0x0E))
        device.reconnect()
        device.process_output(make_output(0x0E))
        device.advance(7)
        self.assertEqual(device.read_ready()[0], 0x0E)

    def test_rejects_bad_and_sensitive_reports(self):
        device = DeviceSimulator()
        for report in (b"bad", bytes((1,)) + make_output(0x0E)[1:],
                       make_output(0x10), make_output(0x14), make_output(0x15)):
            with self.assertRaises(ProtocolError):
                device.process_output(report)
        with self.assertRaises(ProtocolError):
            make_output(0x02, payload=b"x" * 60)


if __name__ == "__main__":
    unittest.main()
