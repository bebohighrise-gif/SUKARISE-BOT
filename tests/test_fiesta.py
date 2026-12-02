from __future__ import annotations

import asyncio
from pathlib import Path

from sukarisebot import CurrencyItem, Position, User
from sukarisebot.testing import Harness

from main import FiestaBot


def test_welcome_daily_reward_and_virtual_drink(tmp_path: Path) -> None:
    async def scenario() -> None:
        bot = FiestaBot(tmp_path / "profiles.json")
        harness = Harness(bot)
        await harness.start()
        await harness.join("alice", Position(1.0, 0.0, 1.0))
        assert "¡Bienvenido/a a Fiesta, @alice!" in harness.chats[-1]

        await harness.say("alice", "!balance")
        assert "50 chispas Fiesta" in harness.chats[-1]
        await harness.say("alice", "!daily")
        assert "+25 chispas" in harness.chats[-1]
        await harness.say("alice", "!daily")
        assert "Ya recogiste" in harness.chats[-1]
        await harness.say("alice", "!trago agua")
        assert "agua" in harness.chats[-1]
        assert "70 chispas" in harness.chats[-1]

    asyncio.run(scenario())


def test_only_staff_can_kick_and_sdk_moderation_request_is_native(tmp_path: Path) -> None:
    async def scenario() -> None:
        bot = FiestaBot(tmp_path / "profiles.json")
        harness = Harness(bot, owner_id="user-owner")
        await harness.start()
        await harness.join("owner")
        await harness.join("guest")

        await harness.say("guest", "!kick owner")
        assert not harness.requests("ModerateRoomRequest")
        assert "reservado" in harness.chats[-1]

        await harness.say("owner", "!kick guest")
        (request,) = harness.requests("ModerateRoomRequest")
        assert request.body["user_id"] == "user-guest"
        assert request.body["moderation_action"] == "kick"

    asyncio.run(scenario())


def test_tip_to_bot_updates_profile_and_grants_fiesta_vip(tmp_path: Path) -> None:
    async def scenario() -> None:
        bot = FiestaBot(tmp_path / "profiles.json")
        harness = Harness(bot, bot_id="bot-fiesta")
        await harness.start()
        await harness.join("alice")
        sender = User("user-alice", "alice")
        receiver = User("bot-fiesta", "Fiesta")
        await harness.emit(harness.event_tip(sender, receiver, CurrencyItem("gold", 100)))
        assert any("apoyar Fiesta con 100 de oro" in line for line in harness.chats)
        assert any("rol VIP" in line for line in harness.whispers)

        await harness.say("alice", "!role")
        assert "VIP" in harness.chats[-1]

    asyncio.run(scenario())


def test_bot_does_not_claim_tip_was_sent_when_wallet_is_empty(tmp_path: Path) -> None:
    async def scenario() -> None:
        bot = FiestaBot(tmp_path / "profiles.json")
        harness = Harness(bot, owner_id="user-owner")
        harness.requester.tips_paid = False
        await harness.start()
        await harness.join("owner")
        await harness.join("guest")

        await harness.say("owner", "!tip guest gold_bar_1")
        assert "no tiene oro suficiente" in harness.chats[-1]
        (request,) = harness.requests("TipUserRequest")
        assert request.body["user_id"] == "user-guest"

    asyncio.run(scenario())


def test_only_room_owner_can_change_the_bot_outfit(tmp_path: Path) -> None:
    async def scenario() -> None:
        harness = Harness(FiestaBot(tmp_path / "profiles.json"), owner_id="user-owner")
        await harness.start()
        await harness.join("owner")
        await harness.join("guest")

        await harness.say("guest", "!copyoutfit")
        assert "Solo el propietario" in harness.chats[-1]
        assert not harness.requests("GetUserOutfitRequest")
        assert not harness.requests("SetOutfitRequest")

    asyncio.run(scenario())
