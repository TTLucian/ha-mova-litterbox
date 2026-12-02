import unittest
from unittest.mock import MagicMock

from custom_components.mova_litterbox.sensor import MovaDeviceStatusSensor


class DeviceStatusSensorTests(unittest.TestCase):
    def test_observed_device_statuses_have_human_readable_values(self) -> None:
        expected = {
            0: "idle",
            1: "cleaning",
            2: "cleaning pause",
            5: "leveling",
            7: "cleaning cancel",
            17: "ventilating",
        }

        for value, label in expected.items():
            with self.subTest(value=value):
                coordinator = MagicMock()
                coordinator.data = {"properties": {(2, 1): value}}
                sensor = MovaDeviceStatusSensor(coordinator, "device-id")

                self.assertEqual(sensor.native_value, label)

    def test_unconfirmed_status_is_left_as_its_raw_value(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(2, 1): 3}}
        sensor = MovaDeviceStatusSensor(coordinator, "device-id")

        self.assertEqual(sensor.native_value, "3")


if __name__ == "__main__":
    unittest.main()
