import asyncio
import unittest
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp

from custom_components.mova_litterbox.api import MovaApiClient, MovaApiError
from custom_components.mova_litterbox.sensor import MovaUnknownPropertySensor
from custom_components.mova_litterbox.switch import MovaSettingSwitch
from custom_components.mova_litterbox.text import MovaUnknownPropertyText


class UnknownPropertyTests(unittest.TestCase):
    def test_unknown_property_sensor_exposes_raw_value(self) -> None:
        coordinator = MagicMock()
        coordinator.data = {"properties": {(2, 9): 2}}
        sensor = MovaUnknownPropertySensor(coordinator, "device-id", 2, 9)

        self.assertEqual(sensor.native_value, 2)
        self.assertEqual(sensor._attr_name, "Unknown Property 2.9")

    def test_unknown_integer_switch_writes_zero_or_one(self) -> None:
        coordinator = MagicMock()
        coordinator.client.set_property = AsyncMock(return_value={})
        coordinator.async_request_refresh = AsyncMock()
        switch = MovaSettingSwitch(
            coordinator, "device-id", 3, 12, test_control=True
        )

        asyncio.run(switch.async_turn_on())

        coordinator.client.set_property.assert_awaited_once_with(3, 12, 1)
        self.assertEqual(switch._attr_name, "Unknown Property 3.12 Test")
        self.assertEqual(switch._attr_unique_id, "device-id_unknown_property_3_12_test")

    def test_unknown_string_text_control_writes_a_string(self) -> None:
        coordinator = MagicMock()
        coordinator.client.set_property = AsyncMock(return_value={})
        coordinator.async_request_refresh = AsyncMock()
        coordinator.data = {"properties": {(3, 7): "current"}}
        entity = MovaUnknownPropertyText(coordinator, "device-id", 3, 7)

        self.assertEqual(entity.native_value, "current")
        asyncio.run(entity.async_set_value("candidate"))

        coordinator.client.set_property.assert_awaited_once_with(
            3, 7, "candidate"
        )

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
