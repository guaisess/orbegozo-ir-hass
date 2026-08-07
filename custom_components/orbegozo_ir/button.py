"""Los seis comandos del mando, como botones."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OrbegozoConfigEntry
from .const import ALL_COMMANDS, BUTTON_ICONS, DOMAIN, MANUFACTURER, MODEL
from .controller import OrbegozoController


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OrbegozoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    controller = entry.runtime_data
    async_add_entities(
        OrbegozoCommandButton(controller, entry, key) for key in ALL_COMMANDS
    )


class OrbegozoCommandButton(ButtonEntity):
    """Manda uno de los seis comandos y ajusta el estado asumido.

    Reproducen el mando físico: son los mismos infrarrojos que usan la luz y
    el ventilador, disponibles sueltos para automatizaciones o para repetir
    un comando cuando el aparato se ha quedado descolgado.
    """

    _attr_has_entity_name = True

    def __init__(
        self,
        controller: OrbegozoController,
        entry: OrbegozoConfigEntry,
        command_key: str,
    ) -> None:
        self._controller = controller
        self._command_key = command_key
        self._attr_translation_key = command_key
        self._attr_icon = BUTTON_ICONS[command_key]
        self._attr_unique_id = f"{entry.entry_id}_btn_{command_key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer=MANUFACTURER,
            model=MODEL,
        )

    async def async_press(self) -> None:
        await self._controller.async_run_command(self._command_key)
