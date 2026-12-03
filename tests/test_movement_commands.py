from __future__ import annotations

import asyncio

from sukarisebot import AnchorPosition, Position
from sukarisebot.testing import Harness

from main import Bot


def test_owner_marks_route_and_admin_can_start_or_stop_it(monkeypatch) -> None:
    async def scenario() -> None:
        import main

        monkeypatch.setattr(main, "OWNER_ID", "user-owner")
        monkeypatch.setattr(main, "ADMIN_IDS", {"user-admin"})
        monkeypatch.setattr(main, "MODERATOR_IDS", set())
        monkeypatch.setattr(main, "WALK_ROUTE_FILE", "/tmp/test-sukarise-route.json")
        bot = Bot()
        harness = Harness(bot)
        await harness.join("owner", Position(1, 2, 3, facing="FrontLeft"))
        await harness.join("admin", Position(4, 5, 6))
        await harness.join("guest", Position(7, 8, 9))

        await harness.say("guest", "!aquí")
        assert "Solo el propietario" in harness.whispers[-1]

        await harness.say("owner", "!aquí plaza")
        assert "no lleva argumentos" in harness.whispers[-1]
        assert not bot.walk_route_points

        await harness.say("owner", "!aquí")
        assert len(bot.walk_route_points) == 1
        assert bot.walk_route_points[0]["name"] == "punto-1"

        await harness.join("owner", Position(10, 11, 12))
        await harness.say("owner", "!aquí")
        assert len(bot.walk_route_points) == 2

        await harness.say("admin", "!cambiar")
        await asyncio.sleep(0)
        assert [request.kind for request in harness.requester.sent if request.kind == "FloorHitRequest"]

        await harness.say("guest", "!nocaminar")
        assert "Solo propietario" in harness.whispers[-1]
        await harness.say("admin", "!nocaminar")
        assert bot.walk_route_task is None

    asyncio.run(scenario())


def test_sentar_without_arguments_uses_callers_current_seat(monkeypatch) -> None:
    async def scenario() -> None:
        import main

        monkeypatch.setattr(main, "OWNER_ID", "user-owner")
        monkeypatch.setattr(main, "ADMIN_IDS", set())
        monkeypatch.setattr(main, "MODERATOR_IDS", set())
        bot = Bot()
        harness = Harness(bot)
        await harness.join("owner", AnchorPosition("chair-1", 2))

        await harness.say("owner", "!sentar")
        sit_requests = [request for request in harness.requester.sent if request.kind == "AnchorHitRequest"]
        assert sit_requests
        assert sit_requests[-1].body["anchor"]["entity_id"] == "chair-1"
        assert sit_requests[-1].body["anchor"]["anchor_ix"] == 2

    asyncio.run(scenario())
