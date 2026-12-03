# Fiesta — bot para Sukarise

Migración del bot Fiesta al SDK oficial [SukaRise Bot SDK](https://github.com/fluxuscode/sukarise-bot-sdk). Conserva los nombres y respuestas existentes de los comandos, con las adaptaciones necesarias al transporte y a las capacidades reales del SDK.

## Requisitos e instalación

Se requiere Python 3.13 o posterior, un bot creado en Sukarise y una cuenta con PREMIUM activo. Añade el bot como diseñador de la sala; para kick, ban, mute, teleport y otras acciones que lo requieran, dale también permisos de moderador en la sala.

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

El repositorio incluye `config.json` sin secretos. Puedes poner el token en un archivo privado o usar `SUKARISEBOT_TOKEN`, junto con `room_id` y los IDs del propietario/administradores/moderadores; ajusta las zonas si hace falta. Si proporcionas argumentos al SDK o variables de entorno, estos tienen prioridad. No hagas commit de un token real: si un token llegó a estar versionado, revócalo y genera uno nuevo, porque eliminarlo del archivo actual no borra el historial.

Opcionalmente, puedes sobrescribir token y sala con variables de entorno:

```bash
export SUKARISEBOT_TOKEN="srbot_..."
export SUKARISEBOT_ROOM_ID="room-..."
python -m sukarisebot main:Bot
```

En PowerShell (también opcional):

```powershell
$env:SUKARISEBOT_TOKEN = "srbot_..."
$env:SUKARISEBOT_ROOM_ID = "room-..."
python -m sukarisebot main:Bot
```

También puedes iniciar el bot directamente desde el archivo principal:

```bash
python main.py
```

Si usas `!room`, mantén actualizado `room_id` dentro de `config.json` y ejecuta el proceso bajo un supervisor que lo vuelva a iniciar al terminar. No compartas el token en registros ni capturas; si alguna vez lo guardas en un commit, considera revocarlo y generar otro.

## Ayuda y permisos

`!help` conserva el flujo de respuesta privada y filtra por rol de forma acumulativa: el usuario normal ve solo comandos generales; el VIP ve generales + VIP; el moderador ve generales + VIP + moderación; el administrador ve todo lo anterior + administración; y el propietario ve todo, incluidos sus comandos exclusivos. La ayuda principal no lista emotes ni comandos de bandeja de entrada. Los comandos DM (`!sub`, `!unsub`, `!invite`, `!dm`, `!auto`, `!stopauto` y consultas privadas) tienen su propia ayuda al escribir `!help` por DM, donde vuelven a validar suscripción y rol.

Los mensajes de ayuda se mantienen por debajo del límite de 500 caracteres. Los emotes se consultan aparte con `!help interaction` cuando están habilitados. La suite verifica el filtrado por rol, el envío en sala y DM y el uso de comandos de moderación por moderadores.

## Configuración de zonas y VIP

La plantilla incluye valores predeterminados para las zonas VIP, directivo y DJ. No precarga cárcel, spawn ni zonas prohibidas. Un VIP se concede automáticamente al recibir exactamente 500 de oro; una cantidad distinta no lo activa. La cárcel se crea automáticamente en la primera utilización del comando, en lugar de quedar precargada en la plantilla.

## Pruebas

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Las pruebas utilizan el `Harness` del SDK y no conectan con Sukarise ni requieren un token real. La suite completa requiere Python 3.13; con Python 3.12 se puede validar sintaxis y JSON, pero el SDK fijado no permite importar toda la suite.

## Límites del SDK/servidor

No se pueden habilitar por código acciones de voz, traslado de una persona a otra sala, cambio de privilegios nativos ni una operación sincronizada de emotes emparejados. El servidor rechaza los cambios de privilegios aunque el SDK exponga una llamada; no se presentan como operaciones exitosas. El SDK tampoco ofrece la operación para detener un emote ya iniciado ni el endpoint externo de perfiles de Highrise. Los mensajes directos son conversaciones individuales, no grupales.

El código deja esos límites explícitos: las capacidades inexistentes no se exponen como métodos del adaptador y la ayuda no anuncia funciones no disponibles. Consulta [`MIGRATION.md`](MIGRATION.md) y [`AUDITORIA-SUKARISE.md`](AUDITORIA-SUKARISE.md) para el detalle y las mitigaciones aplicables.


## Capacidades SDK y permisos

Se exponen capacidades adicionales reales mediante comandos protegidos: `!walk` y `!sit` requieren administrador o propietario; `!privileges @usuario`, `!dmbulk` y `!gold` requieren administrador o propietario; `!buy`, `!channel` y `!leaveconv` quedan exclusivamente para el propietario. Estos comandos usan `move_to`, `sit_on`, `privileges`, `send_bulk_message`, `gold`, `buy_item`, `channel` y `leave_conversation`. El SDK documenta que `set_privileges` siempre es rechazado por Sukarise, por lo que no se ofrece como comando falso.

## Cierre de auditoría

`!invite` funciona únicamente por DM y envía un enlace de sala como texto; no se simula una invitación nativa inexistente. Se retiraron handlers públicos duplicados, ramas inalcanzables, comandos de voz y `!give`, al no existir una operación compatible o una respuesta útil en el SDK fijado. También se corrigió la lectura de outfits, la validación de roles en consultas privadas y el direccionamiento de emotes mediante `target_user_id` real del SDK.

## Movimiento y ruta del bot

El propietario marca la ruta escribiendo únicamente `!aquí` (también se acepta `!aqui`) mientras está de pie en cada posición. Cada uso guarda las coordenadas `x, y, z` al final de la ruta; no lleva nombre ni argumentos. Los puntos se guardan en `data/walk_route.json`, separados de `config.json`.

El propietario o un administrador puede iniciar la ruta con `!ruta iniciar` o `!cambiar`; el bot usa la operación real `move_to` del SDK y camina por los puntos en el orden guardado, avanzando al siguiente cada cinco minutos. `!ruta parar`, `!pararuta` o `!nocaminar` cancela la tarea sin borrar los puntos. `!ruta` muestra el estado actual.

Para sentar al bot, el propietario o un administrador puede situarse en el asiento deseado y escribir `!sentar` (o `!sit`), o conservar la forma técnica `!sit <entity_id> <anchor_ix>`. El SDK solo permite sentarse en un `AnchorPosition` de un mueble; no existe un asiento definido únicamente por coordenadas libres.
