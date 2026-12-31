import os
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiogram.exceptions import TelegramForbiddenError

with patch.dict(os.environ, TELEGRAM_BOT_TOKEN="123456:test", SQLITE_DB_PATH=":memory:"):
    import main


class VerificationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = main.SQLiteConnection(":memory:")
        self.addCleanup(self.db.close)
        self.enterContext(patch.object(main, "conn", self.db))
        self.enterContext(patch.object(main, "cursor", self.db.cursor()))
        self.user = main.types.User(id=51, first_name="Аня", is_bot=False)
        self.chat_id = -10051
        self.restrict = self.enterContext(patch.object(main.bot, "restrict_chat_member", return_value=True))
        self.send = self.enterContext(patch.object(main.bot, "send_message", return_value=SimpleNamespace(message_id=66)))
        self.member = SimpleNamespace(
            status="restricted", is_member=True, can_send_messages=False,
            until_date=datetime.fromtimestamp(0, timezone.utc),
        )
        self.enterContext(patch.object(main.bot, "get_chat_member", return_value=self.member))
        self.message = SimpleNamespace(
            chat=SimpleNamespace(type="private"), edit_text=AsyncMock(), answer=AsyncMock(), from_user=self.user,
        )

    async def join(self):
        user = self.user.model_dump()
        event = {
            "chat": {"type": "supergroup", "id": self.chat_id},
            "from": user, "date": 1700000000,
            "old_chat_member": {"status": "left", "user": user},
            "new_chat_member": {"status": "member", "user": user},
        }
        await main.dp.feed_raw_update(main.bot, {"update_id": 11, "chat_member": event})

    def row(self):
        return self.db.execute("SELECT * FROM join_verifications").fetchone()

    def callback(self, offset=0):
        row = self.row()
        return SimpleNamespace(
            data=f'verify:{row["token"]}:{(row["correct"] + offset) % 4}',
            message=self.message, from_user=self.user, answer=AsyncMock(),
        )

    async def test_private_question_and_unlock(self):
        await self.join()
        self.assertEqual(self.send.await_args.args[0], self.user.id)
        options = self.restrict.await_args.kwargs
        self.assertEqual(options["until_date"], 0)
        self.assertFalse(options["permissions"].can_send_messages)
        keyboard = self.send.await_args.kwargs["reply_markup"].inline_keyboard
        self.assertEqual([len(line) for line in keyboard], [2, 2])
        buttons = keyboard[0] + keyboard[1]
        self.assertTrue(all(button.style == "primary" for button in buttons))
        row = self.row()
        self.assertEqual(buttons[row["correct"]].text, main.JOIN_QUESTIONS[row["question"]][1])
        callback = self.callback()
        await main.answer_verification(callback)
        self.assertTrue(self.restrict.await_args.kwargs["permissions"].can_send_messages)
        self.assertIsNone(self.row())
        await main.answer_verification(callback)
        self.assertEqual(self.restrict.await_count, 2)

    async def test_wrong_answer_and_timeout(self):
        await self.join()
        row = self.row()
        old = self.callback()
        await main.answer_verification(self.callback(1))
        self.assertEqual(self.row()["deadline"], row["deadline"])
        self.assertNotEqual(self.row()["question"], row["question"])
        await main.answer_verification(old)
        with patch.object(main.time, "time", return_value=row["deadline"]):
            await main.answer_verification(self.callback())
        self.restrict.assert_awaited_once()
        self.assertIsNone(self.row())

    async def test_link_for_unreachable_user(self):
        self.send.side_effect = [
            TelegramForbiddenError(method=None, message="Forbidden"),
            SimpleNamespace(message_id=123), SimpleNamespace(message_id=124),
        ]
        with patch.object(main.bot, "me", return_value=SimpleNamespace(username="minesgbot")):
            await self.join()
        token = self.row()["token"]
        self.assertIsNone(self.row()["deadline"])
        self.assertEqual(self.send.await_args.args[0], self.chat_id)
        button = self.send.await_args.kwargs["reply_markup"].inline_keyboard[0][0]
        self.assertTrue(button.url.endswith("start=verify_" + token))
        self.message.text = "/start verify_" + token
        self.message.from_user = main.types.User(id=52, first_name="Борис", is_bot=False)
        await main.cmd_start(self.message)
        self.assertEqual(self.send.await_count, 2)
        self.message.from_user = self.user
        with patch.object(main.bot, "delete_message") as delete:
            await main.cmd_start(self.message)
            delete.assert_awaited_once_with(self.chat_id, 123)
        self.assertIsNotNone(self.row()["deadline"])
        self.assertEqual(self.send.await_args.args[0], self.user.id)

    async def test_manual_restriction_and_wrong_user(self):
        await self.join()
        callback = self.callback()
        callback.from_user = SimpleNamespace(id=52)
        await main.answer_verification(callback)
        self.member.until_date = datetime.now(timezone.utc)
        await main.answer_verification(self.callback())
        self.restrict.assert_awaited_once()

    async def test_recover_only_undelivered_question(self):
        self.send.side_effect = [None, None, SimpleNamespace(message_id=75)]
        with patch.object(main.bot, "me", return_value=SimpleNamespace(username="minesgbot")):
            with self.assertLogs(level="ERROR"):
                await self.join()
        self.restrict.assert_awaited_once()
        await main.recover_verification(self.message)
        deadline = self.row()["deadline"]
        self.assertIsNotNone(deadline)
        with patch.object(main.time, "time", return_value=deadline + 1):
            await main.recover_verification(self.message)
        self.assertEqual(self.send.await_count, 3)
        self.assertEqual(self.row()["deadline"], deadline)

    async def test_ignore_bot(self):
        self.user = main.types.User(id=53, first_name="Bot", is_bot=True)
        await self.join()
        self.restrict.assert_not_awaited()
        self.send.assert_not_awaited()
