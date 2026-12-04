import asyncio
import unittest
from typing import cast
from unittest.mock import AsyncMock, patch

import aiohttp
import voluptuous as vol
from homeassistant.exceptions import HomeAssistantError

from custom_components.mova_litterbox.api import MovaApiClient, MovaApiError
from custom_components.mova_litterbox.const import ENDPOINT_SEND_COMMAND
from custom_components.mova_litterbox.coordinator import MovaLitterboxCoordinator
from custom_components.mova_litterbox.services import SERVICE_SCHEMA


class MiotActionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = MovaApiClient(
            cast(aiohttp.ClientSession, object()),
            email="user@example.invalid",
            password="password",
            country="PL",
            region="eu",
        )
        self.client.did = "device-id"

    def test_action_service_requires_explicit_confirmation(self) -> None:
        with self.assertRaises(vol.Invalid):
            SERVICE_SCHEMA(
                {
                    "entity_id": "sensor.litter_box_bedroom_device_status",
                    "siid": 1,
                    "aiid": 1,
                }
            )

        data = SERVICE_SCHEMA(
            {
                "entity_id": "sensor.litter_box_bedroom_device_status",
                "siid": 1,
                "aiid": 1,
                "confirm": True,
            }
        )
        self.assertEqual(data["arguments"], [])

    def test_action_uses_miot_action_envelope_and_checks_acknowledgement(self) -> None:
        response = {
            "code": 0,
            "data": {"result": {"code": 0, "out": []}},
        }
        with (
            patch.object(self.client, "_timestamp", return_value=123),
            patch.object(
                self.client, "_post", new=AsyncMock(return_value=response)
            ) as post,
        ):
            result = asyncio.run(self.client.send_action(99, 99, [1, 2]))

        self.assertIs(result, response)
        post.assert_awaited_once_with(
            ENDPOINT_SEND_COMMAND,
            {
                "data": {
                    "did": "device-id",
                    "from": "",
                    "id": 1,
                    "method": "action",
                    "params": {
                        "did": "device-id",
                        "siid": 99,
                        "aiid": 99,
                        "in": [1, 2],
                    },
                },
                "did": "device-id",
                "id": 1,
                "timestamp": 123,
            },
        )

    def test_action_rejection_is_reported(self) -> None:
        response = {
            "code": 0,
            "data": {"result": {"code": -4003, "out": []}},
        }
        with (
            patch.object(self.client, "_post", new=AsyncMock(return_value=response)),
            self.assertRaisesRegex(MovaApiError, "rejected"),
        ):
            asyncio.run(self.client.send_action(99, 99, []))

    def test_action_without_result_acknowledgement_is_reported(self) -> None:
        response = {"code": 0, "data": {}}
        with (
            patch.object(self.client, "_post", new=AsyncMock(return_value=response)),
            self.assertRaisesRegex(MovaApiError, "no result acknowledgement"),
        ):
            asyncio.run(self.client.send_action(99, 99, []))

    def test_control_action_can_be_sent_while_device_is_active(self) -> None:
        coordinator = object.__new__(MovaLitterboxCoordinator)
        coordinator.data = {
            "properties": {(2, 1): 1, (3, 13): 0, (3, 14): 0}
        }
        coordinator.client = AsyncMock()
        coordinator.client.send_action = AsyncMock(return_value={})
        coordinator._property_update_generation = {}
        coordinator._action_request_pending = False
        coordinator._action_seen_active = False
        coordinator._action_request_started = None

        with patch.object(
            coordinator, "async_update_listeners", autospec=True
        ):
            for aiid in (4, 5, 6):
                coordinator._action_request_pending = False
                asyncio.run(coordinator.async_run_miot_action(3, aiid, []))

        self.assertEqual(coordinator.client.send_action.await_count, 3)

    def test_new_action_remains_blocked_while_device_is_active(self) -> None:
        coordinator = object.__new__(MovaLitterboxCoordinator)
        coordinator.data = {
            "properties": {(2, 1): 3, (3, 13): 0, (3, 14): 0}
        }
        coordinator.client = AsyncMock()
        coordinator.client.send_action = AsyncMock(return_value={})
        coordinator._property_update_generation = {}
        coordinator._action_request_pending = False
        coordinator._action_seen_active = False
        coordinator._action_request_started = None

        with self.assertRaisesRegex(HomeAssistantError, "already in progress"):
            asyncio.run(coordinator.async_run_miot_action(3, 1, []))

        coordinator.client.send_action.assert_not_awaited()

    def test_start_action_is_blocked_for_paused_and_canceling_statuses(self) -> None:
        for status in (2, 7):
            with self.subTest(status=status):
                coordinator = object.__new__(MovaLitterboxCoordinator)
                coordinator.data = {
                    "properties": {
                        (2, 1): status,
                        (3, 13): 0,
                        (3, 14): 0,
                    }
                }
                coordinator.client = AsyncMock()
                coordinator.client.send_action = AsyncMock(return_value={})
                coordinator._property_update_generation = {}
                coordinator._action_request_pending = False
                coordinator._action_seen_active = False
                coordinator._action_request_started = None

                with self.assertRaisesRegex(
                    HomeAssistantError, "already in progress"
                ):
                    asyncio.run(coordinator.async_run_miot_action(3, 1, []))

                coordinator.client.send_action.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
