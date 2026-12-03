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
- La ayuda principal filtra por rol y no lista emotes; `!help interaction` los muestra solo cuando `emotes_enabled` está activo. `bold_msg` elimina marcas Markdown que el chat no renderiza como formato nativo.

## Matriz de cobertura del prompt original

1. **Chat público, DM y roles — cubierto.** `on_chat` y `on_whisper` bloquean los comandos de inbox antes de ejecutar lógica pública; `on_message` valida suscripción y cada comando privado aplica su rol efectivo. Las consultas privadas responden por `send_message` al `conversation_id` correspondiente.
2. **Bienvenidas múltiples con emojis — cubierto.** `on_user_join` selecciona aleatoriamente una de cinco bienvenidas distintas, todas con emojis, y las envía por whisper con reintentos.
3. **Colores del chat — cubierto.** El SDK no ofrece un formato nativo de color para `BotAPI.chat`; `SukariseCompat.chat` elimina etiquetas `<#...>` y las respuestas también dejaron de generarlas.
4. **Owner y administración — cubierto.** Las comprobaciones `OWNER_ID`, administrador y moderador se mantienen en los handlers; `get_staff_help_for_user` lista los controles administrativos y los exclusivos del propietario.
5. **Emotes y `help` — cubierto.** `get_user_help` solo inserta comandos de emote si `EMOTES_ENABLED` está activo; además, `handle_command` rechaza esos comandos cuando están deshabilitados.
6. **Comandos rotos o sin respuesta — cubierto en la implementación revisada.** Se eliminaron `!trackme`, `!TPus`, `!give`, comandos de voz, `move_user_to_room`, `join_conversation`, tipos de mensaje heredados y stubs de voz/privilegios. Las ramas inalcanzables posteriores a `!room` y `!test` también fueron retiradas.
7. **SDK real — cubierto.** El adaptador usa las APIs reales fijadas (`chat`, `whisper`, `teleport_user`, `emote`, `react`, moderación, inventario, outfit, wallet, conversaciones y `send_message`); las interacciones usan `target_user_id` y no inventan emotes sincronizados.

## Comprobaciones

La suite de regresión con Python 3.13 y el SDK fijado en `requirements.txt` cubre transporte, separación sala/DM, ayuda segmentada por rol, moderación, VIP por propina exacta, emotes y rutas de comandos. También se compilan `main.py` y los módulos de prueba con `py_compile`.

## Cierre de la segunda pasada

- Se eliminó el handler público duplicado de `!invite`; las invitaciones se procesan únicamente por DM y se envían como texto con enlace `https://high.rs/room?id=...`, porque el SDK fijado no ofrece un tipo nativo `invite`.
- Se eliminaron ramas inalcanzables posteriores a `!room` y `!test`, el método no soportado de traslado entre salas y los handlers muertos de voz/`!give`.
- Se corrigieron las conversaciones persistidas como `{id, username}`, la lectura de outfits mediante `.outfit` y las comprobaciones de rol para `!outfit` y `!wallet` por DM.
- Cuando `emotes_enabled` es falso, los comandos de emote y `!help interaction` ya no ejecutan ni anuncian acciones de emote.
- Las interacciones usan `target_user_id` real del SDK para dirigir el emote del bot; ya no se finge que el usuario objetivo ejecuta un segundo emote.
- Se actualizó `!help` para listar los controles de propietario implementados (`!delpoint`, zonas, spawn y restricciones `!x`/`!y`).
- `SukariseCompat.chat` elimina etiquetas `<#...>` no renderizadas por el chat real; se conservaron cinco bienvenidas variadas con emojis.

La validación disponible en este entorno es sintaxis, JSON y diff. La suite completa de pytest requiere Python 3.13, mientras que el entorno de auditoría solo dispone de Python 3.12.

## Capacidades SDK expuestas en comandos

La segunda ampliación no inventa operaciones: añade comandos sobre métodos reales del SDK y aplica permisos antes de llamar a la API:

- `!walk x y z [dirección]` y `!sit entity_id anchor_ix`: administrador o propietario; usan `move_to` y `sit_on`.
- `!privileges @usuario`: administrador o propietario; consulta derechos nativos con `privileges`.
- `!buy item_id`, `!channel mensaje` y `!leaveconv conversation_id`: únicamente propietario; usan `buy_item`, `channel` y `leave_conversation`.
- `!dmbulk mensaje` y `!gold`: administrador o propietario; usan `send_bulk_message` y `gold`.
- Los eventos reales `on_reaction`, `on_channel`, `on_moderate` y `on_error` también están implementados.
- `!sentar`/`!sit`: administrador o propietario; `!sentar` toma el `AnchorPosition` del asiento donde está el ejecutor y llama a `sit_on`.
- `!aquí` sin argumentos, `!ruta iniciar`/`!cambiar` y `!ruta parar`/`!nocaminar`: el propietario marca puntos de suelo en orden y propietario/admin controla una tarea que llama a `move_to` cada 300 segundos. La ruta se persiste en `data/walk_route.json`.

`set_privileges` no se expone como comando porque la propia documentación del SDK confirma que Sukarise lo rechaza siempre; ofrecerlo como función ejecutable produciría un comando roto, contrario al prompt.
