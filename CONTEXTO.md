# CONTEXTO — cómo se llegó hasta aquí

Este documento resume el trabajo previo hecho en una conversación de chat, para
que se pueda retomar sin repetirlo. No es documentación de uso: para eso está
el README.

## Instalación de origen

Home Assistant en `homeassistant.local`, configuración en `/config`, con
paquetes activados:

```yaml
homeassistant:
  packages: !include_dir_named packages
```

Los emisores IR son **blasters WiFi Tuya** integrados con el fork
**xZetsubou/hass-localtuya**, que los expone como entidades `remote` (DP 201
para enviar y aprender, DP 202 para recibir). Los códigos aprendidos viven en
`/config/.storage/localtuya_remotes_codes`.

Emisores conocidos:

- `remote.dormitorio_alba_smart_ir_dormitorio_alba`
- `remote.dormitorio_principal_smart_ir_dormitorio_principal`
- `remote.aseo_smart_ir_aseo`
- `remote.cuarto_de_bano_ir_bano`

**Dato comprobado:** `remote.send_command` con `device:` + `command:` encuentra
el comando aunque lo hubiera aprendido otro emisor. No hace falta duplicar los
códigos por emisor. Se verificó contando apariciones en el almacén: dos
calefactores en habitaciones distintas funcionan con un único bloque guardado.

## Formato de los códigos

El base64 de LocalTuya **no está comprimido**. Son duraciones de pulso en
microsegundos, enteros de 16 bits little-endian, alternando marca y hueco.

Para decodificar:

```python
import base64, struct
raw = base64.b64decode(codigo)
pulsos = list(struct.unpack('<%dH' % (len(raw)//2), raw))
```

## Protocolo 1 — Mitsubishi Electric (mando C63M)

Tramas de **14 bytes, 112 bits**, bit menos significativo primero.
Cabecera 3430/1684 µs. Marca 430 µs. Hueco largo 1300 = 1, corto 430 = 0.
Cierre con marca y hueco de 30000 µs.

```
23 CB 26 01 00 PP 03 TT 00 00 00 00 00 CC
                  ^^    ^^                ^^
```

- `PP` byte 5: **`0x24` encendido, `0x20` apagado**. El bit de potencia es
  el `0x04`. Esto se dedujo mal al principio (se supuso `0x04` para apagado) y
  se corrigió al aparecer una captura real del botón de apagado.
- `03` byte 6: modo frío. Los demás modos no se llegaron a grabar.
- `TT` byte 7: **temperatura = `0x9F - grados`**. Rango 16-31 °C, o sea
  `0x8F` a `0x80`.
- `CC` byte 13: **suma de los trece anteriores, módulo 256**.

La fórmula se validó contra trece capturas reales sin una sola excepción, lo
que permitió regenerar los códigos que el emisor grabó mal.

**Vicio conocido del emisor:** trunca capturas por el final, dejándolas en 109
bits en lugar de 112 — se come justo el checksum. Pasó repetidamente. Cualquier
código nuevo hay que validarlo antes de darlo por bueno.

Comandos guardados bajo el subdispositivo `AA_ME`:
`apagado`, `frio_16_auto` … `frio_31_auto`.

## Protocolo 2 — Orbegozo lámpara ventilador

Tramas de **11 bits**, sin cabecera larga, repetidas mientras se pulsa.
Bit 1 = marca 1247 µs + hueco 378. Bit 0 = marca 473 + hueco 1247.
Cierre con marca 473 y hueco de 7952 µs.

Estructura: 5 bits de dirección (`11000`, los microinterruptores del aparato)
y 6 bits de función.

| Función | 6 bits | Comando guardado |
|---|---|---|
| ventilador mín | `100001` | `ventilador min` |
| luz off | `010000` | `luz off` |
| ventilador off | `001000` | `ventilador off` |
| luz on | `000100` | `luz on` |
| ventilador med | `000010` | `ventilador med` |
| ventilador máx | `000000` | `ventilador max` |

**Dos rarezas confirmadas empíricamente**, no son fallos de captura:

1. `ventilador min` activa dos bits, no uno. Reproducido en tres sesiones de
   grabación independientes.
2. `ventilador max` es todo ceros, que durante un tiempo se confundió con una
   trama de "botón soltado". **Se probó enviándolo y el ventilador acelera**,
   así que es su código real.

Los seis comandos están verificados enviándolos uno a uno contra el aparato.

Subdispositivo: `Lámpara_Ventilador` (con tilde).

## Protocolo 3 — Cecotec (calefactores de baño)

NEC estándar. Dirección `0x80`/`0x7F`.
Comandos: `on_off` = `0x1A`, `nivel_I` = `0x04`, `nivel_II` = `0x06`,
`nivel_III` = `0x0A`. Los cuatro verificados dos veces.
Al ser NEC, se pueden sintetizar otros botones sin grabarlos.

Subdispositivo: `ir_cecotec`. Ya funcionando con entidades `fan` de plantilla.

## Estado del sistema

**Funcionando:**

- Calefactores Cecotec, dos entidades `fan` de plantilla más un script
  compartido `cecotec_send` que recibe `remote_entity` y `comando`.
- Paquete `packages/mitsubishi_climate.yaml`, dos entidades
  `climate_template` (fork litinoveweedle) para los aires de los dormitorios.
  Solo modo frío y apagado, que es lo único de lo que hay códigos.

**Pendiente:**

- Esta integración, sin instalar todavía.
- Borrar `packages/lampara_ventilador.yaml` al instalarla, o habrá entidades
  duplicadas. Ese paquete fue el intento previo con plantillas; se abandonó
  porque las entidades de plantilla no se agrupan como dispositivo.
- Grabar los códigos que faltan del Mitsubishi: calor, seco, ventilador,
  velocidades y lamas. Con la fórmula del byte 7 y el checksum, en cuanto se
  capture un código de calor se pueden generar todas sus temperaturas sin
  grabarlas una a una.

**Recomendado:** copia de `/config/.storage/localtuya_remotes_codes` fuera de
`.storage`. Ese fichero ya se comió los códigos dos veces al editarlo con Home
Assistant en marcha; se reescribe al cerrar y pisa los cambios.

## Decisiones de diseño de la integración

- **Un solo dispositivo.** Luz y ventilador comparten `DeviceInfo` con
  `identifiers={(DOMAIN, entry.entry_id)}`. Ese fue el motivo de escribir la
  integración: con plantillas no se consigue.
- **Estado asumido.** El aparato no informa de nada. `OrbegozoController` es la
  única fuente de verdad y las entidades usan `RestoreEntity` para sobrevivir a
  los reinicios.
- **El interruptor maestro no manda infrarrojos.** Al recibir tensión la lámpara
  arranca con la luz encendida y el ventilador parado, de fábrica. Cuando cambia
  el interruptor solo se refleja ese hecho.
- **Apagar la luz al encender solo el ventilador** está atado a que la
  integración *haya tenido que dar corriente ella misma*, no a encender el
  ventilador en general. Si el interruptor ya estaba encendido, la luz se
  respeta tal como estuviera.
- **Todo parametrizado por interfaz**, incluidos los seis nombres de comando,
  para no tocar Python si algo se renombra en el emisor.

## Qué falta por hacer

- [ ] Publicar el repositorio y probar la instalación por HACS.
- [ ] Instalarla y dar de alta el dispositivo.
- [ ] Retirar el paquete de plantillas.
- [ ] Renombrar `fan.ventilador_salon` si quedó del paquete anterior: se llamó
      "Salon" por error estando en el dormitorio.
- [ ] Verificar el retardo `MASTER_BOOT_DELAY` de 1,5 s, valor estimado.
