# Migración de Fiesta a Sukarise

Esta versión adapta el bot Fiesta recibido al SDK oficial `sukarisebot` (Python 3.13+). Conserva los nombres y las respuestas de los comandos donde existe una operación equivalente y mantiene los manejadores originales de sala y DM. El transporte usa las llamadas oficiales de `BotAPI`; no se agregan métodos ficticios para cubrir capacidades que el servidor no ofrece.

## Adaptaciones y correcciones

- Los comandos de sala usan `@command`/handlers y el cliente `BotAPI` del SDK.
- Chat, whispers, conversaciones DM, reacciones, inventario, vestuario, propinas y teleport se traducen a las operaciones documentadas por Sukarise.
- Moderación de kick, ban, unban y mute se realiza con llamadas nativas. `!unmute` usa `unban`, que Sukarise documenta también para retirar silencios. Moderadores autorizados pueden usar kick, ban, unban, mute y unmute tanto en sala como en DM.
- Se corrigieron los caminos de DM que llamaban helpers de ban/silencio inexistentes; ahora invocan el SDK, registran la expiración local y reportan errores si el servidor rechaza la acción.
- `!help` entrega el bloque general con filtro normal/VIP y un segundo bloque solo a staff. Administradores no reciben comandos exclusivos del propietario; propietario sí recibe los suyos. Sala y DM conservan su canal de respuesta.
- El VIP automático requiere exactamente 500 de oro. La plantilla incluye zonas VIP, directivo y DJ por defecto; no define jail, spawn ni zonas prohibidas. La cárcel se crea al primer uso.
- `requirements.txt` fija la revisión del SDK probada por esta migración. El token y el estado personal permanecen fuera del repositorio.

## Funciones que no tienen equivalente real

| Función | Motivo y tratamiento |
|---|---|
| Canal/acciones de voz | El SDK/servidor no expone acciones de voz. No se anuncian en `!help`; al invocarse, el adaptador no comunica éxito. |
| Mover a un usuario a otra sala | No existe una operación equivalente en BotAPI. |
| Cambiar privilegios nativos | El servidor rechaza siempre esa operación. Las listas internas del bot no conceden permisos nativos. |
| Detener un emote ya iniciado | No hay acción SDK de stop-emote; solo se puede cancelar el bucle local de repeticiones. |
| Emotes emparejados sincronizados | No hay acción combinada; solo se pueden solicitar emotes individuales. |
| Perfil externo/fuera de sala | El SDK no expone el endpoint de perfiles de Highrise; las consultas se limitan al roster disponible. |
| DM grupales | Las conversaciones son individuales; el bot no puede convertirlas en grupos. |

No hay una corrección local que habilite estas funciones: requieren soporte del servidor. Las rutas incompatibles fallan o informan su limitación en vez de afirmar que se completaron.

## Configuración y datos

Crea `config.json` a partir de `config.example.json`, define los IDs de administración y guarda las credenciales del SDK mediante variables de entorno. No se versionan `config.json`, logs ni datos locales de usuarios. `data/.gitkeep` solo conserva el directorio vacío.

## Verificación

La suite automatizada usa el `Harness` del SDK e incluye: traducciones de compatibilidad, rechazo de capacidades no soportadas, filtro de ayuda normal/VIP/admin/propietario y entrega en sala/DM, cinco operaciones de moderación desde sala y DM, y umbral VIP exacto de 500 de oro. Ejecuta `python -m pytest -q`.

## Fuentes

- [Repositorio oficial del SDK](https://github.com/fluxuscode/sukarise-bot-sdk)
- [Inicio rápido](https://github.com/fluxuscode/sukarise-bot-sdk/blob/main/docs/en/quickstart.md)
- [Referencia de BotAPI](https://github.com/fluxuscode/sukarise-bot-sdk/blob/main/docs/en/api.md)
- [Handlers](https://github.com/fluxuscode/sukarise-bot-sdk/blob/main/docs/en/handlers.md)
