import os
import xml.etree.ElementTree as ET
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
        self.enterContext(patch.object(main, "ref_start", AsyncMock()))
        self.enterContext(patch.object(main, "ref_loss", AsyncMock()))
        self.user = SimpleNamespace(id=42, first_name="A&B", language_code="ru")

    async def test_rewards(self):
        with patch.object(main.secrets, "randbelow", side_effect=[1, 2, 3, 0, 0, 0, 1, 0, 2]) as roll:
            for game in ("mines", "coin", "gold", "tower", "slots", "dice"):
                main.hist_add(42, game, 100, "win", 200)
            self.assertEqual(roll.call_args_list, [call(4)] * 3 + [call(4), call(3)] * 3)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        row = db.execute("SELECT mines, snowflakes FROM game_stats WHERE user_id = 42").fetchone()
        self.assertEqual(row, (8, 6))

    async def test_no_rewards(self):
        with patch.object(main.secrets, "randbelow") as roll:
            for result in ("lose", "draw", "expired"):
                main.hist_add(42, "mines", 100, result)
            with patch.object(main, "DEMO_CTX") as demo:
                demo.get.return_value = True
                main.hist_add(42, "mines", 100, "win", 200)
            roll.assert_not_called()
        self.assertEqual(self.db.execute("SELECT snowflakes FROM game_stats").fetchone()[0], 0)

    async def test_cashout_and_menu(self):
        game = dict(owner_id=42, chat_id=42, stage="playing", mine_count=3, bet=100,
                    level=1, revealed={0}, mine_positions={2, 3, 4})
        message = SimpleNamespace(from_user=self.user, answer=AsyncMock(), edit_text=AsyncMock())
        callback = SimpleNamespace(data="cashout_9", from_user=self.user, message=message, answer=AsyncMock())
        with (
            patch.dict(main.games, {9: game}),
            patch.dict(main.game_msgs),
            patch.object(main.secrets, "randbelow", side_effect=[0, 2]),
            patch.object(main, "del_game"),
        ):
            await main.cmd_ny(message)
            self.assertIn("<b>0</b>", message.answer.await_args.args[0])
            await main.cashout(callback)
            await main.cashout(callback)
            message.edit_text.assert_awaited_once()
            self.assertNotIn("❄", message.edit_text.await_args.kwargs["text"])
            await main.cmd_ny(message)
        text = message.answer.await_args.args[0]
        self.assertIn('href="tg://user?id=42">A&amp;B</a>', text)
        self.assertIn("<b>3</b>", text)
        keyboard = message.answer.await_args.kwargs["reply_markup"].inline_keyboard
        self.assertEqual(keyboard[0][0].style, "danger")
        self.assertEqual(keyboard[0][0].icon_custom_emoji_id, "5377336227533969892")
        await main.ny_swap(callback)
        callback.answer.assert_awaited_with("❗️ Обменник ещё не доступен", show_alert=True)
        await main.ny_info(callback)
        self.assertIn("снежинки", callback.answer.await_args.args[0])

    def ball(self,uid=None,robot=False):
        reply=SimpleNamespace(sender_chat=None,from_user=SimpleNamespace(id=uid,first_name="<Max>",is_bot=robot)) if uid else None
        return SimpleNamespace(from_user=self.user,chat=SimpleNamespace(id=-70,type="supergroup"),reply_to_message=reply)

    def test_bonus_and_cooldown(self):
        msg=self.ball(55)
        with patch.object(main.secrets,"randbelow",side_effect=[1,9,0,24]) as roll:
            txt=main.snow_throw(msg)
            ET.fromstring("<r>"+txt+"</r>")
            self.assertIn("5222258779680153789",txt)
            self.assertIn("получил 10"+main.SNOW,txt)
            self.assertIn("25"+main.SNOW,txt)
            self.assertIn("A&amp;B",txt)
            self.assertIn("&lt;Max&gt;",txt)
            self.assertEqual(roll.call_args_list,[call(5),call(10),call(4),call(25)])
        db=main.SQLiteConnection(self.path)
        self.addCleanup(db.close)
        n,end=db.execute("SELECT snowflakes,snow_until FROM game_stats WHERE user_id=42").fetchone()
        self.assertEqual(n,35)
        msg.chat.id=-75
        with patch.object(main,"conn",db),patch.object(main.time,"time",return_value=end-65):
            self.assertIn("1 минуту 5 сек.",main.snow_throw(msg))
        with patch.object(main.time,"time",return_value=end),patch.object(main.secrets,"randbelow",side_effect=[4,0,3]):
            self.assertIn("получил 1"+main.SNOW,main.snow_throw(msg))
        self.assertEqual(db.execute("SELECT snowflakes FROM game_stats WHERE user_id=42").fetchone()[0],36)

    def test_random_and_miss(self):
        with self.db:
            self.db.executemany("INSERT INTO chat_members VALUES(?,?)",[(42,-70),(77,-71),(88,-70)])
        with patch.object(main.secrets,"randbelow",return_value=0):
            txt=main.snow_throw(self.ball())
        self.assertIn("5796495743946594594",txt)
        self.assertIn("id=88",txt)
        self.assertIn("не попал",txt)
        self.assertIn("Вы уже кидали",main.snow_throw(self.ball()))
        self.assertEqual(self.db.execute("SELECT snowflakes FROM game_stats").fetchone()[0],0)

    def test_no_target_and_bot(self):
        self.assertIn("не в кого",main.snow_throw(self.ball()))
        self.assertIn("В себя",main.snow_throw(self.ball(42)))
        txt=main.snow_throw(self.ball(123,True))
        ET.fromstring("<r>"+txt+"</r>")
        for s in ("5372981976804366741","5472267631979405211","0"+main.SNOW):self.assertIn(s,txt)
        self.assertIn("Вы уже кидали",main.snow_throw(self.ball(88)))

    async def test_snow_commands(self):
        msg={"message_id":800,"date":1700000000,"chat":{"id":-10077,"type":"supergroup"},
             "from":{"id":481,"first_name":"Ира","is_bot":False,"language_code":"ru"}}
        with self.db:
            self.db.execute("INSERT INTO chat_members VALUES(482,-10077)")
            self.db.execute("INSERT INTO game_stats(user_id,snowflakes) VALUES(483,500)")
            self.db.execute("INSERT INTO top_bans(user_id) VALUES(483)")
        with patch.object(main.bot.session,"make_request",return_value=True) as api,patch.object(main.secrets,"randbelow",return_value=1):
            for i,cmd in enumerate(["Снежок","Топ снег","топ снеж","топ снежинок","топ ивент"]):
                await main.dp.feed_raw_update(main.bot,{"update_id":800+i,"message":dict(msg,text=cmd,message_id=800+i)})
                self.assertEqual(api.await_count,i+1)
                text=api.await_args.args[1].text
                ET.fromstring("<r>"+text+"</r>")
                if not i:
                    self.assertIn("id=482",text)
                    continue
                self.assertTrue(text.startswith(main.MAN+" <b>МИРОВОЙ ТОП ПО СНЕЖИНКАМ</b>"))
                self.assertEqual(text.count("| <code>2</code>"+main.SNOW),2)
                self.assertNotIn("500",text)
