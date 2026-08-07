"""Integración Orbegozo IR: lámpara con ventilador controlada por infrarrojos."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import PLATFORMS
from .controller import OrbegozoController

type OrbegozoConfigEntry = ConfigEntry[OrbegozoController]


async def async_setup_entry(hass: HomeAssistant, entry: OrbegozoConfigEntry) -> bool:
    """Configura una lámpara a partir de su entrada."""
    controller = OrbegozoController(hass, entry)
    await controller.async_setup()
    entry.runtime_data = controller

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OrbegozoConfigEntry) -> bool:
    """Descarga la entrada."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.async_unload()
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Recarga cuando se cambian las opciones."""
    await hass.config_entries.async_reload(entry.entry_id)
