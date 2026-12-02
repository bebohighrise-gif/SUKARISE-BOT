"""Fiesta: adaptación para SukaRise del bot social Fiesta de Bot Hoster.

La interacción usa exclusivamente el SDK ``sukarisebot``. El token se lee desde
SUKARISEBOT_TOKEN; no se guarda ningún secreto en el repositorio.
"""

from __future__ import annotations

import logging
import math
import os
import random
import time
from collections import defaultdict, deque
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from sukarisebot import (
    GOLD_BARS,
    AnchorPosition,
    Bot,
    Context,
    CurrencyItem,
    GoldBar,
    InvalidArgument,
    Item,
    JsonStore,
    JsonValue,
    Location,
    Phrases,
    Position,
    ResponseError,
    SessionMetadata,
    User,
    command,
    every,
)

LOG = logging.getLogger("fiesta")
STARTER_SPARKS = 50
DAILY_SPARKS = 25
ANTI_SPAM_MESSAGES = 6
ANTI_SPAM_WINDOW = 10.0
MUTE_SECONDS = 60
DRINKS: dict[str, int] = {
    "agua": 5,
    "cafe": 10,
    "limonada": 10,
    "horchata": 15,
    "mocktail": 20,
}


def _ids_from_env(name: str) -> frozenset[str]:
    """Lee IDs separados por comas; los valores se mantienen fuera del código."""
    return frozenset(part.strip() for part in os.getenv(name, "").split(",") if part.strip())


def _int_value(value: JsonValue, default: int = 0) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else default


def _change_profile(
    old: JsonValue,
    username: str,
    *,
    increments: dict[str, int] | None = None,
    updates: dict[str, JsonValue] | None = None,
) -> JsonValue:
    """Crea una actualización inmutable en términos de JsonStore.update."""
    record: dict[str, JsonValue] = dict(old) if isinstance(old, dict) else {}
    record.setdefault("sparks", STARTER_SPARKS)
    record["username"] = username
    for field, amount in (increments or {}).items():
        record[field] = _int_value(record.get(field), 0) + amount
    if updates:
        record.update(updates)
    return record


def _configured_jail() -> Position | None:
    """Lee un punto opcional X,Y,Z; no teletransporta a nadie si falta."""
    raw = os.getenv("FIESTA_JAIL_POINT", "").strip()
    if not raw:
        return None
    try:
        parts = [float(part.strip()) for part in raw.split(",")]
        if len(parts) != 3 or not all(math.isfinite(part) and abs(part) <= 1000 for part in parts):
            raise ValueError
        return Position(parts[0], parts[1], parts[2])
    except (TypeError, ValueError):
        LOG.warning("FIESTA_JAIL_POINT debe ser tres coordenadas finitas X,Y,Z dentro de ±1000.")
        return None


class FiestaBot(Bot):
    """Bot social Fiesta con comandos y handlers nativos del SDK Sukarise."""

    phrases = Phrases(
        owner_only="@{username}, {prefix}{command} está reservado al propietario de la sala.",
        cooldown="@{username}, espera {seconds} s antes de volver a usar {prefix}{command}.",
        help="Comandos: {commands}",
    )

    def __init__(self, store_path: str | Path = "data/fiesta_profiles.json") -> None:
        super().__init__()
        self.store = JsonStore(store_path)
        self.admin_ids = _ids_from_env("FIESTA_ADMIN_IDS")
        self.moderator_ids = _ids_from_env("FIESTA_MODERATOR_IDS")
        self._recent_chat: defaultdict[str, deque[float]] = defaultdict(deque)
        self._follow_target: str | None = None
        self._jail_point = _configured_jail()

    def _is_admin(self, user: User) -> bool:
        return self.is_owner(user) or user.id in self.admin_ids

    def _is_staff(self, user: User) -> bool:
        return self._is_admin(user) or user.id in self.moderator_ids

    async def _profile(self, user: User) -> dict[str, JsonValue]:
        value = await self.store.get(user.id)
        if not isinstance(value, dict) or value.get("username") != user.username or "sparks" not in value:
            value = await self.store.update(
                user.id,
                lambda old: _change_profile(old, user.username),
            )
        return cast(dict[str, JsonValue], value)

    async def _update_profile(
        self,
        user: User,
        *,
        increments: dict[str, int] | None = None,
        updates: dict[str, JsonValue] | None = None,
    ) -> JsonValue:
        return await self.store.update(
            user.id,
            lambda old: _change_profile(old, user.username, increments=increments, updates=updates),
        )

    @staticmethod
    def _error_message(error: ResponseError | InvalidArgument) -> str:
        return error.message if isinstance(error, ResponseError) else str(error)

    def _target(self, name: str | None) -> User | None:
        entry = None if name is None else self.room.find(name)
        return None if entry is None else entry.user

    @staticmethod
    def _money(profile: dict[str, JsonValue]) -> int:
        return max(0, _int_value(profile.get("sparks"), STARTER_SPARKS))

    @staticmethod
    def _date() -> str:
        return datetime.now(UTC).date().isoformat()

    async def on_start(self, session: SessionMetadata) -> None:
        LOG.info("Fiesta conectado a %s como %s", session.room_info.room_name, session.user_id)

    async def on_chat(self, user: User, message: str) -> None:
        await self._update_profile(user, increments={"messages": 1})
        if self._is_staff(user):
            return

        now = time.monotonic()
        recent = self._recent_chat[user.id]
        recent.append(now)
        while recent and now - recent[0] > ANTI_SPAM_WINDOW:
            recent.popleft()
        if len(recent) < ANTI_SPAM_MESSAGES:
            return

        recent.clear()
        try:
            await self.api.mute(user.id, MUTE_SECONDS)
        except ResponseError as error:
            LOG.info("No se pudo silenciar a %s por spam: %s", user.username, error.message)
            return
        await self.api.chat(f"@{user.username}, evita el spam; silencio de {MUTE_SECONDS} segundos.")

    async def on_user_join(self, user: User, position: Location) -> None:
        await self._update_profile(user, increments={"visits": 1})
        await self.api.chat(f"¡Bienvenido/a a Fiesta, @{user.username}! Usa !help para ver los comandos.")

    async def on_user_leave(self, user: User) -> None:
        await self._update_profile(
            user,
            updates={"last_seen": datetime.now(UTC).isoformat()},
        )
        self._recent_chat.pop(user.id, None)
        if self._follow_target == user.id:
            self._follow_target = None

    async def on_user_move(self, user: User, position: Location) -> None:
        profile = await self._profile(user)
        if profile.get("jailed") is True and self._jail_point is not None:
            outside_jail = isinstance(position, AnchorPosition)
            if isinstance(position, Position):
                outside_jail = math.dist(
                    (position.x, position.y, position.z),
                    (self._jail_point.x, self._jail_point.y, self._jail_point.z),
                ) > 3.0
            if outside_jail:
                try:
                    await self.api.teleport_user(user.id, self._jail_point)
                except ResponseError as error:
                    LOG.warning("No se pudo devolver a %s al punto de arresto: %s", user.username, error.message)
                return

        if isinstance(position, Position) and self._follow_target == user.id and self.session is not None and user.id != self.session.user_id:
            try:
                await self.api.move_to(position)
            except ResponseError as error:
                LOG.info("No se pudo seguir a %s: %s", user.username, error.message)

    async def on_reaction(self, user: User, reaction: str, receiver: User) -> None:
        if reaction == "heart":
            await self._update_profile(receiver, increments={"hearts_received": 1})

    async def on_tip(self, sender: User, receiver: User, item: Item | CurrencyItem) -> None:
        if self.session is None or receiver.id != self.session.user_id or not isinstance(item, CurrencyItem):
            return
        if item.type != "gold":
            return

        threshold = max(1, _env_int("FIESTA_VIP_TIP_GOLD", 100))
        updates: dict[str, JsonValue] = {"last_tip_gold": item.amount}
        if item.amount >= threshold:
            updates["vip"] = True
        await self._update_profile(sender, increments={"tips_gold": item.amount}, updates=updates)
        await self.api.chat(f"¡Gracias, @{sender.username}, por apoyar Fiesta con {item.amount} de oro!")
        if item.amount >= threshold:
            await self.api.whisper(sender.id, "¡Gracias por tu apoyo! Se activó tu rol VIP de Fiesta.")

    async def on_message(self, user_id: str, conversation_id: str, is_new_conversation: bool) -> None:
        messages = await self.api.messages(conversation_id)
        if not messages or messages[0].sender_id != user_id:
            return
        if is_new_conversation:
            await self.api.send_message(conversation_id, "¡Hola! Soy el bot de Fiesta. Escribe help para ver opciones.")
            return

        text = messages[0].content.strip().lower()
        if text in {"help", "ayuda", "!help", "!ayuda"}:
            answer = "En la sala: !help, !info, !role, !balance, !daily, !menu y !online."
        elif text in {"rules", "reglas"}:
            answer = "Respeta a los demás y evita el spam. Para comandos, escribe !help en la sala."
        elif text in {"balance", "saldo", "!balance"}:
            entry = self.room.get(user_id)
            name = entry.user.username if entry is not None else user_id
            profile = await self.store.get(user_id)
            balance = self._money(profile) if isinstance(profile, dict) else STARTER_SPARKS
            answer = f"Tu saldo Fiesta es de {balance} chispas, {name}."
        else:
            answer = "No reconocí esa consulta. Escribe help para ver las opciones."
        await self.api.send_message(conversation_id, answer)

    @command("help", aliases=("ayuda", "comandos"), cooldown=(2, 10.0), description="ver comandos de Fiesta")
    async def help_command(self, ctx: Context) -> None:
        await ctx.reply(
            "Fiesta · social: !info, !role, !online, !heart, !heartall, !emote. "
            "Juegos: !balance, !daily, !menu, !trago, !coinflip, !leaderboard. "
            "Moderación: !kick, !ban, !unban, !mute, !jail, !unjail. "
            "Gestión: !goto, !bring, !tele, !follow, !unfollow, !wallet, !inventory, !copyoutfit. "
            "Los comandos de gestión requieren permisos y algunos requieren ser moderador de la sala."
        )

    @command("info", aliases=("informacion", "about"), cooldown=(2, 15.0), description="ver tu perfil Fiesta")
    async def info(self, ctx: Context) -> None:
        profile = await self._profile(ctx.user)
        await ctx.reply(
            f"@{ctx.user.username} · visitas {_int_value(profile.get('visits'))} · "
            f"mensajes {_int_value(profile.get('messages'))} · corazones {_int_value(profile.get('hearts_received'))} · "
            f"chispas {self._money(profile)}."
        )

    @command("role", aliases=("rol", "rango"), cooldown=(2, 15.0), description="ver tu rol Fiesta")
    async def role(self, ctx: Context) -> None:
        profile = await self._profile(ctx.user)
        roles: list[str] = []
        if self.is_owner(ctx.user):
            roles.append("propietario de la sala")
        elif ctx.user.id in self.admin_ids:
            roles.append("administración Fiesta")
        elif ctx.user.id in self.moderator_ids:
            roles.append("moderación Fiesta")
        if profile.get("vip") is True:
            roles.append("VIP")
        await ctx.reply(f"@{ctx.user.username}: {', '.join(roles) if roles else 'visitante'}.")

    @command("online", aliases=("enlinea", "quien"), cooldown=(2, 15.0), description="ver quién está en la sala")
    async def online(self, ctx: Context) -> None:
        names = [entry.user.username for entry in self.room.users() if self.session is None or entry.user.id != self.session.user_id]
        if not names:
            await ctx.reply("No hay visitantes en la sala en este momento.")
            return
        visible = names[:18]
        suffix = f" y {len(names) - len(visible)} más" if len(names) > len(visible) else ""
        await ctx.reply(f"En línea ({len(names)}): {', '.join(visible)}{suffix}.")

    @command("stats", aliases=("estadisticas", "sala"), cooldown=(2, 20.0), description="estadísticas de Fiesta")
    async def stats(self, ctx: Context) -> None:
        profiles = await self.store.all()
        total_visits = sum(_int_value(item.get("visits")) for item in profiles.values() if isinstance(item, dict))
        visitors = sum(1 for entry in self.room.users() if self.session is None or entry.user.id != self.session.user_id)
        room_name = self.session.room_info.room_name if self.session is not None else "Fiesta"
        await ctx.reply(f"{room_name}: {visitors} visitantes conectados · {total_visits} entradas registradas · {len(profiles)} perfiles.")

    @command("myid", aliases=("id",), cooldown=(2, 30.0), description="mostrar tu ID de usuario")
    async def my_id(self, ctx: Context) -> None:
        await ctx.reply(f"Tu ID de Sukarise es {ctx.user.id}.")

    @command("heart", aliases=("corazon", "dar"), cooldown=(2, 15.0), description="enviar una reacción de corazón")
    async def heart(self, ctx: Context) -> None:
        target = self._target(ctx.arg(0)) if ctx.arg(0) else ctx.user
        if target is None:
            await ctx.reply("No encuentro a esa persona en la sala.")
            return
        try:
            await self.api.react("heart", target.id)
        except ResponseError as error:
            await ctx.reply(f"No pude enviar el corazón: {error.message}")
            return
        await ctx.reply(f"@{ctx.user.username} envió un corazón a @{target.username}.")

    @command("heartall", aliases=("corazones", "todos"), cooldown=(1, 60.0), description="enviar corazones a la sala")
    async def heart_all(self, ctx: Context) -> None:
        targets = [entry.user for entry in self.room.users() if entry.user.id != (self.session.user_id if self.session else "")]
        sent = 0
        for target in targets[:20]:
            try:
                await self.api.react("heart", target.id)
                sent += 1
            except ResponseError as error:
                LOG.info("No se pudo enviar corazón a %s: %s", target.username, error.message)
        await ctx.reply(f"Envié corazones a {sent} personas" + (" (máximo 20 por uso)." if len(targets) > 20 else "."))

    @command("emote", aliases=("animacion",), cooldown=(2, 15.0), description="reproducir un emote: !emote ID [usuario]")
    async def emote(self, ctx: Context) -> None:
        emote_id = ctx.arg(0)
        if not emote_id:
            await ctx.reply("Uso: !emote ID [usuario].")
            return
        target_name = ctx.arg(1)
        target = self._target(target_name) if target_name else None
        if target_name and target is None:
            await ctx.reply("No encuentro a esa persona en la sala.")
            return
        try:
            await self.api.emote(emote_id, target_user_id=None if target is None else target.id)
        except (ResponseError, InvalidArgument) as error:
            await ctx.reply(f"No pude reproducir ese emote: {self._error_message(error)}")
            return
        await ctx.reply("Emote enviado.")

    @command("balance", aliases=("saldo", "chispas"), cooldown=(2, 15.0), description="ver tus chispas Fiesta")
    async def balance(self, ctx: Context) -> None:
        profile = await self._profile(ctx.user)
        await ctx.reply(f"@{ctx.user.username}: {self._money(profile)} chispas Fiesta.")

    @command("daily", aliases=("diario",), cooldown=(2, 10.0), description="recoger la recompensa diaria")
    async def daily(self, ctx: Context) -> None:
        profile = await self._profile(ctx.user)
        today = self._date()
        if profile.get("daily_date") == today:
            await ctx.reply("Ya recogiste la recompensa de hoy. Vuelve mañana.")
            return
        await self._update_profile(
            ctx.user,
            increments={"sparks": DAILY_SPARKS},
            updates={"daily_date": today},
        )
        await ctx.reply(f"¡Recompensa diaria: +{DAILY_SPARKS} chispas! Usa !menu para ver las bebidas.")

    @command("menu", aliases=("carta", "bebidas"), cooldown=(2, 20.0), description="ver bebidas virtuales y precios")
    async def drink_menu(self, ctx: Context) -> None:
        listing = " · ".join(f"{name}: {price}" for name, price in DRINKS.items())
        await ctx.reply(f"Bebidas de Fiesta (chispas virtuales): {listing}. Pide con !trago nombre.")

    @command("trago", aliases=("drink", "beber"), cooldown=(2, 10.0), description="pedir una bebida virtual")
    async def drink(self, ctx: Context) -> None:
        choice = (ctx.arg(0) or random.choice(tuple(DRINKS))).casefold()
        price = DRINKS.get(choice)
        if price is None:
            await ctx.reply("Bebida no disponible. Usa !menu para ver la carta.")
            return
        profile = await self._profile(ctx.user)
        balance = self._money(profile)
        if balance < price:
            await ctx.reply(f"Te faltan {price - balance} chispas. Usa !daily para recoger tu recompensa diaria.")
            return
        await self._update_profile(ctx.user, increments={"sparks": -price, "drinks_ordered": 1})
        await ctx.reply(f"🍹 Para @{ctx.user.username}: {choice}. Saldo restante: {balance - price} chispas.")

    @command("coinflip", aliases=("moneda",), cooldown=(2, 10.0), description="apostar chispas virtuales: !coinflip cantidad")
    async def coinflip(self, ctx: Context) -> None:
        raw = ctx.arg(0) or ""
        if not raw.isdecimal() or not 1 <= int(raw) <= 100:
            await ctx.reply("Uso: !coinflip cantidad (de 1 a 100 chispas virtuales).")
            return
        stake = int(raw)
        profile = await self._profile(ctx.user)
        balance = self._money(profile)
        if balance < stake:
            await ctx.reply(f"Saldo insuficiente: tienes {balance} chispas.")
            return
        won = random.choice((True, False))
        delta = stake if won else -stake
        await self._update_profile(ctx.user, increments={"sparks": delta, "coinflip_wins" if won else "coinflip_losses": 1})
        await ctx.reply(f"Salió {'cara: ganaste' if won else 'cruz: perdiste'} {stake} chispas. Saldo: {balance + delta}.")

    @command("leaderboard", aliases=("top", "clasificacion"), cooldown=(1, 30.0), description="ver el top de chispas Fiesta")
    async def leaderboard(self, ctx: Context) -> None:
        rows: list[tuple[int, str]] = []
        for value in (await self.store.all()).values():
            if isinstance(value, dict):
                name = value.get("username")
                if isinstance(name, str):
                    rows.append((self._money(value), name))
        rows.sort(key=lambda row: (-row[0], row[1].casefold()))
        if not rows:
            await ctx.reply("Todavía no hay perfiles Fiesta.")
            return
        await ctx.reply("Top Fiesta: " + " · ".join(f"{i}. {name} ({amount})" for i, (amount, name) in enumerate(rows[:10], 1)))

    @command("vip", aliases=("darvip", "premiar"), cooldown=(2, 15.0), description="asignar VIP: !vip usuario")
    async def vip(self, ctx: Context) -> None:
        if not self._is_admin(ctx.user):
            await ctx.reply("Solo el propietario de la sala o administración Fiesta puede cambiar VIP.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !vip usuario que esté en la sala.")
            return
        await self._update_profile(target, updates={"vip": True})
        await ctx.reply(f"@{target.username} ahora tiene el rol VIP de Fiesta.")

    @command("unvip", aliases=("quitarvip",), cooldown=(2, 15.0), description="retirar VIP: !unvip usuario")
    async def unvip(self, ctx: Context) -> None:
        if not self._is_admin(ctx.user):
            await ctx.reply("Solo el propietario de la sala o administración Fiesta puede cambiar VIP.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !unvip usuario que esté en la sala.")
            return
        await self._update_profile(target, updates={"vip": False})
        await ctx.reply(f"Se retiró el rol VIP a @{target.username}.")

    @command("kick", aliases=("expulsar", "sacar"), cooldown=(2, 5.0), description="expulsar a alguien de la sala")
    async def kick(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !kick usuario que esté en la sala.")
            return
        try:
            await self.api.kick(target.id)
        except ResponseError as error:
            await ctx.reply(f"No pude expulsar a @{target.username}: {error.message}")
            return
        await ctx.reply(f"@{target.username} fue expulsado/a de la sala.")

    @command("ban", aliases=("banear",), cooldown=(2, 10.0), description="suspender a alguien: !ban usuario [segundos]")
    async def ban(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !ban usuario [segundos].")
            return
        seconds = _bounded_seconds(ctx.arg(1), default=86_400)
        if seconds is None:
            await ctx.reply("La duración debe ser de 1 a 2 592 000 segundos.")
            return
        try:
            await self.api.ban(target.id, seconds=seconds)
        except ResponseError as error:
            await ctx.reply(f"No pude suspender a @{target.username}: {error.message}")
            return
        await ctx.reply(f"@{target.username} fue suspendido/a durante {seconds} segundos.")

    @command("unban", aliases=("desbanear",), cooldown=(2, 10.0), description="levantar suspensión: !unban user_id")
    async def unban(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        user_id = ctx.arg(0)
        if not user_id or len(user_id) > 128:
            await ctx.reply("Uso: !unban ID_DE_USUARIO.")
            return
        try:
            await self.api.unban(user_id)
        except ResponseError as error:
            await ctx.reply(f"No pude levantar la suspensión: {error.message}")
            return
        await ctx.reply("Suspensión levantada.")

    @command("mute", aliases=("silenciar",), cooldown=(2, 10.0), description="silenciar: !mute usuario [segundos]")
    async def mute(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !mute usuario [segundos].")
            return
        seconds = _bounded_seconds(ctx.arg(1), default=60)
        if seconds is None:
            await ctx.reply("La duración debe ser de 1 a 2 592 000 segundos.")
            return
        try:
            await self.api.mute(target.id, seconds)
        except ResponseError as error:
            await ctx.reply(f"No pude silenciar a @{target.username}: {error.message}")
            return
        await ctx.reply(f"@{target.username} fue silenciado/a durante {seconds} segundos.")

    @command("jail", aliases=("carcel", "encerrar"), cooldown=(2, 10.0), description="enviar al punto de arresto configurado")
    async def jail(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        if self._jail_point is None:
            await ctx.reply("Configura FIESTA_JAIL_POINT=X,Y,Z antes de usar la cárcel.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !jail usuario que esté en la sala.")
            return
        try:
            await self.api.teleport_user(target.id, self._jail_point)
        except ResponseError as error:
            await ctx.reply(f"No pude mover a @{target.username}: {error.message}")
            return
        await self._update_profile(target, updates={"jailed": True})
        await ctx.reply(f"@{target.username} fue enviado/a al punto de arresto.")

    @command("unjail", aliases=("liberar",), cooldown=(2, 10.0), description="liberar de la cárcel Fiesta")
    async def unjail(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !unjail usuario que esté en la sala.")
            return
        await self._update_profile(target, updates={"jailed": False})
        await ctx.reply(f"@{target.username} puede salir del punto de arresto.")

    @command("goto", aliases=("ir", "visitar"), cooldown=(2, 10.0), description="mover el bot junto a un usuario")
    async def goto(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !goto usuario que esté en la sala.")
            return
        location = self.room.get(target.id)
        if location is None or not isinstance(location.location, Position):
            await ctx.reply("No puedo caminar hasta esa ubicación; se necesita una posición de suelo.")
            return
        try:
            await self.api.move_to(location.location)
        except ResponseError as error:
            await ctx.reply(f"No pude moverme: {error.message}")
            return
        await ctx.reply(f"Me acerqué a @{target.username}.")

    @command("bring", aliases=("traer", "ven"), cooldown=(2, 10.0), description="traer a un usuario junto al bot")
    async def bring(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !bring usuario que esté en la sala.")
            return
        me = self.room.get(self.session.user_id) if self.session is not None else None
        if me is None or not isinstance(me.location, Position):
            await ctx.reply("No puedo traer a alguien: el bot no está en una posición de suelo.")
            return
        try:
            await self.api.teleport_user(target.id, me.location)
        except ResponseError as error:
            await ctx.reply(f"No pude mover a @{target.username}: {error.message}")
            return
        await ctx.reply(f"@{target.username} fue acercado/a al bot.")

    @command("tele", aliases=("tp", "teleport"), cooldown=(2, 10.0), description="mover a un usuario: !tele usuario x y z")
    async def teleport(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        coords = _coordinates(ctx.arg(1), ctx.arg(2), ctx.arg(3))
        if target is None or coords is None:
            await ctx.reply("Uso: !tele usuario x y z, con coordenadas finitas entre -1000 y 1000.")
            return
        try:
            await self.api.teleport_user(target.id, Position(*coords))
        except ResponseError as error:
            await ctx.reply(f"No pude mover a @{target.username}: {error.message}")
            return
        await ctx.reply(f"@{target.username} fue teletransportado/a.")

    @command("follow", aliases=("seguir",), cooldown=(2, 10.0), description="seguir a un usuario mientras camina")
    async def follow(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        target = self._target(ctx.arg(0))
        if target is None:
            await ctx.reply("Uso: !follow usuario que esté en la sala.")
            return
        self._follow_target = target.id
        await ctx.reply(f"Seguiré a @{target.username} cuando se mueva por el suelo.")

    @command("unfollow", aliases=("noseguir",), cooldown=(2, 10.0), description="dejar de seguir")
    async def unfollow(self, ctx: Context) -> None:
        if not self._is_staff(ctx.user):
            await ctx.reply("Comando reservado a la moderación de Fiesta.")
            return
        self._follow_target = None
        await ctx.reply("Dejé de seguir.")

    @command("wallet", aliases=("oro",), owner_only=True, cooldown=(1, 20.0), description="consultar el oro del bot")
    async def wallet(self, ctx: Context) -> None:
        try:
            gold = await self.api.gold()
        except ResponseError as error:
            await ctx.reply(f"No pude consultar el oro del bot: {error.message}")
            return
        await ctx.reply(f"La cartera del bot contiene {gold} de oro.")

    @command("tip", aliases=("propina",), owner_only=True, cooldown=(1, 30.0), description="enviar oro: !tip usuario gold_bar_1")
    async def tip(self, ctx: Context) -> None:
        target = self._target(ctx.arg(0))
        bar = ctx.arg(1) or ""
        if target is None or bar not in GOLD_BARS:
            await ctx.reply("Uso: !tip usuario gold_bar_1. Consulta las denominaciones válidas del SDK.")
            return
        try:
            sent = await self.api.tip(target.id, cast(GoldBar, bar))
        except (ResponseError, InvalidArgument) as error:
            await ctx.reply(f"No se pudo enviar la propina: {self._error_message(error)}")
            return
        if not sent:
            await ctx.reply("El bot no tiene oro suficiente para esa propina; no se hizo ningún cargo.")
            return
        await ctx.reply(f"Se envió {bar} a @{target.username} desde el oro del bot.")

    @command("inventory", aliases=("inventario",), owner_only=True, cooldown=(1, 20.0), description="consultar el inventario del bot")
    async def inventory(self, ctx: Context) -> None:
        try:
            items = await self.api.inventory()
        except ResponseError as error:
            await ctx.reply(f"No pude consultar el inventario: {error.message}")
            return
        if not items:
            await ctx.reply("El inventario del bot está vacío.")
            return
        names = [item.id for item in items[:12]]
        tail = f" y {len(items) - len(names)} más" if len(items) > len(names) else ""
        await ctx.reply(f"Inventario: {', '.join(names)}{tail}.")

    @command("copyoutfit", aliases=("copiarropa",), cooldown=(1, 30.0), description="copiar tu atuendo al bot")
    async def copy_outfit(self, ctx: Context) -> None:
        if not self.is_owner(ctx.user):
            await ctx.reply("Solo el propietario de la sala puede cambiar el atuendo del bot.")
            return
        try:
            outfit = await self.api.outfit_of(ctx.user.id)
            await self.api.wear(outfit)
        except (ResponseError, InvalidArgument) as error:
            await ctx.reply(f"No pude cambiar el atuendo: {self._error_message(error)}")
            return
        await ctx.reply("El bot lleva ahora tu atuendo.")

    @command("say", aliases=("decir",), owner_only=True, description="hablar como el bot: !say texto")
    async def say(self, ctx: Context) -> None:
        text = ctx.rest().strip()
        if not text:
            await ctx.reply("Uso: !say texto.")
            return
        await self.api.chat(text[:1000])

    @command("shutdown", aliases=("stop", "parar"), owner_only=True, description="detener el bot")
    async def shutdown(self, ctx: Context) -> None:
        await ctx.reply("Fiesta se desconectará ahora. ¡Hasta pronto!")
        await self.stop()

    @every(300.0)
    async def announce(self) -> None:
        await self.api.chat("¡Fiesta sigue en marcha! Usa !help para ver los comandos disponibles.")


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        LOG.warning("%s debe ser un entero; se usará %s.", name, default)
        return default


def _bounded_seconds(raw: str | None, *, default: int) -> int | None:
    if raw is None:
        return default
    if not raw.isdecimal():
        return None
    value = int(raw)
    return value if 1 <= value <= 2_592_000 else None


def _coordinates(x: str | None, y: str | None, z: str | None) -> tuple[float, float, float] | None:
    if x is None or y is None or z is None:
        return None
    try:
        values = (float(x), float(y), float(z))
    except ValueError:
        return None
    return values if all(math.isfinite(value) and abs(value) <= 1000 for value in values) else None


def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    token = os.getenv("SUKARISEBOT_TOKEN", "").strip()
    room_id = os.getenv("SUKARISEBOT_ROOM_ID", "").strip()
    if not token:
        raise SystemExit("Falta SUKARISEBOT_TOKEN. Crea un token Sukarise y expórtalo como variable de entorno.")
    if not room_id:
        raise SystemExit("Falta SUKARISEBOT_ROOM_ID. Configura el ID de la sala como variable de entorno.")
    url = os.getenv("SUKARISEBOT_URL", "").strip() or None
    bot = FiestaBot()
    if url:
        bot.start(token=token, room_id=room_id, url=url)
    else:
        bot.start(token=token, room_id=room_id)


if __name__ == "__main__":
    main()
