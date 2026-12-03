# Auditoría de compatibilidad con Sukarise

La versión conserva el código y las respuestas del bot Fiesta y adapta su comunicación a `sukarisebot` 0.3.0. Las solicitudes se ejercitan mediante el `Harness` oficial, sin conectar al servicio real.

## Compatibilidad y soluciones aplicadas

- Chat y mensajes privados: `BotAPI.chat`, `whisper`, conversaciones, mensajes y `send_message`.
- Sala y posiciones: roster mantenido por el SDK, reacciones, emotes individuales y `teleport_user`.
- Moderación: `kick`, `ban`, `unban` y `mute`. El servidor usa `unban` también para levantar silencios; por ello `!unmute` conserva el nombre y llama esa operación.
- Se corrigieron las comprobaciones de rol para que los moderadores autorizados puedan usar kick, ban, unban, mute y unmute desde sala y DM. Los handlers DM ya no llaman `ban_user`/`mute_user` inexistentes: usan llamadas reales del SDK, mantienen estado local de expiración y manejan rechazos.
- Ayuda: normal recibe únicamente comandos generales; VIP recibe generales más VIP; moderador recibe comandos de moderación; admin ve comandos compartidos de administración; propietario recibe adicionalmente el subbloque propietario. Cada mensaje se valida por debajo de 500 caracteres. La ruta DM usa la conversación individual.
- La propina exacta de 500 de oro concede VIP. Los valores predeterminados de configuración son VIP `(16.0, 17.0, 19.0)`, DJ `(15.5, 16.0, 2.5)` y directivo `(5.0, 17.5, 4.5)`. No se precargan jail, spawn ni zonas prohibidas; jail se crea al primer uso.

## Limitaciones confirmadas

- Voz: no hay acciones de voz en SDK/servidor.
- Cambio de sala de un usuario: no existe método equivalente.
- Privilegios nativos: el servidor rechaza siempre cambios de privilegio; listas internas del bot no son roles nativos.
- Stop-emote: no existe operación del servidor para detener un emote ya iniciado.
- Emotes emparejados: no existe llamada sincronizada; se admiten emotes individuales.
- Perfiles externos: no está disponible el endpoint de perfiles fuera del roster de la sala.
- DM grupales: las conversaciones del SDK son individuales.

No se puede eliminar ninguna de esas restricciones solo con un cambio del bot. Las acciones no soportadas no se anuncian como disponibles en ayuda ni se exponen como métodos del adaptador.

## Refactorización adicional

- Los comandos de inbox (`!sub`, `!unsub`, `!invite`, `!dm`, `!auto`, `!stopauto` y consultas privadas) se bloquean en `on_chat`/`on_whisper` antes de ejecutar efectos; el aviso se envía por whisper y el flujo DM vuelve a comprobar suscripción y rol.
- `SukariseCompat.send_message` usa únicamente la firma real `send_message(conversation_id, content)`; no conserva metadatos heredados ni tipos de mensaje inventados.
- Se inicializa el reloj de uptime, se corrigen `JAIL_USERS`/`FOLLOW_TARGET` en el manejador DM y se normalizan conversaciones persistidas como objetos `{id, username}`.
- La ayuda filtra los comandos de emote según `emotes_enabled`; `bold_msg` elimina marcas Markdown que el chat no renderiza como formato nativo.

## Comprobaciones

La suite de regresión con Python 3.13 y el SDK fijado en `requirements.txt` cubre transporte, separación sala/DM, ayuda segmentada por rol, moderación, VIP por propina exacta, emotes y rutas de comandos. También se compilan `main.py` y los módulos de prueba con `py_compile`.

## Cierre de la segunda pasada

- Se eliminó el handler público duplicado de `!invite`; las invitaciones se procesan únicamente por DM y se envían como texto con enlace `https://high.rs/room?id=...`, porque el SDK fijado no ofrece un tipo nativo `invite`.
- Se eliminaron ramas inalcanzables posteriores a `!room` y `!test`, el método no soportado de traslado entre salas y los handlers muertos de voz/`!give`.
- Se corrigieron las conversaciones persistidas como `{id, username}`, la lectura de outfits mediante `.outfit` y las comprobaciones de rol para `!outfit` y `!wallet` por DM.
- Cuando `emotes_enabled` es falso, los comandos de emote y `!help interaction` ya no ejecutan ni anuncian acciones de emote.
- Las interacciones usan `target_user_id` real del SDK para dirigir el emote del bot; ya no se finge que el usuario objetivo ejecuta un segundo emote.
- Se actualizó `!help` para listar los controles de propietario implementados (`!delpoint`, zonas, spawn y restricciones `!x`/`!y`).
- `SukariseCompat.chat` elimina etiquetas `<#...>` no renderizadas por el chat real; se conservaron las bienvenidas y sus emojis.

La validación disponible en este entorno es sintaxis, JSON y diff. La suite completa de pytest requiere Python 3.13, mientras que el entorno de auditoría solo dispone de Python 3.12.
