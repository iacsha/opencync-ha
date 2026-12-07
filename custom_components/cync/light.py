"""Support for Cync light entities."""

from typing import Any, override

from opencync import CyncLight, CyncSwitch
from opencync.devices.capabilities import CyncCapability

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    filter_supported_color_modes,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.color import value_to_brightness
from homeassistant.util.scaling import scale_ranged_value_to_int_range

from .coordinator import CyncConfigEntry, CyncCoordinator
from .entity import CyncBaseEntity, room_names


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CyncConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Cync lights from a config entry."""

    coordinator = entry.runtime_data
    cync = coordinator.cync

    entities_to_add = []

    for home in cync.get_homes():
        for room in home.rooms:
            room_lights = [
                CyncLightEntity(device, coordinator, room.name)
                for device in room.devices
                if isinstance(device, CyncLight)
            ]
            entities_to_add.extend(room_lights)

            group_lights = [
                CyncLightEntity(device, coordinator, room.name)
                for group in room.groups
                for device in group.devices
                if isinstance(device, CyncLight)
            ]
            entities_to_add.extend(group_lights)

        # A dimmer switch is a light with brightness only; on/off switches
        # are in the switch platform.
        rooms = room_names(home)
        seen: set[str] = set()
        for device in home.get_flattened_device_list():
            if (
                isinstance(device, CyncSwitch)
                and device.supports_capability(CyncCapability.ON_OFF)
                and device.supports_capability(CyncCapability.DIMMING)
                and device.unique_id not in seen
            ):
                seen.add(device.unique_id)
                entities_to_add.append(
                    CyncDimmerEntity(device, coordinator, rooms.get(device.unique_id))
                )

    async_add_entities(entities_to_add)


class CyncLightEntity(CyncBaseEntity, LightEntity):
    """Representation of a Cync light."""

    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes: set[ColorMode]
    _attr_min_color_temp_kelvin = 2000
    _attr_max_color_temp_kelvin = 7000
    _attr_translation_key = "light"
    _attr_name = None

    BRIGHTNESS_SCALE = (0, 100)

    def __init__(
        self,
        device: CyncLight,
        coordinator: CyncCoordinator,
        room_name: str | None = None,
    ) -> None:
        """Set up base attributes."""
        # Preserve existing light registry identifiers across pycync versions.
        super().__init__(
            device,
            coordinator,
            room_name,
            unique_id=f"{device.parent_home_id}-{device.device_id}",
        )

        supported_color_modes = {ColorMode.ONOFF}
        if device.supports_capability(CyncCapability.CCT_COLOR):
            supported_color_modes.add(ColorMode.COLOR_TEMP)
        if device.supports_capability(CyncCapability.DIMMING):
            supported_color_modes.add(ColorMode.BRIGHTNESS)
        if device.supports_capability(CyncCapability.RGB_COLOR):
            supported_color_modes.add(ColorMode.RGB)
        self._attr_supported_color_modes = filter_supported_color_modes(
            supported_color_modes
        )

    @property
    @override
    def is_on(self) -> bool | None:
        """Return True if the light is on."""
        return self._device.is_on

    @property
    @override
    def brightness(self) -> int:
        """Provide the light's current brightness."""
        return value_to_brightness(self.BRIGHTNESS_SCALE, self._device.brightness)

    @property
    @override
    def color_temp_kelvin(self) -> int:
        """Return color temperature in kelvin."""
        return scale_ranged_value_to_int_range(
            (1, 100),
            (self.min_color_temp_kelvin, self.max_color_temp_kelvin),
            self._device.color_temp,
        )

    @property
    @override
    def rgb_color(self) -> tuple[int, int, int]:
        """Provide the light's current color in RGB format."""
        return self._device.rgb

    @property
    @override
    def color_mode(self) -> ColorMode:
        """Return the active color mode."""

        if (
            self._device.supports_capability(CyncCapability.CCT_COLOR)
            and 0 < self._device.color_mode <= 100
        ):
            return ColorMode.COLOR_TEMP
        if (
            self._device.supports_capability(CyncCapability.RGB_COLOR)
            and self._device.color_mode == 254
        ):
            return ColorMode.RGB
        if ColorMode.BRIGHTNESS in self._attr_supported_color_modes:
            return ColorMode.BRIGHTNESS
        if ColorMode.ONOFF in self._attr_supported_color_modes:
            return ColorMode.ONOFF

        return ColorMode.UNKNOWN

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Process an action on the light."""
        if not kwargs:
            await self._device.turn_on()
            return

        converted_brightness: int | None = None
        converted_color_temp: int | None = None
        rgb: tuple[int, int, int] | None = None

        if kwargs.get(ATTR_COLOR_TEMP_KELVIN) is not None:
            color_temp = kwargs.get(ATTR_COLOR_TEMP_KELVIN)
            converted_color_temp = self._normalize_color_temp(color_temp)
        elif kwargs.get(ATTR_RGB_COLOR) is not None:
            rgb = kwargs.get(ATTR_RGB_COLOR)
        elif self.color_mode == ColorMode.RGB:
            rgb = self._device.rgb
        elif self.color_mode == ColorMode.COLOR_TEMP:
            converted_color_temp = self._device.color_temp

        if kwargs.get(ATTR_BRIGHTNESS) is not None:
            brightness = kwargs.get(ATTR_BRIGHTNESS)
            converted_brightness = self._normalize_brightness(brightness)
        elif self.color_mode != ColorMode.ONOFF:
            converted_brightness = self._device.brightness

        await self._device.set_combo(
            True, converted_brightness, converted_color_temp, rgb
        )

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the light."""
        await self._device.turn_off()

    def _normalize_brightness(self, brightness: float | None) -> int | None:
        """Return calculated brightness value scaled between 0-100."""
        if brightness is not None:
            return int((brightness / 255) * 100)

        return None

    def _normalize_color_temp(self, color_temp_kelvin: float | None) -> int | None:
        """Return calculated color temp value scaled between 1-100."""
        if color_temp_kelvin is not None:
            kelvin_range = self.max_color_temp_kelvin - self.min_color_temp_kelvin
            scaled_kelvin = int(
                ((color_temp_kelvin - self.min_color_temp_kelvin) / kelvin_range) * 100
            )
            if scaled_kelvin == 0:
                scaled_kelvin += 1

            return scaled_kelvin
        return None

    @property
    def _device(self) -> CyncLight:
        """Fetch the reference to the backing Cync light for this device."""

        return self.coordinator.data[self._cync_unique_id]


class CyncDimmerEntity(CyncBaseEntity, LightEntity):
    """A Cync dimmer wall switch: on/off and brightness."""

    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_name = None

    BRIGHTNESS_SCALE = (1, 100)

    @property
    @override
    def is_on(self) -> bool | None:
        """Return True if the dimmer is on."""
        return self._device.is_on

    @property
    @override
    def brightness(self) -> int | None:
        """Provide the dimmer's brightness, scaled to 0-255."""
        level = self._device.brightness
        if not level:
            return None
        return value_to_brightness(self.BRIGHTNESS_SCALE, level)

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the dimmer on, at a brightness when one is given."""
        if kwargs.get(ATTR_BRIGHTNESS) is not None:
            # Cync levels are 1-100; HA's brightness 1 must not round to off.
            level = max(1, round(kwargs[ATTR_BRIGHTNESS] / 255 * 100))
            await self._device.set_brightness(level)
            return
        await self._device.turn_on()

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the dimmer off."""
        await self._device.turn_off()

    @property
    def _device(self) -> CyncSwitch:
        """Fetch the reference to the backing Cync switch."""
        return self.coordinator.data[self._cync_unique_id]
