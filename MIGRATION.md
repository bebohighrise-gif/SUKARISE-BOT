# Migración de Fiesta a Sukarise

La fuente de referencia de solo lectura fue [`bebohighrise-gif/Bot-Hoster/templates/fiesta`](https://github.com/bebohighrise-gif/Bot-Hoster/tree/main/templates/fiesta). Se conservaron las funciones sociales y de sala que tienen un equivalente documentado en `fluxuscode/sukarise-bot-sdk`, y se reescribió su estructura alrededor de `Bot`, `@command`, `@every`, handlers `on_...`, `BotAPI` y `JsonStore`.

## Funciones conservadas y adaptadas

| Comportamiento de Fiesta | Implementación Sukarise |
|---|---|
| Bienvenida, actividad y perfiles | `on_user_join`, `on_user_leave`, `on_chat` y `JsonStore` |
| Ayuda, consultas, roles y lista en línea | Comandos `@command`, `bot.owner_id` y `bot.room` |
| Reacciones de corazón y registro de corazones recibidos | `api.react` y `on_reaction` |
| Modos de propina y VIP | `on_tip`, `CurrencyItem`, perfiles propios de Fiesta; `api.tip` reservado al propietario |
| Kick, ban, unban y mute | `api.kick`, `api.ban`, `api.unban` y `api.mute` |
| Cárcel, traer, teleport y seguimiento | `api.teleport_user`, `api.move_to` y `on_user_move`; cárcel opcional por coordenadas |
| Atuendo e inventario | `api.outfit_of`, `api.wear` y `api.inventory` |
| Saludos periódicos | `@every(300)` |
| Respuestas básicas a mensajes directos | `on_message`, `api.messages` y `api.send_message` |
| Bebidas y juegos | Economía virtual local persistida con `JsonStore`; no representa moneda del juego |

## Retirado por incompatibilidad o falta de equivalente

Se retiraron los handlers, comandos y dependencias específicos de `highrise-bot-sdk`: `BaseBot`, `self.highrise.*`, `highrise.models`, recuperación manual de conexión, eventos de voz, invitaciones y suscripciones del hoster, operaciones de consola, flags para eliminar/reiniciar instancias, tareas de runtime de Bot Hoster, sus clientes externos, teletransporte de grupo y ciclos/emotes dobles propios de la plantilla. El SDK de Sukarise administra conexión y reconexión y expone un conjunto distinto de eventos y acciones; no se añadieron métodos simulados para cubrir lo que no ofrece.

La plantilla original contenía `config.json` y datos de ejecución. No se copiaron posibles credenciales, identificadores personales ni historiales. Este proyecto configura tokens e IDs mediante variables de entorno y genera su propio archivo local de perfiles, ignorado por Git.
