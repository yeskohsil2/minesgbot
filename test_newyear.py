import os
import sqlite3
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, call, patch

with patch.dict(os.environ, TELEGRAM_BOT_TOKEN="123456:test", SQLITE_DB_PATH=":memory:"):
    import main


class NewYearTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "test.db")
        db = sqlite3.connect(self.path)
        db.execute("CREATE TABLE game_stats (user_id INTEGER PRIMARY KEY, mines INTEGER DEFAULT 0)")
        db.execute("INSERT INTO game_stats VALUES (42, 7)")
        db.commit()
        db.close()
        self.db = main.SQLiteConnection(self.path)
        self.addCleanup(self.db.close)
        self.enterContext(patch.object(main, "conn", self.db))
        self.enterContext(patch.object(main, "cursor", self.db.cursor()))
        self.enterContext(patch.object(main, "activate_referral_if_needed", AsyncMock()))
        self.enterContext(patch.object(main, "process_referral_loss_cashback", AsyncMock()))
        self.user = SimpleNamespace(id=42, first_name="A&B", language_code="ru")

    async def test_rewards(self):
        with patch.object(main.secrets, "randbelow", side_effect=[1, 2, 3, 0, 0, 0, 1, 0, 2]) as roll:
            for game in ("mines", "coin", "gold", "tower", "slots", "dice"):
                main.add_game_history(42, game, 100, "win", 200)
            self.assertEqual(roll.call_args_list, [call(4)] * 3 + [call(4), call(3)] * 3)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        row = db.execute("SELECT mines, snowflakes FROM game_stats WHERE user_id = 42").fetchone()
        self.assertEqual(row, (8, 6))

    async def test_no_rewards(self):
        with patch.object(main.secrets, "randbelow") as roll:
            for result in ("lose", "draw", "expired"):
                main.add_game_history(42, "mines", 100, result)
            with patch.object(main, "DEMO_GAME_CONTEXT") as demo:
                demo.get.return_value = True
                main.add_game_history(42, "mines", 100, "win", 200)
            roll.assert_not_called()
        self.assertEqual(self.db.execute("SELECT snowflakes FROM game_stats").fetchone()[0], 0)

    async def test_cashout_and_menu(self):
        game = dict(owner_id=42, chat_id=42, stage="playing", mine_count=3, bet=100,
                    level=1, revealed={0}, mine_positions={2, 3, 4})
        message = SimpleNamespace(from_user=self.user, answer=AsyncMock(), edit_text=AsyncMock())
        callback = SimpleNamespace(data="cashout_9", from_user=self.user, message=message, answer=AsyncMock())
        with (
            patch.dict(main.games, {9: game}),
            patch.dict(main.game_messages),
            patch.object(main.secrets, "randbelow", side_effect=[0, 2]),
            patch.object(main, "remove_active_game_from_db"),
        ):
            await main.cmd_newyear(message)
            self.assertIn("<b>0</b>", message.answer.await_args.args[0])
            await main.process_cashout(callback)
            await main.process_cashout(callback)
            message.edit_text.assert_awaited_once()
            self.assertNotIn("❄", message.edit_text.await_args.kwargs["text"])
            await main.cmd_newyear(message)
        text = message.answer.await_args.args[0]
        self.assertIn('href="tg://user?id=42">A&amp;B</a>', text)
        self.assertIn("<b>3</b>", text)
        keyboard = message.answer.await_args.kwargs["reply_markup"].inline_keyboard
        self.assertEqual(keyboard[0][0].style, "danger")
        self.assertEqual(keyboard[0][0].icon_custom_emoji_id, "5377336227533969892")
        await main.newyear_exchange(callback)
        callback.answer.assert_awaited_with("❗️ Обменник ещё не доступен", show_alert=True)
        await main.newyear_info(callback)
        self.assertIn("снежинки", callback.answer.await_args.args[0])
