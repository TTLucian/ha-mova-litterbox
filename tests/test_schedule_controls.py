import asyncio
import unittest
from datetime import time
from unittest.mock import AsyncMock, MagicMock

from homeassistant.exceptions import HomeAssistantError

from custom_components.mova_litterbox.schedule import SCHEDULE_DEFINITIONS
from custom_components.mova_litterbox.select import MovaScheduleSlotSelect
from custom_components.mova_litterbox.switch import MovaScheduleEnabledSwitch
from custom_components.mova_litterbox.time import MovaScheduleTimeEntity


class ScheduleControlTests(unittest.TestCase):
    def setUp(self) -> None:
        self.coordinator = MagicMock()
        self.coordinator.data = {
            "properties": {(3, 6): "FF0600080C7F173B0901"}
        }
        self.coordinator.selected_schedule_slot.return_value = 1
        self.coordinator.async_set_property = AsyncMock()
        self.did = "device-id"
        self.dnd_schedule = SCHEDULE_DEFINITIONS[0]

    def test_schedule_slot_select_lists_and_selects_existing_intervals(self) -> None:
        select = MovaScheduleSlotSelect(
            self.coordinator, self.did, self.dnd_schedule
        )

        self.assertEqual(select.options, ["Interval 1", "Interval 2"])
        self.assertEqual(select.current_option, "Interval 2")
        self.assertEqual(select._attr_name, "DND Schedule Interval")

        asyncio.run(select.async_select_option("Interval 1"))

        self.coordinator.async_select_schedule_slot.assert_called_once_with(
            (3, 6), 0
        )
        self.coordinator.async_set_property.assert_not_awaited()

    def test_start_time_write_preserves_other_interval_and_fields(self) -> None:
        entity = MovaScheduleTimeEntity(
            self.coordinator, self.did, self.dnd_schedule, "start"
        )

        self.assertEqual(entity.native_value, time(23, 59))
        asyncio.run(entity.async_set_value(time(10, 30)))

        self.coordinator.async_set_property.assert_awaited_once_with(
            3, 6, "FF0600080C7F0A1E0901"
        )

    def test_enabled_switch_updates_only_selected_interval_flag(self) -> None:
        entity = MovaScheduleEnabledSwitch(
            self.coordinator, self.did, self.dnd_schedule
        )

        self.assertFalse(entity.is_on)
        asyncio.run(entity.async_turn_on())

        self.coordinator.async_set_property.assert_awaited_once_with(
            3, 6, "FF0600080CFF173B0901"
        )

    def test_no_intervals_requires_raw_editor_to_create_a_slot(self) -> None:
        self.coordinator.data["properties"][(3, 6)] = ""
        entity = MovaScheduleTimeEntity(
            self.coordinator, self.did, self.dnd_schedule, "start"
        )

        self.assertIsNone(entity.native_value)
        with self.assertRaisesRegex(HomeAssistantError, "No interval"):
            asyncio.run(entity.async_set_value(time(14, 0)))

        self.coordinator.async_set_property.assert_not_awaited()

    def test_fresh_air_schedule_controls_are_explicitly_test_labeled(self) -> None:
        definition = SCHEDULE_DEFINITIONS[1]
        self.coordinator.data["properties"][(3, 20)] = "FF0E031626"
        self.coordinator.selected_schedule_slot.return_value = 0
        entity = MovaScheduleTimeEntity(
            self.coordinator, self.did, definition, "end"
        )

        self.assertEqual(entity._attr_name, "DND Fresh Air Schedule End Time (Test)")
        asyncio.run(entity.async_set_value(time(22, 39)))

        self.coordinator.async_set_property.assert_awaited_once_with(
            3, 20, "FF0E031627"
        )


if __name__ == "__main__":
    unittest.main()
