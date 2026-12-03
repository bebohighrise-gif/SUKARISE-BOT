from __future__ import annotations

import asyncio

from sukarisebot.testing import Harness

from main import Bot


def test_dm_only_commands_are_not_executed_in_public_chat(monkeypatch) -> None:
    async def scenario() -> None:
        import main

        monkeypatch.setattr(main, "SUBSCRIBERS", set())
        bot = Bot()
        harness = Harness(bot)

        await harness.say("guest", "!sub")
        await harness.say("guest", "!auto mensaje 10")
        await harness.say("guest", "!invite @someone")

        assert harness.chats == []
        assert len(harness.whispers) == 3
        assert all("solo está disponible por DM" in text for text in harness.whispers)

    asyncio.run(scenario())


def test_help_hides_emote_commands_when_disabled(monkeypatch) -> None:
    import main

    monkeypatch.setattr(main, "EMOTES_ENABLED", False)
    bot = Bot()
    help_text = bot.get_help_for_user("guest", "guest")

    assert "!emote list" not in help_text
    assert "!punch" not in help_text
    assert "!sub / !unsub" not in help_text
    dm_help_text = bot.get_help_for_user("guest", "guest", is_dm=True)
    assert "!sub / !unsub" in dm_help_text
