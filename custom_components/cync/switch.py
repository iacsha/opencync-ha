"""Support for Cync plugs and on/off wall switches."""

from typing import Any, override

from opencync import CyncPlug, CyncSwitch
from opencync.devices.capabilities import CyncCapability

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import CyncConfigEntry, CyncCoordinator
from .entity import CyncBaseEntity, room_names


def is_on_off_switch(device: object) -> bool:
    """A plug, or a wall switch without dimming (dimmers are lights)."""
    if isinstance(device, CyncPlug):
        return device.supports_capability(CyncCapability.ON_OFF)
    if isinstance(device, CyncSwitch):
        return device.supports_capability(
            CyncCapability.ON_OFF
        ) and not device.supports_capability(CyncCapability.DIMMING)
    return False


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CyncConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Cync plugs and on/off switches from a config entry."""

    coordinator = entry.runtime_data
    entities_to_add: list[CyncOnOffEntity] = []
    # Both outlets of a dual-outlet plug share a mesh ID, and so a unique ID:
    # they are one switch.
    seen: set[str] = set()

    for home in coordinator.cync.get_homes():
        rooms = room_names(home)
        for device in home.get_flattened_device_list():
            if not is_on_off_switch(device) or device.unique_id in seen:
                continue
            seen.add(device.unique_id)
            entities_to_add.append(
                CyncOnOffEntity(device, coordinator, rooms.get(device.unique_id))
            )

    async_add_entities(entities_to_add)


class CyncOnOffEntity(CyncBaseEntity, SwitchEntity):
    """A Cync plug or on/off wall switch."""

    _attr_name = None

    def __init__(
        self,
        device: CyncPlug | CyncSwitch,
        coordinator: CyncCoordinator,
        room_name: str | None = None,
    ) -> None:
        """Set up base attributes."""
        super().__init__(device, coordinator, room_name)

    @property
    @override
    def is_on(self) -> bool:
        """Return True if the switch is on."""
        return self._device.is_on

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        await self._device.turn_on()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        await self._device.turn_off()

    @property
    def _device(self) -> CyncPlug | CyncSwitch:
        """Fetch the reference to the backing Cync device."""
        return self.coordinator.data[self._cync_unique_id]
