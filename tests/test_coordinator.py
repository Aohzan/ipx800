"""Regression coverage for bounded IPX read recovery."""

# Regression tests written with unittest, run by pytest
# ruff: noqa: D102, PT009, PT027

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, call, patch

from pypx800 import (
    Ipx800CannotConnectError,
    Ipx800InvalidAuthError,
    Ipx800RequestError,
)

from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady

from .helpers import CoordinatorTestCase


class ReadRecoveryTests(CoordinatorTestCase):
    """Exercise HA's polling timer, debounce and listener handling."""

    async def test_bounded_failures_and_recovery(self):
        # A "status": "Error" reply comes from truncated answers (issue #103).
        for interval, error in (
            (300, Ipx800CannotConnectError),
            (10, Ipx800CannotConnectError),
            (10, Ipx800RequestError),
        ):
            with self.subTest(interval=interval, error=error):
                coordinator, reader = self.make_coordinator(interval)
                self.assertFalse(coordinator.data_available)
                await coordinator.async_config_entry_first_refresh()
                availability = []
                coordinator.async_add_listener(
                    lambda availability=availability, coordinator=coordinator: (
                        availability.append(coordinator.data_available)
                    )
                )
                snapshot = coordinator.data
                timestamp = coordinator.last_successful_read
                reader.side_effect = error()
                for failure in (1, 2, 3, 4):
                    await coordinator.async_refresh()
                    self.assertFalse(coordinator.last_update_success)
                    self.assertEqual(coordinator.consecutive_failures, failure)
                    self.assertIs(coordinator.data, snapshot)
                    self.assertEqual(coordinator.last_successful_read, timestamp)
                    self.assertEqual(coordinator.data_available, failure < 3)
                    self.assert_next_read(
                        coordinator, min(interval, 15) if failure < 3 else interval
                    )
                self.assertEqual(availability, [True, False])
                reader.side_effect = None
                await coordinator.async_refresh()
                self.assertTrue(coordinator.last_update_success)
                self.assertTrue(coordinator.data_available)
                self.assertEqual(coordinator.consecutive_failures, 0)
                self.assert_next_read(coordinator, interval)
                self.assertEqual(availability, [True, False, True])

    async def test_push_recovers_before_retry_and_batches(self):
        for failures in (1, 2):
            with self.subTest(failures=failures):
                coordinator, reader = self.make_coordinator()
                await coordinator.async_config_entry_first_refresh()
                listener = Mock()
                coordinator.async_add_listener(listener)
                reader.side_effect = Ipx800CannotConnectError()
                for _ in range(failures):
                    await coordinator.async_refresh()
                pending = self.assert_next_read(coordinator, 15)
                reader.side_effect = None
                count = reader.await_count
                for _ in range(10):
                    await coordinator.async_request_refresh()
                self.assertEqual(reader.await_count, count)
                await asyncio.sleep(0.6)
                self.assertEqual(reader.await_count, count + 1)
                self.assertTrue(pending.cancelled())
                self.assertTrue(coordinator.data_available)
                self.assertEqual(coordinator.consecutive_failures, 0)
                self.assert_next_read(coordinator, 300)
                # The debounce's remaining cooldown must not execute another read.
                await asyncio.sleep(0.6)
                self.assertEqual(reader.await_count, count + 1)

    async def test_startup_failure_uses_setup_retry(self):
        for error in (Ipx800CannotConnectError, Ipx800RequestError):
            with self.subTest(error=error):
                coordinator, reader = self.make_coordinator()
                reader.side_effect = error()
                with self.assertRaises(ConfigEntryNotReady):
                    await coordinator.async_config_entry_first_refresh()
                self.assertFalse(coordinator.data_available)
                self.assertIsNone(coordinator.last_successful_read)
                self.assertIsNone(coordinator._unsub_refresh)
                self.assertEqual(reader.await_count, 1)

    async def test_definitive_errors_do_not_retain_data(self):
        for error in (Ipx800InvalidAuthError, ValueError):
            with self.subTest(error=error):
                coordinator, reader = self.make_coordinator()
                await coordinator.async_config_entry_first_refresh()
                listener = Mock()
                coordinator.async_add_listener(listener)
                reader.side_effect = Ipx800CannotConnectError()
                await coordinator.async_refresh()
                self.assertTrue(coordinator.data_available)
                pending = self.assert_next_read(coordinator, 15)
                reader.side_effect = error()
                with patch("custom_components.ipx800v4.coordinator.ir") as issues:
                    await coordinator.async_refresh()
                self.assertFalse(coordinator.data_available)
                self.assertTrue(pending.cancelled())
                self.assertEqual(listener.call_count, 2)
                if error is not ValueError:
                    self.assertIsInstance(coordinator.last_exception, ConfigEntryError)
                # The YAML-only entry has no reauthentication: a repair issue
                # asks to fix the credentials, the polling continues.
                coordinator.config_entry.async_start_reauth_if_available.assert_not_called()
                self.assertEqual(
                    issues.async_create_issue.call_count,
                    1 if error is Ipx800InvalidAuthError else 0,
                )
                self.assert_next_read(coordinator, 300)
                if error is Ipx800InvalidAuthError:
                    reader.side_effect = None
                    with patch("custom_components.ipx800v4.coordinator.ir") as issues:
                        await coordinator.async_refresh()
                        await coordinator.async_refresh()
                    issues.async_delete_issue.assert_called()

    async def test_startup_auth_error_is_not_setup_retry(self):
        coordinator, reader = self.make_coordinator()
        reader.side_effect = Ipx800InvalidAuthError()
        with (
            patch("custom_components.ipx800v4.coordinator.ir"),
            self.assertRaises(ConfigEntryError),
        ):
            await coordinator.async_config_entry_first_refresh()

    async def test_shutdown_does_not_affect_other_controller(self):
        first, reader = self.make_coordinator()
        second, other_reader = self.make_coordinator(10)
        for coordinator in (first, second):
            await coordinator.async_config_entry_first_refresh()
            coordinator.async_add_listener(Mock())
        reader.side_effect = Ipx800CannotConnectError()
        await first.async_refresh()
        pending = self.assert_next_read(first, 15)
        await first.async_request_refresh()
        await first.async_shutdown()
        await asyncio.sleep(0.6)
        self.assertTrue(pending.cancelled())
        self.assertEqual(reader.await_count, 2)
        await first.async_refresh()
        self.assertEqual(reader.await_count, 2)
        await second.async_refresh()
        self.assertEqual(other_reader.await_count, 2)
        self.assertTrue(second.data_available)
        self.assert_next_read(second, 10)

    async def test_shutdown_during_read_does_not_reschedule(self):
        coordinator, reader = self.make_coordinator()
        await coordinator.async_config_entry_first_refresh()
        coordinator.async_add_listener(Mock())
        entered = asyncio.Event()
        release = asyncio.Event()

        async def blocked_read():
            entered.set()
            await release.wait()
            raise Ipx800CannotConnectError()

        reader.side_effect = blocked_read
        task = asyncio.create_task(coordinator.async_refresh())
        await entered.wait()
        await coordinator.async_shutdown()
        release.set()
        await task
        self.assertIsNone(coordinator._unsub_refresh)

    async def test_simultaneous_refreshes_are_serialized(self):
        coordinator, reader = self.make_coordinator()
        await coordinator.async_config_entry_first_refresh()
        coordinator.async_add_listener(Mock())
        active = 0
        maximum = 0

        async def slow_read():
            nonlocal active, maximum
            active += 1
            maximum = max(maximum, active)
            await asyncio.sleep(0.01)
            active -= 1
            return {"R1": 1}

        reader.side_effect = slow_read
        await asyncio.gather(*(coordinator.async_refresh() for _ in range(5)))
        self.assertEqual(maximum, 1)

    async def test_eight_covers_share_twenty_refreshes(self):
        coordinator, _ = self.make_coordinator()
        coordinator.async_request_refresh = AsyncMock()
        with patch(
            "custom_components.ipx800v4.coordinator.asyncio.sleep",
            new_callable=AsyncMock,
        ) as sleep:
            for _ in range(8):
                coordinator.async_track_cover_movement()
            task = coordinator._cover_refresh_task
            self.assertEqual(len(self.tasks), 1)
            await task
        self.assertEqual(coordinator.async_request_refresh.await_count, 20)
        self.assertEqual(sleep.await_args_list, [call(2)] * 20)
        self.assertIsNone(coordinator._cover_refresh_task)
        # A later movement starts a new loop after the old one finished.
        with patch(
            "custom_components.ipx800v4.coordinator.asyncio.sleep",
            new_callable=AsyncMock,
        ):
            coordinator.async_track_cover_movement(3)
            await coordinator._cover_refresh_task
        self.assertEqual(coordinator.async_request_refresh.await_count, 23)

    async def test_new_movement_extends_shared_tracking_without_shortening_it(self):
        coordinator, _ = self.make_coordinator()
        coordinator.async_request_refresh = AsyncMock()
        ticks = 0

        async def sleep(delay):
            nonlocal ticks
            ticks += 1
            if ticks == 10:
                coordinator.async_track_cover_movement(3)
            if ticks == 15:
                coordinator.async_track_cover_movement(20)

        with patch(
            "custom_components.ipx800v4.coordinator.asyncio.sleep", side_effect=sleep
        ):
            coordinator.async_track_cover_movement()
            await coordinator._cover_refresh_task
        self.assertEqual(len(self.tasks), 1)
        self.assertEqual(coordinator.async_request_refresh.await_count, 35)

    async def test_shutdown_cancels_tracking_and_prevents_restart(self):
        coordinator, _ = self.make_coordinator()
        sleeping = asyncio.Event()

        async def sleep(delay):
            sleeping.set()
            await asyncio.Event().wait()

        coordinator.async_request_refresh = AsyncMock()
        with patch(
            "custom_components.ipx800v4.coordinator.asyncio.sleep", side_effect=sleep
        ):
            coordinator.async_track_cover_movement()
            task = coordinator._cover_refresh_task
            await asyncio.wait_for(sleeping.wait(), 1)
            await coordinator.async_shutdown()
        self.assertTrue(task.cancelled())
        self.assertIsNone(coordinator._cover_refresh_task)
        coordinator.async_track_cover_movement()
        self.assertIsNone(coordinator._cover_refresh_task)
        coordinator.async_request_refresh.assert_awaited_once()

    async def test_tracking_is_independent_per_controller(self):
        first, _ = self.make_coordinator()
        second, _ = self.make_coordinator()
        first.async_request_refresh = AsyncMock()
        second.async_request_refresh = AsyncMock()
        with patch(
            "custom_components.ipx800v4.coordinator.asyncio.sleep",
            new_callable=AsyncMock,
        ):
            first.async_track_cover_movement(3)
            second.async_track_cover_movement(20)
            await asyncio.gather(first._cover_refresh_task, second._cover_refresh_task)
        self.assertEqual(first.async_request_refresh.await_count, 3)
        self.assertEqual(second.async_request_refresh.await_count, 20)


if __name__ == "__main__":
    unittest.main()
