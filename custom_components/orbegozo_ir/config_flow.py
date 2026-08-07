"""Configuración por interfaz de Orbegozo IR."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_CMD_FAN_MAX,
    CONF_CMD_FAN_MED,
    CONF_CMD_FAN_MIN,
    CONF_CMD_FAN_OFF,
    CONF_CMD_LIGHT_OFF,
    CONF_CMD_LIGHT_ON,
    CONF_IR_DEVICE,
    CONF_LIGHT_OFF_WITH_FAN,
    CONF_MASTER_BOOT_DELAY,
    CONF_MASTER_ENTITY,
    CONF_REMOTE_ENTITY,
    DEFAULT_COMMANDS,
    DEFAULT_IR_DEVICE,
    DEFAULT_LIGHT_OFF_WITH_FAN,
    DEFAULT_MASTER_BOOT_DELAY,
    DEFAULT_NAME,
    DOMAIN,
    MAX_MASTER_BOOT_DELAY,
    MIN_MASTER_BOOT_DELAY,
)


def _base_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Esquema común para configuración y opciones."""
    return vol.Schema(
        {
            vol.Required(
                CONF_REMOTE_ENTITY, default=defaults.get(CONF_REMOTE_ENTITY)
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="remote")
            ),
            vol.Required(
                CONF_IR_DEVICE, default=defaults.get(CONF_IR_DEVICE, DEFAULT_IR_DEVICE)
            ): selector.TextSelector(),
            vol.Optional(
                CONF_MASTER_ENTITY, default=defaults.get(CONF_MASTER_ENTITY, "")
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["light", "switch"])
            ),
            vol.Required(
                CONF_MASTER_BOOT_DELAY,
                default=defaults.get(
                    CONF_MASTER_BOOT_DELAY, DEFAULT_MASTER_BOOT_DELAY
                ),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=MIN_MASTER_BOOT_DELAY,
                    max=MAX_MASTER_BOOT_DELAY,
                    step=0.1,
                    mode=selector.NumberSelectorMode.BOX,
                    unit_of_measurement="s",
                )
            ),
            vol.Required(
                CONF_LIGHT_OFF_WITH_FAN,
                default=defaults.get(
                    CONF_LIGHT_OFF_WITH_FAN, DEFAULT_LIGHT_OFF_WITH_FAN
                ),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_CMD_LIGHT_ON,
                default=defaults.get(
                    CONF_CMD_LIGHT_ON, DEFAULT_COMMANDS[CONF_CMD_LIGHT_ON]
                ),
            ): selector.TextSelector(),
            vol.Required(
                CONF_CMD_LIGHT_OFF,
                default=defaults.get(
                    CONF_CMD_LIGHT_OFF, DEFAULT_COMMANDS[CONF_CMD_LIGHT_OFF]
                ),
            ): selector.TextSelector(),
            vol.Required(
                CONF_CMD_FAN_OFF,
                default=defaults.get(
                    CONF_CMD_FAN_OFF, DEFAULT_COMMANDS[CONF_CMD_FAN_OFF]
                ),
            ): selector.TextSelector(),
            vol.Required(
                CONF_CMD_FAN_MIN,
                default=defaults.get(
                    CONF_CMD_FAN_MIN, DEFAULT_COMMANDS[CONF_CMD_FAN_MIN]
                ),
            ): selector.TextSelector(),
            vol.Required(
                CONF_CMD_FAN_MED,
                default=defaults.get(
                    CONF_CMD_FAN_MED, DEFAULT_COMMANDS[CONF_CMD_FAN_MED]
                ),
            ): selector.TextSelector(),
            vol.Required(
                CONF_CMD_FAN_MAX,
                default=defaults.get(
                    CONF_CMD_FAN_MAX, DEFAULT_COMMANDS[CONF_CMD_FAN_MAX]
                ),
            ): selector.TextSelector(),
        }
    )


class OrbegozoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Alta de una lámpara ventilador."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=user_input[CONF_NAME], data=user_input
            )

        schema = _base_schema({}).extend(
            {vol.Required(CONF_NAME, default=DEFAULT_NAME): selector.TextSelector()}
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OrbegozoOptionsFlow:
        return OrbegozoOptionsFlow()


class OrbegozoOptionsFlow(OptionsFlow):
    """Permite cambiar emisor, maestro y nombres de comando sin reinstalar."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        defaults = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init", data_schema=_base_schema(defaults)
        )
