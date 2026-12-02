import asyncio
import unittest
from typing import cast
from unittest.mock import AsyncMock, MagicMock, call, patch

import aiohttp
from homeassistant.exceptions import HomeAssistantError

from custom_components.mova_litterbox.api import MovaApiClient, MovaApiError
from custom_components.mova_litterbox.const import UNKNOWN_PROPERTY_COORDINATES
from custom_components.mova_litterbox.schedule import SCHEDULE_DEFINITIONS
from custom_components.mova_litterbox.select import MovaAirPurificationModeSelect
from custom_components.mova_litterbox.sensor import MovaUnknownPropertySensor
from custom_components.mova_litterbox.switch import MovaSettingSwitch
from custom_components.mova_litterbox.text import (
    MovaScheduleRawText,
    MovaUnknownPropertyText,
)


class UnknownPropertyTests(unittest.TestCase):
    def test_unknown_property_sensor_exposes_raw_value(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(2, 9): 2}}
        sensor = MovaUnknownPropertySensor(coordinator, "device-id", 2, 9)

        self.assertEqual(sensor.native_value, 2)
        self.assertEqual(sensor._attr_name, "Unknown Property 2.9")

    def test_unknown_integer_switch_writes_zero_or_one(self) -> None:
        coordinator = MagicMock()
        coordinator.async_set_property = AsyncMock()
        switch = MovaSettingSwitch(
            coordinator, "device-id", 3, 12, test_control=True
        )

        asyncio.run(switch.async_turn_on())

        coordinator.async_set_property.assert_awaited_once_with(3, 12, 1)
        self.assertEqual(switch._attr_name, "Unknown Property 3.12 Test")
        self.assertEqual(switch._attr_unique_id, "device-id_unknown_property_3_12_test")

    def test_dnd_fresh_air_is_a_test_switch_not_an_unknown_sensor(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(3, 19): 0}}
        coordinator.async_set_property = AsyncMock()
        switch = MovaSettingSwitch(
            coordinator, "device-id", 3, 19, test_control=True
        )

        self.assertNotIn((3, 19), UNKNOWN_PROPERTY_COORDINATES)
        self.assertFalse(switch.is_on)
        self.assertEqual(switch._attr_name, "DND Fresh Air Test")
        self.assertEqual(switch._attr_unique_id, "device-id_dnd_fresh_air_test")

        asyncio.run(switch.async_turn_on())
        self.assertFalse(switch.is_on)
        coordinator.data["properties"][(3, 19)] = 1
        self.assertTrue(switch.is_on)
        asyncio.run(switch.async_turn_off())

        self.assertEqual(
            coordinator.async_set_property.await_args_list,
            [
                call(3, 19, 1),
                call(3, 19, 0),
            ],
        )

    def test_air_purification_mode_test_select_writes_observed_values(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(3, 17): 18}}
        coordinator.async_set_property = AsyncMock()
        select = MovaAirPurificationModeSelect(coordinator, "device-id")

        self.assertEqual(select.current_option, "Standard")
        self.assertEqual(select.options, ["Quick", "Standard", "Long"])
        self.assertEqual(select._attr_name, "Air Purification Mode")
        self.assertEqual(select._attr_unique_id, "device-id_air_purification_mode")
        self.assertEqual(select._attr_icon, "mdi:air-purifier")

        asyncio.run(select.async_select_option("Long"))

        coordinator.async_set_property.assert_awaited_once_with(3, 17, 36)

    def test_air_purification_mode_test_select_rejects_unknown_option(self) -> None:
        coordinator = MagicMock()
        coordinator.async_set_property = AsyncMock()
        select = MovaAirPurificationModeSelect(coordinator, "device-id")

        with self.assertRaisesRegex(HomeAssistantError, "Unsupported"):
            asyncio.run(select.async_select_option("Turbo"))

        coordinator.async_set_property.assert_not_awaited()

    def test_unknown_string_text_control_writes_a_string(self) -> None:
        coordinator = MagicMock()
        coordinator.async_set_property = AsyncMock()
        coordinator.data = {"properties": {(3, 7): "current"}}
        entity = MovaUnknownPropertyText(coordinator, "device-id", 3, 7)

        self.assertEqual(entity.native_value, "current")
        asyncio.run(entity.async_set_value("candidate"))

        coordinator.async_set_property.assert_awaited_once_with(3, 7, "candidate")

    def test_dnd_schedule_test_text_writes_valid_schedule_string(self) -> None:
        coordinator = MagicMock()
        coordinator.async_set_property = AsyncMock()
        coordinator.data = {"properties": {(3, 6): "FF00000800"}}
        entity = MovaScheduleRawText(
            coordinator, "device-id", SCHEDULE_DEFINITIONS[0]
        )

        self.assertEqual(entity.native_value, "FF00000800")
        self.assertEqual(entity._attr_name, "DND Schedule Raw Hex")
        self.assertEqual(entity._attr_unique_id, "device-id_dnd_schedule_raw_hex")
        asyncio.run(entity.async_set_value("FF0E0316267F00000800"))

        coordinator.async_set_property.assert_awaited_once_with(
            3, 6, "FF0E0316267F00000800"
        )

    def test_dnd_schedule_test_text_rejects_malformed_values(self) -> None:
        invalid_values = (
            "",
            "FF0E00",
            "GG0E031626",
            "000E031626",
            "FF18003100",
            "FF0E3C3100",
        )
        for value in invalid_values:
            with self.subTest(value=value):
                coordinator = MagicMock()
                coordinator.async_set_property = AsyncMock()
                entity = MovaScheduleRawText(
                    coordinator, "device-id", SCHEDULE_DEFINITIONS[0]
                )

                with self.assertRaisesRegex(
                    HomeAssistantError, "Invalid schedule"
                ):
                    asyncio.run(entity.async_set_value(value))

                coordinator.async_set_property.assert_not_awaited()

    def test_set_property_surfaces_device_rejection_code(self) -> None:
        client = MovaApiClient(
            cast(aiohttp.ClientSession, MagicMock()),
            email="user@example.invalid",
            password="password",
            country="PL",
            region="eu",
        )
        client.did = "device-id"
        rejected_response = {
            "code": 0,
            "success": True,
            "data": {"result": [{"siid": 3, "piid": 2, "code": -4001}]},
        }

        with (
            patch.object(
                client, "_post", new=AsyncMock(return_value=rejected_response)
            ),
            self.assertRaisesRegex(MovaApiError, "3.2.*-4001"),
        ):
            asyncio.run(client.set_property(3, 2, 1))

    def test_set_property_accepts_successful_device_result(self) -> None:
        client = MovaApiClient(
            cast(aiohttp.ClientSession, MagicMock()),
            email="user@example.invalid",
            password="password",
            country="PL",
            region="eu",
        )
        client.did = "device-id"
        successful_response = {
            "code": 0,
            "success": True,
            "data": {"result": [{"siid": 3, "piid": 12, "code": 0}]},
        }

        with patch.object(
            client, "_post", new=AsyncMock(return_value=successful_response)
        ):
            result = asyncio.run(client.set_property(3, 12, 1))

        self.assertEqual(result, successful_response)


if __name__ == "__main__":
    unittest.main()
