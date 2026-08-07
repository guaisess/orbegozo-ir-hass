<img src="icon.png" alt="" width="112" align="right">

# Orbegozo IR — lámpara con ventilador para Home Assistant

Integración local que agrupa la luz y el ventilador de una lámpara de techo
Orbegozo controlada por infrarrojos, y modela su dependencia del interruptor
de pared.

Manda los comandos a través de cualquier entidad `remote` que acepte
`remote.send_command` con `device` y `command`: emisores Tuya con LocalTuya,
Broadlink, ESPHome o similares.

## Por qué

Con entidades de plantilla se puede controlar una lámpara así, pero quedan
sueltas: no se agrupan como dispositivo, no comparten área y no saben nada del
interruptor que les da corriente. Esta integración resuelve las tres cosas.

## Requisitos

- Home Assistant 2025.2 o posterior.
- Una entidad `remote` con los seis comandos ya aprendidos.

Nombres de comando esperados por defecto, editables en la configuración:

```
luz on          luz off
ventilador off  ventilador min
ventilador med  ventilador max
```

## Instalación

### HACS

Añade este repositorio como repositorio personalizado, categoría *Integración*,
instálalo y reinicia.

### Manual

Copia `custom_components/orbegozo_ir/` a tu `/config/custom_components/` y
reinicia.

## Configuración

Ajustes → Dispositivos y servicios → Añadir integración → **Orbegozo IR**.

| Campo | Qué es |
|---|---|
| Nombre del dispositivo | Como aparecerá en Home Assistant |
| Emisor IR | La entidad `remote` que emite |
| Subdispositivo en el emisor | El `device` de `remote.send_command` |
| Interruptor de corriente | El interruptor de pared, opcional |
| Espera tras dar corriente | Segundos antes de mandar el infrarrojo |
| Apagar la luz al encender solo el ventilador | Ver más abajo |
| Los seis comandos | Deben coincidir exactamente con los guardados |

Todo es modificable después desde **Configurar**, sin reinstalar.

## Cómo se comporta

Crea un dispositivo con dos entidades de uso diario, una luz de encendido y
apagado y un ventilador de tres velocidades, más seis botones con los comandos
sueltos del mando:

```
Encender luz      Apagar luz        Parar ventilador
Ventilador mínimo Ventilador medio  Ventilador máximo
```

Los botones mandan el mismo infrarrojo que la luz y el ventilador, y ajustan el
estado igual que ellos: pulsar *Ventilador medio* deja el ventilador marcado a
media velocidad. Sirven para automatizaciones, para el mando por voz y para
repetir un comando cuando alguien ha usado el mando físico y el aparato se ha
quedado descolgado de lo que Home Assistant cree.

**Con interruptor de corriente configurado:**

- Al encenderse el interruptor, desde la app o desde los conmutadores de pared,
  la luz pasa a encendida y el ventilador a parado. No se manda infrarrojo: es
  lo que hace el aparato solo al recibir tensión.
- Al apagarse, ambos pasan a apagados. Tampoco se manda nada, no hay a quién.
- Si pides algo con el interruptor apagado, se enciende primero, se espera a que
  arranque la electrónica y entonces sale el infrarrojo.
- Si lo pedido era **solo el ventilador** y la opción está activada, se manda
  además "luz off", porque la lámpara habrá encendido su luz al recibir
  tensión. Si el interruptor ya estaba encendido, la luz se respeta como la
  tuvieras.

## Limitaciones

El aparato no informa de su estado, así que es asumido y las entidades salen
marcadas como tal. Si alguien usa el mando físico, Home Assistant se
desincroniza hasta el siguiente comando o hasta que se corte y vuelva la
corriente.

Apagar la luz o el ventilador con el interruptor de corriente ya apagado no
manda infrarrojos: solo actualiza el estado, porque no habría a quién mandarlo.

## Ajustes finos

**Espera tras dar corriente**: segundo y medio por defecto. Es lo que tarda la
electrónica de la lámpara en arrancar y poder escuchar. Si al pedir algo con el
interruptor apagado la lámpara enciende pero ignora el comando, súbelo; si
tarda de más en reaccionar, bájalo. Se cambia desde **Configurar**, sin tocar
ficheros y sin perderlo en la siguiente actualización.

## Licencia

MIT.
