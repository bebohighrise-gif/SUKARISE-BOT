from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from types import SimpleNamespace

from sukarisebot import User

import main
from main import Bot


def test_emote_events_are_observed_without_targeting_users() -> None:
    async def scenario() -> None:
        main.OBSERVED_EMOTES.clear()
        bot = Bot()
        bot.bot_id = "bot"
        await bot.on_emote(User("guest", "Guest"), "emote-wave", None)
        assert main.OBSERVED_EMOTES["guest"]["emote_id"] == "emote-wave"

        sent = []

        class FakeApi:
            async def emote(self, emote_id, *, target_user_id=None):
                sent.append((emote_id, target_user_id))

        compat = main.SukariseCompat(SimpleNamespace(api=FakeApi()))
        await compat.send_emote("emote-wave")
        assert sent == [("emote-wave", None)]

    asyncio.run(scenario())


def test_datetime_normalization_handles_persisted_values() -> None:
    bot = Bot()
    now = datetime.now()
    assert bot._coerce_datetime(now) == now
    assert bot._coerce_datetime(now.isoformat() + "Z") is not None
    assert bot._coerce_datetime("not-a-date") is None
    main.USER_INFO["vip-test"] = {"username": "vip", "vip_expires": (now + timedelta(hours=1)).isoformat()}
    assert bot.is_vip("vip-test") is True
    main.USER_INFO.pop("vip-test", None)
