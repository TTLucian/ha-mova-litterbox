import unittest
from unittest.mock import MagicMock

from custom_components.mova_litterbox.sensor import (
    MovaDndScheduleSensor,
    MovaHexConfigSensor,
)


class ScheduleSensorTests(unittest.TestCase):
    def test_hex_config_formats_schedule_and_preserves_raw_value(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(3, 20): "FF0E031626"}}
        sensor = MovaHexConfigSensor(coordinator, "device-id")

        self.assertEqual(sensor.native_value, "Enabled 14:03-22:38")
        self.assertEqual(sensor.extra_state_attributes, {"raw_value": "FF0E031626"})
        self.assertEqual(sensor._attr_name, "DND Fresh Air Schedule")

    def test_dnd_schedule_formats_multiple_enabled_and_disabled_slots(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(3, 6): "FF173B09017F00000800"}}
        sensor = MovaDndScheduleSensor(coordinator, "device-id")

        self.assertEqual(
            sensor.native_value,
            "Enabled 23:59-09:01; Disabled 00:00-08:00",
        )

    def test_malformed_schedule_is_explicit_and_keeps_raw_value(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(3, 6): "FF0E00"}}
        sensor = MovaDndScheduleSensor(coordinator, "device-id")

        self.assertEqual(sensor.native_value, "Invalid schedule")
        self.assertEqual(
            sensor.extra_state_attributes,
            {
                "raw_value": "FF0E00",
                "schedule_parse_error": (
                    "Schedule hex must contain complete five-byte intervals"
                ),
            },
        )


if __name__ == "__main__":
    unittest.main()
