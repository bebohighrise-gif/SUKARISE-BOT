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

No se puede eliminar ninguna de esas restricciones solo con un cambio del bot. Las acciones no soportadas no se anuncian como disponibles en ayuda y el adaptador devuelve errores explícitos en vez de informar éxito.

## Refactorización adicional

- Los comandos de inbox (`!sub`, `!unsub`, `!invite`, `!dm`, `!auto`, `!stopauto` y consultas privadas) se bloquean en `on_chat`/`on_whisper` antes de ejecutar efectos; el aviso se envía por whisper y el flujo DM vuelve a comprobar suscripción y rol.
- `SukariseCompat.send_message` acepta los metadatos heredados de invitación solo para mantener el fallback de texto, pero la llamada real al SDK se limita a `send_message(conversation_id, content)`, que es la firma soportada.
- Se inicializa el reloj de uptime, se corrigen `JAIL_USERS`/`FOLLOW_TARGET` en el manejador DM y se normalizan conversaciones persistidas como objetos `{id, username}`.
- La ayuda filtra los comandos de emote según `emotes_enabled`; `bold_msg` elimina marcas Markdown que el chat no renderiza como formato nativo.

## Comprobaciones

La suite verifica seis pruebas con Python 3.13 y el SDK fijado en `requirements.txt`: traducciones de transporte, rechazo de APIs no soportadas, ayuda segmentada por rol en sala/DM, permisos y solicitudes nativas de moderación en sala, permisos y solicitudes nativas de moderación en DM y VIP por propina exacta de 500. También se compila `main.py` y el módulo de pruebas con `py_compile`.
