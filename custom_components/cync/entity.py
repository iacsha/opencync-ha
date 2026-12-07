"""Setup for a generic entity type for the Cync integration."""

from typing import override

from opencync.devices import CyncDevice, CyncHome

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import CyncCoordinator


def room_names(home: CyncHome) -> dict[str, str]:
    """Map each device's unique ID to its room, including devices in a room's groups."""
    return {
        device.unique_id: room.name
        for room in home.rooms
        for device in [
            *room.devices,
            *(member for group in room.groups for member in group.devices),
        ]
    }


class CyncBaseEntity(CoordinatorEntity[CyncCoordinator]):
    """Generic base entity for Cync devices."""

    _attr_has_entity_name = True

    def __init__(
        self,
        device: CyncDevice,
        coordinator: CyncCoordinator,
        room_name: str | None = None,
        *,
        unique_id: str | None = None,
    ) -> None:
        """Pass coordinator to CoordinatorEntity."""
        super().__init__(coordinator)

        self._cync_unique_id = device.unique_id
        self._attr_unique_id = device.unique_id if unique_id is None else unique_id

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._attr_unique_id)},
            manufacturer="GE Lighting",
            name=device.name,
            suggested_area=room_name,
        )

    @property
    @override
    def available(self) -> bool:
        """Determines whether this device is currently available."""

        return (
            super().available
            and self.coordinator.data is not None
            and self._cync_unique_id in self.coordinator.data
            and self.coordinator.data[self._cync_unique_id].is_online
        )
