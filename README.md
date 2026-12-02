# Fiesta para Sukarise

Adaptación de la plantilla `templates/fiesta` de **Bot Hoster** al SDK oficial [SukaRise Bot SDK](https://github.com/fluxuscode/sukarise-bot-sdk). Mantiene su orientación social en español, bienvenida, perfiles, corazones, roles Fiesta, minijuegos con saldo virtual, moderación, movimiento y anuncios. La implementación usa únicamente la API y los handlers documentados por Sukarise.

## Requisitos e instalación

Se requiere Python 3.13 o posterior, una cuenta Sukarise con PREMIUM activa y un bot creado en el panel de Sukarise. Añade el bot como diseñador de la sala; dale también permiso de moderador si usarás moderación, arrestos, teletransporte de visitantes o `!bring`.

```bash
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Exporta las credenciales sin guardarlas en el repositorio:

```bash
export SUKARISEBOT_TOKEN="srbot_..."
export SUKARISEBOT_ROOM_ID="room-..."
# Opcionales: IDs separados por comas
export FIESTA_ADMIN_IDS="id-admin-1,id-admin-2"
export FIESTA_MODERATOR_IDS="id-mod-1"
# Punto de arresto opcional: usa coordenadas de suelo válidas para tu sala
export FIESTA_JAIL_POINT="15,0,15"
# Oro mínimo recibido para dar VIP automático (predeterminado: 100)
export FIESTA_VIP_TIP_GOLD="100"
python main.py
```

En Windows PowerShell, usa `$env:SUKARISEBOT_TOKEN = "srbot_..."` y `$env:SUKARISEBOT_ROOM_ID = "room-..."`. La URL del gateway se puede cambiar con `SUKARISEBOT_URL` según las instrucciones del SDK.

## Pruebas

Instala las dependencias de desarrollo con `python -m pip install -r requirements-dev.txt` y ejecuta `pytest -q`. La suite usa el `Harness` oficial del SDK, por lo que no abre una conexión ni necesita un token real.

Los perfiles persistentes se guardan en `data/fiesta_profiles.json`, creado durante la ejecución. No se incluyen tokens, IDs de administración ni datos personales importados desde Bot Hoster.

## Comandos

Los comandos de sala funcionan con el prefijo `!` y aceptan aliases en español. El SDK gestiona el registro, la respuesta por chat o susurro y los cooldowns.

- **Sociales:** `!help`, `!info`, `!role`, `!online`, `!stats`, `!myid`, `!heart [usuario]`, `!heartall`, `!emote ID [usuario]`.
- **Juegos locales:** `!balance`, `!daily`, `!menu`, `!trago [bebida]`, `!coinflip cantidad`, `!leaderboard`. Las chispas no son moneda del juego ni se pueden transferir o canjear.
- **Gestión de Fiesta:** `!vip usuario`, `!unvip usuario`, `!say texto`, `!shutdown`.
- **Moderación:** `!kick usuario`, `!ban usuario [segundos]`, `!unban USER_ID`, `!mute usuario [segundos]`, `!jail usuario`, `!unjail usuario`. Requiere permiso de moderador en la sala y, para usar comandos, un ID en `FIESTA_ADMIN_IDS` o `FIESTA_MODERATOR_IDS`, o ser propietario de la sala. El punto de arresto requiere `FIESTA_JAIL_POINT`.
- **Movimiento:** `!goto usuario`, `!bring usuario`, `!tele usuario x y z`, `!follow usuario`, `!unfollow`. Está limitado al equipo de Fiesta y a las capacidades de Sukarise.
- **Cuenta del bot:** `!wallet`, `!tip usuario gold_bar_1`, `!inventory` están limitados al propietario de la sala. `!tip` envía oro real del bot en el juego.
- **Apariencia:** `!copyoutfit` (solo propietario) copia el atuendo del propietario al bot, si las reglas del servidor lo permiten.

Al recibir una propina de oro el bot agradece al remitente y asigna VIP si la cantidad alcanza el umbral configurado. Las chispas son una economía interna sin valor real.

## Diferencias de plataforma

No se trasladaron comandos de voz, controles internos de Bot Hoster, solicitudes de eliminación/reinicio del hoster, herramientas de consola, teleport de grupo, emotes emparejados específicos de Highrise ni integraciones externas del runtime. Sukarise no expone esos equivalentes en el SDK. La lista completa de decisiones está en [`MIGRATION.md`](MIGRATION.md).

## Referencia

La adaptación se apoya en la API pública del SDK `sukarisebot` 0.3.0. Consulta su [inicio rápido](https://github.com/fluxuscode/sukarise-bot-sdk/blob/main/docs/en/quickstart.md), [handlers](https://github.com/fluxuscode/sukarise-bot-sdk/blob/main/docs/en/handlers.md), [referencia de BotAPI](https://github.com/fluxuscode/sukarise-bot-sdk/blob/main/docs/en/api.md) y [comandos y temporizadores](https://github.com/fluxuscode/sukarise-bot-sdk/blob/main/docs/en/commands.md).
