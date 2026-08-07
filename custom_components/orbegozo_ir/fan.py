"""Ventilador de la lámpara Orbegozo."""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from . import OrbegozoConfigEntry
from .const import (
    CONF_CMD_FAN_OFF,
    CONF_CMD_LIGHT_OFF,
    DOMAIN,
    FAN_SPEEDS,
    MANUFACTURER,
    MODEL,
)
from .controller import OrbegozoController


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OrbegozoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([OrbegozoFan(entry.runtime_data, entry)])


class OrbegozoFan(FanEntity, RestoreEntity):
    """Ventilador de tres velocidades."""

    _attr_has_entity_name = True
    _attr_name = "Ventilador"
    _attr_icon = "mdi:ceiling-fan"
    _attr_assumed_state = True
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )

    def __init__(
        self, controller: OrbegozoController, entry: OrbegozoConfigEntry
    ) -> None:
        self._controller = controller
        self._attr_unique_id = f"{entry.entry_id}_fan"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            model=MODEL,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            pct = last.attributes.get("percentage")
            if pct:
                speed = percentage_to_ordered_list_item(FAN_SPEEDS, int(pct))
                self._controller.fan_level = FAN_SPEEDS.index(speed) + 1
        self.async_on_remove(
            self._controller.add_listener(self.async_write_ha_state)
        )

    @property
    def speed_count(self) -> int:
        return len(FAN_SPEEDS)

    @property
    def is_on(self) -> bool:
        return self._controller.fan_level > 0 and self._controller.master_is_on

    @property
    def percentage(self) -> int:
        if not self.is_on:
            return 0
        speed = FAN_SPEEDS[self._controller.fan_level - 1]
        return ordered_list_item_to_percentage(FAN_SPEEDS, speed)

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        if not percentage:
            # Sin velocidad concreta, la mínima.
            percentage = ordered_list_item_to_percentage(FAN_SPEEDS, FAN_SPEEDS[0])
        await self.async_set_percentage(percentage)

    async def async_turn_off(self, **kwargs: Any) -> None:
        # Sin corriente ya está parado: mandar el comando obligaría a encender
        # el interruptor de pared para parar algo que no está girando.
        if not self._controller.master_is_on:
            self._controller.fan_level = 0
            self._controller.notify()
            return
        await self._controller.async_send(CONF_CMD_FAN_OFF)
        self._controller.fan_level = 0
        self._controller.notify()

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        speed = percentage_to_ordered_list_item(FAN_SPEEDS, percentage)
        powered_on = await self._controller.async_send(speed)
        self._controller.fan_level = FAN_SPEEDS.index(speed) + 1

        if powered_on:
            # Al dar corriente la lámpara enciende su luz sola. Si solo se
            # pedía ventilador, la apagamos.
            if self._controller.light_off_with_fan:
                await self._controller.async_send(CONF_CMD_LIGHT_OFF)
                self._controller.light_on = False
            else:
                self._controller.light_on = True

        self._controller.notify()
