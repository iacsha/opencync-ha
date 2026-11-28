"""Support for Cync plug entities."""

from typing import Any, override

from opencync import CyncPlug

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import CyncConfigEntry, CyncCoordinator
from .entity import CyncBaseEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CyncConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Cync plugs from a config entry."""

    coordinator = entry.runtime_data
    entities_to_add = []

    for home in coordinator.cync.get_homes():
        room_names = {
            device.unique_id: room.name
            for room in home.rooms
            for device in [
                *room.devices,
                *(device for group in room.groups for device in group.devices),
            ]
        }
        entities_to_add.extend(
            CyncPlugEntity(device, coordinator, room_names.get(device.unique_id))
            for device in home.get_flattened_device_list()
            if isinstance(device, CyncPlug)
        )

    async_add_entities(entities_to_add)


class CyncPlugEntity(CyncBaseEntity, SwitchEntity):
    """Representation of a Cync plug."""

    _attr_name = None

    def __init__(
        self,
        device: CyncPlug,
        coordinator: CyncCoordinator,
        room_name: str | None = None,
    ) -> None:
        """Set up base attributes."""
        super().__init__(device, coordinator, room_name)

    @property
    @override
    def is_on(self) -> bool:
        """Return True if the plug is on."""
        return self._device.is_on

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the plug."""
        await self._device.turn_on()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the plug."""
        await self._device.turn_off()

    @property
    def _device(self) -> CyncPlug:
        """Fetch the reference to the backing Cync plug for this device."""
        return self.coordinator.data[self._cync_unique_id]
