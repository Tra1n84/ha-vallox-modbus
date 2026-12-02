"""Date platform for the Vallox Modbus integration.

The filter change date write is validated on hardware, according to
vallox-modbus docs/hardware-validation.md.
"""

from datetime import date
from typing import override

from homeassistant.components.date import DateEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import ValloxConfigEntry
from .entity import ValloxEntity, ValloxEntityDescription

PARALLEL_UPDATES = 1

FILTER_CHANGE_DATE = ValloxEntityDescription(
    key="filter_change_date",
    translation_key="filter_change_date",
    components=("settings",),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ValloxConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Vallox date entities."""
    runtime = entry.runtime_data
    async_add_entities(
        [
            ValloxFilterChangeDateEntity(
                runtime.coordinator_for(FILTER_CHANGE_DATE.components),
                FILTER_CHANGE_DATE,
            )
        ]
    )


class ValloxFilterChangeDateEntity(ValloxEntity, DateEntity):
    """The date of the last filter change, as in core vallox."""

    _attr_entity_category = EntityCategory.CONFIG

    @property
    @override
    def native_value(self) -> date | None:
        """Return the last filter change date read from the unit."""
        return self.device.settings.filter_change_date

    @override
    async def async_set_value(self, value: date) -> None:
        """Write the filter change date to the unit.

        The unit recalculates the remaining filter time (4620) within a few
        minutes, not always at once, so the readings are not refreshed right
        away.
        """
        await self._async_write(self.device.async_set_filter_change_date(value))
