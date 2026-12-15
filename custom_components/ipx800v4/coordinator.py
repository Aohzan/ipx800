"""Coordinate reads with bounded communication and missing-field recovery."""

import asyncio
from collections.abc import Awaitable, Callable, Coroutine
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from math import isfinite
from time import monotonic
from typing import Any, NoReturn

from aiohttp import ClientResponseError, InvalidURL
from pypx800 import (
    Ipx800CannotConnectError,
    Ipx800InvalidAuthError,
    Ipx800RequestError,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .commands import CommandManager, IpxCommandClient
from .const import DOMAIN, MAX_READ_FAILURES, MAX_READ_RETRY_DELAY
from .system import IpxSystemData

_LOGGER = logging.getLogger(__name__)


@dataclass
class IpxData:
    """Runtime data of an IPX800 config entry."""

    name: str
    controller: IpxCommandClient
    coordinator: IpxDataUpdateCoordinator
    system_coordinator: IpxSystemCoordinator
    # Valid device configurations of each platform
    devices: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    # Set once the platforms are ready, when push is configured
    push_config: dict[str, Any] | None = None


type IpxConfigEntry = ConfigEntry[IpxData]

# Loaded entries, resolved by the push views on every request
PUSH_ENTRIES: HassKey[dict[str, IpxData]] = HassKey(DOMAIN)


def auth_issue_id(entry_id: str) -> str:
    """Return the repair issue ID of rejected credentials."""
    return f"invalid_auth_{entry_id}"


class IpxTransientReadError(UpdateFailed):
    """A communication failure, with an optional bounded recovery delay."""


class IpxDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Keep acquisition status separate from temporary cached availability.

    UpdateFailed.retry_after uses Home Assistant's existing polling timer and
    refresh lock. Push/manual reads therefore replace a pending retry, and a
    completed recovery restores the configured interval. Missing-field recovery
    shares that timer; the freshness timer only publishes expired data.
    """

    config_entry: IpxConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        logger: logging.Logger,
        *,
        config_entry: IpxConfigEntry,
        name: str,
        update_method: Callable[[], Awaitable[dict[str, Any]]],
        update_interval: timedelta,
        request_refresh_debouncer: Debouncer[Coroutine[Any, Any, None]],
        controller_device_id: str,
    ) -> None:
        """Initialize per-controller recovery state."""
        super().__init__(
            hass,
            logger,
            config_entry=config_entry,
            name=name,
            update_method=update_method,
            update_interval=update_interval,
            request_refresh_debouncer=request_refresh_debouncer,
        )
        # Registry id of the IPX device, the via device of configured devices.
        self.controller_device_id = controller_device_id
        self.commands = CommandManager()
        self.consecutive_failures = 0
        self.last_successful_read: datetime | None = None
        self._retain_data = False
        self.push_entities = {}
        self.field_push_times: dict[str, float] = {}
        self._freshness_expiry = None
        self._required_fields: dict[str, int] = {}
        self.field_receipt_times: dict[str, float] = {}
        # First detected omission and number of incomplete successful reads.
        self._missing_fields: dict[str, tuple[float, int]] = {}
        self._last_read_time: float | None = None
        self._read_in_progress = False
        self._cover_refresh_task: asyncio.Task | None = None
        self._cover_refresh_remaining = 0

    @callback
    def async_track_cover_movement(self, repeat: int = 20) -> None:
        """Extend one shared position refresh loop for this controller."""
        if self._shutdown_requested:
            return
        self._cover_refresh_remaining = max(
            self._cover_refresh_remaining, max(1, min(repeat, 20))
        )
        if self._cover_refresh_task is None:
            self._cover_refresh_task = self.hass.async_create_background_task(
                self._async_refresh_covers(), f"{self.name} cover tracking"
            )

    async def _async_refresh_covers(self) -> None:
        """Read all positions every two seconds, regardless of cover count."""
        try:
            while self._cover_refresh_remaining and not self._shutdown_requested:
                self._cover_refresh_remaining -= 1
                try:
                    await self.async_request_refresh()
                except Exception as err:
                    # Logged without a traceback, the next position read retries
                    _LOGGER.error(  # noqa: TRY400
                        "%s: cover state refresh failed (%s)",
                        self.name,
                        type(err).__name__,
                    )
                await asyncio.sleep(2)
        finally:
            self._cover_refresh_task = None

    @property
    def scan_interval(self) -> float:
        """Return the polling interval in seconds, set at construction."""
        if self.update_interval is None:
            raise RuntimeError(f"{self.name}: the polling interval is not set")
        return self.update_interval.total_seconds()

    @property
    def recovery_delay(self) -> float:
        """Share the same bounded read interval for both recovery policies."""
        return min(self.scan_interval, MAX_READ_RETRY_DELAY)

    @staticmethod
    def _valid_field(key: str, value) -> bool:
        """Reject unusable API values without treating zero/off as absent."""
        if key.startswith("FP"):
            return isinstance(value, str) and bool(value)
        if key.startswith("G"):
            return (
                isinstance(value, dict)
                and value.get("Etat") in ("ON", "OFF")
                and isinstance(value.get("Valeur"), (int, float))
                and isfinite(value["Valeur"])
            )
        if key.startswith("VR") and isinstance(value, str):
            try:
                int(value)
            except ValueError:
                return False
            return True
        return isinstance(value, (int, float)) and isfinite(value)

    @callback
    def register_fields(self, keys: tuple[str, ...]) -> None:
        """Track only fields used by loaded entities, using their own mappings."""
        for key in keys:
            self._required_fields[key] = self._required_fields.get(key, 0) + 1
            if (
                key not in self.field_receipt_times
                and self._last_read_time is not None
                and self._valid_field(key, (self.data or {}).get(key))
            ):
                self.field_receipt_times[key] = self._last_read_time

    @callback
    def unregister_fields(self, keys: tuple[str, ...]) -> None:
        """Stop tracking fields no longer used by any entity."""
        for key in keys:
            count = self._required_fields.get(key, 0)
            if count > 1:
                self._required_fields[key] = count - 1
            else:
                self._required_fields.pop(key, None)
                self.field_receipt_times.pop(key, None)
                self._missing_fields.pop(key, None)
        self._schedule_freshness_expiry()

    def fields_available(self, *keys: str) -> bool:
        """Require each field to have usable poll data or a recent direct push."""
        now = monotonic()
        return self.data is not None and all(
            key in self.data
            and (
                key not in self._required_fields
                or self._valid_field(key, self.data[key])
            )
            and (
                key not in self._missing_fields
                or now < self._missing_fields[key][0] + 2 * self.recovery_delay
            )
            and (
                self.data_available
                or now - self.field_push_times.get(key, float("-inf")) < self.push_ttl
            )
            for key in keys
        )

    @property
    def push_ttl(self) -> float:
        """Bound push-only availability to one scan plus the recovery window."""
        interval = self.scan_interval
        return interval + (MAX_READ_FAILURES - 1) * min(interval, MAX_READ_RETRY_DELAY)

    @callback
    def async_apply_push(self, values: dict) -> None:
        """Merge a validated batch without altering full-read health or timers."""
        if self._shutdown_requested:
            return
        self.data = {**(self.data or {}), **values}
        now = monotonic()
        self.field_push_times.update(dict.fromkeys(values, now))
        for key in values:
            if key in self._required_fields:
                self.field_receipt_times[key] = now
            self._missing_fields.pop(key, None)
        self._schedule_freshness_expiry()
        self.async_update_listeners()

    @callback
    def _schedule_freshness_expiry(self) -> None:
        """Publish push and omission expiry; this timer never performs reads."""
        if self._freshness_expiry is not None:
            self._freshness_expiry.cancel()
            self._freshness_expiry = None
        deadlines = [time + self.push_ttl for time in self.field_push_times.values()]
        deadlines.extend(
            time + 2 * self.recovery_delay for time, _ in self._missing_fields.values()
        )
        if deadlines and not self._shutdown_requested:
            delay = max(0, min(deadlines) - monotonic())
            self._freshness_expiry = self.hass.loop.call_later(
                delay, self._expire_fields
            )

    @callback
    def _expire_fields(self) -> None:
        """Publish expiry even when all subsequent full reads fail."""
        cutoff = monotonic() - self.push_ttl
        self.field_push_times = {
            key: timestamp
            for key, timestamp in self.field_push_times.items()
            if timestamp > cutoff
        }
        expired = [
            key
            for key, (started, _) in self._missing_fields.items()
            if monotonic() >= started + 2 * self.recovery_delay
        ]
        if expired:
            self.data = dict(self.data or {})
            for key in expired:
                self.data.pop(key, None)
                self._missing_fields.pop(key)
                self.field_receipt_times.pop(key, None)
                self.field_push_times.pop(key, None)
            # Keep the pending recovery read: expiry changes availability, not
            # the acquisition schedule. Its result restores the normal interval.
        self._schedule_freshness_expiry()
        self.async_update_listeners()

    async def async_shutdown(self) -> None:
        """Release push freshness resources with this controller."""
        self.commands.shutdown()
        await super().async_shutdown()
        if self._cover_refresh_task is not None:
            self._cover_refresh_task.cancel()
            with suppress(asyncio.CancelledError):
                await self._cover_refresh_task
            self._cover_refresh_task = None
        self._cover_refresh_remaining = 0
        if self._freshness_expiry is not None:
            self._freshness_expiry.cancel()
            self._freshness_expiry = None
        self.field_push_times.clear()
        self.push_entities.clear()
        self._required_fields.clear()
        self.field_receipt_times.clear()
        self._missing_fields.clear()

    @property
    def data_available(self) -> bool:
        """Return whether a successful snapshot is still usable by entities."""
        return self.data is not None and (self.last_update_success or self._retain_data)

    @callback
    def _schedule_refresh(self) -> None:
        """Do not reschedule a read that finishes while the entry is unloading."""
        if not self._shutdown_requested:
            if self._missing_fields and (
                self.last_update_success
                or isinstance(self.last_exception, IpxTransientReadError)
            ):
                self._retry_after = min(
                    self.recovery_delay,
                    self._retry_after
                    if self._retry_after is not None
                    else self.recovery_delay,
                )
            super()._schedule_refresh()

    async def _async_update_data(self) -> dict:
        """Read once; never present cached data as a successful acquisition."""
        was_available = self.data_available
        # Keep the previous health decision while awaiting I/O: a direct push
        # may notify listeners during a recovery read.
        read_started = monotonic()
        self._read_in_progress = True
        try:
            data = await super()._async_update_data()
        except Ipx800InvalidAuthError as err:
            self._retain_data = False
            self._raise_auth_failed(err)
        except (Ipx800RequestError, Ipx800CannotConnectError, TimeoutError) as err:
            self._retain_data = False
            # A V4 sometimes answers HTTP 200 with a truncated reply ending with
            # "status": "Error", in bursts that outlast pypx800's retries
            # (issue #103): treat it as a communication failure.
            # pypx800 wraps aiohttp errors. Do not soften definitive HTTP or
            # URL errors, and never include exception URLs (containing API keys).
            cause = err.__cause__
            if isinstance(cause, InvalidURL):
                raise ConfigEntryError(
                    translation_domain=DOMAIN, translation_key="invalid_url"
                ) from err
            if isinstance(cause, ClientResponseError):
                if cause.status in (401, 403):
                    self._raise_auth_failed(err)
                if 400 <= cause.status < 500 and cause.status not in (408, 429):
                    raise ConfigEntryError(
                        translation_domain=DOMAIN,
                        translation_key="http_rejected",
                        translation_placeholders={"status": str(cause.status)},
                    ) from err

            self.consecutive_failures += 1
            self._retain_data = (
                was_available and self.consecutive_failures < MAX_READ_FAILURES
            )
            retry_delay = self.recovery_delay if self._retain_data else None
            _LOGGER.debug(
                "%s: read failed (%s), consecutive failures=%s, "
                "last successful read=%s, next read in %ss",
                self.name,
                type(err).__name__,
                self.consecutive_failures,
                self.last_successful_read,
                retry_delay if retry_delay is not None else self.scan_interval,
            )
            raise IpxTransientReadError(
                translation_domain=DOMAIN,
                translation_key=(
                    "request_rejected"
                    if isinstance(err, Ipx800RequestError)
                    else "cannot_connect"
                ),
                retry_after=retry_delay,
            ) from err
        except Exception:
            self._retain_data = False
            raise
        finally:
            self._read_in_progress = False

        self._retain_data = False
        self.consecutive_failures = 0
        self.last_successful_read = dt_util.utcnow()
        # Unconditional: after a reload, the coordinator which raised it is gone.
        ir.async_delete_issue(
            self.hass, DOMAIN, auth_issue_id(self.config_entry.entry_id)
        )
        now = monotonic()
        self._last_read_time = now
        # A response requested before a push must not overwrite that newer value.
        self.field_push_times = {
            key: timestamp
            for key, timestamp in self.field_push_times.items()
            if timestamp > read_started
        }
        data = dict(data)
        for key in self.field_push_times:
            data[key] = self.data[key]
        for key in self._required_fields:
            if self._valid_field(key, data.get(key)):
                self.field_receipt_times[key] = self.field_push_times.get(key, now)
                self._missing_fields.pop(key, None)
                continue
            data.pop(key, None)
            if key not in self.field_receipt_times:
                continue  # Never received (or already expired): no fast retries.
            started, count = self._missing_fields.get(key, (now, 0))
            count += 1
            if count >= MAX_READ_FAILURES or now >= started + 2 * self.recovery_delay:
                self._missing_fields.pop(key, None)
                self.field_receipt_times.pop(key, None)
                self.field_push_times.pop(key, None)
            else:
                self._missing_fields[key] = (started, count)
                data[key] = self.data[key]
        self._schedule_freshness_expiry()
        return data

    def _raise_auth_failed(self, err: Exception) -> NoReturn:
        """Ask to fix the YAML credentials, the entry has no reauthentication."""
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            auth_issue_id(self.config_entry.entry_id),
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="invalid_auth",
            translation_placeholders={"name": self.config_entry.title},
        )
        raise ConfigEntryError(
            translation_domain=DOMAIN, translation_key="invalid_auth"
        ) from err

    async def _async_refresh(
        self,
        log_failures: bool = True,
        raise_on_auth_failed: bool = False,
        scheduled: bool = False,
        raise_on_entry_error: bool = False,
    ) -> None:
        """Publish the availability threshold while retaining real read failures."""
        was_available = self.data_available
        previous_update_success = self.last_update_success
        # Handle expected failure logging below: HA otherwise logs an error on
        # the first transient failure. Unexpected exceptions still get a traceback.
        await super()._async_refresh(
            log_failures=False,
            raise_on_auth_failed=raise_on_auth_failed,
            scheduled=scheduled,
            raise_on_entry_error=raise_on_entry_error,
        )

        if log_failures and not self.last_update_success:
            if isinstance(self.last_exception, IpxTransientReadError):
                if was_available and not self.data_available:
                    _LOGGER.warning(
                        "%s: unavailable after %s consecutive failed reads; "
                        "last successful read=%s, next read in %ss",
                        self.name,
                        self.consecutive_failures,
                        self.last_successful_read,
                        self.scan_interval,
                    )
            elif (previous_update_success or was_available) and isinstance(
                self.last_exception, ConfigEntryError
            ):
                _LOGGER.error(
                    "%s: read failed (%s); last successful read=%s",
                    self.name,
                    type(self.last_exception).__name__,
                    self.last_successful_read,
                )

        # HA skips listeners on consecutive failed acquisitions. The third
        # failure must still publish the change from retained data to unavailable.
        if (
            not previous_update_success
            and not self.last_update_success
            and was_available != self.data_available
        ):
            self.async_update_listeners()


class IpxSystemCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll the controller diagnostics on their own schedule.

    I/O pushes, commands and recovery reads never request or postpone a
    diagnostics refresh.
    """

    config_entry: IpxConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: IpxConfigEntry,
        system: IpxSystemData,
        controller_device_id: str,
        update_interval: timedelta,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{entry.data[CONF_NAME]} diagnostics",
            update_interval=update_interval,
        )
        self.system = system
        self.controller_device_id = controller_device_id
        self._mac: str | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        """Read the diagnostics, adding the MAC address to the controller device."""
        data = await self.system.async_get()
        if (mac := data.get("mac")) and mac != self._mac:
            dr.async_get(self.hass).async_update_device(
                self.controller_device_id,
                new_connections={(dr.CONNECTION_NETWORK_MAC, mac)},
            )
            self._mac = mac
        return data
