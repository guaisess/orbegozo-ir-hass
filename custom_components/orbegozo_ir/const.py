"""Constantes de la integración Orbegozo IR."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "orbegozo_ir"
PLATFORMS: Final = ["light", "fan", "button"]

# --- Opciones de configuración ---------------------------------------------
CONF_REMOTE_ENTITY: Final = "remote_entity"
CONF_IR_DEVICE: Final = "ir_device"
CONF_MASTER_ENTITY: Final = "master_entity"
CONF_LIGHT_OFF_WITH_FAN: Final = "light_off_with_fan"
CONF_MASTER_BOOT_DELAY: Final = "master_boot_delay"

CONF_CMD_LIGHT_ON: Final = "cmd_light_on"
CONF_CMD_LIGHT_OFF: Final = "cmd_light_off"
CONF_CMD_FAN_OFF: Final = "cmd_fan_off"
CONF_CMD_FAN_MIN: Final = "cmd_fan_min"
CONF_CMD_FAN_MED: Final = "cmd_fan_med"
CONF_CMD_FAN_MAX: Final = "cmd_fan_max"

# --- Valores por defecto ----------------------------------------------------
DEFAULT_NAME: Final = "Lámpara ventilador"
DEFAULT_IR_DEVICE: Final = "Lámpara_Ventilador"
DEFAULT_LIGHT_OFF_WITH_FAN: Final = True

# Segundos de espera tras encender el interruptor maestro antes de mandar IR:
# la electrónica de la lámpara necesita un momento para arrancar y escuchar.
# Ajustable desde la configuración, porque depende del aparato.
DEFAULT_MASTER_BOOT_DELAY: Final = 1.5
MIN_MASTER_BOOT_DELAY: Final = 0.0
MAX_MASTER_BOOT_DELAY: Final = 15.0

DEFAULT_COMMANDS: Final = {
    CONF_CMD_LIGHT_ON: "luz on",
    CONF_CMD_LIGHT_OFF: "luz off",
    CONF_CMD_FAN_OFF: "ventilador off",
    CONF_CMD_FAN_MIN: "ventilador min",
    CONF_CMD_FAN_MED: "ventilador med",
    CONF_CMD_FAN_MAX: "ventilador max",
}

# Velocidades ordenadas de menor a mayor. El orden importa: define el mapeo
# de porcentajes que usa Home Assistant (33 / 67 / 100).
FAN_SPEEDS: Final = [CONF_CMD_FAN_MIN, CONF_CMD_FAN_MED, CONF_CMD_FAN_MAX]

# Los seis comandos, en el orden en que se muestran como botones.
ALL_COMMANDS: Final = [
    CONF_CMD_LIGHT_ON,
    CONF_CMD_LIGHT_OFF,
    CONF_CMD_FAN_OFF,
    CONF_CMD_FAN_MIN,
    CONF_CMD_FAN_MED,
    CONF_CMD_FAN_MAX,
]

# Comandos que no tiene sentido mandar sin corriente: no hay nada encendido
# que apagar, y mandarlos obligaría a dar tensión para no conseguir nada.
OFF_COMMANDS: Final = {CONF_CMD_LIGHT_OFF, CONF_CMD_FAN_OFF}

BUTTON_ICONS: Final = {
    CONF_CMD_LIGHT_ON: "mdi:lightbulb-on",
    CONF_CMD_LIGHT_OFF: "mdi:lightbulb-off",
    CONF_CMD_FAN_OFF: "mdi:fan-off",
    CONF_CMD_FAN_MIN: "mdi:fan-speed-1",
    CONF_CMD_FAN_MED: "mdi:fan-speed-2",
    CONF_CMD_FAN_MAX: "mdi:fan-speed-3",
}

MANUFACTURER: Final = "Orbegozo"
MODEL: Final = "Lámpara ventilador (IR)"
