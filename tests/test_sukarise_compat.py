from __future__ import annotations

import asyncio

import pytest
from sukarisebot import CurrencyItem, Position, RoomUser, User
from sukarisebot.testing import Harness

from main import Bot, Error


def test_legacy_transport_maps_to_sukarise_requests() -> None:
    async def scenario() -> None:
        bot = Bot()
        harness = Harness(bot, bot_id="bot", owner_id="owner")
        harness.requester.room = [RoomUser(User("guest-id", "guest"), Position(1, 0, 2))]

        await bot.highrise.chat("texto de prueba")
        await bot.highrise.send_whisper("guest-id", "mensaje privado")
        await bot.highrise.react("heart", "guest-id")
        await bot.highrise.teleport("guest-id", Position(3, 0, 4))
        await bot.highrise.moderate_room("guest-id", "unmute")
        room = await bot.highrise.get_room_users()

        assert [(u.username, p.x, p.z) for u, p in room.content] == [("guest", 1, 2)]
        assert [request.kind for request in harness.requester.sent] == [
            "ChatRequest", "ChatRequest", "ReactionRequest", "TeleportRequest", "ModerateRoomRequest", "GetRoomUsersRequest"
        ]
        assert harness.requester.sent[1].body["whisper_target_id"] == "guest-id"
        assert harness.requester.sent[2].body["reaction"] == "heart"
        assert harness.requester.sent[3].body["user_id"] == "guest-id"
        assert harness.requester.sent[4].body["moderation_action"] == "unban"

    asyncio.run(scenario())


def test_unsupported_sdk_features_are_not_exposed_by_the_adapter() -> None:
    bot = Bot()
    Harness(bot)
    for method_name in ("get_voice_status", "add_user_to_voice", "remove_user_from_voice", "move_user_to_room", "set_privileges", "join_conversation"):
        assert not hasattr(bot.highrise, method_name)


def test_help_is_role_filtered_and_sent_in_one_or_two_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        import main

        monkeypatch.setattr(main, "OWNER_ID", "user-owner")
        monkeypatch.setattr(main, "ADMIN_IDS", set())
        monkeypatch.setattr(main, "MODERATOR_IDS", {"user-mod"})
        monkeypatch.setattr(main, "VIP_USERS", {"vip"})
        monkeypatch.setattr(main, "USER_INFO", {})
        monkeypatch.setattr(main, "USER_NAMES", {})
        monkeypatch.setattr(main, "SUBSCRIBERS", {"guest-id", "user-owner"})
        monkeypatch.setattr(main, "ACTIVE_CONVERSATIONS", {})
        monkeypatch.setattr(main, "save_user_conversations", lambda: None)
        bot = Bot()
        harness = Harness(bot)
        await harness.say("guest", "!help")
        assert len(harness.whispers) == 1
        assert harness.whispers[0].startswith("👤 COMANDOS DE USUARIO:\n")
        assert "COMANDOS VIP" not in harness.whispers[0]
        assert "COMANDOS ADMIN" not in harness.whispers[0]
        assert "!help" in harness.whispers[0]
        assert "!ping" not in harness.whispers[0]
        assert "!auto" not in harness.whispers[0]
        assert "!emote" not in harness.whispers[0]
        assert "!punch" not in harness.whispers[0]
        assert len(harness.whispers[0]) <= 500

        await harness.say("vip", "!help")
        assert len(harness.whispers) == 2
        assert "COMANDOS VIP" in harness.whispers[1]
        assert "!vip" in harness.whispers[1]
        assert len(harness.whispers[1]) <= 500

        await harness.say("mod", "!help")
        assert len(harness.whispers) == 4
        assert "COMANDOS MODERADOR" in harness.whispers[3]
        assert "!kick" in harness.whispers[3]
        assert "!jail" not in harness.whispers[3]
        assert "COMANDOS VIP" in harness.whispers[2]
        assert "!vip" in harness.whispers[2]
        assert len(harness.whispers[3]) <= 500

        await harness.say("owner", "!help")
        assert len(harness.whispers) == 6
        assert "COMANDOS ADMINISTRADOR" in harness.whispers[5]
        assert "EXCLUSIVOS PROPIETARIO" in harness.whispers[5]
        assert "COMANDOS VIP" in harness.whispers[4]
        assert "!vip" in harness.whispers[4]
        staff_help = bot.get_staff_help_for_user("user-owner")
        assert "COMANDOS ADMINISTRADOR" in staff_help
        assert "EXCLUSIVOS PROPIETARIO" in staff_help
        assert "!jail" in staff_help
        assert "!voz" not in staff_help
        assert len(staff_help) <= 500

        monkeypatch.setattr(main, "ADMIN_IDS", {"user-admin"})
        await harness.say("admin", "!help")
        admin_help = harness.whispers[7]
        assert "COMANDOS ADMINISTRADOR" in admin_help
        assert "COMANDOS VIP" in harness.whispers[6]
        assert "COMANDOS MODERADOR" in admin_help
        assert "!wallet" in admin_help
        assert "!auto" not in admin_help
        assert "!dm <mensaje>" not in admin_help
        assert "!restart" not in admin_help
        assert "!setdirectivo" not in admin_help
        assert len(admin_help) <= 500

        from types import SimpleNamespace
        messages = {"content": "!help"}

        async def get_user_info(_user_id: str):
            return Error("not needed in this test")

        async def get_messages(_conversation_id: str):
            return SimpleNamespace(messages=[SimpleNamespace(sender_id=current_user["id"], content=messages["content"])])

        current_user = {"id": "guest-id"}
        bot.highrise.get_user_info = get_user_info
        bot.highrise.get_messages = get_messages
        await bot.on_message("guest-id", "guest-conversation", False)
        current_user["id"] = "user-owner"
        await bot.on_message("user-owner", "owner-conversation", False)
        dm_requests = harness.requests("SendMessageRequest")
        assert [request.body["conversation_id"] for request in dm_requests] == [
            "guest-conversation", "owner-conversation", "owner-conversation"
        ]
        assert "COMANDOS DE USUARIO" in dm_requests[0].body["content"]
        assert "COMANDOS ADMINISTRADOR" in dm_requests[2].body["content"]
        assert "EXCLUSIVOS PROPIETARIO" in dm_requests[2].body["content"]
        assert "📨 COMANDOS DM" in dm_requests[0].body["content"]
        assert "📨 DM STAFF" in dm_requests[2].body["content"]
        assert "!auto" in dm_requests[2].body["content"]

    asyncio.run(scenario())


def test_room_moderator_can_use_moderation_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        import main

        monkeypatch.setattr(main, "OWNER_ID", "owner-not-here")
        monkeypatch.setattr(main, "ADMIN_IDS", set())
        monkeypatch.setattr(main, "MODERATOR_IDS", {"user-mod"})
        monkeypatch.setattr(main, "BANNED_USERS", {})
        monkeypatch.setattr(main, "MUTED_USERS", {})
        bot = Bot()
        harness = Harness(bot)
        await harness.join("mod")
        await harness.join("guest")
        await harness.say("mod", "!kick @guest")
        await harness.say("mod", "!ban @guest")
        await harness.say("mod", "!unban @guest")
        await harness.say("mod", "!mute @guest 30")
        await harness.say("mod", "!unmute @guest")
        requests = harness.requests("ModerateRoomRequest")
        assert [request.body["moderation_action"] for request in requests] == [
            "kick", "ban", "unban", "mute", "unban"
        ]

    asyncio.run(scenario())


def test_dm_moderator_commands_use_native_sdk_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        from types import SimpleNamespace
        import main

        monkeypatch.setattr(main, "OWNER_ID", "owner-not-here")
        monkeypatch.setattr(main, "ADMIN_IDS", set())
        monkeypatch.setattr(main, "MODERATOR_IDS", {"user-mod"})
        monkeypatch.setattr(main, "SUBSCRIBERS", {"user-mod"})
        monkeypatch.setattr(main, "BANNED_USERS", {})
        monkeypatch.setattr(main, "MUTED_USERS", {})
        monkeypatch.setattr(main, "USER_NAMES", {"user-mod": "mod"})
        monkeypatch.setattr(main, "save_user_conversations", lambda: None)
        bot = Bot()
        harness = Harness(bot)
        await harness.join("guest")
        messages = {"content": ""}

        async def get_user_info(_user_id: str):
            return Error("not needed in this test")

        async def get_messages(_conversation_id: str):
            return SimpleNamespace(messages=[SimpleNamespace(sender_id="user-mod", content=messages["content"])])

        bot.highrise.get_user_info = get_user_info
        bot.highrise.get_messages = get_messages
        for command_text in (
            "!kick @guest", "!ban @guest", "!unban @guest",
            "!mute @guest 30", "!unmute @guest",
        ):
            messages["content"] = command_text
            await bot.on_message("user-mod", "mod-conversation", False)

        requests = harness.requests("ModerateRoomRequest")
        assert [request.body["moderation_action"] for request in requests] == [
            "kick", "ban", "unban", "mute", "unban"
        ]
        assert main.BANNED_USERS == {}
        assert main.MUTED_USERS == {}

    asyncio.run(scenario())


def test_vip_requires_exactly_500_gold(monkeypatch: pytest.MonkeyPatch) -> None:
    async def scenario() -> None:
        import main

        vip_users: set[str] = set()
        monkeypatch.setattr(main, "VIP_USERS", vip_users)
        bot = Bot()
        Harness(bot, bot_id="bot")
        bot.bot_id = "bot"
        bot.save_data = lambda: None
        sender = User("guest-id", "guest")
        receiver = User("bot", "bot")

        await bot.on_tip(sender, receiver, CurrencyItem("gold", 100))
        assert "guest" not in vip_users

        await bot.on_tip(sender, receiver, CurrencyItem("gold", 500))
        assert "guest" in vip_users

    asyncio.run(scenario())


def test_sdk_start_reads_token_from_config_and_preserves_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    import main
    from sukarisebot import Bot as SDKBot

    calls = []

    def fake_start(self, *, token=None, room_id=None, url=None, clean_room=False, reconnect=True):
        calls.append({"token": token, "room_id": room_id})

    monkeypatch.setattr(SDKBot, "start", fake_start)
    monkeypatch.delenv("SUKARISEBOT_TOKEN", raising=False)
    monkeypatch.delenv("SUKARISEBOT_ROOM_ID", raising=False)

    monkeypatch.setitem(main.config, "token", "TU_TOKEN_AQUI")
    monkeypatch.setitem(main.config, "room_id", "TU_ROOM_ID_AQUI")
    Bot().start()
    assert calls[-1] == {"token": None, "room_id": None}

    monkeypatch.setitem(main.config, "token", "token-from-config")
    monkeypatch.setitem(main.config, "room_id", "room-from-config")
    Bot().start()
    assert calls[-1] == {"token": "token-from-config", "room_id": "room-from-config"}

    monkeypatch.setenv("SUKARISEBOT_TOKEN", "token-from-env")
    monkeypatch.setenv("SUKARISEBOT_ROOM_ID", "room-from-env")
    Bot().start()
    assert calls[-1] == {"token": "token-from-env", "room_id": "room-from-env"}

    Bot().start(token="token-from-cli", room_id="room-from-cli")
    assert calls[-1] == {"token": "token-from-cli", "room_id": "room-from-cli"}
