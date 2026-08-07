"""Estado compartido y envío de comandos IR."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event

from .const import (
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
    FAN_SPEEDS,
    OFF_COMMANDS,
)

_LOGGER = logging.getLogger(__name__)


class OrbegozoController:
    """Mantiene el estado de la lámpara y manda los comandos por IR.

    El aparato no informa de su estado, así que este objeto es la única
    fuente de verdad. Se comparte entre la entidad light y la fan para que
    ambas reaccionen a la vez al interruptor maestro.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._listeners: list[Callable[[], None]] = []
        self._unsub_master: Callable[[], None] | None = None

        # Estado asumido
        self.light_on: bool = False
        self.fan_level: int = 0  # 0 = apagado, 1..3 = min/med/max

    # --- Configuración ------------------------------------------------------

    def _opt(self, key: str, default=None):
        """Lee de options si existe, y si no de data."""
        if key in self.entry.options:
            return self.entry.options[key]
        return self.entry.data.get(key, default)

    @property
    def remote_entity(self) -> str:
        return self._opt(CONF_REMOTE_ENTITY)

    @property
    def ir_device(self) -> str:
        return self._opt(CONF_IR_DEVICE, DEFAULT_IR_DEVICE)

    @property
    def master_entity(self) -> str | None:
        value = self._opt(CONF_MASTER_ENTITY)
        return value or None

    @property
    def light_off_with_fan(self) -> bool:
        """Apagar la luz cuando el ventilador ha tenido que dar corriente."""
        return bool(self._opt(CONF_LIGHT_OFF_WITH_FAN, DEFAULT_LIGHT_OFF_WITH_FAN))

    @property
    def master_boot_delay(self) -> float:
        """Espera tras dar corriente antes de mandar el infrarrojo."""
        try:
            return float(
                self._opt(CONF_MASTER_BOOT_DELAY, DEFAULT_MASTER_BOOT_DELAY)
            )
        except (TypeError, ValueError):
            return DEFAULT_MASTER_BOOT_DELAY

    def command(self, key: str) -> str:
        return self._opt(key, DEFAULT_COMMANDS[key])

    # --- Interruptor maestro ------------------------------------------------

    @property
    def master_is_on(self) -> bool:
        """True si hay corriente en la lámpara (o si no hay maestro definido)."""
        if not self.master_entity:
            return True
        state = self.hass.states.get(self.master_entity)
        if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            # Si el maestro no existe todavía, no bloqueamos el uso.
            return True
        return state.state == STATE_ON

    async def async_setup(self) -> None:
        """Empieza a vigilar el interruptor maestro."""
        if not self.master_entity:
            return
        self._unsub_master = async_track_state_change_event(
            self.hass, [self.master_entity], self._handle_master_change
        )

    async def async_unload(self) -> None:
        if self._unsub_master is not None:
            self._unsub_master()
            self._unsub_master = None

    @callback
    def _handle_master_change(self, event: Event[EventStateChangedData]) -> None:
        """Sincroniza el estado asumido cuando cambia la corriente.

        No se manda IR: al cortar la corriente el aparato se apaga solo, y al
        darla vuelve encendido con la luz puesta, que es su comportamiento de
        fábrica. Aquí únicamente reflejamos lo que ha pasado físicamente.
        """
        new_state = event.data["new_state"]
        old_state = event.data["old_state"]
        if new_state is None:
            return
        if new_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return
        if old_state is not None and old_state.state == new_state.state:
            return

        if new_state.state == STATE_ON:
            _LOGGER.debug("Maestro encendido: luz on, ventilador parado")
            self.light_on = True
            self.fan_level = 0
        else:
            _LOGGER.debug("Maestro apagado: todo a off")
            self.light_on = False
            self.fan_level = 0

        self.notify()

    # --- Envío IR -----------------------------------------------------------

    async def async_send(self, command_key: str) -> bool:
        """Manda un comando, encendiendo antes el maestro si hiciera falta.

        Devuelve True si ha tenido que dar corriente. Importa porque al
        recibir tensión la lámpara enciende su luz sola, y quien pidió el
        comando puede querer deshacerlo.
        """
        powered_on = False
        if not self.master_is_on and self.master_entity:
            delay = self.master_boot_delay
            _LOGGER.debug(
                "Maestro apagado, encendiéndolo y esperando %.1f s antes del IR",
                delay,
            )
            await self.hass.services.async_call(
                "homeassistant",
                "turn_on",
                {"entity_id": self.master_entity},
                blocking=True,
            )
            if delay > 0:
                await asyncio.sleep(delay)
            powered_on = True

        command = self.command(command_key)
        await self.hass.services.async_call(
            "remote",
            "send_command",
            {
                "entity_id": self.remote_entity,
                "device": self.ir_device,
                "command": command,
            },
            blocking=True,
        )
        _LOGGER.debug("Enviado '%s' por %s", command, self.remote_entity)
        return powered_on

    async def async_run_command(self, command_key: str) -> None:
        """Manda un comando y deja el estado asumido acorde con él.

        Es el único camino por el que sale un infrarrojo. Luz, ventilador y
        botones pasan por aquí para que los tres se comporten igual y para
        que pulsar un comando suelto no descuadre el estado.
        """
        if command_key in OFF_COMMANDS and not self.master_is_on:
            # Sin corriente ya está apagado. Mandarlo obligaría a encender el
            # interruptor de pared para apagar algo que no está encendido.
            if command_key == CONF_CMD_LIGHT_OFF:
                self.light_on = False
            else:
                self.fan_level = 0
            self.notify()
            return

        powered_on = await self.async_send(command_key)

        if command_key == CONF_CMD_LIGHT_ON:
            self.light_on = True
            if powered_on:
                # Al recibir tensión el ventilador arranca parado.
                self.fan_level = 0
        elif command_key == CONF_CMD_LIGHT_OFF:
            self.light_on = False
        elif command_key == CONF_CMD_FAN_OFF:
            self.fan_level = 0
        else:
            self.fan_level = FAN_SPEEDS.index(command_key) + 1
            if powered_on:
                # Al dar corriente la lámpara enciende su luz sola. Si solo se
                # pedía ventilador, la apagamos.
                if self.light_off_with_fan:
                    await self.async_send(CONF_CMD_LIGHT_OFF)
                    self.light_on = False
                else:
                    self.light_on = True

        self.notify()

    async def async_turn_master_off(self) -> None:
        """Corta la corriente. Apaga luz y ventilador de golpe."""
        if not self.master_entity:
            return
        await self.hass.services.async_call(
            "homeassistant",
            "turn_off",
            {"entity_id": self.master_entity},
            blocking=True,
        )

    # --- Notificación a las entidades ---------------------------------------

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(listener)

        def _remove() -> None:
            self._listeners.remove(listener)

        return _remove

    @callback
    def notify(self) -> None:
        for listener in self._listeners:
            listener()
