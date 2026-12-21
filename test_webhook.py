import asyncio
import os
import unittest
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestClient, TestServer

with patch.dict(os.environ, TELEGRAM_BOT_TOKEN="123456:test", SQLITE_DB_PATH=":memory:"):
    import main


class WebhookTests(unittest.IsolatedAsyncioTestCase):
    def test_local_settings(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(main, "WEBHOOK_URL", "https://example.org/webhook"):
            self.assertRegex(main.WEBHOOK_SECRET, r"^[A-Za-z0-9_-]{32,256}$")
            self.assertIn("/webhook", {route.resource.canonical for route in main.create_app().router.routes()})

    def test_invalid_config(self):
        with patch.dict(os.environ, WEBHOOK_URL="http://example.org/webhook", WEBHOOK_SECRET="x" * 32):
            with self.assertRaises(RuntimeError):
                main.create_app()
        with patch.dict(os.environ, WEBHOOK_URL="https://example.org/webhook", WEBHOOK_SECRET=""):
            with self.assertRaises(RuntimeError):
                main.create_app()

    async def test_webhook(self):
        url = "https://example.org/webhook"
        secret = "a" * 32
        received = asyncio.Event()

        async def handle_update(**kwargs):
            received.set()

        with (
            patch.dict(os.environ, WEBHOOK_URL=url, WEBHOOK_SECRET=secret),
            patch.object(main.bot, "set_webhook", AsyncMock(return_value=True)) as register,
            patch.object(main.dp, "feed_raw_update", side_effect=handle_update) as feed,
        ):
            async with TestClient(TestServer(main.create_app())) as client:
                register.assert_awaited_once_with(
                    url=url,
                    secret_token=secret,
                    drop_pending_updates=False,
                    allowed_updates=main.dp.resolve_used_update_types(),
                )
                self.assertEqual((await client.get("/health")).status, 200)
                header = "X-Telegram-Bot-Api-Secret-Token"
                for headers in ({}, {header: "wrong"}):
                    response = await client.post("/webhook", headers=headers, json={})
                    self.assertEqual(response.status, 401)
                feed.assert_not_awaited()
                update = {"update_id": 1}
                response = await client.post("/webhook", headers={header: secret}, json=update)
                self.assertEqual(response.status, 200)
                await asyncio.wait_for(received.wait(), 1)
                self.assertEqual(feed.await_args.kwargs["update"], update)

    async def test_concurrent_cell_update(self):
        game = dict(owner_id=1, stage="playing", revealed=set(), mine_positions={4}, mine_count=1, level=0)
        callback = AsyncMock()
        callback.data = "cell_7_2"
        callback.from_user.id = 1
        editing = asyncio.Event()
        answered = asyncio.Event()

        async def answer():
            await editing.wait()
            answered.set()

        async def edit(*args):
            self.assertTrue(game["is_processing"])
            editing.set()
            await answered.wait()

        callback.answer.side_effect = answer
        with (
            patch.dict(main.games, {7: game}),
            patch.object(main, "save_active_game_to_db"),
            patch.object(main, "show_mines_grid_from_callback", side_effect=edit),
        ):
            await asyncio.wait_for(main.process_cell_click(callback), 1)
        self.assertFalse(game["is_processing"])
        self.assertEqual(game["revealed"], {2})
        callback.answer.assert_awaited_once()
