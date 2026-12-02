"""Tests for the Vallox Modbus date entity."""

from datetime import date
from unittest.mock import MagicMock

from modbus_connection import ModbusTimeoutError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from vallox_modbus import ValloxConnectionError, ValloxInvalidInputError

from homeassistant.components.date import (
    ATTR_DATE,
    DOMAIN as DATE_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er

from .conftest import ENTRY_ID, settings_report

ENTITY_ID = "date.vallox_filter_change_date"


async def _refresh_settings(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Poll the settings coordinator once."""
    await entry.runtime_data.settings.async_refresh()
    await hass.async_block_till_done()


@pytest.mark.usefixtures("init_integration")
async def test_filter_change_date(
    hass: HomeAssistant, entity_registry: er.EntityRegistry
) -> None:
    """Test the entity shows the last filter change date and is enabled."""
    assert hass.states.get(ENTITY_ID).state == "2026-06-01"
    entry = entity_registry.async_get(ENTITY_ID)
    assert entry.unique_id == f"{ENTRY_ID}-filter_change_date"
    assert entry.entity_category is EntityCategory.CONFIG
    assert entry.disabled_by is None


async def test_filter_change_date_unknown(
    hass: HomeAssistant, init_integration: MockConfigEntry, mock_device: MagicMock
) -> None:
    """Test a missing filter change date is unknown."""
    mock_device.settings.filter_change_date = None
    await _refresh_settings(hass, init_integration)

    assert hass.states.get(ENTITY_ID).state == STATE_UNKNOWN


@pytest.mark.usefixtures("init_integration")
async def test_set_filter_change_date(
    hass: HomeAssistant, mock_device: MagicMock
) -> None:
    """Test setting the date writes it and refreshes the settings."""
    mock_device.async_update_settings.reset_mock()
    mock_device.async_update_readings.reset_mock()

    await hass.services.async_call(
        DATE_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: ENTITY_ID, ATTR_DATE: "2026-12-01"},
        blocking=True,
    )

    mock_device.async_set_filter_change_date.assert_awaited_once_with(date(2026, 12, 1))
    passed = mock_device.async_set_filter_change_date.await_args.args[0]
    assert type(passed) is date
    mock_device.async_update_settings.assert_awaited()
    mock_device.async_update_readings.assert_not_awaited()


@pytest.mark.usefixtures("init_integration")
@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ValloxInvalidInputError("year out of range"), ServiceValidationError),
        (ValloxConnectionError("timeout"), HomeAssistantError),
    ],
)
async def test_set_filter_change_date_errors(
    hass: HomeAssistant,
    mock_device: MagicMock,
    error: Exception,
    expected: type[Exception],
) -> None:
    """Test write errors are translated and the settings refresh anyway."""
    mock_device.async_set_filter_change_date.side_effect = error
    mock_device.async_update_settings.reset_mock()

    with pytest.raises(expected) as exc_info:
        await hass.services.async_call(
            DATE_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: ENTITY_ID, ATTR_DATE: "2026-12-01"},
            blocking=True,
        )

    assert exc_info.type is expected
    mock_device.async_update_settings.assert_awaited()


async def test_unavailable_when_settings_fail(
    hass: HomeAssistant, init_integration: MockConfigEntry, mock_device: MagicMock
) -> None:
    """Test the entity is unavailable while the settings component fails."""
    mock_device.async_update_settings.return_value = settings_report(
        settings=ModbusTimeoutError("no answer")
    )
    await _refresh_settings(hass, init_integration)

    assert hass.states.get(ENTITY_ID).state == STATE_UNAVAILABLE
