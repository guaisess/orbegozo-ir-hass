"""Luz de la lámpara Orbegozo."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import OrbegozoConfigEntry
from .const import CONF_CMD_LIGHT_OFF, CONF_CMD_LIGHT_ON, DOMAIN, MANUFACTURER, MODEL
from .controller import OrbegozoController


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OrbegozoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([OrbegozoLight(entry.runtime_data, entry)])


class OrbegozoLight(LightEntity, RestoreEntity):
    """Luz de encendido y apagado, sin regulación."""

    _attr_has_entity_name = True
    _attr_name = "Luz"
    _attr_icon = "mdi:ceiling-light"
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}
    _attr_assumed_state = True

    def __init__(
        self, controller: OrbegozoController, entry: OrbegozoConfigEntry
    ) -> None:
        self._controller = controller
        self._attr_unique_id = f"{entry.entry_id}_light"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            model=MODEL,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Recupera el estado asumido tras un reinicio de Home Assistant.
        if (last := await self.async_get_last_state()) is not None:
            self._controller.light_on = last.state == "on"
        self.async_on_remove(
            self._controller.add_listener(self.async_write_ha_state)
        )

    @property
    def is_on(self) -> bool:
        return self._controller.light_on and self._controller.master_is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        # Si venía sin corriente, la lámpara enciende su luz sola al recibir
        # tensión y el comando solo lo confirma; el ventilador arranca parado.
        powered_on = await self._controller.async_send(CONF_CMD_LIGHT_ON)
        self._controller.light_on = True
        if powered_on:
            self._controller.fan_level = 0
        self._controller.notify()

    async def async_turn_off(self, **kwargs: Any) -> None:
        # Sin corriente ya está apagada: mandar el comando obligaría a encender
        # el interruptor de pared para apagar algo que no está encendido.
        if not self._controller.master_is_on:
            self._controller.light_on = False
            self._controller.notify()
            return
        await self._controller.async_send(CONF_CMD_LIGHT_OFF)
        self._controller.light_on = False
        self._controller.notify()
