import asyncio
import hashlib
import hmac
import json
import os
import re
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from urllib.parse import quote, urlencode, urlsplit

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

with patch.dict(os.environ, TELEGRAM_BOT_TOKEN="123456:test", SQLITE_DB_PATH=":memory:"):
    import main


def signed_data(uid, age=0):
    fields = {
        "auth_date": str(int(time.time()) - age),
        "user": json.dumps({"id": uid, "first_name": "Иван & Co", "username": f"user{uid}"}, ensure_ascii=False),
    }
    key = hmac.digest(b"WebAppData", main.BTOK.encode(), "sha256")
    text = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    fields["hash"] = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def headers(uid):
    return {"X-Telegram-Init-Data": quote(signed_data(uid))}


class MiniAppTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = main.SQLiteConnection(":memory:")
        self.addCleanup(self.db.close)
        self.enterContext(patch.object(main, "conn", self.db))
        self.enterContext(patch.object(main, "cursor", self.db.cursor()))
        self.enterContext(patch.dict(main._id_cache, clear=True))
        self.enterContext(patch.dict(main._names, clear=True))
        self.enterContext(patch.dict(main._unames, clear=True))
        app = web.Application()
        main.reg_app(app, urlsplit("https://example.org:8443/webhook"))
        self.arena = app[main.ARENA]
        self.client = TestClient(TestServer(app))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def test_assets_and_authentication(self):
        self.assertEqual(main.app_btn().web_app.url, "https://example.org:8443/app")
        self.assertEqual(main.app_btn(True).web_app.url, "https://example.org:8443/app?view=tasks")
        html = await (await self.client.get("/app")).text()
        filename = re.search(r'/indexapp_[0-9a-f]+\.js', html)[0]
        bundle = await (await self.client.get(filename, headers={"User-Agent": "curl/8.0"})).read()
        self.assertGreater(len(bundle), 10000)
        self.assertNotIn(b"initWebSocket", bundle)
        self.assertNotIn(b"renderCrashPlayers", bundle)
        self.assertNotIn(b"sourceMappingURL", bundle)
        self.assertNotIn("/static/games.js", html)
        for path in ("/static/games.js", "/public/games.js", "/main.py", filename + ".map",
                     "/.jsmaps/" + main.js_map(bundle).name, "/vendor/terser.js.gz"):
            self.assertEqual((await self.client.get(path)).status, 404, path)
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "restored"
            main.deob_js(bundle, output)
            for name in main.JSF:
                self.assertEqual((output / name).read_bytes(), (main.JSR / name).read_bytes())
            with self.assertRaises(FileExistsError):
                main.deob_js(bundle, output)
            with self.assertRaises(ValueError):
                main.deob_js(bundle + b"x", output)
        for ip, status in (("151.106.6.50", 200), ("78.154.103.27", 403)):
            response = await self.client.get("/indexapp_mines.js", headers={"CF-Connecting-IP": ip})
            self.assertEqual(response.status, status)
            if status == 200:
                self.assertEqual(await response.read(), bundle)
        for fields in ({"X-User-Id": "21"}, {"X-Telegram-Init-Data": quote(signed_data(21, 90000))},
                       {"X-Telegram-Init-Data": quote(signed_data(21) + "x")}):
            self.assertEqual((await self.client.get("/api/me", headers=fields)).status, 401)
        response = await self.client.get("/api/me", headers=headers(21))
        self.assertEqual((await response.json())["user"]["first_name"], "Иван & Co")

    async def test_winter_assets(self):
        for name, content_type in (("anon.png", "image/png"), ("snow.svg", "image/svg+xml")):
            response = await self.client.get("/static/" + name)
            self.assertEqual(response.status, 200)
            self.assertEqual(response.content_type, content_type)
            self.assertIn("max-age=86400", response.headers["Cache-Control"])
            self.assertEqual(await response.read(), (main.JSR / "public" / name).read_bytes())

    async def test_page_metadata(self):
        page = await self.client.get("/app", headers={"User-Agent": "curl/8.0"})
        html = await page.text()
        self.assertNotIn("<style", html)
        self.assertNotIn(" style=", html)
        self.assertIn('href="/static/m.css"', html)
        css = await self.client.get("/static/m.css")
        self.assertEqual(css.content_type, "text/css")
        self.assertNotIn(".fair-calc-status", await css.text())
        meta = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)[1])
        self.assertEqual(meta["@context"], "https://schema.org")
        self.assertEqual(meta["@type"], "Organization")
        self.assertEqual(meta["url"], "https://example.org:8443/app")
        self.assertEqual(meta["sameAs"], ["https://t.me/" + main.BNAME.lstrip("@")])
        self.assertEqual(meta["logo"], "https://example.org:8443/static/logo.svg")
        logo = await self.client.get(urlsplit(meta["logo"]).path)
        self.assertEqual(logo.content_type, "image/svg+xml")

    async def test_schema(self):
        response = await self.client.get("/schema.json", headers={"User-Agent": "curl/8.0"})
        schema = await response.json()
        self.assertEqual(schema["servers"], [{"url": "https://example.org:8443"}])
        self.assertNotIn(main.BTOK, json.dumps(schema))
        for path, methods in schema["paths"].items():
            url = path.format(round_id=1, user_id=1)
            for method, operation in methods.items():
                if "security" in operation and not operation["security"]:
                    continue
                res = await self.client.request(method, url)
                self.assertEqual(res.status, 401, url)

    async def test_bot_buttons(self):
        user = {"id": 815, "is_bot": False, "first_name": "Иван", "language_code": "ru"}
        with patch.object(main.bot.session, "make_request", return_value=True) as api:
            for i, command in enumerate(["/app", "/earn", "/arena", "/start arena", "/start earn"], 900):
                message = {"message_id": i, "from": user, "date": 1700000000, "text": command,
                           "chat": {"id": user["id"], "type": "private"}}
                await main.dp.feed_raw_update(main.bot, {"update_id": i, "message": message})
                api.assert_awaited_once()
                keyboard = api.await_args.args[1].reply_markup
                url = keyboard.inline_keyboard[0][0].web_app.url
                self.assertEqual(url, "https://example.org:8443/app" + ("?view=tasks" if "earn" in command else ""))
                api.reset_mock()

    async def test_upgrade(self):
        self.enterContext(patch.object(main, "ref_game"))
        uid=813
        auth=headers(uid)
        with self.db:
            self.db.execute("INSERT INTO users(user_id,balance,first_name) VALUES(?,1000,'User')",(uid,))
        url="/api/upgrade"
        self.assertEqual((await self.client.get(url)).status,401)
        body={"seq":1,"chance":500,"amount":100,"speed":"turbo","win":True,"payout":9999}
        for key,value in [("chance",19),("chance",801),("chance",25.0),("amount",True),("amount",0),("speed","invalid")]:
            r=await self.client.post(url,headers=auth,json={**body,key:value})
            self.assertEqual(r.status,400)
        self.assertEqual((await self.client.post(url,headers=auth,json=dict(body,amount=1001))).status,409)
        with patch.object(main.secrets,"token_hex",side_effect=["11"*12,"22"*32]):
            r=await self.client.post(url,headers=auth,json=body)
        d=await r.json()
        result=d["result"]
        roll=int(hmac.new(b"22"*32,("U"+"11"*12).encode(),hashlib.sha256).hexdigest()[:13],16)/16**13*100
        self.assertEqual(result["roll"],roll)
        self.assertEqual(result["multiplier"],1.88)
        self.assertEqual(d["balance"],900+(188 if .0946<=roll<=50 else 0))
        retry=await self.client.post(url,headers=auth,json=body)
        self.assertEqual(await retry.json(),d)
        self.assertEqual(main.user_stat(uid)["upgrade"],1)
        self.assertEqual((await self.client.post(url,headers=auth,json=dict(body,amount=200))).status,409)
        self.assertEqual((await self.client.post(url,headers=auth,json=dict(body,seq=2))).status,409)
        self.assertEqual((await (await self.client.get(url+"?mine=1",headers=headers(814))).json())["history"],[])
        await self.client.post("/api/anonymous",headers=auth,json={"anonymous":True})
        rows=(await (await self.client.get(url+"?q="+result["roundId"],headers=headers(814))).json())["history"]
        self.assertEqual(rows[0]["name"],"Аноним")
        self.assertNotIn("uid",rows[0])
        self.assertEqual((await self.client.get("/app/upgrade")).status,200)
        for file,mime in (("up.js","application/javascript"),("up.css","text/css"),("1.woff","font/woff"),("4.woff","font/woff"),("5.woff","font/woff")):
            asset=await self.client.get("/upgrade/"+file)
            self.assertEqual(asset.status,200)
            self.assertEqual(asset.content_type,mime)
            if mime=="font/woff":self.assertTrue((await asset.read()).startswith(b"wOFF"))

    async def test_pick_assets(self):
        page = await (await self.client.get("/app/pick")).text()
        self.assertIn('/assets/falling.css', page)
        self.assertIn('/assets/falling.js', page)
        self.assertEqual((await self.client.get("/assets/falling.css")).status, 200)
        bundle = await (await self.client.get("/assets/falling.js")).read()
        textures = set(re.findall(rb'/assets/[\w-]+\.(?:jpg|png)', bundle))
        self.assertEqual(len(textures), 19)
        for path in textures:
            response = await self.client.get(path.decode())
            self.assertEqual(response.status, 200, path)
            self.assertTrue(response.content_type.startswith("image/"))
            await response.read()
        for path in ("/assets/shared.js", "/assets/index.html", "/assets/falling.js.map"):
            self.assertEqual((await self.client.get(path)).status, 404)
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "restored"
            main.deob_js(bundle, output)
            for name in main.MJF:
                self.assertEqual((output / name).read_bytes(), (main.JSR / name).read_bytes())

    async def test_pick_settlement(self):
        self.enterContext(patch.object(main, "ref_game"))
        uid = 1101
        game = self.client.server.app[main.PICK]
        auth = headers(uid)
        with self.db:
            self.db.execute("INSERT INTO users(user_id,balance) VALUES (?,1000)", (uid,))
        res = await self.client.get("/api/pick", headers=auth)
        self.assertEqual((await res.json())["id"], 0)
        for amount in (0, 99, 2**53, 1.5, True, "500"):
            res = await self.client.post("/api/pick/play", headers=auth, json={"amount": amount, "id": 1})
            self.assertEqual(res.status, 400)
        body = {"amount": 100, "id": 1, "speed": 3, "seed": 0, "payout": 1000000}
        with patch.object(main.secrets, "randbits", return_value=2):
            res = await self.client.post("/api/pick/play", headers=auth, json=body)
        self.assertEqual(res.status, 200)
        result = await res.json()
        self.assertEqual(result["last"]["outcome"], "stone")
        self.assertEqual(result["last"]["ticks"], 443)
        self.assertEqual(result["last"]["payout"], 104)
        self.assertEqual(result["balance"], 1004)
        self.assertEqual(main.PickGame().state(uid)["last"], result["last"])
        self.assertEqual(game.count(), 1)
        again = await self.client.post("/api/pick/play", headers=auth, json=body)
        self.assertEqual((await again.json())["last"], result["last"])
        res = await self.client.post("/api/pick/play", headers=auth, json=dict(body, id=2))
        self.assertEqual(res.status, 409)
        self.assertEqual(main.user_stat(uid)["pick"], 1)
        self.assertEqual(main.get_user(uid)["balance"], 1004)

    async def test_pick_full_balance(self):
        self.enterContext(patch.object(main, "ref_game"))
        uid, amount = 1103, 12000000
        with self.db:
            self.db.execute("INSERT INTO users(user_id,balance) VALUES (?,?)", (uid, amount))
        url = "/api/pick/play"
        auth = headers(uid)
        res = await self.client.post(url, headers=auth, json={"amount": amount + 1, "id": 1})
        self.assertEqual(res.status, 409)
        body = {"amount": amount, "id": 1}
        with patch.object(main.secrets, "randbits", return_value=2):
            res = await self.client.post(url, headers=auth, json=body)
        self.assertEqual(res.status, 200)
        data = await res.json()
        self.assertEqual(data["last"]["bet"], amount)
        self.assertEqual(data["last"]["payout"], 12480000)
        self.assertEqual(data["balance"], 12480000)
        retry = await self.client.post(url, headers=auth, json=body)
        self.assertEqual((await retry.json())["balance"], data["balance"])

    async def test_minefree(self):
        self.enterContext(patch.object(main, "ref_game"))
        uid = 6025818386
        game = self.client.server.app[main.PICK]
        with self.db:
            self.db.executemany("INSERT INTO users(user_id,balance) VALUES (?,10000)", [(uid,), (42,)])

        async def cmd(who, text, num):
            msg = {"message_id": num, "date": 1700000000, "text": text,
                   "chat": {"id": who, "type": "private"},
                   "from": {"id": who, "first_name": "Test", "is_bot": False}}
            with patch.object(main.bot.session, "make_request", return_value=True) as send:
                await main.dp.feed_raw_update(main.bot, {"update_id": num, "message": msg})
                self.assertEqual(send.await_count, int(who == uid))

        async def play(who, num):
            body = {"id": num, "amount": 100, "free": True, "guaranteed": True}
            with patch.object(main.secrets, "randbits", return_value=0):
                res = await self.client.post("/api/pick/play", headers=headers(who), json=body)
            self.assertEqual(res.status, 200)
            return (await res.json())["last"]

        await cmd(42, "/minefree", 100)
        self.assertFalse(self.db.execute("SELECT 1 FROM pick_free").fetchone())
        await cmd(uid, "/minefree", 101)
        await cmd(42, "/minefree off", 102)
        self.assertEqual((await play(42, 1))["outcome"], "cross")
        win = await play(uid, 1)
        self.assertTrue(win["free"])
        self.assertEqual(win["outcome"], "diamond")
        self.assertGreater(win["upgrades"], 3)
        self.assertTrue(win["repairs"])
        self.assertGreater(win["ticks"], 10000)
        self.assertEqual(main.get_user(uid)["balance"], 9900 + win["payout"])
        await cmd(uid, "/minefree off", 103)
        self.assertEqual(main.PickGame().state(uid)["last"], win)
        self.assertEqual(await play(uid, 1), win)
        game.active.clear()
        normal = await play(uid, 2)
        self.assertFalse(normal["free"])
        self.assertEqual(normal["outcome"], "cross")

    async def test_cached_login_checks_expiry_and_ban(self):
        raw = signed_data(71)
        self.assertEqual(main.app_uid(raw).id, 71)
        with patch.dict(main._ban_uc, {71: {"is_perm": True}}):
            with self.assertRaises(web.HTTPForbidden):
                main.app_uid(raw)
        with patch.object(main.time, "time", return_value=time.time() + 87000):
            with self.assertRaises(web.HTTPUnauthorized):
                main.app_uid(raw)

    async def test_asset_cache(self):
        for path in ("/assets/falling.js", "/assets/falling.css", "/static/lottie_light.min.js"):
            r = await self.client.get(path, headers={"Accept-Encoding": "gzip"})
            raw = await r.read()
            self.assertEqual(r.headers["Content-Encoding"], "gzip")
            self.assertLess(r.content_length, len(raw))
            same = await self.client.get(path, headers={"If-None-Match": r.headers["ETag"]})
            self.assertEqual(same.status, 304)
            plain = await self.client.get(path, headers={"Accept-Encoding": "gzip;q=0"})
            self.assertNotIn("Content-Encoding", plain.headers)
            self.assertEqual(await plain.read(), raw)

    async def test_pick_pity(self):
        self.enterContext(patch.object(main, "ref_game"))
        game = self.client.server.app[main.PICK]
        uid = 1102
        with self.db:
            self.db.execute("INSERT INTO users(user_id,balance) VALUES (?,2000)", (uid,))
        with patch.object(main.secrets, "randbits", return_value=0):
            for number in range(1, 9):
                game.active.clear()
                result = await game.play(uid, {"amount": 100, "id": number})
                if number <= 7:
                    self.assertEqual(result["misses"], number)
                    self.assertEqual(result["last"]["outcome"], "cross")
            self.assertTrue(result["last"]["guaranteed"])
            self.assertNotEqual(result["last"]["outcome"], "cross")
            self.assertEqual(result["misses"], 0)
            for number, amount in ((9, 100), (10, 200)):
                game.active.clear()
                result = await game.play(uid, {"amount": amount, "id": number})
                self.assertEqual(result["misses"], 1)
            game.active.clear()
            with self.assertRaises(web.HTTPConflict):
                await game.play(uid, {"amount": 300000, "id": 11})
            self.assertEqual(game.state(uid)["id"], 10)

    async def test_crash_settlement(self):
        self.enterContext(patch.object(main, "ref_game"))
        game = self.client.server.app[main.CRASH]
        with patch.object(main.secrets, "token_hex", return_value="212"):
            game.begin(time.time())
        for uid in (81, 82):
            await self.client.get("/api/me", headers=headers(uid))
            with self.db:
                self.db.execute("UPDATE users SET balance=1000 WHERE user_id=?", (uid,))
            await self.client.post("/api/anonymous", headers=headers(uid), json={"anonymous": True})
            response = await self.client.post("/api/crash/1/bet", headers=headers(uid), json={"amount": 100})
            self.assertEqual(response.status, 200)
        other = await (await self.client.get("/api/crash", headers=headers(83))).json()
        self.assertIsNone(other["mine"])
        self.assertEqual(main.rnd_upd(self.client.server.app)["playing"], {"crash": 2, "arena": 0, "pick": 0, "upgrade": 0})
        public = other["crash"]
        self.assertIsNone(public["point"])
        self.assertNotIn("seed", public)
        self.assertNotIn("end", public)
        self.assertEqual([p["name"] for p in public["players"]], ["Аноним", "Аноним"])
        self.assertEqual(len({p["id"] for p in public["players"]}), 2)
        self.assertEqual(main.ArenaEngine().hidden, {81, 82})
        for action in ("bet", "cashout"):
            res = await self.client.post("/api/crash/1/" + action, headers=headers(81), json={"amount": 100})
            self.assertEqual(res.status, 409)
        game.round["start"] = time.time() - 1
        res = await self.client.post("/api/crash/1/cashout", headers=headers(81), json={})
        win = (await res.json())["mine"]["payout"]
        self.assertGreater(win, 100)
        self.assertEqual(main.rnd_upd(self.client.server.app)["playing"]["crash"], 1)
        res = await self.client.post("/api/crash/1/cashout", headers=headers(81), json={})
        self.assertEqual(res.status, 409)
        game.round["end"] = time.time()
        res = await self.client.post("/api/crash/1/cashout", headers=headers(82), json={})
        self.assertEqual(res.status, 409)
        self.assertEqual(main.rnd_upd(self.client.server.app)["playing"]["crash"], 0)
        restored = main.CrashGame()
        restored.advance(time.time())
        item = restored.history[0]
        self.assertEqual(hashlib.sha256(f'1:{item["seed"]}'.encode()).hexdigest(), public["hash"])
        self.assertEqual(item["point"], main.crash_x(item["seed"]))
        for uid, balance in ((81, 900 + win), (82, 900)):
            row = self.db.execute("SELECT balance, games FROM users WHERE user_id=?", (uid,)).fetchone()
            self.assertEqual(tuple(row), (balance, 1))

    async def test_round(self):
        await self.client.post("/api/anonymous", headers=headers(41), json={"anonymous": True})
        profile = await self.client.get("/api/me", headers=headers(41))
        cookie = profile.cookies["arena_session"].value
        ws = await self.client.ws_connect("/ws/arena", headers={"Cookie": f"arena_session={cookie}"})
        await ws.send_str("ping")
        update = await ws.receive_json(timeout=2)
        self.assertEqual(update["round"]["status"], "waiting")
        self.assertEqual(update["playing"], {"arena": 0, "crash": 0, "pick": 0, "upgrade": 0})
        for uid in (41, 42):
            self.assertEqual((await self.client.get("/api/me", headers=headers(uid))).status, 200)
            with self.db:
                self.db.execute("UPDATE users SET balance=5000 WHERE user_id=?", (uid,))
            response = await self.client.post("/rounds/1/join", headers=headers(uid),
                                              json={"amount": 1500, "user_id": 999})
            self.assertEqual(response.status, 200)
        active = await self.client.get("/rounds/active", headers=headers(42))
        self.assertEqual((await active.json())["playing"], {"arena": 2, "crash": 0, "pick": 0, "upgrade": 0})
        for path, amount in (("/rounds/2/join", 1000), ("/rounds/1/join", 9000), ("/rounds/1/join", -1)):
            response = await self.client.post(path, headers=headers(41), json={"amount": amount})
            self.assertEqual(response.status, 400)
        self.assertEqual(self.db.execute("SELECT SUM(balance) FROM users").fetchone()[0], 7000)
        arena = main.ArenaEngine()
        self.assertEqual(arena.current_round["totalBank"], 3000)
        arena.current_round["statusStartedAt"] -= 20
        arena.advance()
        self.assertEqual(arena.current_round["status"], "live")
        arena.current_round["statusStartedAt"] -= 10
        arena.advance()
        self.assertEqual(main.ArenaEngine().current_round["status"], "finished")
        self.assertEqual(self.db.execute("SELECT SUM(balance) FROM users").fetchone()[0], 10000)
        await self.client.post("/api/anonymous", headers=headers(41), json={"anonymous": False})
        res = await self.client.get("/api/arena/history", headers=headers(41))
        item = (await res.json())["history"][0]
        res = await self.client.get("/api/arena/replay/1", headers=headers(42))
        self.assertEqual((await res.json())["round"], item)
        self.assertNotIn("user41", json.dumps(item))
        self.assertNotIn(41, [z["playerId"] for z in item["zones"]])
        masked = next(p for p in item["players"] if p.get("anonymous"))
        self.assertEqual((masked["name"], masked["avatar"], masked["username"]), ("Аноним", "", ""))
        self.assertEqual(hashlib.sha256(f'1:{item["serverSeed"]}'.encode()).hexdigest(), item["roundHash"])
        await ws.close()

    async def test_promotions(self):
        with self.db:
            self.db.execute("INSERT INTO users(user_id, mp_balance) VALUES (51, 9)")
        message = SimpleNamespace(answer=AsyncMock())
        with (
            patch.object(main.bot, "get_chat", return_value=SimpleNamespace(id=-10052)),
            patch.object(main.bot, "get_chat_member", return_value=SimpleNamespace(status="administrator")),
        ):
            await main.fin_ppc(
                message, 51, "Аня", {"price": 3, "subs": 1}, -10052, "Канал", "promo_test",
            )
        self.assertEqual(main.get_user(51)["mp_balance"], 6)
        for uid in (51, 52, 53):
            tasks = (await (await self.client.get("/api/tasks", headers=headers(uid))).json())["tasks"]
            self.assertEqual(any(t["id"] == "p2p_1" for t in tasks), uid != 51)

        async def claim(uid):
            return await self.client.post("/api/tasks/check", headers=headers(uid), json={"task_id": "p2p_1"})

        async def subscribed(uid, target):
            await asyncio.sleep(0.01)
            return True

        with patch.object(main, "sub_check", return_value=False):
            self.assertEqual((await claim(52)).status, 400)
        with patch.object(main, "sub_check", subscribed), patch.object(main.bot, "send_message") as notify:
            self.assertEqual((await claim(51)).status, 409)
            result = await asyncio.gather(claim(52), claim(53))
            self.assertEqual(sorted(res.status for res in result), [200, 409])
            self.assertEqual((await claim(52)).status, 409)
            notify.assert_awaited_once()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM user_completed_tasks").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT SUM(mp_balance) FROM users").fetchone()[0], 9)
        self.assertEqual(self.db.execute("SELECT is_active FROM p2p_promotions").fetchone()[0], 0)
