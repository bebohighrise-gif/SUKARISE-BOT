# Fiesta — bot para Sukarise

Migración del bot Fiesta al SDK oficial [SukaRise Bot SDK](https://github.com/fluxuscode/sukarise-bot-sdk). Conserva los nombres y respuestas existentes de los comandos, con las adaptaciones necesarias al transporte y a las capacidades reales del SDK.

## Requisitos e instalación

Se requiere Python 3.13 o posterior, un bot creado en Sukarise y una cuenta con PREMIUM activo. Añade el bot como diseñador de la sala; para kick, ban, mute, teleport y otras acciones que lo requieran, dale también permisos de moderador en la sala.

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

El repositorio incluye `config.json` con valores de ejemplo. Puedes poner el token en el campo `token`, junto con `room_id` y los IDs del propietario/administradores/moderadores; ajusta las zonas si hace falta. El token y la sala de `config.json` se usan como fallback. Si proporcionas argumentos al SDK o variables de entorno, estos tienen prioridad. Aunque el repositorio sea privado, no hagas commit de un token real: colaboradores autorizados pueden verlo y el secreto permanece en el historial de Git. Para mayor seguridad, usa un archivo privado del alojamiento o variables de entorno.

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

`!help` conserva el flujo de respuesta privada. El primer mensaje muestra comandos generales; a los usuarios normales no se les muestran comandos VIP. Los VIP reciben los comandos generales y los VIP. Moderadores, administradores y propietario reciben además un segundo mensaje de staff. Ese segundo mensaje distingue moderación, administración y acciones exclusivas del propietario. En DM se envían los mismos bloques a la conversación individual.

Los mensajes de ayuda se mantienen por debajo del límite de 500 caracteres. La suite verifica el filtrado por rol, el envío en sala y DM y el uso de comandos de moderación por moderadores.

## Configuración de zonas y VIP

La plantilla incluye valores predeterminados para las zonas VIP, directivo y DJ. No precarga cárcel, spawn ni zonas prohibidas. Un VIP se concede automáticamente al recibir exactamente 500 de oro; una cantidad distinta no lo activa. La cárcel se crea automáticamente en la primera utilización del comando, en lugar de quedar precargada en la plantilla.

## Pruebas

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Las pruebas utilizan el `Harness` del SDK y no conectan con Sukarise ni requieren un token real.

## Límites del SDK/servidor

No se pueden habilitar por código acciones de voz, traslado de una persona a otra sala, cambio de privilegios nativos ni una operación sincronizada de emotes emparejados. El servidor rechaza los cambios de privilegios aunque el SDK exponga una llamada; no se presentan como operaciones exitosas. El SDK tampoco ofrece la operación para detener un emote ya iniciado ni el endpoint externo de perfiles de Highrise. Los mensajes directos son conversaciones individuales, no grupales.

El código deja esos límites explícitos y la ayuda no anuncia las funciones de voz no disponibles. Consulta [`MIGRATION.md`](MIGRATION.md) y [`AUDITORIA-SUKARISE.md`](AUDITORIA-SUKARISE.md) para el detalle y las mitigaciones aplicables.
