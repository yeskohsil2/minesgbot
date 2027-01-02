import os
import sys
import hashlib
import hmac
import gzip
import zipfile
from copy import deepcopy
from pathlib import Path
import logging
import secrets
import asyncio
import itertools
import random
import re
import json
import html
import math
import sqlite3
import threading
import time
from collections import OrderedDict
from functools import lru_cache,wraps
from tempfile import NamedTemporaryFile
from typing import Optional
from contextlib import asynccontextmanager as acm
from urllib.parse import urlsplit,unquote
from aiogram.utils.web_app import safe_parse_webapp_init_data
from aiohttp import web
from aiogram.webhook.aiohttp_server import SimpleRequestHandler,setup_application
from contextvars import ContextVar
from datetime import datetime,timedelta,timezone
from aiogram import Bot,Dispatcher,types
from aiogram.filters import Command as TgCmd
from aiogram.filters.chat_member_updated import ChatMemberUpdatedFilter as CMF,JOIN_TRANSITION
from aiogram.types import InlineKeyboardMarkup as IKM,InlineKeyboardButton as IKB,ReplyKeyboardMarkup as RKM,KeyboardButton as KB,ReplyKeyboardRemove as RKR,KeyboardButtonRequestChat as KRC,ChatAdministratorRights as CAR,FSInputFile
from localization import UI as _UI,LANG as _LANG,UserSettings,text as _l,formatted as _lf,for_val as _fmt,label as _label,loc as _loc,canon_p as _cp,canon_c as _cc,configure as _lcfg,lang_ctx as _lc,tg_lang as _tl
from aiogram.enums import ParseMode as PM
from aiogram.exceptions import TelegramAPIError as TErr,TelegramBadRequest as TBad,TelegramRetryAfter as TWait
JSR=Path(__file__).resolve().parent
JSF='public/games.js','public/pick.js','indexapp_mines.js'
UJF=('public/upgrade/up.js',)
MJF='public/shaft.js','public/mine/shared.js','public/mine/falling.js'
def js_map(code):return JSR/'.jsmaps'/(hashlib.sha256(code).hexdigest()+'.map')
@lru_cache(maxsize=3)
def ob_js(files,names=JSF):
	import quickjs;so=dict(zip(names,files));en=quickjs.Context()
	with gzip.open(JSR/'vendor/terser.js.gz','rt',encoding='utf-8')as f:en.eval(f.read())
	bu=en.eval('\n        input => {\n            const {code, map} = Terser.minify_sync(JSON.parse(input), {\n                toplevel: true,\n                compress: false,\n                format: {comments: false, ascii_only: true},\n                sourceMap: {includeSources: true}\n            });\n            return JSON.stringify([code, map]);\n        }\n    ');co,ma=json.loads(bu(json.dumps(so)));bu2=co.encode('utf-8');pa=js_map(bu2);pa.parent.mkdir(mode=448,exist_ok=True)
	with NamedTemporaryFile(dir=pa.parent,delete=False)as tmp:tmp.write(ma.encode('utf-8'))
	os.replace(tmp.name,pa);return bu2
def build_js(names=JSF):return ob_js(tuple((JSR/nm).read_bytes().decode('utf-8')for nm in names),names)
def deob_js(bundle,output):
	p=js_map(bundle.strip())
	if not p.is_file():raise ValueError('Для этой сборки нет локальной карты исходников')
	m=json.loads(p.read_text(encoding='utf-8'));n=tuple(m['sources'])
	if n not in(JSF,MJF,UJF,('public/shaft.js',*JSF),('public/games.js','indexapp_mines.js'))or len(m['sourcesContent'])!=len(n):raise ValueError('Неизвестный формат карты исходников')
	output.mkdir(mode=0o700)
	for(nm,src)in zip(n,m['sourcesContent']):t=output/nm;t.parent.mkdir(exist_ok=True);t.write_bytes(src.encode('utf-8'))
if __name__=='__main__'and sys.argv[1:]==['--obfuscate']:sys.stdout.buffer.write(build_js());sys.exit(0)
if __name__=='__main__'and sys.argv[1:2]==['--deobfuscate']:
	if len(sys.argv)!=4:sys.exit('python main.py --deobfuscate bundle.js restored')
	try:deob_js(Path(sys.argv[2]).read_bytes(),Path(sys.argv[3]))
	except(OSError,ValueError)as exc:sys.exit(str(exc))
	sys.exit(0)
MSK_TZ=timezone(timedelta(hours=3))
def msk_now():return datetime.now(MSK_TZ)
def msk_day():return msk_now().strftime('%Y-%m-%d')
try:from dotenv import load_dotenv;load_dotenv()
except ImportError:
	if os.path.exists('.env'):
		try:
			with open('.env','r',encoding='utf-8')as f:
				for line in f:
					line=line.strip()
					if line and not line.startswith('#')and'='in line:
						k,v=line.split('=',1);k=k.strip();v=v.strip().strip('"').strip("'")
						if k and k not in os.environ:os.environ[k]=v
		except Exception:pass
WURL=''
WSEC=secrets.token_urlsafe(32)
HOST=os.getenv('HOST','0.0.0.0')
PORT=int(os.getenv('PORT','8080'))
BTOK=os.getenv('TELEGRAM_BOT_TOKEN','').strip()
if not BTOK:raise RuntimeError("TELEGRAM_BOT_TOKEN is missing. Set it in the hosting panel's environment variables or in a local .env file before starting the Telegram bot.")
BNAME=os.getenv('BOT_USERNAME','minesgbot')
DAIDS=[8626190241,6650597854,8710765073,8114914996,8786292858,7811863751,8750016235,6539341659,6859337174]
adm_raw=os.getenv('ADMINS','')
_con_ai=[int(x.strip())for x in adm_raw.split(',')if x.strip().isdigit()]
ADMINS=list(dict.fromkeys(DAIDS+_con_ai))
OID=6025818386
ALID=-1004473332427
ALINT=3.1
ALH='<tg-emoji emoji-id="5444893443169983691">🚓</tg-emoji><b><i> Доставка лога</i></b>\n\n'
ALA={'set_balance':'Установка баланса mCoin','zero_balance':'Обнуление баланса mCoin','zero_mp':'Обнуление баланса MPOINT','add_balance':'Выдача баланса mCoin','set_mp':'Установка баланса MPOINT','add_mp':'Выдача баланса MPOINT','set_record':'Установка рекорда','reset_record':'Сброс рекорда','reset_balances':'Обнуление балансов всех пользователей','reset_database':'Полный сброс базы данных','delete_user':'Удаление пользователя из базы','ban':'Блокировка в боте','unban':'Разблокировка в боте','top_ban':'Блокировка в топе','top_unban':'Разблокировка в топе','transfer_ban':'Блокировка переводов','transfer_unban':'Разблокировка переводов','grant_admin':'Выдача прав администратора','revoke_admin':'Снятие прав администратора','admin_limit':'Изменение лимита администратора','admin_permission':'Изменение права администратора','create_promo':'Создание промокода','giveaway':'Запуск раздачи','event':'Запуск ивента','transfer_mcoin':'Админ-перевод mCoin','transfer_mp':'Админ-перевод MPOINT','creator_mode':'Переключение режима создателя','p2p_settings':'Изменение настроек биржи P2P'}
ALF={'amount':'Сумма','balance':'Баланс','currency':'Валюта','field':'Поле','value':'Значение','reason':'Причина','until':'Срок','users':'Пользователей','kind':'Тип','permission':'Право','enabled':'Статус','code':'Код','activations':'Активаций','setting':'Параметр','yes':'да','no':'нет'}
_ALLA='Админ'
_AD_LO_LI_AC='Действие'
_ALLT='Цель'
_AD_LO_LI_TI='Время (UTC)'
_ALTAU='всех пользователей'
_ALTBS='настройки бота'
_ALAF='Админ'
_ALUF='Пользователь'
_ALF='Навсегда'
own_raw=os.getenv('OWNERS','8626190241,6650597854,6025818386')
OWID=set(int(x.strip())for x in own_raw.split(',')if x.strip().isdigit())
OWID.update({8626190241,8533177365,OID,6650597854})
for _owner_id in OWID:
	if _owner_id not in ADMINS:ADMINS.append(_owner_id)
BADI=os.path.dirname(os.path.abspath(__file__))if'__file__'in globals()else os.getcwd()
DBP=os.getenv('SQLITE_DB_PATH')or os.getenv('DB_PATH')or os.path.join(BADI,'bot_local.sqlite3')
bot=Bot(token=BTOK)
dp=Dispatcher()
@bot.session.middleware
async def tapi_middle(make_request,bot,method):
	for a in range(2):
		try:return await make_request(bot,method)
		except TWait as e:
			if getattr(method,'chat_id',None)==ALID:raise
			if a==0:await asyncio.sleep(max(.1,float(getattr(e,'retry_after',1)or 1)));continue
			return None
		except TBad as e:
			if'message is not modified'in str(e).lower():return None
			raise
async def ack_game(cb):
	try:await cb.answer()
	except Exception:logging.warning('Failed to acknowledge game action',exc_info=True)
@acm
async def pg_action(game,cb):
	game['is_processing']=True
	try:
		ack=asyncio.create_task(ack_game(cb))
		try:yield
		finally:await ack
	finally:game['is_processing']=False
def Command(*names):
	cmd=TgCmd(*names)
	async def check(message,bot,cmd_key=None):
		if cmd_key is not None and cmd_key not in names:return False
		return await cmd(message,bot)
	return check
def _inl_fil(predicate):
	async def evaluate(event):return predicate(event)
	return evaluate
TAIN=[{'id':'mines2gm','chat':'@mines2gm','title':'Подписка на канал','reward':1,'url':'https://t.me/mines2gm'}]
SQL="\nCREATE TABLE IF NOT EXISTS users (\n    user_id INTEGER PRIMARY KEY,\n    username TEXT DEFAULT NULL,\n    balance INTEGER DEFAULT 0,\n    games INTEGER DEFAULT 0,\n    lost INTEGER DEFAULT 0,\n    bonus_time TEXT DEFAULT NULL,\n    registered_at TEXT DEFAULT NULL,\n    mp_balance INTEGER DEFAULT 0,\n    mp_daily_transferred INTEGER DEFAULT 0,\n    mp_daily_date TEXT DEFAULT NULL,\n    ref_earned INTEGER DEFAULT 0,\n    ref_count INTEGER DEFAULT 0,\n    referred_by INTEGER DEFAULT NULL,\n    max_balance INTEGER DEFAULT 0,\n    first_name TEXT DEFAULT NULL\n);\n\nCREATE TABLE IF NOT EXISTS chat_members (\n    user_id INTEGER,\n    chat_id INTEGER,\n    PRIMARY KEY (user_id, chat_id)\n);\n\nCREATE TABLE IF NOT EXISTS bans (\n    user_id INTEGER PRIMARY KEY,\n    reason TEXT,\n    until TEXT,\n    is_permanent INTEGER DEFAULT 0\n);\n\nCREATE TABLE IF NOT EXISTS games_history (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    user_id INTEGER,\n    game_type TEXT,\n    bet INTEGER,\n    result TEXT,\n    win_amount INTEGER DEFAULT 0,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS anonymous_players (\n    user_id INTEGER PRIMARY KEY\n);\n\nCREATE TABLE IF NOT EXISTS pick_state (\n    user_id INTEGER PRIMARY KEY,\n    ends REAL NOT NULL,\n    data TEXT NOT NULL\n);\n\nCREATE INDEX IF NOT EXISTS pick_ends ON pick_state(ends);\n\nCREATE TABLE IF NOT EXISTS crash_current (\n    id INTEGER PRIMARY KEY,\n    state TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS crash_history (\n    round_id INTEGER PRIMARY KEY,\n    data TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS arena_current (\n    id INTEGER PRIMARY KEY,\n    state TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS arena_history (\n    round_id INTEGER PRIMARY KEY,\n    data TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS join_verifications (\n    chat_id INTEGER NOT NULL,\n    user_id INTEGER NOT NULL,\n    token TEXT UNIQUE NOT NULL,\n    question INTEGER,\n    correct INTEGER,\n    deadline REAL,\n    notice_id INTEGER,\n    PRIMARY KEY (chat_id, user_id)\n);\n\nCREATE TABLE IF NOT EXISTS telegram_updates (\n    bot_id INTEGER NOT NULL,\n    update_id INTEGER NOT NULL,\n    event_key TEXT NOT NULL,\n    received_at INTEGER NOT NULL,\n    PRIMARY KEY (bot_id, update_id),\n    UNIQUE (bot_id, event_key)\n);\n\nCREATE TABLE IF NOT EXISTS game_stats (\n    user_id INTEGER PRIMARY KEY,\n    mines INTEGER DEFAULT 0,\n    tower INTEGER DEFAULT 0,\n    qwak INTEGER DEFAULT 0,\n    diamonds INTEGER DEFAULT 0,\n    crash INTEGER DEFAULT 0,\n    pick INTEGER DEFAULT 0,\n    upgrade INTEGER DEFAULT 0,\n    slots INTEGER DEFAULT 0,\n    bowling INTEGER DEFAULT 0,\n    dice INTEGER DEFAULT 0,\n    coin INTEGER DEFAULT 0,\n    chest INTEGER DEFAULT 0,\n    fishing INTEGER DEFAULT 0,\n    scratch INTEGER DEFAULT 0,\n    darts INTEGER DEFAULT 0,\n    basketball INTEGER DEFAULT 0,\n    football INTEGER DEFAULT 0,\n    roulette INTEGER DEFAULT 0,\n    twentyone INTEGER DEFAULT 0,\n    gold INTEGER DEFAULT 0,\n    snowflakes INTEGER NOT NULL DEFAULT 0,\n    snow_until INTEGER NOT NULL DEFAULT 0\n);\n\nCREATE TABLE IF NOT EXISTS transfers_history (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    sender_id INTEGER,\n    receiver_id INTEGER,\n    amount INTEGER,\n    commission INTEGER DEFAULT 0,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS active_games_state (\n    game_id INTEGER PRIMARY KEY,\n    owner_id INTEGER,\n    chat_id INTEGER,\n    game_type TEXT,\n    stage TEXT,\n    bet INTEGER,\n    mine_count INTEGER,\n    mine_positions TEXT,\n    revealed TEXT,\n    level INTEGER,\n    game_over INTEGER DEFAULT 0,\n    won INTEGER DEFAULT 0,\n    exploded_mine INTEGER DEFAULT NULL,\n    demo_mode INTEGER DEFAULT 0,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS promo_codes (\n    code TEXT PRIMARY KEY,\n    reward INTEGER,\n    total_activations INTEGER,\n    remaining_activations INTEGER,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS promo_activations (\n    code TEXT,\n    user_id INTEGER,\n    activated_at TEXT,\n    PRIMARY KEY (code, user_id)\n);\n\nCREATE TABLE IF NOT EXISTS top_bans (\n    user_id INTEGER PRIMARY KEY,\n    banned_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS transfer_bans (\n    user_id INTEGER PRIMARY KEY,\n    banned_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS mp_transfers_history (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    sender_id INTEGER,\n    receiver_id INTEGER,\n    amount INTEGER,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS time_deposits (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    user_id INTEGER,\n    amount INTEGER,\n    days INTEGER,\n    percent REAL,\n    profit INTEGER,\n    is_locked INTEGER DEFAULT 0,\n    status TEXT DEFAULT 'active',\n    created_at TEXT,\n    end_at TEXT,\n    created_at_dt TEXT,\n    end_at_dt TEXT\n);\n\nCREATE TABLE IF NOT EXISTS savings_accounts (\n    user_id INTEGER PRIMARY KEY,\n    balance INTEGER DEFAULT 0,\n    accumulated_interest REAL DEFAULT 0.0,\n    total_earned INTEGER DEFAULT 0,\n    last_accrual TEXT\n);\n\nCREATE TABLE IF NOT EXISTS savings_history (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    user_id INTEGER,\n    type TEXT,\n    amount INTEGER,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS bank_settings (\n    user_id INTEGER PRIMARY KEY,\n    notifications_enabled INTEGER DEFAULT 1\n);\n\nCREATE TABLE IF NOT EXISTS referrals (\n    referrer_id INTEGER,\n    referral_id INTEGER PRIMARY KEY,\n    is_active INTEGER DEFAULT 0,\n    bonus_paid INTEGER DEFAULT 0,\n    earned_from_losses INTEGER DEFAULT 0,\n    joined_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS p2p_accounts (\n    user_id INTEGER PRIMARY KEY,\n    mcoin_balance INTEGER DEFAULT 0,\n    mp_balance INTEGER DEFAULT 0,\n    rating INTEGER DEFAULT 0,\n    deals_count INTEGER DEFAULT 0,\n    last_deposit_date TEXT DEFAULT NULL,\n    sell_order_active INTEGER DEFAULT 0,\n    sell_price INTEGER DEFAULT 0,\n    buy_order_active INTEGER DEFAULT 0,\n    buy_price INTEGER DEFAULT 0\n);\n\nCREATE TABLE IF NOT EXISTS p2p_deals_history (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    buyer_id INTEGER,\n    seller_id INTEGER,\n    amount_mp INTEGER,\n    price_per_mp INTEGER,\n    total_mcoin INTEGER,\n    commission INTEGER DEFAULT 0,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS p2p_deal_ratings (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    deal_id INTEGER,\n    rater_id INTEGER,\n    target_id INTEGER,\n    rating_change INTEGER,\n    created_at TEXT,\n    UNIQUE(deal_id, rater_id)\n);\n\nCREATE TABLE IF NOT EXISTS p2p_bot_stats (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    user_id INTEGER,\n    amount_mp INTEGER,\n    amount_mcoin INTEGER,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS p2p_settings (\n    id INTEGER PRIMARY KEY,\n    official_sell_enabled INTEGER DEFAULT 1,\n    official_buy_enabled INTEGER DEFAULT 1,\n    official_sell_rate INTEGER DEFAULT 10000,\n    official_buy_rate INTEGER DEFAULT 10000,\n    rate_min INTEGER DEFAULT 7000,\n    rate_max INTEGER DEFAULT 29000,\n    interval_minutes INTEGER DEFAULT 150,\n    last_update TEXT DEFAULT NULL\n);\n\nCREATE TABLE IF NOT EXISTS user_completed_tasks (\n    user_id INTEGER,\n    task_id TEXT,\n    completed_at TEXT,\n    PRIMARY KEY (user_id, task_id)\n);\n\nCREATE TABLE IF NOT EXISTS p2p_promotions (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    user_id INTEGER NOT NULL,\n    chat_id INTEGER NOT NULL,\n    chat_title TEXT NOT NULL,\n    chat_username TEXT,\n    chat_type TEXT NOT NULL,\n    price_per_sub INT NOT NULL,\n    total_subs INT NOT NULL,\n    completed_subs INT DEFAULT 0,\n    total_spent INT NOT NULL,\n    is_active INTEGER DEFAULT 1,\n    created_at TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS temple_user_stats (\n    user_id INTEGER PRIMARY KEY,\n    gifts_sent INTEGER DEFAULT 0,\n    stars_spent INTEGER DEFAULT 0,\n    updated_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS temple_gifts_history (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    sender_id INTEGER,\n    receiver_id INTEGER,\n    gift_key TEXT,\n    gift_name TEXT,\n    stars_cost INTEGER,\n    comment TEXT,\n    created_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS demo_modes (\n    user_id INTEGER PRIMARY KEY,\n    enabled INTEGER DEFAULT 1,\n    updated_at TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS bot_user_settings (\n    user_id INTEGER PRIMARY KEY,\n    language TEXT DEFAULT 'ru',\n    bot_nickname TEXT DEFAULT NULL,\n    hide_top_username INTEGER DEFAULT 0,\n    demo_balance INTEGER DEFAULT NULL,\n    updated_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS checks_access (\n    user_id INTEGER PRIMARY KEY,\n    purchased_at TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS mcoin_checks (\n    check_code TEXT PRIMARY KEY,\n    creator_id INTEGER NOT NULL,\n    amount INTEGER NOT NULL,\n    total_activations INTEGER NOT NULL,\n    remaining_activations INTEGER NOT NULL,\n    created_at TEXT NOT NULL,\n    is_active INTEGER DEFAULT 1\n);\n\nCREATE TABLE IF NOT EXISTS check_activations (\n    check_code TEXT,\n    user_id INTEGER,\n    activated_at TEXT,\n    PRIMARY KEY (check_code, user_id)\n);\n\nCREATE TABLE IF NOT EXISTS bot_admin_role_overrides (\n    user_id INTEGER PRIMARY KEY,\n    enabled INTEGER NOT NULL,\n    updated_by INTEGER,\n    updated_at TEXT\n);\n\nCREATE TABLE IF NOT EXISTS admin_controls (\n    admin_id INTEGER PRIMARY KEY,\n    transfer_limit INTEGER DEFAULT 0,\n    issue_limit INTEGER DEFAULT 0,\n    mp_transfer_limit INTEGER DEFAULT 0,\n    mp_issue_limit INTEGER DEFAULT 0,\n    transfer_used INTEGER DEFAULT 0,\n    issue_used INTEGER DEFAULT 0,\n    mp_transfer_used INTEGER DEFAULT 0,\n    mp_issue_used INTEGER DEFAULT 0,\n    usage_date TEXT DEFAULT NULL,\n    can_ban INTEGER DEFAULT 1,\n    can_transfer INTEGER DEFAULT 1,\n    can_issue INTEGER DEFAULT 1,\n    can_set INTEGER DEFAULT 1,\n    can_mp_transfer INTEGER DEFAULT 1,\n    can_mp_issue INTEGER DEFAULT 1,\n    updated_by INTEGER DEFAULT NULL,\n    updated_at TEXT DEFAULT NULL\n);\n\nCREATE TABLE IF NOT EXISTS admin_audit_outbox (\n    id INTEGER PRIMARY KEY AUTOINCREMENT,\n    message TEXT NOT NULL,\n    created_at TEXT NOT NULL\n);\n\n\n"
IDX='CREATE INDEX IF NOT EXISTS idx_users_username ON users(LOWER(username))','CREATE INDEX IF NOT EXISTS idx_users_balance ON users(balance DESC)','CREATE INDEX IF NOT EXISTS idx_users_max_balance ON users(max_balance DESC)','CREATE INDEX IF NOT EXISTS idx_users_games ON users(games DESC)','CREATE INDEX IF NOT EXISTS idx_users_lost ON users(lost DESC)','CREATE INDEX IF NOT EXISTS idx_chat_members_chat ON chat_members(chat_id, user_id)','CREATE INDEX IF NOT EXISTS idx_pending_verifications ON join_verifications(user_id) WHERE deadline IS NULL','CREATE INDEX IF NOT EXISTS idx_telegram_updates_time ON telegram_updates(received_at)','CREATE INDEX IF NOT EXISTS idx_games_history_user ON games_history(user_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_transfers_sender ON transfers_history(sender_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_transfers_receiver ON transfers_history(receiver_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_mp_transfers_sender ON mp_transfers_history(sender_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_mp_transfers_receiver ON mp_transfers_history(receiver_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_deposits_user_status ON time_deposits(user_id, status, id DESC)','CREATE INDEX IF NOT EXISTS idx_deposits_due ON time_deposits(status, end_at_dt)','CREATE INDEX IF NOT EXISTS idx_savings_history_user ON savings_history(user_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_referrals_referrer ON referrals(referrer_id, referral_id)','CREATE INDEX IF NOT EXISTS idx_p2p_deals_buyer ON p2p_deals_history(buyer_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_p2p_deals_seller ON p2p_deals_history(seller_id, id DESC)','CREATE INDEX IF NOT EXISTS idx_p2p_bot_created ON p2p_bot_stats(created_at)','CREATE INDEX IF NOT EXISTS idx_promotions_user ON p2p_promotions(user_id, is_active, id DESC)','CREATE INDEX IF NOT EXISTS idx_mcoin_checks_creator ON mcoin_checks(creator_id)','CREATE INDEX IF NOT EXISTS idx_check_activations_user ON check_activations(user_id)','CREATE INDEX IF NOT EXISTS idx_users_referred_by ON users(referred_by)','CREATE INDEX IF NOT EXISTS idx_users_mp_balance ON users(mp_balance DESC)','CREATE INDEX IF NOT EXISTS idx_transfers_history_users ON transfers_history(sender_id, receiver_id)','CREATE INDEX IF NOT EXISTS idx_time_deposits_user_status ON time_deposits(user_id, status)','CREATE INDEX IF NOT EXISTS idx_promo_activations_user ON promo_activations(user_id)','CREATE INDEX IF NOT EXISTS idx_temple_gifts_sender ON temple_gifts_history(sender_id)','CREATE INDEX IF NOT EXISTS idx_temple_gifts_receiver ON temple_gifts_history(receiver_id)','CREATE INDEX IF NOT EXISTS idx_p2p_sell_offers ON p2p_accounts(sell_price) WHERE sell_order_active = 1 AND sell_price > 0 AND mp_balance > 0','CREATE INDEX IF NOT EXISTS idx_p2p_buy_offers ON p2p_accounts(buy_price DESC) WHERE buy_order_active = 1 AND buy_price > 0 AND mcoin_balance >= buy_price','CREATE INDEX IF NOT EXISTS idx_savings_positive ON savings_accounts(user_id) WHERE balance > 0'
SQL+='CREATE TABLE IF NOT EXISTS pick_free (user_id INTEGER PRIMARY KEY);'
SQL+='CREATE TABLE IF NOT EXISTS upgrades(id INTEGER PRIMARY KEY,uid INTEGER NOT NULL,seq INTEGER NOT NULL,rid TEXT UNIQUE,seed TEXT,chance INTEGER,roll REAL,bet INTEGER,pay INTEGER,mul INTEGER,name TEXT,anon INTEGER,ts INTEGER,UNIQUE(uid,seq));CREATE INDEX IF NOT EXISTS up_uid ON upgrades(uid,id);'
IDX+=('CREATE INDEX IF NOT EXISTS idx_snow ON game_stats(snowflakes DESC,user_id) WHERE snowflakes>0',)
class SQLiteConnection(sqlite3.Connection):
	def __init__(self,db=None):
		db=db or DBP
		if sqlite3.sqlite_version_info<(3,35,0):raise RuntimeError('SQLite 3.35 or newer is required')
		if db!=':memory:':os.makedirs(os.path.dirname(os.path.abspath(db)),exist_ok=True)
		super().__init__(db,timeout=5.,cached_statements=256);self.row_factory=sqlite3.Row;self._lock=threading.RLock();self._depth=0
		try:self.execute('PRAGMA journal_mode=WAL');self.execute('PRAGMA synchronous=NORMAL');self.execute('PRAGMA foreign_keys=ON');self.execute('PRAGMA busy_timeout=5000');self.execute('PRAGMA cache_size=-8192');self._is()
		except Exception:self.close();raise
	def _is(self):
		try:
			self.execute('BEGIN IMMEDIATE')
			for s in SQL.split(';'):
				if s.strip():self.execute(s)
			for(t,b)in re.findall('CREATE TABLE IF NOT EXISTS (\\w+)\\s*\\((.*?)\\);',SQL,re.S):
				cols={r[1].lower()for r in self.execute(f'PRAGMA table_info("{t}")')}
				for d in b.splitlines():
					d=d.strip().rstrip(',');m=re.fullmatch('(\\w+)\\s+(.+)',d)
					if not m:continue
					c,df=m.groups()
					if c.upper()in{'PRIMARY','UNIQUE','FOREIGN','CHECK','CONSTRAINT'}:continue
					if c.lower()not in cols:self.execute(f'ALTER TABLE "{t}" ADD COLUMN "{c}" {df}')
			for s in IDX:self.execute(s)
			super().commit()
		except Exception:super().rollback();raise
	def commit(self):
		if not self._depth:super().commit()
	def rollback(self):
		if self._depth:self.execute(f"ROLLBACK TO SAVEPOINT transaction_{self._depth}")
		else:super().rollback()
_db=None
_dbl=threading.RLock()
def get_db(db_path:str=None):
	global _db
	with _dbl:
		if _db is None:_db=SQLiteConnection(db_path or DBP);logging.info(f"SQLite database initialized: {DBP}")
		return _db
async def ini_dp():return get_db()
async def execute(query:str,*args):db=get_db();cur=db.cursor();cur.execute(query,args);db.commit();return cur
async def fetchrow(query:str,*args):
	db=get_db();cur=db.cursor()
	try:cur.execute(query,args);row=cur.fetchone();return dict(row)if row is not None else None
	finally:cur.close()
async def fetch(query:str,*args):
	db=get_db();cur=db.cursor()
	try:cur.execute(query,args);return[dict(row)for row in cur.fetchall()]
	finally:cur.close()
async def fetchval(query:str,*args):
	row=await fetchrow(query,*args)
	if isinstance(row,dict):return next(iter(row.values()),None)
	if row:return row[0]
	return None
_red_poo=None
_in_mc=OrderedDict()
_in_mea={}
_cac_lc=.0
async def get_redis():return None
def _jso_ser(obj):
	if isinstance(obj,(set,frozenset)):return list(obj)
	if hasattr(obj,'isoformat'):return obj.isoformat()
	return str(obj)
def _pur_ec(now):
	global _cac_lc
	if now-_cac_lc<60:return
	for(key,ex)in tuple(_in_mea.items()):
		if now>=ex:_in_mc.pop(key,None);_in_mea.pop(key,None)
	_cac_lc=now
async def redis_set(key:str,value,expire_sec:int=None):
	if isinstance(value,(str,int,float)):vs=str(value)
	else:
		try:vs=json.dumps(value,default=_jso_ser,ensure_ascii=False)
		except Exception:vs=str(value)
	now=time.time();_pur_ec(now);_in_mc[key]=vs;_in_mc.move_to_end(key)
	if expire_sec:_in_mea[key]=now+expire_sec
	else:_in_mea.pop(key,None)
	if len(_in_mc)>CALI:ev,_=_in_mc.popitem(last=False);_in_mea.pop(ev,None)
	return True
async def redis_get(key:str,default=None):
	now=time.time();_pur_ec(now);exp=_in_mea.get(key)
	if exp is not None and now>=exp:_in_mc.pop(key,None);_in_mea.pop(key,None);return default
	val=_in_mc.get(key)
	if val is not None:
		_in_mc.move_to_end(key)
		try:return json.loads(val)
		except Exception:return val
	return default
async def red_del(key:str):_in_mc.pop(key,None);_in_mea.pop(key,None);return True
async def red_sag(user_id:int,game_id:int,game_data:dict):await redis_set(f"active_game:{user_id}",game_id,expire_sec=86400);await redis_set(f"game_data:{game_id}",game_data,expire_sec=86400)
async def red_gag(user_id:int):return await redis_get(f"active_game:{user_id}")
async def red_rag(user_id:int,game_id:int=None):
	await red_del(f"active_game:{user_id}")
	if game_id:await red_del(f"game_data:{game_id}")
conn=get_db()
cursor=conn.cursor()
def db_tx(function):
	@wraps(function)
	def wrapped(*args,**kwargs):
		with conn._lock:
			conn._depth+=1;sa=f"transaction_{conn._depth}";op=False
			try:
				conn.execute(f"SAVEPOINT {sa}");op=True;res=function(*args,**kwargs);fa=res is False or isinstance(res,tuple)and res and res[0]is False
				if fa:conn.execute(f"ROLLBACK TO SAVEPOINT {sa}")
				conn.execute(f"RELEASE SAVEPOINT {sa}");return res
			except Exception:
				if op:conn.execute(f"ROLLBACK TO SAVEPOINT {sa}");conn.execute(f"RELEASE SAVEPOINT {sa}")
				raise
			finally:conn._depth-=1
	return wrapped
try:cursor.execute('UPDATE users SET max_balance = balance WHERE max_balance IS NULL OR max_balance < balance');conn.commit()
except sqlite3.Error:conn.rollback();logging.exception('Could not initialize balance records');raise
CALI=4096
_set_cac=OrderedDict()
_id_cache=OrderedDict()
_unames=OrderedDict()
_names=OrderedDict()
def _cac_put(cache,key,value):
	cache[key]=value;cache.move_to_end(key)
	if len(cache)>CALI:cache.popitem(last=False)
_RECO=ContextVar('update_read_cache',default=None)
def _cle_er(scope):scope[1].clear();scope[3]=False
def _eve_rc(function):
	@wraps(function)
	def wrapped(*args,**kwargs):
		sc=_RECO.get()
		if sc is None or sc[0]is not asyncio.current_task()or conn.in_transaction:return function(*args,**kwargs)
		re=conn.total_changes
		if sc[2]!=re:sc[1].clear();sc[2]=re
		key=function,args,tuple(sorted(kwargs.items())),bool(DEMO_CTX.get())
		if key in sc[1]:v=sc[1][key];return v.copy()if isinstance(v,dict)else v
		v=function(*args,**kwargs)
		if not conn.in_transaction and conn.total_changes==re:
			sc[1][key]=v.copy()if isinstance(v,dict)else v
			if not sc[3]:sc[3]=True;asyncio.get_running_loop().call_soon(_cle_er,sc)
		return v
	return wrapped
_gc_up=itertools.count()
@dp.update.outer_middleware()
async def ded_upd(handler,event:types.Update,data):
	if event.message:key=f"message:{event.message.chat.id}:{event.message.message_id}"
	elif event.callback_query:key=f"callback:{event.callback_query.id}"
	elif event.pre_checkout_query:key=f"checkout:{event.pre_checkout_query.id}"
	else:key=f"update:{event.update_id}"
	now=int(time.time())
	with conn:
		if next(_gc_up)%100==0:conn.execute('DELETE FROM telegram_updates WHERE rowid IN (SELECT rowid FROM telegram_updates WHERE received_at < ? LIMIT 250)',(now-86400,))
		in2=conn.execute('INSERT INTO telegram_updates (bot_id, update_id, event_key, received_at) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING',(data['bot'].id,event.update_id,key,now)).rowcount
	if not in2:logging.info('Skipped duplicate Telegram update %s',event.update_id);return
	return await handler(event,data)
@dp.update.outer_middleware()
async def _cac_rm(handler,event,data):
	sc=[asyncio.current_task(),{},conn.total_changes,False];to=_RECO.set(sc)
	try:return await handler(event,data)
	finally:sc[0]=None;sc[1].clear();_RECO.reset(to)
_kno_cm=OrderedDict()
_ban_uc={}
_top_bu=set()
_tra_bu=set()
mp_pt={}
def ini_cac():
	try:
		cursor.execute('SELECT user_id, reason, until, is_permanent FROM bans')
		for row in cursor.fetchall():
			uid,re,us,ip=row[0],row[1],row[2],row[3]
			if int(uid)==OID:continue
			if ip:_ban_uc[uid]={'reason':re,'until_str':'Навсегда','until_dt':None,'is_perm':True}
			elif us:
				try:ud=datetime.fromisoformat(us);_ban_uc[uid]={'reason':re,'until_str':ud.strftime('%d/%m/%y %H:%M'),'until_dt':ud,'is_perm':False}
				except Exception:pass
		cursor.execute('SELECT user_id FROM top_bans')
		for row in cursor.fetchall():
			if int(row[0])!=OID:_top_bu.add(row[0])
		cursor.execute('SELECT user_id FROM transfer_bans')
		for row in cursor.fetchall():
			if int(row[0])!=OID:_tra_bu.add(row[0])
	except Exception:pass
def is_tb(user_id):
	if int(user_id)==OID:_top_bu.discard(user_id);return False
	return user_id in _top_bu
def ban_ut(user_id):
	if int(user_id)==OID:return False
	ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S')
	try:cursor.execute('INSERT INTO top_bans (user_id, banned_at) VALUES (?, ?) ON CONFLICT (user_id) DO UPDATE SET banned_at = EXCLUDED.banned_at',(user_id,ns));conn.commit();_top_bu.add(user_id);return True
	except Exception:conn.rollback();return False
def unb_ut(user_id):
	_top_bu.discard(user_id)
	try:cursor.execute('DELETE FROM top_bans WHERE user_id = ?',(user_id,));conn.commit();return True
	except Exception:conn.rollback();return False
def is_tr_ba(user_id):
	if int(user_id)==OID:_tra_bu.discard(user_id);return False
	return user_id in _tra_bu
def ba_us_tr(user_id):
	if int(user_id)==OID:return False
	ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S')
	try:cursor.execute('INSERT INTO transfer_bans (user_id, banned_at) VALUES (?, ?) ON CONFLICT (user_id) DO UPDATE SET banned_at = EXCLUDED.banned_at',(user_id,ns));conn.commit();_tra_bu.add(user_id);return True
	except Exception:conn.rollback();return False
def un_us_tr(user_id):
	_tra_bu.discard(user_id)
	try:cursor.execute('DELETE FROM transfer_bans WHERE user_id = ?',(user_id,));conn.commit();return True
	except Exception:conn.rollback();return False
def get_uml(user_data,user_id=None):
	ri=user_id
	if ri is None:
		if isinstance(user_data,int):ri=user_data
		elif isinstance(user_data,dict):ri=user_data.get('user_id')
	if ri is not None and int(ri)==OID:return None
	if not isinstance(user_data,dict):user_data=get_user(int(user_data))if user_data is not None else{}
	ts=msk_day()
	if user_data.get('mp_daily_date')!=ts:return 1000
	du=user_data.get('mp_daily_transferred',0)or 0;return max(0,1000-du)
def is_owner(user_id):user_id=int(user_id);return user_id==OID or user_id in OWID
ARO={}
try:
	cursor.execute('SELECT user_id, enabled FROM bot_admin_role_overrides')
	for _role_row in cursor.fetchall():
		_role_user_id=int(_role_row[0]);_role_enabled=bool(_role_row[1])
		if _role_user_id==OID:continue
		ARO[_role_user_id]=_role_enabled
		if _role_user_id in OWID:continue
		if _role_enabled and _role_user_id not in ADMINS:ADMINS.append(_role_user_id)
		elif not _role_enabled and _role_user_id in ADMINS:ADMINS.remove(_role_user_id)
except Exception as _role_load_error:logging.warning('Could not load saved admin roles: %s',_role_load_error)
def _res_uo():
	OWID.add(OID)
	if OID not in ADMINS:ADMINS.append(OID)
	ARO.pop(OID,None);_ban_uc.pop(OID,None);_top_bu.discard(OID);_tra_bu.discard(OID)
	try:cursor.execute('DELETE FROM bans WHERE user_id = ?',(OID,));cursor.execute('DELETE FROM top_bans WHERE user_id = ?',(OID,));cursor.execute('DELETE FROM transfer_bans WHERE user_id = ?',(OID,));cursor.execute('DELETE FROM bot_admin_role_overrides WHERE user_id = ?',(OID,));cursor.execute('DELETE FROM admin_controls WHERE admin_id = ?',(OID,));conn.commit()
	except Exception:conn.rollback();logging.exception('Could not restore unrestricted owner %s',OID)
_res_uo()
def is_admin(user_id):
	user_id=int(user_id)
	if user_id==OID or user_id in OWID:return True
	if user_id in ARO:return ARO[user_id]
	return user_id in ADMINS
def is_aub(user_id):return is_admin(user_id)
DGB=10**18
DEMO_CTX=ContextVar('demo_game_context',default=False)
DGC={'mines','мины','m','м','tower','башня','бш','qwak','квак','frog','лягушка','diamond','diamonds','алмаз','алмазы','gold','золото','голд','з','21','очко','ochko','twentyone','crash','краш','кр','slots','slot','слоты','слот','bowling','боулинг','бо','dice','кубик','куб','coin','монета','монетка','fishing','fish','рыбалка','рыба','chest','сундук','сунд','scratch','скретч','скретчка','roulette','рулетка','рул','darts','дартс','дс','dart','basketball','баскетбол','баскет','бс','бк','football','футбол','фб'}
DGCP='bwl_','dice_','coinbet_','coin_cancel','chest_','scratch_','roul_','darts_','bb_','fb_','cell_','cashout_','exit_game_','exit_tower_','exit_qwak_','exit_mines_','tower_','qwak_','diamonds_','gold_','to_','mines_','exit_diamonds_','diamonds_cashout_','exit_gold_','gold_cashout_','back_to_catalog_'
LANA={'ru':'Русский','en':'English','uk':'Українська','kk':'Қазақша'}
TR={'ru':{'settings_title':'⚙️ <b>Настройки</b>','settings_language':'🌐 Язык','settings_demo':'🎮 Demo','settings_demo_on':'включен ✅','settings_demo_off':'выключен ❌','settings_demo_balance':'Виртуальный demo-баланс','settings_nickname':'✏️ Никнейм','settings_nickname_empty':'не задан','settings_hide_top':'Скрывать username в топе','settings_hide_yes':'да ✅','settings_hide_no':'нет ❌','settings_change_name':'Изменить никнейм','settings_clear_name':'Сбросить никнейм','settings_back':'Назад','settings_private_only':'Настройки доступны только в личных сообщениях с ботом.','settings_name_prompt':'Отправьте новый никнейм одним сообщением. Для сброса отправьте <code>сброс</code>.','settings_name_saved':'Никнейм сохранён.','settings_name_cleared':'Никнейм сброшен.','settings_name_invalid':'Никнейм должен быть длиной от 2 до 32 символов.','settings_saved':'Настройки сохранены.','settings_language_saved':'Язык изменён.','demo_title':'<b>🎮 Demo-режим игр</b>','demo_status':'Статус: <b>{status}</b>','demo_on':'включен ✅','demo_off':'выключен ❌','demo_enable':'Включить demo ✅','demo_disable':'Выключить demo ❌','demo_balance':'Виртуальный баланс: <b>{balance} m¢</b>','demo_description':'Demo использует отдельный виртуальный баланс. Ставки и выигрыши не меняют настоящий баланс и не попадают в историю, статистику, top или records. Все поддерживаемые игры проходят по выигрышной ветке.','demo_only_private':'Demo можно настроить в личных сообщениях через /настройки или /settings.','main_text':'<b>Привет! 👋 Ты в Мины Бот — место, где время летит незаметно!</b>\n\n🎮 Много бесплатных игр без скачивания, прямо в Telegram.\n\nСоревнуйся с друзьями и прокачивай свои каналы и чаты. 🏆','main_play':'Играть','main_checks':'🧾 Чеки','main_add_chat':'Добавить бота в чат','main_settings':'⚙️ Настройки','catalog_title':'КАТАЛОГ ИГР','catalog_hint':'ℹ️ В этом разделе вы можете ознакомиться со всеми играми, их описанием и инструкцией по запуску.','catalog_fast':'Быстрые','catalog_modes':'Режимы','top_world':'МИРОВОЙ ТОП ПО MCOIN','top_chat':'ТОП ИГРОКОВ ЧАТА ПО MCOIN','top_empty':'Нет данных для топа!'},'en':{'settings_title':'⚙️ <b>Settings</b>','settings_language':'🌐 Language','settings_demo':'🎮 Demo','settings_demo_on':'enabled ✅','settings_demo_off':'disabled ❌','settings_demo_balance':'Virtual demo balance','settings_nickname':'✏️ Nickname','settings_nickname_empty':'not set','settings_hide_top':'Hide username in top','settings_hide_yes':'yes ✅','settings_hide_no':'no ❌','settings_change_name':'Change nickname','settings_clear_name':'Reset nickname','settings_back':'Back','settings_private_only':'Settings are available only in a private chat with the bot.','settings_name_prompt':'Send a new nickname in one message. To reset it, send <code>reset</code>.','settings_name_saved':'Nickname saved.','settings_name_cleared':'Nickname reset.','settings_name_invalid':'Nickname must contain 2 to 32 characters.','settings_saved':'Settings saved.','settings_language_saved':'Language changed.','demo_title':'<b>🎮 Game demo mode</b>','demo_status':'Status: <b>{status}</b>','demo_on':'enabled ✅','demo_off':'disabled ❌','demo_enable':'Enable demo ✅','demo_disable':'Disable demo ❌','demo_balance':'Virtual balance: <b>{balance} m¢</b>','demo_description':'Demo uses a separate virtual balance. Bets and wins never change the real balance and never enter history, statistics, tops or records. Supported games use the winning path.','demo_only_private':'Configure demo in a private chat with /settings.','main_text':'<b>Hello! 👋 You are in Mines Bot — a place where time flies!</b>\n\n🎮 Play free games directly in Telegram.\n\nCompete with friends and grow your channels and chats. 🏆','main_play':'Play','main_checks':'🧾 Checks','main_add_chat':'Add bot to chat','main_settings':'⚙️ Settings','catalog_title':'GAME CATALOG','catalog_hint':'ℹ️ Browse all games, their descriptions and instructions here.','catalog_fast':'Quick games','catalog_modes':'Modes','top_world':'GLOBAL MCOIN TOP','top_chat':'CHAT MCOIN TOP','top_empty':'There is no top data yet!'},'uk':{'settings_title':'⚙️ <b>Налаштування</b>','settings_language':'🌐 Мова','settings_demo':'🎮 Demo','settings_demo_on':'увімкнено ✅','settings_demo_off':'вимкнено ❌','settings_demo_balance':'Віртуальний demo-баланс','settings_nickname':'✏️ Нікнейм','settings_nickname_empty':'не задано','settings_hide_top':'Приховувати username у топі','settings_hide_yes':'так ✅','settings_hide_no':'ні ❌','settings_change_name':'Змінити нікнейм','settings_clear_name':'Скинути нікнейм','settings_back':'Назад','settings_private_only':'Налаштування доступні лише в особистих повідомленнях із ботом.','settings_name_prompt':'Надішліть новий нікнейм одним повідомленням. Для скидання надішліть <code>скинути</code>.','settings_name_saved':'Нікнейм збережено.','settings_name_cleared':'Нікнейм скинуто.','settings_name_invalid':'Нікнейм має містити від 2 до 32 символів.','settings_saved':'Налаштування збережено.','settings_language_saved':'Мову змінено.','demo_title':'<b>🎮 Demo-режим ігор</b>','demo_status':'Статус: <b>{status}</b>','demo_on':'увімкнено ✅','demo_off':'вимкнено ❌','demo_enable':'Увімкнути demo ✅','demo_disable':'Вимкнути demo ❌','demo_balance':'Віртуальний баланс: <b>{balance} m¢</b>','demo_description':'Demo використовує окремий віртуальний баланс. Ставки та виграші не змінюють реальний баланс і не потрапляють до історії, статистики, топів чи рекордів. Усі підтримувані ігри проходять виграшну гілку.','demo_only_private':'Налаштуйте demo в особистих повідомленнях через /settings.','main_text':'<b>Вітаю! 👋 Ви в Міни Бот — місці, де час летить непомітно!</b>\n\n🎮 Багато безкоштовних ігор прямо в Telegram.\n\nЗмагайтеся з друзями та розвивайте свої канали й чати. 🏆','main_play':'Грати','main_checks':'🧾 Чеки','main_add_chat':'Додати бота в чат','main_settings':'⚙️ Налаштування','catalog_title':'КАТАЛОГ ІГОР','catalog_hint':'ℹ️ Тут можна переглянути всі ігри, їхній опис та інструкції.','catalog_fast':'Швидкі','catalog_modes':'Режими','top_world':'СВІТОВИЙ ТОП MCOIN','top_chat':'ТОП ГРАВЦІВ ЧАТУ MCOIN','top_empty':'Даних для топу ще немає!'},'kk':{'settings_title':'⚙️ <b>Баптаулар</b>','settings_language':'🌐 Тіл','settings_demo':'🎮 Demo','settings_demo_on':'қосулы ✅','settings_demo_off':'өшірулі ❌','settings_demo_balance':'Виртуалды demo балансы','settings_nickname':'✏️ Лақап ат','settings_nickname_empty':'орнатылмаған','settings_hide_top':'Топта username жасыру','settings_hide_yes':'иә ✅','settings_hide_no':'жоқ ❌','settings_change_name':'Лақап атты өзгерту','settings_clear_name':'Лақап атты өшіру','settings_back':'Артқа','settings_private_only':'Баптаулар ботпен жеке чатта ғана қолжетімді.','settings_name_prompt':'Жаңа лақап атты бір хабарлама ретінде жіберіңіз. Өшіру үшін <code>тазалау</code> деп жазыңыз.','settings_name_saved':'Лақап ат сақталды.','settings_name_cleared':'Лақап ат өшірілді.','settings_name_invalid':'Лақап ат 2-ден 32 таңбаға дейін болуы керек.','settings_saved':'Баптаулар сақталды.','settings_language_saved':'Тіл өзгертілді.','demo_title':'<b>🎮 Ойындардың demo режимі</b>','demo_status':'Күйі: <b>{status}</b>','demo_on':'қосулы ✅','demo_off':'өшірулі ❌','demo_enable':'Demo қосу ✅','demo_disable':'Demo өшіру ❌','demo_balance':'Виртуалды баланс: <b>{balance} m¢</b>','demo_description':'Demo бөлек виртуалды балансты қолданады. Ставкалар мен ұтыстар нақты балансты өзгертпейді және тарихқа, статистикаға, топқа немесе рекордтарға түспейді. Қолдау көрсетілген ойындардың бәрі ұтысты жолмен өтеді.','demo_only_private':'Demo режимін жеке чатта /settings арқылы баптаңыз.','main_text':'<b>Сәлем! 👋 Сіз Мины Боттасыз — уақыт байқалмай өтетін орын!</b>\n\n🎮 Telegram ішінде тегін ойындар ойнаңыз.\n\nДостарыңызбен жарысып, арналарыңыз бен чаттарыңызды дамытыңыз. 🏆','main_play':'Ойнау','main_checks':'🧾 Чектер','main_add_chat':'Ботты чатқа қосу','main_settings':'⚙️ Баптаулар','catalog_title':'ОЙЫН КАТАЛОГЫ','catalog_hint':'ℹ️ Мұнда барлық ойындар, сипаттамалар және нұсқаулықтар бар.','catalog_fast':'Жылдам','catalog_modes':'Режимдер','top_world':'MCOIN ӘЛЕМДІК ТОБЫ','top_chat':'ЧАТТЫҢ MCOIN ТОБЫ','top_empty':'Топ үшін дерек жоқ!'}}
TR['ru'].update({'balance_title':'Баланс','balance_games':'Сыграно игр','balance_lost':'Проиграно mCoin','balance_error':'Ошибка получения данных!'})
TR['en'].update({'balance_title':'Balance','balance_games':'Games played','balance_lost':'mCoin lost','balance_error':'Could not load account data!'})
TR['uk'].update({'balance_title':'Баланс','balance_games':'Зіграно ігор','balance_lost':'Програно mCoin','balance_error':'Не вдалося отримати дані!'})
TR['kk'].update({'balance_title':'Баланс','balance_games':'Ойналған ойындар','balance_lost':'Жоғалған mCoin','balance_error':'Деректерді алу мүмкін болмады!'})
TR['ru'].update({'catalog_fast_title':'БЫСТРЫЕ ИГРЫ','catalog_fast_hint':'ℹ️ Выберите быструю игру из списка ниже:','catalog_modes_title':'РЕЖИМЫ ИГР','catalog_modes_hint':'ℹ️ Выберите режим игры из списка ниже:'})
TR['en'].update({'catalog_fast_title':'QUICK GAMES','catalog_fast_hint':'ℹ️ Choose a quick game below:','catalog_modes_title':'GAME MODES','catalog_modes_hint':'ℹ️ Choose a game mode below:'})
TR['uk'].update({'catalog_fast_title':'ШВИДКІ ІГРИ','catalog_fast_hint':'ℹ️ Оберіть швидку гру нижче:','catalog_modes_title':'РЕЖИМИ ІГОР','catalog_modes_hint':'ℹ️ Оберіть режим гри нижче:'})
TR['kk'].update({'catalog_fast_title':'ЖЫЛДАМ ОЙЫНДАР','catalog_fast_hint':'ℹ️ Төменнен жылдам ойынды таңдаңыз:','catalog_modes_title':'ОЙЫН РЕЖИМДЕРІ','catalog_modes_hint':'ℹ️ Төменнен ойын режимін таңдаңыз:'})
for _lang in _LANG:
	if _lang in _UI:TR.setdefault(_lang,{}).update(_UI[_lang])
def user_cfg(user_id):
	user_id=int(user_id);ca=_set_cac.get(user_id)
	if ca is not None:_set_cac.move_to_end(user_id);return UserSettings(**ca)if not isinstance(ca,UserSettings)else ca.copy()
	de=UserSettings(user_id=int(user_id),language='ru',bot_nickname=None,hide_top_username=False,demo_balance=None)
	try:
		cursor.execute('SELECT language, bot_nickname, hide_top_username, demo_balance FROM bot_user_settings WHERE user_id = ?',(int(user_id),));row=cursor.fetchone()
		if not row:_cac_put(_set_cac,user_id,de.copy());return de
		de.update({'language':row[0]if row[0]in LANA else'ru','bot_nickname':row[1],'hide_top_username':bool(row[2]),'demo_balance':int(row[3])if row[3]is not None else None});_cac_put(_set_cac,user_id,de.copy())
	except sqlite3.Error:logging.exception('Could not load settings for user %s',user_id)
	return de
def set_us(user_id,**values):
	cur=user_cfg(user_id);cur.update({key:v for(key,v)in values.items()if key in cur});cur['language']=cur.get('language')if cur.get('language')in LANA else'ru'
	try:cursor.execute('\n            INSERT INTO bot_user_settings\n                (user_id, language, bot_nickname, hide_top_username, demo_balance, updated_at)\n            VALUES (?, ?, ?, ?, ?, ?)\n            ON CONFLICT(user_id) DO UPDATE SET\n                language = excluded.language,\n                bot_nickname = excluded.bot_nickname,\n                hide_top_username = excluded.hide_top_username,\n                demo_balance = excluded.demo_balance,\n                updated_at = excluded.updated_at\n            ',(int(user_id),cur['language'],cur.get('bot_nickname'),1 if cur.get('hide_top_username')else 0,cur.get('demo_balance'),datetime.now().isoformat()));conn.commit();_cac_put(_set_cac,int(user_id),UserSettings(**cur));return True
	except sqlite3.Error:conn.rollback();logging.exception('Could not save settings for user %s',user_id);return False
def user_lang(user_id):return user_cfg(user_id).get('language','ru')
def _ens_ul(user):
	if user is None or getattr(user,'is_bot',False):return
	lc=getattr(user,'language_code',None)
	if not isinstance(lc,str)or not lc.strip():return
	uid=getattr(user,'id',None)
	if uid is None:return
	uid=int(uid)
	if uid in _set_cac:return
	try:
		cursor.execute('SELECT language, bot_nickname, hide_top_username, demo_balance FROM bot_user_settings WHERE user_id = ?',(uid,));row=cursor.fetchone()
		if row:_cac_put(_set_cac,uid,UserSettings(user_id=uid,language=row[0]if row[0]in LANA else'ru',bot_nickname=row[1],hide_top_username=bool(row[2]),demo_balance=int(row[3])if row[3]is not None else None));return
	except sqlite3.Error:return
	set_us(uid,language=_tl(lc))
_lcfg(user_lang,_ens_ul)
def tr(user_id,key,**kwargs):
	lng=user_lang(user_id);txt=TR.get(lng,TR['ru']).get(key,TR['ru'].get(key,key))
	try:return txt.format(**kwargs)
	except Exception:return txt
def demo_bal(user_id):v=user_cfg(user_id).get('demo_balance');return max(0,int(v))if v is not None else DGB
def set_demo(user_id,amount):return set_us(user_id,demo_balance=max(0,int(amount)))
def ini_db(user_id):
	cfg=user_cfg(user_id)
	if cfg.get('demo_balance')is None:return set_demo(user_id,DGB)
	return True
@_eve_rc
def is_du(user_id):
	try:cursor.execute('SELECT enabled FROM demo_modes WHERE user_id = ?',(user_id,));row=cursor.fetchone();return bool(row and row[0])
	except Exception:return False
def is_dgm(text):
	if not text:return False
	fi=str(text).strip().lower().split()[0]if str(text).strip()else'';fi=fi.split('@',1)[0].lstrip('/');return fi in DGC
def is_dgc(data):
	if not data:return False
	raw=str(data);return raw in{'mines','tower','qwak','diamonds','gold'}or raw.startswith(DGCP)
def is_dge(event):
	if getattr(event,'data',None):return is_dgc(event.data)
	return is_dgm(getattr(event,'text',None)or getattr(event,'caption',None))
def is_dgefu(event,user_id):
	if not is_dge(event):return False
	d=getattr(event,'data',None)or''
	if d:
		fg=False
		for ri in reversed(re.findall('\\d+',str(d))):
			g=globals().get('games',{}).get(int(ri))
			if g and g.get('owner_id')==user_id:fg=True;return bool(g.get('demo_mode'))
		if fg:return False
	return is_du(user_id)
def _dem_ud(user_id,data):
	if DEMO_CTX.get():data=dict(data);data['balance']=demo_bal(user_id)
	return data
_APC={'ban':'can_ban','transfer':'can_transfer','issue':'can_issue','set':'can_set','mp_transfer':'can_mp_transfer','mp_issue':'can_mp_issue'}
@_eve_rc
def get_ac(admin_id):
	de={'admin_id':admin_id,'transfer_limit':0,'issue_limit':0,'mp_transfer_limit':0,'mp_issue_limit':0,'transfer_used':0,'issue_used':0,'mp_transfer_used':0,'mp_issue_used':0,'usage_date':None,'can_ban':1,'can_transfer':1,'can_issue':1,'can_set':1,'can_mp_transfer':1,'can_mp_issue':1,'updated_by':None,'updated_at':None}
	if int(admin_id)==OID:return de
	try:
		q='\n            SELECT admin_id, transfer_limit, issue_limit, mp_transfer_limit, mp_issue_limit,\n                   transfer_used, issue_used, mp_transfer_used, mp_issue_used,\n                   usage_date, can_ban, can_transfer, can_issue, can_set, can_mp_transfer, can_mp_issue,\n                   updated_by, updated_at\n            FROM admin_controls WHERE admin_id = ?\n        ';cursor.execute(q,(admin_id,));row=cursor.fetchone()
		if row is None:cursor.execute('INSERT INTO admin_controls (admin_id) VALUES (?) ON CONFLICT (admin_id) DO NOTHING',(admin_id,));conn.commit();cursor.execute(q,(admin_id,));row=cursor.fetchone()
		if row:ke=list(de.keys());return{key:row[i]if row[i]is not None else de[key]for(i,key)in enumerate(ke)}
	except Exception:pass
	return de
def adm_hp(user_id,permission):
	if int(user_id)==OID or is_owner(user_id):return True
	if not is_admin(user_id):return False
	co=_APC.get(permission)
	if not co:return False
	return bool(get_ac(user_id).get(co,0))
@_loc
def res_au(admin_id,operation,amount):
	amount=int(amount or 0)
	if amount<=0 or int(admin_id)==OID or is_owner(admin_id)or not is_admin(admin_id):return True,None
	pe={'mp_transfer':'mp_transfer','mp_issue':'mp_issue','transfer':'transfer','issue':'issue'}.get(operation,'issue')
	if not adm_hp(admin_id,pe):return False,_l('Для вас отключено это право владельцем бота.')
	co=get_ac(admin_id);to=msk_day();um={'transfer':('transfer_limit','transfer_used',_l('передачи'),'mCoin'),'issue':('issue_limit','issue_used',_l('выдачи'),'mCoin'),'mp_transfer':('mp_transfer_limit','mp_transfer_used',_l('передачи'),'MP'),'mp_issue':('mp_issue_limit','mp_issue_used',_l('выдачи'),'MP')};lk,uk,la,cu=um.get(operation,um['issue']);us=int(co.get(uk,0)or 0)if co.get('usage_date')==to else 0;li=int(co.get(lk,0)or 0)
	if li>0 and us+amount>li:re=max(0,li-us);return False,_lf('Дневной лимит {0}: {1} {2}. Осталось: {3} {4}.',(_fmt(la,'',-1),_fmt(for_num(li),'',-1),_fmt(cu,'',-1),_fmt(for_num(re),'',-1),_fmt(cu,'',-1)))
	try:cursor.execute(f"\n            UPDATE admin_controls\n            SET {uk} = ?, usage_date = ?\n            WHERE admin_id = ?\n        ",(us+amount,to,admin_id));conn.commit();return True,None
	except Exception:conn.rollback();return False,_l('Не удалось проверить лимит администратора.')
def set_al(admin_id,kind,amount,changed_by):
	if int(admin_id)==OID or is_owner(admin_id):return False
	amount=max(0,int(amount));co=[]
	if kind in('transfer','both','all'):co.append(('transfer_limit',amount))
	if kind in('issue','both','all'):co.append(('issue_limit',amount))
	if kind in('mp_transfer','mp_both','all'):co.append(('mp_transfer_limit',amount))
	if kind in('mp_issue','mp_both','all'):co.append(('mp_issue_limit',amount))
	if not co:return False
	try:cursor.execute('INSERT INTO admin_controls (admin_id) VALUES (?) ON CONFLICT (admin_id) DO NOTHING',(admin_id,));as2=[f"{co2} = ?"for(co2,_)in co];ps=[v for(_,v)in co];as2.extend(['updated_by = ?','updated_at = ?']);ps.extend([changed_by,datetime.now().isoformat()]);ps.append(admin_id);cursor.execute(f"UPDATE admin_controls SET {", ".join(as2)} WHERE admin_id = ?",ps);conn.commit();return True
	except Exception:conn.rollback();logging.exception('Could not update admin limit for %s',admin_id);return False
def set_ap(admin_id,permission,enabled,changed_by):
	if int(admin_id)==OID or is_owner(admin_id):return False
	co=_APC.get(permission)
	if not co:return False
	try:cursor.execute('INSERT INTO admin_controls (admin_id) VALUES (?) ON CONFLICT (admin_id) DO NOTHING',(admin_id,));cursor.execute(f"UPDATE admin_controls SET {co} = ?, updated_by = ?, updated_at = ? WHERE admin_id = ?",(1 if enabled else 0,changed_by,datetime.now().isoformat(),admin_id));conn.commit();return True
	except Exception:conn.rollback();logging.exception('Could not update admin permission for %s',admin_id);return False
@_eve_rc
def get_user(user_id):
	try:
		cursor.execute('SELECT balance, games, lost, bonus_time, username, registered_at, mp_balance, mp_daily_transferred, mp_daily_date, ref_earned, ref_count, referred_by, max_balance, first_name FROM users WHERE user_id = ?',(user_id,));res=cursor.fetchone()
		if res:d={'user_id':user_id,'balance':res[0],'games':res[1],'lost':res[2],'bonus_time':res[3],'username':res[4],'registered_at':res[5],'mp_balance':res[6]if len(res)>6 and res[6]is not None else 0,'mp_daily_transferred':res[7]if len(res)>7 and res[7]is not None else 0,'mp_daily_date':res[8]if len(res)>8 else None,'ref_earned':res[9]if len(res)>9 and res[9]is not None else 0,'ref_count':res[10]if len(res)>10 and res[10]is not None else 0,'referred_by':res[11]if len(res)>11 else None,'max_balance':res[12]if len(res)>12 and res[12]is not None else res[0],'first_name':res[13]if len(res)>13 and res[13]else None};return _dem_ud(user_id,d)
		rt=datetime.now().strftime('%d.%m.%Y %H:%M');cursor.execute('INSERT INTO users (user_id, balance, games, lost, bonus_time, username, registered_at, mp_balance, mp_daily_transferred, mp_daily_date, ref_earned, ref_count, referred_by, max_balance) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (user_id) DO NOTHING',(user_id,0,0,0,None,None,rt,0,0,None,0,0,None,0));conn.commit();return _dem_ud(user_id,{'user_id':user_id,'balance':0,'games':0,'lost':0,'bonus_time':None,'username':None,'registered_at':rt,'mp_balance':0,'mp_daily_transferred':0,'mp_daily_date':None,'ref_earned':0,'ref_count':0,'referred_by':None,'max_balance':0,'first_name':None})
	except Exception:return _dem_ud(user_id,{'user_id':user_id,'balance':0,'games':0,'lost':0,'bonus_time':None,'username':None,'registered_at':None,'mp_balance':0,'mp_daily_transferred':0,'mp_daily_date':None,'ref_earned':0,'ref_count':0,'referred_by':None,'max_balance':0,'first_name':None})
def upd_use(user_id,balance=None,games=None,lost=None,bonus_time=None,username=None,registered_at=None,mp_balance=None,mp_daily_transferred=None,mp_daily_date=None,ref_earned=None,ref_count=None,referred_by=None,max_balance=None,first_name=None):
	try:
		dg=bool(DEMO_CTX.get())
		if dg:
			if balance is not None:set_demo(user_id,balance)
			balance=None;games=None;lost=None;max_balance=None
		up=[];ps=[]
		if balance is not None:
			up.append('balance = ?');ps.append(balance)
			if max_balance is None:up.append('max_balance = MAX(COALESCE(max_balance, 0), ?)');ps.append(balance)
		if max_balance is not None:up.append('max_balance = ?');ps.append(max_balance)
		if games is not None:up.append('games = ?');ps.append(games)
		if lost is not None:up.append('lost = ?');ps.append(lost)
		if bonus_time is not None:up.append('bonus_time = ?');ps.append(bonus_time)
		if username is not None:up.append('username = ?');ps.append(username)
		if first_name is not None:up.append('first_name = ?');ps.append(first_name)
		if registered_at is not None:up.append('registered_at = ?');ps.append(registered_at)
		if mp_balance is not None:up.append('mp_balance = ?');ps.append(mp_balance)
		if mp_daily_transferred is not None:up.append('mp_daily_transferred = ?');ps.append(mp_daily_transferred)
		if mp_daily_date is not None:up.append('mp_daily_date = ?');ps.append(mp_daily_date)
		if ref_earned is not None:up.append('ref_earned = ?');ps.append(ref_earned)
		if ref_count is not None:up.append('ref_count = ?');ps.append(ref_count)
		if referred_by is not None:up.append('referred_by = ?');ps.append(referred_by)
		if up:ps.append(user_id);q=f"UPDATE users SET {", ".join(up)} WHERE user_id = ?";cursor.execute(q,ps);conn.commit();return True
		return bool(dg)
	except Exception:return False
def get_ubu(username):
	try:
		uc=username.lstrip('@').lower();cursor.execute('SELECT user_id, balance, games, lost, bonus_time, username, registered_at, mp_balance, mp_daily_transferred, mp_daily_date, ref_earned, ref_count, referred_by FROM users WHERE LOWER(username) = ?',(uc,));res=cursor.fetchone()
		if res:return{'user_id':res[0],'balance':res[1],'games':res[2],'lost':res[3],'bonus_time':res[4],'username':res[5],'registered_at':res[6],'mp_balance':res[7]if len(res)>7 and res[7]is not None else 0,'mp_daily_transferred':res[8]if len(res)>8 and res[8]is not None else 0,'mp_daily_date':res[9]if len(res)>9 else None,'ref_earned':res[10]if len(res)>10 and res[10]is not None else 0,'ref_count':res[11]if len(res)>11 and res[11]is not None else 0,'referred_by':res[12]if len(res)>12 else None}
		return None
	except Exception:return None
def get_udn(user_id,first_name=None):
	user_id=int(user_id);cn=user_cfg(user_id).get('bot_nickname')
	if cn:return str(cn)
	cn2=_names.get(user_id)
	if cn2:return cn2
	un=None
	try:
		cursor.execute('SELECT first_name, username FROM users WHERE user_id = ?',(user_id,));row=cursor.fetchone()
		if row:
			if row[0]:_cac_put(_names,user_id,row[0]);return row[0]
			un=row[1]
	except sqlite3.Error:logging.exception('Could not load display name for user %s',user_id)
	if first_name and first_name!='Мины Бот'and not str(first_name).lower().endswith('bot'):return str(first_name)
	return un or f"ID:{user_id}"
def get_um(user_id,first_name=None):
	nm=get_udn(user_id,first_name)
	if nm==f"ID:{int(user_id)}":nm=_l('Игрок')
	return f'<a href="tg://user?id={int(user_id)}">{html.escape(str(nm))}</a>'
def add_th(sender_id,receiver_id,amount,commission=0,created_at_str=None):
	try:
		if not created_at_str:created_at_str=datetime.now().strftime('%d.%m.%Y %H:%M:%S')
		cursor.execute('\n            INSERT INTO transfers_history (sender_id, receiver_id, amount, commission, created_at)\n            VALUES (?, ?, ?, ?, ?)\n        ',(sender_id,receiver_id,amount,commission,created_at_str));conn.commit();return True
	except Exception:return False
def get_ut(user_id,limit=5,offset=0):
	try:cursor.execute('\n            SELECT id, sender_id, receiver_id, amount, commission, created_at\n            FROM transfers_history\n            WHERE sender_id = ? OR receiver_id = ?\n            ORDER BY id DESC LIMIT ? OFFSET ?\n        ',(user_id,user_id,limit,offset));return cursor.fetchall()
	except Exception:return[]
def get_utc(user_id):
	try:cursor.execute('\n            SELECT COUNT(*) FROM transfers_history\n            WHERE sender_id = ? OR receiver_id = ?\n        ',(user_id,user_id));row=cursor.fetchone();return row[0]if row else 0
	except Exception:return 0
@_eve_rc
def get_lg(user_id):
	try:
		cursor.execute('\n            SELECT game_type, bet, result, win_amount, created_at\n            FROM games_history\n            WHERE user_id = ?\n            ORDER BY id DESC LIMIT 1\n        ',(user_id,));row=cursor.fetchone()
		if row:return{'game_type':row[0],'bet':row[1],'result':row[2],'win_amount':row[3],'created_at':row[4]}
		return None
	except Exception:return None
def sav_use(user_id,username=None,first_name=None):
	user_id=int(user_id);id2=username,first_name
	if _id_cache.get(user_id)==id2:return
	try:cursor.execute('\n            INSERT INTO users (user_id, username, first_name, registered_at)\n            VALUES (?, ?, ?, ?)\n            ON CONFLICT(user_id) DO UPDATE SET\n                username = excluded.username,\n                first_name = COALESCE(excluded.first_name, users.first_name)\n            ',(user_id,username,first_name,datetime.now().strftime('%d.%m.%Y %H:%M')));conn.commit()
	except sqlite3.Error:conn.rollback();logging.exception('Could not save Telegram identity for user %s',user_id);return
	_cac_put(_id_cache,user_id,id2)
	if first_name:_cac_put(_names,user_id,first_name)
	if username:_cac_put(_unames,user_id,username)
	else:_unames.pop(user_id,None)
def che_ub(user_id):
	if int(user_id)==OID:_ban_uc.pop(user_id,None);return None
	if user_id not in _ban_uc:return None
	bi=_ban_uc[user_id]
	if bi.get('is_perm'):return bi
	ud=bi.get('until_dt')
	if ud and datetime.now()>ud:
		_ban_uc.pop(user_id,None)
		try:cursor.execute('DELETE FROM bans WHERE user_id = ?',(user_id,));conn.commit()
		except Exception:conn.rollback()
		return None
	return bi
def ban_user(user_id,reason,until_dt=None,is_permanent=False):
	if int(user_id)==OID:return False
	try:
		us=until_dt.isoformat()if until_dt else None;cursor.execute('\n            INSERT INTO bans (user_id, reason, until, is_permanent) VALUES (?, ?, ?, ?)\n            ON CONFLICT (user_id) DO UPDATE SET\n                reason = EXCLUDED.reason,\n                until = EXCLUDED.until,\n                is_permanent = EXCLUDED.is_permanent\n        ',(user_id,reason,us,1 if is_permanent else 0));conn.commit()
		if is_permanent:_ban_uc[user_id]={'reason':reason,'until_str':'Навсегда','until_dt':None,'is_perm':True}
		else:_ban_uc[user_id]={'reason':reason,'until_str':until_dt.strftime('%d/%m/%y %H:%M')if until_dt else'','until_dt':until_dt,'is_perm':False}
		return True
	except Exception:conn.rollback();logging.exception('Could not ban user %s',user_id);return False
def unb_use(user_id):
	try:_ban_uc.pop(user_id,None);cursor.execute('DELETE FROM bans WHERE user_id = ?',(user_id,));conn.commit();return True
	except Exception:conn.rollback();logging.exception('Could not unban user %s',user_id);return False
_adm_le=None
_adm_lt=None
def _ens_rs():
	try:cursor.execute('\n            CREATE TABLE IF NOT EXISTS admin_audit_outbox (\n                id INTEGER PRIMARY KEY AUTOINCREMENT,\n                message TEXT NOT NULL,\n                created_at TEXT NOT NULL\n            )\n            ');conn.commit()
	except Exception:conn.rollback();logging.exception('Could not ensure admin_audit_outbox table')
def _res_ala(actor):
	if actor is None:return None,None
	if isinstance(actor,int):uid=int(actor);nm=get_udn(uid);return uid,nm
	if isinstance(actor,dict):
		uid=actor.get('id')or actor.get('user_id')
		if uid is None:return None,None
		uid=int(uid);nm=actor.get('first_name')or actor.get('full_name')or actor.get('username')or get_udn(uid);return uid,nm
	fu=getattr(actor,'from_user',None)
	if fu is not None:actor=fu
	uid=getattr(actor,'id',None)
	if uid is None:return None,None
	uid=int(uid);fn=getattr(actor,'first_name',None)or getattr(actor,'full_name',None);un=getattr(actor,'username',None);nm=get_udn(uid,fn or un);return uid,nm
def _for_alu(user_id,name=None,fallback=_ALUF):uid=int(user_id);re=name if name is not None else get_udn(uid);cn=str(re or fallback).strip()or fallback;cn=cn[:120];en=html.escape(cn);return f'<a href="tg://user?id={uid}">{en}</a> (<code>{uid}</code>)'
def _for_aldv(value):
	if isinstance(value,bool):raw=ALF['yes']if value else ALF['no']
	else:raw=str(value)
	return html.escape(raw[:180])
def _bui_alm(actor_id,actor_name,action,target_id=None,details=None,target_name=None,all_users=False):
	ak=str(action or'').strip();at=html.escape(ALA.get(ak,ak or'action')[:180]);as2=_for_alu(actor_id,actor_name,fallback=_ALAF)
	if all_users:ts=html.escape(_ALTAU)
	elif target_id is not None:ts=_for_alu(int(target_id),target_name,fallback=_ALUF)
	elif target_name:ts=html.escape(str(target_name).strip()[:120])
	else:ts=html.escape(_ALTBS)
	li=[f"👤 {_ALLA}: {as2}",f"⚡ {_AD_LO_LI_AC}: <b>{at}</b>",f"🎯 {_ALLT}: {ts}"]
	if details:
		if isinstance(details,dict):ii=((k,v)for(k,v)in details.items()if v is not None)
		else:ii=((k,v)for(k,v)in details if v is not None)
		for(rk,rv)in itertools.islice(ii,6):ks=str(rk);lr=ALF.get(ks,ks);le=html.escape(str(lr)[:48]);ve=_for_aldv(rv);li.append(f"{le}: {ve}")
	nu=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC');li.append(f"🕒 {_AD_LO_LI_TI}: <code>{html.escape(nu)}</code>");return ALH+'\n'.join(li)
def _adm_log(actor,action,target_id=None,details=None,target_name=None,all_users=False):
	ai,an=_res_ala(actor)
	if ai is None or not is_admin(ai):return False
	if conn.in_transaction:logging.error('Refusing to enqueue admin audit log inside an active transaction: actor=%s action=%s target=%s',ai,action,target_id);return False
	mt=_bui_alm(actor_id=ai,actor_name=an,action=action,target_id=target_id,details=details,target_name=target_name,all_users=all_users);ca=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
	try:cursor.execute('INSERT INTO admin_audit_outbox (message, created_at) VALUES (?, ?)',(mt,ca));conn.commit()
	except Exception:
		try:conn.rollback()
		except Exception:pass
		logging.exception('Failed to enqueue admin audit log: actor=%s action=%s target=%s',ai,action,target_id);return False
	global _adm_le
	try:
		if _adm_le is None:_adm_le=asyncio.Event()
		_adm_le.set()
	except Exception:pass
	return True
async def _adm_lw():
	global _adm_le
	if _adm_le is None:_adm_le=asyncio.Event()
	ba=1
	while True:
		row=None
		try:cursor.execute('SELECT id, message FROM admin_audit_outbox ORDER BY id ASC LIMIT 1');row=cursor.fetchone()
		except asyncio.CancelledError:raise
		except Exception:
			try:conn.rollback()
			except Exception:pass
			logging.exception('Failed to fetch from admin_audit_outbox');await asyncio.sleep(min(3e2,float(ba)));ba=min(300,ba*2);continue
		if not row:
			_adm_le.clear()
			try:
				cursor.execute('SELECT id FROM admin_audit_outbox ORDER BY id ASC LIMIT 1')
				if cursor.fetchone():_adm_le.set()
			except Exception:
				try:conn.rollback()
				except Exception:pass
			await _adm_le.wait();continue
		ri,tm=row[0],row[1]
		try:await asyncio.wait_for(bot.send_message(ALID,tm,parse_mode=PM.HTML,disable_web_page_preview=True,request_timeout=15),timeout=15.)
		except asyncio.CancelledError:raise
		except TWait as re:ws=max(.01,float(getattr(re,'retry_after',1.)or 1.));await asyncio.sleep(ws);continue
		except Exception:logging.exception('Failed to deliver admin audit log id=%s',ri);await asyncio.sleep(min(3e2,float(ba)));ba=min(300,ba*2);continue
		ba=1
		try:cursor.execute('DELETE FROM admin_audit_outbox WHERE id = ?',(ri,));conn.commit()
		except asyncio.CancelledError:
			try:conn.rollback()
			except Exception:pass
			raise
		except Exception:
			try:conn.rollback()
			except Exception:pass
			logging.exception('Failed to delete delivered admin audit log id=%s',ri)
		await asyncio.sleep(ALINT)
def _sta_al():
	global _adm_lt,_adm_le;_ens_rs()
	if _adm_le is None:_adm_le=asyncio.Event()
	if _adm_lt is not None and not _adm_lt.done():return _adm_lt
	_adm_lt=asyncio.create_task(_adm_lw());_adm_le.set();return _adm_lt
async def _sto_al():
	global _adm_lt;ta=_adm_lt;_adm_lt=None
	if ta is not None:
		if not ta.done():ta.cancel()
		try:await ta
		except asyncio.CancelledError:pass
		except Exception:logging.exception('Error while stopping admin log worker')
def par_bd(text):
	text=text.lower().strip()
	if text in['нг','навсегда','перм','perm','forever','вечно','inf']:return None,True
	m=re.match('^(\\d+)\\s*(мин|м|m|min|минут|минуты|минута|ч|h|hour|часов|часа|час|д|d|day|дней|дня|день|мес|month|месяцев|месяца|месяц)?$',text)
	if not m:return None,False
	val=int(m.group(1));un=(m.group(2)or'м').lower()
	if un in['мин','м','m','min','минут','минуты','минута']:de=timedelta(minutes=val)
	elif un in['ч','h','hour','часов','часа','час']:de=timedelta(hours=val)
	elif un in['д','d','day','дней','дня','день']:de=timedelta(days=val)
	elif un in['мес','month','месяцев','месяца','месяц']:de=timedelta(days=val*30)
	else:de=timedelta(minutes=val)
	return de,False
def rec_gr(user_id,game_type,bet,result,win_amount,created_at_str=None):
	if not created_at_str:created_at_str=datetime.now().strftime('%d-%m-%Y %H:%M:%S')
	cursor.execute('\n        INSERT INTO games_history (user_id, game_type, bet, result, win_amount, created_at)\n        VALUES (?, ?, ?, ?, ?, ?)\n    ',(user_id,game_type,bet,result,win_amount,created_at_str));sn=0
	if result=='win'and secrets.randbelow(4)==0:sn=1+secrets.randbelow(3)
	cursor.execute('\n        INSERT INTO game_stats (user_id, snowflakes) VALUES (?, ?)\n        ON CONFLICT(user_id) DO UPDATE SET snowflakes = game_stats.snowflakes + excluded.snowflakes\n        WHERE excluded.snowflakes > 0\n    ',(user_id,sn))
	if game_type in['upgrade','pick','mines','tower','qwak','diamonds','crash','slots','bowling','dice','coin','chest','fishing','scratch','roulette','darts','basketball','football','twentyone','gold']:
		try:cursor.execute(f"UPDATE game_stats SET {game_type} = {game_type} + 1 WHERE user_id = ?",(user_id,))
		except Exception:pass
def ref_game(user_id,result,bet):
	try:lo=asyncio.get_running_loop()
	except RuntimeError:return
	lo.create_task(ref_start(user_id))
	if result=='lose'and bet>0:lo.create_task(ref_loss(user_id,bet))
def hist_add(user_id,game_type,bet,result,win_amount=0,created_at_str=None):
	if DEMO_CTX.get():return
	try:rec_gr(user_id,game_type,bet,result,win_amount,created_at_str);conn.commit();ref_game(user_id,result,bet)
	except Exception:conn.rollback();logging.exception('Failed to record game for user %s',user_id)
@_eve_rc
def user_stat(user_id):
	try:
		cursor.execute('SELECT mines, tower, COALESCE(qwak, 0), diamonds, crash, slots, bowling, COALESCE(dice, 0), COALESCE(coin, 0), COALESCE(chest, 0), COALESCE(fishing, 0), COALESCE(scratch, 0), COALESCE(roulette, 0), darts, basketball, football, COALESCE(twentyone, 0), COALESCE(gold, 0), COALESCE(pick, 0), COALESCE(upgrade, 0) FROM game_stats WHERE user_id = ?',(user_id,));row=cursor.fetchone()
		if row:mi,to,qw,di2,cr,sl,bo,di,co,ch,fi,sc,ro,da,ba,fo,tw,go,pi,up=row;qw=qw or 0;sl=sl or 0;bo=bo or 0;di=di or 0;co=co or 0;ch=ch or 0;fi=fi or 0;sc=sc or 0;ro=ro or 0;da=da or 0;ba=ba or 0;fo=fo or 0;tw=tw or 0;go=go or 0;tot=mi+to+qw+di2+cr+sl+bo+di+co+ch+fi+sc+ro+da+ba+fo+tw+go+pi+up;return{'mines':mi,'tower':to,'qwak':qw,'diamonds':di2,'crash':cr,'slots':sl,'bowling':bo,'dice':di,'coin':co,'chest':ch,'fishing':fi,'scratch':sc,'roulette':ro,'darts':da,'basketball':ba,'football':fo,'twentyone':tw,'gold':go,'pick':pi,'upgrade':up,'total':tot}
		else:cursor.execute('SELECT games FROM users WHERE user_id = ?',(user_id,));ur=cursor.fetchone();tl=ur[0]if ur else 0;return{'mines':tl,'tower':0,'diamonds':0,'crash':0,'slots':0,'bowling':0,'dice':0,'coin':0,'chest':0,'fishing':0,'scratch':0,'roulette':0,'qwak':0,'darts':0,'basketball':0,'football':0,'twentyone':0,'gold':0,'pick':0,'upgrade':0,'total':tl}
	except Exception:return{'mines':0,'tower':0,'qwak':0,'diamonds':0,'crash':0,'slots':0,'bowling':0,'dice':0,'coin':0,'chest':0,'fishing':0,'scratch':0,'roulette':0,'darts':0,'basketball':0,'football':0,'twentyone':0,'gold':0,'pick':0,'upgrade':0,'total':0}
def get_uh(user_id,limit=5,offset=0):
	try:cursor.execute('\n            SELECT game_type, bet, result, win_amount, created_at FROM games_history\n            WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?\n        ',(user_id,limit,offset));return cursor.fetchall()
	except Exception:return[]
def get_uhc(user_id):
	try:cursor.execute('SELECT COUNT(*) FROM games_history WHERE user_id = ?',(user_id,));row=cursor.fetchone();return row[0]if row else 0
	except Exception:return 0
TDR={1:.4,3:1.5,7:4.,15:1e1,30:25.,60:65.}
BML=100000000
@_eve_rc
def get_bs(user_id):
	try:
		cursor.execute('SELECT notifications_enabled FROM bank_settings WHERE user_id = ?',(user_id,));row=cursor.fetchone()
		if row is not None:return{'notifications_enabled':bool(row[0])}
		cursor.execute('INSERT INTO bank_settings (user_id, notifications_enabled) VALUES (?, 1) ON CONFLICT (user_id) DO NOTHING',(user_id,));conn.commit();return{'notifications_enabled':True}
	except Exception:return{'notifications_enabled':True}
def tog_bn(user_id):
	try:cur=get_bs(user_id)['notifications_enabled'];nv=0 if cur else 1;cursor.execute('INSERT INTO bank_settings (user_id, notifications_enabled) VALUES (?, ?) ON CONFLICT (user_id) DO UPDATE SET notifications_enabled = EXCLUDED.notifications_enabled',(user_id,nv));conn.commit();return bool(nv)
	except Exception:return True
@_eve_rc
def get_ubt(user_id):
	try:cursor.execute("SELECT SUM(amount) FROM time_deposits WHERE user_id = ? AND status = 'active'",(user_id,));r1=cursor.fetchone();tt=r1[0]if r1 and r1[0]else 0;cursor.execute('SELECT balance FROM savings_accounts WHERE user_id = ?',(user_id,));r2=cursor.fetchone();sb=r2[0]if r2 and r2[0]else 0;return tt+sb
	except Exception:return 0
@db_tx
@_loc
def cre_td(user_id,amount,days,is_locked=0):
	try:
		if amount<=0:return False,_l('Сумма должна быть больше 0!')
		ra=TDR.get(days,.4);pr=int(amount*ra/100);now=datetime.now();ed=now+timedelta(days=days);ns=now.strftime('%d-%m-%y %H:%M');es=ed.strftime('%d-%m-%y %H:%M');ni=now.isoformat();ei=ed.isoformat();cbt=get_ubt(user_id)
		if cbt+amount>BML:mca=max(0,BML-cbt);return False,_lf('Превышен лимит банка (100kk mCoin)! Вы можете внести ещё максимум {0} m¢.',(_fmt(for_num(mca),'',-1),))
		cursor.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?',(amount,user_id,amount))
		if cursor.rowcount==0:return False,_l('Недостаточно средств на балансе!')
		cursor.execute("\n            INSERT INTO time_deposits (user_id, amount, days, percent, profit, is_locked, status, created_at, end_at, created_at_dt, end_at_dt)\n            VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?)\n        ",(user_id,amount,days,ra,pr,1 if is_locked else 0,ns,es,ni,ei));conn.commit();return True,{'amount':amount,'days':days,'percent':ra,'profit':pr,'is_locked':is_locked,'end_at':es}
	except Exception as e:return False,str(e)
def get_atd(user_id):
	try:cursor.execute("\n            SELECT id, amount, days, percent, profit, is_locked, created_at, end_at, created_at_dt, end_at_dt\n            FROM time_deposits\n            WHERE user_id = ? AND status = 'active'\n            ORDER BY id DESC\n        ",(user_id,));return cursor.fetchall()
	except Exception:return[]
def get_atdc(user_id):
	try:cursor.execute("SELECT COUNT(*) FROM time_deposits WHERE user_id = ? AND status = 'active'",(user_id,));row=cursor.fetchone();return row[0]if row else 0
	except Exception:return 0
def get_uedt(user_id):
	try:cursor.execute("SELECT SUM(profit) FROM time_deposits WHERE user_id = ? AND status = 'completed'",(user_id,));r1=cursor.fetchone();dp=r1[0]if r1 and r1[0]else 0;cursor.execute('SELECT total_earned FROM savings_accounts WHERE user_id = ?',(user_id,));r2=cursor.fetchone();sp=r2[0]if r2 and r2[0]else 0;return dp+sp
	except Exception:return 0
def get_utdh(user_id,limit=5,offset=0):
	try:cursor.execute('\n            SELECT id, amount, days, percent, profit, is_locked, status, created_at, end_at\n            FROM time_deposits\n            WHERE user_id = ?\n            ORDER BY id DESC LIMIT ? OFFSET ?\n        ',(user_id,limit,offset));return cursor.fetchall()
	except Exception:return[]
def get_utdhc(user_id):
	try:cursor.execute('SELECT COUNT(*) FROM time_deposits WHERE user_id = ?',(user_id,));row=cursor.fetchone();return row[0]if row else 0
	except Exception:return 0
@db_tx
@_loc
def wit_td(dep_id,user_id):
	try:
		cursor.execute('SELECT amount, is_locked, status FROM time_deposits WHERE id = ? AND user_id = ?',(dep_id,user_id));row=cursor.fetchone()
		if not row:return False,_l('Депозит не найден!')
		amt,il,st=row
		if st!='active':return False,_l('Депозит уже закрыт!')
		if il:return False,_l('Снятие данного депозита было заблокировано при открытии!')
		cursor.execute("UPDATE time_deposits SET status = 'withdrawn' WHERE id = ? AND user_id = ? AND status = 'active' AND is_locked = 0",(dep_id,user_id))
		if cursor.rowcount==0:return False,_l('Депозит уже закрыт или заблокирован!')
		cursor.execute('UPDATE users SET balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(amt,amt,user_id));conn.commit();return True,amt
	except Exception as e:return False,str(e)
@db_tx
@_loc
def wit_atd(user_id):
	try:
		cursor.execute("SELECT id, amount, is_locked FROM time_deposits WHERE user_id = ? AND status = 'active' AND is_locked = 0",(user_id,));ro=cursor.fetchall()
		if not ro:return False,_l('Нет доступных для досрочного снятия депозитов (или они заблокированы)!')
		tw=0
		for(di,amt,il)in ro:
			cursor.execute("UPDATE time_deposits SET status = 'withdrawn' WHERE id = ? AND user_id = ? AND status = 'active' AND is_locked = 0",(di,user_id))
			if cursor.rowcount>0:tw+=amt
		if tw<=0:return False,_l('Нет доступных для досрочного снятия депозитов!')
		cursor.execute('UPDATE users SET balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(tw,tw,user_id));conn.commit();return True,tw
	except Exception as e:return False,str(e)
@_eve_rc
def get_sa(user_id):
	try:
		cursor.execute('SELECT balance, accumulated_interest, total_earned, last_accrual FROM savings_accounts WHERE user_id = ?',(user_id,));row=cursor.fetchone()
		if row:return{'balance':row[0],'accumulated_interest':row[1],'total_earned':row[2],'last_accrual':row[3]}
		cursor.execute('INSERT INTO savings_accounts (user_id, balance, accumulated_interest, total_earned, last_accrual) VALUES (?, 0, 0.0, 0, ?) ON CONFLICT (user_id) DO NOTHING',(user_id,datetime.now().isoformat()));conn.commit();return{'balance':0,'accumulated_interest':.0,'total_earned':0,'last_accrual':datetime.now().isoformat()}
	except Exception:return{'balance':0,'accumulated_interest':.0,'total_earned':0,'last_accrual':None}
@db_tx
@_loc
def dep_ts(user_id,amount):
	try:
		if amount<=0:return False,_l('Сумма должна быть больше 0!')
		cbt=get_ubt(user_id)
		if cbt+amount>BML:mca=max(0,BML-cbt);return False,_lf('Превышен лимит банка (100kk mCoin)! Вы можете внести ещё максимум {0} m¢.',(_fmt(for_num(mca),'',-1),))
		cursor.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?',(amount,user_id,amount))
		if cursor.rowcount==0:return False,_l('Недостаточно средств на балансе!')
		get_sa(user_id);cursor.execute('UPDATE savings_accounts SET balance = balance + ? WHERE user_id = ?',(amount,user_id));ns=datetime.now().strftime('%d-%m-%y %H:%M');cursor.execute("INSERT INTO savings_history (user_id, type, amount, created_at) VALUES (?, 'deposit', ?, ?)",(user_id,amount,ns));conn.commit();acc=get_sa(user_id);return True,acc['balance']
	except Exception as e:return False,str(e)
@db_tx
@_loc
def wit_fs(user_id,amount):
	try:
		if amount<=0:return False,_l('Сумма должна быть больше 0!')
		acc=get_sa(user_id);ta=acc['balance']+int(acc['accumulated_interest'])
		if ta<=0:return False,_l('На накопительном счете нет средств!')
		if amount>ta:amount=ta
		itw=min(int(acc['accumulated_interest']),amount);btw=amount-itw;cursor.execute('\n            UPDATE savings_accounts\n            SET balance = balance - ?,\n                accumulated_interest = MAX(0.0, COALESCE(accumulated_interest, 0.0) - ?),\n                total_earned = total_earned + ?\n            WHERE user_id = ? AND balance >= ?\n        ',(btw,itw,itw,user_id,btw))
		if cursor.rowcount==0:return False,_l('Недостаточно средств на накопительном счете!')
		cursor.execute('UPDATE users SET balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(amount,amount,user_id));ns=datetime.now().strftime('%d-%m-%y %H:%M');cursor.execute("INSERT INTO savings_history (user_id, type, amount, created_at) VALUES (?, 'withdraw', ?, ?)",(user_id,amount,ns));conn.commit();ud=get_user(user_id);return True,{'withdrawn':amount,'balance':ud['balance']}
	except Exception as e:return False,str(e)
def get_sh(user_id,limit=5,offset=0):
	try:cursor.execute('SELECT type, amount, created_at FROM savings_history WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?',(user_id,limit,offset));return cursor.fetchall()
	except Exception:return[]
def get_shc(user_id):
	try:cursor.execute('SELECT COUNT(*) FROM savings_history WHERE user_id = ?',(user_id,));row=cursor.fetchone();return row[0]if row else 0
	except Exception:return 0
def reg_ref(referrer_id,referral_id):
	try:
		if referrer_id==referral_id:return False
		cursor.execute('SELECT referred_by, games, lost FROM users WHERE user_id = ?',(referral_id,));row=cursor.fetchone()
		if row:
			rb,gc,lc=row[0],row[1]or 0,row[2]or 0
			if rb or gc>0 or lc>0:return False
		ns=datetime.now().strftime('%d.%m.%Y %H:%M');cursor.execute('\n            INSERT INTO referrals (referrer_id, referral_id, is_active, bonus_paid, earned_from_losses, joined_at)\n            VALUES (?, ?, 0, 0, 0, ?)\n            ON CONFLICT (referral_id) DO NOTHING\n        ',(referrer_id,referral_id,ns));cursor.execute('UPDATE users SET referred_by = ? WHERE user_id = ?',(referrer_id,referral_id));conn.commit();return True
	except Exception:return False
@_loc
async def ref_start(user_id):
	try:
		cursor.execute('SELECT referrer_id, is_active FROM referrals WHERE referral_id = ?',(user_id,));row=cursor.fetchone()
		if not row or row[1]==1:return
		ri=row[0];cursor.execute('UPDATE referrals SET is_active = 1, bonus_paid = 100000 WHERE referral_id = ?',(user_id,));ru=get_user(ri);upd_use(ri,balance=ru['balance']+100000,ref_count=ru['ref_count']+1,ref_earned=ru['ref_earned']+100000);conn.commit()
		try:nv=get_udn(user_id);ul=f'<a href="tg://user?id={user_id}">{html.escape(nv)}</a>';mt=_lf("🎁 <b>Реферальный бонус!</b>\nТвой друг {0} выполнил условие (сыграл игру или забрал бонус).\nТебе начислено <b>100'000 mCoin</b>!",(_fmt(ul,'',-1),),user_id=ri);await bot.send_message(chat_id=ri,text=mt,parse_mode=PM.HTML)
		except Exception:pass
	except Exception:pass
async def ref_loss(user_id,lost_amount):
	if lost_amount<=0:return
	try:
		cursor.execute('SELECT referrer_id, is_active FROM referrals WHERE referral_id = ?',(user_id,));row=cursor.fetchone()
		if not row or row[1]!=1:return
		ri=row[0];ca=int(lost_amount*.02)
		if ca<1:return
		ru=get_user(ri);upd_use(ri,balance=ru['balance']+ca,ref_earned=ru['ref_earned']+ca);cursor.execute('UPDATE referrals SET earned_from_losses = earned_from_losses + ? WHERE referral_id = ?',(ca,user_id));conn.commit()
	except Exception:pass
def get_tr(limit=10):
	try:cursor.execute('\n            SELECT user_id, ref_count, ref_earned FROM users\n            WHERE ref_count > 0\n            ORDER BY ref_count DESC, ref_earned DESC LIMIT ?\n        ',(limit,));return cursor.fetchall()
	except Exception:return[]
def get_url(referrer_id,limit=5,offset=0):
	try:cursor.execute('\n            SELECT referral_id, is_active, bonus_paid, earned_from_losses, joined_at\n            FROM referrals\n            WHERE referrer_id = ?\n            ORDER BY referral_id DESC LIMIT ? OFFSET ?\n        ',(referrer_id,limit,offset));return cursor.fetchall()
	except Exception:return[]
def get_urc(referrer_id):
	try:cursor.execute('SELECT COUNT(*) FROM referrals WHERE referrer_id = ?',(referrer_id,));row=cursor.fetchone();return row[0]if row else 0
	except Exception:return 0
def is_bc(text,chat_type='private'):
	if not text:return False
	text=text.strip().lower()
	if chat_type=='private':return True
	if text.startswith('/')or text=='снежок'or text in SN_TOP:return True
	pa=text.split();fi=pa[0];ct=['мины','mines','м','башня','tower','бш','квак','qwak','frog','лягушка','игры','игра','games','game','catalog','каталог','ігри','гра','ойындар','ойын','баланс','б','бал','balance','bal','b','теңгерім','бонус','bonus','топ','top','дать','пер','раздача','роздача','giveaway','transfer','история','недавние','history','історія','тарих','алмазы','алмаз','diamond','diamonds','золото','gold','голд','з','21','очко','ochko','twentyone','краш','crash','кр','слоты','слот','slots','slot','боулинг','bowling','бо','кубик','куб','dice','монета','монетка','coin','сундук','сунд','chest','рыбалка','рыба','fish','fishing','скретч','scratch','скретчка','чек','чеки','check','checks','рулетка','roulette','рул','дартс','darts','дс','dart','баскетбол','basketball','баскет','бс','бк','футбол','football','фб','промо','promo','гет','get','поинт','поинты','point','points','mp','мп','send','перевод','рекорды','рекорд','records','record','рекорди','рекордтар','депозит','депозиты','деп','банк','deposit','deposits','dep','bank','депозити','обменник','exchange','обмінник','айырбастау','заработать','заработок','earning','earn','заробити','заробіток','табыс','продвижение','promote','просування','ілгерілету','храм','temple','настройки','settings','налаштування','баптаулар','язык','language','lang','мова','тіл','реф','рефералы','реферал','ref','referral']
	if fi in ct:return True
	if text in['топ чата','топ ч','топ чат','топ беседы','топбеседы','top chat','chat top','топ чату','чат тобы','топ игроков','мировой топ','top players','world top','топ гравців','світовий топ','ойыншылар тобы','әлемдік топ','история игр','недавние игры','игры история','recent games','game history','історія ігор','ойындар тарихы','топ рекорды','топ рекордов','топ рекорд','top records']:return True
	return False
@dp.message.outer_middleware()
@_loc
async def sav_um(handler,event,data):
	txt=(event.text or event.caption or '').lstrip()
	data['cmd_key']=txt.split(None,1)[0][1:].partition('@')[0]if txt.startswith('/')else''
	if event.from_user:
		_ens_ul(event.from_user);sav_use(event.from_user.id,event.from_user.username,event.from_user.first_name)
		if event.chat and event.chat.type in['group','supergroup']:
			if not event.from_user.is_bot and not event.sender_chat:add_cm(event.from_user.id,event.chat.id)
			if event.left_chat_member:drop_cm(event.left_chat_member.id,event.chat.id)
		bi=che_ub(event.from_user.id)
		if bi:
			ct=event.chat.type if event.chat else'private';mt=event.text or event.caption or''
			if is_bc(mt,ct):run=get_udn(event.from_user.id,event.from_user.first_name)or _l('Игрок');cun=html.escape(run);ul=f'<a href="tg://user?id={event.from_user.id}">{cun}</a>';await event.reply(_lf('<b>{0} ты заблокирован! 🚫\n</b><i>Причина: {1}\n</i><i>До: {2}</i>',(_fmt(ul,'',-1),_fmt(bi['reason'],'',-1),_fmt(_l('Навсегда')if bi.get('is_perm')else bi['until_str'],'',-1))),parse_mode=PM.HTML)
			return
	dt=DEMO_CTX.set(bool(event.from_user and is_dgefu(event,event.from_user.id)))
	try:return await handler(event,data)
	finally:DEMO_CTX.reset(dt)
@dp.callback_query.outer_middleware()
@_loc
async def sav_ucm(handler,event,data):
	if event.from_user:
		_ens_ul(event.from_user);sav_use(event.from_user.id,event.from_user.username,event.from_user.first_name)
		if event.message and event.message.chat and event.message.chat.type in['group','supergroup']:add_cm(event.from_user.id,event.message.chat.id)
		bi=che_ub(event.from_user.id)
		if bi:await event.answer(_lf('Ты заблокирован! 🚫\nПричина: {0}\nДо: {1}',(_fmt(bi['reason'],'',-1),_fmt(_l('Навсегда')if bi.get('is_perm')else bi['until_str'],'',-1))),show_alert=True);return
	dt=DEMO_CTX.set(bool(event.from_user and is_dgefu(event,event.from_user.id)))
	try:return await handler(event,data)
	finally:DEMO_CTX.reset(dt)
def drop_cm(uid,cid):
	with conn:conn.execute('DELETE FROM chat_members WHERE user_id=? AND chat_id=?',(uid,cid))
	_kno_cm.pop((uid,cid),None)
def add_cm(user_id,chat_id):
	key=user_id,chat_id
	if key in _kno_cm:_kno_cm.move_to_end(key);return True
	try:cursor.execute('INSERT INTO chat_members (user_id, chat_id) VALUES (?, ?) ON CONFLICT (user_id, chat_id) DO NOTHING',(user_id,chat_id));conn.commit();_cac_put(_kno_cm,key,True);return True
	except Exception:return False
def get_tu(limit=10,chat_id=None):
	try:
		if chat_id:cursor.execute('\n                SELECT user_id, balance FROM users \n                WHERE user_id NOT IN (SELECT user_id FROM top_bans)\n                AND COALESCE(balance, 0) > 0\n                AND user_id IN (\n                    SELECT user_id FROM chat_members WHERE chat_id = ?\n                    UNION\n                    SELECT owner_id AS user_id FROM active_games_state WHERE chat_id = ?\n                )\n                ORDER BY balance DESC LIMIT ?\n            ',(chat_id,chat_id,limit))
		else:cursor.execute('\n                SELECT user_id, balance FROM users \n                WHERE user_id NOT IN (SELECT user_id FROM top_bans)\n                AND COALESCE(balance, 0) > 0\n                ORDER BY balance DESC LIMIT ?\n            ',(limit,))
		return cursor.fetchall()
	except Exception:return[]
def get_ur(user_id,chat_id=None):
	if is_tb(user_id):return 0
	try:
		cursor.execute('SELECT COALESCE(balance, 0) FROM users WHERE user_id = ?',(user_id,));ubr=cursor.fetchone()
		if not ubr:return 0
		ub=int(ubr[0]or 0)
		if ub<=0:return 0
		if chat_id:cursor.execute('\n                SELECT COUNT(*) + 1 FROM users \n                WHERE user_id NOT IN (SELECT user_id FROM top_bans)\n                AND COALESCE(balance, 0) > ?\n                AND COALESCE(balance, 0) > 0\n                AND user_id IN (\n                    SELECT user_id FROM chat_members WHERE chat_id = ?\n                    UNION\n                    SELECT owner_id AS user_id FROM active_games_state WHERE chat_id = ?\n                )\n            ',(ub,chat_id,chat_id))
		else:cursor.execute('\n                SELECT COUNT(*) + 1 FROM users \n                WHERE user_id NOT IN (SELECT user_id FROM top_bans)\n                AND COALESCE(balance, 0) > ?\n                AND COALESCE(balance, 0) > 0\n            ',(ub,))
		res=cursor.fetchone();return int(res[0])if res and res[0]else 0
	except Exception:return 0
def for_num(num):
	num=int(num)
	if num>=0xe8d4a51000:v=num/0xe8d4a51000;s=f"{v:.2f}".rstrip('0').rstrip('.');return f"{s}kkkk"
	elif num>=1000000000:v=num/1000000000;s=f"{v:.2f}".rstrip('0').rstrip('.');return f"{s}kkk"
	elif num>=1000000:v=num/1000000;s=f"{v:.2f}".rstrip('0').rstrip('.');return f"{s}kk"
	return f"{num:,}".replace(',',"'")
def par_amo(text):
	if not text:return None
	text=text.lower().strip().replace("'",'').replace(' ','');mul=1
	if text.endswith('кккк')or text.endswith('kkkk'):mul=0xe8d4a51000;text=text[:-4]
	elif text.endswith('ккк')or text.endswith('kkk'):mul=1000000000;text=text[:-3]
	elif text.endswith('кк')or text.endswith('kk'):mul=1000000;text=text[:-2]
	elif text.endswith('к')or text.endswith('k'):mul=1000;text=text[:-1]
	if mul==1 and re.match('^\\d{1,3}([.,]\\d{3})+$',text):text=re.sub('[.,]','',text)
	else:text=text.replace(',','.')
	try:num=float(text);return int(num*mul)
	except ValueError:return None
def res_ba(text,balance=0):
	if not text:return None
	t=text.lower().strip()
	if t in['все','всё','all','allin','вб','ва-банк','вабанк','ва банк','усе','всі','барлығы','бәрі']:return balance
	if t in['пол','половина','half','1/2','пів','половину','жарты','жартысы']:return balance//2
	return par_amo(text)
def par_mul(text):
	if not text:return None
	text=text.lower().strip();text=text.lstrip('xх').rstrip('xх');text=text.replace("'",'').replace(' ','').replace(',','.');mul=1.
	if text.endswith('кккк')or text.endswith('kkkk'):mul=1e12;text=text[:-4]
	elif text.endswith('ккк')or text.endswith('kkk'):mul=1e9;text=text[:-3]
	elif text.endswith('кк')or text.endswith('kk'):mul=1e6;text=text[:-2]
	elif text.endswith('к')or text.endswith('k'):mul=1e3;text=text[:-1]
	try:num=float(text);return round(num*mul,2)
	except ValueError:return None
def gen_min(count):rng=secrets.SystemRandom();po=list(range(25));rng.shuffle(po);return set(rng.sample(po,count))
def gen_tm(count):
	rng=secrets.SystemRandom();to=[]
	for _ in range(TORO):co=list(range(TOCO));rng.shuffle(co);to.append(set(rng.sample(co,count)))
	return to
def gen_qm():
	rng=secrets.SystemRandom();to=[]
	for row in range(QWRO):cnt=QMC.get(row,0);co=list(range(QWCO));rng.shuffle(co);to.append(set(rng.sample(co,cnt)))
	return to
def gen_dm(count):
	rng=secrets.SystemRandom();dt=[]
	for _ in range(DIRO):co=list(range(DICO));rng.shuffle(co);dt.append(set(rng.sample(co,count)))
	return dt
_TOMU={1:{0:1.,1:1.21,2:1.52,3:1.89,4:2.37,5:2.96,6:3.7,7:4.63,8:5.78,9:7.23},2:{0:1.,1:1.62,2:2.69,3:4.49,4:7.48,5:12.47,6:20.79,7:34.65,8:57.75,9:96.25},3:{0:1.,1:2.42,2:6.06,3:15.16,4:37.89,5:94.73,6:238.62,7:592.04,8:1480.1,9:3700.25},4:{0:1.,1:4.85,2:24.25,3:121.25,4:606.25,5:3031.25,6:15156.25,7:75781.25,8:378906.25,9:1894531.25}}
def get_tm(mine_count,level):mu=_TOMU;return mu.get(mine_count,{}).get(level,1.)
_QWMU={0:1.,1:1.,2:1.21,3:2.,4:5.05,5:25.25}
def get_qm(level):mu=_QWMU;return mu.get(level,1.)
_DIMU={1:{0:1.,1:1.46,2:2.18,3:3.27,4:4.91,5:7.37,6:11.05,7:16.57,8:24.86,9:37.29,10:55.94,11:83.9,12:125.86,13:188.79,14:283.18,15:424.77,16:637.16},2:{0:1.,1:2.91,2:8.73,3:26.19,4:78.57,5:235.71,6:707.13,7:2121.39,8:6364.17,9:19092.51,10:57277.53,11:171832.59,12:515497.77,13:1546493.31,14:4639479.93,15:13918439.79,16:41755319.37}}
def get_dm(mine_count,level):mu=_DIMU;return mu.get(mine_count,{}).get(level,1.)
_MIMU={1:{0:1.,1:1.01,2:1.05,3:1.1,4:1.15,5:1.21,6:1.28,7:1.35,8:1.43,9:1.52,10:1.62,11:1.73,12:1.87,13:2.02,14:2.2,15:2.41,16:2.66,17:2.96,18:3.32,19:3.76,20:4.31,21:5.,22:5.88,23:7.04,24:8.59},2:{0:1.,1:1.05,2:1.15,3:1.26,4:1.39,5:1.53,6:1.7,7:1.9,8:2.14,9:2.42,10:2.77,11:3.2,12:3.73,13:4.41,14:5.29,15:6.47,16:8.09,17:10.37,18:13.68,19:18.72,20:26.74,21:40.43,22:65.96,23:120.19},3:{0:1.,1:1.1,2:1.26,3:1.45,4:1.68,5:1.96,6:2.3,7:2.73,8:3.28,9:3.98,10:4.9,11:6.13,12:7.8,13:10.14,14:13.51,15:18.54,16:26.34,17:38.94,18:60.32,19:98.76,20:172.97,21:330.78,22:714.3},4:{0:1.,1:1.15,2:1.39,3:1.68,4:2.05,5:2.53,6:3.17,7:4.01,8:5.16,9:6.74,10:8.96,11:12.16,12:16.91,13:24.18,14:35.75,15:55.06,16:88.93,17:151.98,18:278.3,19:552.47,20:1209.71,21:3029.88},5:{0:1.,1:1.21,2:1.53,3:1.96,4:2.53,5:3.32,6:4.43,7:6.01,8:8.33,9:11.8,10:17.16,11:25.75,12:40.13,13:65.21,14:111.78,15:204.94,16:409.88,17:922.22,18:2459.26,19:8607.41,20:51644.48},6:{0:1.,1:1.28,2:1.7,3:2.3,4:3.17,5:4.43,6:6.33,7:9.25,8:13.88,9:21.35,10:33.93,11:56.03,12:96.94,13:177.72,14:350.51,15:764.74,16:1891.07,17:5673.22,18:22692.89,19:170196.67}}
def get_mul(mine_count,level):
	mu=_MIMU
	if mine_count in mu and level in mu[mine_count]:return mu[mine_count][level]
	try:
		sa=25-mine_count
		if level<=0 or level>sa:return 1.
		p=math.comb(sa,level)/math.comb(25,level);return round(.97/p,2)
	except Exception:return 1.
GORO=12
GOCO=2
GOMU={1:2,2:4,3:8,4:16,5:32,6:64,7:128,8:256,9:512,10:1024,11:2048,12:4096}
GQE='<tg-emoji emoji-id="5436113877181941026">❓</tg-emoji>'
GBE='<tg-emoji emoji-id="5276032951342088188">💥</tg-emoji>'
def get_ck(user_id,chat_id):return f"{user_id}_{chat_id}"
def _rem_mes(bucket,key,message_id):
	me=bucket.setdefault(key,[])
	if message_id not in me:me.append(message_id)
async def _del_mes(chat_id,message_ids,telegram_bot=None):
	telegram_bot=telegram_bot or bot;ui=list(dict.fromkeys(message_ids))
	for of in range(0,len(ui),100):
		ba=ui[of:of+100]
		if len(ba)>1:
			try:await telegram_bot.delete_messages(chat_id=chat_id,message_ids=ba);continue
			except Exception:pass
		for mid in ba:
			try:await telegram_bot.delete_message(chat_id=chat_id,message_id=mid)
			except Exception:pass
use_mes={}
game_msgs={}
games={}
act_gam={}
gam_cou=0
exi_con={}
def save_game(game_id,g):
	try:
		gt=g.get('type','mines')
		if'demo_mode'not in g:g['demo_mode']=bool(is_du(g['owner_id']))
		else:g['demo_mode']=bool(g['demo_mode'])
		if gt=='twentyone':mj=json.dumps(g.get('player_cards',[]));rj=json.dumps({'dealer_cards':g.get('dealer_cards',[]),'deck':g.get('deck',[]),'user_first_name':g.get('user_first_name','')})
		elif gt=='gold':mj=json.dumps(g.get('mine_positions',[]));rj=json.dumps(g.get('revealed',{}))
		else:
			mp=g.get('mine_positions')
			if isinstance(mp,set):mj=json.dumps(list(mp))
			elif isinstance(mp,list):mj=json.dumps([list(s)if isinstance(s,set)else s for s in mp])
			else:mj=json.dumps(mp)
			rev=list(g.get('revealed',[]))if not isinstance(g.get('revealed'),dict)else g.get('revealed');rj=json.dumps(rev)
		ds=g.get('created_at_str')
		if not ds:
			ca=g.get('created_at')
			if isinstance(ca,datetime):ds=ca.strftime('%d-%m-%Y %H:%M:%S')
			else:ds=datetime.now().strftime('%d-%m-%Y %H:%M:%S')
		cursor.execute('\n            INSERT INTO active_games_state\n            (game_id, owner_id, chat_id, game_type, stage, bet, mine_count, mine_positions, revealed, level, game_over, won, exploded_mine, demo_mode, created_at)\n            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)\n            ON CONFLICT (game_id) DO UPDATE SET\n                owner_id = EXCLUDED.owner_id,\n                chat_id = EXCLUDED.chat_id,\n                game_type = EXCLUDED.game_type,\n                stage = EXCLUDED.stage,\n                bet = EXCLUDED.bet,\n                mine_count = EXCLUDED.mine_count,\n                mine_positions = EXCLUDED.mine_positions,\n                revealed = EXCLUDED.revealed,\n                level = EXCLUDED.level,\n                game_over = EXCLUDED.game_over,\n                won = EXCLUDED.won,\n                exploded_mine = EXCLUDED.exploded_mine,\n                demo_mode = EXCLUDED.demo_mode,\n                created_at = EXCLUDED.created_at\n        ',(game_id,g['owner_id'],g['chat_id'],g.get('type','mines'),g.get('stage','playing'),g.get('bet',0),g.get('mine_count',0),mj,rj,g.get('level',0),1 if g.get('game_over')else 0,1 if g.get('won')else 0,g.get('exploded_mine'),1 if g.get('demo_mode',False)else 0,ds));conn.commit()
		try:asyncio.create_task(red_sag(g['owner_id'],game_id,g))
		except Exception:pass
	except Exception:pass
def del_game(game_id):
	try:
		cursor.execute('DELETE FROM active_games_state WHERE game_id = ?',(game_id,));conn.commit()
		try:
			g=games.get(game_id);oi=g['owner_id']if g else 0
			if oi:asyncio.create_task(red_rag(oi,game_id))
		except Exception:pass
	except Exception:pass
def loa_aagfd():
	try:
		cursor.execute('SELECT game_id, owner_id, chat_id, game_type, stage, bet, mine_count, mine_positions, revealed, level, game_over, won, exploded_mine, demo_mode, created_at FROM active_games_state');ro=cursor.fetchall()
		for r in ro:
			gid,oid,cid,gt,st,bet,mc,mj,rj,le,go,won,em,dm,ds=r
			try:cd=datetime.strptime(ds,'%d-%m-%Y %H:%M:%S')
			except Exception:cd=datetime.now()
			if gt=='twentyone':
				try:pc=[tuple(c)for c in json.loads(mj)]if mj else[];rd=json.loads(rj)if rj else{};dc=[tuple(c)for c in rd.get('dealer_cards',[])]if isinstance(rd,dict)else[];de=[tuple(c)for c in rd.get('deck',[])]if isinstance(rd,dict)else[];ufn=rd.get('user_first_name','')if isinstance(rd,dict)else''
				except Exception:pc,dc,de,ufn=[],[],[],''
				games[gid]={'type':gt,'demo_mode':bool(dm),'stage':st,'bet':bet,'deck':de or cre_d2(),'player_cards':pc,'dealer_cards':dc,'owner_id':oid,'chat_id':cid,'game_over':bool(go),'won':bool(won),'created_at':cd,'created_at_str':ds,'settled':bool(go)or bool(won),'expired':False,'message_id':None,'user_first_name':ufn}
				if not bool(go):act_gam[oid]=gid
				continue
			if gt=='gold':
				try:mp=json.loads(mj)if mj else[];rr=json.loads(rj)if rj else{};re={int(k):int(v)for(k,v)in rr.items()}if isinstance(rr,dict)else{}
				except Exception:mp,re=[],{}
				games[gid]={'type':gt,'demo_mode':bool(dm),'stage':st,'bet':bet,'mine_positions':mp,'revealed':re,'level':le,'game_over':bool(go),'won':bool(won),'exploded_mine':em,'owner_id':oid,'chat_id':cid,'cashed_out':False,'bet_placed':len(re)>0,'moves_count':len(re),'created_at':cd,'created_at_str':ds,'settled':False,'expired':False,'message_id':None,'is_edited':False}
				if not bool(go):act_gam[oid]=gid
				continue
			try:
				mr=json.loads(mj)if mj else[]
				if gt=='mines':mp=set(mr)
				elif gt in['tower','qwak','diamonds']:mp=[set(s)if isinstance(s,list)else s for s in mr]
				else:mp=mr
			except Exception:mp=set()
			try:re=set(json.loads(rj))if rj else set()
			except Exception:re=set()
			games[gid]={'type':gt,'demo_mode':bool(dm),'stage':st,'bet':bet,'mine_count':mc,'mine_positions':mp,'revealed':re,'level':le,'game_over':bool(go),'won':bool(won),'exploded_mine':em,'owner_id':oid,'chat_id':cid,'cashed_out':False,'bet_placed':len(re)>1 if gt=='qwak'else len(re)>0,'moves_count':max(0,len(re)-1)if gt=='qwak'else len(re),'created_at':cd,'created_at_str':ds,'settled':False,'expired':False,'message_id':None,'is_edited':False}
			if not bool(go):act_gam[oid]=gid
	except Exception:pass
def get_ngi():
	global gam_cou
	try:cursor.execute('SELECT MAX(game_id) FROM active_games_state');row=cursor.fetchone();dm=row[0]if row and row[0]else 0
	except Exception:dm=0
	gam_cou=max(gam_cou+1,dm+1,int(datetime.now().timestamp()));return gam_cou
loa_aagfd()
GRSI=5
TOCE=25
TORO=9
TOCO=5
QWRO=5
QWCO=5
QMC={0:0,1:1,2:2,3:3,4:4}
QSC=2
QPEI='5395325195542078574'
QMEI='5469654973308476699'
QBEI='5276032951342088188'
QSEI='5427009714745517609'
QPE=f'<tg-emoji emoji-id="{QPEI}">🍀</tg-emoji>'
QME=f'<tg-emoji emoji-id="{QMEI}">💣</tg-emoji>'
QBE=f'<tg-emoji emoji-id="{QBEI}">💥</tg-emoji>'
QSE=f'<tg-emoji emoji-id="{QSEI}">✅</tg-emoji>'
DIRO=16
DICO=3
eve_par={}
eve_mi=None
eve_ci=None
eve_num=None
eve_pri=None
eve_act=False
eve_sta=False
eve_tt=None
ev_ti_ta=None
eve_mn=1
ev_ma_nu=250
EITC=['5206607081334906820','5247011187308140698','5255703720078879038','5276032951342088188','5280769763398671636','5307594157739515229','5309815458990433715','5350612670435313545','5372926953978341366','5372981976804366741','5386367538735104399','5393194986252542669','5418238674267556907','5427009714745517609','5431577498364158238','5436040291507247633','5436113877181941026','5442983582882601962','5465368548702446780','5467671759274661866','5469654973308476699','5469785308386041323','5471960722206366390','5472212780952066876','5472255352667904566','5472283700884660912','5836936408681421518','5852868430952144622','5881948563591666817','5920090136627908485','5809949600152296075','5283080528818360566','544528490978621387','5361741454685256344','5258203794772085854']
async def get_cm(chat_id):
	try:
		me=[]
		async for me2 in bot.get_chat_members(chat_id):me.append(me2.user.id)
		return me
	except Exception:return[]
@_loc
async def che_egt():
	while True:
		try:
			now=datetime.now();ei=[]
			for(gid,gd)in list(games.items()):
				if not gd.get('game_over',False)and not gd.get('settled',False)and not gd.get('expired',False):
					ca=gd.get('created_at')
					if ca and now-ca>timedelta(hours=12):ei.append(gid)
			for gid in ei:
				gd=games.get(gid)
				if not gd or gd.get('settled',False)or gd.get('expired',False):continue
				gd['game_over']=True;gd['expired']=True;gd['settled']=True;uid=gd['owner_id'];bet=gd.get('bet',0);gt=gd.get('type','mines');nm={'mines':_l('мины',user_id=uid),'tower':_l('башня',user_id=uid),'qwak':_l('квак',user_id=uid),'scratch':_l('скретч',user_id=uid),'diamonds':_l('алмазы',user_id=uid),'twentyone':'21','gold':_l('золото',user_id=uid)};gt2=nm.get(gt,_l('мины',user_id=uid))
				if not gd.get('demo_mode',False)and not is_du(uid):ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);ds=gd.get('created_at_str',now.strftime('%d-%m-%Y %H:%M:%S'));hist_add(uid,gt,bet,'expired',0,ds)
				else:ds=gd.get('created_at_str',now.strftime('%d-%m-%Y %H:%M:%S'))
				del_game(gid);mt=_lf('💾 Игра «{0}», начавшаяся {1}, была завершена из-за бездействия. <b>{2} mCoin были возвращены на баланс.</b>',(_fmt(_label(gt2,user_id=uid),'',-1),_fmt(ds,'',-1),_fmt(for_num(bet),'',-1)),user_id=uid)
				try:await bot.send_message(chat_id=uid,text=mt,parse_mode=PM.HTML)
				except Exception:pass
				if act_gam.get(uid)==gid:del act_gam[uid]
		except Exception:pass
		await asyncio.sleep(60)
@_loc
async def sho_cat(message_or_callback,user_id,user_name,chat_id,is_group=False,edit=False):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';txt=f'{ul}\n<b><tg-emoji emoji-id="5309815458990433715">🎮</tg-emoji>{tr(user_id,"catalog_title")}\n<code>·····················</code></b>\n<blockquote> <i>{tr(user_id,"catalog_hint")}</i></blockquote>';kb=[[IKB(text=tr(user_id,'catalog_fast'),callback_data='catalog_fast',style='primary',icon_custom_emoji_id='5449683594425410231'),IKB(text=tr(user_id,'catalog_modes'),callback_data='catalog_modes',style='primary',icon_custom_emoji_id='5361741454685256344')]]
	if not is_group:kb.append([IKB(text=tr(user_id,'settings_back'),callback_data='back',icon_custom_emoji_id='5255703720078879038')])
	kb2=IKM(inline_keyboard=kb)
	if isinstance(message_or_callback,types.Message):msg=await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
	elif edit:
		try:msg=await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
		except Exception:msg=await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
	else:msg=await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
	key=get_ck(user_id,chat_id)
	if key not in use_mes:use_mes[key]=[]
	if msg:_rem_mes(use_mes,key,msg.message_id)
@_loc
async def sho_fgc(callback:types.CallbackQuery,user_id,user_name,chat_id,is_group=False):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';txt=f'{ul}\n<b><tg-emoji emoji-id="5449683594425410231">⚡</tg-emoji>{tr(user_id,"catalog_fast_title")}\n<code>·····················</code></b>\n<blockquote> <i>{tr(user_id,"catalog_fast_hint")}</i></blockquote>';kb=[[IKB(text=_l('🎰 Слоты'),callback_data='info_slots',style='primary'),IKB(text=_l('🧰 Сундук'),callback_data='info_chest',style='primary')],[IKB(text=_l('🪙 Монетка'),callback_data='info_coin',style='primary'),IKB(text=_l('🎲 Кубик'),callback_data='info_dice',style='primary')],[IKB(text=_l('🎳 Боулинг'),callback_data='info_bowling',style='primary'),IKB(text=_l('🎯 Дартс'),callback_data='info_darts',style='primary')],[IKB(text=_l('🏀 Баскетбол'),callback_data='info_basketball',style='primary'),IKB(text=_l('⚽ Футбол'),callback_data='info_football',style='primary')],[IKB(text=_l('🚀 Краш'),callback_data='info_crash',style='primary'),IKB(text=_l('🎣 Рыбалка'),callback_data='info_fishing',style='primary')],[IKB(text=_l('🎫 Скретч'),callback_data='info_scratch',style='primary')],[IKB(text=tr(user_id,'settings_back'),callback_data='catalog_main',icon_custom_emoji_id='5255703720078879038')]];kb2=IKM(inline_keyboard=kb)
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
	except Exception:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
	key=get_ck(user_id,chat_id)
	if key not in use_mes:use_mes[key]=[]
	if msg:_rem_mes(use_mes,key,msg.message_id)
@_loc
async def sho_mgc(callback:types.CallbackQuery,user_id,user_name,chat_id,is_group=False):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';txt=f'{ul}\n<b><tg-emoji emoji-id="5361741454685256344">🕹</tg-emoji>{tr(user_id,"catalog_modes_title")}\n<code>·····················</code></b>\n<blockquote> <i>{tr(user_id,"catalog_modes_hint")}</i></blockquote>';kb=[[IKB(text=_l('Мины'),callback_data='mines',style='primary',icon_custom_emoji_id='5469654973308476699'),IKB(text=_l('🛕 Башня'),callback_data='tower',style='primary')],[IKB(text=_l('Квак'),callback_data='qwak',style='primary',icon_custom_emoji_id=QPEI),IKB(text=_l('Алмазы'),callback_data='diamonds',style='primary',icon_custom_emoji_id='5307594157739515229')],[IKB(text=_l('🃏 21 (Очко)'),callback_data='info_twentyone',style='primary'),IKB(text=_l('🌼 Золото'),callback_data='gold',style='primary',icon_custom_emoji_id='5370731117588523522')],[IKB(text=_l('🎱 Рулетка'),callback_data='info_roulette',style='primary')],[IKB(text=tr(user_id,'settings_back'),callback_data='catalog_main',icon_custom_emoji_id='5255703720078879038')]];kb2=IKM(inline_keyboard=kb)
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
	except Exception:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb2,disable_web_page_preview=True)
	key=get_ck(user_id,chat_id)
	if key not in use_mes:use_mes[key]=[]
	if msg:_rem_mes(use_mes,key,msg.message_id)
async def _get_ti(user_id,settings):
	if settings.get('bot_nickname'):return settings['bot_nickname'],None
	cursor.execute('SELECT first_name, username FROM users WHERE user_id = ?',(user_id,));row=cursor.fetchone()
	if row and row[0]:return row[0],row[1]
	if row and row[1]and not settings.get('hide_top_username'):return row[1],row[1]
	try:usr=await bot.get_chat(user_id);sav_use(user_id,usr.username,usr.first_name);return usr.first_name or _l('Пользователь'),usr.username
	except Exception:nm=_l('Пользователь')if settings.get('hide_top_username')else get_udn(user_id);return nm,None
@_loc
async def show_top(message,chat_id=None,snow=False):
	uid2=message.from_user.id
	if snow:tu,ur,total=snow_top(uid2);ti='МИРОВОЙ ТОП ПО СНЕЖИНКАМ'
	elif chat_id:add_cm(uid2,chat_id);tu=get_tu(10,chat_id);ti=tr(uid2,'top_chat')
	else:tu=get_tu(10);ti=tr(uid2,'top_world')
	if not tu and not snow:await message.answer(f"<i>{tr(uid2,"top_empty")}</i>",parse_mode=PM.HTML);return
	re=['<tg-emoji emoji-id="5765089714717596171">🥇</tg-emoji>','<tg-emoji emoji-id="5767304320114498155">🥈</tg-emoji>','<tg-emoji emoji-id="5764928223947267454">🥉</tg-emoji>','<tg-emoji emoji-id="5334644364280866007">🏅</tg-emoji>','<tg-emoji emoji-id="5334644364280866007">🏅</tg-emoji>','<tg-emoji emoji-id="5334644364280866007">🏅</tg-emoji>','<tg-emoji emoji-id="5334644364280866007">🏅</tg-emoji>','<tg-emoji emoji-id="5334644364280866007">🏅</tg-emoji>','<tg-emoji emoji-id="5334644364280866007">🏅</tg-emoji>','<tg-emoji emoji-id="5334644364280866007">🏅</tg-emoji>'];txt=f'<tg-emoji emoji-id="5280769763398671636">🏆</tg-emoji><b>{ti}</b>\n\n'
	if snow:
		txt=f'{MAN} <b>{ti}</b>\n\n'
		if not tu:txt+=f'<i>{tr(uid2,"top_empty")}</i>'
	for(i,(uid,bal))in enumerate(tu):
		cfg=user_cfg(uid);rn,un=await _get_ti(uid,cfg)
		if cfg.get('bot_nickname'):rn=cfg['bot_nickname']
		elif un and not cfg.get('hide_top_username'):rn=f"@{un}"
		cn=html.escape(str(rn));txt+=f"{re[i]} {i+1}.  {cn} | <code>{for_num(bal)}</code>{SNOW if snow else ' m¢'}\n"
	if not snow:ur=get_ur(uid2,chat_id)if chat_id else get_ur(uid2)
	if ur>0:
		if not snow:total=get_user(uid2)["balance"]
		if ur<=10:ce=re[ur-1]
		else:ce='🎖️'
		cfg=user_cfg(uid2);rn,un=await _get_ti(uid2,cfg)
		if cfg.get('bot_nickname'):rn=cfg['bot_nickname']
		elif un and not cfg.get('hide_top_username'):rn=f"@{un}"
		cn=html.escape(str(rn));txt+=f"\n<blockquote>{ur}. {ce}  {cn} | <code>{for_num(total)}</code>{SNOW if snow else ' mCoin'}</blockquote>"
	await message.answer(text=txt,parse_mode=PM.HTML)
def get_aug(user_id):
	res=[]
	for(gid,g)in games.items():
		if g.get('owner_id')==user_id:
			if not g.get('game_over',False)and not g.get('settled',False)and not g.get('expired',False):
				if g.get('stage')in['playing','ready']:res.append((gid,g))
	return sorted(res,key=lambda x:x[0],reverse=True)
@_loc
async def sho_rgm(message_or_callback,user_id,user_name,page=1):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';txt=_lf('{0}\n🕓 <b>НЕДАВНИЕ ИГРЫ</b>\n<code>·····················</code>\n<blockquote>ℹ️ Вы можете просмотреть свои недавние игры и продолжить запущенные. Если вы запускали игру более 12 часов назад, она завершилась, и ставка была возвращена на ваш баланс.</blockquote>',(_fmt(ul,'',-1),));un=get_aug(user_id);pp=5;tp=max(1,(len(un)+pp-1)//pp)
	if page>tp:page=tp
	if page<1:page=1
	si=(page-1)*pp;pg=un[si:si+pp];kr=[];tn={'mines':_l('Мины'),'tower':_l('Башня'),'qwak':_l('Квак'),'scratch':_l('Скретч'),'diamonds':_l('Алмазы'),'twentyone':_l('21 (Очко)'),'gold':_l('Золото')}
	for(gid,gd)in pg:gt=gd.get('type','mines');gn=tn.get(gt,_l('Мины'));bs=for_num(gd.get('bet',10));bt=f"{gn} • {bs} mCoin";kr.append([IKB(text=bt,callback_data=f"resume_game_{gid}",style='success',icon_custom_emoji_id='5809949600152296075')])
	if tp>1:
		nb=[]
		if page>1:nb.append(IKB(text='◀️',callback_data=f"recent_page_{page-1}"))
		if page<tp:nb.append(IKB(text='▶️',callback_data=f"recent_page_{page+1}"))
		if nb:kr.append(nb)
	kr.append([IKB(text=_l('История игр'),callback_data='history_games_1',style='primary',icon_custom_emoji_id='5309815458990433715'),IKB(text=_l('Статистика'),callback_data='history_stats',style='primary',icon_custom_emoji_id='5431577498364158238')]);kb=IKM(inline_keyboard=kr)
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
JOIN_Q=('Кого обычно доят на ферме?','Корову','Кота','Собаку','Тюленя'),('Что пчёлы делают из нектара?','Мёд','Сыр','Хлеб','Соль'),('Сколько сторон у треугольника?','Три','Две','Четыре','Пять'),('Что показывает время?','Часы','Компас','Весы','Линейка'),('У кого есть хобот?','У слона','У жирафа','У волка','У зайца'),('Какой месяц идёт после декабря?','Январь','Март','Ноябрь','Февраль'),('Что получается, когда лёд тает?','Вода','Песок','Снег','Камень'),('Какая планета ближе всего к Солнцу?','Меркурий','Земля','Марс','Венера'),('Сколько дней в неделе?','Семь','Шесть','Пять','Восемь'),('Чем измеряют температуру?','Термометром','Весами','Часами','Компасом')
def ver_que(user,previous=None):i2=secrets.choice([i for i in range(len(JOIN_Q))if i!=previous]);qu,*an=JOIN_Q[i2];co=an[0];secrets.SystemRandom().shuffle(an);to=secrets.token_urlsafe(12);btns=[IKB(text=an2,callback_data=f"verify:{to}:{i}",style='primary')for(i,an2)in enumerate(an)];txt=f"{get_um(user.id,user.first_name)}, <i>пройди верификацию и сможешь писать в чат.</i>\n\n<blockquote>«{qu}»</blockquote>\nНа проверку даётся 1 минута.";kb=IKM(inline_keyboard=[btns[:2],btns[2:]]);return to,i2,an.index(co),txt,kb
async def set_jp(chat_id,user_id,allowed):pe=types.ChatPermissions(**{nm:allowed for nm in types.ChatPermissions.model_fields});return await bot.restrict_chat_member(chat_id=chat_id,user_id=user_id,permissions=pe,use_independent_chat_permissions=True,until_date=0)
def cle_ver(token):
	with conn:conn.execute('DELETE FROM join_verifications WHERE token = ?',(token,))
async def sen_ver(user,row):
	to,qu,co,txt,kb=ver_que(user)
	with conn:cl=conn.execute('UPDATE join_verifications SET token = ?, question = ?, correct = ?, deadline = ? WHERE token = ? AND user_id = ? AND deadline IS NULL',(to,qu,co,time.time()+60,row['token'],user.id)).rowcount
	if not cl:return False
	try:
		se=await bot.send_message(user.id,txt,parse_mode=PM.HTML,reply_markup=kb)
		if not se:raise RuntimeError('Verification delivery failed')
	except(TErr,RuntimeError):
		with conn:conn.execute('UPDATE join_verifications SET token = ?, deadline = NULL WHERE token = ?',(row['token'],to))
		return False
	with conn:conn.execute('UPDATE join_verifications SET deadline = ? WHERE token = ?',(time.time()+60,to))
	if row['notice_id']:
		try:await bot.delete_message(row['chat_id'],row['notice_id'])
		except TErr:logging.warning('Could not remove verification notice in %s',row['chat_id'])
	return True
@dp.chat_member(CMF(JOIN_TRANSITION))
async def ver_joi(event:types.ChatMemberUpdated):
	me=event.new_chat_member;usr=me.user;cid=event.chat.id
	if event.chat.type!='supergroup'or usr.is_bot or me.status!='member':return
	try:
		if not await set_jp(cid,usr.id,False):return
	except TErr:logging.exception('Cannot restrict new member in chat %s',cid);return
	to=secrets.token_urlsafe(12)
	with conn:conn.execute('INSERT OR REPLACE INTO join_verifications (chat_id, user_id, token) VALUES (?, ?, ?)',(cid,usr.id,to))
	row=conn.execute('SELECT * FROM join_verifications WHERE token = ?',(to,)).fetchone()
	if await sen_ver(usr,row):return
	try:
		un=(await bot.me()).username;btn=IKB(text='Пройти проверку',style='primary',url=f"https://t.me/{un}?start=verify_{to}");no=await bot.send_message(cid,'Новому участнику нужно пройти проверку в личных сообщениях.',reply_markup=IKM(inline_keyboard=[[btn]]))
		if not no:raise RuntimeError('Verification notice failed')
	except(TErr,RuntimeError):logging.exception('Could not deliver verification in chat %s',cid);return
	with conn:conn.execute('UPDATE join_verifications SET notice_id = ? WHERE token = ?',(no.message_id,to))
@dp.chat_member()
async def can_ver(event:types.ChatMemberUpdated):
	if event.new_chat_member.status in('left','kicked'):drop_cm(event.new_chat_member.user.id,event.chat.id)
	if event.from_user.id!=bot.id or event.new_chat_member.status in('left','kicked'):
		with conn:conn.execute('DELETE FROM join_verifications WHERE chat_id = ? AND user_id = ?',(event.chat.id,event.new_chat_member.user.id))
@dp.message(Command('verify'))
async def verify_fix(message:types.Message):
	if message.chat.type!='private':return
	ro=conn.execute('SELECT * FROM join_verifications WHERE user_id = ? AND deadline IS NULL',(message.from_user.id,)).fetchall()
	if not ro:await message.answer('Нет новых проверок. Если вопрос уже пришёл, ответь на него в течение минуты.');return
	for row in ro:
		if not await sen_ver(message.from_user,row):await message.answer('Не удалось отправить вопрос. Попробуй ещё раз.')
async def sta_ver(message,token):
	row=conn.execute('SELECT * FROM join_verifications WHERE token = ? AND user_id = ?',(token,message.from_user.id)).fetchone()
	if not row:await message.answer('Эта ссылка недействительна или предназначена другому участнику.')
	elif not await sen_ver(message.from_user,row):await message.answer('Не удалось отправить вопрос. Попробуй ещё раз.')
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('verify:')))
async def verify_cb(callback:types.CallbackQuery):
	ma=re.fullmatch('verify:([\\w-]{16}):([0-3])',callback.data)
	if not ma or not callback.message or callback.message.chat.type!='private':await callback.answer('Проверка недоступна.');return
	to,ch=ma.groups();usr=callback.from_user;row=conn.execute('SELECT * FROM join_verifications WHERE token = ? AND user_id = ? AND deadline IS NOT NULL',(to,usr.id)).fetchone()
	if not row:await callback.answer('Этот вопрос уже недействителен.');return
	if row['correct']is None:await callback.answer('Ответ уже проверяется.');return
	if time.time()>=row['deadline']:cle_ver(to);await callback.answer('Время вышло.',show_alert=True);await callback.message.edit_text('Время вышло. Обратись к администратору чата.');return
	if int(ch)!=row['correct']:
		nt,qu,co,txt,kb=ver_que(usr,row['question'])
		with conn:conn.execute('UPDATE join_verifications SET token = ?, question = ?, correct = ? WHERE token = ?',(nt,qu,co,to))
		await callback.answer('Неверно. Попробуй ещё раз!');await callback.message.edit_text(txt,parse_mode=PM.HTML,reply_markup=kb);return
	with conn:conn.execute('UPDATE join_verifications SET correct = NULL WHERE token = ?',(to,))
	try:
		me=await bot.get_chat_member(row['chat_id'],usr.id)
		if not me or me.status!='restricted'or not me.is_member or me.can_send_messages or me.until_date.timestamp()!=0:cle_ver(to);await callback.answer('Права в чате изменились. Обратись к администратору.',show_alert=True);return
		if not conn.execute('SELECT 1 FROM join_verifications WHERE token = ?',(to,)).fetchone():await callback.answer('Проверка уже недействительна.');return
		un=await set_jp(row['chat_id'],usr.id,True)
	except TErr:logging.exception('Could not restore chat permissions in %s',row['chat_id']);un=False
	if not un:
		with conn:conn.execute('UPDATE join_verifications SET correct = ? WHERE token = ?',(row['correct'],to))
		await callback.answer('Не удалось снять ограничение. Попробуй ещё раз.',show_alert=True);return
	cle_ver(to);await callback.answer();await callback.message.edit_text('✅ Проверка пройдена! Теперь ты можешь писать в чат.')
@dp.message(Command('history','история','історія','тарих'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['история','недавние игры','игры история','история игр','history','recent games','game history','історія','історія ігор','тарих','ойындар тарихы']))
@_loc
async def cmd_his(message:types.Message):await sho_rgm(message,message.from_user.id,get_udn(message.from_user.id,message.from_user.first_name),page=1)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('recent_page_')))
@_loc
async def pro_rp(callback:types.CallbackQuery):
	await callback.answer()
	try:pa=int(callback.data.split('_')[-1])
	except Exception:pa=1
	await sho_rgm(callback,callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),page=pa)
@dp.callback_query(_inl_fil(lambda c:c.data=='back_to_history_menu'))
@_loc
async def pro_bthm(callback:types.CallbackQuery):await callback.answer();await sho_rgm(callback,callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),page=1)
@dp.callback_query(_inl_fil(lambda c:c.data=='history_stats'))
@_loc
async def pro_hs(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;un=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{un}</a>';st=user_stat(uid);txt=_lf('{0}\n<tg-emoji emoji-id="5431577498364158238">📊</tg-emoji><b>СТАТИСТИКА ПО ИГРАМ</b>\n<code>·····················</code>\n<blockquote expandable>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> Мины: {1}\n<tg-emoji emoji-id="5283080528818360566">🚀</tg-emoji> Краш: {2}\n🛕 Башня: {3}\n🐸 Квак: {4}\n💠 Алмазы: {5}\n🌼 Золото: {6}\n🎰 Слоты: {7}\n🎳 Боулинг: {8}\n🎲 Кубик: {9}\n🪙 Монетка: {10}\n🧰 Сундук: {11}\n🎣 Рыбалка: {12}\n🎫 Скретч: {13}\n🎱 Рулетка: {14}\n🎯 Дартс: {15}\n🏀 Баскетбол: {16}\n⚽ Футбол: {17}\n🃏 21 (Очко): {18}\n<code>·····················</code>\n🕹 Сыграно: {19} игр\n</blockquote>',(_fmt(ul,'',-1),_fmt(st['mines'],'',-1),_fmt(st['crash'],'',-1),_fmt(st['tower'],'',-1),_fmt(st.get('qwak',0),'',-1),_fmt(st['diamonds'],'',-1),_fmt(st.get('gold',0),'',-1),_fmt(st.get('slots',0),'',-1),_fmt(st.get('bowling',0),'',-1),_fmt(st.get('dice',0),'',-1),_fmt(st.get('coin',0),'',-1),_fmt(st.get('chest',0),'',-1),_fmt(st.get('fishing',0),'',-1),_fmt(st.get('scratch',0),'',-1),_fmt(st.get('roulette',0),'',-1),_fmt(st.get('darts',0),'',-1),_fmt(st.get('basketball',0),'',-1),_fmt(st.get('football',0),'',-1),_fmt(st.get('twentyone',0),'',-1),_fmt(st['total'],'',-1)))+f"\n⛏️ Кирка · {st.get("pick",0)}\n⏫ Апгрейдер · {st.get("upgrade",0)}";kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='back_to_history_menu',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	except Exception:await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('history_games_')))
@_loc
async def pro_hg(callback:types.CallbackQuery):
	await callback.answer()
	try:pa=int(callback.data.split('_')[-1])
	except Exception:pa=1
	uid=callback.from_user.id;un=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{un}</a>';tc=get_uhc(uid);pp=5;tp=max(1,(tc+pp-1)//pp)
	if pa>tp:pa=tp
	if pa<1:pa=1
	of=(pa-1)*pp;ro=get_uh(uid,limit=pp,offset=of);ti={'mines':('💣',_l('Мины')),'tower':('🛕',_l('Башня')),'qwak':('🐸',_l('Квак')),'diamonds':('💠',_l('Алмазы')),'gold':('🌼',_l('Золото')),'crash':('🚀',_l('Краш')),'pick':('⛏️',_l('Кирка')),'upgrade':('⏫','Апгрейдер'),'slots':('🎰',_l('Слоты')),'bowling':('🎳',_l('Боулинг')),'dice':('🎲',_l('Кубик')),'coin':('🪙',_l('Монетка')),'chest':('🧰',_l('Сундук')),'fishing':('🎣',_l('Рыбалка')),'scratch':('🎫',_l('Скретч')),'roulette':('🎱',_l('Рулетка')),'darts':('🎯',_l('Дартс')),'basketball':('🏀',_l('Баскетбол')),'football':('⚽',_l('Футбол')),'twentyone':('🃏',_l('21 (Очко)'))};txt=_lf('{0}\n🕓 <b>История игр:</b>\n\n',(_fmt(ul,'',-1),))
	if not ro:txt+=_l('<i>История игр пуста. Сыграйте в любую игру!</i>\n\n')
	else:
		for(idx,(gt,bet,res,wa,ds))in enumerate(ro):
			ic,nm=ti.get(gt,('🎮',_l('Игра')));txt+=f"{ic} <b>{nm}:</b> {ds}\n";txt+=_lf('💸 <b>Ставка:</b> {0} m¢\n',(_fmt(for_num(bet),'',-1),))
			if res=='win':txt+=_lf('✅ <b>Выигрыш:</b> {0} m¢\n',(_fmt(for_num(wa),'',-1),))
			elif res=='draw':txt+=_lf('🤝 <b>Ничья (возврат):</b> {0} m¢\n',(_fmt(for_num(wa),'',-1),))
			elif res=='expired':txt+=_l('💾 <b>Игра отменена (бездействие)</b>\n')
			else:txt+=_l('❌ <b>Игра проиграна!</b>\n')
			if idx<len(ro)-1:txt+='<code>·····················</code>\n'
		txt+=_lf('\n↗️ <i>Страница {0}/{1}</i>',(_fmt(pa,'',-1),_fmt(tp,'',-1)))
	kr=[];nb=[]
	if pa>5:nb.append(IKB(text='⏮️ 5',callback_data=f"history_games_{pa-5}"))
	if pa>1:nb.append(IKB(text='◀️',callback_data=f"history_games_{pa-1}"))
	if pa<tp:nb.append(IKB(text='▶️',callback_data=f"history_games_{pa+1}"))
	if tp-pa>=5:nb.append(IKB(text='⏩ 5',callback_data=f"history_games_{pa+5}"))
	if nb:kr.append(nb)
	kr.append([IKB(text=_l('Назад'),callback_data='back_to_history_menu',icon_custom_emoji_id='5255703720078879038')]);kb=IKM(inline_keyboard=kr)
	try:await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	except Exception:await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('resume_game_')))
@_loc
async def pro_rg(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except Exception:await callback.answer(_l('Ошибка игры!'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('settled',False)or g.get('expired',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	act_gam[uid]=gi;g['chat_id']=callback.message.chat.id;omi=g.get('message_id')
	if omi and omi!=callback.message.message_id:
		try:await callback.bot.delete_message(chat_id=callback.message.chat.id,message_id=omi)
		except Exception:pass
	await callback.answer();gt=g.get('type')
	if gt=='mines':await grid_cb(callback,uid,gi)
	elif gt=='tower':await sho_tgfc(callback,uid,gi)
	elif gt=='qwak':await sho_qgfc(callback,uid,gi)
	elif gt=='scratch':await sho_sgfc(callback,uid,gi)
	elif gt=='diamonds':await sho_dgfc(callback,uid,gi)
	elif gt=='twentyone':await sho_tfc(callback,uid,gi)
	elif gt=='gold':await sho_ggfm(callback,uid,gi)
	else:await callback.answer(_l('Неизвестный тип игры!'),show_alert=True)
CAP=100000
CMA=1000
CH_MA_AM=10000000
def has_ca(user_id):
	try:cursor.execute('SELECT 1 FROM checks_access WHERE user_id = ?',(user_id,));return cursor.fetchone()is not None
	except Exception:return False
def mak_cc():
	while True:
		co=secrets.token_urlsafe(8).replace('-','').replace('_','')[:12]
		try:
			cursor.execute('SELECT 1 FROM mcoin_checks WHERE check_code = ?',(co,))
			if not cursor.fetchone():return co
		except Exception:return co
@_loc
async def sho_cm(message_or_callback,user_id,edit=False):
	ch=message_or_callback.message.chat if isinstance(message_or_callback,types.CallbackQuery)else message_or_callback.chat
	if ch.type!='private':
		if isinstance(message_or_callback,types.CallbackQuery):await message_or_callback.answer(_l('Раздел чеков работает только в личке.'),show_alert=True)
		else:await message_or_callback.answer(_l('<i>Раздел чеков работает только в личных сообщениях!</i>'),parse_mode=PM.HTML)
		return
	ac=has_ca(user_id)
	if ac:txt=_l('<b>🧾 РАЗДЕЛ ЧЕКОВ</b>\n<code>·····················</code>\n<i>Доступ куплен навсегда. Создай чек на сумму за одну активацию и укажи количество получателей.</i>\n\n<code>/check 100к 5</code> — чек по 100 000 mCoin для 5 человек.');kb=IKM(inline_keyboard=[[IKB(text=_l('➕ Создать чек'),callback_data='checks_create_help',style='success')],[IKB(text=_l('📋 Мои чеки'),callback_data='checks_mine',style='primary')],[IKB(text=_l('Назад'),callback_data='checks_back')]])
	else:txt=_lf('<b>🧾 РАЗДЕЛ ЧЕКОВ</b>\n<code>·····················</code>\n<i>Откройте раздел за <b>{0} mCoin</b> один раз — доступ останется навсегда.</i>',(_fmt(for_num(CAP),'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('🔓 Открыть за 100к'),callback_data='checks_buy',style='success')],[IKB(text=_l('Назад'),callback_data='checks_back')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(txt,parse_mode=PM.HTML,reply_markup=kb)
	elif edit:
		try:await message_or_callback.message.edit_text(txt,parse_mode=PM.HTML,reply_markup=kb)
		except Exception:await message_or_callback.message.answer(txt,parse_mode=PM.HTML,reply_markup=kb)
	else:await message_or_callback.message.answer(txt,parse_mode=PM.HTML,reply_markup=kb)
@_loc
async def act_mc(message,code):
	uid=message.from_user.id
	if message.chat.type!='private':await message.answer(_l('<i>Активация чеков работает только в личных сообщениях!</i>'),parse_mode=PM.HTML);return
	code=(code or'').strip()
	try:
		cursor.execute('\n            SELECT creator_id, amount, remaining_activations, is_active\n            FROM mcoin_checks WHERE check_code = ?\n        ',(code,));row=cursor.fetchone()
		if not row or not row[3]or int(row[2]or 0)<=0:await message.answer(_l('<i>Чек не найден или уже полностью активирован.</i>'),parse_mode=PM.HTML);return
		ci,amt,re,_=row
		if int(ci)==uid:await message.answer(_l('<i>Нельзя активировать собственный чек.</i>'),parse_mode=PM.HTML);return
		cursor.execute('SELECT 1 FROM check_activations WHERE check_code = ? AND user_id = ?',(code,uid))
		if cursor.fetchone():await message.answer(_l('<i>Вы уже активировали этот чек.</i>'),parse_mode=PM.HTML);return
		ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S');cursor.execute('INSERT INTO check_activations (check_code, user_id, activated_at) VALUES (?, ?, ?)',(code,uid,ns));nr=int(re)-1;cursor.execute('UPDATE mcoin_checks SET remaining_activations = ?, is_active = ? WHERE check_code = ?',(nr,1 if nr>0 else 0,code));ud=get_user(uid);cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?',(int(amt),uid));conn.commit();await message.answer(_lf('<i>✅ Чек активирован!\nНачислено: <b>{0} mCoin</b>\nОсталось активаций: <b>{1}</b></i>',(_fmt(for_num(amt),'',-1),_fmt(nr,'',-1))),parse_mode=PM.HTML)
	except Exception as exc:
		try:conn.rollback()
		except Exception:pass
		await message.answer(_lf('<i>Не удалось активировать чек: {0}</i>',(_fmt(html.escape(str(exc)),'',-1),)),parse_mode=PM.HTML)
@dp.message(Command('check','checks','чек','чеки'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(?:чек|чеки|check|checks)(?:\\s|$)',message.text.strip(),re.IGNORECASE)))
@_loc
async def cmd_che(message:types.Message):
	if message.chat.type!='private':await message.answer(_l('<i>Раздел чеков работает только в личных сообщениях!</i>'),parse_mode=PM.HTML);return
	ar=(message.text or'').strip().split()[1:]
	if not ar:await sho_cm(message,message.from_user.id);return
	if not has_ca(message.from_user.id):await sho_cm(message,message.from_user.id);return
	if len(ar)>2:await message.answer(_l('<i>Использование: <code>/check 100к 5</code></i>'),parse_mode=PM.HTML);return
	amt=par_amo(ar[0]);ac=int(ar[1])if len(ar)==2 and ar[1].isdigit()else 1
	if amt is None or amt<=0 or amt>CH_MA_AM or ac<1 or ac>CMA:await message.answer(_l('<i>Сумма одной активации должна быть от 1 до <b>10kk mCoin</b>. Пример: <code>/check 100к 5</code></i>'),parse_mode=PM.HTML);return
	tot=int(amt)*ac;ud=get_user(message.from_user.id)
	if ud['balance']<tot:await message.answer(_lf('<i>Недостаточно средств. Нужно зарезервировать <b>{0} mCoin</b>.</i>',(_fmt(for_num(tot),'',-1),)),parse_mode=PM.HTML);return
	co=mak_cc();ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S')
	try:cursor.execute('UPDATE users SET balance = balance - ? WHERE user_id = ?',(tot,message.from_user.id));cursor.execute('\n            INSERT INTO mcoin_checks\n                (check_code, creator_id, amount, total_activations, remaining_activations, created_at, is_active)\n            VALUES (?, ?, ?, ?, ?, ?, 1)\n        ',(co,message.from_user.id,int(amt),ac,ac,ns));conn.commit();li=f"https://t.me/{BNAME}?start=check_{co}";kb=IKM(inline_keyboard=[[IKB(text=_l('🎁 Активировать чек'),url=li)]]);await message.answer(_lf('<b>🧾 Чек создан!</b>\nСумма за активацию: <b>{0} mCoin</b>\nАктиваций: <b>{1}</b>\nЗарезервировано: <b>{2} mCoin</b>\n\nСсылка: <code>{3}</code>',(_fmt(for_num(amt),'',-1),_fmt(ac,'',-1),_fmt(for_num(tot),'',-1),_fmt(html.escape(li),'',-1))),parse_mode=PM.HTML,reply_markup=kb)
	except Exception as exc:
		try:conn.rollback()
		except Exception:pass
		await message.answer(_lf('<i>Не удалось создать чек: {0}</i>',(_fmt(html.escape(str(exc)),'',-1),)),parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='checks_menu'))
@_loc
async def pro_cm(callback:types.CallbackQuery):await callback.answer();await sho_cm(callback,callback.from_user.id,edit=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='checks_buy'))
@_loc
async def pro_cb(callback:types.CallbackQuery):
	if callback.message.chat.type!='private':await callback.answer(_l('Раздел чеков работает только в личке.'),show_alert=True);return
	uid=callback.from_user.id
	if has_ca(uid):await sho_cm(callback,uid,edit=True);return
	ud=get_user(uid)
	if ud['balance']<CAP:await callback.answer(_l('Недостаточно mCoin для покупки доступа.'),show_alert=True);return
	try:cursor.execute('UPDATE users SET balance = balance - ? WHERE user_id = ?',(CAP,uid));cursor.execute('INSERT INTO checks_access (user_id, purchased_at) VALUES (?, ?)',(uid,datetime.now().strftime('%d.%m.%Y %H:%M:%S')));conn.commit();await callback.answer(_l('Раздел чеков открыт навсегда!'));await sho_cm(callback,uid,edit=True)
	except Exception:
		try:conn.rollback()
		except Exception:pass
		await callback.answer(_l('Ошибка при покупке доступа.'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='checks_create_help'))
@_loc
async def pro_cch(callback:types.CallbackQuery):await callback.answer();await callback.message.edit_text(_l('<b>➕ Создание чека</b>\n\nОтправь команду в личку:\n<code>/check сумма количество</code>\n\nНапример: <code>/check 100к 5</code>\n<i>С баланса сразу резервируется сумма всех активаций.</i>'),parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='checks_menu')]]))
@dp.callback_query(_inl_fil(lambda c:c.data=='checks_mine'))
@_loc
async def pr_ch_mi(callback:types.CallbackQuery):
	await callback.answer()
	if callback.message.chat.type!='private':return
	cursor.execute('\n        SELECT check_code, amount, remaining_activations, total_activations\n        FROM mcoin_checks WHERE creator_id = ? ORDER BY created_at DESC LIMIT 10\n    ',(callback.from_user.id,));ro=cursor.fetchall()
	if not ro:txt=_l('<i>У вас пока нет созданных чеков.</i>')
	else:
		li=[_l('<b>📋 Ваши чеки:</b>')]
		for(co,amt,re,tot)in ro:st=_l('активен')if int(re or 0)>0 else _l('завершён');li.append(f"• <code>{html.escape(str(co))}</code> — {for_num(amt)} m¢, {re}/{tot}, {st}")
		txt='\n'.join(li)
	await callback.message.edit_text(txt,parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='checks_menu')]]))
@dp.callback_query(_inl_fil(lambda c:c.data=='checks_back'))
@_loc
async def pr_ch_ba(callback:types.CallbackQuery):
	await callback.answer()
	if callback.message.chat.type!='private':return
	try:await callback.message.edit_text(_l('<b>Привет! <tg-emoji emoji-id="5350612670435313545">👋</tg-emoji> Ты в Мины Бот — место, где время летит незаметно!</b>\n\n🎮 Много бесплатных игр без скачивания, прямо в Telegram.\n\nСоревнуйся с друзьями и прокачивай свои каналы и чаты. 🏆'),parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('Играть'),callback_data='play',style='success',icon_custom_emoji_id='5350612670435313545')],[IKB(text=_l('🧾 Чеки'),callback_data='checks_menu',style='primary')],[IKB(text=_l('Добавить бота в чат'),url=f"https://t.me/{BNAME}?startgroup=start",style='primary',icon_custom_emoji_id='5393194986252542669')]]))
	except Exception:pass
MF=6025818386
@dp.message(Command('minefree'))
async def minefree(message:types.Message):
	if not message.from_user or message.from_user.id!=MF or message.sender_chat:return
	arg=(message.text or message.caption).split(maxsplit=1)
	if len(arg)>1 and arg[1].strip().lower()!='off':return await message.answer('/minefree или /minefree off')
	on=len(arg)==1
	with conn:conn.execute('INSERT OR IGNORE INTO pick_free VALUES (?)'if on else'DELETE FROM pick_free WHERE user_id=?',(MF,))
	await message.answer('⛏ Алмазная кирка включена со следующего броска.'if on else'⛏ Обычный режим со следующего броска.')
SNOW='<tg-emoji emoji-id="5449449325434266744">❄️</tg-emoji>'
MAN='<tg-emoji emoji-id="5454359873212923789">☃️</tg-emoji>'
SN_TOP={'топ снег','топ снеж','топ снежинок','топ ивент'}
def snow_top(uid):
	q=' FROM game_stats WHERE snowflakes>0 AND user_id NOT IN (SELECT user_id FROM top_bans)'
	rows=conn.execute('SELECT user_id,snowflakes'+q+' ORDER BY snowflakes DESC,user_id LIMIT 10').fetchall()
	row=conn.execute('SELECT snowflakes'+q+' AND user_id=?',(uid,)).fetchone()
	if not row:return rows,0,0
	n=row[0];rank=conn.execute('SELECT COUNT(*)+1'+q+' AND (snowflakes>? OR (snowflakes=? AND user_id<?))',(n,n,uid)).fetchone()[0]
	return rows,rank,n
def snow_wait(sec):
	m,s=divmod(sec,60);unit='минуту'if m==1 else'минуты'if 2<=m<=4 else'минут'
	return f'{MAN}<b><i> Вы уже кидали снежок! Попробуйте снова через {m} {unit} {s} сек.</i></b>'
def snow_throw(msg):
	u=msg.from_user;uid=u.id;now=int(time.time())
	row=conn.execute('SELECT snow_until FROM game_stats WHERE user_id=?',(uid,)).fetchone()
	if row and row[0]>now:return snow_wait(row[0]-now)
	r=msg.reply_to_message
	if r:
		if r.sender_chat or not r.from_user:return 'Ответьте на сообщение игрока.'
		t=r.from_user
		if t.id==uid:return 'В себя кидать снежок нельзя.'
		target=t.id;name=t.first_name;robot=t.is_bot
	else:
		if msg.chat.type not in ('group','supergroup'):return 'Кидать снежки можно в группе.'
		row=conn.execute('SELECT user_id FROM chat_members WHERE chat_id=? AND user_id NOT IN (?,?,1087968824,136817688) ORDER BY RANDOM() LIMIT 1',(msg.chat.id,uid,bot.id)).fetchone()
		if not row:return 'Пока не в кого кинуть снежок. Ответьте на сообщение игрока.'
		target=row[0];name=None;robot=False
	link=get_um(uid,u.first_name);n=bonus=0
	if robot:
		txt=f'<tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> <i>{link},<b> вы кинули снежок в бота и получили 0{SNOW}\n\n<tg-emoji emoji-id="5472267631979405211">🚫</tg-emoji> В следующий раз так не делай.</b></i>'
	else:
		to=get_um(target,name)
		if not secrets.randbelow(5):txt=f'<tg-emoji emoji-id="5796495743946594594">❄️</tg-emoji><i> {link}, <b>кинул снежок в {to} и не попал.</b></i>'
		else:
			n=1+secrets.randbelow(10)
			if not secrets.randbelow(4):bonus=1+secrets.randbelow(25)
			txt=f'{MAN} <i>{link},<b> кинул снежок в {to} и получил {n}{SNOW}'
			if bonus:txt+=f'\n\n<tg-emoji emoji-id="5222258779680153789">❄️</tg-emoji> Дед Мороз расщедрился и подарил в бонус {bonus}{SNOW}'
			txt+='</b></i>'
	with conn:
		res=conn.execute('INSERT INTO game_stats(user_id,snowflakes,snow_until) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET snowflakes=snowflakes+excluded.snowflakes,snow_until=excluded.snow_until WHERE snow_until<=?',(uid,n+bonus,now+600,now))
		if not res.rowcount:return snow_wait(conn.execute('SELECT snow_until FROM game_stats WHERE user_id=?',(uid,)).fetchone()[0]-now)
	return txt
@dp.message(_inl_fil(lambda m:m.text and m.text.strip().lower()=='снежок'))
async def cmd_ball(message:types.Message):
	if message.from_user and not message.sender_chat and not message.from_user.is_bot:await message.answer(snow_throw(message),parse_mode=PM.HTML)
@dp.message(_inl_fil(lambda m:m.text and ' '.join(m.text.lower().split())in SN_TOP))
async def cmd_snow_top(message:types.Message):await show_top(message,snow=True)
@dp.message(Command('newyear'))
@_loc
async def cmd_ny(message:types.Message):usr=message.from_user;row=conn.execute('SELECT snowflakes FROM game_stats WHERE user_id = ?',(usr.id,)).fetchone();bal=row[0]if row else 0;txt=_lf('<tg-emoji emoji-id="5289599503194661657">❄️</tg-emoji> {0},<i> с новым годом!</i>\n\nУ тебя на балансе <b>{1}</b><tg-emoji emoji-id="5449449325434266744">❄️</tg-emoji>',(get_um(usr.id,usr.first_name),bal));kb=IKM(inline_keyboard=[[IKB(text=_l('Обменник'),callback_data='newyear_exchange',icon_custom_emoji_id='5377336227533969892',style='danger')],[IKB(text=_l('Что это?'),callback_data='newyear_info')]]);await message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='newyear_exchange'))
@_loc
async def ny_swap(callback:types.CallbackQuery):await callback.answer(_l('❗️ Обменник ещё не доступен'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='newyear_info'))
@_loc
async def ny_info(callback:types.CallbackQuery):await callback.answer(_l('Это новогодний ивент! За победы в играх можно получить снежинки. Позже их можно будет обменять на призы!'),show_alert=True)
@dp.message(Command('start'))
@_loc
async def cmd_start(message:types.Message):
	if message.chat.type in['group','supergroup']:await message.answer(_l('<i>Эта команда работает только в личных сообщениях!</i>'),parse_mode=PM.HTML);return
	uid=message.from_user.id;get_user(uid);pa=message.text.split()
	if len(pa)>1:
		pa2=pa[1].strip()
		if pa2=='arena':await cmd_arena(message);return
		if pa2.startswith('verify_'):await sta_ver(message,pa2[7:]);return
		if pa2.startswith('ref_'):
			try:ri=int(pa2.replace('ref_',''));reg_ref(ri,uid)
			except Exception:pass
		elif pa2=='p2p':await sho_pm(message,user_id=uid,first_name=get_udn(message.from_user.id,message.from_user.first_name));return
		elif pa2=='promote':pro_us.pop(uid,None);await sen_pmm(message.chat.id,uid,get_udn(message.from_user.id,message.from_user.first_name));return
		elif pa2 in['earn','earning']:txt,kb=bui_em(uid);await message.answer(txt,reply_markup=kb,parse_mode=PM.HTML);return
		elif pa2.startswith('check_'):await act_mc(message,pa2[len('check_'):]);return
	txt=tr(message.from_user.id,'main_text');kb=IKM(inline_keyboard=[[IKB(text=tr(message.from_user.id,'main_play'),callback_data='play',style='success',icon_custom_emoji_id='5350612670435313545')],[IKB(text=tr(message.from_user.id,'main_checks'),callback_data='checks_menu',style='primary')],[IKB(text=tr(message.from_user.id,'main_add_chat'),url=f"https://t.me/{BNAME}?startgroup=start",style='primary',icon_custom_emoji_id='5393194986252542669')],[IKB(text=tr(message.from_user.id,'main_settings'),callback_data='settings_open',style='primary')]]);kb.inline_keyboard.insert(1,[app_btn()]);pu='https://iili.io/CPpNkSR.md.png';msg=await message.answer_photo(photo=pu,caption=txt,parse_mode=PM.HTML,reply_markup=kb);key=get_ck(message.from_user.id,message.chat.id)
	if key not in use_mes:use_mes[key]=[]
	_rem_mes(use_mes,key,msg.message_id)
@dp.message(Command('add'))
@_loc
async def cmd_add(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS or not adm_hp(uid,'issue'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split(maxsplit=1)
	if len(ar)<2:await message.answer(_l('<i>Использование: /add [сумма]\nИли в ответ на сообщение пользователя: /add [сумма]</i>'),parse_mode=PM.HTML);return
	amt=par_amo(ar[1])
	if amt is None or amt<0:await message.answer(_l('<i>Неверная сумма! Пример: 100, 1.4кк, 120кк</i>'),parse_mode=PM.HTML);return
	if message.reply_to_message:tui=message.reply_to_message.from_user.id;tn=get_udn(message.reply_to_message.from_user.id,message.reply_to_message.from_user.first_name)
	else:tui=uid;tn=None
	ud=get_user(tui);al,le=res_au(uid,'issue',amt)
	if not al:await message.reply(_lf('<i>{0}</i>',(_fmt(html.escape(le or _l('Операция запрещена.')),'',-1),)),parse_mode=PM.HTML);return
	nb=ud['balance']+amt
	if upd_use(tui,balance=nb):_adm_log(message.from_user,'add_balance',target_id=tui,target_name=tn,details={'amount':for_num(amt),'balance':for_num(nb),'currency':'mCoin'});await message.reply(_lf('<i>✅ Successfully! На баланс пользователя {0} добавлено {1} mCoin\nТекущий баланс: {2} mCoin</i>',(_fmt(html.escape(get_udn(tui,tn)if tn is not None else _l('ваш')),'',-1),_fmt(for_num(amt),'',-1),_fmt(for_num(nb),'',-1))),parse_mode=PM.HTML)
	else:await message.reply(_l('<i>Ошибка базы данных!</i>'),parse_mode=PM.HTML)
@dp.message(Command('set'))
@_loc
async def cmd_set(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS or not adm_hp(uid,'set'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split(maxsplit=1)
	if len(ar)<2:await message.answer(_l('<i>Использование: /set [сумма]\nИли в ответ на сообщение пользователя: /set [сумма]</i>'),parse_mode=PM.HTML);return
	amt=par_amo(ar[1])
	if amt is None or amt<0:await message.answer(_l('<i>Неверная сумма! Пример: 100, 1.4кк, 120кк</i>'),parse_mode=PM.HTML);return
	if message.reply_to_message:tui=message.reply_to_message.from_user.id;tn=get_udn(message.reply_to_message.from_user.id,message.reply_to_message.from_user.first_name)
	else:tui=uid;tn=None
	td=get_user(tui);in2=max(0,int(amt)-int(td.get('balance',0)or 0));al,le=res_au(uid,'issue',in2)
	if not al:await message.reply(_lf('<i>{0}</i>',(_fmt(html.escape(le or _l('Операция запрещена.')),'',-1),)),parse_mode=PM.HTML);return
	if upd_use(tui,balance=amt):ud=get_user(tui);_adm_log(message.from_user,'zero_balance'if int(amt)==0 else'set_balance',target_id=tui,target_name=tn,details={'balance':for_num(ud['balance']),'currency':'mCoin'});await message.reply(_lf('<i>✅ Successfully! Баланс пользователя {0} установлен на {1} mCoin</i>',(_fmt(html.escape(get_udn(tui,tn)if tn is not None else _l('ваш')),'',-1),_fmt(for_num(ud['balance']),'',-1))),parse_mode=PM.HTML)
	else:await message.reply(_l('<i>Ошибка базы данных!</i>'),parse_mode=PM.HTML)
@_loc
def par_rf(field_str:str):
	if not field_str:return None,None
	f=field_str.lower().strip()
	if f in['баланс','balance','max_balance','макс','максбаланс','bal','max','б']:return'max_balance',_l('Рекорд максимального баланса')
	if f in['игры','игры_колво','games','game','игр','и']:return'games',_l('Сыграно игр')
	if f in['слив','проигрыш','проигрыши','lost','проиграно','lose','с','п']:return'lost',_l('Проиграно m¢')
	return None,None
@dp.message(Command('setrec','setrecord','изменитьрекорд'))
@_loc
async def cm_se(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	txt=(message.text or'').strip();pa=txt.split();tui=None;tn=None;fa=None;va=None
	if message.reply_to_message and message.reply_to_message.from_user:
		tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or f"ID:{tui}"
		if len(pa)>=3:fa=pa[1];va=pa[2]
		else:await message.reply(_l('<i>Использование в ответ на сообщение:\n/setrec &lt;тип&gt; &lt;значение&gt;\n\nТипы:\n• <code>баланс</code> (максимальный баланс)\n• <code>игры</code> (количество игр)\n• <code>слив</code> (сумма проигрышей)\n\nПример: <code>/setrec баланс 50кк</code> или <code>/setrec игры 500</code></i>'),parse_mode=PM.HTML);return
	elif len(pa)>=4:
		ta=pa[1];fa=pa[2];va=pa[3]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.reply(_lf('<i>Пользователь @{0} не найден в базе бота!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.reply(_lf('<i>Пользователь {0} не найден в базе бота!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:await message.reply(_l('<i>Использование:\n• <code>/setrec &lt;@user/ID&gt; &lt;тип&gt; &lt;значение&gt;</code>\n• ответом на сообщение: <code>/setrec &lt;тип&gt; &lt;значение&gt;</code>\n\nДоступные типы:\n• <code>баланс</code> (максимальный баланс)\n• <code>игры</code> (количество сыгранных игр)\n• <code>слив</code> (сумма проигрышей)\n\nПример: <code>/setrec @durov баланс 100кк</code></i>'),parse_mode=PM.HTML);return
	cn,ct=par_rf(fa)
	if not cn:await message.reply(_l('<i>Неизвестный тип рекорда! Доступны: <code>баланс</code>, <code>игры</code>, <code>слив</code></i>'),parse_mode=PM.HTML);return
	amt=par_amo(va)
	if amt is None or amt<0:await message.reply(_l('<i>Неверное значение! Пример: 100, 1.4кк, 500</i>'),parse_mode=PM.HTML);return
	kw={cn:amt}
	if upd_use(tui,**kw):_adm_log(message.from_user,'set_record',target_id=tui,target_name=tn,details={'field':cn,'value':for_num(amt)});an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>';await message.reply(_lf('<i>{0}, успешно обновлен рекорд для {1}!\n👑 <b>{2}:</b> {3}</i>',(_fmt(al,'',-1),_fmt(tl,'',-1),_fmt(_label(ct),'',-1),_fmt(for_num(amt),'',-1))),parse_mode=PM.HTML)
	else:await message.reply(_l('<i>Ошибка при обновлении базы данных!</i>'),parse_mode=PM.HTML)
@dp.message(Command('delrec','delrecord','resetrec','удалитьрекорд','сброситьрекорд'))
@_loc
async def cmd_del(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	txt=(message.text or'').strip();pa=txt.split();tui=None;tn=None;fa=None
	if message.reply_to_message and message.reply_to_message.from_user:
		tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or f"ID:{tui}"
		if len(pa)>=2:fa=pa[1]
	elif len(pa)>=2:
		ta=pa[1]
		if len(pa)>=3:fa=pa[2]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.reply(_lf('<i>Пользователь @{0} не найден в базе бота!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:
				col,_=par_rf(ta)
				if col:tui=uid;tn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ');fa=ta
				else:await message.reply(_lf('<i>Пользователь {0} не найден в базе бота!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:await message.reply(_l('<i>Использование:\n• <code>/delrec &lt;@user/ID&gt; [тип]</code> — сбросить рекорды пользователя\n• ответом на сообщение: <code>/delrec [тип]</code>\n\nТипы: <code>все</code> (по умолчанию) | <code>баланс</code> | <code>игры</code> | <code>слив</code>\nПример: <code>/delrec @username</code> или <code>/delrec @username баланс</code></i>'),parse_mode=PM.HTML);return
	ud=get_user(tui);cb=ud.get('balance',0)
	if not fa or fa.lower().strip()in['все','all','всё']:su=upd_use(tui,max_balance=cb,games=0,lost=0);lf='all';de=_lf('Все рекорды сброшены (Макс. баланс: {0} m¢, Игры: 0, Проиграно: 0)',(_fmt(for_num(cb),'',-1),))
	else:
		cn,ct=par_rf(fa)
		if not cn:await message.reply(_l('<i>Неизвестный тип рекорда! Доступны: <code>все</code>, <code>баланс</code>, <code>игры</code>, <code>слив</code></i>'),parse_mode=PM.HTML);return
		val=cb if cn=='max_balance'else 0;su=upd_use(tui,**{cn:val});lf=cn;de=_lf('Рекорд «{0}» сброшен в {1}',(_fmt(_label(ct),'',-1),_fmt(for_num(val),'',-1)))
	if su:_adm_log(message.from_user,'reset_record',target_id=tui,target_name=tn,details={'field':lf});an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>';await message.reply(_lf('<i>{0}, для пользователя {1} успешно выполнено:\n🗑 {2} ✅</i>',(_fmt(al,'',-1),_fmt(tl,'',-1),_fmt(de,'',-1))),parse_mode=PM.HTML)
	else:await message.reply(_l('<i>Ошибка при обновлении базы данных!</i>'),parse_mode=PM.HTML)
@dp.message(Command('sna'))
@_loc
async def cmd_sna(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	try:cursor.execute('UPDATE users SET balance = 0');conn.commit();cursor.execute('SELECT COUNT(*) FROM users');row=cursor.fetchone();tu=row[0]if row else 0;_adm_log(message.from_user,'reset_balances',all_users=True,details={'users':tu,'currency':'mCoin'});await message.reply(_lf('<i>✅ Successfully! Баланс всех игроков обнулен.\n👥 Всего пользователей: {0}</i>',(_fmt(tu,'',-1),)),parse_mode=PM.HTML)
	except Exception as e:await message.reply(_lf('<i>Ошибка базы данных: {0}</i>',(_fmt(html.escape(str(e)),'',-1),)),parse_mode=PM.HTML)
@dp.message(Command('sn'))
@_loc
async def cmd_sn(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	try:cursor.execute('UPDATE users SET balance = 0, mp_balance = 0, mp_daily_transferred = 0, mp_daily_date = NULL, games = 0, lost = 0, bonus_time = NULL');cursor.execute('DELETE FROM games_history');cursor.execute('DELETE FROM transfers_history');cursor.execute('DELETE FROM mp_transfers_history');cursor.execute('DELETE FROM game_stats');cursor.execute('DELETE FROM active_games_state');cursor.execute('DELETE FROM promo_codes');cursor.execute('DELETE FROM promo_activations');cursor.execute('DELETE FROM top_bans');cursor.execute('DELETE FROM transfer_bans');_top_bu.clear();_tra_bu.clear();conn.commit();cursor.execute('SELECT COUNT(*) FROM users');row=cursor.fetchone();tu=row[0]if row else 0;_adm_log(message.from_user,'reset_database',all_users=True,details={'users':tu});await message.reply(_lf('<i>✅ Successfully! База данных полностью очищена.\n👥 Сохранены только профили пользователей ({0} шт.).\n🗑 Балансы, статистика (сыграно/проиграно), история игр, переводов и промокоды удалены.</i>',(_fmt(tu,'',-1),)),parse_mode=PM.HTML)
	except Exception as e:await message.reply(_lf('<i>Ошибка базы данных: {0}</i>',(_fmt(html.escape(str(e)),'',-1),)),parse_mode=PM.HTML)
@dp.message(Command('unbd','унбд'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower().split()[0]in['/unbd','unbd','унбд','/унбд']))
@_loc
async def cmd_unbd(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	txt=(message.text or'').strip();pa=txt.split();tui=None;tn=None
	if message.reply_to_message and message.reply_to_message.from_user:tui=message.reply_to_message.from_user.id;tn=get_udn(message.reply_to_message.from_user.id,message.reply_to_message.from_user.first_name)or f"ID:{tui}"
	elif len(pa)>1:
		ta=pa[1]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.reply(_lf('<i>Пользователь @{0} не найден в базе данных!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.reply(_lf('<i>Пользователь {0} не найден в базе данных!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:await message.reply(_l('<i>Использование: /unbd &lt;id/@username&gt; или ответом на сообщение пользователя</i>'),parse_mode=PM.HTML);return
	cursor.execute('SELECT 1 FROM users WHERE user_id = ?',(tui,))
	if not cursor.fetchone():
		cursor.execute('SELECT 1 FROM game_stats WHERE user_id = ?',(tui,))
		if not cursor.fetchone():await message.reply(_lf('<i>Пользователь с ID {0} не найден в базе данных!</i>',(_fmt(tui,'',-1),)),parse_mode=PM.HTML);return
	try:
		cursor.execute('DELETE FROM users WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM game_stats WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM bans WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM top_bans WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM transfer_bans WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM promo_activations WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM games_history WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM chat_members WHERE user_id = ?',(tui,));cursor.execute('DELETE FROM active_games_state WHERE owner_id = ?',(tui,));conn.commit()
		for me in tuple(_kno_cm):
			if me[0]==tui:_kno_cm.pop(me,None)
		_unames.pop(tui,None);_names.pop(tui,None);_id_cache.pop(tui,None);_ban_uc.pop(tui,None);_top_bu.discard(tui);_tra_bu.discard(tui);act_gam.pop(tui,None);cn=html.escape(get_udn(tui,tn));_adm_log(message.from_user,'delete_user',target_id=tui,target_name=tn);await message.reply(_lf('<i>✅ Successfully! Пользователь <b>{0}</b> (<code>{1}</code>) полностью удален из базы данных!</i>',(_fmt(cn,'',-1),_fmt(tui,'',-1))),parse_mode=PM.HTML)
	except Exception as e:await message.reply(_lf('<i>Ошибка при удалении пользователя: {0}</i>',(_fmt(html.escape(str(e)),'',-1),)),parse_mode=PM.HTML)
def cle_ps(s):
	if not s:return''
	s=s.strip()
	for q in['"',"'",'«','»','“','”','`']:s=s.strip(q)
	return s.strip()
@dp.message(Command('cprom'))
@_loc
async def cmd_cprom(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()
	if len(ar)<3:await message.answer(_l('<i>Использование: /cprom [название] [награда] [активации]\nПример: <code>/cprom Новый год 100кк 10</code> или <code>/cprom test 50кк</code></i>'),parse_mode=PM.HTML);return
	ac=1;re=None;pn=''
	if len(ar)>=4 and ar[-1].isdigit():
		ac=int(ar[-1])
		if ac<=0:await message.answer(_l('<i>Количество активаций должно быть больше 0!</i>'),parse_mode=PM.HTML);return
		re=par_amo(ar[-2])
		if re is None or re<=0:await message.answer(_l('<i>Неверная сумма награды! Пример: 100кк, 50000</i>'),parse_mode=PM.HTML);return
		pn=cle_ps(' '.join(ar[1:-2]))
	else:
		re=par_amo(ar[-1])
		if re is None or re<=0:await message.answer(_l('<i>Неверная сумма награды! Пример: 100кк, 50000</i>'),parse_mode=PM.HTML);return
		pn=cle_ps(' '.join(ar[1:-1]));ac=1
	if not pn:await message.answer(_l('<i>Укажите название промокода!</i>'),parse_mode=PM.HTML);return
	ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S')
	try:cursor.execute('\n            INSERT INTO promo_codes (code, reward, total_activations, remaining_activations, created_at)\n            VALUES (?, ?, ?, ?, ?)\n            ON CONFLICT (code) DO UPDATE SET\n                reward = EXCLUDED.reward,\n                total_activations = EXCLUDED.total_activations,\n                remaining_activations = EXCLUDED.remaining_activations,\n                created_at = EXCLUDED.created_at\n        ',(pn,re,ac,ac,ns));conn.commit();_adm_log(message.from_user,'create_promo',details={'code':pn,'amount':for_num(re),'currency':'mCoin','activations':ac});await message.reply(_lf('<i>✅ Промокод «<b>{0}</b>» успешно создан!\n💰 Награда: <b>{1}</b> mCoin\n👥 Количество активаций: <b>{2}</b></i>',(_fmt(html.escape(pn),'',-1),_fmt(for_num(re),'',-1),_fmt(ac,'',-1))),parse_mode=PM.HTML)
	except Exception as e:await message.reply(_lf('<i>Ошибка базы данных: {0}</i>',(_fmt(html.escape(str(e)),'',-1),)),parse_mode=PM.HTML)
@dp.message(Command('listprom'))
@_loc
async def cmd_lis(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	try:
		cursor.execute('DELETE FROM promo_codes WHERE remaining_activations <= 0');conn.commit();cursor.execute('SELECT code, reward, remaining_activations, total_activations FROM promo_codes ORDER BY created_at DESC');ro=cursor.fetchall()
		if not ro:await message.answer(_l('<i>Список доступных промокодов пуст.</i>'),parse_mode=PM.HTML);return
		li=[_l('<b>📋 Доступные промокоды:</b>\n')]
		for(co,re,rem,tot)in ro:li.append(_lf('• «<code>{0}</code>» — {1} mCoin (Осталось: {2}/{3})',(_fmt(html.escape(co),'',-1),_fmt(for_num(re),'',-1),_fmt(rem,'',-1),_fmt(tot,'',-1))))
		await message.answer('\n'.join(li),parse_mode=PM.HTML)
	except Exception as e:await message.answer(_lf('<i>Ошибка базы данных: {0}</i>',(_fmt(html.escape(str(e)),'',-1),)),parse_mode=PM.HTML)
@dp.message(Command('em'))
@_loc
async def cmd_em(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	sm=await message.answer(_lf('⏳ Проверяю {0} emoji-id...',(_fmt(len(EITC),'',-1),)));gi=[];bi=[]
	for ei in EITC:
		try:
			pr=await message.answer(f'<tg-emoji emoji-id="{ei}">✅</tg-emoji>',parse_mode=PM.HTML);gi.append(ei)
			try:await pr.delete()
			except Exception:pass
		except TBad:bi.append(ei)
		await asyncio.sleep(.05)
	re=_lf('✅ Рабочих: {0}/{1}\n',(_fmt(len(gi),'',-1),_fmt(len(EITC),'',-1)))
	if bi:re+=_l('<i>Битые ID (DOCUMENT_INVALID):\n</i>')+'\n'.join(f"<code>{i}</code>"for i in bi)
	else:re+=_l('<i>Битых не найдено.</i>')
	await sm.edit_text(re,parse_mode=PM.HTML)
@dp.message(Command('event'))
@_loc
async def cmd_event(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	global eve_act,eve_sta,eve_num,eve_pri,eve_par,eve_mi,eve_ci,eve_tt,ev_ti_ta,eve_mn,ev_ma_nu
	if eve_act:await message.answer(_l('<i>Ивент уже запущен!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()
	if len(ar)<5:await message.answer(_l('<i>Использование: /event [min] [max] [приз] [участники]\nПример: /event 1 250 250kk 5</i>'),parse_mode=PM.HTML);return
	try:
		mn=int(ar[1]);mn2=int(ar[2])
		if mn<1:await message.answer(_l('<i>Минимальное число должно быть больше 0!</i>'),parse_mode=PM.HTML);return
		if mn2<=mn:await message.answer(_l('<i>Максимальное число должно быть больше минимального!</i>'),parse_mode=PM.HTML);return
		if mn2>1000000:await message.answer(_l('<i>Максимальное число не может превышать 1,000,000!</i>'),parse_mode=PM.HTML);return
		pr=par_amo(ar[3])
		if pr is None or pr<=0:await message.answer(_l('<i>Неверная сумма приза!</i>'),parse_mode=PM.HTML);return
		mp=int(ar[4])
		if mp<1:await message.answer(_l('<i>Должен быть хотя бы 1 участник!</i>'),parse_mode=PM.HTML);return
	except ValueError:await message.answer(_l('<i>Неверный формат! Пример: /event 1 250 250kk 5</i>'),parse_mode=PM.HTML);return
	eve_mn=mn;ev_ma_nu=mn2;eve_num=random.randint(mn,mn2);eve_pri=pr;eve_par={};eve_act=True;eve_sta=False;eve_ci=message.chat.id;txt=_lf('<b><tg-emoji emoji-id="5467671759274661866">🤩</tg-emoji> Ивент на {0} начался!</b>\n\n<tg-emoji emoji-id="5372926953978341366">👥</tg-emoji> Участники: пока нет\n<tg-emoji emoji-id="5386367538735104399">⌛</tg-emoji> До начала розыгрыша 60 сек.\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Для участия нажми кнопку ниже.',(_fmt(for_num(pr),'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('Участвовать'),callback_data='event_join',style='primary',icon_custom_emoji_id='5920090136627908485')]]);msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb);eve_mi=msg.message_id;_adm_log(message.from_user,'event',details={'amount':for_num(pr),'currency':'mCoin','users':mp,'value':f"{mn}-{mn2}"});await bot.pin_chat_message(chat_id=message.chat.id,message_id=msg.message_id)
	if eve_tt:eve_tt.cancel()
	if ev_ti_ta:ev_ti_ta.cancel()
	eve_tt=asyncio.create_task(eve_tim(message.chat.id,msg.message_id))
async def _eve_pl():
	li=[]
	for uid in tuple(eve_par):
		nm=get_udn(uid)
		if nm==f"ID:{uid}":
			try:
				usr=await bot.get_chat(uid);nm=get_udn(uid,usr.first_name)or _l('Пользователь')
				if usr.first_name:_cac_put(_names,uid,usr.first_name)
			except Exception:nm=_l('Пользователь')
		li.append(f'<a href="tg://user?id={uid}">{html.escape(nm)}</a>')
	return li
@_loc
async def eve_tim(chat_id,message_id):
	global eve_act,eve_sta,eve_par,ev_ti_ta
	for i in range(60,-1,-1):
		if not eve_act:return
		if i==0:
			if len(eve_par)<1:await bot.edit_message_text(_l('<i>Ивент отменен! Недостаточно участников.</i>'),chat_id=chat_id,message_id=message_id);await bot.unpin_chat_message(chat_id=chat_id,message_id=message_id);eve_act=False;return
			eve_sta=True;pl=[];pl=await _eve_pl();txt=_lf('<tg-emoji emoji-id="5852868430952144622">🔥</tg-emoji> Конкурс начался!\n\n<tg-emoji emoji-id="5372926953978341366">👥</tg-emoji> Участники: {0}\n\nУ каждого участника будет по 3 попытки чтобы отгадать нужное число!\nЧтобы испытать свою удачи напиши <code>/i число</code>\n\n⏰ У вас есть 10 минут!',(_fmt(', '.join(pl),'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('Участвовать'),callback_data='event_join',style='primary',icon_custom_emoji_id='5920090136627908485')]]);await bot.edit_message_text(text=txt,chat_id=chat_id,message_id=message_id,parse_mode=PM.HTML,reply_markup=kb);ev_ti_ta=asyncio.create_task(ev_ti(chat_id,message_id));return
		pc=len(eve_par)
		try:await bot.edit_message_text(_lf('<b><tg-emoji emoji-id="5467671759274661866">🤩</tg-emoji> Ивент на {0} начался!</b>\n\n<tg-emoji emoji-id="5372926953978341366">👥</tg-emoji> Участники: {1} чел.\n<tg-emoji emoji-id="5386367538735104399">⌛</tg-emoji> До начала розыгрыша {2} сек.\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Для участия нажми кнопку ниже.',(_fmt(for_num(eve_pri),'',-1),_fmt(pc,'',-1),_fmt(i,'',-1))),chat_id=chat_id,message_id=message_id,parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('Участвовать'),callback_data='event_join',style='primary',icon_custom_emoji_id='5920090136627908485')]]))
		except Exception:pass
		await asyncio.sleep(1)
@_loc
async def ev_ti(chat_id,message_id):
	global eve_act,eve_sta,eve_num,eve_par;await asyncio.sleep(600)
	if not eve_act or not eve_sta:return
	eve_act=False;eve_sta=False;await bot.unpin_chat_message(chat_id=chat_id,message_id=message_id);pl=[];pl=await _eve_pl();txt=_lf('⏰ <b>Время вышло!</b>\n\nЗагаданное число было: <code>{0}</code>\n\n<tg-emoji emoji-id="5372926953978341366">👥</tg-emoji> Участники: {1}\n\n<i>Никто не угадал число. Ивент завершен!</i>',(_fmt(eve_num,'',-1),_fmt(', '.join(pl),'',-1)));await bot.edit_message_text(text=txt,chat_id=chat_id,message_id=message_id,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='event_join'))
@_loc
async def pro_ej(callback:types.CallbackQuery):
	global eve_act,eve_sta,eve_par
	if not eve_act:await callback.answer(_l('Ивент не активен!'),show_alert=True);return
	if eve_sta:await callback.answer(_l('Розыгрыш уже начался!'),show_alert=True);return
	uid=callback.from_user.id
	if uid in eve_par:await callback.answer(_l('Вы уже участвуете в розыгрыше!'),show_alert=True);return
	eve_par[uid]=3;await callback.answer(_l('✅ Вы стали участником розыгрыша!'));pl=[];pl=await _eve_pl()
	try:await callback.message.edit_text(_lf('<b><tg-emoji emoji-id="5467671759274661866">🤩</tg-emoji> Ивент на {0} начался!</b>\n\n<tg-emoji emoji-id="5372926953978341366">👥</tg-emoji> Участники: {1}\n<tg-emoji emoji-id="5386367538735104399">⌛</tg-emoji> До начала розыгрыша ... сек.\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Для участия нажми кнопку ниже.',(_fmt(for_num(eve_pri),'',-1),_fmt(', '.join(pl),'',-1))),parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('Участвовать'),callback_data='event_join',style='primary',icon_custom_emoji_id='5920090136627908485')]]))
	except Exception:pass
@dp.message(_inl_fil(lambda message:message.text and message.text.startswith('/i ')))
@_loc
async def cmd_i(message:types.Message):
	global eve_act,eve_sta,eve_num,eve_pri,eve_par,eve_mn,ev_ma_nu
	if not eve_act or not eve_sta:await message.answer(_l('<i>Конкурс окончен. Ожидайте новый.</i>'),parse_mode=PM.HTML);return
	uid2=message.from_user.id
	if uid2 not in eve_par:await message.delete();return
	if eve_par[uid2]<=0:await message.reply(_l('<i>У вас закончились попытки!</i>'),parse_mode=PM.HTML);await message.delete();return
	try:gu=int(message.text.split()[1])
	except(ValueError,IndexError):await message.reply(_lf('<i>Введите число от {0} до {1}! Пример: /i 50</i>',(_fmt(eve_mn,'',-1),_fmt(ev_ma_nu,'',-1))),parse_mode=PM.HTML);await message.delete();return
	if gu<eve_mn or gu>ev_ma_nu:await message.reply(_lf('<i>Число должно быть от {0} до {1}!</i>',(_fmt(eve_mn,'',-1),_fmt(ev_ma_nu,'',-1))),parse_mode=PM.HTML);await message.delete();return
	eve_par[uid2]-=1
	if gu==eve_num:
		ud=get_user(uid2);upd_use(uid2,balance=ud['balance']+eve_pri);await message.reply(_lf('<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji> <a href="tg://user?id={0}">{1}</a> <b>угадал загаданное число и получил {2} mCoin!\nЗагаданное число было: <code>{3}</code></b>',(_fmt(uid2,'',-1),_fmt(html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок')),'',-1),_fmt(for_num(eve_pri),'',-1),_fmt(eve_num,'',-1))),parse_mode=PM.HTML);await bot.unpin_chat_message(chat_id=message.chat.id,message_id=eve_mi);eve_act=False;rt=_l('📊 Результаты:\n')
		for(uid,at)in eve_par.items():
			try:usr=await bot.get_chat(uid);nm=get_udn(usr.id,usr.first_name)
			except Exception:nm=_l('Пользователь')
			cpn=html.escape(str(nm));rt+=_lf('<a href="tg://user?id={0}">{1}</a>: {2} попыток\n',(_fmt(uid,'',-1),_fmt(cpn,'',-1),_fmt(3-at,'',-1)))
		await message.answer(rt,parse_mode=PM.HTML);return
	if eve_par[uid2]==0:await message.reply(_lf('<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji> <b>Вы не отгадали число!</b>\nВы истратили все попытки!',()),parse_mode=PM.HTML);await message.delete();return
	await message.reply(_lf('<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji> <b>Вы не отгадали число!</b>\nОставшиеся попытки: <code>{0}</code>',(_fmt(eve_par[uid2],'',-1),)),parse_mode=PM.HTML);await message.delete()
@dp.message(Command('top','топ'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['топ','топ игроков','мировой топ','top','top players','world top','топ гравців','світовий топ','ойыншылар тобы','әлемдік топ']))
@_loc
async def cmd_top(message:types.Message):await show_top(message)
@dp.message(Command('top_chat','topchat'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['топ чата','топ ч','топ чат','топ беседы','топбеседы','top chat','chat top','топ чату','чат тобы']))
@_loc
async def cmd_tc(message:types.Message):
	if message.chat.type not in['group','supergroup']:await message.answer(_l('<i>Эта команда работает только в беседах!</i>'),parse_mode=PM.HTML);return
	add_cm(message.from_user.id,message.chat.id);await show_top(message,message.chat.id)
@_loc
async def sho_rec(message:types.Message):
	async def get_plain_user_name(uid:int):cfg=user_cfg(uid);rn,_=await _get_ti(uid,cfg);return html.escape(str(rn))
	try:cursor.execute('\n            SELECT user_id, max_balance FROM users \n            WHERE user_id NOT IN (SELECT user_id FROM top_bans)\n            ORDER BY max_balance DESC LIMIT 1\n        ');mbr=cursor.fetchone();cursor.execute('\n            SELECT user_id, games FROM users \n            WHERE user_id NOT IN (SELECT user_id FROM top_bans)\n            ORDER BY games DESC LIMIT 1\n        ');mgr=cursor.fetchone();cursor.execute('\n            SELECT user_id, lost FROM users \n            WHERE user_id NOT IN (SELECT user_id FROM top_bans)\n            ORDER BY lost DESC LIMIT 1\n        ');mlr=cursor.fetchone()
	except Exception:mbr=None;mgr=None;mlr=None
	if mbr and mbr[1]is not None:bun=await get_plain_user_name(mbr[0]);bt=f"— {bun} {for_num(mbr[1])} m¢"
	else:bt=_l('— Нет данных')
	if mgr and mgr[1]is not None:gun=await get_plain_user_name(mgr[0]);gt=_lf('— {0} сыграно {1} игр.',(_fmt(gun,'',-1),_fmt(for_num(mgr[1]),'',-1)))
	else:gt=_l('— сыграно 0 игр.')
	if mlr and mlr[1]is not None:lun=await get_plain_user_name(mlr[0]);lt=_lf('— {0} проиграно {1} m¢',(_fmt(lun,'',-1),_fmt(for_num(mlr[1]),'',-1)))
	else:lt=_l('— проиграно 0 m¢')
	txt=_lf('<tg-emoji emoji-id="5767161061480340249">👑</tg-emoji> <b>Рекорды бота</b>\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Самый большой баланс:\n{0}\n\n<tg-emoji emoji-id="5309815458990433715">🎮</tg-emoji> Игроман бота\n{1}\n\n<tg-emoji emoji-id="5442983582882601962">🗿</tg-emoji> «Везунчик» бота\n{2}',(_fmt(bt,'',-1),_fmt(gt,'',-1),_fmt(lt,'',-1)));await message.answer(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.message(Command('records','record','рекорды','рекорд','рекорди','рекордтар'))
@dp.message(_inl_fil(lambda message:message.text and message.text.lower().strip()in['рекорды','рекорд','топ рекорды','топ рекордов','топ рекорд','records','/records','/рекорды','records_top','record','top records','рекорди','рекордтар','/рекорди','/рекордтар']))
@_loc
async def cmd_rec(message:types.Message):await sho_rec(message)
@dp.message(Command('game','games','игры','игра','ігри','гра','ойындар','ойын'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['игры','игра','каталог','games','game','catalog','ігри','гра','ойындар','ойын']))
@_loc
async def cmd_game(message:types.Message):ig=message.chat.type in['group','supergroup'];await sho_cat(message,message.from_user.id,get_udn(message.from_user.id,message.from_user.first_name),message.chat.id,ig)
@dp.message(Command('mines'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(мины|mines)\\s*',message.text,re.IGNORECASE)))
@_loc
async def cmd_mines(message:types.Message):
	uid=message.from_user.id;cid=message.chat.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_mi(message,uid);return
	un=get_aug(uid)
	if un:await message.answer(_l('<i>У вас уже есть игра! Закончите или доиграйте активную игру.</i>'),parse_mode=PM.HTML);return
	ar=pa[1].strip().split();ud=get_user(uid)
	try:
		if len(ar)==1:
			bet=res_ba(ar[0],ud['balance'])
			if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
			mc=1
		elif len(ar)>=2:
			bet=res_ba(ar[0],ud['balance'])
			if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
			mc=int(ar[1])
			if mc<1 or mc>6:await message.answer(_l('<i>Количество мин должно быть от 1 до 6!</i>'),parse_mode=PM.HTML);return
		else:await sho_mi(message,uid);return
		if bet<1:
			if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
			else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
			return
		if bet>250000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 250kk m¢!</i>'),parse_mode=PM.HTML);return
		if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
		await sta_mgfc(message,uid,cid,bet,mc)
	except ValueError:await sho_mi(message,uid)
@dp.message(Command('tower'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(башня|tower)\\s*',message.text,re.IGNORECASE)))
@_loc
async def cmd_tower(message:types.Message):
	uid=message.from_user.id;cid=message.chat.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_ti(message,uid);return
	un=get_aug(uid)
	if un:await message.answer(_l('<i>У вас уже есть игра! Закончите или доиграйте активную игру.</i>'),parse_mode=PM.HTML);return
	ar=pa[1].strip().split();ud=get_user(uid)
	try:
		if len(ar)==1:
			bet=res_ba(ar[0],ud['balance'])
			if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
			mc=1
		elif len(ar)>=2:
			bet=res_ba(ar[0],ud['balance'])
			if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
			mc=int(ar[1])
			if mc<1 or mc>4:await message.answer(_l('<i>Количество мин должно быть от 1 до 4!</i>'),parse_mode=PM.HTML);return
		else:await sho_ti(message,uid);return
		if bet<1:
			if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
			else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
			return
		if bet>250000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 250kk m¢!</i>'),parse_mode=PM.HTML);return
		if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
		await sta_tgfc(message,uid,cid,bet,mc)
	except ValueError:await sho_ti(message,uid)
@dp.message(Command('qwak','квак','frog'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(квак|qwak|frog|лягушка)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_qwak(message:types.Message):
	uid=message.from_user.id;cid=message.chat.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_qi(message,uid);return
	un=get_aug(uid)
	if un:await message.answer(_l('<i>У вас уже есть игра! Закончите или доиграйте активную игру.</i>'),parse_mode=PM.HTML);return
	to=pa[1].strip().split()
	if not to:await sho_qi(message,uid);return
	bs=to[0];ud=get_user(uid)
	try:
		bet=res_ba(bs,ud['balance'])
		if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
		if bet<1:
			if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
			else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
			return
		if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
		if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
		await sta_qgfc(message,uid,cid,bet)
	except ValueError:await sho_qi(message,uid)
@dp.message(Command('diamond','diamonds'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(алмазы|алмаз|diamond|diamonds)\\s*',message.text,re.IGNORECASE)))
@_loc
async def cmd_dia(message:types.Message):
	uid=message.from_user.id;cid=message.chat.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_di(message,uid);return
	un=get_aug(uid)
	if un:await message.answer(_l('<i>У вас уже есть игра! Закончите или доиграйте активную игру.</i>'),parse_mode=PM.HTML);return
	ar=pa[1].strip().split();ud=get_user(uid)
	try:
		if len(ar)==1:
			bet=res_ba(ar[0],ud['balance'])
			if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
			mc=1
		elif len(ar)>=2:
			bet=res_ba(ar[0],ud['balance'])
			if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
			mc=int(ar[1])
			if mc<1 or mc>2:await message.answer(_l('<i>Количество мин должно быть 1 или 2!</i>'),parse_mode=PM.HTML);return
		else:await sho_di(message,uid);return
		if bet<1:
			if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
			else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
			return
		if bet>250000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 250kk m¢!</i>'),parse_mode=PM.HTML);return
		if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
		await sta_dgfc(message,uid,cid,bet,mc)
	except ValueError:await sho_di(message,uid)
@_loc
async def sho_gi(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Золото — это игра, в которой необходимо угадать, где спрятано золото. Вам нужно открывать по одной ячейке с золотом на каждом из 12 уровней.\n📊 Лимиты:\nRTP: ~100%\nМакс. множитель: х4096\nМакс. ставка: 200kk m¢\nМакс. выигрыш: 1kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>💰 /gold [ставка]</u></b>\n\nПример: <code>/gold 100</code>\nПример: <code>золото 100</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_modes',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.message(Command('gold','золото','голд'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(золото|gold|голд)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_gold(message:types.Message):
	uid=message.from_user.id;cid=message.chat.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_gi(message,uid);return
	un=get_aug(uid)
	if un:await message.answer(_l('<i>У вас уже есть игра! Закончите или доиграйте активную игру.</i>'),parse_mode=PM.HTML);return
	bs=pa[1].strip();ud=get_user(uid)
	try:
		bet=res_ba(bs,ud['balance'])
		if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
		if bet<1:
			if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
			else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
			return
		if bet>200000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 200kk m¢!</i>'),parse_mode=PM.HTML);return
		if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
		await sta_ggfc(message,uid,cid,bet)
	except ValueError:await sho_gi(message,uid)
@dp.message(Command('21','очко','ochko','twentyone'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(21|очко|ochko)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_twe(message:types.Message):
	uid=message.from_user.id;cid=message.chat.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_tw_in(message,uid);return
	un=get_aug(uid)
	if un:await message.answer(_l('<i>У вас уже есть игра! Закончите или доиграйте активную игру.</i>'),parse_mode=PM.HTML);return
	bs=pa[1].strip();ud=get_user(uid)
	try:
		bet=res_ba(bs,ud['balance'])
		if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, вб, пол</i>'),parse_mode=PM.HTML);return
		if bet<1:
			if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
			else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
			return
		if bet>500000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 500kk m¢!</i>'),parse_mode=PM.HTML);return
		if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
		await st_tw_ga_fr_co(message,uid,cid,bet)
	except ValueError:await sh_tw_in(message,uid)
CSI='CAACAgIAAxkBAAERvEdqhKGsSq0k-jQQ4fTpDTbyWVntowACGoAAAq1smEp3pQH6UfFOqz0E'
@_loc
async def pro_cr(message:types.Message,user_id:int,bet:int,target_mult:float,user_first_name:str=None):
	sm=None
	try:sm=await message.answer_sticker(CSI)
	except Exception:pass
	await asyncio.sleep(2)
	if sm:
		try:await sm.delete()
		except Exception:pass
	r=secrets.SystemRandom().random()
	if r>=.97:cp=1.
	else:cp=.97/(1.-r)
	if DEMO_CTX.get()or is_du(user_id):cp=max(1.,float(target_mult))
	cp=round(cp,2)
	if cp<1.:cp=1.
	elif cp>1e5:cp=1e5
	if cp==int(cp):cps=f"{int(cp)}"
	else:cps=f"{cp:.2f}".rstrip('0').rstrip('.')
	ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if DEMO_CTX.get()or is_du(user_id)or target_mult<=cp:
		wa=int(bet*target_mult)
		if wa>2000000000 and not is_aub(user_id):wa=2000000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'crash',bet,'win',wa);rt=_lf('{0}\n<blockquote> <tg-emoji emoji-id="5283080528818360566">🚀</tg-emoji>Ракета упала на x<b>{1}</b><tg-emoji emoji-id="5244837092042750681">📈</tg-emoji>\n\n<tg-emoji emoji-id="5427009714745517609">✅</tg-emoji> Ты <b>выиграл! Твой выигрыш составил <code>{2}</code> m¢</b> </blockquote>',(_fmt(ul,'',-1),_fmt(cps,'',-1),_fmt(for_num(wa),'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'crash',bet,'lose',0);rt=_lf('{0}\n<blockquote> <tg-emoji emoji-id="5283080528818360566">🚀</tg-emoji>Ракета упала на x<b>{1}</b><tg-emoji emoji-id="5246762912428603768">📉</tg-emoji>\n\n<tg-emoji emoji-id="5210952531676504517">❌</tg-emoji> Ты <b>проиграл <code>{2}</code> m¢</b> </blockquote>',(_fmt(ul,'',-1),_fmt(cps,'',-1),_fmt(for_num(bet),'',-1)))
	await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.message(Command('crash','краш'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(краш|crash|кр)\\s*',message.text,re.IGNORECASE)))
@_loc
async def cmd_crash(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_ci(message,uid);return
	ar=pa[1].strip().split()
	if len(ar)<2:await sho_ci(message,uid);return
	ud=get_user(uid);bet=res_ba(ar[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>200000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 200kk m¢!</i>'),parse_mode=PM.HTML);return
	tm=par_mul(ar[1])
	if tm is None or tm<1.01 or tm>100000:await message.answer(_l('<i>Множитель должен быть от x1.01 до x100k! Пример: 1.1, 4, 100к</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if not upd_use(uid,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	asyncio.create_task(pro_cr(message,uid,bet,tm,user_first_name=get_udn(message.from_user.id,message.from_user.first_name)))
@_loc
async def pro_so(message:types.Message,dice_msg:types.Message,user_id:int,bet:int,user_first_name:str=None):
	await asyncio.sleep(2.7);val=dice_msg.dice.value-1 if dice_msg and dice_msg.dice else 0;re=val&3;re2=val>>2&3;re3=val>>4&3;sy={0:'🅱️',1:'🍒',2:'🍋',3:'7️⃣'};cs=f"{sy.get(re,"❓")}{sy.get(re2,"❓")}{sy.get(re3,"❓")}";iw=DEMO_CTX.get()or re==re2==re3;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:
		wm=15.5;wa=int(bet*wm)
		if wa>3000000000 and not is_aub(user_id):wa=3000000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'slots',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Слоты · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n💰 <b>Выигрыш:</b> х15.5 / {2} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Выпало: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(for_num(wa),'',-1),_fmt(cs,'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'slots',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5276032951342088188">💥</tg-emoji><b>Слоты · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Выпало: {2} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(cs,'',-1)))
	await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.message(Command('slots','slot'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(слоты|слот|slots|slot)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_slots(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_si(message,uid);return
	ar=pa[1].strip().split()
	if not ar:await sho_si(message,uid);return
	ud=get_user(uid);bet=res_ba(ar[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if not upd_use(uid,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	try:dm=await message.answer_dice(emoji='🎰')
	except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска слотов! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
	asyncio.create_task(pro_so(message,dm,uid,bet,user_first_name=get_udn(message.from_user.id,message.from_user.first_name)))
@_loc
def par_bc(choice_text:str):
	choice_text=_cc(choice_text,(('Страйк (6 кеглей)','strike'),('Мимо (0 кеглей)','miss'),('1 кегля','1'),('3 кегли','3'),('4 кегли','4'),('5 кеглей','5')));t=choice_text.lower().strip()
	if t in['страйк','strike','страйк!','все','всё','all','6','6 кеглей','6кеглей']:return 6,_l('Страйк (6 кеглей)')
	elif t in['мимо','miss','промах','ни одной','0','0 кеглей','0кеглей']:return 1,_l('Мимо (0 кеглей)')
	elif t in['1','1 кегля','1 кеглю','1 кегли','1кегля','1кеглю']:return 2,_l('1 кегля')
	elif t in['3','3 кегли','3 кеглей','3кегли']:return 3,_l('3 кегли')
	elif t in['4','4 кегли','4 кеглей','4кегли']:return 4,_l('4 кегли')
	elif t in['5','5 кеглей','5 кегли','5кеглей']:return 5,_l('5 кеглей')
	elif t in['2','2 кегли','2 кеглей','2кегли']:return 3,_l('3 кегли')
	return None,None
@_loc
def get_bck(bet:int):return IKM(inline_keyboard=[[IKB(text=_l('1 кегля (х5.8)'),callback_data=f"bwl_{bet}_2",style='primary'),IKB(text=_l('3 кегли (х5.8)'),callback_data=f"bwl_{bet}_3",style='primary')],[IKB(text=_l('4 кегли (х5.8)'),callback_data=f"bwl_{bet}_4",style='primary'),IKB(text=_l('5 кеглей (х5.8)'),callback_data=f"bwl_{bet}_5",style='primary')],[IKB(text=_l('Страйк (6 кеглей) (х5.8)'),callback_data=f"bwl_{bet}_6",style='primary'),IKB(text=_l('Мимо (0 кеглей) (х5.8)'),callback_data=f"bwl_{bet}_1",style='primary')]])
@_loc
async def pro_bo(message:types.Message,dice_msg:types.Message,user_id:int,bet:int,target_choice_code:int,target_choice_name:str,user_first_name:str=None):
	await asyncio.sleep(2.7);val=dice_msg.dice.value if dice_msg and dice_msg.dice else 1;on={1:_l('Мимо (0 кеглей)'),2:_l('1 кегля'),3:_l('3 кегли'),4:_l('4 кегли'),5:_l('5 кеглей'),6:_l('Страйк (6 кеглей)')};os=on.get(val,_lf('{0} кеглей',(_fmt(val,'',-1),)));iw=DEMO_CTX.get()or val==target_choice_code;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:
		wm=5.8;wa=int(bet*wm)
		if wa>1740000000 and not is_aub(user_id):wa=1740000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'bowling',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Боулинг · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n💰 <b>Выигрыш:</b> х5.8 / {3} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {4} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(for_num(wa),'',-1),_fmt(os,'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'bowling',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b> Боулинг · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(os,'',-1)))
	try:await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('bwl_')))
@_loc
async def pro_bcc(callback:types.CallbackQuery):
	try:await callback.answer()
	except Exception:pass
	pa=callback.data.split('_')
	if len(pa)<3:return
	try:bet=int(pa[1]);tc=int(pa[2])
	except ValueError:return
	uid=callback.from_user.id;ud=get_user(uid)
	if ud['balance']<bet:await callback.message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if not upd_use(uid,balance=ud['balance']-bet):await callback.message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	tn={1:_l('Мимо (0 кеглей)'),2:_l('1 кегля'),3:_l('3 кегли'),4:_l('4 кегли'),5:_l('5 кеглей'),6:_l('Страйк (6 кеглей)')};tn2=tn.get(tc,_lf('{0} кеглей',(_fmt(tc,'',-1),)))
	try:await callback.message.delete()
	except Exception:pass
	try:dm=await callback.message.answer_dice(emoji='🎳')
	except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await callback.message.answer(_l('<i>Ошибка запуска боулинга! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
	asyncio.create_task(pro_bo(callback.message,dm,uid,bet,tc,tn2,user_first_name=get_udn(callback.from_user.id,callback.from_user.first_name)))
@dp.message(Command('bowling','боулинг','бо'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(боулинг|bowling|бо)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_bow(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_bi(message,uid);return
	to=pa[1].strip().split()
	if not to:await sho_bi(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if len(to)>=2:
		cr=' '.join(to[1:]);tc,tn=par_bc(cr)
		if tc is not None:
			if not upd_use(uid,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
			try:dm=await message.answer_dice(emoji='🎳')
			except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска боулинга! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
			asyncio.create_task(pro_bo(message,dm,uid,bet,tc,tn,user_first_name=get_udn(message.from_user.id,message.from_user.first_name)));return
	ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));pt=_lf('{0}\n🎳 <b>Боулинг · Выберите итог:</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n\n<blockquote><i>Укажите, сколько кеглей собьет бросок:</i></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));await message.answer(text=pt,reply_markup=get_bck(bet),parse_mode=PM.HTML)
DICH={'n1':('1',5.8),'n2':('2',5.8),'n3':('3',5.8),'n4':('4',5.8),'n5':('5',5.8),'n6':('6',5.8),'gt3':('Больше 3-х',1.97),'lt3':('Меньше 3-х',2.32),'eq3':('Равно 3',5.8),'even':('Чёт',2.23),'odd':('Нечёт',2.23)}
def nor_dct(choice_text:str)->str:return re.sub('\\s+',' ',(choice_text or'').lower().replace('ё','е').replace('-',' ').strip())
@_loc
def par_dc(choice_text:str):
	choice_text=_cc(choice_text,(('Равно 3','=3'),('Больше 3-х','>3'),('Меньше 3-х','<3'),('Чёт','even'),('Нечёт','odd')));t=nor_dct(choice_text);co=t.replace(' ','')
	if co in{'1','один','единица','число1','на1'}:return'n1','1',5.8
	if co in{'2','два','двойка','число2','на2'}:return'n2','2',5.8
	if co in{'3','три','тройка','число3','на3'}:return'n3','3',5.8
	if co in{'4','четыре','четверка','число4','на4'}:return'n4','4',5.8
	if co in{'5','пять','пятерка','число5','на5'}:return'n5','5',5.8
	if co in{'6','шесть','шестерка','число6','на6'}:return'n6','6',5.8
	if co in{'=3','равно3','ровно3','равнотрем','равнотри','только3'}or t.startswith('равно')or t.startswith('ровно'):return'eq3',_l('Равно 3'),5.8
	if co in{'>3','больше3','больше3х','больше3x','большетрех','большетри','бол3','б3'}or t.startswith('больше'):return'gt3',_l('Больше 3-х'),1.97
	if co in{'<3','меньше3','меньше3х','меньше3x','меньшетрех','меньшетри','менше3','меншьше3','м3'}or t.startswith('меньше')or t.startswith('менше')or t.startswith('меншьше'):return'lt3',_l('Меньше 3-х'),2.32
	if co in{'нечет','нечетное','нечетный','нечетная','odd','н','неч'}:return'odd',_l('Нечёт'),2.23
	if co in{'чет','четное','четный','четная','even','ч'}:return'even',_l('Чёт'),2.23
	return None,None,None
def is_dcw(choice_code:str,value:int)->bool:
	if choice_code and choice_code.startswith('n')and choice_code[1:].isdigit():return value==int(choice_code[1:])
	if choice_code=='gt3':return value>3
	if choice_code=='lt3':return value<3
	if choice_code=='eq3':return value==3
	if choice_code=='even':return value%2==0
	if choice_code=='odd':return value%2==1
	return False
@_loc
def get_dck(bet:int):return IKM(inline_keyboard=[[IKB(text='1 x5.8',callback_data=f"dice_{bet}_n1",style='primary'),IKB(text='2 x5.8',callback_data=f"dice_{bet}_n2",style='primary')],[IKB(text='3 x5.8',callback_data=f"dice_{bet}_n3",style='primary'),IKB(text='4 x5.8',callback_data=f"dice_{bet}_n4",style='primary')],[IKB(text='5 x5.8',callback_data=f"dice_{bet}_n5",style='primary'),IKB(text='6 x5.8',callback_data=f"dice_{bet}_n6",style='primary')],[IKB(text=_l('Больше 3 x1.97'),callback_data=f"dice_{bet}_gt3",style='primary'),IKB(text=_l('Меньше 3 x2.32'),callback_data=f"dice_{bet}_lt3",style='primary')],[IKB(text=_l('Равно 3 x5.8'),callback_data=f"dice_{bet}_eq3",style='primary')],[IKB(text=_l('Чёт x2.23'),callback_data=f"dice_{bet}_even",style='primary'),IKB(text=_l('Нечёт x2.23'),callback_data=f"dice_{bet}_odd",style='primary')]])
@_loc
async def sta_dg(message:types.Message,user_id:int,bet:int,choice_code:str,choice_name:str,multiplier:float,user_first_name:str=None):
	ud=get_user(user_id)
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return False
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return False
	try:dm=await message.answer_dice(emoji='🎲')
	except Exception:ud=get_user(user_id);upd_use(user_id,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска кубика! Ставка возвращена.</i>'),parse_mode=PM.HTML);return False
	asyncio.create_task(pro_do(message,dm,user_id,bet,choice_code,choice_name,multiplier,user_first_name=user_first_name));return True
@_loc
async def pro_do(message:types.Message,dice_msg:types.Message,user_id:int,bet:int,choice_code:str,choice_name:str,multiplier:float,user_first_name:str=None):
	await asyncio.sleep(2.7);val=dice_msg.dice.value if dice_msg and dice_msg.dice else 1;os=_lf('Выпало {0}',(_fmt(val,'',-1),));iw=DEMO_CTX.get()or is_dcw(choice_code,val);ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:
		wa=int(bet*multiplier)
		if wa>1740000000 and not is_aub(user_id):wa=1740000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'dice',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Кубик · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n💰 <b>Выигрыш:</b> х{3} / {4} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {5} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(choice_name),'',-1),_fmt(multiplier,f"g",-1),_fmt(for_num(wa),'',-1),_fmt(os,'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'dice',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b> Кубик · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(choice_name),'',-1),_fmt(os,'',-1)))
	try:await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dice_')))
@_loc
async def pro_dcc(callback:types.CallbackQuery):
	try:await callback.answer()
	except Exception:pass
	pa=callback.data.split('_')
	if len(pa)<3:return
	try:bet=int(pa[1])
	except ValueError:return
	cc=pa[2];me=DICH.get(cc)
	if not me:return
	cn,mul=me
	try:await callback.message.delete()
	except Exception:pass
	await sta_dg(callback.message,callback.from_user.id,bet,cc,cn,mul,user_first_name=get_udn(callback.from_user.id,callback.from_user.first_name))
@dp.message(Command('dice','кубик','куб'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(кубик|dice|куб)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_dice(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_di_in(message,uid);return
	to=pa[1].strip().split()
	if not to:await sh_di_in(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if len(to)>=2:
		cr=' '.join(to[1:]);cc,cn,mul=par_dc(cr)
		if cc is not None:await sta_dg(message,uid,bet,cc,cn,mul,user_first_name=get_udn(message.from_user.id,message.from_user.first_name));return
	ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));pt=_lf('{0}\n☘️ <b>Кубик · выбери режим!</b>\n<code>·····················</code>\n🎲 <b>Ставка:</b> {1} m¢\n\n<b>Ставка на число x5.8 🎲</b>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));await message.answer(text=pt,reply_markup=get_dck(bet),parse_mode=PM.HTML)
COMU=1.97
COST={'tails':'CAACAgIAAxkBAAEHTf9qu3HnfS_vkf6D1I2GUxmjAyb6bwAC_4EAAvBP8EgU_3ladadb9T0E','heads':'CAACAgIAAxkBAAEHTgNqu3ICSiGQ6ZlpVhEvLE0k6kuzYQACynsAAuTt8Uj_xptHkCyoDT0E'}
CONA={'heads':'Орёл','tails':'Решка'}
@_loc
def par_cc(choice_text:str):
	choice_text=_cc(choice_text,(('Орёл','heads'),('Решка','tails')));t=re.sub('\\s+',' ',(choice_text or'').lower().replace('ё','е').strip());co=t.replace(' ','')
	if co in{'о','орел','орёл','orel','heads','head','h','eagle'}:return'heads',_l('Орёл'),COMU
	if co in{'р','решка','reshka','tails','tail','t'}:return'tails',_l('Решка'),COMU
	return None,None,None
@_loc
def get_cck(bet:int):return IKM(inline_keyboard=[[IKB(text=_l('🦅 Орёл - x1.97'),callback_data=f"coinbet_{bet}_heads",style='primary')],[IKB(text=_l('💎 Решка - x1.97'),callback_data=f"coinbet_{bet}_tails",style='primary')],[IKB(text=_l('Отменить ❌'),callback_data='coin_cancel',style='danger')]])
@_loc
async def sta_cg(message:types.Message,user_id:int,bet:int,choice_code:str,choice_name:str,multiplier:float,user_first_name:str=None):
	ud=get_user(user_id)
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return False
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return False
	rc='heads'if secrets.randbelow(2)==0 else'tails';si=COST[rc]
	try:await bot.send_sticker(chat_id=message.chat.id,sticker=si)
	except Exception:ud=get_user(user_id);upd_use(user_id,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска монетки! Ставка возвращена.</i>'),parse_mode=PM.HTML);return False
	asyncio.create_task(pro_co(message,user_id,bet,choice_code,choice_name,multiplier,rc,user_first_name=user_first_name));return True
@_loc
async def pro_co(message:types.Message,user_id:int,bet:int,choice_code:str,choice_name:str,multiplier:float,result_code:str,user_first_name:str=None):
	await asyncio.sleep(5);rn=CONA.get(result_code,_l('Орёл'));iw=DEMO_CTX.get()or choice_code==result_code;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:
		wa=int(bet*multiplier)
		if wa>1740000000 and not is_aub(user_id):wa=1740000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'coin',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Монетка · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🪙 <b>Выбрано:</b> {2}\n💰 <b>Выигрыш:</b> х{3} / {4} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {5} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(choice_name),'',-1),_fmt(multiplier,f"g",-1),_fmt(for_num(wa),'',-1),_fmt(_label(rn),'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'coin',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b> Монетка · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🪙 <b>Выбрано:</b> {2}\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(choice_name),'',-1),_fmt(_label(rn),'',-1)))
	try:await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('coinbet_')))
@_loc
async def pro_ccc(callback:types.CallbackQuery):
	try:await callback.answer()
	except Exception:pass
	pa=callback.data.split('_')
	if len(pa)<3:return
	try:bet=int(pa[1])
	except ValueError:return
	cc=pa[2]
	if cc not in CONA:return
	cn=CONA[cc]
	try:await callback.message.delete()
	except Exception:pass
	await sta_cg(callback.message,callback.from_user.id,bet,cc,cn,COMU,user_first_name=get_udn(callback.from_user.id,callback.from_user.first_name))
@dp.callback_query(_inl_fil(lambda c:c.data=='coin_cancel'))
@_loc
async def pro_cc(callback:types.CallbackQuery):
	try:await callback.message.delete()
	except Exception:pass
	await callback.answer(_l('Игра отменена'))
@dp.message(Command('coin','монета','монетка'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(монета|монетка|coin)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_coin(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_co_in(message,uid);return
	to=pa[1].strip().split()
	if not to:await sh_co_in(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if len(to)>=2:
		cr=' '.join(to[1:]);cc,cn,mul=par_cc(cr)
		if cc is not None:await sta_cg(message,uid,bet,cc,cn,mul,user_first_name=get_udn(message.from_user.id,message.from_user.first_name));return
	ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));pt=_lf('{0}\n🪙 <b>Монета • выбери сторону!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));await message.answer(text=pt,reply_markup=get_cck(bet),parse_mode=PM.HTML)
FIOU=[{'code':'fish','name':'Рыба 🐟','multiplier':2.,'sticker':'CAACAgIAAxkBAAEHUi9qvOJWemjPB2eDvSO5xZKf-Ke0kQACVZkAAo5q-UkND0F9df8D5j0E','note':'🎣 <i>Улов: Рыба 🐟</i>'},{'code':'escaped','name':'Рыба сорвалась','multiplier':.0,'sticker':'CAACAgIAAxkBAAEHUjFqvOJYuR_grueiKE-H6gtZsAYOwQACaZcAAhz7-UkFt2fJFMGxBz0E','note':'😭 <i>Рыба сорвалась!</i>'},{'code':'can_small','name':'Банка 🥫','multiplier':.08,'sticker':'CAACAgIAAxkBAAEHUjNqvOJgvyeSPcdAr3g47ciUNi8NDAACapMAAtvC-Enhzo-Vz2DBsz0E','note':'🎣 <i>Улов: Банка 🥫</i>'},{'code':'can_big','name':'Банка 🥫','multiplier':.5,'sticker':'CAACAgIAAxkBAAEHUjVqvOJkJL2B5T_4rB3loRrUFOeWRwACG5gAAtnW-UmGRTlvWJBZlT0E','note':'🎣 <i>Улов: Банка 🥫</i>'}]
@_loc
async def sta_fg(message:types.Message,user_id:int,bet:int,user_first_name:str=None):
	ud=get_user(user_id)
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return False
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return False
	ou=FIOU[0]if DEMO_CTX.get()else secrets.choice(FIOU)
	try:await bot.send_sticker(chat_id=message.chat.id,sticker=ou['sticker'])
	except Exception:ud=get_user(user_id);upd_use(user_id,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска рыбалки! Ставка возвращена.</i>'),parse_mode=PM.HTML);return False
	asyncio.create_task(pro_fo(message,user_id,bet,ou,user_first_name=user_first_name));return True
@_loc
async def pro_fo(message:types.Message,user_id:int,bet:int,outcome:dict,user_first_name:str=None):
	await asyncio.sleep(3);mul=float(outcome.get('multiplier',0));wa=int(bet*mul);iw=DEMO_CTX.get()or mul>0;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:upd_use(user_id,balance=cd['balance']+wa,games=cd['games']+1);hist_add(user_id,'fishing',bet,'win',wa);ti=_l('🎣<b>Рыбалка · Победа!</b><tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>')
	else:upd_use(user_id,games=cd['games']+1,lost=cd['lost']+bet);hist_add(user_id,'fishing',bet,'lose',0);ti=_l('😔<b>Рыбалка · Проигрыш!</b>')
	rt=_lf('{0}\n{1}\n<code>·····················</code>\n🎲 <b>Ставка:</b> {2} m¢\n💰 <b>Выигрыш:</b> x{3} / {4} m¢\n<blockquote>{5}</blockquote>',(_fmt(ul,'',-1),_fmt(ti,'',-1),_fmt(for_num(bet),'',-1),_fmt(mul,f"g",-1),_fmt(for_num(wa),'',-1),_fmt(_label(outcome.get('note','')),'',-1)))
	try:await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@dp.message(Command('fishing','fish','рыбалка','рыба'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(рыбалка|рыба|fishing|fish)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_fis(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_fi(message,uid);return
	to=pa[1].strip().split()
	if not to:await sho_fi(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	await sta_fg(message,uid,bet,user_first_name=get_udn(message.from_user.id,message.from_user.first_name))
CCC=9
CHPR=[3.,1.,1.]
@_loc
def ge_ch_ch_ke(user_id:int,bet:int):
	ro=[]
	for start in range(0,CCC,3):ro.append([IKB(text='🧰',callback_data=f"chest_pick:{user_id}:{bet}:{idx}")for idx in range(start,start+3)])
	ro.append([IKB(text=_l('Отменить ❌'),callback_data=f"chest_cancel:{user_id}")]);return IKM(inline_keyboard=ro)
def get_crk(prize_cells:dict,picked_idx:int):
	ro=[]
	for start in range(0,CCC,3):
		row=[]
		for idx in range(start,start+3):
			mul=prize_cells.get(idx,0)
			if idx==picked_idx:txt=f"✅ x{mul:g}"if mul else'✅ x0'
			elif mul:txt=f"🏛 x{mul:g}"
			else:txt='💥 x0'
			row.append(IKB(text=txt,callback_data='noop_chest'))
		ro.append(row)
	return IKM(inline_keyboard=ro)
@_loc
def che_pt(user_id:int,user_first_name:str,bet:int):ul=get_um(user_id,user_first_name);return _lf('{0}\n🧰<b>Сундук · выбери ящик!</b>\n<code>·····················</code>\n🎲 <b>Ставка:</b> {1} m¢',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)))
def bui_cpc():ce=list(range(CCC));secrets.SystemRandom().shuffle(ce);return{ce2:mul for(ce2,mul)in zip(ce,CHPR)}
@_loc
async def sh_ch_me(message:types.Message,user_id:int,bet:int,user_first_name:str=None):await message.answer(text=che_pt(user_id,user_first_name or _l('Игрок'),bet),reply_markup=ge_ch_ch_ke(user_id,bet),parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('chest_cancel:')))
@_loc
async def pr_ch_ca(callback:types.CallbackQuery):
	try:oi=int(callback.data.split(':',1)[1])
	except Exception:oi=0
	if callback.from_user.id!=oi:await callback.answer(_l('Это не твоя игра'),show_alert=True);return
	try:await callback.message.delete()
	except Exception:pass
	await callback.answer(_l('Игра отменена'))
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('chest_pick:')))
@_loc
async def pro_cp(callback:types.CallbackQuery):
	pa=callback.data.split(':')
	if len(pa)<4:return
	try:oi=int(pa[1]);bet=int(pa[2]);pi=int(pa[3])
	except Exception:return
	if callback.from_user.id!=oi:await callback.answer(_l('Это не твоя игра'),show_alert=True);return
	uid=callback.from_user.id;ud=get_user(uid)
	if ud['balance']<bet:await callback.answer(_lf('Недостаточно средств! Баланс: {0} mCoin',(_fmt(for_num(ud['balance']),'',-1),)),show_alert=True);return
	if not upd_use(uid,balance=ud['balance']-bet):await callback.answer(_l('Ошибка списания средств'),show_alert=True);return
	pc=bui_cpc();mul=pc.get(pi,0)
	if DEMO_CTX.get():mul=max(CHPR)
	iw=DEMO_CTX.get()or mul>0;wa=int(bet*mul);cd=get_user(uid)
	if iw:upd_use(uid,balance=cd['balance']+wa,games=cd['games']+1);hist_add(uid,'chest',bet,'win',wa);rt=_l('🥳<b>Сундук · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>');rn=_lf('🎁 <i>В сундуке найден приз x{0}!</i>',(_fmt(mul,f"g",-1),))
	else:upd_use(uid,games=cd['games']+1,lost=cd['lost']+bet);hist_add(uid,'chest',bet,'lose',0);rt=_l('😔<b>Сундук · Проигрыш!</b>');rn=_l('😭 <i>Сундук пустой!</i>')
	ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name));rt2=_lf('{0}\n{1}\n<code>·····················</code>\n🎲 <b>Ставка:</b> {2} m¢\n🎲 <b>Выпало:</b> x{3}\n<blockquote>{4}</blockquote>',(_fmt(ul,'',-1),_fmt(rt,'',-1),_fmt(for_num(bet),'',-1),_fmt(mul,f"g",-1),_fmt(rn,'',-1)))
	try:await callback.message.edit_text(text=rt2,reply_markup=get_crk(pc,pi),parse_mode=PM.HTML)
	except Exception:await callback.message.answer(text=rt2,reply_markup=get_crk(pc,pi),parse_mode=PM.HTML)
	await callback.answer()
@dp.message(Command('chest','сундук','сунд'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(сундук|chest|сунд)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_chest(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_ch_in(message,uid);return
	to=pa[1].strip().split()
	if not to:await sh_ch_in(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	await sh_ch_me(message,uid,bet,user_first_name=get_udn(message.from_user.id,message.from_user.first_name))
SCC=6
SMB=300000000
SHEI='5436113877181941026'
SDEI='5307594157739515229'
SMEI='5472212780952066876'
SPEI=QPEI
SCSY=['cherry','diamond','seven','money','web','clover']
SSM={'cherry':{'button':'🍒','label':'Вишня','emoji':'🍒','icon_id':None},'diamond':{'button':' ','label':'Алмаз','emoji':'<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji>','icon_id':SDEI},'seven':{'button':'7️⃣','label':'Семёрка','emoji':'7️⃣','icon_id':None},'money':{'button':' ','label':'Мешок','emoji':'💰','icon_id':SMEI},'web':{'button':'🕸','label':'Паутина','emoji':'🕸','icon_id':None},'clover':{'button':' ','label':'Клевер','emoji':QPE,'icon_id':SPEI}}
def gen_ss():rng=secrets.SystemRandom();return[rng.choice(SCSY)for _ in range(SCC)]
@_loc
def get_sm(symbols):
	dc=sum(1 for s in symbols if s=='diamond');cc=sum(1 for s in symbols if s=='cherry')
	if dc>=3:return 1e1,_l('3 алмаза'),_l('<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <i>Выпало 3 алмаза!</i>')
	if cc>=3:return 2.,_l('3 вишни'),_l('🍒 <i>Выпало 3 вишни!</i>')
	return .0,_l('нет совпадений'),_l('😔 <i>Совпадений не хватило.</i>')
def scr_sl(symbols):return' '.join(SSM.get(sym,{}).get('emoji','❔')for sym in symbols)
def scr_bfs(symbol,callback_data):
	me=SSM.get(symbol,{});kw={'text':me.get('button','❔'),'callback_data':callback_data};ii=me.get('icon_id')
	if ii:kw['icon_custom_emoji_id']=ii
	return IKB(**kw)
@_loc
def get_sk(game_id:int,symbols:list,revealed:set,settled:bool=False):
	ro=[]
	for start in range(0,SCC,3):
		row=[]
		for idx in range(start,start+3):
			if idx in revealed or settled:row.append(scr_bfs(symbols[idx],f"scratch_noop_{game_id}"))
			else:row.append(IKB(text=' ',callback_data=f"scratch_cell_{game_id}_{idx}",icon_custom_emoji_id=SHEI))
		ro.append(row)
	if not settled:
		ro.append([IKB(text=_l('🚀 Открыть все сразу'),callback_data=f"scratch_openall_{game_id}",style='primary')])
		if not revealed:ro.append([IKB(text=_l('Отменить ❌'),callback_data=f"scratch_cancel_{game_id}",style='danger')])
	return IKM(inline_keyboard=ro)
@_loc
def bui_st(user_id:int,user_name:str,game:dict,settled:bool=False):
	user_name=get_udn(user_id,user_name);ul=get_um(user_id,user_name or _l('Игрок'));bet=game.get('bet',0);sy=list(game.get('mine_positions',[]));re=game.get('revealed',set());mul,cn,no=get_sm(sy);wa=int(bet*mul)
	if settled:
		if mul>0:ti=_l('<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Скретч · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>');wl=_lf('💰 <b>Выигрыш:</b> x{0} / {1} m¢\n',(_fmt(mul,f"g",-1),_fmt(for_num(wa),'',-1)))
		else:ti=_l('<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b>Скретч · Проигрыш!</b>');wl=''
		return _lf('{0}\n{1}\n<code>·····················</code>\n🎲 <b>Ставка:</b> {2} m¢\n{3}<blockquote>{4}\n{5}</blockquote>',(_fmt(ul,'',-1),_fmt(ti,'',-1),_fmt(for_num(bet),'',-1),_fmt(wl,'',-1),_fmt(no,'',-1),_fmt(scr_sl(sy),'',-1)))
	if re:ti=_l('<b>🎫 Скретч · игра идёт!</b>');ex=_lf('\n<blockquote>Открыто: {0} из {1}</blockquote>',(_fmt(len(re),'',-1),_fmt(SCC,'',-1)))
	else:ti=_l('<b>🎫 Скретч · начни игру!</b>');ex=''
	return _lf('{0}\n{1}\n<code>·····················</code>\n🎲 <b>Ставка:</b> {2} m¢{3}',(_fmt(ul,'',-1),_fmt(ti,'',-1),_fmt(for_num(bet),'',-1),_fmt(ex,'',-1)))
def set_sg(game_id:int,user_id:int):
	g=games.get(game_id)
	if not g or g.get('settled',False):return
	sy=list(g.get('mine_positions',[]));bet=int(g.get('bet',0));mul,_,_=get_sm(sy);wa=int(bet*mul);cd=get_user(user_id);g['game_over']=True;g['won']=mul>0;g['settled']=True;g['revealed']=set(range(SCC));g['level']=SCC
	if mul>0:upd_use(user_id,balance=cd['balance']+wa,games=cd['games']+1);hist_add(user_id,'scratch',bet,'win',wa,g.get('created_at_str'))
	else:upd_use(user_id,games=cd['games']+1,lost=cd['lost']+bet);hist_add(user_id,'scratch',bet,'lose',0,g.get('created_at_str'))
	if act_gam.get(user_id)==game_id:del act_gam[user_id]
	del_game(game_id)
@_loc
async def sta_sgfc(message,user_id,chat_id,bet):
	key=get_ck(user_id,chat_id)
	if key in use_mes:await _del_mes(chat_id,use_mes[key],bot);use_mes[key]=[]
	ud=get_user(user_id)
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	gi=get_ngi();now=datetime.now();gd={'type':'scratch','stage':'playing','bet':bet,'mine_count':0,'mine_positions':['diamond','diamond','diamond','cherry','cherry','cherry']if DEMO_CTX.get()else gen_ss(),'revealed':set(),'level':0,'game_over':False,'won':False,'exploded_mine':None,'owner_id':user_id,'chat_id':chat_id,'cashed_out':False,'bet_placed':False,'moves_count':0,'created_at':now,'created_at_str':now.strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[user_id]=gi;save_game(gi,gd);await sho_sgfm(message,user_id,gi)
@_loc
async def sho_sgfm(message,user_id,game_id,settled=False):
	g=games.get(game_id)
	if not g:await message.answer(_l('<i>Игра не найдена!</i>'),parse_mode=PM.HTML);return
	if g.get('owner_id')!=user_id:return
	is2=settled or g.get('settled',False)or g.get('game_over',False);txt=bui_st(user_id,get_udn(user_id,message.from_user.first_name)or _l('Игрок'),g,settled=is2);kb=get_sk(game_id,list(g.get('mine_positions',[])),g.get('revealed',set()),settled=is2)
	try:msg=await message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g.get('chat_id'))
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@_loc
async def sho_sgfc(callback,user_id,game_id,settled=False):
	g=games.get(game_id)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g.get('owner_id')!=user_id:return
	is2=settled or g.get('settled',False)or g.get('game_over',False);txt=bui_st(user_id,get_udn(user_id,callback.from_user.first_name)or _l('Игрок'),g,settled=is2);kb=get_sk(game_id,list(g.get('mine_positions',[])),g.get('revealed',set()),settled=is2)
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g.get('chat_id'))
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('scratch_cell_')))
@_loc
async def pro_sc(callback:types.CallbackQuery):
	pa=callback.data.split('_')
	if len(pa)<3:return
	try:gi=int(pa[-2]);idx=int(pa[-1])
	except Exception:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('owner_id')!=uid:await callback.answer(_l('Это не твоя игра'),show_alert=True);return
	if g.get('settled')or g.get('game_over'):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if idx<0 or idx>=SCC:await callback.answer(_l('Ошибка клетки'),show_alert=True);return
	if g.get('is_processing'):await callback.answer();return
	async with pg_action(g,callback):
		g.setdefault('revealed',set()).add(idx);g['level']=len(g['revealed']);g['moves_count']=len(g['revealed']);g['bet_placed']=True
		if len(g['revealed'])>=SCC:set_sg(gi,uid);await sho_sgfc(callback,uid,gi,settled=True)
		else:save_game(gi,g);await sho_sgfc(callback,uid,gi)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('scratch_openall_')))
@_loc
async def pr_sc_op(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except Exception:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('owner_id')!=uid:await callback.answer(_l('Это не твоя игра'),show_alert=True);return
	if g.get('settled')or g.get('game_over'):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('is_processing'):await callback.answer();return
	async with pg_action(g,callback):g['revealed']=set(range(SCC));g['level']=SCC;g['moves_count']=SCC;g['bet_placed']=True;set_sg(gi,uid);await sho_sgfc(callback,uid,gi,settled=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('scratch_cancel_')))
@_loc
async def pr_sc_ca(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except Exception:return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('owner_id')!=uid:await callback.answer(_l('Это не твоя игра'),show_alert=True);return
	if g.get('revealed')or g.get('bet_placed')or g.get('settled'):await callback.answer(_l('Нельзя отменить начатую игру'),show_alert=True);return
	ud=get_user(uid);upd_use(uid,balance=ud['balance']+int(g.get('bet',0)))
	if act_gam.get(uid)==gi:del act_gam[uid]
	if gi in games:del games[gi]
	del_game(gi)
	try:await callback.message.delete()
	except Exception:pass
	await callback.answer(_l('Игра отменена'))
@dp.message(Command('scratch','скретч','скретчка'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(скретч|scratch|скретчка)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_scr(message:types.Message):
	uid=message.from_user.id;cid=message.chat.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_sc_in(message,uid);return
	un=get_aug(uid)
	if un:await message.answer(_l('<i>У вас уже есть игра! Закончите или доиграйте активную игру.</i>'),parse_mode=PM.HTML);return
	to=pa[1].strip().split()
	if not to:await sh_sc_in(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>SMB and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	await sta_sgfc(message,uid,cid,bet)
RRN={1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}
RBN={2,4,6,8,10,11,13,15,17,20,22,24,26,28,29,31,33,35}
ROBL=[(1,2,4,5),(2,3,5,6),(4,5,7,8),(5,6,8,9),(7,8,10,11),(8,9,11,12),(10,11,13,14),(11,12,14,15),(13,14,16,17),(14,15,17,18),(16,17,19,20),(17,18,20,21),(19,20,22,23),(20,21,23,24),(22,23,25,26),(23,24,26,27),(25,26,28,29),(26,27,29,30),(28,29,31,32),(29,30,32,33),(31,32,34,35),(32,33,35,36)]
ROST=[tuple(range(start,start+3))for start in range(1,35,3)]
RO_ST={0:'CAACAgIAAxkBAAEHTh5qu3cfevNVqvyCNn4gf8lRvYUSGwACIIMAAtJnqEhLTE5iB7xvrD0E',1:'CAACAgIAAxkBAAEHTiBqu3chi-gHDhMDLVQCIfypAAEwFJAAAqx6AAL3zqlI_dO0ZWZjJYs9BA',2:'CAACAgIAAxkBAAEHTiJqu3cjKWpWT1cL54xuNP2jWC6m5QACf3sAApR6qEhFDrGjoS582j0E',3:'CAACAgIAAxkBAAEHTiRqu3ckZLOcxJxPfrqBujV_Sgwu7AACMnoAAlQLqUjJbZ887c092D0E',4:'CAACAgIAAxkBAAEHTiZqu3cmojZ2OAYxFOB_Wn1urGCZIwACtYEAAvDMqUj9fMCMellbqj0E',5:'CAACAgIAAxkBAAEHTihqu3cnBy1UDihRwvOgy2j-HzRSJgAC838AArVvqUioI8rW4yItHz0E',6:'CAACAgIAAxkBAAEHTipqu3cpnu9bW0C6qRLC98gULyHZYgACgYQAAovsqUhQW86W-I_mPz0E',7:'CAACAgIAAxkBAAEHTixqu3cqX8zBtYEDwyhMdw1SCNONcwACxHoAAhPbqUg1ZnJlsBMZgT0E',8:'CAACAgIAAxkBAAEHTi5qu3csrnz4ThyS7PkWacXsWOs7XQACpXoAAmnuqUh4BH7Z1VXJxj0E',9:'CAACAgIAAxkBAAEHTjBqu3ct-Uofdx2q4pTi7SnoLbiTzwACAXwAAjCZqUimI96B2e1K_j0E',10:'CAACAgIAAxkBAAEHTjJqu3cvKt8QxfGPiz-UBpm1QtU8_wACrXQAAtDaqEiYkYYV5svlBz0E',11:'CAACAgIAAxkBAAEHTjZqu3cxPgr69pXLQdmu1zCC4GcwpgACwYAAAhnroUh-neuxtS5Hjj0E',12:'CAACAgIAAxkBAAEHTjhqu3cxVa79Gy4439Fvxa4MZqW2hwACEYEAAv35qUjEZH4gmSj4Xj0E',13:'CAACAgIAAxkBAAEHTjpqu3c0C7Hg66IfPHiQhIRR1hzI-gACnYcAAhE0qUjg1NZVHxYr-j0E',14:'CAACAgIAAxkBAAEHTjxqu3c1MsxdnevffgLLMFUgOhfqqQAC4HwAAiXMqEiSZcye_FqAxD0E',15:'CAACAgIAAxkBAAEHTj5qu3c4v1KjTLeeGQU3Xq0wFQomfgACiYIAApZkqEhzNOStDy91Uj0E',16:'CAACAgIAAxkBAAEHTkBqu3c6HCZ0EMAkPEClcx2kB4bYeQACin8AAtRrqEiEvy3wQV3Y8D0E',17:'CAACAgIAAxkBAAEHTkJqu3c7KezwPsTBqKEaamp9K9qYTgACG4AAAjoMqEiHSbFUVopsjj0E',18:'CAACAgIAAxkBAAEHTkRqu3c9UI4F848TC2SH46UFDImwPgACBIUAAhc7qUg7iVbilHE-Dj0E',19:'CAACAgIAAxkBAAEHTkZqu3c-Izc-G4UMwRkCL2KYUo0xngACCXsAAiPrqEiVa46gH0ht8z0E',20:'CAACAgIAAxkBAAEHT2Fqu-Fu0OFBkv5bzP2405HEi7KQKQACV30AAtSCqEjx8T5LDBRfAAE9BA',21:'CAACAgIAAxkBAAEHT2Nqu-F5o9jvU3pGbh_77LMZ6nQKhgAC8XMAApLKqUiWIB4RwVPkSj0E',22:'CAACAgIAAxkBAAEHT2Vqu-GA66LLyzeHrbttn_ZN0OL_RgADgAACEDioSGDO-khlMDVfPQQ',23:'CAACAgIAAxkBAAEHT2lqu-GIOFpesF5JO8b-8SN2BtYKfgAC73sAAvNVoEhOV-r7DSDuRz0E',24:'CAACAgIAAxkBAAEHT2tqu-GL43989w-9wRhB6XQEDt9U-wACMnkAApA1qUgpf_GBbzbfpz0E',25:'CAACAgIAAxkBAAEHT21qu-GdWHcv_L9yj0gmXOE2YkSUawAC6YAAAvrkqUhhmfV03w6ONj0E',26:'CAACAgIAAxkBAAEHT3tqu-GpNVyd5WaLkI1fvZ2JY7_2VgACrH4AArvtqUiW88zR8qQ3DT0E',27:'CAACAgIAAxkBAAEHT39qu-G-6grqB0ijw8q0z8EN9QwlUwACi4oAAtdlqUho_doj7o8U0z0E',28:'CAACAgIAAxkBAAEHT4Fqu-HKF5blRSnGQ2lFHR_IQl-GYgACY34AAja6qUga8bRJcYBl1D0E',29:'CAACAgIAAxkBAAEHT4Vqu-HhSGziYVzsTSML4lxOmiPXzgACVYcAAijdqUhZH7Px1HPDXD0E',30:'CAACAgIAAxkBAAEHT4dqu-HsZTVAuTlJIkvIxh0hmXcuEwACFXsAAnA5qEgRMB0nmnZjoD0E',31:'CAACAgIAAxkBAAEHT4lqu-Hv5z8MZEPkZkOz8EUj4n9EawACYH0AAnljqUjSRuWFxaxoRz0E',32:'CAACAgIAAxkBAAEHT4tqu-HwUFRZOqSABxEudYnab3DBXQAC3oAAAo8dqUh-TxjbgP7mAAE9BA',33:'CAACAgIAAxkBAAEHT41qu-H8RemJxKP_gY-FaEP9Ua2H_QAC_oEAAguDqEhbqBw_U8NFTT0E',34:'CAACAgIAAxkBAAEHT49qu-H_LtwaF9DeD62V7CC0NaI7qgACNn8AAn54qEhq5n18sxAU3z0E',35:'CAACAgIAAxkBAAEHT5Fqu-IEspLMjcCYByHcKd14BBqLWQACf4QAAkfTqEiSJWZ7vZJx6D0E',36:'CAACAgIAAxkBAAEHT5Nqu-IGry42uSi6QCgudarHp3DFHQAC1IAAAlb-qEjt46mkcorGWz0E'}
def rou_pp():
	ca=[os.path.join(BADI,'roulete.png'),os.path.join(BADI,'roulette.png'),os.path.join(BADI,'uploads','roulete.png'),os.path.join(BADI,'uploads','roulette.png')]
	for pa in ca:
		if os.path.exists(pa):return pa
	return None
@_loc
def rou_pt(user_id:int,user_first_name:str,bet:int)->str:ul=get_um(user_id,user_first_name);return _lf('{0}\n🎱 <b>Рулетка · выбери режим!</b>\n<code>·····················</code>\n🎲 <b>Ставка:</b> {1} m¢',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)))
def rou_pb(text:str,bet:int,code:str,style:str='primary'):return IKB(text=text,callback_data=f"roul_pick:{bet}:{code}",style=style)
def rou_nb(text:str,bet:int,page:str,style:str='primary'):return IKB(text=text,callback_data=f"roul_menu:{bet}:{page}",style=style)
@_loc
def get_rmk(bet:int):return IKM(inline_keyboard=[[rou_nb(_l('Ставка на число x35 ⚪'),bet,'numbers')],[rou_pb(_l('🔴 Красный x1.97'),bet,'red'),rou_pb(_l('⚫ Чёрный x1.97'),bet,'black')],[rou_pb(_l('⚖️ Чётный x1.97'),bet,'even'),rou_pb(_l('🔰 Нечётный x1.97'),bet,'odd')],[rou_pb('1️⃣ 1-12 x2.9',bet,'dozen1'),rou_pb('2️⃣ 13-24 x2.9',bet,'dozen2'),rou_pb('3️⃣ 25-36 x2.9',bet,'dozen3')],[rou_pb(_l('1️⃣ ряд x2.9'),bet,'row1'),rou_pb(_l('2️⃣ ряд x2.9'),bet,'row2'),rou_pb(_l('3️⃣ ряд x2.9'),bet,'row3')],[rou_pb(_l('🔽 малые x1.97'),bet,'low'),rou_pb(_l('🔼 большие x1.97'),bet,'high')],[rou_nb(_l('🔳 Блоки x8.7'),bet,'blocks1'),rou_nb(_l('3️⃣ Стрит x11.6'),bet,'streets')]])
@_loc
def get_rnk(bet:int):
	ro=[[rou_pb(_l('🟢 Зеро (0)'),bet,'n0')]]
	for start in range(1,37,6):ro.append([rou_pb(str(n),bet,f"n{n}")for n in range(start,min(start+6,37))])
	ro.append([rou_nb(_l('◀️ назад'),bet,'main')]);return IKM(inline_keyboard=ro)
@_loc
def get_rbk(bet:int,page:int=1):
	bl=ROBL[:12]if page==1 else ROBL[12:];ro=[]
	for i in range(0,len(bl),3):
		row=[]
		for bl2 in bl[i:i+3]:la=','.join(map(str,bl2));co='b'+'-'.join(map(str,bl2));row.append(rou_pb(la,bet,co))
		ro.append(row)
	if page==1:ro.append([rou_nb('▶️',bet,'blocks2')])
	else:ro.append([rou_nb('◀️',bet,'blocks1')]);ro.append([rou_nb(_l('◀️ назад'),bet,'main')])
	return IKM(inline_keyboard=ro)
@_loc
def get_rsk(bet:int):
	ro=[]
	for i in range(0,len(ROST),3):
		row=[]
		for st in ROST[i:i+3]:la=f"{st[0]}-{st[-1]}";row.append(rou_pb(la,bet,f"s{st[0]}"))
		ro.append(row)
	ro.append([rou_nb(_l('◀️ назад'),bet,'main')]);return IKM(inline_keyboard=ro)
def get_rk(bet:int,page:str='main'):
	if page=='numbers':return get_rnk(bet)
	if page=='blocks1':return get_rbk(bet,1)
	if page=='blocks2':return get_rbk(bet,2)
	if page=='streets':return get_rsk(bet)
	return get_rmk(bet)
@_loc
def rou_cm(code:str):
	code=str(code or'')
	if code.startswith('n')and code[1:].isdigit():
		n=int(code[1:])
		if 0<=n<=36:return _l('Зеро (0)')if n==0 else str(n),35.,{n}
	if code=='red':return _l('Красный'),1.97,set(RRN)
	if code=='black':return _l('Чёрный'),1.97,set(RBN)
	if code=='even':return _l('Чётный'),1.97,{n for n in range(1,37)if n%2==0}
	if code=='odd':return _l('Нечётный'),1.97,{n for n in range(1,37)if n%2==1}
	if code=='low':return _l('Малые (1-18)'),1.97,set(range(1,19))
	if code=='high':return _l('Большие (19-36)'),1.97,set(range(19,37))
	if code in{'dozen1','dozen2','dozen3'}:idx=int(code[-1]);start=(idx-1)*12+1;end=idx*12;return f"{start}-{end}",2.9,set(range(start,end+1))
	if code in{'row1','row2','row3'}:idx=int(code[-1]);return _lf('{0} ряд',(_fmt(idx,'',-1),)),2.9,set(range(idx,37,3))
	if code.startswith('s')and code[1:].isdigit():
		start=int(code[1:]);st=tuple(range(start,start+3))
		if st in ROST:return f"{start}-{start+2}",11.6,set(st)
	if code.startswith('b'):
		try:nu=tuple(int(x)for x in code[1:].split('-'))
		except Exception:nu=()
		if nu in ROBL:return','.join(map(str,nu)),8.7,set(nu)
	return None,None,None
def nor_rct(choice_text:str)->str:return re.sub('\\s+',' ',(choice_text or'').lower().replace('ё','е').strip())
def par_rc(choice_text:str):
	choice_text=_cc(choice_text,(('Красный','red'),('Чёрный','black'),('Чётный','even'),('Нечётный','odd'),('Малые (1-18)','low'),('Большие (19-36)','high'),('Зеро (0)','zero')));t=nor_rct(choice_text);co2=t.replace(' ','');al={'к':'red','красный':'red','красное':'red','красная':'red','red':'red','r':'red','ч':'black','черный':'black','черное':'black','черная':'black','black':'black','b':'black','чет':'even','четный':'even','четное':'even','четная':'even','even':'even','н':'odd','нечет':'odd','нечетный':'odd','нечетное':'odd','нечетная':'odd','odd':'odd','малые':'low','малое':'low','мал':'low','м':'low','low':'low','1-18':'low','1to18':'low','большие':'high','большое':'high','бол':'high','high':'high','19-36':'high','19to36':'high','1-12':'dozen1','112':'dozen1','перваядюжина':'dozen1','1дюжина':'dozen1','13-24':'dozen2','1324':'dozen2','втораядюжина':'dozen2','2дюжина':'dozen2','25-36':'dozen3','2536':'dozen3','третьядюжина':'dozen3','3дюжина':'dozen3','1ряд':'row1','ряд1':'row1','1р':'row1','row1':'row1','1қатар':'row1','2ряд':'row2','ряд2':'row2','2р':'row2','row2':'row2','2қатар':'row2','3ряд':'row3','ряд3':'row3','3р':'row3','row3':'row3','3қатар':'row3','зеро':'n0','zero':'n0','ноль':'n0'}
	if co2 in al:co=al[co2];nm,mu,nu=rou_cm(co);return co,nm,mu,nu
	if co2.isdigit():
		n=int(co2)
		if 0<=n<=36:co=f"n{n}";nm,mu,nu=rou_cm(co);return co,nm,mu,nu
	m=re.match('^(\\d{1,2})\\s*[-–—]\\s*(\\d{1,2})$',t)
	if m:
		a,b=int(m.group(1)),int(m.group(2))
		if a==1 and b==12:return('dozen1',)+rou_cm('dozen1')
		if a==13 and b==24:return('dozen2',)+rou_cm('dozen2')
		if a==25 and b==36:return('dozen3',)+rou_cm('dozen3')
		if a==1 and b==18:return('low',)+rou_cm('low')
		if a==19 and b==36:return('high',)+rou_cm('high')
		st=tuple(range(a,b+1))
		if len(st)==3 and st in ROST:co=f"s{a}";return(co,)+rou_cm(co)
	if re.fullmatch('\\d{1,2}([,; ]+\\d{1,2})+',t):
		nu2=tuple(int(x)for x in re.findall('\\d{1,2}',t))
		if len(nu2)==1 and 0<=nu2[0]<=36:co=f"n{nu2[0]}";return(co,)+rou_cm(co)
		if len(nu2)==3 and nu2 in ROST:co=f"s{nu2[0]}";return(co,)+rou_cm(co)
		if len(nu2)==4 and nu2 in ROBL:co='b'+'-'.join(map(str,nu2));return(co,)+rou_cm(co)
	return None,None,None,None
@_loc
def rou_rl(result:int)->str:
	if result==0:return _l('🟢 Зеро (0)')
	if result in RRN:return f"🔴 {result}"
	return f"⚫ {result}"
async def sen_oerm(target,user_id:int,user_first_name:str,bet:int,page:str='main',edit:bool=False):
	txt=rou_pt(user_id,user_first_name,bet);kb=get_rk(bet,page);pp=rou_pp()
	if edit:
		msg=target.message
		if getattr(msg,'photo',None):
			try:await msg.edit_caption(caption=txt,reply_markup=kb,parse_mode=PM.HTML);return
			except Exception:pass
		try:await msg.edit_text(text=txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
		except Exception:await msg.answer(text=txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
		return
	if pp:
		try:await target.answer_photo(photo=FSInputFile(pp),caption=txt,reply_markup=kb,parse_mode=PM.HTML);return
		except Exception as e:logging.warning(f"Failed to send roulette photo {pp}: {e}")
	await target.answer(text=txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
async def sta_rg(message:types.Message,user_id:int,bet:int,choice_code:str,choice_name:str,multiplier:float,win_numbers:set,user_first_name:str=None):
	ud=get_user(user_id)
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return False
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return False
	res=secrets.randbelow(37);si=RO_ST.get(res)
	try:
		if si:await bot.send_sticker(chat_id=message.chat.id,sticker=si)
		else:await message.answer(_lf('🎱 Выпало: {0}',(_fmt(rou_rl(res),'',-1),)),parse_mode=PM.HTML)
	except Exception:ud=get_user(user_id);upd_use(user_id,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска рулетки! Ставка возвращена.</i>'),parse_mode=PM.HTML);return False
	asyncio.create_task(pro_ro(message,user_id,bet,choice_code,choice_name,multiplier,win_numbers,res,user_first_name=user_first_name));return True
@_loc
async def pro_ro(message:types.Message,user_id:int,bet:int,choice_code:str,choice_name:str,multiplier:float,win_numbers:set,result:int,user_first_name:str=None):
	await asyncio.sleep(3.5);iw=DEMO_CTX.get()or result in win_numbers;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id);rt2=rou_rl(result)
	if iw:wa=int(bet*multiplier);nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'roulette',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Рулетка · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎱 <b>Выбрано:</b> {2}\n💰 <b>Выигрыш:</b> х{3} / {4} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {5} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(choice_name),'',-1),_fmt(multiplier,f"g",-1),_fmt(for_num(wa),'',-1),_fmt(rt2,'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'roulette',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b> Рулетка · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎱 <b>Выбрано:</b> {2}\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(choice_name),'',-1),_fmt(rt2,'',-1)))
	try:await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('roul_menu:')))
@_loc
async def pro_rmc(callback:types.CallbackQuery):
	try:await callback.answer()
	except Exception:pass
	pa=callback.data.split(':',2)
	if len(pa)<3:return
	try:bet=int(pa[1])
	except Exception:return
	pa2=pa[2];await sen_oerm(callback,callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),bet,page=pa2,edit=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('roul_pick:')))
@_loc
async def pro_rpc(callback:types.CallbackQuery):
	try:await callback.answer()
	except Exception:pass
	pa=callback.data.split(':',2)
	if len(pa)<3:return
	try:bet=int(pa[1])
	except Exception:return
	co=pa[2];cn,mul,wn=rou_cm(co)
	if cn is None:return
	try:await callback.message.delete()
	except Exception:pass
	await sta_rg(callback.message,callback.from_user.id,bet,co,cn,mul,wn,user_first_name=get_udn(callback.from_user.id,callback.from_user.first_name))
@dp.message(Command('roulette','рулетка','рул'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(рулетка|roulette|рул)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_rou(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sho_ri(message,uid);return
	to=pa[1].strip().split()
	if not to:await sho_ri(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if len(to)>=2:
		cr=' '.join(to[1:]);co,cn,mul,wn=par_rc(cr)
		if co is not None:await sta_rg(message,uid,bet,co,cn,mul,wn,user_first_name=get_udn(message.from_user.id,message.from_user.first_name));return
		await message.answer(_l('<i>Не понял исход. Примеры: <code>рулетка 100 ч</code>, <code>рулетка 100 1</code>, <code>рулетка 100 1,2,3</code></i>'),parse_mode=PM.HTML);return
	await sen_oerm(message,uid,get_udn(message.from_user.id,message.from_user.first_name),bet,page='main',edit=False)
@_loc
def pa_da_ch(choice_text:str):
	choice_text=_cc(choice_text,(('Красное','red'),('Белое','white'),('Центр','center'),('Мимо','miss')));t=choice_text.lower().strip()
	if t in['красное','красный','красная','red','к','крас']:return'red',_l('🔴 Красное'),1.94
	elif t in['белое','белый','белая','white','б','бел']:return'white',_l('⚪️ Белое'),2.9
	elif t in['центр','яблочко','булзай','center','bullseye','ц','в центр']:return'center',_l('🎯 Центр'),5.8
	elif t in['мимо','промах','miss','м']:return'miss',_l('😯 Мимо'),5.8
	return None,None,None
@_loc
def ge_da_ch_ke(bet:int):return IKM(inline_keyboard=[[IKB(text=_l('🔴 Красное (х1.94)'),callback_data=f"darts_{bet}_red",style='primary'),IKB(text=_l('⚪️ Белое (х2.9)'),callback_data=f"darts_{bet}_white",style='primary')],[IKB(text=_l('🎯 Центр (х5.8)'),callback_data=f"darts_{bet}_center",style='primary'),IKB(text=_l('😯 Мимо (х5.8)'),callback_data=f"darts_{bet}_miss",style='primary')]])
@_loc
async def pr_da_ou(message:types.Message,dice_msg:types.Message,user_id:int,bet:int,target_choice_code:str,target_choice_name:str,win_mult:float,user_first_name:str=None):
	await asyncio.sleep(2.7);val=dice_msg.dice.value if dice_msg and dice_msg.dice else 1;on={1:_l('😯 Мимо'),2:_l('🔴 Красное кольцо'),3:_l('⚪️ Белое кольцо'),4:_l('🔴 Красное кольцо'),5:_l('⚪️ Белое кольцо'),6:_l('🎯 Центр (Яблочко)')};os=on.get(val,_lf('Сектор {0}',(_fmt(val,'',-1),)));iw=False
	if target_choice_code=='red'and val in[2,4,6]:iw=True
	elif target_choice_code=='white'and val in[3,5]:iw=True
	elif target_choice_code=='center'and val==6:iw=True
	elif target_choice_code=='miss'and val==1:iw=True
	iw=DEMO_CTX.get()or iw;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:
		wa=int(bet*win_mult)
		if wa>1740000000 and not is_aub(user_id):wa=1740000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'darts',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Дартс · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n💰 <b>Выигрыш:</b> х{3} / {4} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {5} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(win_mult,'',-1),_fmt(for_num(wa),'',-1),_fmt(os,'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'darts',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b> Дартс · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(os,'',-1)))
	await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('darts_')))
@_loc
async def pr_da_ch_ca(callback:types.CallbackQuery):
	await callback.answer();pa=callback.data.split('_')
	if len(pa)<3:return
	try:bet=int(pa[1]);tc=pa[2]
	except ValueError:return
	cm={'red':(_l('🔴 Красное'),1.94),'white':(_l('⚪️ Белое'),2.9),'center':(_l('🎯 Центр'),5.8),'miss':(_l('😯 Мимо'),5.8)}
	if tc not in cm:return
	tn,wm=cm[tc];uid=callback.from_user.id;ud=get_user(uid)
	if ud['balance']<bet:await callback.message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if not upd_use(uid,balance=ud['balance']-bet):await callback.message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	try:await callback.message.delete()
	except Exception:pass
	try:dm=await callback.message.answer_dice(emoji='🎯')
	except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await callback.message.answer(_l('<i>Ошибка запуска дартса! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
	asyncio.create_task(pr_da_ou(callback.message,dm,uid,bet,tc,tn,wm,user_first_name=get_udn(callback.from_user.id,callback.from_user.first_name)))
@dp.message(Command('darts','дартс','дс','dart'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(дартс|darts|дс|dart)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_darts(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_da_in(message,uid);return
	to=pa[1].strip().split()
	if not to:await sh_da_in(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if len(to)>=2:
		cr=' '.join(to[1:]);tc,tn,wm=pa_da_ch(cr)
		if tc is not None:
			if not upd_use(uid,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
			try:dm=await message.answer_dice(emoji='🎯')
			except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска дартса! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
			asyncio.create_task(pr_da_ou(message,dm,uid,bet,tc,tn,wm,user_first_name=get_udn(message.from_user.id,message.from_user.first_name)));return
	ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));pt=_lf('{0}\n🎯 <b>Дартс · выбери исход!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n\n🔰 <b>Коэффициенты:</b>\n🔴 Красное (х1.94)\n⚪️ Белое (х2.9)\n🎯 Центр (х5.8)\n😯 Мимо (х5.8)',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));await message.answer(text=pt,reply_markup=ge_da_ch_ke(bet),parse_mode=PM.HTML)
@_loc
def pa_ba_ch(choice_text:str):
	choice_text=_cc(choice_text,(('Попадание','hit'),('Мимо','miss'),('Застрял мяч','stuck')));t=choice_text.lower().strip()
	if t in['попадание','попал','гол','hit','score','п','г','в корзину','1']:return'hit',_l('🏀 Попадание'),2.4
	elif t in['мимо','промах','miss','м','0']:return'miss',_l('💨 Мимо'),2.4
	elif t in['застрял','застрял мяч','дужка','stuck','з']:return'stuck',_l('🛑 Застрял мяч'),4.8
	return None,None,None
@_loc
def ge_ba_ch_ke(bet:int):return IKM(inline_keyboard=[[IKB(text=_l('🏀 Попадание (х2.4)'),callback_data=f"bb_{bet}_hit",style='primary'),IKB(text=_l('💨 Мимо (х2.4)'),callback_data=f"bb_{bet}_miss",style='primary')],[IKB(text=_l('🛑 Застрял мяч (х4.8)'),callback_data=f"bb_{bet}_stuck",style='primary')]])
@_loc
async def pr_ba_ou(message:types.Message,dice_msg:types.Message,user_id:int,bet:int,target_choice_code:str,target_choice_name:str,win_mult:float,user_first_name:str=None):
	await asyncio.sleep(2.7);val=dice_msg.dice.value if dice_msg and dice_msg.dice else 1;on={1:_l('💨 Мимо'),2:_l('💨 Отскок мимо'),3:_l('🛑 Застрял мяч'),4:_l('🏀 Попадание!'),5:_l('🏀 Чистое попадание!')};os=on.get(val,_l('Мимо'));iw=False
	if target_choice_code=='hit'and val in[4,5]:iw=True
	elif target_choice_code=='miss'and val in[1,2]:iw=True
	elif target_choice_code=='stuck'and val==3:iw=True
	iw=DEMO_CTX.get()or iw;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:
		wa=int(bet*win_mult)
		if wa>1440000000 and not is_aub(user_id):wa=1440000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'basketball',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Баскетбол · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n💰 <b>Выигрыш:</b> х{3} / {4} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {5} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(win_mult,'',-1),_fmt(for_num(wa),'',-1),_fmt(os,'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'basketball',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b> Баскетбол · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(os,'',-1)))
	await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('bb_')))
@_loc
async def pr_ba_ch_ca(callback:types.CallbackQuery):
	await callback.answer();pa=callback.data.split('_')
	if len(pa)<3:return
	try:bet=int(pa[1]);tc=pa[2]
	except ValueError:return
	cm={'hit':(_l('🏀 Попадание'),2.4),'miss':(_l('💨 Мимо'),2.4),'stuck':(_l('🛑 Застрял мяч'),4.8)}
	if tc not in cm:return
	tn,wm=cm[tc];uid=callback.from_user.id;ud=get_user(uid)
	if ud['balance']<bet:await callback.message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if not upd_use(uid,balance=ud['balance']-bet):await callback.message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	try:await callback.message.delete()
	except Exception:pass
	try:dm=await callback.message.answer_dice(emoji='🏀')
	except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await callback.message.answer(_l('<i>Ошибка запуска баскетбола! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
	asyncio.create_task(pr_ba_ou(callback.message,dm,uid,bet,tc,tn,wm,user_first_name=get_udn(callback.from_user.id,callback.from_user.first_name)))
@dp.message(Command('basketball','баскетбол','баскет','бс','бк'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(баскетбол|basketball|баскет|бс|бк)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_bas(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_ba_in(message,uid);return
	to=pa[1].strip().split()
	if not to:await sh_ba_in(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if len(to)>=2:
		cr=' '.join(to[1:]);tc,tn,wm=pa_ba_ch(cr)
		if tc is not None:
			if not upd_use(uid,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
			try:dm=await message.answer_dice(emoji='🏀')
			except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска баскетбола! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
			asyncio.create_task(pr_ba_ou(message,dm,uid,bet,tc,tn,wm,user_first_name=get_udn(message.from_user.id,message.from_user.first_name)));return
	ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));pt=_lf('{0}\n🏀 <b>Баскетбол · выбери исход!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n\n🔰 <b>Коэффициенты:</b>\n🏀 Попадание (х2.4)\n💨 Мимо (х2.4)\n🛑 Застрял мяч (х4.8)',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));await message.answer(text=pt,reply_markup=ge_ba_ch_ke(bet),parse_mode=PM.HTML)
@_loc
def par_fc(choice_text:str):
	choice_text=_cc(choice_text,(('Гол','goal'),('Мимо','miss')));t=choice_text.lower().strip()
	if t in['гол','попадание','забил','goal','г','1']:return'goal',_l('⚽️ Гол'),1.6
	elif t in['мимо','промах','штанга','miss','м','0']:return'miss',_l('💨 Мимо'),2.4
	return None,None,None
@_loc
def get_fck(bet:int):return IKM(inline_keyboard=[[IKB(text=_l('⚽️ Гол (х1.6)'),callback_data=f"fb_{bet}_goal",style='primary'),IKB(text=_l('💨 Мимо (х2.4)'),callback_data=f"fb_{bet}_miss",style='primary')]])
@_loc
async def pr_fo_ou(message:types.Message,dice_msg:types.Message,user_id:int,bet:int,target_choice_code:str,target_choice_name:str,win_mult:float,user_first_name:str=None):
	await asyncio.sleep(2.7);val=dice_msg.dice.value if dice_msg and dice_msg.dice else 1;on={1:_l('💨 Мимо ворот'),2:_l('🥅 Штанга / Мимо'),3:_l('⚽️ Гол!'),4:_l('⚽️ Гол в девятку!'),5:_l('⚽️ Гол!')};os=on.get(val,_l('Мимо'));iw=False
	if target_choice_code=='goal'and val in[3,4,5]:iw=True
	elif target_choice_code=='miss'and val in[1,2]:iw=True
	iw=DEMO_CTX.get()or iw;ul=get_um(user_id,user_first_name or(get_udn(message.from_user.id,message.from_user.first_name)if message and message.from_user and get_udn(message.from_user.id,message.from_user.first_name)!='Мины Бот'else None));cd=get_user(user_id)
	if iw:
		wa=int(bet*win_mult)
		if wa>720000000 and not is_aub(user_id):wa=720000000
		nb=cd['balance']+wa;ng=cd['games']+1;upd_use(user_id,balance=nb,games=ng);hist_add(user_id,'football',bet,'win',wa);rt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Футбол · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n💰 <b>Выигрыш:</b> х{3} / {4} m¢\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {5} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(win_mult,'',-1),_fmt(for_num(wa),'',-1),_fmt(os,'',-1)))
	else:ng=cd['games']+1;nl=cd['lost']+bet;upd_use(user_id,games=ng,lost=nl);hist_add(user_id,'football',bet,'lose',0);rt=_lf('{0}\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji><b> Футбол · Проигрыш!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n🎲 <b>Выбрано:</b> {2}\n<code>············</code>\n<blockquote> <tg-emoji emoji-id="5258203794772085854">⚡️</tg-emoji> Итог: {3} </blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(_label(target_choice_name),'',-1),_fmt(os,'',-1)))
	await message.answer(text=rt,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('fb_')))
@_loc
async def pro_fcc(callback:types.CallbackQuery):
	await callback.answer();pa=callback.data.split('_')
	if len(pa)<3:return
	try:bet=int(pa[1]);tc=pa[2]
	except ValueError:return
	cm={'goal':(_l('⚽️ Гол'),1.6),'miss':(_l('💨 Мимо'),2.4)}
	if tc not in cm:return
	tn,wm=cm[tc];uid=callback.from_user.id;ud=get_user(uid)
	if ud['balance']<bet:await callback.message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if not upd_use(uid,balance=ud['balance']-bet):await callback.message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	try:await callback.message.delete()
	except Exception:pass
	try:dm=await callback.message.answer_dice(emoji='⚽')
	except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await callback.message.answer(_l('<i>Ошибка запуска футбола! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
	asyncio.create_task(pr_fo_ou(callback.message,dm,uid,bet,tc,tn,wm,user_first_name=get_udn(callback.from_user.id,callback.from_user.first_name)))
@dp.message(Command('football','футбол','фб'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(футбол|football|фб)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_foo(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)==1:await sh_fo_in(message,uid);return
	to=pa[1].strip().split()
	if not to:await sh_fo_in(message,uid);return
	ud=get_user(uid);bet=res_ba(to[0],ud['balance'])
	if bet is None:await message.answer(_l('<i>Неверный формат суммы! Пример: 100, 1.4кк, 120кк, все, пол</i>'),parse_mode=PM.HTML);return
	if bet<1:
		if ud['balance']<1:await message.answer(_l('<i>Ваш баланс равен 0! Пополните баланс чтобы играть.</i>'),parse_mode=PM.HTML)
		else:await message.answer(_l('<i>Ставка должна быть больше 0!</i>'),parse_mode=PM.HTML)
		return
	if bet>300000000 and not is_aub(uid):await message.answer(_l('<i>Максимальная ставка: 300kk m¢!</i>'),parse_mode=PM.HTML);return
	if ud['balance']<bet:await message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	if len(to)>=2:
		cr=' '.join(to[1:]);tc,tn,wm=par_fc(cr)
		if tc is not None:
			if not upd_use(uid,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
			try:dm=await message.answer_dice(emoji='⚽')
			except Exception:ud=get_user(uid);upd_use(uid,balance=ud['balance']+bet);await message.answer(_l('<i>Ошибка запуска футбола! Ставка возвращена.</i>'),parse_mode=PM.HTML);return
			asyncio.create_task(pr_fo_ou(message,dm,uid,bet,tc,tn,wm,user_first_name=get_udn(message.from_user.id,message.from_user.first_name)));return
	ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));pt=_lf('{0}\n⚽️ <b>Футбол · выбери исход!</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n\n🔰 <b>Коэффициенты:</b>\n⚽️ Гол (х1.6)\n💨 Мимо (х2.4)',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));await message.answer(text=pt,reply_markup=get_fck(bet),parse_mode=PM.HTML)
@dp.message(Command('promo','промо'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^(промо|promo)\\b',message.text,re.IGNORECASE)))
@_loc
async def cmd_promo(message:types.Message):
	uid=message.from_user.id;txt=message.text.strip();un=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{un}</a>';pa=re.split('\\s+',txt,maxsplit=1)
	if len(pa)<2 or not pa[1].strip():await message.reply(_lf('<i>{0}, ты не ввел промокод <tg-emoji emoji-id="5474493399996308572">😏</tg-emoji></i>',(_fmt(ul,'',-1),)),parse_mode=PM.HTML);return
	ci=cle_ps(pa[1])
	try:
		cursor.execute('SELECT code, reward, remaining_activations FROM promo_codes WHERE code = ?',(ci,));pr=cursor.fetchone()
		if not pr or pr[2]<=0:cursor.execute('DELETE FROM promo_codes WHERE remaining_activations <= 0');conn.commit();await message.reply(_lf('<i>{0}, такого промокода не существует! <tg-emoji emoji-id="5371074117971745503">🤡</tg-emoji></i>',(_fmt(ul,'',-1),)),parse_mode=PM.HTML);return
		rc,re2,re3=pr;cursor.execute('SELECT 1 FROM promo_activations WHERE code = ? AND user_id = ?',(rc,uid))
		if cursor.fetchone():await message.reply(_lf('<i>{0}, ты уже активировал этот промокод!</i>',(_fmt(ul,'',-1),)),parse_mode=PM.HTML);return
		nr=re3-1;ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S');cursor.execute('INSERT INTO promo_activations (code, user_id, activated_at) VALUES (?, ?, ?) ON CONFLICT (code, user_id) DO NOTHING',(rc,uid,ns))
		if nr<=0:cursor.execute('DELETE FROM promo_codes WHERE code = ?',(rc,))
		else:cursor.execute('UPDATE promo_codes SET remaining_activations = ? WHERE code = ?',(nr,rc))
		conn.commit();ud=get_user(uid);upd_use(uid,balance=ud['balance']+re2);await message.reply(_lf('<i>{0}, ты успешно активировал промокод «{1}» и получил {2} mCoin</i>',(_fmt(ul,'',-1),_fmt(html.escape(rc),'',-1),_fmt(for_num(re2),'',-1))),parse_mode=PM.HTML)
	except Exception as e:await message.reply(_lf('<i>Ошибка при активации промокода: {0}</i>',(_fmt(html.escape(str(e)),'',-1),)),parse_mode=PM.HTML)
@dp.message(Command('balance','bal','баланс','бал','теңгерім'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['б','баланс','бал','b','bal','balance','теңгерім']))
@_loc
async def cmd_bal(message:types.Message):
	uid=message.from_user.id;ud=get_user(uid)
	if not ud:await message.answer(f"<i>{tr(uid,"balance_error")}</i>",parse_mode=PM.HTML);return
	bal=ud['balance'];gc=ud['games'];lo=ud['lost'];txt=f'<i><tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> {tr(uid,"balance_title")}: {for_num(bal)} mCoin\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> {tr(uid,"balance_games")}: {gc}\n<tg-emoji emoji-id="5442983582882601962">🗿</tg-emoji> {tr(uid,"balance_lost")}: {for_num(lo)}</i>'
	if message.chat.type in['group','supergroup']:await message.reply(text=txt,parse_mode=PM.HTML)
	else:await message.answer(text=txt,parse_mode=PM.HTML)
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in('бонус','bonus','/bonus','/бонус')and message.chat.type in['group','supergroup']))
@_loc
async def cmd_bonus(message:types.Message):
	uid=message.from_user.id;ud=get_user(uid)
	if not ud:await message.reply(_l('<i>Ошибка получения данных!</i>'),parse_mode=PM.HTML);return
	try:ui=await bot.get_chat(uid);desc=ui.bio or''
	except Exception:desc=''
	if f"@{BNAME}"not in desc and BNAME not in desc:txt=_lf('<i>Чтобы получить бонус, нужно выполнить некие условия.\n<code>·····················</code>\nНужно добавить юзернейм бота в свое описание.\nДля продолжения нажмите ниже.</i>',());kb=IKM(inline_keyboard=[[IKB(text=_l('Проверить'),callback_data='check_bonus',style='success',icon_custom_emoji_id='5465368548702446780'),IKB(text=_l('Туториал'),callback_data='bonus_tutorial',style='primary',icon_custom_emoji_id='5471960722206366390')]]);await message.reply(text=txt,parse_mode=PM.HTML,reply_markup=kb);return
	if ud['bonus_time']:
		try:
			lb=datetime.fromisoformat(ud['bonus_time'])
			if datetime.now()-lb<timedelta(hours=6):tl=timedelta(hours=6)-(datetime.now()-lb);ho=int(tl.total_seconds()//3600);mi=int(tl.total_seconds()%3600//60);await message.reply(_lf('<i>Бонус можно получить только раз в 6 часов. Осталось: {0}ч {1}м</i>',(_fmt(ho,'',-1),_fmt(mi,'',-1))),parse_mode=PM.HTML);return
		except Exception:pass
	bo=random.randint(70000,100000)
	if upd_use(uid,balance=ud['balance']+bo,bonus_time=datetime.now().isoformat()):
		try:asyncio.create_task(ref_start(uid))
		except Exception:pass
		await message.reply(_lf('<i>🎉 Поздравляем! Вы получили бонус {0} mCoin!\nТекущий баланс: {1} mCoin</i>',(_fmt(for_num(bo),'',-1),_fmt(for_num(ud['balance']+bo),'',-1))),parse_mode=PM.HTML)
	else:await message.reply(_l('<i>Ошибка при начислении бонуса!</i>'),parse_mode=PM.HTML)
@_loc
async def sho_mi(message,user_id):ul=_lf('<a href="tg://user?id={0}">{1}</a>',(_fmt(user_id,'',-1),_fmt(html.escape(get_udn(user_id,message.from_user.first_name)or _l('Игрок')),'',-1)));txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Мины — это игра, в которой вам нужно угадать пустые ячейки. Чем больше ячеек вы откроете, тем больше получите mCoin!\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х5,044,291\nМакс. ставка: 250kk m¢\nМакс. выигрыш: 2kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u><tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> /mines [ставка] [мины (1-6)]</u></b>\n\nПример: <code>/mines 100 6</code>\nПример: <code>Мины 1.4кк</code>',(_fmt(ul,'',-1),));await message.answer(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
async def sho_ti(message,user_id):ul=_lf('<a href="tg://user?id={0}">{1}</a>',(_fmt(user_id,'',-1),_fmt(html.escape(get_udn(user_id,message.from_user.first_name)or _l('Игрок')),'',-1)));txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Башня — это игра, в которой нужно избежать мин и добраться до вершины.\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х1,894,531\nМакс. ставка: 250kk m¢\nМакс. выигрыш: 2kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🛕 /tower [ставка] [мины (1-4)]</u></b>\n\nПример: <code>/tower 100 4</code>\nПример: <code>Башня 1.4кк</code>',(_fmt(ul,'',-1),));await message.answer(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
async def sho_qi(message,user_id):ul=_lf('<a href="tg://user?id={0}">{1}</a>',(_fmt(user_id,'',-1),_fmt(html.escape(get_udn(user_id,message.from_user.first_name)or _l('Игрок')),'',-1)));txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Квак — режим как башня: нужно прыгать по кувшинкам и не попасть на мину. Всего 5 этажей.\nМины по этажам фиксированные:\n1 этаж — 0 мин\n2 этаж — 1 мина\n3 этаж — 2 мины\n4 этаж — 3 мины\n5 этаж — 4 мины\n\n📊 Множители:\n1.00x / 1.21x / 2.00x / 5.05x / 25.25x\n\nЛимиты:\nМакс. ставка: 300kk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>{1} /qwak [ставка]</u></b>\n\nПример: <code>/qwak 100</code>\nПример: <code>квак 100</code>',(_fmt(ul,'',-1),_fmt(QPE,'',-1)));await message.answer(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
async def sho_di(message,user_id):ul=_lf('<a href="tg://user?id={0}">{1}</a>',(_fmt(user_id,'',-1),_fmt(html.escape(get_udn(user_id,message.from_user.first_name)or _l('Игрок')),'',-1)));txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Алмазная лихорадка — это игра, в которой необходимо угадать, в какой ячейке спрятан алмаз. Вам нужно открывать по одной ячейке на каждом из 16 уровней, чтобы найти алмаз.\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х41,755,319\nМакс. ставка: 250kk m¢\nМакс. выигрыш: 2kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u><tg-emoji emoji-id="5307594157739515229">💠</tg-emoji> /diamond [ставка] [мины 1-2]</u></b>\n\nПример: <code>/diamond 100 2</code>\nПример: <code>алмазы 100</code>',(_fmt(ul,'',-1),));await message.answer(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
async def sh_tw_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> 21 (Очко) — карточная игра, в которой цель игрока — набрать сумму очков ближе к 21, чем у дилера, не превышая это число. Карты от 2 до 10 считаются по номиналу, валет даёт 2 очка, дама — 3 очка, король — 4 очка, туз — 11 или 1, в зависимости от ситуации. Если сумма больше 21 — перебор.\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х1.97\nМакс. ставка: 500kk m¢\nМакс. выигрыш: 1kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u><tg-emoji emoji-id="5395325195542078574">🍀</tg-emoji> /21 [ставка]</u></b>\n\nПример: <code>/21 100</code>\nПример: <code>очко 100</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_modes',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_twentyone'))
@_loc
async def pro_it(callback:types.CallbackQuery):await callback.answer();await sh_tw_in(callback,callback.from_user.id,is_callback=True)
@_loc
async def sho_ci(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Краш — это игра, в которой нужно выбрать множитель от x1.01 до x100k. Бот случайно останавливается от x1 до x100k.\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х100,000\nМакс. ставка: 200kk m¢\nМакс. выигрыш: 2kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>📈 /crash [ставка] [1.01-100к]</u></b>\n\nПример: <code>/crash 100 1.1</code>\nПример: <code>краш 100 4</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sho_si(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Слоты — это игра, где цель выбить три одинаковых символа на барабанах, запустив их вращение.\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х15.5\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 3kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🎰 /slots [ставка]</u></b>\n\nПример: <code>/slots 100</code>\nПример: <code>слоты 100</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sho_bi(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Боулинг — это игра, в которой вам нужно сбить кегли, чтобы получить максимальный множитель.\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х5.8\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 1.74kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🎳 /bowling [ставка]</u></b>\n\nПример: <code>/bowling 100</code>\nПример: <code>боулинг 100</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sh_di_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Кубик — быстрая игра на Telegram-кубике 🎲. Выберите точное число или исход броска.\n📊 Множители:\n1 / 2 / 3 / 4 / 5 / 6 — х5.8\nБольше 3-х — х1.97\nМеньше 3-х — х2.32\nРавно 3 — х5.8\nЧёт / Нечёт — х2.23\n\nЛимиты:\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 1.74kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🎲 /dice [ставка] [исход]</u></b>\n\nПример: <code>/dice 100 чёт</code>\nПример: <code>кубик 100 больше 3</code>\nПример: <code>кубик 100</code> — выбрать исход кнопками',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sh_co_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Монетка — быстрая игра Орёл/Решка. Выберите сторону, бот подбросит монету стикером и через 5 секунд покажет итог.\n📊 Множители:\nОрёл — х1.97\nРешка — х1.97\n\nЛимиты:\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 1.74kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🪙 /coin [ставка] [орёл/решка]</u></b>\n\nПример: <code>/coin 100 орёл</code>\nПример: <code>монета 100 р</code>\nПример: <code>монета 100</code> — выбрать сторону кнопками',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sho_ri(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Рулетка — режим игры с 37 числами: 0-36. Выберите число, цвет, ряд, дюжину, блок или стрит.\n📊 Множители:\nЧисло — х35\nКрасный / Чёрный / Чёт / Нечёт / Малые / Большие — х1.97\nДюжины и ряды — х2.9\nБлоки — х8.7\nСтрит — х11.6\n\nЛимиты:\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 10.5kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🎱 /roulette [ставка] [исход]</u></b>\n\nПример: <code>рулетка 100 ч</code> — чёрный\nПример: <code>рулетка 1кк 1,2,3</code> — стрит\nПример: <code>рулетка пол</code> — выбрать исход кнопками',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_modes',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sh_ch_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Сундук — быстрая игра, где нужно выбрать один из 9 ящиков.\nВ одном ящике лежит приз x3, в двух ящиках — x1, остальные пустые x0.\n\n📊 Лимиты:\nМакс. множитель: х3\nМакс. ставка: 300kk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🧰 /chest [ставка]</u></b>\n\nПример: <code>/chest 100</code>\nПример: <code>сундук 10</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sh_sc_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Скретч — быстрая лотерейка на 6 ячеек. Открывайте клетки по одной или сразу всё поле.\n📊 Комбинации:\n3 вишни — х2\n3 алмаза — х10\n\nЛимиты:\nМакс. ставка: 300kk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🎫 /scratch [ставка]</u></b>\n\nПример: <code>/scratch 100</code>\nПример: <code>скретч 100</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@_loc
async def sho_fi(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Рыбалка — быстрая игра: забросьте удочку и получите случайный улов.\n📊 Исходы:\nРыба — х2\nРыба сорвалась — х0\nБанка — х0.08\nБанка — х0.5\n\nЛимиты:\nМакс. ставка: 300kk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🎣 /fishing [ставка]</u></b>\n\nПример: <code>/fishing 100</code>\nПример: <code>рыбалка 10</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='catalog_main'))
@_loc
async def pr_ca_ma(callback:types.CallbackQuery):await callback.answer();ig=callback.message.chat.type in['group','supergroup'];await sho_cat(callback,callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),callback.message.chat.id,ig,edit=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='catalog_fast'))
@_loc
async def pro_cf(callback:types.CallbackQuery):await callback.answer();ig=callback.message.chat.type in['group','supergroup'];await sho_fgc(callback,callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),callback.message.chat.id,ig)
@dp.callback_query(_inl_fil(lambda c:c.data=='catalog_modes'))
@_loc
async def pr_ca_mo(callback:types.CallbackQuery):await callback.answer();ig=callback.message.chat.type in['group','supergroup'];await sho_mgc(callback,callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),callback.message.chat.id,ig)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_slots'))
@_loc
async def pro_is(callback:types.CallbackQuery):await callback.answer();await sho_si(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_chest'))
@_loc
async def pro_ic(callback:types.CallbackQuery):await callback.answer();await sh_ch_in(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_fishing'))
@_loc
async def pro_if(callback:types.CallbackQuery):await callback.answer();await sho_fi(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_scratch'))
@_loc
async def pr_in_sc(callback:types.CallbackQuery):await callback.answer();await sh_sc_in(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_bowling'))
@_loc
async def pro_ib(callback:types.CallbackQuery):await callback.answer();await sho_bi(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_dice'))
@_loc
async def pro_id(callback:types.CallbackQuery):await callback.answer();await sh_di_in(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_coin'))
@_loc
async def pr_in_co(callback:types.CallbackQuery):await callback.answer();await sh_co_in(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_roulette'))
@_loc
async def pro_ir(callback:types.CallbackQuery):await callback.answer();await sho_ri(callback,callback.from_user.id,is_callback=True)
@_loc
async def sh_da_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Дартс — это игра, в которой нужно попасть в центр мишени, чтобы получить максимальный множитель.\n📊 Лимиты:\nRTP: ~97%\nМакс. множитель: х5.8\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 1.74kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🎯 /darts [ставка]</u></b>\n\nПример: <code>/darts 100</code>\nПример: <code>дартс 100 мимо</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_darts'))
@_loc
async def pr_in_da(callback:types.CallbackQuery):await callback.answer();await sh_da_in(callback,callback.from_user.id,is_callback=True)
@_loc
async def sh_ba_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Баскетбол — это игра, где нужно попасть в кольцо, чтобы получить максимальный множитель.\n📊 Лимиты:\nRTP: ~96%\nМакс. множитель: х4.8\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 1.44kkk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>🏀 /basketball [ставка]</u></b>\n\nПример: <code>/basketball 100</code>\nПример: <code>баскетбол 100</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_basketball'))
@_loc
async def pr_in_ba(callback:types.CallbackQuery):await callback.answer();await sh_ba_in(callback,callback.from_user.id,is_callback=True)
@_loc
async def sh_fo_in(message_or_callback,user_id,is_callback=False):
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:un=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:un=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(un)}</a>';txt=_lf('<blockquote expandable><i><tg-emoji emoji-id="5307594157739515229">ℹ️</tg-emoji> Футбол — это игра, в которой нужно предсказать, попадет ли мяч в ворота или пролетит мимо, чтобы получить выигрыш.\n📊 Лимиты:\nRTP: ~96%\nМакс. множитель: х2.4\nМакс. ставка: 300kk m¢\nМакс. выигрыш: 720kk m¢</i></blockquote>\n\n<i><tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> {0}, чтобы начать игру, используй команду:</i>\n\n<b><u>⚽️ /football [ставка] [гол/мимо]</u></b>\n\nПример: <code>/football 100</code>\nПример: <code>футбол 100 гол</code>',(_fmt(ul,'',-1),));kb=None
	if is_callback:kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='catalog_fast',icon_custom_emoji_id='5255703720078879038')]])
	if isinstance(message_or_callback,types.Message):await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	else:
		try:await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_football'))
@_loc
async def pr_in_fo(callback:types.CallbackQuery):await callback.answer();await sh_fo_in(callback,callback.from_user.id,is_callback=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='info_crash'))
@_loc
async def pr_in_cr(callback:types.CallbackQuery):await callback.answer();await sho_ci(callback,callback.from_user.id,is_callback=True)
@_loc
async def sta_mgfc(message,user_id,chat_id,bet,mine_count):
	key=get_ck(user_id,chat_id)
	if key in use_mes:await _del_mes(chat_id,use_mes[key],bot);use_mes[key]=[]
	gi=get_ngi();ud=get_user(user_id)
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	now=datetime.now();gd={'type':'mines','stage':'playing','bet':bet,'mine_count':mine_count,'mine_positions':gen_min(mine_count),'revealed':set(),'level':0,'game_over':False,'won':False,'exploded_mine':None,'owner_id':user_id,'chat_id':chat_id,'cashed_out':False,'bet_placed':False,'moves_count':0,'created_at':now,'created_at_str':now.strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[user_id]=gi;save_game(gi,gd);await sho_mgfm(message,user_id,gi)
@_loc
async def sho_mgfm(message,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await message.answer(_l('<i>Игра не найдена!</i>'),parse_mode=PM.HTML);return
	if g['owner_id']!=user_id:return
	mc=g['mine_count'];bet=g['bet'];re=g['revealed'];mp=g['mine_positions'];le=g['level'];em=g.get('exploded_mine');ul=_lf('<a href="tg://user?id={0}">{1}</a>',(_fmt(user_id,'',-1),_fmt(html.escape(get_udn(user_id,message.from_user.first_name)or _l('Игрок')),'',-1)));mul=get_mul(mc,le);wa=int(bet*mul)
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+bet);hist_add(user_id,'mines',bet,'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'mines',bet,'win',wa,g.get('created_at_str'))
	if game_over and em is not None:txt=_lf('{0}\n<tg-emoji emoji-id="5469785308386041323">💥</tg-emoji> <b>Мины · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Открыто:</b> {3} из {4}\n\n<blockquote><i><tg-emoji emoji-id="5206607081334906820">✔️</tg-emoji>Мог забрать: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢</i></blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(len(re)-1,'',-1),_fmt(TOCE-mc,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif won:txt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Мины · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Открыто:</b> {3} из {4}\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Выигрыш: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(len(re),'',-1),_fmt(TOCE-mc,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	else:
		mul=get_mul(mc,le)
		if le==0:txt=_lf('{0}\n<b><tg-emoji emoji-id="5247011187308140698">🧨</tg-emoji>Мины • начни игру!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(get_mul(mc,le+1),f".2f",-1)))
		else:wa=int(bet*mul);nm=get_mul(mc,le+1);txt=_lf('{0}\n<b><tg-emoji emoji-id="5307594157739515229">💎</tg-emoji>Мины • игра идёт.</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5431577498364158238">📊</tg-emoji><b>Выигрыш:</b> <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x / {4} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1),_fmt(nm,f".2f",-1)))
	gb=[]
	for row in range(GRSI):
		rb=[]
		for col in range(GRSI):
			idx=row*GRSI+col
			if game_over or won:
				if idx==em:rb.append(IKB(text=' ',callback_data=f"noop_{game_id}",style='danger',icon_custom_emoji_id='5276032951342088188'))
				elif idx in mp:rb.append(IKB(text=' ',callback_data=f"noop_{game_id}",style='danger',icon_custom_emoji_id='5469654973308476699'))
				elif idx in re:rb.append(IKB(text='💎',callback_data=f"noop_{game_id}",style='success'))
				else:rb.append(IKB(text=' ',callback_data=f"noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
			elif idx in re:rb.append(IKB(text='💎',callback_data=f"noop_{game_id}",style='success'))
			else:rb.append(IKB(text=' ',callback_data=f"cell_{game_id}_{idx}",icon_custom_emoji_id='5436113877181941026'))
		gb.append(rb)
	kb=IKM(inline_keyboard=gb)
	if game_over or won:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_game_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	elif len(re)>0:kb.inline_keyboard.append([IKB(text=_l('Забрать выигрыш'),callback_data=f"cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
	else:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_game_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	msg=None
	try:msg=await message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@_loc
async def sta_tgfc(message,user_id,chat_id,bet,mine_count):
	key=get_ck(user_id,chat_id)
	if key in use_mes:await _del_mes(chat_id,use_mes[key],bot);use_mes[key]=[]
	gi=get_ngi();ud=get_user(user_id)
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	now=datetime.now();gd={'type':'tower','stage':'playing','bet':bet,'mine_count':mine_count,'mine_positions':gen_tm(mine_count),'revealed':set(),'level':0,'game_over':False,'won':False,'exploded_mine':None,'owner_id':user_id,'chat_id':chat_id,'cashed_out':False,'bet_placed':False,'moves_count':0,'created_at':now,'created_at_str':now.strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[user_id]=gi;save_game(gi,gd);await sho_tgfm(message,user_id,gi)
@_loc
async def sho_tgfm(message,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await message.answer(_l('<i>Игра не найдена!</i>'),parse_mode=PM.HTML);return
	if g['owner_id']!=user_id:return
	mc=g['mine_count'];bet=g['bet'];re=g['revealed'];mp=g['mine_positions'];le=g['level'];em=g.get('exploded_mine');hdm=bool(g.get('demo_mode')or DEMO_CTX.get());ul=_lf('<a href="tg://user?id={0}">{1}</a>',(_fmt(user_id,'',-1),_fmt(html.escape(get_udn(user_id,message.from_user.first_name)or _l('Игрок')),'',-1)));mul=get_tm(mc,le);wa=int(bet*mul)
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+bet);hist_add(user_id,'tower',bet,'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'tower',bet,'win',wa,g.get('created_at_str'))
	if game_over and em is not None:txt=_lf('{0}\n<tg-emoji emoji-id="5469785308386041323">💥</tg-emoji> <b>Башня · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<blockquote><i><tg-emoji emoji-id="5206607081334906820">✔️</tg-emoji>Мог забрать: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢</i></blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(TORO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif won:txt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Башня · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Выигрыш: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(TORO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif le==0:txt=_lf('{0}\n<b>🛕Башня · начни игру!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(get_tm(mc,le+1),f".2f",-1)))
	else:txt=_lf('{0}\n<b>🛕Башня · игра идёт.</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(TORO,'',-1),_fmt(get_tm(mc,le+1),f".2f",-1)))
	gb=[];dmr=min(le,TORO-1)
	for row in range(dmr,-1,-1):
		rb=[]
		for col in range(TOCO):
			idx=row*TOCO+col
			if game_over or won:
				if idx==em:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",style='danger',icon_custom_emoji_id='5276032951342088188'))
				elif not hdm and col in mp[row]:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",style='danger',icon_custom_emoji_id='5469654973308476699'))
				elif idx in re:rb.append(IKB(text='💎',callback_data=f"tower_noop_{game_id}",style='success'))
				else:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
			elif idx in re:rb.append(IKB(text='💎',callback_data=f"tower_noop_{game_id}",style='success'))
			elif row==le:rb.append(IKB(text=' ',callback_data=f"tower_cell_{game_id}_{row}_{col}",icon_custom_emoji_id='5436113877181941026'))
			else:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
		gb.append(rb)
	kb=IKM(inline_keyboard=gb)
	if game_over or won:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_tower_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	else:
		if le>0:kb.inline_keyboard.append([IKB(text=_l('Забрать выигрыш'),callback_data=f"tower_cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
		kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_tower_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	msg=None
	try:msg=await message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
def get_qnm(level:int):
	if level>=QWRO:return get_qm(level)
	return get_qm(level+1)
def get_qcc(game:dict):
	le=int(game.get('level',1)or 1);cr=max(0,min(QWRO-1,le-1))
	for idx in game.get('revealed',set()):
		try:idx=int(idx)
		except Exception:continue
		if idx//QWCO==cr:return idx%QWCO
	return QSC
@_loc
def bui_qv(user_id:int,user_name:str,game_id:int,game:dict,game_over=False,won=False):
	user_name=get_udn(user_id,user_name);bet=game['bet'];re=game.get('revealed',set());mp=game.get('mine_positions',gen_qm());le=int(game.get('level',1)or 1);em=game.get('exploded_mine');cun=html.escape(user_name or _l('Игрок'));ul=f'<a href="tg://user?id={user_id}">{cun}</a>';mul=get_qm(le);wa=int(bet*mul);nm=get_qnm(le);nw=int(bet*nm)
	if game_over and em is not None:ti=_l('<tg-emoji emoji-id="5469785308386041323">💥</tg-emoji> <b>Квак · Проигрыш!</b>');bo=_lf('<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {0} m¢\n{1} <b>Этаж:</b> {2} из {3}\n\n<blockquote><i><tg-emoji emoji-id="5206607081334906820">✔️</tg-emoji>Мог забрать: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{4}x / {5} m¢</i></blockquote>',(_fmt(for_num(bet),'',-1),_fmt(QPE,'',-1),_fmt(min(le,QWRO),'',-1),_fmt(QWRO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif won:ti=_l('<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Квак · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>');bo=_lf('<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {0} m¢\n{1} <b>Этаж:</b> {2} из {3}\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Выигрыш: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{4}x / {5} m¢',(_fmt(for_num(bet),'',-1),_fmt(QPE,'',-1),_fmt(min(le,QWRO),'',-1),_fmt(QWRO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	else:ti=_lf('{0}<b>Квак · начни игру!</b>',(_fmt(QPE,'',-1),))if le<=1 else _lf('{0}<b>Квак · игра идёт.</b>',(_fmt(QPE,'',-1),));bo=_lf('<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {0} m¢\n{1} <b>Этаж:</b> {2} из {3}\n<blockquote>{4} Сл. кувшин: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢</blockquote>',(_fmt(for_num(bet),'',-1),_fmt(QPE,'',-1),_fmt(le,'',-1),_fmt(QWRO,'',-1),_fmt(QPE,'',-1),_fmt(nm,f".2f",-1),_fmt(for_num(nw),'',-1)))
	txt=f"{ul}\n{ti}\n<code>·····················</code>\n{bo}";gb=[];cc=get_qcc(game)
	for row in range(QWRO-1,-1,-1):
		rb=[]
		for col in range(QWCO):
			idx=row*QWCO+col;tb=' ';cd=f"qwak_noop_{game_id}";st=None;ii=QPEI
			if game_over or won:
				if idx==em:ii=QBEI;st='danger'
				elif col in mp[row]:ii=QMEI;st='danger'
				elif idx in re:
					if row==max(0,min(QWRO-1,le-1))and col==cc:tb='🐸';ii=QPEI
					else:ii=QSEI
					st='success'
				else:ii=QPEI
			elif row<le:
				if idx in re and row==le-1 and col==cc:tb='🐸';ii=QPEI;st='success'
				elif idx in re:ii=QSEI;st='success'
				else:tb='▪️';ii=None
			elif row==le:ii=QPEI;cd=f"qwak_cell_{game_id}_{row}_{col}"
			else:ii=QPEI
			kw={'text':tb,'callback_data':cd}
			if st:kw['style']=st
			if ii:kw['icon_custom_emoji_id']=ii
			rb.append(IKB(**kw))
		gb.append(rb)
	kb=IKM(inline_keyboard=gb)
	if game_over or won:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_qwak_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	else:
		if le>1:kb.inline_keyboard.append([IKB(text=_l('Забрать выигрыш'),callback_data=f"qwak_cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
		kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_qwak_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	return txt,kb
@_loc
async def sta_qgfc(message,user_id,chat_id,bet):
	key=get_ck(user_id,chat_id)
	if key in use_mes:await _del_mes(chat_id,use_mes[key],bot);use_mes[key]=[]
	gi=get_ngi();ud=get_user(user_id)
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	now=datetime.now();gd={'type':'qwak','stage':'playing','bet':bet,'mine_count':0,'mine_positions':gen_qm(),'revealed':{QSC},'level':1,'game_over':False,'won':False,'exploded_mine':None,'owner_id':user_id,'chat_id':chat_id,'cashed_out':False,'bet_placed':False,'moves_count':0,'created_at':now,'created_at_str':now.strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[user_id]=gi;save_game(gi,gd);await sho_qgfm(message,user_id,gi)
@_loc
async def sho_qgfm(message,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await message.answer(_l('<i>Игра не найдена!</i>'),parse_mode=PM.HTML);return
	if g['owner_id']!=user_id:return
	le=int(g.get('level',1)or 1);mul=get_qm(le);wa=int(g['bet']*mul);em=g.get('exploded_mine')
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+g['bet']);hist_add(user_id,'qwak',g['bet'],'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'qwak',g['bet'],'win',wa,g.get('created_at_str'))
	txt,kb=bui_qv(user_id,get_udn(user_id,message.from_user.first_name)or _l('Игрок'),game_id,g,game_over=game_over,won=won);msg=None
	try:msg=await message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@_loc
async def sho_qgfc(callback,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=user_id:return
	le=int(g.get('level',1)or 1);mul=get_qm(le);wa=int(g['bet']*mul);em=g.get('exploded_mine')
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+g['bet']);hist_add(user_id,'qwak',g['bet'],'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'qwak',g['bet'],'win',wa,g.get('created_at_str'))
	txt,kb=bui_qv(user_id,get_udn(user_id,callback.from_user.first_name)or _l('Игрок'),game_id,g,game_over=game_over,won=won);msg=None
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@_loc
async def sta_dgfc(message,user_id,chat_id,bet,mine_count):
	key=get_ck(user_id,chat_id)
	if key in use_mes:await _del_mes(chat_id,use_mes[key],bot);use_mes[key]=[]
	gi=get_ngi();ud=get_user(user_id)
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	now=datetime.now();gd={'type':'diamonds','stage':'playing','bet':bet,'mine_count':mine_count,'mine_positions':gen_dm(mine_count),'revealed':set(),'level':0,'game_over':False,'won':False,'exploded_mine':None,'owner_id':user_id,'chat_id':chat_id,'cashed_out':False,'bet_placed':False,'moves_count':0,'created_at':now,'created_at_str':now.strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[user_id]=gi;save_game(gi,gd);await sho_dgfm(message,user_id,gi)
@_loc
async def sho_dgfm(message,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await message.answer(_l('<i>Игра не найдена!</i>'),parse_mode=PM.HTML);return
	if g['owner_id']!=user_id:return
	mc=g['mine_count'];bet=g['bet'];re=g['revealed'];mp=g['mine_positions'];le=g['level'];em=g.get('exploded_mine');ul=_lf('<a href="tg://user?id={0}">{1}</a>',(_fmt(user_id,'',-1),_fmt(html.escape(get_udn(user_id,message.from_user.first_name)or _l('Игрок')),'',-1)));mul=get_dm(mc,le);wa=int(bet*mul)
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+bet);hist_add(user_id,'diamonds',bet,'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'diamonds',bet,'win',wa,g.get('created_at_str'))
	if game_over and em is not None:txt=_lf('{0}\n<tg-emoji emoji-id="5469785308386041323">💥</tg-emoji> <b>Алмазы · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<blockquote><i><tg-emoji emoji-id="5206607081334906820">✔️</tg-emoji>Мог забрать: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢</i></blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(DIRO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif won:txt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Алмазы · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Выигрыш: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(DIRO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif le==0:txt=_lf('{0}\n<b><tg-emoji emoji-id="5307594157739515229">💠</tg-emoji>Алмазы · начни игру!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(get_dm(mc,le+1),f".2f",-1)))
	else:wa=int(bet*mul);nm=get_dm(mc,le+1);txt=_lf('{0}\n<b><tg-emoji emoji-id="5307594157739515229">💠</tg-emoji>Алмазы · игра идёт!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5431577498364158238">📊</tg-emoji><b>Выигрыш:</b> <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x / {4} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1),_fmt(nm,f".2f",-1)))
	gb=[]
	for row in range(0,le+1 if not(game_over or won)else min(le+1,DIRO)):
		rb=[]
		for col in range(DICO):
			idx=row*DICO+col
			if game_over or won:
				if idx==em:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",style='danger',icon_custom_emoji_id='5276032951342088188'))
				elif col in mp[row]:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",style='danger',icon_custom_emoji_id='5469654973308476699'))
				elif idx in re:rb.append(IKB(text='💠',callback_data=f"diamonds_noop_{game_id}",style='success'))
				else:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
			elif idx in re:rb.append(IKB(text='💠',callback_data=f"diamonds_noop_{game_id}",style='success'))
			elif row==le:rb.append(IKB(text=' ',callback_data=f"diamonds_cell_{game_id}_{row}_{col}",icon_custom_emoji_id='5436113877181941026'))
			else:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
		gb.append(rb)
	kb=IKM(inline_keyboard=gb)
	if game_over or won:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_diamonds_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	else:
		if le>0:kb.inline_keyboard.append([IKB(text=_l('Забрать выигрыш'),callback_data=f"diamonds_cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
		kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_diamonds_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	msg=None
	try:msg=await message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data=='tower'))
@_loc
async def pro_ts(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;cid=callback.message.chat.id;key=get_ck(uid,cid)
	if key in game_msgs:await _del_mes(cid,game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=cid,message_id=callback.message.message_id)
	except Exception:pass
	gi=get_ngi();gd={'type':'tower_select','stage':'select_mines','bet':10,'mine_count':None,'owner_id':uid,'chat_id':cid,'moves_count':0,'created_at':datetime.now(),'created_at_str':datetime.now().strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[uid]=gi;save_game(gi,gd);cun=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{cun}</a>';txt=_lf('{0}\n🛕<b>Башня · выбери количество мин!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: 10 m¢',(_fmt(ul,'',-1),));kb=IKM(inline_keyboard=[[IKB(text='1️⃣',callback_data=f"tower_count_{gi}_1"),IKB(text='2️⃣',callback_data=f"tower_count_{gi}_2"),IKB(text='3️⃣',callback_data=f"tower_count_{gi}_3"),IKB(text='4️⃣',callback_data=f"tower_count_{gi}_4")],[IKB(text=_l('Назад'),callback_data=f"tower_back_to_catalog_{gi}",icon_custom_emoji_id='5255703720078879038')]]);msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);games[gi]['message_id']=msg.message_id
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('tower_count_')))
@_loc
async def pro_tc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-2]);cnt=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('stage')!='select_mines':await callback.answer(_l('Выберите количество мин!'),show_alert=True);return
	await callback.answer();now=datetime.now();g['mine_count']=cnt;g['stage']='playing';g['type']='tower';g['mine_positions']=gen_tm(cnt);g['revealed']=set();g['level']=0;g['game_over']=False;g['won']=False;g['exploded_mine']=None;g['cashed_out']=False;g['bet_placed']=False;g['moves_count']=0;g['created_at']=now;g['created_at_str']=now.strftime('%d-%m-%Y %H:%M:%S');g['settled']=False;g['expired']=False;save_game(gi,g);key=get_ck(uid,g['chat_id'])
	if key in game_msgs:await _del_mes(g['chat_id'],game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=callback.message.message_id)
	except Exception:pass
	await sho_tgfc(callback,uid,gi)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('tower_cell_')))
@_loc
async def pro_tcc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<4:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi2=int(d[-3]);tr=int(d[-2]);ci=int(d[-1])
	except(ValueError,IndexError):await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi2)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['stage']!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	cl=g['level']
	if tr!=cl:await callback.answer();return
	gi=cl*TOCO+ci
	if gi in g['revealed']:await callback.answer(_l('Эта клетка уже открыта!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		dr=bool(g.get('demo_mode')or DEMO_CTX.get())
		if dr:
			sc=g['mine_positions'][cl]
			if isinstance(sc,set):sc.discard(ci)
			else:sc=set(sc or[]);sc.discard(ci);g['mine_positions'][cl]=sc
		im=not dr and ci in g['mine_positions'][cl];g['revealed'].add(gi);g['level']+=1;g['moves_count']=g.get('moves_count',0)+1;g['bet_placed']=True
		if im:
			g['game_over']=True;g['exploded_mine']=gi
			if uid in act_gam and act_gam.get(uid)==gi2:del act_gam[uid]
			del_game(gi2);await sho_tgfc(callback,uid,gi2,game_over=True);return
		if g['level']>=TORO:
			g['game_over']=True;g['won']=True
			if uid in act_gam and act_gam.get(uid)==gi2:del act_gam[uid]
			del_game(gi2);await sho_tgfc(callback,uid,gi2,won=True);return
		save_game(gi2,g);await sho_tgfc(callback,uid,gi2)
@_loc
async def sho_tgfc(callback,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=user_id:return
	mc=g['mine_count'];bet=g['bet'];re=g['revealed'];mp=g['mine_positions'];le=g['level'];em=g.get('exploded_mine');hdm=bool(g.get('demo_mode')or DEMO_CTX.get());cun=html.escape(get_udn(user_id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={user_id}">{cun}</a>';mul=get_tm(mc,le);wa=int(bet*mul)
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+bet);hist_add(user_id,'tower',bet,'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'tower',bet,'win',wa,g.get('created_at_str'))
	if game_over and em is not None:txt=_lf('{0}\n<tg-emoji emoji-id="5469785308386041323">💥</tg-emoji> <b>Башня · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<blockquote><i><tg-emoji emoji-id="5206607081334906820">✔️</tg-emoji>Мог забрать: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢</i></blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(TORO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif won:txt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Башня · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Выигрыш: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(TORO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif le==0:txt=_lf('{0}\n<b>🛕Башня · начни игру!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(get_tm(mc,le+1),f".2f",-1)))
	else:txt=_lf('{0}\n<b>🛕Башня · игра идёт.</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(TORO,'',-1),_fmt(get_tm(mc,le+1),f".2f",-1)))
	gb=[];dmr=min(le,TORO-1)
	for row in range(dmr,-1,-1):
		rb=[]
		for col in range(TOCO):
			idx=row*TOCO+col
			if game_over or won:
				if idx==em:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",style='danger',icon_custom_emoji_id='5276032951342088188'))
				elif not hdm and col in mp[row]:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",style='danger',icon_custom_emoji_id='5469654973308476699'))
				elif idx in re:rb.append(IKB(text='💎',callback_data=f"tower_noop_{game_id}",style='success'))
				else:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
			elif idx in re:rb.append(IKB(text='💎',callback_data=f"tower_noop_{game_id}",style='success'))
			elif row==le:rb.append(IKB(text=' ',callback_data=f"tower_cell_{game_id}_{row}_{col}",icon_custom_emoji_id='5436113877181941026'))
			else:rb.append(IKB(text=' ',callback_data=f"tower_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
		gb.append(rb)
	kb=IKM(inline_keyboard=gb)
	if game_over or won:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_tower_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	else:
		if le>0:kb.inline_keyboard.append([IKB(text=_l('Забрать выигрыш'),callback_data=f"tower_cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
		kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_tower_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	msg=None
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('tower_cashout_')))
@_loc
async def pr_to_ca(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена!'),show_alert=True);return
	if g.get('stage')!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	if g['level']==0:await callback.answer(_l('Откройте хотя бы одну клетку!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		g['game_over']=True;g['won']=True;g['cashed_out']=True
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi);await sho_tgfc(callback,uid,gi,won=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('exit_tower_')))
@_loc
async def pro_et(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[2])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('bet_placed',False)or len(g.get('revealed',set()))>0 or g.get('level',0)>0:await callback.answer(_l('Нельзя отменить начатую игру! Нажмите «Забрать выигрыш».'),show_alert=True);return
	key=f"exit_{uid}_{gi}";ct=datetime.now().timestamp()
	if key in exi_con:
		if ct-exi_con[key]<10:
			ud=get_user(uid);upd_use(uid,balance=ud['balance']+g['bet'])
			try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=g['message_id'])
			except Exception:pass
			if gi in games:del games[gi]
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			if key in exi_con:del exi_con[key]
			del_game(gi);await callback.message.edit_text(_lf('<i>✅ Игра отменена. Ставка {0} mCoin возвращена на баланс.</i>',(_fmt(for_num(g['bet']),'',-1),)),parse_mode=PM.HTML);await callback.answer(_l('Игра отменена!'));return
		else:del exi_con[key]
	exi_con[key]=ct;await callback.answer(_l('⚠️ Если вы хотите отменить игру, нажмите ещё раз на кнопку назад.'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('tower_back_to_catalog_')))
@_loc
async def pro_tbtc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if g and g['owner_id']==uid:
		if gi in games:del games[gi]
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi)
	await callback.answer();key=get_ck(uid,callback.message.chat.id)
	if key in game_msgs:await _del_mes(callback.message.chat.id,game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=callback.message.chat.id,message_id=callback.message.message_id)
	except Exception:pass
	ig=callback.message.chat.type in['group','supergroup'];await sho_cat(callback,uid,get_udn(callback.from_user.id,callback.from_user.first_name),callback.message.chat.id,ig)
@dp.callback_query(_inl_fil(lambda c:c.data=='qwak'))
@_loc
async def pro_qs(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;cid=callback.message.chat.id;bet=10;ud=get_user(uid)
	if ud['balance']<bet:await callback.message.answer(_lf('<i>Недостаточно средств! Ваш баланс: {0} mCoin</i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	key=get_ck(uid,cid)
	if key in game_msgs:await _del_mes(cid,game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=cid,message_id=callback.message.message_id)
	except Exception:pass
	await sta_qgfc(callback.message,uid,cid,bet)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('qwak_cell_')))
@_loc
async def pro_qcc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<4:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi2=int(d[-3]);tr=int(d[-2]);ci=int(d[-1])
	except(ValueError,IndexError):await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi2)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('stage')!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	cl=int(g.get('level',1)or 1)
	if tr!=cl:await callback.answer();return
	gi=cl*QWCO+ci
	if gi in g.get('revealed',set()):await callback.answer(_l('Эта клетка уже открыта!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		im=not DEMO_CTX.get()and ci in g['mine_positions'][cl];g.setdefault('revealed',set()).add(gi);g['level']=cl+1;g['moves_count']=g.get('moves_count',0)+1;g['bet_placed']=True
		if im:
			g['game_over']=True;g['exploded_mine']=gi
			if uid in act_gam and act_gam.get(uid)==gi2:del act_gam[uid]
			del_game(gi2);await sho_qgfc(callback,uid,gi2,game_over=True);return
		if g['level']>=QWRO:
			g['game_over']=True;g['won']=True
			if uid in act_gam and act_gam.get(uid)==gi2:del act_gam[uid]
			del_game(gi2);await sho_qgfc(callback,uid,gi2,won=True);return
		save_game(gi2,g);await sho_qgfc(callback,uid,gi2)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('qwak_cashout_')))
@_loc
async def pro_qc(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена!'),show_alert=True);return
	if g.get('stage')!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	if int(g.get('level',1)or 1)<=1:await callback.answer(_l('Сделайте хотя бы один прыжок!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		g['game_over']=True;g['won']=True;g['cashed_out']=True
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi);await sho_qgfc(callback,uid,gi,won=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('exit_qwak_')))
@_loc
async def pro_eq(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:
		try:await callback.message.delete()
		except Exception:pass
		await callback.answer();return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False)or g.get('settled',False):
		try:await callback.message.delete()
		except Exception:pass
		if gi in games:del games[gi]
		await callback.answer();return
	if g.get('bet_placed',False)or int(g.get('level',1)or 1)>1:await callback.answer(_l('Нельзя отменить начатую игру! Нажмите «Забрать выигрыш».'),show_alert=True);return
	key=f"exit_qwak_{uid}_{gi}";ct=datetime.now().timestamp()
	if key in exi_con:
		if ct-exi_con[key]<10:
			ud=get_user(uid);upd_use(uid,balance=ud['balance']+g['bet'])
			try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=g.get('message_id')or callback.message.message_id)
			except Exception:
				try:await callback.message.delete()
				except Exception:pass
			if gi in games:del games[gi]
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			if key in exi_con:del exi_con[key]
			del_game(gi);await callback.answer(_l('Игра отменена!'));return
		else:del exi_con[key]
	exi_con[key]=ct;await callback.answer(_l('⚠️ Если вы хотите отменить игру, нажмите ещё раз на кнопку назад.'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('cell_')))
@_loc
async def cell_tap(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[1]);ci=int(d[2])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['stage']!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	if ci in g['revealed']:await callback.answer(_l('Эта клетка уже открыта!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		g['revealed'].add(ci);g['level']+=1;g['moves_count']=g.get('moves_count',0)+1;g['bet_placed']=True
		if not DEMO_CTX.get()and ci in g['mine_positions']:
			g['game_over']=True;g['exploded_mine']=ci
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			del_game(gi);await grid_cb(callback,uid,gi,game_over=True);return
		if len(g['revealed'])==TOCE-g['mine_count']:
			g['game_over']=True;g['won']=True
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			del_game(gi);await grid_cb(callback,uid,gi,won=True);return
		save_game(gi,g);await grid_cb(callback,uid,gi)
@_loc
async def grid_cb(callback,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=user_id:return
	mc=g['mine_count'];bet=g['bet'];re=g['revealed'];mp=g['mine_positions'];le=g['level'];em=g.get('exploded_mine');cun=html.escape(get_udn(user_id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={user_id}">{cun}</a>';mul=get_mul(mc,le);wa=int(bet*mul)
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+bet);hist_add(user_id,'mines',bet,'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'mines',bet,'win',wa,g.get('created_at_str'))
	if game_over and em is not None:txt=_lf('{0}\n<tg-emoji emoji-id="5469785308386041323">💥</tg-emoji> <b>Мины · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Открыто:</b> {3} из {4}\n\n<blockquote><i><tg-emoji emoji-id="5206607081334906820">✔️</tg-emoji>Мог забрать: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢</i></blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(len(re)-1,'',-1),_fmt(TOCE-mc,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif won:txt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Мины · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Открыто:</b> {3} из {4}\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Выигрыш: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(len(re),'',-1),_fmt(TOCE-mc,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	else:
		mul=get_mul(mc,le)
		if le==0:txt=_lf('{0}\n<b><tg-emoji emoji-id="5247011187308140698">🧨</tg-emoji>Мины • начни игру!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(get_mul(mc,le+1),f".2f",-1)))
		else:wa=int(bet*mul);nm=get_mul(mc,le+1);txt=_lf('{0}\n<b><tg-emoji emoji-id="5307594157739515229">💎</tg-emoji>Мины • игра идёт.</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5431577498364158238">📊</tg-emoji><b>Выигрыш:</b> <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x / {4} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1),_fmt(nm,f".2f",-1)))
	gb=[]
	for row in range(GRSI):
		rb=[]
		for col in range(GRSI):
			idx=row*GRSI+col
			if game_over or won:
				if idx==em:rb.append(IKB(text=' ',callback_data=f"noop_{game_id}",style='danger',icon_custom_emoji_id='5276032951342088188'))
				elif idx in mp:rb.append(IKB(text=' ',callback_data=f"noop_{game_id}",style='danger',icon_custom_emoji_id='5469654973308476699'))
				elif idx in re:rb.append(IKB(text='💎',callback_data=f"noop_{game_id}",style='success'))
				else:rb.append(IKB(text=' ',callback_data=f"noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
			elif idx in re:rb.append(IKB(text='💎',callback_data=f"noop_{game_id}",style='success'))
			else:rb.append(IKB(text=' ',callback_data=f"cell_{game_id}_{idx}",icon_custom_emoji_id='5436113877181941026'))
		gb.append(rb)
	kb=IKM(inline_keyboard=gb)
	if game_over or won:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_game_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	elif len(re)>0:kb.inline_keyboard.append([IKB(text=_l('Забрать выигрыш'),callback_data=f"cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
	else:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_game_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	msg=None
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('cashout_')))
@_loc
async def cashout(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<2:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена!'),show_alert=True);return
	if g.get('stage')!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	if len(g['revealed'])==0:await callback.answer(_l('Откройте хотя бы одну клетку!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		g['game_over']=True;g['won']=True;g['cashed_out']=True
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi);await grid_cb(callback,uid,gi,won=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('exit_game_')))
@_loc
async def pro_eg(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[2])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('bet_placed',False)or len(g.get('revealed',set()))>0 or g.get('level',0)>0:await callback.answer(_l('Нельзя отменить начатую игру! Нажмите «Забрать выигрыш».'),show_alert=True);return
	key=f"exit_{uid}_{gi}";ct=datetime.now().timestamp()
	if key in exi_con:
		if ct-exi_con[key]<10:
			ud=get_user(uid);upd_use(uid,balance=ud['balance']+g['bet'])
			try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=g['message_id'])
			except Exception:pass
			if gi in games:del games[gi]
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			if key in exi_con:del exi_con[key]
			del_game(gi);await callback.message.edit_text(_lf('<i>✅ Игра отменена. Ставка {0} mCoin возвращена на баланс.</i>',(_fmt(for_num(g['bet']),'',-1),)),parse_mode=PM.HTML);await callback.answer(_l('Игра отменена!'));return
		else:del exi_con[key]
	exi_con[key]=ct;await callback.answer(_l('⚠️ Если вы хотите отменить игру, нажмите ещё раз на кнопку назад.'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('mines_count_')))
@_loc
async def pro_mc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-2]);cnt=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('stage')!='select_mines':await callback.answer(_l('Выберите количество мин!'),show_alert=True);return
	await callback.answer();now=datetime.now();g['mine_count']=cnt;g['stage']='playing';g['type']='mines';g['mine_positions']=gen_min(cnt);g['revealed']=set();g['level']=0;g['game_over']=False;g['won']=False;g['exploded_mine']=None;g['cashed_out']=False;g['bet_placed']=False;g['moves_count']=0;g['created_at']=now;g['created_at_str']=now.strftime('%d-%m-%Y %H:%M:%S');g['settled']=False;g['expired']=False;save_game(gi,g);key=get_ck(uid,g['chat_id'])
	if key in game_msgs:await _del_mes(g['chat_id'],game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=callback.message.message_id)
	except Exception:pass
	await grid_cb(callback,uid,gi)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('back_to_catalog_')))
@_loc
async def pro_btcfs(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if g and g['owner_id']==uid:
		if gi in games:del games[gi]
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi)
	await callback.answer();key=get_ck(uid,callback.message.chat.id)
	if key in game_msgs:await _del_mes(callback.message.chat.id,game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=callback.message.chat.id,message_id=callback.message.message_id)
	except Exception:pass
	ig=callback.message.chat.type in['group','supergroup'];await sho_cat(callback,uid,get_udn(callback.from_user.id,callback.from_user.first_name),callback.message.chat.id,ig)
@dp.callback_query(_inl_fil(lambda c:c.data=='mines'))
@_loc
async def pro_ms(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;cid=callback.message.chat.id;key=get_ck(uid,cid)
	if key in game_msgs:await _del_mes(cid,game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=cid,message_id=callback.message.message_id)
	except Exception:pass
	gi=get_ngi();gd={'type':'mines_select','stage':'select_mines','bet':10,'mine_count':None,'owner_id':uid,'chat_id':cid,'moves_count':0,'created_at':datetime.now(),'created_at_str':datetime.now().strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[uid]=gi;save_game(gi,gd);cun=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{cun}</a>';txt=_lf('{0}\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji><b>Мины • выбери мины!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: 10 m¢',(_fmt(ul,'',-1),));kb=IKM(inline_keyboard=[[IKB(text='1️⃣',callback_data=f"mines_count_{gi}_1"),IKB(text='2️⃣',callback_data=f"mines_count_{gi}_2"),IKB(text='3️⃣',callback_data=f"mines_count_{gi}_3")],[IKB(text='4️⃣',callback_data=f"mines_count_{gi}_4"),IKB(text='5️⃣',callback_data=f"mines_count_{gi}_5"),IKB(text='6️⃣',callback_data=f"mines_count_{gi}_6")],[IKB(text=_l('Назад'),callback_data=f"back_to_catalog_{gi}",icon_custom_emoji_id='5255703720078879038')]]);msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);games[gi]['message_id']=msg.message_id
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data=='diamonds'))
@_loc
async def pro_ds(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;cid=callback.message.chat.id;key=get_ck(uid,cid)
	if key in game_msgs:await _del_mes(cid,game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=cid,message_id=callback.message.message_id)
	except Exception:pass
	gi=get_ngi();gd={'type':'diamonds_select','stage':'select_mines','bet':10,'mine_count':None,'owner_id':uid,'chat_id':cid,'moves_count':0,'created_at':datetime.now(),'created_at_str':datetime.now().strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[uid]=gi;save_game(gi,gd);cun=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{cun}</a>';txt=_lf('{0}\n<tg-emoji emoji-id="5307594157739515229">💠</tg-emoji> <b>Алмазы · выбери количество мин!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: 10 m¢',(_fmt(ul,'',-1),));kb=IKM(inline_keyboard=[[IKB(text='1️⃣',callback_data=f"diamonds_count_{gi}_1"),IKB(text='2️⃣',callback_data=f"diamonds_count_{gi}_2")],[IKB(text=_l('Назад'),callback_data=f"diamonds_back_to_catalog_{gi}",icon_custom_emoji_id='5255703720078879038')]]);msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);games[gi]['message_id']=msg.message_id
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('diamonds_count_')))
@_loc
async def pro_dc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-2]);cnt=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('stage')!='select_mines':await callback.answer(_l('Выберите количество мин!'),show_alert=True);return
	await callback.answer();now=datetime.now();g['mine_count']=cnt;g['stage']='playing';g['type']='diamonds';g['mine_positions']=gen_dm(cnt);g['revealed']=set();g['level']=0;g['game_over']=False;g['won']=False;g['exploded_mine']=None;g['cashed_out']=False;g['bet_placed']=False;g['moves_count']=0;g['created_at']=now;g['created_at_str']=now.strftime('%d-%m-%Y %H:%M:%S');g['settled']=False;g['expired']=False;save_game(gi,g);key=get_ck(uid,g['chat_id'])
	if key in game_msgs:await _del_mes(g['chat_id'],game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=callback.message.message_id)
	except Exception:pass
	await sho_dgfc(callback,uid,gi)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('diamonds_cell_')))
@_loc
async def pr_di_ce_cl(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<4:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi2=int(d[-3]);tr=int(d[-2]);ci=int(d[-1])
	except(ValueError,IndexError):await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi2)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['stage']!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	cl=g['level']
	if tr!=cl:await callback.answer();return
	gi=cl*DICO+ci
	if gi in g['revealed']:await callback.answer(_l('Эта клетка уже открыта!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		im=not DEMO_CTX.get()and ci in g['mine_positions'][cl];g['revealed'].add(gi);g['level']+=1;g['moves_count']=g.get('moves_count',0)+1;g['bet_placed']=True
		if im:
			g['game_over']=True;g['exploded_mine']=gi
			if uid in act_gam and act_gam.get(uid)==gi2:del act_gam[uid]
			del_game(gi2);await sho_dgfc(callback,uid,gi2,game_over=True);return
		if g['level']>=DIRO:
			g['game_over']=True;g['won']=True
			if uid in act_gam and act_gam.get(uid)==gi2:del act_gam[uid]
			del_game(gi2);await sho_dgfc(callback,uid,gi2,won=True);return
		save_game(gi2,g);await sho_dgfc(callback,uid,gi2)
@_loc
async def sho_dgfc(callback,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=user_id:return
	mc=g['mine_count'];bet=g['bet'];re=g['revealed'];mp=g['mine_positions'];le=g['level'];em=g.get('exploded_mine');cun=html.escape(get_udn(user_id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={user_id}">{cun}</a>';mul=get_dm(mc,le);wa=int(bet*mul)
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+bet);hist_add(user_id,'diamonds',bet,'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'diamonds',bet,'win',wa,g.get('created_at_str'))
	if game_over and em is not None:txt=_lf('{0}\n<tg-emoji emoji-id="5469785308386041323">💥</tg-emoji> <b>Алмазы · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<blockquote><i><tg-emoji emoji-id="5206607081334906820">✔️</tg-emoji>Мог забрать: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢</i></blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(DIRO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif won:txt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Алмазы · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> <b>Уровень:</b> {3} из {4}\n\n<tg-emoji emoji-id="5472212780952066876">🤑</tg-emoji> Выигрыш: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x / {6} m¢',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(DIRO,'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1)))
	elif le==0:txt=_lf('{0}\n<b><tg-emoji emoji-id="5307594157739515229">💠</tg-emoji>Алмазы · начни игру!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(get_dm(mc,le+1),f".2f",-1)))
	else:wa=int(bet*mul);nm=get_dm(mc,le+1);txt=_lf('{0}\n<b><tg-emoji emoji-id="5307594157739515229">💠</tg-emoji>Алмазы · игра идёт!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5469654973308476699">💣</tg-emoji> <b>Мин:</b> {1}\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji><b>Ставка</b>: {2} m¢\n<tg-emoji emoji-id="5431577498364158238">📊</tg-emoji><b>Выигрыш:</b> <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{3}x / {4} m¢\n\n<blockquote>Следующий множитель: <tg-emoji emoji-id="5836936408681421518">❌</tg-emoji>{5}x</blockquote>',(_fmt(ul,'',-1),_fmt(mc,'',-1),_fmt(for_num(bet),'',-1),_fmt(mul,f".2f",-1),_fmt(for_num(wa),'',-1),_fmt(nm,f".2f",-1)))
	gb=[]
	for row in range(0,le+1 if not(game_over or won)else min(le+1,DIRO)):
		rb=[]
		for col in range(DICO):
			idx=row*DICO+col
			if game_over or won:
				if idx==em:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",style='danger',icon_custom_emoji_id='5276032951342088188'))
				elif col in mp[row]:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",style='danger',icon_custom_emoji_id='5469654973308476699'))
				elif idx in re:rb.append(IKB(text='💠',callback_data=f"diamonds_noop_{game_id}",style='success'))
				else:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
			elif idx in re:rb.append(IKB(text='💠',callback_data=f"diamonds_noop_{game_id}",style='success'))
			elif row==le:rb.append(IKB(text=' ',callback_data=f"diamonds_cell_{game_id}_{row}_{col}",icon_custom_emoji_id='5436113877181941026'))
			else:rb.append(IKB(text=' ',callback_data=f"diamonds_noop_{game_id}",icon_custom_emoji_id='5436113877181941026'))
		gb.append(rb)
	kb=IKM(inline_keyboard=gb)
	if game_over or won:kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_diamonds_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	else:
		if le>0:kb.inline_keyboard.append([IKB(text=_l('Забрать выигрыш'),callback_data=f"diamonds_cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
		kb.inline_keyboard.append([IKB(text=_l('Назад'),callback_data=f"exit_diamonds_{game_id}",icon_custom_emoji_id='5255703720078879038')])
	msg=None
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
	except Exception:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
	if key not in game_msgs:game_msgs[key]=[]
	_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('diamonds_cashout_')))
@_loc
async def pr_di_ca(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена!'),show_alert=True);return
	if g.get('stage')!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	if g['level']==0:await callback.answer(_l('Откройте хотя бы одну клетку!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		g['game_over']=True;g['won']=True;g['cashed_out']=True
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi);await sho_dgfc(callback,uid,gi,won=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('exit_diamonds_')))
@_loc
async def pro_ed(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[2])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('bet_placed',False)or len(g.get('revealed',set()))>0 or g.get('level',0)>0:await callback.answer(_l('Нельзя отменить начатую игру! Нажмите «Забрать выигрыш».'),show_alert=True);return
	key=f"exit_{uid}_{gi}";ct=datetime.now().timestamp()
	if key in exi_con:
		if ct-exi_con[key]<10:
			ud=get_user(uid);upd_use(uid,balance=ud['balance']+g['bet'])
			try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=g['message_id'])
			except Exception:pass
			if gi in games:del games[gi]
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			if key in exi_con:del exi_con[key]
			del_game(gi);await callback.message.edit_text(_lf('<i>✅ Игра отменена. Ставка {0} mCoin возвращена на баланс.</i>',(_fmt(for_num(g['bet']),'',-1),)),parse_mode=PM.HTML);await callback.answer(_l('Игра отменена!'));return
		else:del exi_con[key]
	exi_con[key]=ct;await callback.answer(_l('⚠️ Если вы хотите отменить игру, нажмите ещё раз на кнопку назад.'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('diamonds_back_to_catalog_')))
@_loc
async def pro_dbtc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[-1])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if g and g['owner_id']==uid:
		if gi in games:del games[gi]
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi)
	await callback.answer();key=get_ck(uid,callback.message.chat.id)
	if key in game_msgs:await _del_mes(callback.message.chat.id,game_msgs[key],callback.bot);game_msgs[key]=[]
	try:await callback.bot.delete_message(chat_id=callback.message.chat.id,message_id=callback.message.message_id)
	except Exception:pass
	ig=callback.message.chat.type in['group','supergroup'];await sho_cat(callback,uid,get_udn(callback.from_user.id,callback.from_user.first_name),callback.message.chat.id,ig)
@_loc
async def sta_ggfc(message,user_id,chat_id,bet):
	key=get_ck(user_id,chat_id)
	if key in use_mes:await _del_mes(chat_id,use_mes[key],bot);use_mes[key]=[]
	gi=get_ngi();ud=get_user(user_id)
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	now=datetime.now();mp=[secrets.SystemRandom().randint(0,1)for _ in range(12)];gd={'type':'gold','stage':'playing','bet':bet,'mine_positions':mp,'revealed':{},'level':0,'game_over':False,'won':False,'exploded_mine':None,'owner_id':user_id,'chat_id':chat_id,'cashed_out':False,'bet_placed':False,'moves_count':0,'created_at':now,'created_at_str':now.strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'is_edited':False};games[gi]=gd;act_gam[user_id]=gi;save_game(gi,gd);await sho_ggfm(message,user_id,gi)
def bui_gbt(game,bet,level,game_over,won,exploded_mine):
	rt=[]
	for li in range(GORO-1,-1,-1):
		mu=GOMU[li+1];as2=f"{for_num(bet*mu)} m¢ ({mu}x)";mc=game['mine_positions'][li]
		if not(game_over or won):
			if li<level:ch=game['revealed'].get(li);c0='💰'if ch==0 else GQE;c1='💰'if ch==1 else GQE
			else:c0=GQE;c1=GQE
		elif game_over and exploded_mine is not None:
			if li<level:ch=game['revealed'].get(li);c0='💰'if ch==0 else'🧨';c1='💰'if ch==1 else'🧨'
			elif li==level:
				if mc==0:c0=GBE;c1='💸'
				else:c0='💸';c1=GBE
			else:c0='🧨'if mc==0 else'💸';c1='🧨'if mc==1 else'💸'
		elif li<level:ch=game['revealed'].get(li);c0='💰'if ch==0 else'🧨';c1='💰'if ch==1 else'🧨'
		else:c0='🧨'if mc==0 else'💸';c1='🧨'if mc==1 else'💸'
		rt.append(f"| {c0}| {c1}| {as2}")
	return'\n'.join(rt)
@_loc
async def sho_ggfm(message_or_callback,user_id,game_id,game_over=False,won=False):
	g=games.get(game_id)
	if not g:return
	if g['owner_id']!=user_id:return
	bet=g['bet'];le=g['level'];em=g.get('exploded_mine')
	if hasattr(message_or_callback,'from_user')and message_or_callback.from_user:rn=get_udn(user_id,message_or_callback.from_user.first_name)or _l('Игрок')
	else:rn=_l('Игрок')
	ul=f'<a href="tg://user?id={user_id}">{html.escape(rn)}</a>';cm=GOMU.get(le,1)if le>0 else 1;rwa=int(bet*cm)if le>0 else 0;wa=rwa if is_aub(user_id)else min(1000000000,rwa)
	if(game_over or won)and not g.get('settled',False):
		g['settled']=True
		if game_over and em is not None:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,lost=ud['lost']+bet);hist_add(user_id,'gold',bet,'lose',0,g.get('created_at_str'))
		elif won:ud=get_user(user_id);upd_use(user_id,games=ud['games']+1,balance=ud['balance']+wa);hist_add(user_id,'gold',bet,'win',wa,g.get('created_at_str'))
	bt=bui_gbt(g,bet,le,game_over,won,em)
	if game_over and em is not None:txt=_lf('{0}\n💥 <b>Золото · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji> <b>Ставка:</b> {1} m¢\n⚜️ <b>Пройдено:</b> {2} из 12\n\n{3}',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(bt,'',-1)))
	elif won:txt=_lf('{0}\n<tg-emoji emoji-id="5436040291507247633">🎉</tg-emoji><b>Золото · Победа!</b> <tg-emoji emoji-id="5427009714745517609">✅</tg-emoji>\n<code>·····················</code>\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji> <b>Ставка:</b> {1} m¢\n⚜️ <b>Пройдено:</b> {2} из 12\n<tg-emoji emoji-id="5375296873982604963">💰</tg-emoji><b>Выигрыш:</b> х{3} / {4} m¢\n\n{5}',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(le,'',-1),_fmt(cm,'',-1),_fmt(for_num(wa),'',-1),_fmt(bt,'',-1)))
	elif le==0:txt=_lf('{0}\n <tg-emoji emoji-id="5370731117588523522">🌼</tg-emoji><b>Золото · начни игру!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji> <b>Ставка:</b> {1} m¢\n\n{2}',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(bt,'',-1)))
	else:txt=_lf('{0}\n <tg-emoji emoji-id="5472010685560921607">🖥</tg-emoji><b>Золото · игра идёт.</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5881948563591666817">💸</tg-emoji> <b>Ставка:</b> {1} m¢\n <tg-emoji emoji-id="5375296873982604963">💰</tg-emoji><b>Выигрыш:</b> х{2} / {3} m¢\n\n{4}',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(cm,'',-1),_fmt(for_num(wa),'',-1),_fmt(bt,'',-1)))
	kb=None
	if not(game_over or won):
		ro=[IKB(text=' ',callback_data=f"gold_cell_{game_id}_{le}_0",style='primary',icon_custom_emoji_id='5436113877181941026'),IKB(text=' ',callback_data=f"gold_cell_{game_id}_{le}_1",style='primary',icon_custom_emoji_id='5436113877181941026')];btns=[ro]
		if le>0:btns.append([IKB(text=_lf('Забрать {0} m¢',(_fmt(for_num(wa),'',-1),)),callback_data=f"gold_cashout_{game_id}",style='success',icon_custom_emoji_id='5427009714745517609')])
		btns.append([IKB(text=_l('Назад'),callback_data=f"exit_gold_{game_id}",icon_custom_emoji_id='5255703720078879038')]);kb=IKM(inline_keyboard=btns)
	msg=None
	if isinstance(message_or_callback,types.CallbackQuery):
		try:msg=await message_or_callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=True
		except Exception:msg=await message_or_callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	else:msg=await message_or_callback.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);g['is_edited']=False
	if msg:
		g['message_id']=msg.message_id;key=get_ck(user_id,g['chat_id'])
		if key not in game_msgs:game_msgs[key]=[]
		_rem_mes(game_msgs,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('gold_cell_')))
@_loc
async def pro_gc(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<5:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[2]);tr=int(d[3]);ci=int(d[4])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('stage')!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	cl=g['level']
	if tr!=cl:await callback.answer();return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		mc=g['mine_positions'][cl];im=not DEMO_CTX.get()and ci==mc
		if im:
			g['game_over']=True;g['exploded_mine']=cl,ci
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			del_game(gi);await sho_ggfm(callback,uid,gi,game_over=True);return
		g['revealed'][cl]=ci;g['level']+=1;g['moves_count']=g.get('moves_count',0)+1;g['bet_placed']=True
		if g['level']>=GORO:
			g['game_over']=True;g['won']=True
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			del_game(gi);await sho_ggfm(callback,uid,gi,won=True);return
		save_game(gi,g);await sho_ggfm(callback,uid,gi)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('gold_cashout_')))
@_loc
async def pr_go_ca(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[2])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена!'),show_alert=True);return
	if g.get('stage')!='playing':await callback.answer(_l('Игра неактивна!'),show_alert=True);return
	if g['level']==0:await callback.answer(_l('Пройдите хотя бы один уровень!'),show_alert=True);return
	if g.get('is_processing',False):await callback.answer();return
	async with pg_action(g,callback):
		g['game_over']=True;g['won']=True;g['cashed_out']=True
		if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
		del_game(gi);await sho_ggfm(callback,uid,gi,won=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('exit_gold_')))
@_loc
async def pr_ex_go(callback:types.CallbackQuery):
	d=callback.data.split('_')
	if len(d)<3:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	try:gi=int(d[2])
	except ValueError:await callback.answer(_l('Ошибка! Попробуйте заново.'),show_alert=True);return
	uid=callback.from_user.id;g=games.get(gi)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('game_over',False)or g.get('won',False)or g.get('cashed_out',False):await callback.answer(_l('Игра уже завершена.'),show_alert=True);return
	if g.get('level',0)>0:await callback.answer(_l('Нельзя отменить начатую игру! Нажмите «Забрать выигрыш».'),show_alert=True);return
	key=f"exit_{uid}_{gi}";ct=datetime.now().timestamp()
	if key in exi_con:
		if ct-exi_con[key]<10:
			ud=get_user(uid);upd_use(uid,balance=ud['balance']+g['bet'])
			try:await callback.bot.delete_message(chat_id=g['chat_id'],message_id=g['message_id'])
			except Exception:pass
			if gi in games:del games[gi]
			if uid in act_gam and act_gam.get(uid)==gi:del act_gam[uid]
			if key in exi_con:del exi_con[key]
			del_game(gi);await callback.message.edit_text(_lf('<i>✅ Игра отменена. Ставка {0} mCoin возвращена на баланс.</i>',(_fmt(for_num(g['bet']),'',-1),)),parse_mode=PM.HTML);await callback.answer(_l('Игра отменена!'));return
		else:del exi_con[key]
	exi_con[key]=ct;await callback.answer(_l('⚠️ Если вы хотите отменить игру, нажмите ещё раз на кнопку назад.'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data in['gold','info_gold']))
@_loc
async def pro_gic(callback:types.CallbackQuery):await callback.answer();await sho_gi(callback,callback.from_user.id,is_callback=True)
RA21=['2','3','4','5','6','7','8','9','10','J','Q','K','A']
SU21=['♠️','♥️','♦️','♣️']
def cre_d2():de=[(r,s)for r in RA21 for s in SU21];secrets.SystemRandom().shuffle(de);return de
def cal_2s(cards):
	if not cards:return 0
	if len(cards)==2 and cards[0][0]=='A'and cards[1][0]=='A':return 21
	tot=0;ac=0
	for(ra,_)in cards:
		if ra in['2','3','4','5','6','7','8','9','10']:tot+=int(ra)
		elif ra=='J':tot+=2
		elif ra=='Q':tot+=3
		elif ra=='K':tot+=4
		elif ra=='A':tot+=11;ac+=1
	while tot>21 and ac>0:tot-=10;ac-=1
	return tot
def for_2c(cards):cs=' • '.join(f"{r}{s}"for(r,s)in cards);sc=cal_2s(cards);return f"{cs} | {sc}"
@_loc
async def st_tw_ga_fr_co(message,user_id,chat_id,bet):
	key=get_ck(user_id,chat_id)
	if key in use_mes:await _del_mes(chat_id,use_mes[key],bot);use_mes[key]=[]
	if user_id in act_gam:
		ogi=act_gam[user_id];og=games.get(ogi)
		if og and not og.get('settled',False)and not og.get('game_over',False):
			if og.get('stage')=='ready':cu=get_user(user_id);upd_use(user_id,balance=cu['balance']+og.get('bet',0))
			del_game(ogi)
			if ogi in games:del games[ogi]
	ud=get_user(user_id)
	if not upd_use(user_id,balance=ud['balance']-bet):await message.answer(_l('<i>Ошибка списания средств!</i>'),parse_mode=PM.HTML);return
	gi=get_ngi();now=datetime.now();ufn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок');gd={'type':'twentyone','stage':'ready','bet':bet,'deck':cre_d2(),'player_cards':[],'dealer_cards':[],'owner_id':user_id,'chat_id':chat_id,'game_over':False,'won':False,'created_at':now,'created_at_str':now.strftime('%d-%m-%Y %H:%M:%S'),'settled':False,'expired':False,'message_id':None,'user_first_name':ufn};games[gi]=gd;act_gam[user_id]=gi;save_game(gi,gd);ul=get_um(user_id,ufn);txt=_lf('{0}\n<tg-emoji emoji-id="5395325195542078574">🍀</tg-emoji>21 · начни игру!\n<code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji><b>Ставка:</b> {1} m¢',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Запустить'),callback_data=f"to_start_{gi}",style='success',icon_custom_emoji_id='5809949600152296075'),IKB(text=_l('Назад'),callback_data=f"to_cancel_{gi}",icon_custom_emoji_id='5255703720078879038')]]);msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True);gd['message_id']=msg.message_id
	if key not in use_mes:use_mes[key]=[]
	_rem_mes(use_mes,key,msg.message_id)
@_loc
async def sho_tfc(callback:types.CallbackQuery,user_id:int,game_id:int):
	g=games.get(game_id)
	if not g:await callback.answer(_l('Игра не найдена!'),show_alert=True);return
	if g['owner_id']!=user_id:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	bet=g['bet'];ufn=g.get('user_first_name')or get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок');ul=get_um(user_id,ufn);st=g.get('stage','ready')
	if st=='ready':txt=_lf('{0}\n<tg-emoji emoji-id="5395325195542078574">🍀</tg-emoji>21 · начни игру!\n<code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji><b>Ставка:</b> {1} m¢',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Запустить'),callback_data=f"to_start_{game_id}",style='success',icon_custom_emoji_id='5809949600152296075'),IKB(text=_l('Назад'),callback_data=f"to_cancel_{game_id}",icon_custom_emoji_id='5255703720078879038')]])
	else:dc=g.get('dealer_cards',[]);pc=g.get('player_cards',[]);ds=for_2c(dc);ps=for_2c(pc);txt=_lf('{0}\n♠️<b> 21 · игра идёт.</b> <code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji> Ставка: {1} m¢\n\n🤵♂ Дилер: \n<blockquote>{2}</blockquote>\n<code>············</code>\n🫵 Ты: \n<blockquote>{3}</blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(ds,'',-1),_fmt(ps,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('СТОП'),callback_data=f"to_stand_{game_id}",style='danger',icon_custom_emoji_id='5445350865776941647'),IKB(text=_l('ЕЩЁ'),callback_data=f"to_hit_{game_id}",style='success',icon_custom_emoji_id='5809949600152296075')]])
	msg=None
	try:msg=await callback.message.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	except Exception:
		try:msg=await callback.message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:pass
	if msg:g['message_id']=msg.message_id
@_loc
async def upd_tgv(message_obj,user_id,game_id,user_first_name='Игрок'):
	g=games.get(game_id)
	if not g:return
	bet=g['bet'];ul=get_um(user_id,g.get('user_first_name')or user_first_name);dc=g['dealer_cards'];pc=g['player_cards'];ds=for_2c(dc);ps=for_2c(pc);txt=_lf('{0}\n♠️<b> 21 · игра идёт.</b> <code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji> Ставка: {1} m¢\n\n🤵♂ Дилер: \n<blockquote>{2}</blockquote>\n<code>············</code>\n🫵 Ты: \n<blockquote>{3}</blockquote>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(ds,'',-1),_fmt(ps,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('СТОП'),callback_data=f"to_stand_{game_id}",style='danger',icon_custom_emoji_id='5445350865776941647'),IKB(text=_l('ЕЩЁ'),callback_data=f"to_hit_{game_id}",style='success',icon_custom_emoji_id='5809949600152296075')]]);msg=None
	try:msg=await message_obj.edit_text(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
	except Exception:
		try:msg=await message_obj.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb,disable_web_page_preview=True)
		except Exception:pass
	if msg:g['message_id']=msg.message_id
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('to_start_')))
@_loc
async def pr_tw_st(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	g=games.get(gi);uid=callback.from_user.id
	if not g or g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('stage')!='ready':await callback.answer();return
	g['stage']='playing'
	if get_udn(callback.from_user.id,callback.from_user.first_name):g['user_first_name']=get_udn(callback.from_user.id,callback.from_user.first_name)
	de=g['deck'];g['player_cards']=[de.pop(),de.pop()];g['dealer_cards']=[de.pop(),de.pop()];ds=cal_2s(g['dealer_cards']);ps=cal_2s(g['player_cards']);bet=g['bet'];ud=get_user(uid)
	if ds==21 and not DEMO_CTX.get():
		g['settled']=True;g['game_over']=True;await callback.answer()
		if act_gam.get(uid)==gi:del act_gam[uid]
		if gi in games:del games[gi]
		del_game(gi);ul=get_um(uid,g.get('user_first_name')or get_udn(callback.from_user.id,callback.from_user.first_name));ds2=for_2c(g['dealer_cards']);ps2=for_2c(g['player_cards'])
		if ps==21:upd_use(uid,balance=ud['balance']+bet,games=ud['games']+1);hist_add(uid,'twentyone',bet,'draw',bet,g.get('created_at_str'));txt=_lf('{0}\n🤝 <b>21 · Ничья!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji>  Ставка: {1} m¢\n\n🤵♂ Дилер:\n<blockquote>{2}</blockquote>\n<code>············</code>\n🫵 Ты:\n<blockquote>{3}</blockquote>\n\n<i>🤝 Ничья! У обоих 21. Ставка возвращена на баланс.</i>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(ds2,'',-1),_fmt(ps2,'',-1)))
		else:upd_use(uid,lost=ud['lost']+bet,games=ud['games']+1);hist_add(uid,'twentyone',bet,'lose',0,g.get('created_at_str'));txt=_lf('{0}\n<tg-emoji emoji-id="5213090867044162716">😭</tg-emoji> <b>21 · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji>  Ставка: {1} m¢\n\n🤵♂ Дилер:\n<blockquote>{2}</blockquote>\n<code>············</code>\n🫵 Ты:\n<blockquote>{3}</blockquote>\n\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji> <i>Не повезло! У дилера 21.</i>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(ds2,'',-1),_fmt(ps2,'',-1)))
		try:await callback.message.edit_text(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
		except Exception:pass
		return
	save_game(gi,g);await callback.answer();await upd_tgv(callback.message,uid,gi,g.get('user_first_name'))
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('to_hit_')))
@_loc
async def pro_th(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	g=games.get(gi);uid=callback.from_user.id
	if not g or g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('stage')!='playing'or g.get('settled',False):await callback.answer();return
	if not g['deck']:g['deck']=cre_d2()
	nc=g['deck'].pop();g['player_cards'].append(nc);ps=cal_2s(g['player_cards']);await callback.answer()
	if ps>21 and not DEMO_CTX.get():
		g['settled']=True;g['game_over']=True;g['won']=False;bet=g['bet'];ud=get_user(uid);upd_use(uid,games=ud['games']+1,lost=ud['lost']+bet);hist_add(uid,'twentyone',bet,'lose',0,g.get('created_at_str'))
		if act_gam.get(uid)==gi:del act_gam[uid]
		if gi in games:del games[gi]
		del_game(gi);ul=get_um(uid,g.get('user_first_name')or get_udn(callback.from_user.id,callback.from_user.first_name));ds=for_2c(g['dealer_cards']);ps2=for_2c(g['player_cards']);txt=_lf('{0}\n<tg-emoji emoji-id="5213090867044162716">😭</tg-emoji> <b>21 · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji>  Ставка: {1} m¢\n\n🤵♂ Дилер:\n<blockquote>{2}</blockquote>\n<code>············</code>\n🫵 Ты:\n<blockquote>{3}</blockquote>\n\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji> <i>Не повезло! У вас перебор ({4}).</i>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(ds,'',-1),_fmt(ps2,'',-1),_fmt(ps,'',-1)))
		try:await callback.message.edit_text(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
		except Exception:pass
	else:save_game(gi,g);await upd_tgv(callback.message,uid,gi,g.get('user_first_name'))
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('to_stand_')))
@_loc
async def pro_twe_sta(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	g=games.get(gi);uid=callback.from_user.id
	if not g or g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('stage')!='playing'or g.get('settled',False):await callback.answer();return
	g['settled']=True;g['game_over']=True;await callback.answer();dc=g['dealer_cards'];de=g['deck']
	while cal_2s(dc)<17:
		if not de:de=cre_d2()
		dc.append(de.pop())
	ds=cal_2s(dc);ps=cal_2s(g['player_cards']);bet=g['bet'];ud=get_user(uid);ul=get_um(uid,g.get('user_first_name')or get_udn(callback.from_user.id,callback.from_user.first_name));ds2=for_2c(dc);ps2=for_2c(g['player_cards'])
	if DEMO_CTX.get():ds=-1
	if act_gam.get(uid)==gi:del act_gam[uid]
	if gi in games:del games[gi]
	del_game(gi)
	if ds>21:wa=int(bet*1.97)if is_aub(uid)else min(int(bet*1.97),1000000000);upd_use(uid,balance=ud['balance']+wa,games=ud['games']+1);hist_add(uid,'twentyone',bet,'win',wa,g.get('created_at_str'));txt=_lf('{0}\n🤯 <b>21 · Победа! ✅</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n💰 <b>Выигрыш: </b>x1,97 / {2} m¢\n\n🤵♂ Дилер:\n<blockquote>{3}</blockquote>\n<code>············</code>\n🫵 Ты:\n<blockquote>{4}</blockquote>\n\n<i>🎉 Ты победил! У дилера перебор.</i>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(for_num(wa),'',-1),_fmt(ds2,'',-1),_fmt(ps2,'',-1)))
	elif ps>ds:wa=int(bet*1.97)if is_aub(uid)else min(int(bet*1.97),1000000000);upd_use(uid,balance=ud['balance']+wa,games=ud['games']+1);hist_add(uid,'twentyone',bet,'win',wa,g.get('created_at_str'));txt=_lf('{0}\n🤯 <b>21 · Победа! ✅</b>\n<code>·····················</code>\n💸 <b>Ставка:</b> {1} m¢\n💰 <b>Выигрыш: </b>x1,97 / {2} m¢\n\n🤵♂ Дилер:\n<blockquote>{3}</blockquote>\n<code>············</code>\n🫵 Ты:\n<blockquote>{4}</blockquote>\n\n<i>🎉 Ты победил! У тебя {5} против {6} у дилера.</i>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(for_num(wa),'',-1),_fmt(ds2,'',-1),_fmt(ps2,'',-1),_fmt(ps,'',-1),_fmt(ds,'',-1)))
	elif ps==ds:upd_use(uid,balance=ud['balance']+bet,games=ud['games']+1);hist_add(uid,'twentyone',bet,'draw',bet,g.get('created_at_str'));txt=_lf('{0}\n🤝 <b>21 · Ничья!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji>  Ставка: {1} m¢\n\n🤵♂ Дилер:\n<blockquote>{2}</blockquote>\n<code>············</code>\n🫵 Ты:\n<blockquote>{3}</blockquote>\n\n<i>🤝 Ничья! Ставка возвращена на баланс.</i>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(ds2,'',-1),_fmt(ps2,'',-1)))
	else:upd_use(uid,lost=ud['lost']+bet,games=ud['games']+1);hist_add(uid,'twentyone',bet,'lose',0,g.get('created_at_str'));txt=_lf('{0}\n<tg-emoji emoji-id="5213090867044162716">😭</tg-emoji> <b>21 · Проигрыш!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5224257782013769471">💰</tg-emoji>  Ставка: {1} m¢\n\n🤵♂ Дилер:\n<blockquote>{2}</blockquote>\n<code>············</code>\n🫵 Ты:\n<blockquote>{3}</blockquote>\n\n<tg-emoji emoji-id="5472255352667904566">😔</tg-emoji> <i>Не повезло! У дилера {4}.</i>',(_fmt(ul,'',-1),_fmt(for_num(bet),'',-1),_fmt(ds2,'',-1),_fmt(ps2,'',-1),_fmt(ds,'',-1)))
	try:await callback.message.edit_text(text=txt,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('to_cancel_')))
@_loc
async def pr_tw_ca(callback:types.CallbackQuery):
	try:gi=int(callback.data.split('_')[-1])
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	g=games.get(gi);uid=callback.from_user.id
	if not g or g['owner_id']!=uid:await callback.answer(_l('Это не ваша игра!'),show_alert=True);return
	if g.get('stage')=='ready'and not g.get('settled',False):
		g['settled']=True;g['game_over']=True;ud=get_user(uid);upd_use(uid,balance=ud['balance']+g['bet'])
		if act_gam.get(uid)==gi:del act_gam[uid]
		if gi in games:del games[gi]
		del_game(gi);await callback.answer(_l('Игра отменена. Ставка возвращена.'))
		try:await callback.message.edit_text(_l('<i>Игра отменена. Ставка возвращена на баланс.</i>'),parse_mode=PM.HTML)
		except Exception:pass
	else:await callback.answer(_l('Игру нельзя отменить во время раунда!'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='play'))
@_loc
async def pro_pla(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;key=get_ck(uid,callback.message.chat.id)
	if key in use_mes:await _del_mes(callback.message.chat.id,use_mes[key],callback.bot);use_mes[key]=[]
	try:await callback.bot.delete_message(chat_id=callback.message.chat.id,message_id=callback.message.message_id)
	except Exception:pass
	ig=callback.message.chat.type in['group','supergroup'];await sho_cat(callback,uid,get_udn(callback.from_user.id,callback.from_user.first_name),callback.message.chat.id,ig)
@dp.callback_query(_inl_fil(lambda c:c.data=='back'))
@_loc
async def pro_bac(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;cid=callback.message.chat.id;key=get_ck(uid,cid)
	if key in use_mes:await _del_mes(cid,use_mes[key],callback.bot);use_mes[key]=[]
	try:await callback.bot.delete_message(chat_id=cid,message_id=callback.message.message_id)
	except Exception:pass
	txt=_l('<b>Привет! <tg-emoji emoji-id="5350612670435313545">👋</tg-emoji> Ты в Мины Бот — место, где время летит незаметно!</b>\n\n🎮 Много бесплатных игр без скачивания, прямо в Telegram.\n\nСоревнуйся с друзьями и прокачивай свои каналы и чаты. 🏆');kb=IKM(inline_keyboard=[[IKB(text=_l('Играть'),callback_data='play',style='success',icon_custom_emoji_id='5350612670435313545')],[IKB(text=_l('🧾 Чеки'),callback_data='checks_menu',style='primary')],[IKB(text=_l('Добавить бота в чат'),url=f"https://t.me/{BNAME}?startgroup=start",style='primary',icon_custom_emoji_id='5393194986252542669')]]);pu='https://iili.io/CPpNkSR.md.png';msg=await callback.message.answer_photo(photo=pu,caption=txt,parse_mode=PM.HTML,reply_markup=kb)
	if key not in use_mes:use_mes[key]=[]
	_rem_mes(use_mes,key,msg.message_id)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('noop_')or c.data.startswith('tower_noop_')or c.data.startswith('qwak_noop_')or c.data.startswith('scratch_noop_')or c.data.startswith('diamonds_noop_')))
@_loc
async def pro_noo(callback:types.CallbackQuery):
	try:
		gi=int(callback.data.split('_')[-1]);g=games.get(gi)
		if g and not g.get('game_over',False)and not g.get('settled',False)and not g.get('expired',False):await callback.answer();return
	except Exception:pass
	await callback.answer(_l('Игра завершена.'))
@dp.callback_query(_inl_fil(lambda c:c.data=='check_bonus'))
@_loc
async def pr_ch_bo(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;ud=get_user(uid)
	if not ud:await callback.answer(_l('Ошибка получения данных!'),show_alert=True);return
	try:ui=await bot.get_chat(uid);desc=ui.bio or''
	except Exception:desc=''
	if f"@{BNAME}"not in desc and BNAME not in desc:await callback.answer(_l('Не все условия выполнены.'),show_alert=True);return
	if ud['bonus_time']:
		try:
			lb=datetime.fromisoformat(ud['bonus_time'])
			if datetime.now()-lb<timedelta(hours=6):tl=timedelta(hours=6)-(datetime.now()-lb);ho=int(tl.total_seconds()//3600);mi=int(tl.total_seconds()%3600//60);await callback.answer(_lf('Бонус можно получить только раз в 6 часов. Осталось: {0}ч {1}м',(_fmt(ho,'',-1),_fmt(mi,'',-1))),show_alert=True);return
		except Exception:pass
	bo=random.randint(70000,100000)
	if upd_use(uid,balance=ud['balance']+bo,bonus_time=datetime.now().isoformat()):
		try:asyncio.create_task(ref_start(uid))
		except Exception:pass
		await callback.message.edit_text(_lf('<i>🎉 Поздравляем! Вы получили бонус {0} mCoin!\nТекущий баланс: {1} mCoin</i>',(_fmt(for_num(bo),'',-1),_fmt(for_num(ud['balance']+bo),'',-1))),parse_mode=PM.HTML)
	else:await callback.answer(_l('Ошибка при начислении бонуса!'),show_alert=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='bonus_tutorial'))
@_loc
async def pro_bt(callback:types.CallbackQuery):await callback.answer();uid=callback.from_user.id;cun=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{cun}</a>';txt=_lf('{0}, бонус получить достаточно просто, нужно просто добавить юзернейм бота - <code>@{1}</code> в описание профиля.',(_fmt(ul,'',-1),_fmt(BNAME,'',-1)));pu='https://iili.io/CiK2iKJ.md.png';kb=IKM(inline_keyboard=[[IKB(text=_l('Продолжить'),callback_data='bonus_continue')]]);await callback.message.delete();await callback.message.answer_photo(photo=pu,caption=txt,parse_mode=PM.HTML,reply_markup=kb)
@dp.callback_query(_inl_fil(lambda c:c.data=='bonus_continue'))
@_loc
async def pro_bc(callback:types.CallbackQuery):await callback.answer();pu='https://iili.io/CidJB9e.md.jpg';await callback.message.delete();await callback.message.answer_photo(photo=pu,caption=_l('Выполните так как на фото'),parse_mode=PM.HTML)
@db_tx
def _app_mt(sender_id,receiver_id,amount,commission):
	if amount<=0 or commission<0 or commission>amount or sender_id==receiver_id:return False
	cr=amount-commission
	try:
		cursor.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?',(amount,sender_id,amount))
		if cursor.rowcount!=1:return False
		cursor.execute('UPDATE users SET balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(cr,cr,receiver_id))
		if cursor.rowcount!=1:return False
		cursor.execute('INSERT INTO transfers_history (sender_id, receiver_id, amount, commission, created_at) VALUES (?, ?, ?, ?, ?)',(sender_id,receiver_id,cr,commission,datetime.now().strftime('%d.%m.%Y %H:%M:%S')));return True
	except sqlite3.Error:logging.exception('Could not apply mCoin transfer');return False
@db_tx
def _ap_mp_tr(sender_id,receiver_id,amount,today):
	if amount<=0 or sender_id==receiver_id:return False
	try:
		if int(sender_id)==OID:cursor.execute('\n                UPDATE users SET mp_balance = mp_balance - ?,\n                    mp_daily_transferred = CASE WHEN mp_daily_date = ? THEN COALESCE(mp_daily_transferred, 0) + ? ELSE ? END,\n                    mp_daily_date = ?\n                WHERE user_id = ? AND mp_balance >= ?\n                ',(amount,today,amount,amount,today,sender_id,amount))
		else:cursor.execute('\n            UPDATE users SET mp_balance = mp_balance - ?,\n                mp_daily_transferred = CASE WHEN mp_daily_date = ? THEN COALESCE(mp_daily_transferred, 0) + ? ELSE ? END,\n                mp_daily_date = ?\n            WHERE user_id = ? AND mp_balance >= ?\n                AND CASE WHEN mp_daily_date = ? THEN COALESCE(mp_daily_transferred, 0) ELSE 0 END + ? <= 1000\n            ',(amount,today,amount,amount,today,sender_id,amount,today,amount))
		if cursor.rowcount!=1:return False
		cursor.execute('UPDATE users SET mp_balance = mp_balance + ? WHERE user_id = ?',(amount,receiver_id))
		if cursor.rowcount!=1:return False
		cursor.execute('INSERT INTO mp_transfers_history (sender_id, receiver_id, amount, created_at) VALUES (?, ?, ?, ?)',(sender_id,receiver_id,amount,datetime.now().strftime('%d.%m.%Y %H:%M:%S')));return True
	except sqlite3.Error:logging.exception('Could not apply MP transfer');return False
def _tra_cb(comment,user_id):
	if not comment:return''
	return _lf('\n<blockquote> <tg-emoji emoji-id="5465300082628763143">💬</tg-emoji> Комментарий: {0}</blockquote>',(_fmt(html.escape(comment),'',-1),),user_id=user_id)
@dp.message(Command('transfer'))
@dp.message(_inl_fil(lambda message:message.text and(message.text.lower().startswith('дать')or message.text.lower().startswith('пер')or message.text.strip().lower()=='transfer'or message.text.strip().lower().startswith('transfer '))))
@_loc
async def cmd_tra(message:types.Message):
	uid=message.from_user.id;ud=get_user(uid)
	if is_admin(uid)and not adm_hp(uid,'transfer'):await message.reply(_l('<i>Владельцем отключено право на передачи.</i>'),parse_mode=PM.HTML);return
	if is_tr_ba(uid):await message.reply(_l('<i>Вам заблокированы переводы! 🚫</i>'),parse_mode=PM.HTML);return
	txt=message.text.strip();pa=txt.split()
	if len(pa)<2 and not message.reply_to_message:await message.reply(_l('<i>Укажите сумму и получателя!\nПример: ответом на сообщение <code>дать 10кк</code> или <code>дать 10кк @username</code></i>'),parse_mode=PM.HTML);return
	cmd=pa[0].lower()
	if cmd not in['дать','пер','transfer']and _mes_cn(message)!='transfer':return
	ap=pa[1:];tui=None;tn=None;amt2=None;co=None
	if message.reply_to_message and message.reply_to_message.from_user:
		tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Игрок')
		if ap:
			amt=res_ba(ap[0],ud['balance'])
			if amt is not None:
				amt2=amt
				if len(ap)>1:co=' '.join(ap[1:]).strip()
			else:amt2=par_amo(' '.join(ap))
	else:
		up=None;at=[]
		for pa2 in ap:
			if pa2.startswith('@')and not up:up=pa2.lstrip('@')
			else:at.append(pa2)
		if up:
			fo=get_ubu(up)
			if not fo:await message.reply(_lf('<i>Игрок @{0} не найден в базе бота. Он должен хотя бы раз написать боту.</i>',(_fmt(up,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{up}"
			if at:
				amt=res_ba(at[0],ud['balance'])
				if amt is not None:
					amt2=amt
					if len(at)>1:co=' '.join(at[1:]).strip()
				else:amt2=par_amo(' '.join(at))
		else:await message.reply(_l('<i>Укажите получателя!\nНапишите в ответ на сообщение игрока: <code>дать 10кк</code> или укажите юзернейм: <code>дать 10кк @username</code></i>'),parse_mode=PM.HTML);return
	if amt2 is None or amt2<=0:await message.reply(_l('<i>Неверная сумма! Пример: <code>дать 10кк</code></i>'),parse_mode=PM.HTML);return
	if tui==uid:await message.reply(_l('<i>Нельзя переводить самому себе!</i>'),parse_mode=PM.HTML);return
	if is_tr_ba(tui):await message.reply(_l('<i>Этому пользователю заблокированы переводы! 🚫</i>'),parse_mode=PM.HTML);return
	if ud['balance']<amt2:await message.reply(_lf('<i>Недостаточно средств!\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> Баланс: <b>{0} m¢</b></i>',(_fmt(for_num(ud['balance']),'',-1),)),parse_mode=PM.HTML);return
	al,le=res_au(uid,'transfer',amt2)
	if not al:await message.reply(_lf('<i>{0}</i>',(_fmt(html.escape(le or _l('Операция запрещена.')),'',-1),)),parse_mode=PM.HTML);return
	co2=int(amt2*.1);aac=amt2-co2;sbb=ud['balance'];rd=get_user(tui);rbb=rd['balance'];nsb=sbb-amt2;nrb=rbb+aac
	if not _app_mt(uid,tui,amt2,co2):await message.reply(_l('<i>Не удалось выполнить перевод. Средства не списаны.</i>'),parse_mode=PM.HTML);return
	if is_admin(uid):_adm_log(message.from_user,'transfer_mcoin',target_id=tui,target_name=tn,details={'amount':for_num(amt2),'balance':for_num(nsb),'currency':'mCoin'})
	sn=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок'));sl=f'<a href="tg://user?id={uid}">{sn}</a>';ctn=html.escape(get_udn(tui,tn));tl=f'<a href="tg://user?id={tui}">{ctn}</a>';cb=_tra_cb(co,uid);sm=_lf('<tg-emoji emoji-id="5472250091332993630">💳</tg-emoji> {0} передал(-а) <b>{1} m¢</b> игроку {2}.\n<blockquote> <tg-emoji emoji-id="5287231198098117669">💰</tg-emoji>Комиссия: {3} m¢</blockquote>{4}\n<code>·····················</code>\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> Баланс: <s>{5}</s> → <b>{6} m¢</b>',(_fmt(sl,'',-1),_fmt(for_num(aac),'',-1),_fmt(tl,'',-1),_fmt(for_num(co2),'',-1),_fmt(cb,'',-1),_fmt(for_num(sbb),'',-1),_fmt(for_num(nsb),'',-1)));await message.reply(sm,parse_mode=PM.HTML)
	try:rm=_lf('<tg-emoji emoji-id="5472250091332993630">💳</tg-emoji> {0} передал(-а) вам <b>{1} m¢</b>{2}\n<code>·····················</code>\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> Баланс: {3} → <b>{4} m¢</b>',(_fmt(sl,'',-1),_fmt(for_num(aac),'',-1),_fmt(_tra_cb(co,tui),'',-1),_fmt(for_num(rbb),'',-1),_fmt(for_num(nrb),'',-1)),user_id=tui);await bot.send_message(chat_id=tui,text=rm,parse_mode=PM.HTML)
	except Exception:pass
@dp.message(Command('point','points','mp','поинт','поинты'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['поинт','поинты','point','points','/point','/points','мп','/mp','mp']))
@_loc
async def cmd_point(message:types.Message):
	uid=message.from_user.id;ud=get_user(uid);mb=ud.get('mp_balance',0)or 0;rl=get_uml(ud,uid);rls='∞'if rl is None else for_num(rl);txt=_lf('💎 Баланс: {0} MP\n<code>·····················</code>\n<blockquote>Лимит: {1} MP/д.</blockquote>',(_fmt(for_num(mb),'',-1),_fmt(rls,'',-1)))
	if message.chat.type in['group','supergroup']:await message.reply(txt,parse_mode=PM.HTML)
	else:await message.answer(txt,parse_mode=PM.HTML)
@dp.message(Command('send','mpsend','sendmp'))
@dp.message(_inl_fil(lambda message:message.text and(message.text.strip().lower()=='/send'or message.text.strip().lower()=='send'or message.text.strip().lower().startswith('/send ')or message.text.strip().lower().startswith('send '))))
@_loc
async def cmd_sm(message:types.Message):
	uid=message.from_user.id;ud=get_user(uid);sn=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок'));sl=f'<a href="tg://user?id={uid}">{sn}</a>';ht=_lf('{0}, ты не ввел сколько MPOINT хочешь перевести!\nКомиссия на перевод - 0%\n<blockquote>Пример: /send сумма «в ответ» </blockquote>\n<blockquote>Пример: /send 10 6025818386</blockquote>\n<blockquote>Пример: /send 10 @username</blockquote>',(_fmt(sl,'',-1),))
	if is_tr_ba(uid):await message.reply(_l('<i>Вам заблокированы переводы! 🚫</i>'),parse_mode=PM.HTML);return
	txt=message.text.strip();pa=txt.split();tui=None;tn=None;amt=None
	if message.reply_to_message and message.reply_to_message.from_user:
		tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Игрок')
		if len(pa)>=2:amt=par_amo(pa[1])
		else:await message.reply(ht,parse_mode=PM.HTML);return
	elif len(pa)<2:await message.reply(ht,parse_mode=PM.HTML);return
	elif len(pa)==2:await message.reply(ht,parse_mode=PM.HTML);return
	else:
		ar=pa[1];ar2=pa[2];pa2=par_amo(ar);pa3=par_amo(ar2)
		if pa2 is not None and not(ar.isdigit()and len(ar)>=8 and pa3 is not None):amt=pa2;ta=ar2
		elif pa3 is not None:amt=pa3;ta=ar
		else:await message.reply(ht,parse_mode=PM.HTML);return
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.reply(_lf('<i>Игрок @{0} не найден в базе бота. Он должен хотя бы раз написать боту.</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.reply(_lf('<i>Игрок {0} не найден в базе бота.</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	if amt is None or amt<=0:await message.reply(ht,parse_mode=PM.HTML);return
	if tui==uid:await message.reply(_l('<i>Нельзя переводить самому себе!</i>'),parse_mode=PM.HTML);return
	if is_tr_ba(tui):await message.reply(_l('<i>Этому пользователю заблокированы переводы! 🚫</i>'),parse_mode=PM.HTML);return
	sm=ud.get('mp_balance',0)or 0
	if sm<amt:await message.reply(_lf('<i>Недостаточно средств!\n💎 Баланс: <b>{0} MP</b></i>',(_fmt(for_num(sm),'',-1),)),parse_mode=PM.HTML);return
	rl=get_uml(ud,uid)
	if rl is not None and amt>rl:await message.reply(_lf('<i>Превышен суточный лимит переводов!\n📮 Доступно сегодня: <b>{0} MP/д.</b></i>',(_fmt(for_num(rl),'',-1),)),parse_mode=PM.HTML);return
	get_user(tui);ct=secrets.token_hex(8);mp_pt[ct]={'sender_id':uid,'receiver_id':tui,'amount':amt,'target_name':tn,'chat_id':message.chat.id};td=html.escape(get_udn(tui,tn));tl=f'<a href="tg://user?id={tui}">{td}</a>';ct2=_lf('❓ {0}, точно хочешь перевести <b>{1} MP </b>игроку {2}?',(_fmt(sl,'',-1),_fmt(for_num(amt),'',-1),_fmt(tl,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"mp_yes_{ct}",style='success'),IKB(text=_l('Нет 💢'),callback_data=f"mp_no_{ct}",style='danger')]]);await message.reply(text=ct2,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('mp_no_')))
@_loc
async def pro_mn(callback:types.CallbackQuery):
	to=callback.data.split('_')[-1];tr=mp_pt.get(to)
	if tr and callback.from_user.id!=tr['sender_id']:await callback.answer(_l('Это действие не для вас!'),show_alert=True);return
	mp_pt.pop(to,None)
	try:await callback.message.delete()
	except Exception:pass
	await callback.answer()
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('mp_yes_')))
@_loc
async def pro_my(callback:types.CallbackQuery):
	to=callback.data.split('_')[-1];tr=mp_pt.get(to)
	if not tr:await callback.answer(_l('Перевод устарел или уже выполнен!'),show_alert=True);return
	if callback.from_user.id!=tr['sender_id']:await callback.answer(_l('Это действие не для вас!'),show_alert=True);return
	si=tr['sender_id'];ri=tr['receiver_id'];amt=tr['amount'];sd=get_user(si);rd=get_user(ri);smb=sd.get('mp_balance',0)or 0
	if smb<amt:await callback.answer(_l('Недостаточно MP на балансе!'),show_alert=True);return
	rl=get_uml(sd,si)
	if rl is not None and amt>rl:await callback.answer(_l('Превышен суточный лимит переводов!'),show_alert=True);return
	if is_tr_ba(si)or is_tr_ba(ri):await callback.answer(_l('Переводы заблокированы!'),show_alert=True);return
	al,le=res_au(si,'mp_transfer',amt)
	if not al:await callback.answer(le or _l('Операция запрещена.'),show_alert=True);return
	sma=smb-amt;rmb=rd.get('mp_balance',0)or 0;rma=rmb+amt;ts=msk_day()
	if sd.get('mp_daily_date')!=ts:ndt=amt
	else:ndt=(sd.get('mp_daily_transferred',0)or 0)+amt
	nrl=None if rl is None else max(0,1000-ndt);nrls='∞'if nrl is None else for_num(nrl)
	if not _ap_mp_tr(si,ri,amt,ts):await callback.answer(_l('Не удалось выполнить перевод. Средства не списаны.'),show_alert=True);return
	mp_pt.pop(to,None)
	if is_admin(si):_adm_log(callback.from_user,'transfer_mp',target_id=ri,target_name=tr.get('target_name'),details={'amount':for_num(amt),'balance':for_num(sma),'currency':'MP'})
	sn=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));sl=f'<a href="tg://user?id={si}">{sn}</a>';trn=tr.get('target_name')or get_udn(ri);tn=html.escape(get_udn(ri,trn));tl=f'<a href="tg://user?id={ri}">{tn}</a>';sm=_lf('🔹 {0} перевел(-а) <b>{1} MP </b> {2}. \n<blockquote>📮 Лимит: {3} MP</blockquote>\n<code>·····················</code>\n💎 Баланс: <s>{4}</s> → {5} MP',(_fmt(sl,'',-1),_fmt(for_num(amt),'',-1),_fmt(tl,'',-1),_fmt(nrls,'',-1),_fmt(for_num(smb),'',-1),_fmt(for_num(sma),'',-1)))
	try:await callback.message.edit_text(text=sm,parse_mode=PM.HTML,reply_markup=None)
	except Exception:pass
	await callback.answer(_l('Перевод выполнен!'))
	try:rp=_lf('✅ Поступил перевод в размере {0} MP от {1}.',(_fmt(for_num(amt),'',-1),_fmt(sl,'',-1)),user_id=ri);await bot.send_message(chat_id=ri,text=rp,parse_mode=PM.HTML)
	except Exception:pass
@dp.message(Command('addmp'))
@_loc
async def cmd_addmp(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:]
	if not ar:await message.answer(_l('<i>Использование: /addmp [сумма] или в ответ на сообщение</i>'),parse_mode=PM.HTML);return
	amt=par_amo(ar[0])
	if amt is None:await message.answer(_l('<i>Неверная сумма!</i>'),parse_mode=PM.HTML);return
	if message.reply_to_message and message.reply_to_message.from_user:tui=message.reply_to_message.from_user.id;tn=get_udn(message.reply_to_message.from_user.id,message.reply_to_message.from_user.first_name)
	elif len(ar)>1:
		ta=ar[1]
		if ta.startswith('@'):
			fo=get_ubu(ta.lstrip('@'))
			if not fo:await message.answer(_l('<i>Пользователь не найден!</i>'),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=ta
		elif ta.isdigit():tui=int(ta);tn=f"ID:{tui}"
		else:
			fo=get_ubu(ta)
			if not fo:await message.answer(_l('<i>Пользователь не найден!</i>'),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{ta}"
	else:tui=uid;tn=None
	al,le=res_au(uid,'mp_issue',amt)
	if not al:await message.reply(_lf('<i>{0}</i>',(_fmt(html.escape(le or _l('Операция запрещена.')),'',-1),)),parse_mode=PM.HTML);return
	ud=get_user(tui);nb=ud.get('mp_balance',0)+amt
	if upd_use(tui,mp_balance=nb):_adm_log(message.from_user,'add_mp',target_id=tui,target_name=tn,details={'amount':for_num(amt),'balance':for_num(nb),'currency':'MP'});await message.reply(_lf('<i>✅ На баланс {0} добавлено <b>{1} MP</b>\n💎 Текущий баланс: <b>{2} MP</b></i>',(_fmt(html.escape(get_udn(tui,tn)if tn is not None else _l('ваш')),'',-1),_fmt(for_num(amt),'',-1),_fmt(for_num(nb),'',-1))),parse_mode=PM.HTML)
	else:await message.reply(_l('<i>Ошибка базы данных!</i>'),parse_mode=PM.HTML)
@dp.message(Command('setmp'))
@_loc
async def cmd_setmp(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS or not adm_hp(uid,'set'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:]
	if not ar:await message.answer(_l('<i>Использование: /setmp [сумма] или в ответ на сообщение</i>'),parse_mode=PM.HTML);return
	amt=par_amo(ar[0])
	if amt is None or amt<0:await message.answer(_l('<i>Неверная сумма!</i>'),parse_mode=PM.HTML);return
	if message.reply_to_message and message.reply_to_message.from_user:tui=message.reply_to_message.from_user.id;tn=get_udn(message.reply_to_message.from_user.id,message.reply_to_message.from_user.first_name)
	elif len(ar)>1:
		ta=ar[1]
		if ta.startswith('@'):
			fo=get_ubu(ta.lstrip('@'))
			if not fo:await message.answer(_l('<i>Пользователь не найден!</i>'),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=ta
		elif ta.isdigit():tui=int(ta);tn=f"ID:{tui}"
		else:
			fo=get_ubu(ta)
			if not fo:await message.answer(_l('<i>Пользователь не найден!</i>'),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{ta}"
	else:tui=uid;tn=None
	get_user(tui)
	if upd_use(tui,mp_balance=amt):_adm_log(message.from_user,'zero_mp'if int(amt)==0 else'set_mp',target_id=tui,target_name=tn,details={'balance':for_num(amt),'currency':'MP'});await message.reply(_lf('<i>✅ Баланс MP {0} установлен на <b>{1} MP</b></i>',(_fmt(html.escape(get_udn(tui,tn)if tn is not None else _l('ваш')),'',-1),_fmt(for_num(amt),'',-1))),parse_mode=PM.HTML)
	else:await message.reply(_l('<i>Ошибка базы данных!</i>'),parse_mode=PM.HTML)
giveaways={}
act_giv={}
giv_cou=0
@dp.message(_inl_fil(lambda message:message.text and(message.text.lower().startswith('раздача')or message.text.lower().startswith('/раздача')or message.text.lower().startswith('роздача')or message.text.lower().startswith('/giveaway')or message.text.strip().lower()=='giveaway'or message.text.strip().lower().startswith('giveaway '))))
@_loc
async def cmd_giv(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()
	if len(ar)<3:await message.answer(_l('<i>Использование: раздача [сумма] [акт]\nПример: <code>раздача 10кк 10</code></i>'),parse_mode=PM.HTML);return
	amt=par_amo(ar[1])
	if amt is None or amt<=0:await message.answer(_l('<i>Неверная сумма! Пример: <code>раздача 10кк 10</code></i>'),parse_mode=PM.HTML);return
	try:
		ac=int(ar[2])
		if ac<=0:await message.answer(_l('<i>Количество активаций должно быть больше 0!</i>'),parse_mode=PM.HTML);return
	except ValueError:await message.answer(_l('<i>Количество активаций должно быть числом! Пример: <code>раздача 10кк 10</code></i>'),parse_mode=PM.HTML);return
	global giv_cou;giv_cou+=1;gid=giv_cou;cid=message.chat.id;og=act_giv.get(cid)
	if og and og in giveaways:giveaways[og]['is_active']=False
	giveaways[gid]={'chat_id':cid,'amount':amt,'total_activations':ac,'remaining_activations':ac,'claimed_users':set(),'is_active':True,'message_id':None};act_giv[cid]=gid;txt=_lf('<tg-emoji emoji-id="5287231198098117669">💰</tg-emoji>Новая раздача на <b>{0}</b> акт.\nСумма награды: <b>{1} m¢</b>\n\n<i>Чтобы забрать награду, нажми на кнопку ниже!</i>',(_fmt(ac,'',-1),_fmt(for_num(amt),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Взять'),callback_data=f"giveaway_claim_{gid}",style='success',icon_custom_emoji_id='5278467510604160626')]]);msg=await message.answer(text=txt,parse_mode=PM.HTML,reply_markup=kb);giveaways[gid]['message_id']=msg.message_id;_adm_log(message.from_user,'giveaway',details={'amount':for_num(amt),'currency':'mCoin','activations':ac})
	try:await bot.pin_chat_message(chat_id=cid,message_id=msg.message_id)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('giveaway_claim_')))
@_loc
async def pr_gi_cl(callback:types.CallbackQuery):
	try:gid=int(callback.data.split('_')[-1])
	except(ValueError,IndexError):await callback.answer(_l('Ошибка!'),show_alert=True);return
	uid=callback.from_user.id;cid=callback.message.chat.id;gi=giveaways.get(gid)
	if not gi:
		try:await callback.answer(_l('Эта раздача устарела!'),show_alert=True)
		except Exception:pass
		return
	cg=act_giv.get(cid)
	if cg!=gid or not gi['is_active']:
		try:await callback.answer(_l('Эта раздача устарела!'),show_alert=True)
		except Exception:pass
		return
	if uid in gi['claimed_users']:
		try:await callback.answer(_l('Вы уже забрали эту награду!'),show_alert=True)
		except Exception:pass
		return
	if gi['remaining_activations']<=0:
		try:await callback.answer(_l('Раздача окончена! Активации закончились.'),show_alert=True)
		except Exception:pass
		return
	gi['remaining_activations']-=1;gi['claimed_users'].add(uid);amt=gi['amount'];ud=get_user(uid);upd_use(uid,balance=ud['balance']+amt);un=html.escape(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок'));ul=f'<a href="tg://user?id={uid}">{un}</a>'
	try:await callback.message.reply(_lf('<i>{0}, вы получили <b>{1} m¢</b>!</i>',(_fmt(ul,'',-1),_fmt(for_num(amt),'',-1))),parse_mode=PM.HTML)
	except Exception:pass
	try:await callback.answer(_lf('Вы получили {0} m¢!',(_fmt(for_num(amt),'',-1),)))
	except Exception:pass
	if gi['remaining_activations']<=0:
		gi['is_active']=False
		try:ft=_lf('<tg-emoji emoji-id="5287231198098117669">💰</tg-emoji><b>Раздача окончена!</b>\nСумма награды: <b>{0} m¢</b>\nВсе {1} активаций были забраны.',(_fmt(for_num(amt),'',-1),_fmt(gi['total_activations'],'',-1)));await callback.message.edit_text(text=ft,parse_mode=PM.HTML,reply_markup=None)
		except Exception:pass
def _dem_key(user_id):return IKM(inline_keyboard=[[IKB(text=tr(user_id,'demo_enable'),callback_data='demo_on',style='success'),IKB(text=tr(user_id,'demo_disable'),callback_data='demo_off',style='danger')]])
def _set_dm(user_id,enabled):
	try:
		if enabled:ini_db(user_id);cursor.execute('INSERT INTO demo_modes (user_id, enabled, updated_at) VALUES (?, 1, ?) ON CONFLICT (user_id) DO UPDATE SET enabled = 1, updated_at = excluded.updated_at',(user_id,datetime.now().isoformat()))
		else:cursor.execute('DELETE FROM demo_modes WHERE user_id = ?',(user_id,))
		conn.commit();return True
	except Exception:return False
async def _sen_ds(target,user_id,edit=False):
	en=is_du(user_id);st=tr(user_id,'demo_on'if en else'demo_off');txt=f"{tr(user_id,"demo_title")}\n{tr(user_id,"demo_status",status=st)}\n{tr(user_id,"demo_balance",balance=for_num(demo_bal(user_id)))}\n\n{tr(user_id,"demo_description")}"
	if edit:
		try:await target.edit_text(txt,parse_mode=PM.HTML,reply_markup=_dem_key(user_id))
		except TBad as exc:
			if'message is not modified'not in str(exc).lower():raise
	else:await target.answer(txt,parse_mode=PM.HTML,reply_markup=_dem_key(user_id))
@dp.message(Command('demo','демо'))
@_loc
async def cmd_demo(message:types.Message):
	uid=message.from_user.id
	if message.chat.type!='private':await message.answer(f"<i>{tr(uid,"demo_only_private")}</i>",parse_mode=PM.HTML);return
	ar=(message.text or'').split()[1:]
	if ar and ar[0].lower()in('on','вкл','включить','1'):_set_dm(uid,True)
	elif ar and ar[0].lower()in('off','выкл','выключить','0'):_set_dm(uid,False)
	await _sen_ds(message,uid)
@dp.callback_query(_inl_fil(lambda c:c.data in('demo_on','demo_off')))
@_loc
async def pro_dt(callback:types.CallbackQuery):
	uid=callback.from_user.id
	if callback.message and callback.message.chat.type!='private':await callback.answer(tr(uid,'demo_only_private'),show_alert=True);return
	en=callback.data=='demo_on'
	if not _set_dm(uid,en):await callback.answer(_l('Не удалось сохранить режим.'),show_alert=True);return
	await _sen_ds(callback.message,uid,edit=True);await callback.answer(tr(uid,'demo_on'if en else'demo_off'))
set_np=set()
def _set_key(user_id):cfg=user_cfg(user_id);lng=cfg.get('language','ru');de=is_du(user_id);he=bool(cfg.get('hide_top_username'));ds=tr(user_id,'settings_demo_on'if de else'settings_demo_off');hs=tr(user_id,'settings_hide_yes'if he else'settings_hide_no');ni=cfg.get('bot_nickname')or tr(user_id,'settings_nickname_empty');return IKM(inline_keyboard=[[IKB(text=f"{tr(user_id,"settings_language")}: {LANA.get(lng,lng)}",callback_data='settings_languages',style='primary')],[IKB(text=f"{tr(user_id,"settings_demo")}: {ds}",callback_data='settings_demo_off'if de else'settings_demo_on',style='danger'if de else'success'),IKB(text=tr(user_id,'settings_demo_balance'),callback_data='settings_demo_info',style='primary')],[IKB(text=f"{tr(user_id,"settings_nickname")}: {str(ni)}",callback_data='settings_nickname',style='primary')],[IKB(text=tr(user_id,'settings_clear_name'),callback_data='settings_clear_nickname',style='danger')],[IKB(text=f"{tr(user_id,"settings_hide_top")}: {hs}",callback_data='settings_hide_top',style='primary')],[IKB(text=tr(user_id,'settings_back'),callback_data='settings_back')]])
def _set_tex(user_id):cfg=user_cfg(user_id);lng=cfg.get('language','ru');de=is_du(user_id);ni=cfg.get('bot_nickname')or tr(user_id,'settings_nickname_empty');hs=tr(user_id,'settings_hide_yes'if cfg.get('hide_top_username')else'settings_hide_no');ds=tr(user_id,'settings_demo_on'if de else'settings_demo_off');return f"""{tr(user_id,"settings_title")}

{tr(user_id,"settings_language")}: <b>{html.escape(LANA.get(lng,lng))}</b>
{tr(user_id,"settings_demo")}: <b>{ds}</b>
{tr(user_id,"settings_demo_balance")}: <b>{for_num(demo_bal(user_id))} m¢</b>
{tr(user_id,"settings_nickname")}: <b>{html.escape(str(ni))}</b>
{tr(user_id,"settings_hide_top")}: <b>{hs}</b>

{tr(user_id,"demo_description")}"""
def _lan_key(user_id):return IKM(inline_keyboard=[[IKB(text='Русский',callback_data='settings_lang_ru'),IKB(text='English',callback_data='settings_lang_en')],[IKB(text='Українська',callback_data='settings_lang_uk'),IKB(text='Қазақша',callback_data='settings_lang_kk')],[IKB(text=tr(user_id,'settings_back'),callback_data='settings_open')]])
def _lan_tex(user_id):lng=user_lang(user_id);return f"{tr(user_id,"language_title")}\n{tr(user_id,"language_current",language=html.escape(LANA.get(lng,lng)))}\n\n{tr(user_id,"language_prompt")}"
async def _sho_set(target,user_id,edit=False):
	txt=_set_tex(user_id);ma=_set_key(user_id)
	if edit:
		try:await target.edit_text(txt,parse_mode=PM.HTML,reply_markup=ma)
		except Exception:await target.answer(txt,parse_mode=PM.HTML,reply_markup=ma)
	else:await target.answer(txt,parse_mode=PM.HTML,reply_markup=ma)
@dp.message(Command('language','lang','язык','мова','тіл'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower().split()[0]in('/language','/lang','/язык','язык','language','lang','/мова','мова','/тіл','тіл')))
@_loc
async def cmd_lan(message:types.Message):
	uid=int(message.from_user.id);pa=(message.text or'').strip().split()
	if len(pa)>1:
		rl=pa[1].strip().lower()
		if rl in LANA or rl in('ua','kz'):se=_tl(rl);set_us(uid,language=se)
	await message.answer(_lan_tex(uid),parse_mode=PM.HTML,reply_markup=_lan_key(uid))
@dp.message(Command('settings','настройки','налаштування','баптаулар'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in('настройки','/настройки','/settings','settings','налаштування','/налаштування','баптаулар','/баптаулар')))
@_loc
async def cmd_sett(message:types.Message):
	if message.chat.type!='private':await message.answer(f"<i>{tr(message.from_user.id,"settings_private_only")}</i>",parse_mode=PM.HTML);return
	await _sho_set(message,int(message.from_user.id))
async def _han_sc(callback:types.CallbackQuery):
	uid=int(callback.from_user.id);d=str(callback.data or'')
	if d.startswith('settings_lang_'):
		lng=d.rsplit('_',1)[-1]
		if lng in LANA:set_us(uid,language=lng)
		if callback.message and callback.message.chat.type=='private':await _sho_set(callback.message,uid,edit=True)
		elif callback.message:
			try:await callback.message.edit_text(_lan_tex(uid),parse_mode=PM.HTML,reply_markup=_lan_key(uid))
			except Exception:pass
		await callback.answer(tr(uid,'settings_language_saved'));return
	if not callback.message or callback.message.chat.type!='private':await callback.answer(tr(uid,'settings_private_only'),show_alert=True);return
	if d=='settings_open':await _sho_set(callback.message,uid,edit=True)
	elif d=='settings_languages':await callback.message.edit_text(_lan_tex(uid),parse_mode=PM.HTML,reply_markup=_lan_key(uid))
	elif d in('settings_demo_on','settings_demo_off'):_set_dm(uid,d.endswith('_on'));await _sho_set(callback.message,uid,edit=True)
	elif d=='settings_demo_info':await callback.answer(f"{for_num(demo_bal(uid))} m¢",show_alert=True);return
	elif d=='settings_hide_top':cur=user_cfg(uid);set_us(uid,hide_top_username=not cur.get('hide_top_username'));await _sho_set(callback.message,uid,edit=True)
	elif d=='settings_nickname':set_np.add(uid);await callback.message.answer(tr(uid,'settings_name_prompt'),parse_mode=PM.HTML)
	elif d=='settings_clear_nickname':set_us(uid,bot_nickname=None);await _sho_set(callback.message,uid,edit=True)
	elif d=='settings_back':
		try:await callback.message.delete()
		except Exception:pass
	await callback.answer()
@dp.callback_query(_inl_fil(lambda callback:bool(callback.data and(callback.data=='settings_open'or callback.data.startswith('settings_')))))
@_loc
async def pr_se_ca(callback:types.CallbackQuery):await _han_sc(callback)
def _set_pf(message):return bool(message.from_user and message.chat and message.chat.type=='private'and message.from_user.id in set_np)
async def _han_st(message:types.Message):
	uid=int(message.from_user.id);set_np.discard(uid);v=(message.text or'').strip()
	if v.lower()in{'сброс','сбросить','reset','clear','тазалау','скинути','очистити'}:set_us(uid,bot_nickname=None);await message.answer(tr(uid,'settings_name_cleared'),parse_mode=PM.HTML)
	elif not 2<=len(v)<=32 or'\n'in v:await message.answer(tr(uid,'settings_name_invalid'),parse_mode=PM.HTML)
	else:set_us(uid,bot_nickname=v);await message.answer(tr(uid,'settings_name_saved'),parse_mode=PM.HTML)
	await _sho_set(message,uid)
def res_uia(raw):
	raw=(raw or'').strip()
	if raw.isdigit():return int(raw)
	fo=get_ubu(raw.lstrip('@'));return fo['user_id']if fo else None
@dp.message(Command('owners','owner','овнеры','овнер'))
@_loc
async def cmd_own(message:types.Message):
	if not is_admin(message.from_user.id):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ot=', '.join(f"<code>{uid}</code>"for uid in sorted(OWID));await message.answer(_lf('<b>👑 Owners</b>\n{0}\n\nАдминистраторов: <b>{1}</b>\nЛимит 0 означает безлимит. Изменять лимиты и права могут только owners.',(_fmt(ot,'',-1),_fmt(len(ADMINS),'',-1))),parse_mode=PM.HTML)
adm_cs={}
adm_ls={}
def _adm_ci(owner_id):return sorted({int(uid)for uid in adm_cs.get(owner_id,set())if uid in ADMINS and not is_owner(uid)})
@_loc
def _adm_ck(owner_id):
	se=set(_adm_ci(owner_id));ro=[]
	for aid in ADMINS:
		if is_owner(aid):ro.append([IKB(text=f"👑 {aid} · {_l("Владелец")}",callback_data='admctl_noop',style='primary')])
		else:ma='✅'if aid in se else'⬜';ro.append([IKB(text=f"{ma} {aid}",callback_data=f"admctl_sel_{aid}",style='primary')])
	ro.extend([[IKB(text=_l('Выбрать всех'),callback_data='admctl_sel_all',style='primary'),IKB(text=_l('Снять выбор'),callback_data='admctl_sel_clear',style='danger')],[IKB(text=_lf('Настроить выбранных ({0})',(_fmt(len(se),'',-1),)),callback_data='admctl_actions',style='success')]]);return IKM(inline_keyboard=ro)
@_loc
def _adm_ct(owner_id):se=_adm_ci(owner_id);return _lf('<b>🛡 Контроль администраторов</b>\nВыберите одного или сразу нескольких обычных администраторов. Owners не ограничиваются и отображаются отдельно.\n\nВыбрано: <b>{0}</b>\nПосле выбора можно массово включить или отключить права. Лимиты задаются командами <code>/adminlimit</code> — их можно применять к списку ID через запятую.',(_fmt(len(se),'',-1),))
@_loc
def _adm_ak(owner_id):
	se=_adm_ci(owner_id)
	if not se:return IKM(inline_keyboard=[[IKB(text=_l('← К выбору администраторов'),callback_data='admctl_back',style='primary')]])
	return IKM(inline_keyboard=[[IKB(text=_l('✅ Бан разрешить'),callback_data='admctl_perm_ban_1',style='success'),IKB(text=_l('⛔ Бан запретить'),callback_data='admctl_perm_ban_0',style='danger')],[IKB(text=_l('✅ Передачи разрешить'),callback_data='admctl_perm_transfer_1',style='success'),IKB(text=_l('⛔ Передачи запретить'),callback_data='admctl_perm_transfer_0',style='danger')],[IKB(text=_l('✅ Выдачу разрешить'),callback_data='admctl_perm_issue_1',style='success'),IKB(text=_l('⛔ Выдачу запретить'),callback_data='admctl_perm_issue_0',style='danger')],[IKB(text=_l('✅ Set разрешить'),callback_data='admctl_perm_set_1',style='success'),IKB(text=_l('⛔ Set запретить'),callback_data='admctl_perm_set_0',style='danger')],[IKB(text=_l('✅ MP-переводы разрешить'),callback_data='admctl_perm_mp_transfer_1',style='success'),IKB(text=_l('⛔ MP-переводы запретить'),callback_data='admctl_perm_mp_transfer_0',style='danger')],[IKB(text=_l('✅ MP-выдачу разрешить'),callback_data='admctl_perm_mp_issue_1',style='success'),IKB(text=_l('⛔ MP-выдачу запретить'),callback_data='admctl_perm_mp_issue_0',style='danger')],[IKB(text=_l('📊 Изменить лимиты'),callback_data='admctl_limit_start',style='primary')],[IKB(text=_l('← Назад к выбору'),callback_data='admctl_back',style='primary')]])
@dp.message(Command('adminlist','списокадминов','админы'))
@_loc
async def cmd_al(message:types.Message):
	if not is_owner(message.from_user.id):await message.answer(_l('<i>Только owners могут просматривать настройки администраторов.</i>'),parse_mode=PM.HTML);return
	li=[_l('<b>🛡 Настройки администраторов</b>')]
	for aid in ADMINS:
		co=get_ac(aid);ro='👑 '+_l('Владелец')if is_owner(aid)else _l('Администратор');pe=[]
		for(key,la)in(('can_ban',_l('бан')),('can_transfer',_l('передачи')),('can_issue',_l('выдача')),('can_set',_l('установка')),('can_mp_transfer',_l('MP-передачи')),('can_mp_issue',_l('MP-выдача'))):
			if co.get(key):pe.append(la)
		li.append(_lf('\n• <code>{0}</code> — {1}\n  mCoin передача: {2}/д.\n  mCoin выдача: {3}/д.\n  MP передача: {4}/д.\n  MP выдача: {5}/д.\n  права: {6}',(_fmt(aid,'',-1),_fmt(ro,'',-1),_fmt(for_num(co.get('transfer_limit',0))if co.get('transfer_limit',0)else'∞','',-1),_fmt(for_num(co.get('issue_limit',0))if co.get('issue_limit',0)else'∞','',-1),_fmt(for_num(co.get('mp_transfer_limit',0))if co.get('mp_transfer_limit',0)else'∞','',-1),_fmt(for_num(co.get('mp_issue_limit',0))if co.get('mp_issue_limit',0)else'∞','',-1),_fmt(', '.join(pe)if pe else _l('нет'),'',-1))))
	await message.answer(''.join(li),parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('⚙️ Контролировать администраторов'),callback_data='admctl_open',style='primary')]]))
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('admctl_')))
@_loc
async def pro_acc(callback:types.CallbackQuery):
	oi=callback.from_user.id
	if not is_owner(oi):await callback.answer(_l('Только owners могут управлять администраторами.'),show_alert=True);return
	d=callback.data;se=adm_cs.setdefault(oi,set())
	if d=='admctl_open':await callback.message.edit_text(_adm_ct(oi),parse_mode=PM.HTML,reply_markup=_adm_ck(oi))
	elif d=='admctl_sel_all':se.clear();se.update(uid for uid in ADMINS if not is_owner(uid));await callback.message.edit_reply_markup(reply_markup=_adm_ck(oi))
	elif d=='admctl_sel_clear':se.clear();await callback.message.edit_reply_markup(reply_markup=_adm_ck(oi))
	elif d.startswith('admctl_sel_'):
		ri=d[len('admctl_sel_'):]
		if ri.isdigit()and int(ri)in ADMINS and not is_owner(int(ri)):
			aid=int(ri)
			if aid in se:se.remove(aid)
			else:se.add(aid)
		await callback.message.edit_reply_markup(reply_markup=_adm_ck(oi))
	elif d=='admctl_actions':
		ta=_adm_ci(oi)
		if not ta:await callback.answer(_l('Сначала выберите хотя бы одного администратора.'),show_alert=True);return
		await callback.message.edit_text(_lf('<b>⚙️ Массовое управление</b>\nВыбрано администраторов: <code>{0}</code>\n\nНажмите действие — оно применится ко всем выбранным. Лимиты можно назначить командой из отдельной кнопки.',(_fmt(', '.join(str(x)for x in ta),'',-1),)),parse_mode=PM.HTML,reply_markup=_adm_ak(oi))
	elif d.startswith('admctl_perm_'):
		pa=d[len('admctl_perm_'):];pe,fl=pa.rsplit('_',1)if'_'in pa else('','')
		if fl in('0','1')and pe in _APC:
			en=fl=='1';ta=_adm_ci(oi);do=0
			for aid in ta:
				if set_ap(aid,pe,en,oi):do+=1;_adm_log(callback.from_user,'admin_permission',target_id=aid,details={'permission':pe,'enabled':en})
			await callback.message.edit_text(_lf('<b>✅ Готово</b>\nПраво <b>{0}</b> {1} для {2} администраторов.',(_fmt(html.escape(pe),'',-1),_fmt(_l('разрешено')if en else _l('запрещено'),'',-1),_fmt(do,'',-1))),parse_mode=PM.HTML,reply_markup=_adm_ak(oi))
	elif d in('admctl_limit_help','admctl_limit_start'):
		ta=_adm_ci(oi)
		if not ta:await callback.answer(_l('Сначала выберите администраторов.'),show_alert=True);return
		adm_ls[oi]={'targets':ta,'kind':None};await callback.message.edit_text(_lf('<b>📊 Изменение суточных лимитов</b>\nВыбраны: <code>{0}</code>\nВыберите тип операции, затем отправьте сумму. 0 — безлимит.',(_fmt(', '.join(str(x)for x in ta),'',-1),)),parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('mCoin передачи'),callback_data='admctl_limit_kind_transfer',style='primary'),IKB(text=_l('mCoin выдача'),callback_data='admctl_limit_kind_issue',style='primary')],[IKB(text=_l('MP передачи'),callback_data='admctl_limit_kind_mp_transfer',style='primary'),IKB(text=_l('MP выдача'),callback_data='admctl_limit_kind_mp_issue',style='primary')],[IKB(text=_l('Оба mCoin'),callback_data='admctl_limit_kind_both',style='primary'),IKB(text=_l('Все операции'),callback_data='admctl_limit_kind_all',style='primary')],[IKB(text=_l('← Назад'),callback_data='admctl_back',style='primary')]]))
	elif d.startswith('admctl_limit_kind_'):
		ki=d[len('admctl_limit_kind_'):];se2=adm_ls.get(oi)
		if not se2 or ki not in('transfer','issue','mp_transfer','mp_issue','both','all'):await callback.answer(_l('Сессия устарела.'),show_alert=True);return
		se2['kind']=ki;await callback.message.edit_text(_lf('<b>Введите сумму лимита</b>\nТип: <code>{0}</code>\nПример: <code>10кк</code>. Для снятия лимита отправьте <code>0</code>.',(_fmt(html.escape(ki),'',-1),)),parse_mode=PM.HTML,reply_markup=IKM(inline_keyboard=[[IKB(text=_l('← Назад к выбору типа'),callback_data='admctl_limit_start',style='primary')]]))
	elif d=='admctl_back':await callback.message.edit_text(_adm_ct(oi),parse_mode=PM.HTML,reply_markup=_adm_ck(oi))
	await callback.answer()
@dp.message(_inl_fil(lambda message:message.from_user and message.from_user.id in adm_ls and message.text))
@_loc
async def pro_ali(message:types.Message):
	oi=message.from_user.id
	if not is_owner(oi):adm_ls.pop(oi,None);return
	se=adm_ls.get(oi)or{};ki=se.get('kind')
	if not ki:return
	ra=(message.text or'').strip().lower()
	if ra in('0','off','нет','безлимит','unlimited','∞'):amt=0
	else:
		amt=par_amo(ra)
		if amt is None or amt<0:await message.reply(_l('<i>Неверная сумма. Отправьте число, например <code>10кк</code>, или <code>0</code>.</i>'),parse_mode=PM.HTML);return
	ch=[]
	for uid in se.get('targets',[]):
		if set_al(uid,ki,amt,oi):ch.append(uid);_adm_log(message.from_user,'admin_limit',target_id=uid,details={'kind':ki,'value':'∞'if not amt else for_num(amt)})
	adm_ls.pop(oi,None)
	if not ch:await message.reply(_l('<i>Ошибка базы данных!</i>'),parse_mode=PM.HTML);return
	await message.reply(_lf('<i>✅ Лимит <b>{0}</b> для <code>{1}</code>: <b>{2}</b> в сутки.</i>',(_fmt(html.escape(ki),'',-1),_fmt(', '.join(str(x)for x in ch),'',-1),_fmt(for_num(amt)if amt else _l('безлимит'),'',-1))),parse_mode=PM.HTML)
@dp.message(Command('adminlimit','админлимит','admin_limit'))
@_loc
async def cm_ad_li(message:types.Message):
	if not is_owner(message.from_user.id):await message.answer(_l('<i>Только owners могут назначать лимиты.</i>'),parse_mode=PM.HTML);return
	ar=(message.text or'').split()[1:]
	if len(ar)<2:await message.answer(_l('<i>Использование:\n<code>/adminlimit ID[,ID] transfer 10кк</code> — mCoin передача\n<code>/adminlimit ID[,ID] issue 10кк</code> — mCoin выдача\n<code>/adminlimit ID[,ID] mp_transfer 1000</code> — MP передача\n<code>/adminlimit ID[,ID] mp_issue 1000</code> — MP выдача\n<code>both</code> — оба mCoin, <code>all</code> — все четыре, 0 — безлимит.</i>'),parse_mode=PM.HTML);return
	ti=[]
	for ri in ar[0].split(','):
		ti3=res_uia(ri)
		if ti3 is None or ti3 not in ADMINS or is_owner(ti3):await message.answer(_l('<i>Укажите ID обычных администраторов, не owners.</i>'),parse_mode=PM.HTML);return
		ti.append(ti3)
	if len(ar)==2:ki,ra='both',ar[1]
	else:ki,ra=ar[1].lower(),ar[2]
	ki={'передача':'transfer','перевод':'transfer','выдача':'issue','add':'issue','оба':'both','mptransfer':'mp_transfer','mp-передача':'mp_transfer','mpвыдача':'mp_issue','mpissue':'mp_issue','mp-оба':'mp_both','все':'all'}.get(ki,ki)
	if ki not in('transfer','issue','both','mp_transfer','mp_issue','mp_both','all'):await message.answer(_l('<i>Тип: transfer, issue, both, mp_transfer, mp_issue, mp_both или all.</i>'),parse_mode=PM.HTML);return
	if ra.lower()in('0','off','нет','безлимит','unlimited','∞'):amt=0
	else:
		amt=par_amo(ra)
		if amt is None or amt<0:await message.answer(_l('<i>Неверная сумма лимита.</i>'),parse_mode=PM.HTML);return
	ch=[]
	for uid in ti:
		if set_al(uid,ki,amt,message.from_user.id):ch.append(uid);_adm_log(message.from_user,'admin_limit',target_id=uid,details={'kind':ki,'value':'∞'if not amt else for_num(amt)})
	if not ch:await message.answer(_l('<i>Ошибка базы данных!</i>'),parse_mode=PM.HTML);return
	ti2={'transfer':_l('mCoin передачи'),'issue':_l('mCoin выдачи'),'both':_l('mCoin передачи и выдачи'),'mp_transfer':_l('MP передачи'),'mp_issue':_l('MP выдачи'),'mp_both':_l('MP передачи и выдачи'),'all':_l('все операции')}[ki];await message.answer(_lf('<i>✅ Для {0} администраторов (<code>{1}</code>) установлен лимит {2}: <b>{3}</b> в сутки.</i>',(_fmt(len(ch),'',-1),_fmt(', '.join(str(x)for x in ch),'',-1),_fmt(ti2,'',-1),_fmt(for_num(amt)if amt else _l('безлимит'),'',-1))),parse_mode=PM.HTML)
@dp.message(Command('adminperm','админправа','adminrights'))
@_loc
async def cmd_ap(message:types.Message):
	if not is_owner(message.from_user.id):await message.answer(_l('<i>Только owners могут изменять права администраторов.</i>'),parse_mode=PM.HTML);return
	ar=(message.text or'').split()[1:]
	if len(ar)<3:await message.answer(_l('<i>Использование: <code>/adminperm ID[,ID] право on/off</code>\nПрава: <code>ban</code>, <code>transfer</code>, <code>issue</code>, <code>set</code>, <code>mp_transfer</code>, <code>mp_issue</code>.</i>'),parse_mode=PM.HTML);return
	ti=[]
	for ri in ar[0].split(','):
		ti2=res_uia(ri)
		if ti2 is None or ti2 not in ADMINS or is_owner(ti2):await message.answer(_l('<i>Укажите ID обычных администраторов, не owners.</i>'),parse_mode=PM.HTML);return
		ti.append(ti2)
	pe={'бан':'ban','передачи':'transfer','выдача':'issue','добавление':'issue','установка':'set','мп_передачи':'mp_transfer','mp-передачи':'mp_transfer','mp_transfer':'mp_transfer','мп_выдача':'mp_issue','mp-выдача':'mp_issue','mp_issue':'mp_issue'}.get(ar[1].lower(),ar[1].lower())
	if pe not in _APC:await message.answer(_l('<i>Неизвестное право. Доступны: ban, transfer, issue, set, mp_transfer, mp_issue.</i>'),parse_mode=PM.HTML);return
	if ar[2].lower()not in('on','1','да','yes','вкл','разрешить','off','0','нет','no','выкл','запретить'):await message.answer(_l('<i>Укажите on или off.</i>'),parse_mode=PM.HTML);return
	en=ar[2].lower()in('on','1','да','yes','вкл','разрешить');ch=[]
	for uid in ti:
		if set_ap(uid,pe,en,message.from_user.id):ch.append(uid);_adm_log(message.from_user,'admin_permission',target_id=uid,details={'permission':pe,'enabled':en})
	if not ch:await message.answer(_l('<i>Ошибка базы данных!</i>'),parse_mode=PM.HTML);return
	await message.answer(_lf('<i>✅ Право <b>{0}</b> {1} для <code>{2}</code>.</i>',(_fmt(html.escape(pe),'',-1),_fmt(_l('разрешено')if en else _l('запрещено'),'',-1),_fmt(', '.join(str(x)for x in ch),'',-1))),parse_mode=PM.HTML)
@dp.message(Command('ban','бан'))
@_loc
async def cmd_ban(message:types.Message):
	uid=message.from_user.id
	if not adm_hp(uid,'ban'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:];tui=None;tn=None;re=_l('Не указана');ds=None
	if message.reply_to_message and message.reply_to_message.from_user:
		tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Пользователь')
		if len(ar)==0:await message.answer(_l('<i>Использование: /ban &lt;причина&gt; &lt;время&gt;\nПример: <code>/ban спам 1ч</code> или <code>/ban нг</code></i>'),parse_mode=PM.HTML);return
		elif len(ar)==1:ds=ar[0]
		else:ds=ar[-1];re=' '.join(ar[:-1])
	else:
		if len(ar)<2:await message.answer(_l('<i>Использование: /ban &lt;username/id&gt; &lt;причина&gt; &lt;время&gt;\nПример: <code>/ban @username спам 1ч</code> или <code>/ban @username нг</code></i>'),parse_mode=PM.HTML);return
		ta=ar[0]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.answer(_lf('<i>Пользователь @{0} не найден в базе бота!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=f"ID:{tui}"
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.answer(_lf('<i>Пользователь {0} не найден!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
		if len(ar)==2:ds=ar[1]
		else:ds=ar[-1];re=' '.join(ar[1:-1])
	if tui==uid:await message.answer(_l('<i>Вы не можете забанить самого себя!</i>'),parse_mode=PM.HTML);return
	if int(tui)==OID:await message.answer(_l('<i>Нельзя забанить администратора!</i>'),parse_mode=PM.HTML);return
	if tui in ADMINS and int(uid)!=OID:await message.answer(_l('<i>Нельзя забанить администратора!</i>'),parse_mode=PM.HTML);return
	de,ip=par_bd(ds)
	if not ip:
		if de is None:await message.answer(_l('<i>Неверный формат времени! Пример: <code>5мин</code>, <code>1ч</code>, <code>24ч</code>, <code>7д</code>, <code>нг</code></i>'),parse_mode=PM.HTML);return
		if de<timedelta(minutes=5):await message.answer(_l('<i>Минимальный бан — 5 минут!</i>'),parse_mode=PM.HTML);return
		ud=datetime.now()+de;ut=ud.strftime('%d/%m/%Y')
	else:ud=None;ut=_l('навсегда')
	if ban_user(tui,re,ud,ip):
		_adm_log(message.from_user,'ban',target_id=tui,target_name=tn,details={'reason':re,'until':ut});an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>'
		if ip:await message.answer(_lf('<i>{0}, пользователь {1} успешно забанен навсегда по причине: {2}</i>',(_fmt(al,'',-1),_fmt(tl,'',-1),_fmt(re,'',-1))),parse_mode=PM.HTML)
		else:await message.answer(_lf('<i>{0}, пользователь {1} успешно забанен до {2} по причине: {3}</i>',(_fmt(al,'',-1),_fmt(tl,'',-1),_fmt(ut,'',-1),_fmt(re,'',-1))),parse_mode=PM.HTML)
	else:await message.answer(_l('<i>Ошибка при блокировке пользователя!</i>'),parse_mode=PM.HTML)
@dp.message(Command('unban','разбан'))
@_loc
async def cmd_unban(message:types.Message):
	uid=message.from_user.id
	if not adm_hp(uid,'ban'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:];tui=None;tn=None
	if message.reply_to_message and message.reply_to_message.from_user:tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Пользователь')
	elif ar:
		ta=ar[0]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.answer(_lf('<i>Пользователь @{0} не найден!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=f"ID:{tui}"
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.answer(_lf('<i>Пользователь {0} не найден!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:await message.answer(_l('<i>Использование: /unban <username/id> или в ответ на сообщение</i>'),parse_mode=PM.HTML);return
	if unb_use(tui):_adm_log(message.from_user,'unban',target_id=tui,target_name=tn);an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>';await message.answer(_lf('<i>{0}, пользователь {1} успешно разбанен.</i>',(_fmt(al,'',-1),_fmt(tl,'',-1))),parse_mode=PM.HTML)
	else:await message.answer(_l('<i>Ошибка при разбане пользователя!</i>'),parse_mode=PM.HTML)
@dp.message(Command('tban'))
@_loc
async def cmd_tban(message:types.Message):
	uid=message.from_user.id
	if not adm_hp(uid,'ban'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:];tui=None;tn=None
	if message.reply_to_message and message.reply_to_message.from_user:tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Пользователь')
	elif ar:
		ta=ar[0]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.answer(_lf('<i>Пользователь @{0} не найден в базе бота!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.answer(_lf('<i>Пользователь {0} не найден!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:tui=uid;tn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Администратор')
	if not ban_ut(tui):await message.answer(_l('<i>Ошибка при блокировке пользователя!</i>'),parse_mode=PM.HTML);return
	_adm_log(message.from_user,'top_ban',target_id=tui,target_name=tn);an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>';await message.answer(_lf('<i>{0}, пользователь {1} успешно заблокирован в топе! 🚫</i>',(_fmt(al,'',-1),_fmt(tl,'',-1))),parse_mode=PM.HTML)
@dp.message(Command('untban','untopban'))
@_loc
async def cmd_unt(message:types.Message):
	uid=message.from_user.id
	if not adm_hp(uid,'ban'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:];tui=None;tn=None
	if message.reply_to_message and message.reply_to_message.from_user:tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Пользователь')
	elif ar:
		ta=ar[0]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.answer(_lf('<i>Пользователь @{0} не найден!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.answer(_lf('<i>Пользователь {0} не найден!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:tui=uid;tn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Администратор')
	if not unb_ut(tui):await message.answer(_l('<i>Ошибка при разбане пользователя!</i>'),parse_mode=PM.HTML);return
	_adm_log(message.from_user,'top_unban',target_id=tui,target_name=tn);an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>';await message.answer(_lf('<i>{0}, пользователь {1} успешно разблокирован в топе! ✅</i>',(_fmt(al,'',-1),_fmt(tl,'',-1))),parse_mode=PM.HTML)
@dp.message(Command('trban'))
@_loc
async def cmd_trban(message:types.Message):
	uid=message.from_user.id
	if not adm_hp(uid,'ban'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:];tui=None;tn=None
	if message.reply_to_message and message.reply_to_message.from_user:tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Пользователь')
	elif ar:
		ta=ar[0]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.answer(_lf('<i>Пользователь @{0} не найден в базе бота!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.answer(_lf('<i>Пользователь {0} не найден!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:tui=uid;tn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Администратор')
	if not ba_us_tr(tui):await message.answer(_l('<i>Ошибка при блокировке пользователя!</i>'),parse_mode=PM.HTML);return
	_adm_log(message.from_user,'transfer_ban',target_id=tui,target_name=tn);an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>';await message.answer(_lf('<i>{0}, пользователю {1} успешно заблокированы переводы! 🚫</i>',(_fmt(al,'',-1),_fmt(tl,'',-1))),parse_mode=PM.HTML)
@dp.message(Command('untrban'))
@_loc
async def cm_un(message:types.Message):
	uid=message.from_user.id
	if not adm_hp(uid,'ban'):await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:];tui=None;tn=None
	if message.reply_to_message and message.reply_to_message.from_user:tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Пользователь')
	elif ar:
		ta=ar[0]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.answer(_lf('<i>Пользователь @{0} не найден!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.answer(_lf('<i>Пользователь {0} не найден!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:tui=uid;tn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Администратор')
	if not un_us_tr(tui):await message.answer(_l('<i>Ошибка при разбане пользователя!</i>'),parse_mode=PM.HTML);return
	_adm_log(message.from_user,'transfer_unban',target_id=tui,target_name=tn);an=html.escape(get_udn(message.from_user.id,message.from_user.first_name)or _l('Админ'));al=f'<a href="tg://user?id={uid}">{an}</a>';tl=f'<a href="tg://user?id={tui}">{html.escape(get_udn(tui,tn))}</a>';await message.answer(_lf('<i>{0}, пользователю {1} успешно разблокированы переводы! ✅</i>',(_fmt(al,'',-1),_fmt(tl,'',-1))),parse_mode=PM.HTML)
@dp.message(Command('get','гет'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower().split()[0]in['гет','get','/get','/гет']))
@_loc
async def cmd_get(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	txt=(message.text or'').strip();pa=txt.split();tui=None;tun=None;tu=None
	if message.reply_to_message and message.reply_to_message.from_user:tu2=message.reply_to_message.from_user;tui=tu2.id;tun=get_udn(tu2.id,tu2.first_name)or _l('Игрок');tu=tu2.username
	elif len(pa)>1:
		arg=pa[1]
		if arg.startswith('@'):
			un=arg.lstrip('@');fo=get_ubu(un)
			if not fo:await message.reply(_lf('<i>Пользователь @{0} не найден в базе бота!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tu=un;tun=f"@{un}"
		elif arg.isdigit():tui=int(arg);tun=get_udn(tui);tu=tun.lstrip('@')if tun.startswith('@')else None
		else:
			fo=get_ubu(arg)
			if fo:tui=fo['user_id'];tu=arg;tun=f"@{arg}"
			else:await message.reply(_lf('<i>Пользователь {0} не найден в базе бота!</i>',(_fmt(arg,'',-1),)),parse_mode=PM.HTML);return
	else:tui=uid;tun=get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок');tu=message.from_user.username
	ud=get_user(tui);bal=ud.get('balance',0);rd=ud.get('registered_at')
	if not rd:
		try:
			cursor.execute('SELECT created_at FROM games_history WHERE user_id = ? ORDER BY id ASC LIMIT 1',(tui,));fg=cursor.fetchone()
			if fg and fg[0]:rd=fg[0]
			else:rd=_l('Неизвестно')
		except Exception:rd=_l('Неизвестно')
	bi=che_ub(tui)
	if bi:bs=_lf('🚫 <b>Заблокирован</b>\n<blockquote>Причина: {0}\nСрок: {1}</blockquote>',(_fmt(bi['reason'],'',-1),_fmt(_l('Навсегда')if bi.get('is_perm')else bi['until_str'],'',-1)))
	else:bs=_l('✅ <b>Активен (не заблокирован)</b>')
	tbs=_l('🚫 <b>Заблокирован в топе</b>')if is_tb(tui)else _l('✅ <b>В топе доступен</b>');tbs2=_l('🚫 <b>Переводы заблокированы</b>')if is_tr_ba(tui)else _l('✅ <b>Переводы доступны</b>');lg=get_lg(tui);gn={'mines':('💣',_l('Мины')),'tower':('🛕',_l('Башня')),'qwak':('🐸',_l('Квак')),'diamonds':('💠',_l('Алмазы')),'crash':('🚀',_l('Краш')),'pick':('⛏️',_l('Кирка')),'upgrade':('⏫','Апгрейдер'),'slots':('🎰',_l('Слоты')),'bowling':('🎳',_l('Боулинг')),'dice':('🎲',_l('Кубик')),'coin':('🪙',_l('Монетка')),'chest':('🧰',_l('Сундук')),'fishing':('🎣',_l('Рыбалка')),'scratch':('🎫',_l('Скретч')),'roulette':('🎱',_l('Рулетка')),'darts':('🎯',_l('Дартс')),'basketball':('🏀',_l('Баскетбол')),'football':('⚽',_l('Футбол')),'twentyone':('🃏',_l('21 (Очко)'))}
	if lg:
		gi,gn2=gn.get(lg['game_type'],('🎮',lg['game_type']))
		if lg['result']=='win':rs=_lf('✅ Выигрыш (<b>+{0} m¢</b>)',(_fmt(for_num(lg['win_amount']),'',-1),))
		elif lg['result']=='draw':rs=_lf('🤝 Ничья (<b>{0} m¢</b>)',(_fmt(for_num(lg['win_amount']),'',-1),))
		elif lg['result']=='expired':rs=_l('💾 Отменена (таймаут)')
		else:rs=_l('❌ Проигрыш')
		lgs=_lf('{0} <b>{1}</b> | <i>{2}</i>\n<blockquote>Ставка: <b>{3} m¢</b>\nРезультат: {4}</blockquote>',(_fmt(gi,'',-1),_fmt(gn2,'',-1),_fmt(lg['created_at'],'',-1),_fmt(for_num(lg['bet']),'',-1),_fmt(rs,'',-1)))
	else:lgs=_l('<blockquote><i>Нет сыгранных игр</i></blockquote>')
	ctn=html.escape(get_udn(tui,tun))
	if tu:ctu=html.escape(str(tu));um=f'<a href="tg://user?id={tui}">{ctn}</a> (@{ctu})'
	else:um=f'<a href="tg://user?id={tui}">{ctn}</a>'
	mb=ud.get('mp_balance',0)or 0;ml=get_uml(ud,tui);mls='∞'if ml is None else for_num(ml);mb2=ud.get('max_balance')if ud.get('max_balance')is not None else bal;gc=ud.get('games',0)or 0;la=ud.get('lost',0)or 0;it=_lf('<tg-emoji emoji-id="5465665476971471368">👤</tg-emoji> <b>Информация о пользователе:</b>\n<blockquote>Игрок: {0}\nID: <code>{1}</code></blockquote>\n<code>·····················</code>\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> <b>Баланс:</b> <b>{2} m¢</b>\n💎 <b>MP Баланс:</b> <b>{3} MP</b> (Лимит: {4}/д.)\n📅 <b>Регистрация:</b> <i>{5}</i>\n👑 <b>Рекорды:</b>\n<blockquote>• Макс. баланс: <b>{6} m¢</b>\n• Сыграно игр: <b>{7}</b>\n• Проиграно: <b>{8} m¢</b></blockquote>\n🛡 <b>Статус бана:</b> {9}\n🏆 <b>Статус топа:</b> {10}\n💳 <b>Статус переводов:</b> {11}\n<code>·····················</code>\n🕹 <b>Последняя игра:</b>\n{12}',(_fmt(um,'',-1),_fmt(tui,'',-1),_fmt(for_num(bal),'',-1),_fmt(for_num(mb),'',-1),_fmt(mls,'',-1),_fmt(rd,'',-1),_fmt(for_num(mb2),'',-1),_fmt(for_num(gc),'',-1),_fmt(for_num(la),'',-1),_fmt(bs,'',-1),_fmt(tbs,'',-1),_fmt(tbs2,'',-1),_fmt(lgs,'',-1)));gk=IKM(inline_keyboard=[[IKB(text=_l('🗑 Сбросить рекорды'),callback_data=f"adm_reset_rec_{tui}"),IKB(text=_l('📜 История переводов'),callback_data=f"thist_{tui}_1")]]);await message.reply(it,reply_markup=gk,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('adm_reset_rec_')))
@_loc
async def pro_arr(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:await callback.answer(_l('У вас нет прав администратора!'),show_alert=True);return
	try:tui=int(callback.data.split('_')[-1])
	except Exception:await callback.answer(_l('Ошибка пользователя!'),show_alert=True);return
	ud=get_user(tui);cb=ud.get('balance',0)
	if not upd_use(tui,max_balance=cb,games=0,lost=0):await callback.answer(_l('Ошибка базы данных!'),show_alert=True);return
	_adm_log(callback.from_user,'reset_record',target_id=tui,details={'field':'all'});await callback.answer(_l('✅ Рекорды пользователя успешно сброшены!'),show_alert=True);tn=get_udn(tui)
	try:await callback.message.reply(_lf('<i>✅ Рекорды пользователя <b>{0}</b> (<code>{1}</code>) сброшены!\n• Макс. баланс: {2} m¢\n• Сыграно игр: 0\n• Проиграно: 0 m¢</i>',(_fmt(html.escape(get_udn(tui,tn)),'',-1),_fmt(tui,'',-1),_fmt(for_num(cb),'',-1))),parse_mode=PM.HTML)
	except Exception:pass
@_loc
def bui_tm(target_user_id,target_name,page=1):
	tc=get_utc(target_user_id);pp=5;tp=max(1,(tc+pp-1)//pp)
	if page>tp:page=tp
	if page<1:page=1
	of=(page-1)*pp;ro=get_ut(target_user_id,limit=pp,offset=of);ctn=html.escape(get_udn(target_user_id,target_name));tl=f'<a href="tg://user?id={target_user_id}">{ctn}</a>';txt=_lf('💳 <b>История переводов:</b> {0} (<code>{1}</code>)\n<code>·····················</code>\n',(_fmt(tl,'',-1),_fmt(target_user_id,'',-1)))
	if not ro:txt+=_l('<i>Переводов не найдено.</i>\n')
	else:
		for(idx,(tid,si,ri,amt,co,ds))in enumerate(ro):
			if si==target_user_id:on=html.escape(get_udn(ri));ol=f'<a href="tg://user?id={ri}">{on}</a>';txt+=_lf('📤 <b>Перевод игроку:</b> {0}\n<blockquote>💰 Сумма: <b>{1} m¢</b> (ком.: {2} m¢)\n📅 Дата: <i>{3}</i></blockquote>\n',(_fmt(ol,'',-1),_fmt(for_num(amt),'',-1),_fmt(for_num(co),'',-1),_fmt(ds,'',-1)))
			else:on=html.escape(get_udn(si));ol=f'<a href="tg://user?id={si}">{on}</a>';txt+=_lf('📥 <b>Получено от:</b> {0}\n<blockquote>💰 Сумма: <b>{1} m¢</b>\n📅 Дата: <i>{2}</i></blockquote>\n',(_fmt(ol,'',-1),_fmt(for_num(amt),'',-1),_fmt(ds,'',-1)))
			if idx<len(ro)-1:txt+='<code>·····················</code>\n'
		txt+=_lf('\n↗️ <i>Страница {0}/{1} (Всего: {2})</i>',(_fmt(page,'',-1),_fmt(tp,'',-1),_fmt(tc,'',-1)))
	nb=[]
	if page>1:nb.append(IKB(text='◀️',callback_data=f"thist_{target_user_id}_{page-1}"))
	if page<tp:nb.append(IKB(text='▶️',callback_data=f"thist_{target_user_id}_{page+1}"))
	kr=[]
	if nb:kr.append(nb)
	kb=IKM(inline_keyboard=kr)if kr else None;return txt,kb
@dp.message(Command('thistory','th','история_переводов'))
@_loc
async def cmd_thi(message:types.Message):
	uid=message.from_user.id
	if uid not in ADMINS:await message.answer(_l('<i>У вас нет прав для этой команды!</i>'),parse_mode=PM.HTML);return
	ar=message.text.split()[1:];tui=None;tn=None
	if message.reply_to_message and message.reply_to_message.from_user:tu=message.reply_to_message.from_user;tui=tu.id;tn=get_udn(tu.id,tu.first_name)or _l('Пользователь')
	elif ar:
		ta=ar[0]
		if ta.startswith('@'):
			un=ta.lstrip('@');fo=get_ubu(un)
			if not fo:await message.answer(_lf('<i>Пользователь @{0} не найден в базе бота!</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			tui=fo['user_id'];tn=f"@{un}"
		elif ta.isdigit():tui=int(ta);tn=get_udn(tui)
		else:
			fo=get_ubu(ta)
			if fo:tui=fo['user_id'];tn=f"@{ta}"
			else:await message.answer(_lf('<i>Пользователь {0} не найден!</i>',(_fmt(ta,'',-1),)),parse_mode=PM.HTML);return
	else:tui=uid;tn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Администратор')
	txt,kb=bui_tm(tui,tn,page=1);await message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('thist_')))
@_loc
async def pro_tp(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:await callback.answer(_l('У вас нет прав администратора!'),show_alert=True);return
	await callback.answer();pa=callback.data.split('_')
	try:tui=int(pa[1]);pa2=int(pa[2])
	except Exception:return
	tn=get_udn(tui);txt,kb=bui_tm(tui,tn,page=pa2)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@_loc
def get_dd(days:int)->str:
	if 11<=days%100<=19:return _l('дней')
	ld=days%10
	if ld==1:return _l('день')
	elif 2<=ld<=4:return _l('дня')
	else:return _l('дней')
@_loc
def bui_dmm(user_id,user_name):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';txt=_lf('{0}\n<tg-emoji emoji-id="5264895611517300926">🏦</tg-emoji><b>ДЕПОЗИТ БАНК</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5390875094027344872">💲</tg-emoji> <b>Временные депозиты:</b>\n<blockquote>├ 1 день — 0,4%\n├ 3 дня — 1,5% (0,5%/день)\n├ 7 дней — 4% (0,57%/день)\n├ 15 дней — 10% (0,66%/день)\n├ 30 дней — 25% (0,83%/день) <tg-emoji emoji-id="5420315771991497307">🔥</tg-emoji>\n└ 60 дней — 65% (1,08%/день) <tg-emoji emoji-id="5274225173837394638">👑</tg-emoji> </blockquote>\n<b> <tg-emoji emoji-id="5296355151743838259">🪙</tg-emoji> Накопительный счет</b>\n<blockquote>└ 0.2%/день, вывод в любой момент</blockquote>\n<code>·····················</code>\nКуда хочешь <b>вложиться? 👇</b>',(_fmt(ul,'',-1),));kr=[[IKB(text=_l('Временные депозиты'),callback_data='dep_time',style='primary',icon_custom_emoji_id='5390875094027344872'),IKB(text=_l('Накопительный счет'),callback_data='dep_savings',style='success',icon_custom_emoji_id='5296355151743838259')]];td=get_utdhc(user_id)
	if td>0:kr.append([IKB(text=_l('Мои депозиты'),callback_data='dep_my',style='primary')])
	return txt,IKM(inline_keyboard=kr)
@dp.message(Command('deposit','депозит','банк','депозиты','bank','депозити'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['депозит','депозиты','деп','банк','/deposit','/депозит','/банк','deposit','deposits','dep','bank','/bank','депозити','/депозити']))
@_loc
async def cmd_dep(message:types.Message):uid=message.from_user.id;un=get_udn(message.from_user.id,message.from_user.first_name);txt,kb=bui_dmm(uid,un);await message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_main'))
@_loc
async def pro_dm(callback:types.CallbackQuery):
	await callback.answer();txt,kb=bui_dmm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
def bui_tdm(user_id,user_name):user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';txt=_lf('{0}\n<tg-emoji emoji-id="5390875094027344872">💲</tg-emoji> <b>ВРЕМЕННЫЕ ДЕПОЗИТЫ</b>\n<code>·····················</code>\n<blockquote>ℹ️ Здесь вы можете вложить свои mCoin под проценты на фиксированный срок. При досрочном снятии возвращается только сумма без процентов.</blockquote>\nВыбери <b>срок депозита 👇</b>',(_fmt(ul,'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('1д.'),callback_data='dep_term_1_0',style='primary'),IKB(text=_l('3д.'),callback_data='dep_term_3_0',style='primary'),IKB(text=_l('7д.'),callback_data='dep_term_7_0',style='primary')],[IKB(text=_l('15д.'),callback_data='dep_term_15_0',style='primary'),IKB(text=_l('30д.'),callback_data='dep_term_30_0',style='primary'),IKB(text=_l('60д.'),callback_data='dep_term_60_0',style='primary')],[IKB(text=_l('Назад'),callback_data='dep_main',icon_custom_emoji_id='5255703720078879038')]]);return txt,kb
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_time'))
@_loc
async def pr_de_ti(callback:types.CallbackQuery):
	await callback.answer();txt,kb=bui_tdm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
def bui_dtim(user_id,user_name,days:int,is_locked:int=0):user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';ud=get_user(user_id);bal=ud.get('balance',0);de=get_dd(days).upper();txt=_lf('{0}\n<tg-emoji emoji-id="5264895611517300926">🏦</tg-emoji><b>ДЕПОЗИТ НА {1} {2}</b>\n<code>·····················</code>\n<blockquote>ℹ️ Чтобы внести другое количество mCoin, ответьте на это сообщение, указав нужное число.</blockquote>\n<blockquote> <tg-emoji emoji-id="5447644880824181073">⚠️</tg-emoji> Лимит банка: 100kk mCoin.</blockquote>\n<tg-emoji emoji-id="5465347885614788367">💴</tg-emoji> Сколько <b>хочешь внести?</b>',(_fmt(ul,'',-1),_fmt(days,'',-1),_fmt(de,'',-1)));b10=max(1,int(bal*.1))if bal>0 else 0;b25=max(1,int(bal*.25))if bal>0 else 0;b50=max(1,int(bal*.5))if bal>0 else 0;li='✅'if is_locked else'❌';nl=0 if is_locked else 1;kb=IKM(inline_keyboard=[[IKB(text=_lf('Все • {0} m¢',(_fmt(for_num(bal),'',-1),)),callback_data=f"dep_make_{days}_{is_locked}_all")],[IKB(text=f"{for_num(b10)} m¢",callback_data=f"dep_make_{days}_{is_locked}_10"),IKB(text=f"{for_num(b25)} m¢",callback_data=f"dep_make_{days}_{is_locked}_25"),IKB(text=f"{for_num(b50)} m¢",callback_data=f"dep_make_{days}_{is_locked}_50")],[IKB(text=_lf('Заблокировать снятие {0}',(_fmt(li,'',-1),)),callback_data=f"dep_term_{days}_{nl}")],[IKB(text=_l('Назад'),callback_data='dep_time',icon_custom_emoji_id='5255703720078879038')]]);return txt,kb
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dep_term_')))
@_loc
async def pr_de_te(callback:types.CallbackQuery):
	await callback.answer();pa=callback.data.split('_');da=int(pa[2]);il=int(pa[3])if len(pa)>3 else 0;txt,kb=bui_dtim(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),da,il)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dep_make_')))
@_loc
async def pr_de_ma(callback:types.CallbackQuery):
	pa=callback.data.split('_');da=int(pa[2]);il=int(pa[3]);pm=pa[4];uid=callback.from_user.id;ud=get_user(uid);bal=ud.get('balance',0)
	if pm=='all':amt=bal
	elif pm=='10':amt=max(1,int(bal*.1))
	elif pm=='25':amt=max(1,int(bal*.25))
	elif pm=='50':amt=max(1,int(bal*.5))
	else:
		try:amt=int(pm)
		except Exception:amt=bal
	if amt<=0:await callback.answer(_l('У вас нет средств для внесения депозита!'),show_alert=True);return
	ok,res=cre_td(uid,amt,da,il)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	await callback.answer(_l('Депозит успешно открыт!'));cn=html.escape(str(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок')));ul=f'<a href="tg://user?id={uid}">{cn}</a>';es=res['end_at'];rs=str(res['percent']).replace('.',',');txt=_lf('{0}\n<tg-emoji emoji-id="5264895611517300926">🏦</tg-emoji><b>ДЕПОЗИТ ПРИНЯТ</b>\n<code>·····················</code>\n💰 Сумма: <b>{1} m¢</b>\n🔘 Процент: <b>{2}% • {3} m¢</b>\n<code>············</code>\n⏳ До: <b>{4} ({5}д.)</b>',(_fmt(ul,'',-1),_fmt(for_num(amt),'',-1),_fmt(rs,'',-1),_fmt(for_num(res['profit']),'',-1),_fmt(es,'',-1),_fmt(da,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Положить ещё'),callback_data='dep_main',style='primary')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
def bui_mdm(user_id,user_name):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';ad=get_atd(user_id);te=get_uedt(user_id);ne=get_bs(user_id)['notifications_enabled'];ac=len(ad);txt=_lf('{0}\n🏦 <b>МОИ ДЕПОЗИТЫ • {1}</b>\n<code>·····················</code>\n❇️ <b>Активные:</b>\n',(_fmt(ul,'',-1),_fmt(ac,'',-1)))
	if ad:
		for(idx,dep)in enumerate(ad[:3]):di,amt,da,pe,pr,il,ca,ea,cd,ed=dep;ps=str(pe).replace('.',',');lb=' 🔒'if il else'';txt+=_lf('До {0} • {1} m¢ ({2}%){3}\n',(_fmt(ea,'',-1),_fmt(for_num(amt),'',-1),_fmt(ps,'',-1),_fmt(lb,'',-1)))
		if len(ad)>3:txt+=_lf('<i>...и ещё {0} активных вкладов</i>\n',(_fmt(len(ad)-3,'',-1),))
	else:txt+=_l('<i>Нет активных депозитов</i>\n')
	txt+=_lf('\n<code>············</code>\n<blockquote>💰 Заработано: <b>{0} m¢</b></blockquote>',(_fmt(for_num(te),'',-1),));ni='✅'if ne else'❌';kb=IKM(inline_keyboard=[[IKB(text=_l('❇️ Все активные депозиты'),callback_data='dep_active_all_1',style='success')],[IKB(text=_l('Снять ⤵️'),callback_data='dep_withdraw_menu_1',style='primary'),IKB(text=_l('История 🕐'),callback_data='dep_history_1',style='primary')],[IKB(text=_lf('Уведомления от банка {0}',(_fmt(ni,'',-1),)),callback_data='dep_notif_toggle')],[IKB(text=_l('Положить ещё'),callback_data='dep_main',style='primary')]]);return txt,kb
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_my'))
@_loc
async def pr_de_my(callback:types.CallbackQuery):
	await callback.answer();txt,kb=bui_mdm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_notif_toggle'))
@_loc
async def pro_dnt(callback:types.CallbackQuery):
	tog_bn(callback.from_user.id);await callback.answer(_l('Настройки уведомлений обновлены!'));txt,kb=bui_mdm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@_loc
def bui_adm(user_id,user_name,page=1):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';ad=get_atd(user_id);tc=len(ad);pp=5;tp=max(1,(tc+pp-1)//pp)
	if page>tp:page=tp
	if page<1:page=1
	si=(page-1)*pp;pi=ad[si:si+pp];txt=_lf('{0}\n❇️ <b>АКТИВНЫЕ ДЕПОЗИТЫ</b>\n<code>·····················</code>\n',(_fmt(ul,'',-1),))
	if not pi:txt+=_l('<i>Нет активных депозитов.</i>\n')
	else:
		for dep in pi:di,amt,da,pe,pr,il,ca,ea,cd,ed=dep;ps=str(pe).replace('.',',');lb=' 🔒'if il else'';txt+=_lf('До {0} • <b>{1} m¢</b> ({2}%){3}\n',(_fmt(ea,'',-1),_fmt(for_num(amt),'',-1),_fmt(ps,'',-1),_fmt(lb,'',-1)))
	txt+=_lf('<code>············</code>\n↗️ страница {0}/{1}',(_fmt(page,'',-1),_fmt(tp,'',-1)));kr=[];nb=[]
	if page>1:nb.append(IKB(text='◀️',callback_data=f"dep_active_all_{page-1}"))
	if page<tp:nb.append(IKB(text='▶️',callback_data=f"dep_active_all_{page+1}"))
	if nb:kr.append(nb)
	kr.append([IKB(text=_l('Снять ⤵️'),callback_data='dep_withdraw_menu_1',style='primary'),IKB(text=_l('История 🕐'),callback_data='dep_history_1',style='primary')]);kr.append([IKB(text=_l('Положить ещё'),callback_data='dep_main',style='primary'),IKB(text=_l('Назад'),callback_data='dep_my',icon_custom_emoji_id='5255703720078879038')]);return txt,IKM(inline_keyboard=kr)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dep_active_all_')))
@_loc
async def pro_daa(callback:types.CallbackQuery):
	await callback.answer()
	try:pa=int(callback.data.split('_')[-1])
	except Exception:pa=1
	txt,kb=bui_adm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),page=pa)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
def bui_wdm(user_id,user_name,page=1):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';ad=get_atd(user_id);ud=[d for d in ad if not d[5]];tc=len(ud);pp=4;tp=max(1,(tc+pp-1)//pp)
	if page>tp:page=tp
	if page<1:page=1
	si=(page-1)*pp;pi=ud[si:si+pp];txt=_lf('{0}\n🏦 <b>СНЯТЬ ДЕПОЗИТ</b>\n<code>·····················</code>\n<blockquote>ℹ️ Депозит снимается автоматически при нажатии на кнопку. Процент, начисленный на депозит, теряется в полном объеме при его снятии.</blockquote>\n↘️ страница {1}/{2}',(_fmt(ul,'',-1),_fmt(page,'',-1),_fmt(tp,'',-1)));kr=[]
	if ud:
		kr.append([IKB(text=_l('❇️ снять всё'),callback_data='dep_wd_all',style='danger')])
		for dep in pi:di,amt,da,pe,pr,il,ca,ea,cd,ed=dep;kr.append([IKB(text=_lf('до {0} — {1}',(_fmt(ea,'',-1),_fmt(for_num(amt),'',-1))),callback_data=f"dep_wd_one_{di}")])
	nb=[]
	if page>1:nb.append(IKB(text='◀️',callback_data=f"dep_withdraw_menu_{page-1}"))
	if page<tp:nb.append(IKB(text='▶️',callback_data=f"dep_withdraw_menu_{page+1}"))
	if nb:kr.append(nb)
	kr.append([IKB(text=_l('Назад'),callback_data='dep_my',icon_custom_emoji_id='5255703720078879038')]);return txt,IKM(inline_keyboard=kr)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dep_withdraw_menu_')))
@_loc
async def pro_dwm(callback:types.CallbackQuery):
	await callback.answer()
	try:pa=int(callback.data.split('_')[-1])
	except Exception:pa=1
	txt,kb=bui_wdm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),page=pa)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_wd_all'))
@_loc
async def pro_dwa(callback:types.CallbackQuery):
	uid=callback.from_user.id;ok,res=wit_atd(uid)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	await callback.answer(_lf('Снято {0} mCoin на баланс!',(_fmt(for_num(res),'',-1),)));txt,kb=bui_mdm(uid,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dep_wd_one_')))
@_loc
async def pro_dwo(callback:types.CallbackQuery):
	uid=callback.from_user.id
	try:di=int(callback.data.split('_')[-1])
	except Exception:return
	ok,res=wit_td(di,uid)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	await callback.answer(_lf('Депозит на {0} mCoin возвращен на баланс!',(_fmt(for_num(res),'',-1),)));txt,kb=bui_wdm(uid,get_udn(callback.from_user.id,callback.from_user.first_name),page=1)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:pass
@_loc
def bui_dhm(user_id,user_name,page=1):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';tc=get_utdhc(user_id);pp=5;tp=max(1,(tc+pp-1)//pp)
	if page>tp:page=tp
	if page<1:page=1
	of=(page-1)*pp;ro=get_utdh(user_id,limit=pp,offset=of);txt=_lf('{0}\n🕐 <b>ИСТОРИЯ ДЕПОЗИТОВ</b>\n<code>·····················</code>\n',(_fmt(ul,'',-1),));sn={'active':_l('❇️ Активен'),'completed':_l('✅ Завершен'),'withdrawn':_l('⤵️ Снят досрочно')}
	if not ro:txt+=_l('<i>История депозитов пуста.</i>\n')
	else:
		for dep in ro:di,amt,da,pe,pr,il,st2,ca,ea=dep;st=sn.get(st2,st2);ps=str(pe).replace('.',',');txt+=_lf('🏦 <b>Депозит #{0}</b> ({1}д., {2}%)\n<blockquote>💰 Сумма: <b>{3} m¢</b> | Прибыль: <b>+{4} m¢</b>\n📅 Создан: <i>{5}</i> | До: <i>{6}</i>\nСтатус: {7}</blockquote>\n',(_fmt(di,'',-1),_fmt(da,'',-1),_fmt(ps,'',-1),_fmt(for_num(amt),'',-1),_fmt(for_num(pr),'',-1),_fmt(ca,'',-1),_fmt(ea,'',-1),_fmt(st,'',-1)))
	txt+=_lf('<code>············</code>\n↗️ страница {0}/{1}',(_fmt(page,'',-1),_fmt(tp,'',-1)));kr=[];nb=[]
	if page>1:nb.append(IKB(text='◀️',callback_data=f"dep_history_{page-1}"))
	if page<tp:nb.append(IKB(text='▶️',callback_data=f"dep_history_{page+1}"))
	if nb:kr.append(nb)
	kr.append([IKB(text=_l('Назад'),callback_data='dep_my',icon_custom_emoji_id='5255703720078879038')]);return txt,IKM(inline_keyboard=kr)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dep_history_')))
@_loc
async def pro_dh(callback:types.CallbackQuery):
	await callback.answer()
	try:pa=int(callback.data.split('_')[-1])
	except Exception:pa=1
	txt,kb=bui_dhm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name),page=pa)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
def bui_sm(user_id,user_name):
	user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';sav=get_sa(user_id);sb=sav.get('balance',0);ac=int(sav.get('accumulated_interest',.0));txt=_lf('{0}\n💸 <b>НАКОПИТЕЛЬНЫЙ СЧЕТ</b>\n<code>·····················</code>\n<blockquote>ℹ️ Здесь вы можете хранить свои mCoin и получать ежедневные проценты. Проценты начисляются каждый час. Снятие доступно в любой момент без потери начисленных процентов.</blockquote>\n<blockquote> <tg-emoji emoji-id="5447644880824181073">⚠️</tg-emoji>  Лимит банка: 100kk mCoin.</blockquote>\n💰 <b>На счету:</b> {1} m¢\n🔘 <b>Ставка:</b> 0.2% дневных\n💸 <b>Накоплено:</b> {2} m¢',(_fmt(ul,'',-1),_fmt(for_num(sb),'',-1),_fmt(for_num(ac),'',-1)));ab=[IKB(text=_l('Пополнить'),callback_data='dep_sav_dep',style='success')]
	if sb+ac>0:ab.append(IKB(text=_l('Снять 💰'),callback_data='dep_sav_wd',style='primary'))
	kb=IKM(inline_keyboard=[ab,[IKB(text=_l('История пополнений 🕐'),callback_data='dep_sav_hist_1',style='primary')],[IKB(text=_l('Назад'),callback_data='dep_main',icon_custom_emoji_id='5255703720078879038')]]);return txt,kb
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_savings'))
@_loc
async def pr_de_sa(callback:types.CallbackQuery):
	await callback.answer();txt,kb=bui_sm(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML,disable_web_page_preview=True)
@_loc
def bui_sdim(user_id,user_name):user_name=get_udn(user_id,user_name);cn=html.escape(str(user_name or _l('Игрок')));ul=f'<a href="tg://user?id={user_id}">{cn}</a>';ud=get_user(user_id);bal=ud.get('balance',0);txt=_lf('{0}\n💳 <b>ПОПОЛНИТЬ НАКОП. СЧЕТ</b>\n<code>·····················</code>\n💰 Доступно: <b>{1} m¢</b>\n<i>Напишите в ответ на это сообщение сумму, которую хотите положить на накопительный счет:</i>',(_fmt(ul,'',-1),_fmt(for_num(bal),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='dep_savings',icon_custom_emoji_id='5255703720078879038')]]);return txt,kb
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_sav_dep'))
@_loc
async def pro_dsd(callback:types.CallbackQuery):
	await callback.answer();txt,kb=bui_sdim(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='dep_sav_wd'))
@_loc
async def pro_dsw(callback:types.CallbackQuery):
	await callback.answer();cn=html.escape(str(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок')));ul=f'<a href="tg://user?id={callback.from_user.id}">{cn}</a>';sav=get_sa(callback.from_user.id);sb=sav.get('balance',0);ac=int(sav.get('accumulated_interest',.0));ta=sb+ac;txt=_lf('{0}\n💸 <b>СНЯТЬ С НАКОП. СЧЕТА</b>\n<code>·····················</code>\n💰 Доступно к снятию: <b>{1} m¢</b>\n<i>Напишите в ответ на это сообщение сумму для снятия:</i>',(_fmt(ul,'',-1),_fmt(for_num(ta),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='dep_savings',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('dep_sav_hist_')))
@_loc
async def pro_dsh(callback:types.CallbackQuery):
	await callback.answer();pa=1
	try:pa=int(callback.data.replace('dep_sav_hist_',''))
	except Exception:pa=1
	uid=callback.from_user.id;hi=get_sh(uid,limit=5,offset=(pa-1)*5);tc=get_shc(uid);tp=max(1,math.ceil(tc/5));cn=html.escape(str(get_udn(callback.from_user.id,callback.from_user.first_name)or _l('Игрок')));ul=f'<a href="tg://user?id={uid}">{cn}</a>';txt=_lf('{0}\n📜 <b>История накопительного счета</b>\n<code>·····················</code>\n',(_fmt(ul,'',-1),))
	if not hi:txt+=_l('<i>История операций пуста</i>')
	else:
		for(ot,amt,dt)in hi:on=_l('Пополнение')if ot=='deposit'else _l('Снятие');txt+=f"├ {on}: <b>{for_num(amt)} m¢</b> ({dt})\n"
	nav=[]
	if pa>1:nav.append(IKB(text='◀️',callback_data=f"dep_sav_hist_{pa-1}"))
	nav.append(IKB(text=f"{pa}/{tp}",callback_data='noop_p2p'))
	if pa<tp:nav.append(IKB(text='▶️',callback_data=f"dep_sav_hist_{pa+1}"))
	kb=IKM(inline_keyboard=[nav,[IKB(text=_l('Назад'),callback_data='dep_savings',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
def _rep_cd(reply):
	ma=getattr(reply,'reply_markup',None);ro=getattr(ma,'inline_keyboard',None)
	if not isinstance(ro,(list,tuple)):return()
	return tuple(btn.callback_data for row in ro for btn in row if isinstance(getattr(btn,'callback_data',None),str))
def _ban_rt(reply):
	for d in _rep_cd(reply):
		ma=re.fullmatch('dep_make_(\\d+)_(0|1)_(all|10|25|50)',d)
		if ma and int(ma[1])in TDR:return int(ma[1]),int(ma[2])
	return None
def _p2p_ra(reply):
	btns=_rep_cd(reply)
	for d in btns:
		for(pr,act)in(('p2p_bbot_','buy_bot_custom'),('p2p_sbot_','sell_bot_custom'),('p2p_dmc_','dep_mcoin'),('p2p_dmp_','dep_mpoint'),('p2p_wmc_','wth_mcoin'),('p2p_wmp_','wth_mpoint')):
			if d.startswith(pr)and d[len(pr):].isdigit():return act
		ma=re.fullmatch('p2p_(bamt|sbuy)_(\\d+)_(\\d+)',d)
		if ma:pr='buy_seller_'if ma[1]=='bamt'else'sell_buyer_';return pr+ma[2]
	if btns==('p2p_buy_bot',):return'buy_bot_custom'
	return None
@dp.message(_inl_fil(lambda message:message.reply_to_message and message.text and(_ban_rt(message.reply_to_message)is not None or'ДЕПОЗИТ НА'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ПОПОЛНИТЬ НАКОП. СЧЕТ'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'СНЯТЬ С НАКОП. СЧЕТА'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or''))))
@_loc
async def pro_brm(message:types.Message):
	rt=_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'';uid=message.from_user.id;ra=res_ba(message.text.strip(),get_user(uid)['balance']);te=_ban_rt(message.reply_to_message)
	if ra is None or ra<=0:return
	if te is not None or'ДЕПОЗИТ НА'in rt:
		m=re.search('ДЕПОЗИТ НА (\\d+)',rt)
		if te is not None or m:
			da=te[0]if te is not None else int(m.group(1));il=te[1]if te is not None else 1 if'Заблокировать снятие ✅'in _cp(str(message.reply_to_message.reply_markup))else 0;ok,res=cre_td(uid,ra,da,il)
			if not ok:await message.reply(_lf('<i>Ошибка: {0}</i>',(_fmt(res,'',-1),)),parse_mode=PM.HTML);return
			cn=html.escape(str(get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок')));ul=f'<a href="tg://user?id={uid}">{cn}</a>';rs=str(res['percent']).replace('.',',');st=_lf('{0}\n<tg-emoji emoji-id="5264895611517300926">🏦</tg-emoji><b>ДЕПОЗИТ ПРИНЯТ</b>\n<code>·····················</code>\n💰 Сумма: <b>{1} m¢</b>\n🔘 Процент: <b>{2}% • {3} m¢</b>\n<code>············</code>\n⏳ До: <b>{4} ({5}д.)</b>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(rs,'',-1),_fmt(for_num(res['profit']),'',-1),_fmt(res['end_at'],'',-1),_fmt(da,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Положить ещё'),callback_data='dep_main',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if'ПОПОЛНИТЬ НАКОП. СЧЕТ'in rt:
		ok,res=dep_ts(uid,ra)
		if not ok:await message.reply(_lf('<i>Ошибка: {0}</i>',(_fmt(res,'',-1),)),parse_mode=PM.HTML);return
		cn=html.escape(str(get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок')));ul=f'<a href="tg://user?id={uid}">{cn}</a>';st=_lf('{0}\n💸 <b>НАКОП. СЧЕТ ПОПОЛНЕН</b>\n<code>·····················</code>\n💰 Сумма: <b>{1} m¢</b>\n🔘 Ставка: 0.2% дневных\n<code>············</code>\n<blockquote>🏦 На счету: <b>{2} m¢</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(res),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Накопительный счет'),callback_data='dep_savings',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if'СНЯТЬ С НАКОП. СЧЕТА'in rt:
		ok,res=wit_fs(uid,ra)
		if not ok:await message.reply(_lf('<i>Ошибка: {0}</i>',(_fmt(res,'',-1),)),parse_mode=PM.HTML);return
		cn=html.escape(str(get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок')));ul=f'<a href="tg://user?id={uid}">{cn}</a>';st=_lf('🟢 {0}, ты вывел с накопительного счета <b>{1} mCoin!</b>\n<code>·····················</code>\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> <b>Баланс:</b> <b>{2} mCoin</b>',(_fmt(ul,'',-1),_fmt(for_num(res['withdrawn']),'',-1),_fmt(for_num(res['balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Накопительный счет'),callback_data='dep_savings',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
p2p_ua={}
adm_ss={}
def for_dd(dt_str):
	if not dt_str:return''
	try:
		if' 'in dt_str:
			dp,tp=dt_str.split(' ',1);ds=dp.split('.')
			if len(ds)==3:day,mo,ye=ds;yy=ye[-2:];ts=':'.join(tp.split(':')[:2]);return f"{day}.{mo}.{yy} {ts}"
	except Exception:pass
	return dt_str
@_eve_rc
def get_ps():
	try:
		cursor.execute('SELECT id, official_sell_enabled, official_buy_enabled, official_sell_rate, official_buy_rate, rate_min, rate_max, interval_minutes, last_update FROM p2p_settings WHERE id = 1');row=cursor.fetchone()
		if not row:ni=datetime.now().isoformat();cursor.execute('INSERT INTO p2p_settings (id, official_sell_enabled, official_buy_enabled, official_sell_rate, official_buy_rate, rate_min, rate_max, interval_minutes, last_update) VALUES (1, 1, 1, 10000, 10000, 7000, 29000, 150, ?) ON CONFLICT (id) DO NOTHING',(ni,));conn.commit();return{'official_sell_enabled':1,'official_buy_enabled':1,'official_sell_rate':10000,'official_buy_rate':10000,'rate_min':7000,'rate_max':29000,'interval_minutes':150,'last_update':ni}
		return{'official_sell_enabled':row[1]if row[1]is not None else 1,'official_buy_enabled':row[2]if row[2]is not None else 1,'official_sell_rate':row[3]or 10000,'official_buy_rate':row[4]or 10000,'rate_min':row[5]or 7000,'rate_max':row[6]or 29000,'interval_minutes':row[7]or 150,'last_update':row[8]}
	except Exception:return{'official_sell_enabled':1,'official_buy_enabled':1,'official_sell_rate':10000,'official_buy_rate':10000,'rate_min':7000,'rate_max':29000,'interval_minutes':150,'last_update':None}
def upd_prf(force=False):
	cfg=get_ps();now=datetime.now()
	if not force and cfg.get('last_update'):
		try:
			ld=datetime.fromisoformat(cfg['last_update'])
			if(now-ld).total_seconds()<cfg.get('interval_minutes',150)*60:return False,cfg
		except Exception:pass
	rm=cfg.get('rate_min',7000)or 7000;rm2=cfg.get('rate_max',29000)or 29000
	if rm>=rm2:rm,rm2=7000,29000
	nr=random.randint(rm//100,rm2//100)*100;ni=now.isoformat()
	try:cursor.execute('\n            UPDATE p2p_settings \n            SET official_sell_rate = ?, official_buy_rate = ?, last_update = ? \n            WHERE id = 1\n        ',(nr,nr,ni));conn.commit();return True,get_ps()
	except Exception:return False,cfg
@_eve_rc
def get_pa(user_id):
	try:
		cursor.execute('SELECT user_id, mcoin_balance, mp_balance, rating, deals_count, last_deposit_date, sell_order_active, sell_price, buy_order_active, buy_price FROM p2p_accounts WHERE user_id = ?',(user_id,));row=cursor.fetchone()
		if not row:cursor.execute('INSERT INTO p2p_accounts (user_id) VALUES (?) ON CONFLICT (user_id) DO NOTHING',(user_id,));conn.commit();cursor.execute('SELECT user_id, mcoin_balance, mp_balance, rating, deals_count, last_deposit_date, sell_order_active, sell_price, buy_order_active, buy_price FROM p2p_accounts WHERE user_id = ?',(user_id,));row=cursor.fetchone()
		if row:return{'user_id':row[0],'mcoin_balance':row[1]or 0,'mp_balance':row[2]or 0,'rating':row[3]if row[3]is not None else 100,'deals_count':row[4]or 0,'last_deposit_date':row[5],'sell_order_active':row[6]or 0,'sell_price':row[7]or 0,'buy_order_active':row[8]or 0,'buy_price':row[9]or 0}
	except Exception:pass
	return{'user_id':user_id,'mcoin_balance':0,'mp_balance':0,'rating':100,'deals_count':0,'last_deposit_date':None,'sell_order_active':0,'sell_price':0,'buy_order_active':0,'buy_price':0}
def get_pb2s():cu=(datetime.now()-timedelta(hours=24)).strftime('%d.%m.%Y %H:%M:%S');cursor.execute('SELECT COUNT(*), COALESCE(SUM(amount_mp), 0) FROM p2p_bot_stats WHERE created_at >= ?',(cu,));row=cursor.fetchone();return row[0],row[1]
@db_tx
@_loc
def dep_tpm(user_id,amount):
	amount=int(amount)
	if amount<=0:return False,_l('Сумма должна быть больше 0!')
	if is_tr_ba(user_id):return False,_l('Вам заблокированы переводы!')
	p2p=get_pa(user_id);ts=msk_day();ift=p2p['last_deposit_date']!=ts;fee=0 if ift else int(amount*.015);td=amount+fee;ud=get_user(user_id)
	if ud['balance']<td:return False,_lf('Недостаточно mCoin! Нужно {0} mCoin (с учетом комиссии {1} mCoin).',(_fmt(for_num(td),'',-1),_fmt(for_num(fee),'',-1)))
	try:
		cursor.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?',(td,user_id,td))
		if cursor.rowcount==0:return False,_l('Недостаточно mCoin на основном балансе!')
		cr=amount;cursor.execute('UPDATE p2p_accounts SET mcoin_balance = mcoin_balance + ?, last_deposit_date = ? WHERE user_id = ?',(cr,ts,user_id));conn.commit();up=get_pa(user_id);return True,{'amount':amount,'fee':fee,'is_first':ift,'mcoin_balance':up['mcoin_balance'],'mp_balance':up['mp_balance']}
	except Exception as e:return False,_lf('Ошибка пополнения: {0}',(_fmt(e,'',-1),))
@db_tx
@_loc
def de_to_p2_mp(user_id,amount):
	amount=int(amount)
	if amount<=0:return False,_l('Сумма должна быть больше 0!')
	if is_tr_ba(user_id):return False,_l('Вам заблокированы переводы!')
	get_pa(user_id);ud=get_user(user_id)
	if ud.get('mp_balance',0)<amount:return False,_lf('Недостаточно MPOINT! На балансе: {0} MP.',(_fmt(for_num(ud.get('mp_balance',0)),'',-1),))
	try:
		cursor.execute('UPDATE users SET mp_balance = mp_balance - ? WHERE user_id = ? AND mp_balance >= ?',(amount,user_id,amount))
		if cursor.rowcount==0:return False,_l('Недостаточно MPOINT на основном балансе!')
		cursor.execute('UPDATE p2p_accounts SET mp_balance = mp_balance + ? WHERE user_id = ?',(amount,user_id));conn.commit();up=get_pa(user_id);return True,{'amount':amount,'mcoin_balance':up['mcoin_balance'],'mp_balance':up['mp_balance']}
	except Exception as e:return False,_lf('Ошибка пополнения: {0}',(_fmt(e,'',-1),))
@db_tx
@_loc
def wit_fpm(user_id,amount):
	amount=int(amount)
	if amount<=0:return False,_l('Сумма должна быть больше 0!')
	if is_tr_ba(user_id):return False,_l('Вам заблокированы переводы!')
	try:
		cursor.execute('UPDATE p2p_accounts SET mcoin_balance = mcoin_balance - ? WHERE user_id = ? AND mcoin_balance >= ?',(amount,user_id,amount))
		if cursor.rowcount==0:return False,_l('Недостаточно mCoin на балансе обменника!')
		cursor.execute('UPDATE users SET balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(amount,amount,user_id));conn.commit();up=get_pa(user_id);return True,{'amount':amount,'mcoin_balance':up['mcoin_balance']}
	except Exception as e:return False,_lf('Ошибка вывода: {0}',(_fmt(e,'',-1),))
@db_tx
@_loc
def wi_fr_p2_mp(user_id,amount):
	amount=int(amount)
	if amount<=0:return False,_l('Сумма должна быть больше 0!')
	if is_tr_ba(user_id):return False,_l('Вам заблокированы переводы!')
	try:
		cursor.execute('UPDATE p2p_accounts SET mp_balance = mp_balance - ? WHERE user_id = ? AND mp_balance >= ?',(amount,user_id,amount))
		if cursor.rowcount==0:return False,_l('Недостаточно MPOINT на балансе обменника!')
		cursor.execute('UPDATE users SET mp_balance = mp_balance + ? WHERE user_id = ?',(amount,user_id));conn.commit();up=get_pa(user_id);return True,{'amount':amount,'mp_balance':up['mp_balance']}
	except Exception as e:return False,_lf('Ошибка вывода: {0}',(_fmt(e,'',-1),))
@db_tx
@_loc
def exe_pbd(buyer_id,seller_id,amount_mp):
	amount_mp=int(amount_mp)
	if amount_mp<=0:return False,_l('Сумма должна быть больше 0!')
	if buyer_id==seller_id:return False,_l('Нельзя покупать у самого себя!')
	if is_tr_ba(buyer_id)or is_tr_ba(seller_id):return False,_l('Переводы заблокированы!')
	sp=get_pa(seller_id)
	if not sp['sell_order_active']or sp['sell_price']<=0:return False,_l('У продавца не активна заявка на продажу!')
	tc=amount_mp*sp['sell_price'];bu=get_user(buyer_id)
	if bu['balance']<tc:return False,_lf('Недостаточно mCoin! Нужно {0} m¢.',(_fmt(for_num(tc),'',-1),))
	try:
		cursor.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?',(tc,buyer_id,tc))
		if cursor.rowcount==0:return False,_l('Недостаточно mCoin на балансе!')
		cursor.execute('UPDATE p2p_accounts SET mp_balance = mp_balance - ?, deals_count = deals_count + 1 WHERE user_id = ? AND mp_balance >= ? AND sell_order_active = 1',(amount_mp,seller_id,amount_mp))
		if cursor.rowcount==0:cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?',(tc,buyer_id));conn.commit();return False,_l('У продавца изменился баланс или заявка отключена!')
		cursor.execute('UPDATE users SET balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(tc,tc,seller_id));cursor.execute('UPDATE users SET mp_balance = mp_balance + ? WHERE user_id = ?',(amount_mp,buyer_id));cursor.execute('UPDATE p2p_accounts SET deals_count = deals_count + 1 WHERE user_id = ?',(buyer_id,));ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S');cursor.execute('\n            INSERT INTO p2p_deals_history (buyer_id, seller_id, amount_mp, price_per_mp, total_mcoin, commission, created_at)\n            VALUES (?, ?, ?, ?, ?, 0, ?)\n            RETURNING id\n        ',(buyer_id,seller_id,amount_mp,sp['sell_price'],tc,ns));rr=cursor.fetchone();di=rr[0]if rr else 0;conn.commit();return True,{'deal_id':di,'amount_mp':amount_mp,'total_mcoin':tc,'rate':sp['sell_price'],'seller_id':seller_id}
	except Exception as e:return False,_lf('Ошибка проведения сделки: {0}',(_fmt(e,'',-1),))
@db_tx
@_loc
def exe_pbfb(user_id,amount_mp):
	amount_mp=int(amount_mp)
	if amount_mp<=0:return False,_l('Сумма должна быть больше 0!')
	if is_tr_ba(user_id):return False,_l('Вам заблокированы переводы!')
	upd_prf(force=False);cfg=get_ps()
	if not cfg.get('official_buy_enabled',1):return False,_l('Официальная покупка сейчас отключена!')
	ra=cfg.get('official_buy_rate',10000);tm=amount_mp*ra
	try:
		ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S');cursor.execute('UPDATE users SET balance = balance - ?, mp_balance = mp_balance + ? WHERE user_id = ? AND balance >= ?',(tm,amount_mp,user_id,tm))
		if cursor.rowcount==0:return False,_l('Недостаточно mCoin на основном балансе!')
		cursor.execute('INSERT INTO p2p_bot_stats (user_id, amount_mp, amount_mcoin, created_at) VALUES (?, ?, ?, ?)',(user_id,amount_mp,tm,ns));cursor.execute('INSERT INTO p2p_deals_history (buyer_id, seller_id, amount_mp, price_per_mp, total_mcoin, commission, created_at) VALUES (?, 0, ?, ?, ?, 0, ?) RETURNING id',(user_id,amount_mp,ra,tm,ns));rr=cursor.fetchone();di=rr[0]if rr else 0;conn.commit();return True,{'deal_id':di,'amount_mp':amount_mp,'total_mcoin':tm,'rate':ra}
	except Exception as e:return False,_lf('Ошибка сделки: {0}',(_fmt(e,'',-1),))
@db_tx
@_loc
def exe_pstb(user_id,amount_mp):
	amount_mp=int(amount_mp)
	if amount_mp<=0:return False,_l('Сумма должна быть больше 0!')
	if is_tr_ba(user_id):return False,_l('Вам заблокированы переводы!')
	upd_prf(force=False);cfg=get_ps()
	if not cfg.get('official_sell_enabled',1):return False,_l('Официальная продажа сейчас отключена!')
	ra=cfg.get('official_sell_rate',10000);tm=amount_mp*ra
	try:
		ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S');cursor.execute('UPDATE users SET mp_balance = mp_balance - ?, balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ? AND mp_balance >= ?',(amount_mp,tm,tm,user_id,amount_mp))
		if cursor.rowcount==0:return False,_l('Недостаточно MP на балансе!')
		cursor.execute('INSERT INTO p2p_bot_stats (user_id, amount_mp, amount_mcoin, created_at) VALUES (?, ?, ?, ?)',(user_id,amount_mp,tm,ns));cursor.execute('INSERT INTO p2p_deals_history (buyer_id, seller_id, amount_mp, price_per_mp, total_mcoin, commission, created_at) VALUES (0, ?, ?, ?, ?, 0, ?) RETURNING id',(user_id,amount_mp,ra,tm,ns));rr=cursor.fetchone();di=rr[0]if rr else 0;conn.commit();return True,{'deal_id':di,'amount_mp':amount_mp,'total_mcoin':tm,'rate':ra}
	except Exception as e:return False,_lf('Ошибка сделки: {0}',(_fmt(e,'',-1),))
@db_tx
@_loc
def ex_p2_se_to_bu(seller_id,buyer_id,amount_mp):
	amount_mp=int(amount_mp)
	if amount_mp<=0:return False,_l('Сумма должна быть больше 0!')
	if seller_id==buyer_id:return False,_l('Нельзя совершать сделку с самим собой!')
	if is_tr_ba(seller_id)or is_tr_ba(buyer_id):return False,_l('Переводы заблокированы!')
	bp=get_pa(buyer_id)
	if not bp['buy_order_active']or bp['buy_price']<=0:return False,_l('У покупателя не активна заявка на покупку!')
	tm=amount_mp*bp['buy_price']
	try:
		cursor.execute('UPDATE users SET mp_balance = mp_balance - ?, balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ? AND mp_balance >= ?',(amount_mp,tm,tm,seller_id,amount_mp))
		if cursor.rowcount==0:return False,_l('Недостаточно MP на основном балансе!')
		cursor.execute('UPDATE p2p_accounts SET mcoin_balance = mcoin_balance - ?, deals_count = deals_count + 1 WHERE user_id = ? AND mcoin_balance >= ? AND buy_order_active = 1',(tm,buyer_id,tm))
		if cursor.rowcount==0:cursor.execute('UPDATE users SET mp_balance = mp_balance + ?, balance = balance - ? WHERE user_id = ?',(amount_mp,tm,seller_id));conn.commit();return False,_l('У покупателя изменился баланс или заявка отключена!')
		cursor.execute('UPDATE users SET mp_balance = mp_balance + ? WHERE user_id = ?',(amount_mp,buyer_id));cursor.execute('UPDATE p2p_accounts SET deals_count = deals_count + 1 WHERE user_id = ?',(seller_id,));ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S');cursor.execute('\n            INSERT INTO p2p_deals_history (buyer_id, seller_id, amount_mp, price_per_mp, total_mcoin, commission, created_at)\n            VALUES (?, ?, ?, ?, ?, 0, ?)\n            RETURNING id\n        ',(buyer_id,seller_id,amount_mp,bp['buy_price'],tm,ns));rr=cursor.fetchone();di=rr[0]if rr else 0;conn.commit();return True,{'deal_id':di,'amount_mp':amount_mp,'total_mcoin':tm,'rate':bp['buy_price'],'buyer_id':buyer_id}
	except Exception as e:return False,_lf('Ошибка проведения сделки: {0}',(_fmt(e,'',-1),))
@_loc
async def sho_pm(event,user_id=None,first_name=None,edit=False):
	if hasattr(event,'from_user')and event.from_user:uid=user_id or event.from_user.id;fn=first_name or get_udn(event.from_user.id,event.from_user.first_name)or _l('Игрок')
	else:uid=user_id;fn=first_name or _l('Игрок')
	upd_prf(force=False);cfg=get_ps();ul=get_um(uid,fn);sr=cfg.get('official_sell_rate',10000);txt=_lf('<tg-emoji emoji-id="5402186569006210455">💱</tg-emoji><b>P2P ОБМЕННИК</b>\n<code>·····················</code>\n<blockquote><i>ℹ️ Здесь ты можешь купить и продать MPOINT.</i></blockquote>\n<blockquote><tg-emoji emoji-id="5431577498364158238">📊</tg-emoji> <b>Оф. курс:</b> 1 MP ≈ {0} mCoin</blockquote>\n<tg-emoji emoji-id="5470177992950946662">👇</tg-emoji> {1}, что ты хочешь?',(_fmt(for_num(sr),'',-1),_fmt(ul,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('КУПИТЬ'),callback_data='p2p_buy_list',style='success',icon_custom_emoji_id='5287231198098117669')],[IKB(text=_l('ПРОДАТЬ'),callback_data='p2p_sell_list',style='primary',icon_custom_emoji_id='5445353829304387411')],[IKB(text=' ',callback_data='p2p_manage',style='primary',icon_custom_emoji_id='5334882760735598374'),IKB(text=' ',callback_data='p2p_hist_1',style='primary',icon_custom_emoji_id='5956561916573782596')]])
	if isinstance(event,types.CallbackQuery):
		if edit and event.message:
			try:await event.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML);return
			except Exception:pass
		if event.message:
			try:await event.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
			except Exception:pass
	elif isinstance(event,types.Message):await event.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@_loc
def ren_pm(user_id):
	p2p=get_pa(user_id);sp=p2p['sell_price'];sa=p2p['sell_order_active'];mb=p2p['mp_balance']
	if sp<=0:ss='⚠️'
	elif not sa:ss='⭕️'
	elif mb<=0:ss='❗️'
	else:ss='✅'
	sa2=mb if sa else 0;st=sa2*sp;bp=p2p['buy_price'];ba=p2p['buy_order_active'];mb2=p2p['mcoin_balance']
	if bp<=0:bs='⚠️'
	elif not ba:bs='⭕️'
	elif mb2<bp:bs='❗️'
	else:bs='✅'
	ba2=mb2//bp if bp>0 and ba else 0;bt=mb2 if ba else 0;txt=_lf('📝 <b>Управление обменом</b>\n<code>·····················</code>\n💵 <b>Баланс:</b> {0} m¢ | {1} MP\n<blockquote><i>ℹ️ Основной и обменный балансы не связаны. Используйте кнопки ниже для пополнения и вывода.</i></blockquote>\n<b>💰 Заявка на продажу:</b>\n├ <b>Курс:</b> 1 MP = {2} m¢ {3}\n├ <b>Налог:</b> 0 m¢ (за 1 ед.)\n├ <b>В продаже:</b> {4} MP\n└ <b>Получите:</b> {5} m¢\n\n💳 <b>Заявка на покупку:</b>\n├ <b>Курс:</b> {6} m¢ = 1 MP {7}\n├ <b>Сбор:</b> 0 m¢ (за 1 ед.)\n├ <b>Будет куплено:</b> {8} MP\n└ <b>На сумму:</b> {9} m¢\n\n<blockquote><b>Статусы ордеров:</b>\n<i>✅ — Активен\n⭕️ — Отключён\n❗️ — Недостаточно средств\n⚠️ — Курс не установлен</i></blockquote>\n💞 Рейтинг: {10}',(_fmt(for_num(mb2),'',-1),_fmt(for_num(mb),'',-1),_fmt(for_num(sp),'',-1),_fmt(ss,'',-1),_fmt(for_num(sa2),'',-1),_fmt(for_num(st),'',-1),_fmt(for_num(bp),'',-1),_fmt(bs,'',-1),_fmt(for_num(ba2),'',-1),_fmt(for_num(bt),'',-1),_fmt(p2p['rating'],'',-1)));sbt=_l('🟢 Продажа')if sa else _l('🔴 Продажа');bbt=_l('🟢 Покупка')if ba else _l('🔴 Покупка');kb=IKM(inline_keyboard=[[IKB(text=_l('Изменить курс продажи'),callback_data='p2p_set_sell_price')],[IKB(text=_l('Изменить курс покупки'),callback_data='p2p_set_buy_price')],[IKB(text=_l('📥 Пополнить'),callback_data='p2p_deposit'),IKB(text=_l('📤 Вывести'),callback_data='p2p_withdraw')],[IKB(text=sbt,callback_data='p2p_toggle_sell'),IKB(text=bbt,callback_data='p2p_toggle_buy')],[IKB(text=_l('Назад'),callback_data='p2p_main',icon_custom_emoji_id='5255703720078879038'),IKB(text=_l('🔄 Обновить'),callback_data='p2p_manage')]]);return txt,kb
@_loc
def ren_ph(user_id,page=1):
	pp=5;cursor.execute('SELECT COUNT(*) FROM p2p_deals_history WHERE buyer_id = ? OR seller_id = ?',(user_id,user_id));tc=cursor.fetchone()[0];tp=max(1,math.ceil(tc/pp));page=max(1,min(page,tp));of=(page-1)*pp;cursor.execute('\n        SELECT buyer_id, seller_id, amount_mp, price_per_mp, total_mcoin, commission, created_at \n        FROM p2p_deals_history \n        WHERE buyer_id = ? OR seller_id = ?\n        ORDER BY id DESC\n        LIMIT ? OFFSET ?\n    ',(user_id,user_id,pp,of));ro=cursor.fetchall();li=[_l('🧾 <b>ИСТОРИЯ ОБМЕНОВ</b>'),'<code>·····················</code>']
	if not ro:li.append(_l('<i>У вас пока нет истории обменов.</i>'))
	else:
		for(bi,si,am,ppm,tm,co,ca)in ro:
			ds=for_dd(ca)
			if bi==user_id:pa=_l('Оф. Покупка')if si==0 else get_udn(si);li.append(_lf('💰(К) {0} GMP за {1} m¢',(_fmt(for_num(am),'',-1),_fmt(for_num(tm),'',-1))));li.append(f"⤷ <i>{pa} · {ds}</i>")
			else:pa=_l('Оф. Продажа')if bi==0 else get_udn(bi);li.append(_lf('💳(П) {0} GMP за {1} m¢',(_fmt(for_num(am),'',-1),_fmt(for_num(tm),'',-1))));li.append(f"⤷ <i>{pa} · {ds}</i>")
	li.append('<code>·····················</code>');li.append(_lf('↗️ Показано: {0}/{1}',(_fmt(page,'',-1),_fmt(tp,'',-1))));li.append(_l('<blockquote>ℹ️ (П) —> Продал, (К) —> Купил</blockquote>'));txt='\n'.join(li);btns=[];nr=[]
	if page<=1:nr.append(IKB(text='🚫',callback_data='noop_p2p'))
	else:nr.append(IKB(text='◀️',callback_data=f"p2p_hist_{page-1}"))
	nr.append(IKB(text=f"{page}/{tp}",callback_data='noop_p2p'))
	if page>=tp:nr.append(IKB(text='🚫',callback_data='noop_p2p'))
	else:nr.append(IKB(text='▶️',callback_data=f"p2p_hist_{page+1}"))
	btns.append(nr);btns.append([IKB(text=_l('Назад'),callback_data='p2p_main',icon_custom_emoji_id='5255703720078879038')]);kb=IKM(inline_keyboard=btns);return txt,kb
@_loc
def ren_sm():
	upd_prf(force=False);cfg=get_ps();se=cfg.get('official_sell_enabled',1);be=cfg.get('official_buy_enabled',1);sr=cfg.get('official_sell_rate',10000);br=cfg.get('official_buy_rate',10000);rm=cfg.get('rate_min',7000);rm2=cfg.get('rate_max',29000);in2=cfg.get('interval_minutes',150);lu=cfg.get('last_update');tls=_l('скоро')
	if lu:
		try:
			ld=datetime.fromisoformat(lu);el=(datetime.now()-ld).total_seconds();re=int(in2*60-el)
			if re>0:mi=re//60;se2=re%60;tls=_lf('{0}м {1}с',(_fmt(mi,'',-1),_fmt(se2,'',-1)))
			else:tls=_l('сейчас')
		except Exception:pass
	sss=_l('🟢 ВКЛ')if se else _l('🔴 ВЫКЛ');bss=_l('🟢 ВКЛ')if be else _l('🔴 ВЫКЛ');txt=_lf('⚙️ <b>НАСТРОЙКИ ОБМЕННИКА (/sexchange)</b>\n<code>································</code>\n📈 <b>Официальные курсы (1 MP):</b>\n├ 💰 <b>Оф. Продажа (бот выкупает):</b> <b>{0} m¢</b> ({1})\n└ 🛍 <b>Оф. Покупка (бот продает):</b> <b>{2} m¢</b> ({3})\n\n📊 <b>Параметры авто-курса:</b>\n├ <b>Диапазон:</b> <b>{4} — {5} m¢</b>\n├ <b>Интервал:</b> <b>{6} мин. ({7}ч {8}м)</b>\n└ <b>След. обновление:</b> <b>{9}</b>',(_fmt(for_num(sr),'',-1),_fmt(sss,'',-1),_fmt(for_num(br),'',-1),_fmt(bss,'',-1),_fmt(for_num(rm),'',-1),_fmt(for_num(rm2),'',-1),_fmt(in2,'',-1),_fmt(in2//60,'',-1),_fmt(in2%60,'',-1),_fmt(tls,'',-1)));bst=_l('🔴 Отключить оф. продажу')if se else _l('🟢 Включить оф. продажу');bbt=_l('🔴 Отключить оф. покупку')if be else _l('🟢 Включить оф. покупку');kb=IKM(inline_keyboard=[[IKB(text=bst,callback_data='sexch_tog_sell')],[IKB(text=bbt,callback_data='sexch_tog_buy')],[IKB(text=_l('🎲 Сгенерировать курс сейчас'),callback_data='sexch_reroll')],[IKB(text=_l('✏️ Курс продажи'),callback_data='sexch_set_sell'),IKB(text=_l('✏️ Курс покупки'),callback_data='sexch_set_buy')],[IKB(text=_l('📊 Диапазон'),callback_data='sexch_set_range'),IKB(text=_l('⏱ Интервал'),callback_data='sexch_set_interval')],[IKB(text=_l('🔄 Обновить меню'),callback_data='sexch_refresh')]]);return txt,kb
@dp.message(Command('exchange','обменник','обмінник','айырбастау'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['обменник','/exchange','exchange','/обменник','обмінник','/обмінник','айырбастау','/айырбастау']))
@_loc
async def cmd_exc(message:types.Message):
	if message.chat.type in['group','supergroup']:kb=IKM(inline_keyboard=[[IKB(text=_l('Перейти в обменник'),url=f"https://t.me/{BNAME}?start=p2p")]]);await message.reply(_l('<i>Эта команда работает только в личных сообщениях!</i>'),reply_markup=kb,parse_mode=PM.HTML);return
	await sho_pm(message,user_id=message.from_user.id,first_name=get_udn(message.from_user.id,message.from_user.first_name))
@dp.message(Command('sexchange','setexchange'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['/sexchange','sexchange','/setexchange','setexchange']))
@_loc
async def cmd_sex(message:types.Message):
	if message.from_user.id not in ADMINS:return
	txt,kb=ren_sm();await message.reply(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_main'))
@_loc
async def cb_pm(callback:types.CallbackQuery):p2p_ua.pop(callback.from_user.id,None);await callback.answer();await sho_pm(callback,user_id=callback.from_user.id,first_name=get_udn(callback.from_user.id,callback.from_user.first_name),edit=True)
@dp.callback_query(_inl_fil(lambda c:c.data in['p2p_history','p2p_hist_1']or c.data.startswith('p2p_hist_')))
@_loc
async def cb_ph(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None);await callback.answer();pa=1
	if callback.data.startswith('p2p_hist_'):
		try:pa=int(callback.data.replace('p2p_hist_',''))
		except Exception:pa=1
	txt,kb=ren_ph(callback.from_user.id,page=pa)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_manage'))
@_loc
async def cb_p2_ma(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None);await callback.answer();txt,kb=ren_pm(callback.from_user.id)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_toggle_sell'))
@_loc
async def cb_pts(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;p2p=get_pa(uid);nv=0 if p2p['sell_order_active']else 1;cursor.execute('UPDATE p2p_accounts SET sell_order_active = ? WHERE user_id = ?',(nv,uid));conn.commit();txt,kb=ren_pm(uid)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_toggle_buy'))
@_loc
async def cb_ptb(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;p2p=get_pa(uid);nv=0 if p2p['buy_order_active']else 1;cursor.execute('UPDATE p2p_accounts SET buy_order_active = ? WHERE user_id = ?',(nv,uid));conn.commit();txt,kb=ren_pm(uid)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
def _get_pop(user_id,page,buying):
	if buying:co='sell_order_active = 1 AND sell_price > 0 AND mp_balance > 0 AND user_id != ?';co2='user_id, sell_price, mp_balance, rating';or2='sell_price ASC'
	else:co='buy_order_active = 1 AND buy_price > 0 AND mcoin_balance >= buy_price AND user_id != ?';co2='user_id, buy_price, mcoin_balance, rating';or2='buy_price DESC'
	cursor.execute(f"SELECT COUNT(*) FROM p2p_accounts WHERE {co}",(user_id,));cnt=cursor.fetchone()[0];pp=8;tp=max(1,math.ceil(cnt/pp));page=max(1,min(page,tp));cursor.execute(f"SELECT {co2} FROM p2p_accounts WHERE {co} ORDER BY {or2} LIMIT ? OFFSET ?",(user_id,pp,(page-1)*pp));return page,tp,cursor.fetchall()
@dp.callback_query(_inl_fil(lambda c:c.data in['p2p_buy_list']or c.data.startswith('p2p_buy_page_')))
@_loc
async def cb_pbl(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None);await callback.answer();pa=1
	if callback.data.startswith('p2p_buy_page_'):
		try:pa=int(callback.data.replace('p2p_buy_page_',''))
		except Exception:pa=1
	cu=callback.from_user.id;pa,tp,ps=_get_pop(cu,pa,True);upd_prf(force=False);cfg=get_ps();be=cfg.get('official_buy_enabled',1);br=cfg.get('official_buy_rate',10000);txt=_lf('<b>⚡️ КУПИТЬ MPOINT</b>\n<code>·····················</code>\n<blockquote expandable><i> ℹ️ MPOINT можно приобрести как у официального бота, так и у других игроков. Выгодные предложения находятся в верхней части списка.</i></blockquote>\n<blockquote>📊 Оф. курс покупки: <b>1 MP</b> ≈ {0} mCoin</blockquote>',(_fmt(for_num(br),'',-1),));btns=[]
	if pa==1 and be:btns.append([IKB(text=_lf('🏛 Оф. покупка • {0} m¢',(_fmt(for_num(br),'',-1),)),callback_data='p2p_buy_bot',icon_custom_emoji_id='5206607081334906820')])
	for(su,sp,sm,sr)in ps:dn=get_udn(su);btns.append([IKB(text=f"{dn} • {for_num(sp)} m¢",callback_data=f"p2p_buy_seller_{su}")])
	nr=[]
	if pa<=1:nr.append(IKB(text='🚫',callback_data='noop_p2p'))
	else:nr.append(IKB(text='◀️',callback_data=f"p2p_buy_page_{pa-1}"))
	nr.append(IKB(text=f"{pa}/{tp}",callback_data='noop_p2p'))
	if pa>=tp:nr.append(IKB(text='🚫',callback_data='noop_p2p'))
	else:nr.append(IKB(text='▶️',callback_data=f"p2p_buy_page_{pa+1}"))
	btns.append(nr);btns.append([IKB(text=_l('Назад'),callback_data='p2p_main',icon_custom_emoji_id='5255703720078879038')]);kb=IKM(inline_keyboard=btns)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_buy_bot'))
@_loc
async def cb_pbb(callback:types.CallbackQuery):
	await callback.answer();upd_prf(force=False);cfg=get_ps()
	if not cfg.get('official_buy_enabled',1):await callback.answer(_l('Официальная покупка сейчас отключена!'),show_alert=True);return
	br=cfg.get('official_buy_rate',10000);uu=get_user(callback.from_user.id);ub=uu.get('balance',0)or 0;mam=ub//br if br>0 else 0;txt=_lf('<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji><b>КУПИТЬ MPOINT</b>\n<code>·····················</code>\n<i>👤 Продавец: 🏛 Оф. Покупка\n💞 Рейтинг: 100%\n❇️ Доступно: ∞ MP\n💸 Курс: 1 MP = {0} mCoin\n·····················\n🔘 Комиссия: 0%</i>\n<blockquote>💰 Твой баланс: <b>{1} mCoin</b> (хватит на <b>{2} MP</b>)</blockquote>\n<blockquote><i>ℹ️ Выберите количество MP или напишите в чат.</i></blockquote>',(_fmt(for_num(br),'',-1),_fmt(for_num(ub),'',-1),_fmt(for_num(mam),'',-1)));p2p_ua[callback.from_user.id]='buy_bot_custom';kb=IKM(inline_keyboard=[[IKB(text='1 MP',callback_data='p2p_bbot_1'),IKB(text='5 MP',callback_data='p2p_bbot_5'),IKB(text='10 MP',callback_data='p2p_bbot_10')],[IKB(text='25 MP',callback_data='p2p_bbot_25'),IKB(text='50 MP',callback_data='p2p_bbot_50'),IKB(text='100 MP',callback_data='p2p_bbot_100')],[IKB(text=_l('Ввести сумму ✏️'),callback_data='p2p_bbot_custom')],[IKB(text=_l('Назад'),callback_data='p2p_buy_list',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_bbot_custom'))
@_loc
async def cb_pbc(callback:types.CallbackQuery):
	await callback.answer();p2p_ua[callback.from_user.id]='buy_bot_custom';txt=_l('💎 <b>КУПИТЬ MPOINT (ОФ. ПОКУПКА)</b>\n<code>·····················</code>\n<i>Напишите в ответ или в чат количество MPOINT, которое хотите купить:</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='p2p_buy_bot',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_bbot_')))
@_loc
async def cb_pbba(callback:types.CallbackQuery):
	try:am=int(callback.data.replace('p2p_bbot_',''))
	except Exception:return
	upd_prf(force=False);cfg=get_ps();br=cfg.get('official_buy_rate',10000);uu=get_user(callback.from_user.id);tc=am*br;ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	if uu['balance']<tc:
		sh=tc-uu['balance'];et=_lf('🚫 <i>{0}, не хватает <b>{1} mCoin!</b></i>',(_fmt(ul,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='p2p_buy_bot',icon_custom_emoji_id='5255703720078879038')]])
		try:await callback.message.edit_text(et,reply_markup=ek,parse_mode=PM.HTML)
		except Exception:await callback.message.answer(et,reply_markup=ek,parse_mode=PM.HTML)
		return
	ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ ПОКУПКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь купить {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Оф. курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(ul,'',-1),_fmt(for_num(am),'',-1),_fmt(for_num(tc),'',-1),_fmt(for_num(br),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_bbot_{am}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]])
	try:await callback.message.edit_text(ct,reply_markup=ck,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(ct,reply_markup=ck,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_conf_bbot_')))
@_loc
async def cb_pcbb(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None)
	try:am=int(callback.data.replace('p2p_conf_bbot_',''))
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	ok,res=exe_pbfb(callback.from_user.id,am)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name));st=_lf('🎉 <b>УСПЕШНАЯ ПОКУПКА MPOINT</b>\n<code>·····················</code>\n{0}, ты успешно купил <b>{1} MPOINT</b> за <b>{2} mCoin!</b>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {3} mCoin</blockquote>\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> MPOINT зачислены на твой основной баланс.',(_fmt(ul,'',-1),_fmt(for_num(res['amount_mp']),'',-1),_fmt(for_num(res['total_mcoin']),'',-1),_fmt(for_num(res['rate']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_0_1",icon_custom_emoji_id='5393194986252542669',style='success'),IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_0_-1",icon_custom_emoji_id='5382261056078881010',style='danger')],[IKB(text=_l('В меню обмена'),callback_data='p2p_main',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_buy_seller_')))
@_loc
async def cb_pbs(callback:types.CallbackQuery):
	try:si=int(callback.data.replace('p2p_buy_seller_',''))
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	sp=get_pa(si)
	if not sp['sell_order_active']or sp['mp_balance']<=0 or sp['sell_price']<=0:await callback.answer(_l('У этого продавца больше нет активных заявок!'),show_alert=True);return
	dn=get_udn(si);txt=_lf('<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji><b>КУПИТЬ MPOINT</b>\n<code>·····················</code>\n<i>👤 Продавец: <a href="tg://user?id={0}">{1}</a>\n💞 Рейтинг: {2}\n❇️ Доступно: {3} MPOINT\n💸 Курс: 1 MP = {4} mCoin\n·····················\n🔘 Комиссия: 0%</i>\n<blockquote><i>ℹ️ Напишите в ответ на это сообщение, сколько вы хотите купить, или выберите один из вариантов ниже.</i></blockquote>',(_fmt(si,'',-1),_fmt(dn,'',-1),_fmt(sp['rating'],'',-1),_fmt(for_num(sp['mp_balance']),'',-1),_fmt(for_num(sp['sell_price']),'',-1)));p2p_ua[callback.from_user.id]=f"buy_seller_{si}";kb=IKM(inline_keyboard=[[IKB(text='1 MP',callback_data=f"p2p_bamt_{si}_1"),IKB(text='5 MP',callback_data=f"p2p_bamt_{si}_5"),IKB(text='10 MP',callback_data=f"p2p_bamt_{si}_10")],[IKB(text='25 MP',callback_data=f"p2p_bamt_{si}_25"),IKB(text='50 MP',callback_data=f"p2p_bamt_{si}_50"),IKB(text='100 MP',callback_data=f"p2p_bamt_{si}_100")],[IKB(text=_l('Все MP'),callback_data=f"p2p_bamt_{si}_{sp["mp_balance"]}")],[IKB(text=_l('Назад'),callback_data='p2p_buy_list',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_bamt_')))
@_loc
async def cb_pbac(callback:types.CallbackQuery):
	pa=callback.data.replace('p2p_bamt_','').split('_')
	if len(pa)<2:return
	si=int(pa[0]);am=int(pa[1]);sp=get_pa(si);bi=callback.from_user.id;bu=get_user(bi);bl=get_um(bi,get_udn(callback.from_user.id,callback.from_user.first_name));tc=am*sp['sell_price']
	if bu['balance']<tc:
		sh=tc-bu['balance'];et=_lf('🚫 <i>{0}, не хватает <b>{1} mCoin!</b></i>',(_fmt(bl,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data=f"p2p_buy_seller_{si}",icon_custom_emoji_id='5255703720078879038')]])
		try:await callback.message.edit_text(et,reply_markup=ek,parse_mode=PM.HTML)
		except Exception:await callback.message.answer(et,reply_markup=ek,parse_mode=PM.HTML)
		return
	ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ СДЕЛКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь купить {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(bl,'',-1),_fmt(for_num(am),'',-1),_fmt(for_num(tc),'',-1),_fmt(for_num(sp['sell_price']),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_buy_{si}_{am}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]])
	try:await callback.message.edit_text(ct,reply_markup=ck,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(ct,reply_markup=ck,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_cancel_buy'))
@_loc
async def cb_pcb(callback:types.CallbackQuery):p2p_ua.pop(callback.from_user.id,None);await callback.answer(_l('Сделка отменена!'));await sho_pm(callback,user_id=callback.from_user.id,first_name=get_udn(callback.from_user.id,callback.from_user.first_name),edit=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_conf_buy_')))
@_loc
async def cb_p2_co_bu(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None);pa=callback.data.replace('p2p_conf_buy_','').split('_')
	if len(pa)<2:return
	si=int(pa[0]);am=int(pa[1]);bi=callback.from_user.id;ok,res=exe_pbd(bi,si,am)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	sn=get_udn(si);bl=get_um(bi,get_udn(callback.from_user.id,callback.from_user.first_name));st=_lf('🎉 <b>УСПЕШНАЯ СДЕЛКА</b>\n<code>·····················</code>\n{0}, ты успешно купил <b>{1} MPOINT</b> у <a href="tg://user?id={2}">{3}</a> за <b>{4} mCoin!</b>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {5} mCoin</blockquote>\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> MPOINT зачислены на твой основной баланс.',(_fmt(bl,'',-1),_fmt(for_num(res['amount_mp']),'',-1),_fmt(si,'',-1),_fmt(sn,'',-1),_fmt(for_num(res['total_mcoin']),'',-1),_fmt(for_num(res['rate']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_{si}_1",icon_custom_emoji_id='5393194986252542669',style='success'),IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_{si}_-1",icon_custom_emoji_id='5382261056078881010',style='danger')],[IKB(text=_l('В меню обмена'),callback_data='p2p_main',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_rate_')))
@_loc
async def cb_prd(callback:types.CallbackQuery):
	pa=callback.data.replace('p2p_rate_','').split('_')
	if len(pa)<3:return
	di=int(pa[0]);ti=int(pa[1]);de=int(pa[2]);ri=callback.from_user.id;ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S')
	try:
		cursor.execute('\n            INSERT INTO p2p_deal_ratings (deal_id, rater_id, target_id, rating_change, created_at)\n            VALUES (?, ?, ?, ?, ?)\n        ',(di,ri,ti,de,ns))
		if ti==0:cursor.execute('INSERT INTO p2p_accounts (user_id, rating) VALUES (0, 100) ON CONFLICT (user_id) DO UPDATE SET rating = p2p_accounts.rating + ?',(de,))
		else:cursor.execute('UPDATE p2p_accounts SET rating = rating + ? WHERE user_id = ?',(de,ti))
		conn.commit();await callback.answer(_l('Спасибо за отзыв!'),show_alert=True)
	except Exception:await callback.answer(_l('Вы уже оставили отзыв по этой сделке!'),show_alert=True)
	kb=IKM(inline_keyboard=[[IKB(text=_l('В меню обмена'),callback_data='p2p_main',style='primary')]])
	try:await callback.message.edit_reply_markup(reply_markup=kb)
	except Exception:pass
@dp.callback_query(_inl_fil(lambda c:c.data in['p2p_sell_list']or c.data.startswith('p2p_sell_page_')))
@_loc
async def cb_psl(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None);await callback.answer();pa=1
	if callback.data.startswith('p2p_sell_page_'):
		try:pa=int(callback.data.replace('p2p_sell_page_',''))
		except Exception:pa=1
	cu=callback.from_user.id;pa,tp,pb=_get_pop(cu,pa,False);upd_prf(force=False);cfg=get_ps();se=cfg.get('official_sell_enabled',1);sr=cfg.get('official_sell_rate',10000);txt=_lf('<b><tg-emoji emoji-id="5834775782433492415">🔥</tg-emoji> ПРОДАТЬ MPOINT</b>\n<code>·····················</code>\n<blockquote expandable><i> ℹ️ Вы можете продать MPOINT как официальному боту, так и другим игрокам. Цена отображается уже с учётом всех параметров.</i></blockquote>\n<blockquote><tg-emoji emoji-id="5431577498364158238">📊</tg-emoji> Оф. курс продажи: <b>1 MP</b> ≈ {0} mCoin</blockquote>',(_fmt(for_num(sr),'',-1),));btns=[]
	if pa==1 and se:btns.append([IKB(text=_lf('🏛 Оф. продажа • {0} m¢',(_fmt(for_num(sr),'',-1),)),callback_data='p2p_sell_bot',icon_custom_emoji_id='5206607081334906820')])
	for(bu,bp,bm,br)in pb:dn=get_udn(bu);btns.append([IKB(text=f"{dn} • {for_num(bp)} m¢",callback_data=f"p2p_sell_buyer_{bu}")])
	nr=[]
	if pa<=1:nr.append(IKB(text='🚫',callback_data='noop_p2p'))
	else:nr.append(IKB(text='◀️',callback_data=f"p2p_sell_page_{pa-1}"))
	nr.append(IKB(text=f"{pa}/{tp}",callback_data='noop_p2p'))
	if pa>=tp:nr.append(IKB(text='🚫',callback_data='noop_p2p'))
	else:nr.append(IKB(text='▶️',callback_data=f"p2p_sell_page_{pa+1}"))
	btns.append(nr);btns.append([IKB(text=_l('Назад'),callback_data='p2p_main',icon_custom_emoji_id='5255703720078879038')]);kb=IKM(inline_keyboard=btns)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_sell_bot'))
@_loc
async def cb_psb(callback:types.CallbackQuery):
	await callback.answer();upd_prf(force=False);cfg=get_ps()
	if not cfg.get('official_sell_enabled',1):await callback.answer(_l('Официальная продажа сейчас отключена!'),show_alert=True);return
	d2,ms2=get_pb2s();uu=get_user(callback.from_user.id);um=uu.get('mp_balance',0)or 0;sr=cfg.get('official_sell_rate',10000);txt=_lf('<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji><b>ПРОДАТЬ MPOINT</b>\n<code>·····················</code>\n<i>👤 Покупатель: 🏛 Оф. Продажа\n💞 Рейтинг: 100%\n❇️ Доступно: ∞ mCoin\n💸 Курс: 1 MP = {0} mCoin\n·····················\n🔘 Комиссия: 0%</i>\n<blockquote><tg-emoji emoji-id="5332455502917949981">🏦</tg-emoji> <b>Продано за 24ч:</b> {1} / {2} MP</blockquote>\n<blockquote>💰 Твой баланс: <b>{3} MP</b></blockquote>\n<blockquote><i>ℹ️ Выберите количество MP или напишите в чат.</i></blockquote>',(_fmt(for_num(sr),'',-1),_fmt(d2,'',-1),_fmt(for_num(ms2),'',-1),_fmt(for_num(um),'',-1)));p2p_ua[callback.from_user.id]='sell_bot_custom';kb=IKM(inline_keyboard=[[IKB(text='1 MP',callback_data='p2p_sbot_1'),IKB(text='5 MP',callback_data='p2p_sbot_5'),IKB(text='10 MP',callback_data='p2p_sbot_10')],[IKB(text='25 MP',callback_data='p2p_sbot_25'),IKB(text='50 MP',callback_data='p2p_sbot_50'),IKB(text='100 MP',callback_data='p2p_sbot_100')],[IKB(text=_l('Все MP'),callback_data=f"p2p_sbot_{um}")],[IKB(text=_l('Назад'),callback_data='p2p_sell_list',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_sbot_')))
@_loc
async def cb_psba(callback:types.CallbackQuery):
	try:am=int(callback.data.replace('p2p_sbot_',''))
	except Exception:return
	upd_prf(force=False);cfg=get_ps();sr=cfg.get('official_sell_rate',10000);uu=get_user(callback.from_user.id);ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name))
	if uu.get('mp_balance',0)<am:
		sh=am-uu.get('mp_balance',0);et=_lf('🚫 <i>{0}, не хватает <b>{1} MP!</b></i>',(_fmt(ul,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='p2p_sell_bot',icon_custom_emoji_id='5255703720078879038')]])
		try:await callback.message.edit_text(et,reply_markup=ek,parse_mode=PM.HTML)
		except Exception:await callback.message.answer(et,reply_markup=ek,parse_mode=PM.HTML)
		return
	tm=am*sr;ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ СДЕЛКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь продать {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Оф. курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(ul,'',-1),_fmt(for_num(am),'',-1),_fmt(for_num(tm),'',-1),_fmt(for_num(sr),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_sbot_{am}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]])
	try:await callback.message.edit_text(ct,reply_markup=ck,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(ct,reply_markup=ck,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_conf_sbot_')))
@_loc
async def cb_pcsb(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None)
	try:am=int(callback.data.replace('p2p_conf_sbot_',''))
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	ok,res=exe_pstb(callback.from_user.id,am)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name));st=_lf('🎉 <b>УСПЕШНАЯ ПРОДАЖА</b>\n<code>·····················</code>\n{0}, ты успешно продал <b>{1} MPOINT</b> за <b>{2} mCoin!</b>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {3} mCoin</blockquote>\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> Баланс: <b>{4} mCoin</b>',(_fmt(ul,'',-1),_fmt(for_num(res['amount_mp']),'',-1),_fmt(for_num(res['total_mcoin']),'',-1),_fmt(for_num(res['rate']),'',-1),_fmt(for_num(get_user(callback.from_user.id)['balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_0_1",icon_custom_emoji_id='5393194986252542669',style='success'),IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_0_-1",icon_custom_emoji_id='5382261056078881010',style='danger')],[IKB(text=_l('В меню обмена'),callback_data='p2p_main',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_sell_buyer_')))
@_loc
async def cb_p2_se_bu(callback:types.CallbackQuery):
	try:bi=int(callback.data.replace('p2p_sell_buyer_',''))
	except Exception:await callback.answer(_l('Ошибка!'),show_alert=True);return
	bp=get_pa(bi)
	if not bp['buy_order_active']or bp['mcoin_balance']<=0 or bp['buy_price']<=0:await callback.answer(_l('У этого покупателя больше нет активных заявок!'),show_alert=True);return
	dn=get_udn(bi);ma=bp['mcoin_balance']//bp['buy_price'];su=get_user(callback.from_user.id);sm=su.get('mp_balance',0)or 0;txt=_lf('<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji><b>ПРОДАТЬ MPOINT</b>\n<code>·····················</code>\n<i>👤 Покупатель: <a href="tg://user?id={0}">{1}</a>\n💞 Рейтинг: {2}\n❇️ Готов купить: до {3} MP\n💸 Курс: 1 MP = {4} mCoin\n·····················\n🔘 Комиссия: 0%</i>\n<blockquote><i>ℹ️ Напишите в ответ на это сообщение, сколько вы хотите продать, или выберите один из вариантов ниже.</i></blockquote>',(_fmt(bi,'',-1),_fmt(dn,'',-1),_fmt(bp['rating'],'',-1),_fmt(for_num(ma),'',-1),_fmt(for_num(bp['buy_price']),'',-1)));p2p_ua[callback.from_user.id]=f"sell_buyer_{bi}";kb=IKM(inline_keyboard=[[IKB(text='1 MP',callback_data=f"p2p_sbuy_{bi}_1"),IKB(text='5 MP',callback_data=f"p2p_sbuy_{bi}_5"),IKB(text='10 MP',callback_data=f"p2p_sbuy_{bi}_10")],[IKB(text='25 MP',callback_data=f"p2p_sbuy_{bi}_25"),IKB(text='50 MP',callback_data=f"p2p_sbuy_{bi}_50"),IKB(text='100 MP',callback_data=f"p2p_sbuy_{bi}_100")],[IKB(text=_l('Все мои MP'),callback_data=f"p2p_sbuy_{bi}_{min(sm,ma)}")],[IKB(text=_l('Назад'),callback_data='p2p_sell_list',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_sbuy_')))
@_loc
async def cb_p2_se_bu_am(callback:types.CallbackQuery):
	pa=callback.data.replace('p2p_sbuy_','').split('_')
	if len(pa)<2:return
	bi=int(pa[0]);am=int(pa[1]);bp=get_pa(bi);si=callback.from_user.id;su=get_user(si);sl=get_um(si,get_udn(callback.from_user.id,callback.from_user.first_name))
	if su.get('mp_balance',0)<am:
		sh=am-su.get('mp_balance',0);et=_lf('🚫 <i>{0}, не хватает <b>{1} MP!</b></i>',(_fmt(sl,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data=f"p2p_sell_buyer_{bi}",icon_custom_emoji_id='5255703720078879038')]])
		try:await callback.message.edit_text(et,reply_markup=ek,parse_mode=PM.HTML)
		except Exception:await callback.message.answer(et,reply_markup=ek,parse_mode=PM.HTML)
		return
	tm=am*bp['buy_price'];ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ СДЕЛКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь продать {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(sl,'',-1),_fmt(for_num(am),'',-1),_fmt(for_num(tm),'',-1),_fmt(for_num(bp['buy_price']),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_sbuy_{bi}_{am}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]])
	try:await callback.message.edit_text(ct,reply_markup=ck,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(ct,reply_markup=ck,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_conf_sbuy_')))
@_loc
async def cb_p2_co_se_bu(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None);pa=callback.data.replace('p2p_conf_sbuy_','').split('_')
	if len(pa)<2:return
	bi=int(pa[0]);am=int(pa[1]);si=callback.from_user.id;ok,res=ex_p2_se_to_bu(si,bi,am)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	bn=get_udn(bi);sl=get_um(si,get_udn(callback.from_user.id,callback.from_user.first_name));st=_lf('🎉 <b>УСПЕШНАЯ СДЕЛКА</b>\n<code>·····················</code>\n{0}, ты успешно продал <b>{1} MPOINT</b> покупателю <a href="tg://user?id={2}">{3}</a> за <b>{4} mCoin!</b>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {5} mCoin</blockquote>\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> Баланс: <b>{6} mCoin</b>',(_fmt(sl,'',-1),_fmt(for_num(res['amount_mp']),'',-1),_fmt(bi,'',-1),_fmt(bn,'',-1),_fmt(for_num(res['total_mcoin']),'',-1),_fmt(for_num(res['rate']),'',-1),_fmt(for_num(get_user(si)['balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_{bi}_1",icon_custom_emoji_id='5393194986252542669',style='success'),IKB(text='1',callback_data=f"p2p_rate_{res["deal_id"]}_{bi}_-1",icon_custom_emoji_id='5382261056078881010',style='danger')],[IKB(text=_l('В меню обмена'),callback_data='p2p_main',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_deposit'))
@_loc
async def cb_pd(callback:types.CallbackQuery):
	await callback.answer();txt=_l('📥 <b>ПОПОЛНЕНИЕ БАЛАНСА ОБМЕННИКА</b>\n<code>·····················</code>\n<i>Выберите, какую валюту вы хотите перевести с основного баланса на баланс обменника:</i>');kb=IKM(inline_keyboard=[[IKB(text='mCoin 💰',callback_data='p2p_dep_mcoin'),IKB(text='MPOINT 💎',callback_data='p2p_dep_mpoint')],[IKB(text=_l('Назад'),callback_data='p2p_manage',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_dep_mcoin'))
@_loc
async def cb_pdm(callback:types.CallbackQuery):
	await callback.answer();p2p_ua[callback.from_user.id]='dep_mcoin';uu=get_user(callback.from_user.id);bal=uu.get('balance',0);p2p=get_pa(callback.from_user.id);ts=msk_day();if2=p2p['last_deposit_date']!=ts;cs=_l('<b>0% (1-е пополнение за день)</b>')if if2 else'<b>1.5%</b>';txt=_lf('📥 <b>ПОПОЛНЕНИЕ mCoin</b>\n<code>·····················</code>\n💰 Основной баланс: <b>{0} m¢</b>\n🔘 Комиссия: {1}\n\n<i>Напишите в ответ или в чат сумму mCoin для пополнения, или выберите вариант:</i>',(_fmt(for_num(bal),'',-1),_fmt(cs,'',-1)));kb=IKM(inline_keyboard=[[IKB(text='100k',callback_data='p2p_dmc_100000'),IKB(text='500k',callback_data='p2p_dmc_500000'),IKB(text='1M',callback_data='p2p_dmc_1000000')],[IKB(text='5M',callback_data='p2p_dmc_5000000'),IKB(text='10M',callback_data='p2p_dmc_10000000'),IKB(text=_l('Все m¢'),callback_data=f"p2p_dmc_{bal}")],[IKB(text=_l('Назад'),callback_data='p2p_deposit',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_dmc_')))
@_loc
async def cb_pdma(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None)
	try:amt=int(callback.data.replace('p2p_dmc_',''))
	except Exception:return
	ok,res=dep_tpm(callback.from_user.id,amt)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name));cs=_l('<blockquote><b>🆓 Комиссия не списана (1-е пополнение за день)</b></blockquote>')if res['is_first']else _lf('<blockquote><b>🔘 Комиссия: 1,5% ({0} mCoin)</b></blockquote>',(_fmt(for_num(res['fee']),'',-1),));st=_lf('✅ <b>УСПЕШНОЕ ПОПОЛНЕНИЕ</b>\n<code>·····················</code>\n{0}, твои <b>{1} mCoin</b> зачислены на баланс обменника.\n{2}\n<blockquote>💰 mCoin (обменник): <b>{3}</b></blockquote>\n<blockquote>💎 MPOINT (обменник): <b>{4}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(amt),'',-1),_fmt(cs,'',-1),_fmt(for_num(res['mcoin_balance']),'',-1),_fmt(for_num(res['mp_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_dep_mpoint'))
@_loc
async def cb_p2_de_mp(callback:types.CallbackQuery):
	await callback.answer();p2p_ua[callback.from_user.id]='dep_mpoint';uu=get_user(callback.from_user.id);bal=uu.get('mp_balance',0);txt=_lf('📥 <b>ПОПОЛНЕНИЕ MPOINT</b>\n<code>·····················</code>\n💎 Основной баланс: <b>{0} MP</b>\n🔘 Комиссия: <b>0%</b>\n\n<i>Напишите в ответ или в чат количество MPOINT для пополнения, или выберите вариант:</i>',(_fmt(for_num(bal),'',-1),));kb=IKM(inline_keyboard=[[IKB(text='5 MP',callback_data='p2p_dmp_5'),IKB(text='10 MP',callback_data='p2p_dmp_10'),IKB(text='25 MP',callback_data='p2p_dmp_25')],[IKB(text='50 MP',callback_data='p2p_dmp_50'),IKB(text='100 MP',callback_data='p2p_dmp_100'),IKB(text=_l('Все MP'),callback_data=f"p2p_dmp_{bal}")],[IKB(text=_l('Назад'),callback_data='p2p_deposit',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_dmp_')))
@_loc
async def cb_p2_de_mp_am(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None)
	try:amt=int(callback.data.replace('p2p_dmp_',''))
	except Exception:return
	ok,res=de_to_p2_mp(callback.from_user.id,amt)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name));st=_lf('✅ <b>УСПЕШНОЕ ПОПОЛНЕНИЕ</b>\n<code>·····················</code>\n{0}, твои <b>{1} MPOINT</b> зачислены на баланс обменника.\n<blockquote><b>🆓 Комиссия не списана</b></blockquote>\n<blockquote>💰 mCoin (обменник): <b>{2}</b></blockquote>\n<blockquote>💎 MPOINT (обменник): <b>{3}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(amt),'',-1),_fmt(for_num(res['mcoin_balance']),'',-1),_fmt(for_num(res['mp_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_withdraw'))
@_loc
async def cb_pw(callback:types.CallbackQuery):
	await callback.answer();txt=_l('📤 <b>ВЫВОД С БАЛАНСА ОБМЕННИКА</b>\n<code>·····················</code>\n<i>Выберите, какую валюту вы хотите вывести с обменника на основной баланс:</i>');kb=IKM(inline_keyboard=[[IKB(text='mCoin 💰',callback_data='p2p_wth_mcoin'),IKB(text='MPOINT 💎',callback_data='p2p_wth_mpoint')],[IKB(text=_l('Назад'),callback_data='p2p_manage',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_wth_mcoin'))
@_loc
async def cb_pwm(callback:types.CallbackQuery):
	await callback.answer();p2p_ua[callback.from_user.id]='wth_mcoin';p2p=get_pa(callback.from_user.id);bal=p2p['mcoin_balance'];txt=_lf('📤 <b>ВЫВОД mCoin</b>\n<code>·····················</code>\n💰 На балансе обменника: <b>{0} m¢</b>\n\n<i>Напишите в ответ или в чат сумму mCoin для вывода, или выберите вариант:</i>',(_fmt(for_num(bal),'',-1),));kb=IKM(inline_keyboard=[[IKB(text='100k',callback_data='p2p_wmc_100000'),IKB(text='500k',callback_data='p2p_wmc_500000'),IKB(text='1M',callback_data='p2p_wmc_1000000')],[IKB(text='5M',callback_data='p2p_wmc_5000000'),IKB(text='10M',callback_data='p2p_wmc_10000000'),IKB(text=_l('Все m¢'),callback_data=f"p2p_wmc_{bal}")],[IKB(text=_l('Назад'),callback_data='p2p_withdraw',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_wmc_')))
@_loc
async def cb_pwma(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None)
	try:amt=int(callback.data.replace('p2p_wmc_',''))
	except Exception:return
	ok,res=wit_fpm(callback.from_user.id,amt)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name));st=_lf('✅ <b>УСПЕШНЫЙ ВЫВОД</b>\n<code>·····················</code>\n{0}, твои <b>{1} mCoin</b> выведены на основной баланс.\n<blockquote>💰 mCoin (обменник): <b>{2}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(amt),'',-1),_fmt(for_num(res['mcoin_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_wth_mpoint'))
@_loc
async def cb_p2_wt_mp(callback:types.CallbackQuery):
	await callback.answer();p2p_ua[callback.from_user.id]='wth_mpoint';p2p=get_pa(callback.from_user.id);bal=p2p['mp_balance'];txt=_lf('📤 <b>ВЫВОД MPOINT</b>\n<code>·····················</code>\n💎 На балансе обменника: <b>{0} MP</b>\n\n<i>Напишите в ответ или в чат количество MPOINT для вывода, или выберите вариант:</i>',(_fmt(for_num(bal),'',-1),));kb=IKM(inline_keyboard=[[IKB(text='5 MP',callback_data='p2p_wmp_5'),IKB(text='10 MP',callback_data='p2p_wmp_10'),IKB(text='25 MP',callback_data='p2p_wmp_25')],[IKB(text='50 MP',callback_data='p2p_wmp_50'),IKB(text='100 MP',callback_data='p2p_wmp_100'),IKB(text=_l('Все MP'),callback_data=f"p2p_wmp_{bal}")],[IKB(text=_l('Назад'),callback_data='p2p_withdraw',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('p2p_wmp_')))
@_loc
async def cb_p2_wt_mp_am(callback:types.CallbackQuery):
	p2p_ua.pop(callback.from_user.id,None)
	try:amt=int(callback.data.replace('p2p_wmp_',''))
	except Exception:return
	ok,res=wi_fr_p2_mp(callback.from_user.id,amt)
	if not ok:await callback.answer(_lf('Ошибка: {0}',(_fmt(res,'',-1),)),show_alert=True);return
	ul=get_um(callback.from_user.id,get_udn(callback.from_user.id,callback.from_user.first_name));st=_lf('✅ <b>УСПЕШНЫЙ ВЫВОД</b>\n<code>·····················</code>\n{0}, твои <b>{1} MPOINT</b> выведены на основной баланс.\n<blockquote>💎 MPOINT (обменник): <b>{2}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(amt),'',-1),_fmt(for_num(res['mp_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]])
	try:await callback.message.edit_text(st,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(st,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_set_sell_price'))
@_loc
async def cb_pssp(callback:types.CallbackQuery):
	await callback.answer();p2p_ua[callback.from_user.id]='set_sell_price';txt=_l('💰 <b>ИЗМЕНИТЬ КУРС ПРОДАЖИ</b>\n<code>·····················</code>\n<i>Напишите новый курс продажи (сколько mCoin вы хотите получать за 1 MP, например: <b>15000</b> или <b>15.000</b>):</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='p2p_manage',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='p2p_set_buy_price'))
@_loc
async def cb_psbp(callback:types.CallbackQuery):
	await callback.answer();p2p_ua[callback.from_user.id]='set_buy_price';txt=_l('💳 <b>ИЗМЕНИТЬ КУРС ПОКУПКИ</b>\n<code>·····················</code>\n<i>Напишите новый курс покупки (сколько mCoin вы готовы платить за 1 MP, например: <b>12000</b> или <b>12.000</b>):</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='p2p_manage',icon_custom_emoji_id='5255703720078879038')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='noop_p2p'))
@_loc
async def cb_np(callback:types.CallbackQuery):await callback.answer()
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_refresh'))
@_loc
async def cb_sr(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	adm_ss.pop(callback.from_user.id,None);await callback.answer(_l('Обновлено!'));txt,kb=ren_sm()
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_tog_sell'))
@_loc
async def cb_sts(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	cfg=get_ps();nv=0 if cfg.get('official_sell_enabled',1)else 1;cursor.execute('UPDATE p2p_settings SET official_sell_enabled = ? WHERE id = 1',(nv,));conn.commit();_adm_log(callback.from_user,'p2p_settings',details={'setting':'official_sell_enabled','enabled':bool(nv)});await callback.answer(_l('Статус оф. продажи изменен!'));txt,kb=ren_sm()
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_tog_buy'))
@_loc
async def cb_stb(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	cfg=get_ps();nv=0 if cfg.get('official_buy_enabled',1)else 1;cursor.execute('UPDATE p2p_settings SET official_buy_enabled = ? WHERE id = 1',(nv,));conn.commit();_adm_log(callback.from_user,'p2p_settings',details={'setting':'official_buy_enabled','enabled':bool(nv)});await callback.answer(_l('Статус оф. покупки изменен!'));txt,kb=ren_sm()
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_reroll'))
@_loc
async def cb_se_re(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	ok,res=upd_prf(force=True)
	if ok:_adm_log(callback.from_user,'p2p_settings',details={'setting':'reroll','value':for_num(res['official_sell_rate'])})
	await callback.answer(_lf('Новый курс: {0} mCoin!',(_fmt(for_num(res['official_sell_rate']),'',-1),)),show_alert=True);txt,kb=ren_sm()
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_set_sell'))
@_loc
async def cb_sss(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	adm_ss[callback.from_user.id]='set_sell_rate';await callback.answer();txt=_l('✏️ <b>ЗАДАТЬ КУРС ОФ. ПРОДАЖИ</b>\n<code>································</code>\n<i>Напишите новый фиксированный курс продажи для бота (например: <b>15000</b> или <b>15.000</b>):</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Назад в /sexchange'),callback_data='sexch_refresh')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_set_buy'))
@_loc
async def cb_ssb(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	adm_ss[callback.from_user.id]='set_buy_rate';await callback.answer();txt=_l('✏️ <b>ЗАДАТЬ КУРС ОФ. ПОКУПКИ</b>\n<code>································</code>\n<i>Напишите новый фиксированный курс покупки для бота (например: <b>15000</b> или <b>15.000</b>):</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Назад в /sexchange'),callback_data='sexch_refresh')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_set_range'))
@_loc
async def cb_ssr(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	adm_ss[callback.from_user.id]='set_range';await callback.answer();txt=_l('📊 <b>ИЗМЕНИТЬ ДИАПАЗОН СКАЧКОВ КУРСА</b>\n<code>································</code>\n<i>Напишите минимальный и максимальный курс через дефис или пробел (например: <b>7000-29000</b> или <b>7.000-29.000</b>):</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Назад в /sexchange'),callback_data='sexch_refresh')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='sexch_set_interval'))
@_loc
async def cb_ssi(callback:types.CallbackQuery):
	if callback.from_user.id not in ADMINS:return
	adm_ss[callback.from_user.id]='set_interval';await callback.answer();txt=_l('⏱ <b>ИЗМЕНИТЬ ИНТЕРВАЛ СМЕНЫ КУРСА</b>\n<code>································</code>\n<i>Напишите интервал в минутах (например: <b>150</b> для 2ч 30мин):</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Назад в /sexchange'),callback_data='sexch_refresh')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.message(_inl_fil(lambda message:message.text and(message.from_user.id in adm_ss or message.from_user.id in p2p_ua or message.reply_to_message and(_p2p_ra(message.reply_to_message)is not None or'КУПИТЬ MPOINT'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ПРОДАТЬ MPOINT'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'Сколько mCoin пополняем?'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'Сколько MPOINT пополняем?'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ПОПОЛНЕНИЕ mCoin'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ПОПОЛНЕНИЕ MPOINT'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ВЫВОД mCoin'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ВЫВОД MPOINT'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'Сколько mCoin выводим?'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'Сколько MPOINT выводим?'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ИЗМЕНИТЬ КУРС ПРОДАЖИ'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')or'ИЗМЕНИТЬ КУРС ПОКУПКИ'in(_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or'')))))
@_loc
async def pro_paarm(message:types.Message):
	if message.chat.type!='private':return
	uid=message.from_user.id;rt2=message.text.strip();rt=_cp(message.reply_to_message.text or'')or _cp(message.reply_to_message.caption or'')or''if message.reply_to_message else'';ua=_p2p_ra(message.reply_to_message)or p2p_ua.get(uid);aa=adm_ss.get(uid)
	if ua:rt=''
	if aa and uid in ADMINS:
		if aa=='set_sell_rate':
			val=par_amo(rt2)
			if val is None or val<=0:await message.reply(_l('<i>Курс должен быть положительным числом!</i>'),parse_mode=PM.HTML);return
			cursor.execute('UPDATE p2p_settings SET official_sell_rate = ? WHERE id = 1',(val,));conn.commit();_adm_log(message.from_user,'p2p_settings',details={'setting':'official_sell_rate','value':for_num(val)});adm_ss.pop(uid,None);st=_lf('✅ <i>Официальный курс продажи установлен: <b>1 MP = {0} mCoin</b></i>',(_fmt(for_num(val),'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('В меню /sexchange'),callback_data='sexch_refresh')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
		if aa=='set_buy_rate':
			val=par_amo(rt2)
			if val is None or val<=0:await message.reply(_l('<i>Курс должен быть положительным числом!</i>'),parse_mode=PM.HTML);return
			cursor.execute('UPDATE p2p_settings SET official_buy_rate = ? WHERE id = 1',(val,));conn.commit();_adm_log(message.from_user,'p2p_settings',details={'setting':'official_buy_rate','value':for_num(val)});adm_ss.pop(uid,None);st=_lf('✅ <i>Официальный курс покупки установлен: <b>1 MP = {0} mCoin</b></i>',(_fmt(for_num(val),'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('В меню /sexchange'),callback_data='sexch_refresh')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
		if aa=='set_range':
			cl=rt2.replace('–','-').replace('—','-').replace(' ','-');pa=[p for p in cl.split('-')if p]
			if len(pa)>=2:
				rm=par_amo(pa[0]);rm2=par_amo(pa[1])
				if rm and rm2 and rm>0 and rm2>rm:cursor.execute('UPDATE p2p_settings SET rate_min = ?, rate_max = ? WHERE id = 1',(rm,rm2));conn.commit();_adm_log(message.from_user,'p2p_settings',details={'setting':'rate_range','value':f"{for_num(rm)}-{for_num(rm2)}"});adm_ss.pop(uid,None);st=_lf('✅ <i>Диапазон скачков курса успешно установлен: <b>{0} — {1} mCoin</b></i>',(_fmt(for_num(rm),'',-1),_fmt(for_num(rm2),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('В меню /sexchange'),callback_data='sexch_refresh')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
			await message.reply(_l('<i>Введите диапазон в формате: <b>7000-29000</b> или <b>7.000-29.000</b> (мин &lt; макс)!</i>'),parse_mode=PM.HTML);return
		if aa=='set_interval':
			try:
				mi=int(rt2)
				if mi<1:raise ValueError()
				cursor.execute('UPDATE p2p_settings SET interval_minutes = ? WHERE id = 1',(mi,));conn.commit();_adm_log(message.from_user,'p2p_settings',details={'setting':'interval_minutes','value':str(mi)});adm_ss.pop(uid,None);st=_lf('✅ <i>Интервал смены курса установлен: <b>{0} мин. ({1}ч {2}м)</b></i>',(_fmt(mi,'',-1),_fmt(mi//60,'',-1),_fmt(mi%60,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('В меню /sexchange'),callback_data='sexch_refresh')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
			except Exception:await message.reply(_l('<i>Интервал должен быть положительным числом минут (например: 150)!</i>'),parse_mode=PM.HTML);return
	ra=par_amo(rt2)
	if ua=='set_sell_price'or'ИЗМЕНИТЬ КУРС ПРОДАЖИ'in rt:
		if ra is None or ra<=0:await message.reply(_l('<i>Курс должен быть положительным числом!</i>'),parse_mode=PM.HTML);return
		p2p_ua.pop(uid,None);cursor.execute('UPDATE p2p_accounts SET sell_price = ? WHERE user_id = ?',(ra,uid));conn.commit();st=_lf('✅ <i>Курс продажи успешно установлен: <b>1 MP = {0} mCoin</b></i>',(_fmt(for_num(ra),'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if ua=='set_buy_price'or'ИЗМЕНИТЬ КУРС ПОКУПКИ'in rt:
		if ra is None or ra<=0:await message.reply(_l('<i>Курс должен быть положительным числом!</i>'),parse_mode=PM.HTML);return
		p2p_ua.pop(uid,None);cursor.execute('UPDATE p2p_accounts SET buy_price = ? WHERE user_id = ?',(ra,uid));conn.commit();st=_lf('✅ <i>Курс покупки успешно установлен: <b>{0} mCoin = 1 MP</b></i>',(_fmt(for_num(ra),'',-1),));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if ua=='dep_mcoin'or'ПОПОЛНЕНИЕ mCoin'in rt or'Сколько mCoin пополняем?'in rt:
		if ra is None or ra<=0:await message.reply(_l('<i>Сумма должна быть положительным числом!</i>'),parse_mode=PM.HTML);return
		p2p_ua.pop(uid,None);ok,res=dep_tpm(uid,ra)
		if not ok:await message.reply(_lf('<i>Ошибка: {0}</i>',(_fmt(res,'',-1),)),parse_mode=PM.HTML);return
		ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));cs=_l('<blockquote><b>🆓 Комиссия не списана (1-е пополнение за день)</b></blockquote>')if res['is_first']else _lf('<blockquote><b>🔘 Комиссия: 1,5% ({0} mCoin)</b></blockquote>',(_fmt(for_num(res['fee']),'',-1),));st=_lf('✅ <b>УСПЕШНОЕ ПОПОЛНЕНИЕ</b>\n<code>·····················</code>\n{0}, твои <b>{1} mCoin</b> зачислены на баланс обменника.\n{2}\n<blockquote>💰 mCoin (обменник): <b>{3}</b></blockquote>\n<blockquote>💎 MPOINT (обменник): <b>{4}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(cs,'',-1),_fmt(for_num(res['mcoin_balance']),'',-1),_fmt(for_num(res['mp_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if ua=='dep_mpoint'or'ПОПОЛНЕНИЕ MPOINT'in rt or'Сколько MPOINT пополняем?'in rt:
		if ra is None or ra<=0:await message.reply(_l('<i>Сумма должна быть положительным числом!</i>'),parse_mode=PM.HTML);return
		p2p_ua.pop(uid,None);ok,res=de_to_p2_mp(uid,ra)
		if not ok:await message.reply(_lf('<i>Ошибка: {0}</i>',(_fmt(res,'',-1),)),parse_mode=PM.HTML);return
		ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));st=_lf('✅ <b>УСПЕШНОЕ ПОПОЛНЕНИЕ</b>\n<code>·····················</code>\n{0}, твои <b>{1} MPOINT</b> зачислены на баланс обменника.\n<blockquote><b>🆓 Комиссия не списана</b></blockquote>\n<blockquote>💰 mCoin (обменник): <b>{2}</b></blockquote>\n<blockquote>💎 MPOINT (обменник): <b>{3}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(res['mcoin_balance']),'',-1),_fmt(for_num(res['mp_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if ua=='wth_mcoin'or'ВЫВОД mCoin'in rt or'Сколько mCoin выводим?'in rt:
		if ra is None or ra<=0:await message.reply(_l('<i>Сумма должна быть положительным числом!</i>'),parse_mode=PM.HTML);return
		p2p_ua.pop(uid,None);ok,res=wit_fpm(uid,ra)
		if not ok:await message.reply(_lf('<i>Ошибка: {0}</i>',(_fmt(res,'',-1),)),parse_mode=PM.HTML);return
		ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));st=_lf('✅ <b>УСПЕШНЫЙ ВЫВОД</b>\n<code>·····················</code>\n{0}, твои <b>{1} mCoin</b> выведены на основной баланс.\n<blockquote>💰 mCoin (обменник): <b>{2}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(res['mcoin_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if ua=='wth_mpoint'or'ВЫВОД MPOINT'in rt or'Сколько MPOINT выводим?'in rt:
		if ra is None or ra<=0:await message.reply(_l('<i>Сумма должна быть положительным числом!</i>'),parse_mode=PM.HTML);return
		p2p_ua.pop(uid,None);ok,res=wi_fr_p2_mp(uid,ra)
		if not ok:await message.reply(_lf('<i>Ошибка: {0}</i>',(_fmt(res,'',-1),)),parse_mode=PM.HTML);return
		ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));st=_lf('✅ <b>УСПЕШНЫЙ ВЫВОД</b>\n<code>·····················</code>\n{0}, твои <b>{1} MPOINT</b> выведены на основной баланс.\n<blockquote>💎 MPOINT (обменник): <b>{2}</b></blockquote>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(res['mp_balance']),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Управление обменом'),callback_data='p2p_manage',style='primary')]]);await message.reply(st,reply_markup=kb,parse_mode=PM.HTML);return
	if ua=='buy_bot_custom'or'КУПИТЬ MPOINT'in rt and'Оф. Покупка'in rt:
		if ra is None or ra<=0:return
		p2p_ua.pop(uid,None);upd_prf(force=False);cfg=get_ps();br=cfg.get('official_buy_rate',10000);uu=get_user(uid);ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));tc=ra*br
		if uu['balance']<tc:sh=tc-uu['balance'];et=_lf('🚫 <i>{0}, не хватает <b>{1} mCoin!</b></i>',(_fmt(ul,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='p2p_buy_bot',icon_custom_emoji_id='5255703720078879038')]]);await message.reply(et,reply_markup=ek,parse_mode=PM.HTML);return
		ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ ПОКУПКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь купить {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Оф. курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(tc),'',-1),_fmt(for_num(br),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_bbot_{ra}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]]);await message.reply(ct,reply_markup=ck,parse_mode=PM.HTML);return
	if ua and ua.startswith('buy_seller_')or'КУПИТЬ MPOINT'in rt and'Продавец:'in rt:
		if ra is None or ra<=0:return
		if ua and ua.startswith('buy_seller_'):si=int(ua.replace('buy_seller_',''))
		else:
			m=re.search('tg://user\\?id=(\\d+)',rt)
			if not m:return
			si=int(m.group(1))
		p2p_ua.pop(uid,None);sp=get_pa(si);bu=get_user(uid);bl=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));tc=ra*sp['sell_price']
		if bu['balance']<tc:sh=tc-bu['balance'];et=_lf('🚫 <i>{0}, не хватает <b>{1} mCoin!</b></i>',(_fmt(bl,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data=f"p2p_buy_seller_{si}",icon_custom_emoji_id='5255703720078879038')]]);await message.reply(et,reply_markup=ek,parse_mode=PM.HTML);return
		ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ СДЕЛКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь купить {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(bl,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(tc),'',-1),_fmt(for_num(sp['sell_price']),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_buy_{si}_{ra}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]]);await message.reply(ct,reply_markup=ck,parse_mode=PM.HTML);return
	if ua=='sell_bot_custom'or'ПРОДАТЬ MPOINT'in rt and'Оф. Продажа'in rt:
		if ra is None or ra<=0:return
		p2p_ua.pop(uid,None);upd_prf(force=False);cfg=get_ps();sr=cfg.get('official_sell_rate',10000);uu=get_user(uid);ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name))
		if uu.get('mp_balance',0)<ra:sh=ra-uu.get('mp_balance',0);et=_lf('🚫 <i>{0}, не хватает <b>{1} MP!</b></i>',(_fmt(ul,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data='p2p_sell_bot',icon_custom_emoji_id='5255703720078879038')]]);await message.reply(et,reply_markup=ek,parse_mode=PM.HTML);return
		tm=ra*sr;ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ СДЕЛКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь продать {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Оф. курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(ul,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(tm),'',-1),_fmt(for_num(sr),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_sbot_{ra}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]]);await message.reply(ct,reply_markup=ck,parse_mode=PM.HTML);return
	if ua and ua.startswith('sell_buyer_')or'ПРОДАТЬ MPOINT'in rt and'Покупатель:'in rt:
		if ra is None or ra<=0:return
		if ua and ua.startswith('sell_buyer_'):bi=int(ua.replace('sell_buyer_',''))
		else:
			m=re.search('tg://user\\?id=(\\d+)',rt)
			if not m:return
			bi=int(m.group(1))
		p2p_ua.pop(uid,None);bp=get_pa(bi);su=get_user(uid);sl=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name))
		if su.get('mp_balance',0)<ra:sh=ra-su.get('mp_balance',0);et=_lf('🚫 <i>{0}, не хватает <b>{1} MP!</b></i>',(_fmt(sl,'',-1),_fmt(for_num(sh),'',-1)));ek=IKM(inline_keyboard=[[IKB(text=_l('Назад'),callback_data=f"p2p_sell_buyer_{bi}",icon_custom_emoji_id='5255703720078879038')]]);await message.reply(et,reply_markup=ek,parse_mode=PM.HTML);return
		tm=ra*bp['buy_price'];ct=_lf('<tg-emoji emoji-id="5452069934089641166">❓</tg-emoji> <b>ПОДТВЕРЖДЕНИЕ СДЕЛКИ</b>\n<code>·····················</code>\n<i>{0}, ты точно <b>хочешь продать {1} MPOINT</b> за <b>{2} mCoin?</b></i>\n<blockquote><tg-emoji emoji-id="5402186569006210455">💱</tg-emoji> Курс: {3} mCoin</blockquote>\n<blockquote>🔘 Комиссия: 0% = 0 mCoin</blockquote>',(_fmt(sl,'',-1),_fmt(for_num(ra),'',-1),_fmt(for_num(tm),'',-1),_fmt(for_num(bp['buy_price']),'',-1)));ck=IKM(inline_keyboard=[[IKB(text=_l('Да ✅'),callback_data=f"p2p_conf_sbuy_{bi}_{ra}",style='success'),IKB(text=_l('Отмена 💢'),callback_data='p2p_cancel_buy',style='danger')]])
TEGI={'heart':{'name':'Сердце','emoji':'💝','stars':15,'tg_gift_id':'5170145012310081615'},'bear':{'name':'Мишка','emoji':'🧸','stars':15,'tg_gift_id':'5170233102089322756'},'box':{'name':'Подарок','emoji':'🎁','stars':25,'tg_gift_id':'5170250947678437525'},'champagne':{'name':'Шампанское','emoji':'🍾','stars':50,'tg_gift_id':'6028601630662853006'},'bouquet':{'name':'Букет','emoji':'💐','stars':50,'tg_gift_id':'5170314324215857265'},'ring':{'name':'Кольцо','emoji':'💍','stars':100,'tg_gift_id':'5170690322832818290'}}
_tem_ut={}
_tem_uc={}
_tem_wc={}
_tem_wt=set()
def get_ts(user_id:int)->dict:
	try:
		cursor.execute('SELECT gifts_sent, stars_spent FROM temple_user_stats WHERE user_id = ?',(user_id,));row=cursor.fetchone()
		if row:return{'gifts_sent':row[0]or 0,'stars_spent':row[1]or 0}
		return{'gifts_sent':0,'stars_spent':0}
	except Exception:return{'gifts_sent':0,'stars_spent':0}
def rec_tg(sender_id:int,receiver_id:int,gift_key:str,gift_name:str,stars_cost:int,comment:str=''):
	ns=datetime.now().strftime('%d.%m.%Y %H:%M:%S')
	try:cursor.execute('\n            INSERT INTO temple_user_stats (user_id, gifts_sent, stars_spent, updated_at)\n            VALUES (?, 1, ?, ?)\n            ON CONFLICT (user_id) DO UPDATE SET\n                gifts_sent = temple_user_stats.gifts_sent + 1,\n                stars_spent = temple_user_stats.stars_spent + EXCLUDED.stars_spent,\n                updated_at = EXCLUDED.updated_at\n        ',(sender_id,stars_cost,ns));cursor.execute('\n            INSERT INTO temple_gifts_history (sender_id, receiver_id, gift_key, gift_name, stars_cost, comment, created_at)\n            VALUES (?, ?, ?, ?, ?, ?, ?)\n        ',(sender_id,receiver_id,gift_key,gift_name,stars_cost,comment or'',ns));conn.commit()
	except Exception as e:logger.error(f"Error recording temple gift: {e}")
async def del_tg(user_id:int,gift_key:str,comment:str=''):
	gi=TEGI.get(gift_key)
	if not gi:return False
	try:
		if hasattr(bot,'get_available_gifts'):
			gr=await bot.get_available_gifts();gl=getattr(gr,'gifts',[])
			for g in gl:
				if getattr(g,'star_count',0)==gi['stars']:
					if hasattr(bot,'send_gift'):await bot.send_gift(user_id=user_id,gift_id=g.id,text=comment if comment else None);return True
	except Exception as e:logger.warning(f"deliver_telegram_gift note: {e}")
	try:
		if hasattr(bot,'send_gift'):await bot.send_gift(user_id=user_id,gift_id=gi['tg_gift_id'],text=comment if comment else None);return True
	except Exception as e:logger.warning(f"direct send_gift note: {e}")
	return False
async def res_tt(message:types.Message,raw_target:str)->Optional[int]:
	if not raw_target:
		if message.reply_to_message and message.reply_to_message.from_user:return message.reply_to_message.from_user.id
		return None
	ct=raw_target.strip()
	if ct.startswith('@'):
		cu=ct[1:].lower();u=get_ubu(cu)
		if u:return u['user_id']
		try:
			ch=await bot.get_chat(ct)
			if ch and ch.id:get_user(ch.id);return ch.id
		except Exception:pass
		return None
	elif ct.isdigit():uid=int(ct);get_user(uid);return uid
	else:
		u=get_ubu(ct)
		if u:return u['user_id']
		try:
			ch=await bot.get_chat(f"@{ct}")
			if ch and ch.id:get_user(ch.id);return ch.id
		except Exception:pass
		return None
@_loc
async def sho_tts(event,sender_id:int,sender_name:str,target_id:int,edit:bool=False):
	sl=get_um(sender_id,sender_name);tl=get_um(target_id)
	if sender_id==target_id:ts=_l('<b>самого себя</b>')
	else:ts=tl
	txt=_lf('{0}\n<tg-emoji emoji-id="5472096095280569232">🎁</tg-emoji> Получатель {1} успешно выбран!',(_fmt(sl,'',-1),_fmt(ts,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Отправить подарок'),callback_data=f"temple_gifts_{target_id}",style='success',icon_custom_emoji_id='5846184826184408721')],[IKB(text=_l('Сменить получателя'),callback_data='temple_change_target',style='danger',icon_custom_emoji_id='5264727218734524899')]])
	if edit and isinstance(event,types.CallbackQuery):
		try:await event.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML);return
		except Exception:pass
	if isinstance(event,types.CallbackQuery):await event.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
	else:await event.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.message(Command('temple','храм'))
@dp.message(_inl_fil(lambda message:message.text and re.match('^[!/.]?(храм|temple)(\\s+|$)',message.text,re.IGNORECASE)))
@_loc
async def cmd_tem(message:types.Message):
	uid=message.from_user.id;rt=message.text.strip();pa=re.split('\\s+',rt,maxsplit=1)
	if len(pa)>1 or message.reply_to_message and message.reply_to_message.from_user:
		arg=pa[1].strip()if len(pa)>1 else'';ti=await res_tt(message,arg)
		if not ti:await message.reply(_l('<i>Пользователь не найден! Укажите корректный @username или ID.</i>'),parse_mode=PM.HTML);return
		_tem_ut[uid]=ti;await sho_tts(message,uid,get_udn(message.from_user.id,message.from_user.first_name),ti);return
	txt=_l('[NEW] <tg-emoji emoji-id="5834781387365818180">🎁</tg-emoji><b> Подарочный храм</b>\n\n<tg-emoji emoji-id="5942877472163892475">👥</tg-emoji> В подарочном храме ты сможешь:\n<i>Отправлять подарки своим друзьям.\nРазыгрывать подарки среди игроков.</i>');kb=IKM(inline_keyboard=[[IKB(text=_l('Войти'),callback_data='temple_enter',style='success',icon_custom_emoji_id='5258084656674250503')]]);await message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='temple_enter'))
@_loc
async def cb_te(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name));si='CAACAgUAAxkBAAERq7xqdMNBP-oO2yCEC4DAChXoLQVFjgACCgQAAjHHqVblSt_BbuOy8D0E'
	try:
		sm=await callback.message.answer_sticker(si);await asyncio.sleep(2)
		try:await callback.bot.delete_message(chat_id=callback.message.chat.id,message_id=sm.message_id)
		except Exception:pass
	except Exception:pass
	st=get_ts(uid);txt=_lf('{0}\n<tg-emoji emoji-id="5951637899777677904">👋</tg-emoji> Добро пожаловать в подарочный храм!\n\n<tg-emoji emoji-id="5422360266618707867">📊</tg-emoji> Твоя статистика\n<blockquote> <tg-emoji emoji-id="5357134848857241750">⬜️</tg-emoji>Отправлено подарков: {1}</blockquote>\n<blockquote><tg-emoji emoji-id="5463289097336405244">⭐️</tg-emoji>Потрачено звезд: {2}</blockquote>\n\n<b>Для того чтобы отправить подарок пользователю введи команда <code>храм &lt;username/id&gt;</code></b>',(_fmt(ul,'',-1),_fmt(st['gifts_sent'],'',-1),_fmt(st['stars_spent'],'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('🎁 Подарить себе'),callback_data=f"temple_gifts_{uid}",style='success')]]);await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='temple_change_target'))
@_loc
async def cb_tct(callback:types.CallbackQuery):
	await callback.answer();uid=callback.from_user.id;_tem_wt.add(uid);ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name));txt=_lf('{0}\n<tg-emoji emoji-id="5472096095280569232">🎁</tg-emoji> Отправьте @username или ID получателя (или введите <code>храм &lt;username/id&gt;</code>):',(_fmt(ul,'',-1),))
	try:await callback.message.edit_text(txt,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('temple_back_target_')))
@_loc
async def cb_tbt(callback:types.CallbackQuery):await callback.answer();ti=int(callback.data.replace('temple_back_target_',''));uid=callback.from_user.id;await sho_tts(callback,uid,get_udn(callback.from_user.id,callback.from_user.first_name),ti,edit=True)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('temple_gifts_')))
@_loc
async def cb_tg(callback:types.CallbackQuery):
	await callback.answer();ti=int(callback.data.replace('temple_gifts_',''));uid=callback.from_user.id;ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name));tl=_l('самому себе')if ti==uid else get_um(ti);txt=_lf('{0}\n<tg-emoji emoji-id="5474371208176737086">✉️</tg-emoji> Выберите подарок которой вы хотите подарить {1}',(_fmt(ul,'',-1),_fmt(tl,'',-1)));kb=IKM(inline_keyboard=[[IKB(text='💝',callback_data=f"temple_sel_{ti}_heart"),IKB(text='🧸',callback_data=f"temple_sel_{ti}_bear"),IKB(text='🎁',callback_data=f"temple_sel_{ti}_box")],[IKB(text='🍾',callback_data=f"temple_sel_{ti}_champagne"),IKB(text='💐',callback_data=f"temple_sel_{ti}_bouquet"),IKB(text='💍',callback_data=f"temple_sel_{ti}_ring")],[IKB(text=_l('« Назад'),callback_data=f"temple_back_target_{ti}")]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('temple_sel_')))
@_loc
async def cb_tsg(callback:types.CallbackQuery):
	await callback.answer();pa=callback.data.replace('temple_sel_','').split('_');ti=int(pa[0]);gk=pa[1];uid=callback.from_user.id;gi=TEGI.get(gk,TEGI['heart']);ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name));tl=_l('самому себе')if ti==uid else get_um(ti);co=_tem_uc.get(uid,'');cb=_lf('\n<blockquote>💬 <b>Комментарий:</b> <i>{0}</i></blockquote>\n',(_fmt(html.escape(co),'',-1),))if co else'\n';txt=_lf('{0}\n<tg-emoji emoji-id="5472248119942979457">🤔</tg-emoji> Вы хотите отправить подарок <b>{1} {2} ({3}⭐️)</b> пользователю {4}?\n{5}\n<blockquote><i>Если хотите добавить комментарий к подарку, то нажмите кнопку ниже, если хотите без комментария просто проигнорируйте данное сообщение</i></blockquote>',(_fmt(ul,'',-1),_fmt(gi['emoji'],'',-1),_fmt(_label(gi['name']),'',-1),_fmt(gi['stars'],'',-1),_fmt(tl,'',-1),_fmt(cb,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Отправить'),callback_data=f"temple_pay_{ti}_{gk}",style='primary'),IKB(text=_l('Добавить комментарий')if not co else _l('Изменить комментарий'),callback_data=f"temple_com_{ti}_{gk}",style='primary')],[IKB(text=_l('« Назад'),callback_data=f"temple_gifts_{ti}")]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('temple_com_')))
@_loc
async def cb_tac(callback:types.CallbackQuery):await callback.answer();pa=callback.data.replace('temple_com_','').split('_');ti=int(pa[0]);gk=pa[1];uid=callback.from_user.id;_tem_wc[uid]=ti,gk;ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name));txt=_lf('{0}\n✍️ <b>Напишите комментарий к подарку в чат:</b>',(_fmt(ul,'',-1),));await callback.message.answer(txt,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data.startswith('temple_pay_')))
@_loc
async def cb_tp(callback:types.CallbackQuery):
	await callback.answer();pa=callback.data.replace('temple_pay_','').split('_');ti=int(pa[0]);gk=pa[1];uid=callback.from_user.id;gi=TEGI.get(gk,TEGI['heart']);tn=_l('себе')if ti==uid else get_udn(ti);pa2=f"temple_gift_{uid}_{ti}_{gk}_{secrets.token_hex(4)}";ti2=_lf('Подарок {0} {1}',(_fmt(gi['emoji'],'',-1),_fmt(_label(gi['name']),'',-1)));desc=_lf('Оплата подарка {0} пользователю {1}',(_fmt(_label(gi['name']),'',-1),_fmt(tn,'',-1)))
	try:await callback.message.answer_invoice(title=ti2,description=desc,payload=pa2,currency='XTR',prices=[types.LabeledPrice(label=_lf('{0} {1}',(_fmt(gi['emoji'],'',-1),_fmt(_label(gi['name']),'',-1))),amount=gi['stars'])],provider_token='')
	except Exception as e:await callback.answer(_lf('Ошибка создания счета: {0}',(_fmt(e,'',-1),)),show_alert=True)
@dp.pre_checkout_query(_inl_fil(lambda q:q.invoice_payload and q.invoice_payload.startswith('temple_gift_')))
async def cb_tpc(pre_checkout_query:types.PreCheckoutQuery):await pre_checkout_query.answer(ok=True)
@dp.message(_inl_fil(lambda m:m.successful_payment and m.successful_payment.invoice_payload and m.successful_payment.invoice_payload.startswith('temple_gift_')))
@_loc
async def cb_tsp(message:types.Message):
	pa=message.successful_payment.invoice_payload;pa2=pa.split('_')
	if len(pa2)<6:return
	si=int(pa2[2]);ti=int(pa2[3]);gk=pa2[4];gi=TEGI.get(gk,TEGI['heart']);co=_tem_uc.pop(si,'');rec_tg(si,ti,gk,gi['name'],gi['stars'],co);asyncio.create_task(del_tg(ti,gk,co));sl=get_um(si,get_udn(message.from_user.id,message.from_user.first_name));st=_lf('{0}\n<tg-emoji emoji-id="5472180551517477902">✅</tg-emoji> Ваша заявка обрабатывается!',(_fmt(sl,'',-1),));await message.answer(st,parse_mode=PM.HTML)
	if si==ti:
		try:
			sn=_lf('🎉 <b>Вы успешно подарили себе подарок {0} {1}!</b>\n',(_fmt(gi['emoji'],'',-1),_fmt(_label(gi['name']),'',-1)))
			if co:sn+=f"💬 <i>«{html.escape(co)}»</i>"
			await message.answer(sn,parse_mode=PM.HTML)
		except Exception:pass
	else:
		try:
			tn=_lf('🎉 <b>Вам пришёл подарок {0} {1}!</b>\n👤 От: {2}\n',(_fmt(gi['emoji'],'',-1),_fmt(_label(gi['name'],user_id=ti),'',-1),_fmt(sl,'',-1)),user_id=ti)
			if co:tn+=f"💬 <i>«{html.escape(co)}»</i>"
			await bot.send_message(chat_id=ti,text=tn,parse_mode=PM.HTML)
		except Exception:pass
@dp.message(_inl_fil(lambda message:message.text and(message.from_user.id in _tem_wc or message.from_user.id in _tem_wt)))
@_loc
async def pro_tti(message:types.Message):
	uid=message.from_user.id;rt=message.text.strip()
	if rt.startswith('/')and not rt.lower().startswith(('/храм','/temple')):_tem_wc.pop(uid,None);_tem_wt.discard(uid);return
	if uid in _tem_wc:ti,gk=_tem_wc.pop(uid);_tem_uc[uid]=rt;gi=TEGI.get(gk,TEGI['heart']);ul=get_um(uid,get_udn(message.from_user.id,message.from_user.first_name));tl=_l('самому себе')if ti==uid else get_um(ti);txt=_lf('{0}\n<tg-emoji emoji-id="5472248119942979457">🤔</tg-emoji> Вы хотите отправить подарок <b>{1} {2} ({3}⭐️)</b> пользователю {4}?\n\n<blockquote>💬 <b>Комментарий:</b> <i>{5}</i></blockquote>\n\n<blockquote><i>Если хотите изменить комментарий, нажмите кнопку ниже</i></blockquote>',(_fmt(ul,'',-1),_fmt(gi['emoji'],'',-1),_fmt(_label(gi['name']),'',-1),_fmt(gi['stars'],'',-1),_fmt(tl,'',-1),_fmt(html.escape(rt),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('Отправить'),callback_data=f"temple_pay_{ti}_{gk}",style='primary'),IKB(text=_l('Изменить комментарий'),callback_data=f"temple_com_{ti}_{gk}",style='primary')],[IKB(text=_l('« Назад'),callback_data=f"temple_gifts_{ti}")]]);await message.answer(txt,reply_markup=kb,parse_mode=PM.HTML);return
	if uid in _tem_wt:
		_tem_wt.discard(uid);lt=rt
		if lt.lower().startswith(('храм ','/храм ','!храм ','temple ','/temple ')):lt=lt.split(None,1)[1].strip()
		tu=await res_tt(message,lt)
		if not tu:await message.reply(_l('<i>Пользователь не найден! Укажите корректный @username или ID.</i>'),parse_mode=PM.HTML);return
		_tem_ut[uid]=tu;await sho_tts(message,uid,get_udn(message.from_user.id,message.from_user.first_name),tu);return
@_loc
async def che_tdt():
	while True:
		try:
			now=datetime.now();cursor.execute("SELECT id, user_id, amount, days, percent, profit, end_at_dt FROM time_deposits WHERE status = 'active' AND (end_at_dt <= ? OR end_at_dt NOT GLOB '????-??-??T??:??:??*')",(now.isoformat(),));ro=cursor.fetchall()
			for r in ro:
				di,uid,amt,da,pe,pr,eads=r
				try:ed=datetime.fromisoformat(eads)
				except Exception:continue
				if now>=ed:
					cursor.execute("UPDATE time_deposits SET status = 'completed' WHERE id = ? AND status = 'active'",(di,))
					if cursor.rowcount>0:
						pa=amt+pr;cursor.execute('UPDATE users SET balance = balance + ?, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(pa,pa,uid));conn.commit();cfg=get_bs(uid)
						if cfg.get('notifications_enabled',True):
							try:ud=get_user(uid);mt=_lf('🏦 <b>Депозит завершен!</b>\n<code>·····················</code>\nСрок депозита на {0}д. подошел к концу.\n💰 Выплата: <b>+{1} m¢</b> (прибыль: <b>+{2} m¢</b>)\n<tg-emoji emoji-id="5418238674267556907">⭐</tg-emoji> Баланс: <b>{3} m¢</b>',(_fmt(da,'',-1),_fmt(for_num(pa),'',-1),_fmt(for_num(pr),'',-1),_fmt(for_num(ud['balance']),'',-1)),user_id=uid);await bot.send_message(chat_id=uid,text=mt,parse_mode=PM.HTML)
							except Exception:pass
		except Exception:pass
		await asyncio.sleep(30)
def _acc_si(now_iso):cursor.execute('\n        UPDATE savings_accounts\n        SET accumulated_interest = COALESCE(accumulated_interest, 0.0) + balance * ?, last_accrual = ?\n        WHERE balance > 0\n        ',(.002/24.,now_iso));conn.commit()
async def acc_st():
	while True:
		try:await asyncio.sleep(3600);_acc_si(datetime.now().isoformat())
		except Exception:await asyncio.sleep(60)
async def res_dmlt():
	while True:
		try:
			nm=msk_now();tm=(nm+timedelta(days=1)).replace(hour=0,minute=0,second=0,microsecond=0);ss=(tm-nm).total_seconds()
			if ss>0:await asyncio.sleep(ss+1)
			else:await asyncio.sleep(1)
			ts=msk_day();cursor.execute('UPDATE users SET mp_daily_transferred = 0, mp_daily_date = ?',(ts,));conn.commit()
		except Exception:await asyncio.sleep(60)
async def p2p_rut():
	while True:
		try:upd_prf(force=False)
		except Exception:pass
		await asyncio.sleep(30)
pro_us={}
@_loc
def get_pmm():return IKM(inline_keyboard=[[IKB(text=_l('Продвигать канал'),callback_data='promote_type_channel',style='primary',icon_custom_emoji_id='5469903029144657419')],[IKB(text=_l('Продвигать чат/группу'),callback_data='promote_type_chat',style='primary',icon_custom_emoji_id='5465300082628763143')],[IKB(text=_l('Активные'),callback_data='promote_active',style='success',icon_custom_emoji_id='5809949600152296075'),IKB(text=_l('Завершенные'),callback_data='promote_completed',style='danger',icon_custom_emoji_id='5953810354365538566')],[IKB(text=_l('Правила'),callback_data='promote_rules',style='danger',icon_custom_emoji_id='5222444124698853913')]])
@_loc
async def sen_pmm(chat_id:int,user_id:int,user_first_name:str,message_to_edit:types.Message=None):
	usr=get_user(user_id);mb=usr.get('mp_balance',0)if usr else 0;ul=get_um(user_id,user_first_name);txt=_lf('<tg-emoji emoji-id="5341715473882955310">⚙️</tg-emoji> {0}, <i>что ты хочешь рекламировать?</i>\n----------------------\n<tg-emoji emoji-id="5447644880824181073">⚠️</tg-emoji><b>Обязательно прочитай правила перед добавляем задания!</b>\n----------------------\n<tg-emoji emoji-id="5307594157739515229">💎</tg-emoji> Баланс: <b>{1} MPOINT</b>',(_fmt(ul,'',-1),_fmt(for_num(mb),'',-1)));kb=get_pmm();kb.inline_keyboard.append([app_btn(tasks=True)])
	if message_to_edit:
		try:await message_to_edit.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML);return
		except Exception:pass
	await bot.send_message(chat_id,txt,reply_markup=kb,parse_mode=PM.HTML)
async def sub_check(user_id,chat)->bool:
	try:
		me=await bot.get_chat_member(chat_id=chat,user_id=user_id);st=getattr(me,'status','');sv=getattr(st,'value',str(st)).lower()
		if any(s in sv for s in('member','administrator','creator','owner')):return True
		if getattr(me,'is_member',False):return True
	except Exception as e:logging.warning(f"Failed to check subscription for {chat} / {user_id}: {e}")
	return False
@_eve_rc
def tas_com(user_id,task_id)->bool:
	try:cursor.execute('SELECT 1 FROM user_completed_tasks WHERE user_id = ? AND task_id = ?',(user_id,task_id));return cursor.fetchone()is not None
	except Exception as e:logging.error(f"Task completion check error for {user_id}/{task_id}: {e}");return False
def mar_tc(user_id,task_id):
	try:cursor.execute('INSERT INTO user_completed_tasks (user_id, task_id, completed_at) VALUES (?, ?, ?) ON CONFLICT (user_id, task_id) DO NOTHING',(user_id,task_id,msk_now().isoformat()));return getattr(cursor,'rowcount',0)>0
	except Exception as e:
		logging.error(f"Task completion save error for {user_id}/{task_id}: {e}")
		try:conn.rollback()
		except Exception:pass
		raise
def app_btn(tasks=False,private=True):
	ti='Открыть задания'if tasks else'Открыть игры'
	if not private:pa='earn'if tasks else'arena';return IKB(text=ti,url=f"https://t.me/{BNAME}?start={pa}",style='primary')
	url=dp['miniapp_url']+('?view=tasks'if tasks else'');return IKB(text=ti,web_app=types.WebAppInfo(url=url),style='primary')
@dp.message(Command('app','webapp','arena','арена'))
@dp.message(_inl_fil(lambda m:m.text and m.text.strip().lower()in{'арена','arena','мини апп','webapp'}))
async def cmd_arena(message:types.Message):btn=app_btn(private=message.chat.type=='private');await message.answer('🎮 Игры · Краш, Арена, Кирка и Апгрейдер',reply_markup=IKM(inline_keyboard=[[btn]]))
def bui_em(user_id,private=True):bal=get_user(user_id)['mp_balance'];txt=f"💎 У тебя {for_num(bal)} MP. Выполняй задания сообщества и игроков в Mini App.";return txt,IKM(inline_keyboard=[[app_btn(tasks=True,private=private)]])
@dp.message(Command('earning','earn','заработать','заработок','заробити','заробіток','табыс'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['заработать','заработок','/earning','earning','/earn','earn','заробити','заробіток','табыс','/заробити','/табыс']))
@_loc
async def cmd_ear(message:types.Message):
	uid=message.from_user.id;txt,kb=bui_em(uid,message.chat.type=='private')
	if message.chat.type in['group','supergroup']:await message.reply(txt,reply_markup=kb,parse_mode=PM.HTML)
	else:await message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data=='earn_refresh'))
@_loc
async def pro_er(callback:types.CallbackQuery):
	uid=callback.from_user.id;txt,kb=bui_em(uid)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
	await callback.answer()
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('earn_check:')))
@_loc
async def pro_ec(callback:types.CallbackQuery):
	uid=callback.from_user.id;ti=callback.data.split(':',1)[1];ta=next((it for it in TAIN if it['id']==ti),None)
	if not ta:await callback.answer(_l('Задание не найдено'),show_alert=True);return
	if tas_com(uid,ti):await callback.answer(_l('Уже выполнено'),show_alert=True);return
	is2=await sub_check(uid,ta['chat'])
	if not is2:await callback.answer(_l('Вы ещё не подписались на канал'),show_alert=True);return
	try:
		get_user(uid)
		if not mar_tc(uid,ti):
			try:conn.rollback()
			except Exception:pass
			await callback.answer(_l('Уже выполнено'),show_alert=True);return
		cursor.execute('UPDATE users SET mp_balance = COALESCE(mp_balance, 0) + ? WHERE user_id = ?',(int(ta['reward']),uid));conn.commit()
	except Exception:
		try:conn.rollback()
		except Exception:pass
		await callback.answer(_l('Не удалось начислить награду. Попробуйте позже'),show_alert=True);return
	txt,kb=bui_em(uid)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
	await callback.answer(_lf('Задание выполнено! +{0} MP',(_fmt(for_num(ta['reward']),'',-1),)),show_alert=True)
@dp.message(Command('promote','продвижение','просування','ілгерілету'))
@dp.message(_inl_fil(lambda message:message.text and message.text.strip().lower()in['продвижение','/promote','promote','/продвижение','просування','/просування','ілгерілету','/ілгерілету']))
@_loc
async def cmd_pro(message:types.Message):
	if message.chat.type in['group','supergroup']:kb=IKM(inline_keyboard=[[IKB(text=_l('Перейти в продвижение'),url=f"https://t.me/{BNAME}?start=promote")]]);await message.reply(_l('<i>Эта команда работает только в личных сообщениях!</i>'),reply_markup=kb,parse_mode=PM.HTML);return
	uid=message.from_user.id;pro_us.pop(uid,None);await sen_pmm(message.chat.id,uid,get_udn(message.from_user.id,message.from_user.first_name))
@dp.callback_query(_inl_fil(lambda c:c.data=='promote_menu'))
@_loc
async def pro_pm(callback:types.CallbackQuery):uid=callback.from_user.id;pro_us.pop(uid,None);await sen_pmm(callback.message.chat.id,uid,get_udn(callback.from_user.id,callback.from_user.first_name),message_to_edit=callback.message);await callback.answer()
@dp.callback_query(_inl_fil(lambda c:c.data in['promote_type_channel','promote_type_chat']))
@_loc
async def pro_pt(callback:types.CallbackQuery):
	uid=callback.from_user.id;tt='channel'if callback.data=='promote_type_channel'else'chat';pro_us[uid]={'target_type':tt,'step':'price'};ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name));txt=_lf('<tg-emoji emoji-id="5373012449597335010">👤</tg-emoji> <i>{0}, напиши цену за 1 подписчика!\n----------------------\n<tg-emoji emoji-id="5447644880824181073">⚠️</tg-emoji> Минимальная цена - 1 MPOINT!</i>\n<blockquote>🔝 <b>Чем выше цена за подписчика — тем выше будет в списке твое задание!</b></blockquote>',(_fmt(ul,'',-1),));kb=IKM(inline_keyboard=[[IKB(text='1 MP',callback_data='promote_price_1',style='primary'),IKB(text='3 MP',callback_data='promote_price_3',style='primary'),IKB(text='5 MP',callback_data='promote_price_5',style='primary')],[IKB(text=_l('« Назад'),callback_data='promote_menu')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
	await callback.answer()
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('promote_price_')))
@_loc
async def pro_ppc(callback:types.CallbackQuery):
	uid=callback.from_user.id;sd=pro_us.get(uid,{})
	try:pr=int(callback.data.replace('promote_price_',''))
	except Exception:pr=1
	await han_pps(callback.message.chat.id,uid,get_udn(callback.from_user.id,callback.from_user.first_name),pr,message_to_edit=callback.message);await callback.answer()
@_loc
async def han_pps(chat_id:int,user_id:int,first_name:str,price:int,message_to_edit:types.Message=None):
	if price<1:price=1
	sd=pro_us.get(user_id,{});sd['price']=price;sd['step']='subs';pro_us[user_id]=sd;usr=get_user(user_id);mb=usr.get('mp_balance',0)if usr else 0;ms=int(mb//price)if price>0 else 0;ul=get_um(user_id,first_name)
	if ms<1:
		txt=_lf('{0}, <i>у вас недостаточно MPOINT на балансе!\nБаланс: <b>{1} MP</b>. Для цены {2} MP требуется минимум {3} MP.</i>',(_fmt(ul,'',-1),_fmt(for_num(mb),'',-1),_fmt(price,'',-1),_fmt(price,'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('« Назад'),callback_data='promote_type_channel'if sd.get('target_type')=='channel'else'promote_type_chat')]])
		if message_to_edit:
			try:await message_to_edit.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML);return
			except Exception:pass
		await bot.send_message(chat_id,txt,reply_markup=kb,parse_mode=PM.HTML);return
	txt=_lf('<tg-emoji emoji-id="5472355270787079946">🧮</tg-emoji> <i>{0}, введи количество подписчиков:\n---------------\n🔘 <b>Максимум:</b> {1} чел.</i>',(_fmt(ul,'',-1),_fmt(for_num(ms),'',-1)));ro=[]
	for co in[1,5,10]:
		if co<=ms:ro.append(IKB(text=_lf('{0} чел.',(_fmt(co,'',-1),)),callback_data=f"promote_subs_{co}",style='primary'))
	kr=[]
	if ro:kr.append(ro)
	kr.append([IKB(text=_lf('Макс • {0} чел.',(_fmt(for_num(ms),'',-1),)),callback_data=f"promote_subs_{ms}",style='primary')]);kr.append([IKB(text=_l('« Назад'),callback_data='promote_type_channel'if sd.get('target_type')=='channel'else'promote_type_chat')]);kb=IKM(inline_keyboard=kr)
	if message_to_edit:
		try:await message_to_edit.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML);return
		except Exception:pass
	await bot.send_message(chat_id,txt,reply_markup=kb,parse_mode=PM.HTML)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('promote_subs_')))
@_loc
async def pro_psc(callback:types.CallbackQuery):
	uid=callback.from_user.id
	try:cnt=int(callback.data.replace('promote_subs_',''))
	except Exception:cnt=1
	await han_pss(callback.message.chat.id,uid,get_udn(callback.from_user.id,callback.from_user.first_name),cnt,message_to_edit=callback.message);await callback.answer()
@_loc
async def han_pss(chat_id:int,user_id:int,first_name:str,count:int,message_to_edit:types.Message=None):
	sd=pro_us.get(user_id,{});pr=sd.get('price',1);usr=get_user(user_id);mb=usr.get('mp_balance',0)if usr else 0;ms2=int(mb//pr)if pr>0 else 0
	if count<1:count=1
	if count>ms2:count=ms2
	sd['subs']=count;sd['step']='wait_chat';pro_us[user_id]=sd;tt=sd.get('target_type','channel');ic=tt=='channel';bt=_l('Отправить канал')if ic else _l('Отправить чат')
	if message_to_edit:
		try:await message_to_edit.delete()
		except Exception:pass
	te=_lf('<tg-emoji emoji-id="5274099962655816924">❗️</tg-emoji> ВАЖНО <tg-emoji emoji-id="5274099962655816924">❗️</tg-emoji>\n<blockquote>Канал/чат не должен нарушать правила Telegram. В случае нарушения мы ограничим доступ к боту навсегда.</blockquote>\n<i>{0} должен быть публичным и без заявок на вступление. Добавьте бота администратором для проверки подписок. Задание появится в Mini App.</i>',(_fmt(_l('Канал')if ic else _l('Чат'),'',-1),));ms3=await bot.send_message(chat_id,te,parse_mode=PM.HTML);te2=_l('<i>⛓💥"Хотите отменить добавление? Если нет, выберите кнопку на клавиатуре.👇</i>');kc=IKM(inline_keyboard=[[IKB(text=_l('Отмена'),callback_data='promote_cancel',style='danger')]]);ms4=await bot.send_message(chat_id,te2,reply_markup=kc,parse_mode=PM.HTML)
	if ic:fi={k:False for k in CAR.model_fields.keys()};fi.update({'can_change_info':True,'can_post_messages':True,'can_edit_messages':True,'can_delete_messages':True,'can_invite_users':True,'can_pin_messages':True,'can_promote_members':True});cr=CAR(**fi)
	else:fi={k:False for k in CAR.model_fields.keys()};fi.update({'can_change_info':True,'can_delete_messages':True,'can_invite_users':True,'can_restrict_members':True,'can_pin_messages':True,'can_promote_members':True,'can_manage_video_chats':True});cr=CAR(**fi)
	rk=RKM(keyboard=[[KB(text=bt,request_chat=KRC(request_id=1001,chat_is_channel=ic,chat_has_username=True,request_title=True,request_username=True,user_administrator_rights=cr))]],resize_keyboard=True,one_time_keyboard=True)
	try:ms=await bot.send_message(chat_id,_l('👇 Нажмите кнопку внизу клавиатуры:'),reply_markup=rk)
	except Exception as e:logging.warning(f"Failed to send KeyboardButtonRequestChat with rights: {e}");fk=RKM(keyboard=[[KB(text=bt,request_chat=KRC(request_id=1001,chat_is_channel=ic,chat_has_username=True,request_title=True,request_username=True))]],resize_keyboard=True,one_time_keyboard=True);ms=await bot.send_message(chat_id,_l('👇 Нажмите кнопку внизу клавиатуры:'),reply_markup=fk)
	sd['msg_ids']=[ms3.message_id,ms4.message_id,ms.message_id];pro_us[user_id]=sd
@dp.callback_query(_inl_fil(lambda c:c.data=='promote_cancel'))
@_loc
async def pro_pc(callback:types.CallbackQuery):
	uid=callback.from_user.id;sd=pro_us.pop(uid,None)
	if sd and'msg_ids'in sd:await _del_mes(callback.message.chat.id,sd['msg_ids'],bot)
	rm=await callback.message.answer(_l('❌ <i>Добавление задания отменено.</i>'),reply_markup=RKR(),parse_mode=PM.HTML)
	try:await asyncio.sleep(1);await rm.delete()
	except Exception:pass
	await sen_pmm(callback.message.chat.id,uid,get_udn(callback.from_user.id,callback.from_user.first_name));await callback.answer()
@_loc
async def fin_ppc(message:types.Message,user_id:int,first_name:str,state_data:dict,real_chat_id:int,chat_title:str,chat_username:str):
	tt=state_data.get('target_type','channel');pr=state_data.get('price',1);su=state_data.get('subs',1);tc=pr*su;usr=get_user(user_id);mb=usr.get('mp_balance',0)if usr else 0
	if mb<tc:await message.answer(_lf('<i>Недостаточно MPOINT! Требуется {0} MP, у вас {1} MP.</i>',(_fmt(tc,'',-1),_fmt(mb,'',-1))),reply_markup=RKR(),parse_mode=PM.HTML);return
	ni=msk_now().isoformat();cu=(chat_username or'').strip().lstrip('@')
	if not re.fullmatch('[a-zA-Z0-9_]+',cu):await message.answer('Для продвижения нужен публичный канал или чат с адресом @username.');return
	try:
		dst=await bot.get_chat('@'+cu);ad=await bot.get_chat_member(dst.id,bot.id)
		if dst.id not in(real_chat_id,int(f"-100{abs(real_chat_id)}"))or ad.status not in('administrator','creator'):raise ValueError
		real_chat_id=dst.id
	except(TErr,ValueError,AttributeError):await message.answer('Добавь бота администратором, чтобы он мог проверять подписки. MP не списаны.');return
	try:
		with conn:
			cursor.execute('UPDATE users SET mp_balance = COALESCE(mp_balance, 0) - ? WHERE user_id = ? AND COALESCE(mp_balance, 0) >= ?',(tc,user_id,tc))
			if cursor.rowcount!=1:raise ValueError('Insufficient MP balance')
			cursor.execute('\n                INSERT INTO p2p_promotions (user_id, chat_id, chat_title, chat_username, chat_type, price_per_sub, total_subs, completed_subs, total_spent, is_active, created_at)\n                VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, 1, ?)\n            ',(user_id,real_chat_id,chat_title,cu,tt,pr,su,tc,ni))
	except Exception as e:logging.error(f"Failed to insert p2p_promotion: {e}");await message.answer(_l('<i>Произошла ошибка при сохранении задания. Попробуйте снова.</i>'),reply_markup=RKR(),parse_mode=PM.HTML);return
	tr=_l('канал')if tt=='channel'else _l('чат');tl=f"@{cu}"if cu else chat_title;st=_lf('<tg-emoji emoji-id="5427009714745517609">✅</tg-emoji><i>{0}, твой {1} {2} успешно добавлен!</i>',(_fmt(html.escape(get_udn(user_id,first_name)),'',-1),_fmt(tr,'',-1),_fmt(html.escape(tl),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('« В меню продвижения'),callback_data='promote_menu',style='primary')]]);await message.answer(st,reply_markup=RKR(),parse_mode=PM.HTML);await message.answer(_l('Управляйте заданиями в меню:'),reply_markup=kb,parse_mode=PM.HTML)
@dp.message(_inl_fil(lambda message:message.chat_shared is not None))
@_loc
async def pro_cs(message:types.Message):
	if message.chat.type!='private':return
	uid=message.from_user.id;sd=pro_us.pop(uid,None)
	if not sd or sd.get('step')!='wait_chat':await message.reply(_l('<i>Сессия добавления задания истекла. Введите /promote заново.</i>'),reply_markup=RKR(),parse_mode=PM.HTML);return
	if'msg_ids'in sd:await _del_mes(message.chat.id,sd['msg_ids'],bot)
	try:await message.delete()
	except Exception:pass
	cid2=message.chat_shared.chat_id;tt=sd.get('target_type','channel');st=getattr(message.chat_shared,'title',None);su=getattr(message.chat_shared,'username',None);rci=cid2
	if isinstance(rci,int)and rci>0:ca=[int(f"-100{rci}"),rci]
	else:ca=[rci]
	ct=st or(_l('Канал')if tt=='channel'else _l('Чат'));cu=(su or'').strip().lstrip('@')
	if not cu or not st:
		for cid in ca:
			try:
				co=await bot.get_chat(cid)
				if co:
					rci=co.id
					if not st and co.title:ct=co.title
					if not cu and co.username:cu=co.username.strip().lstrip('@')
					break
			except Exception as e:logging.warning(f"bot.get_chat({cid}) failed: {e}")
	fn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок');await fin_ppc(message,uid,fn,sd,rci,ct,cu)
@dp.callback_query(_inl_fil(lambda c:c.data=='promote_active'))
@_loc
async def pro_pa(callback:types.CallbackQuery):
	uid=callback.from_user.id;ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:cursor.execute('\n            SELECT id, chat_title, chat_type, price_per_sub, total_subs, completed_subs, is_active\n            FROM p2p_promotions\n            WHERE user_id = ? AND completed_subs < total_subs\n            ORDER BY id DESC\n        ',(uid,));ro=cursor.fetchall()
	except Exception as e:logging.error(f"Error fetching active promotions: {e}");ro=[]
	txt=_lf('🌀 <i>{0}, здесь можно включить и выключить задачи!</i>\n----------------------\n🟢 - вкл. / ⭕️ - выкл. / ❌ - удалить.\n\n<blockquote>ℹ️ Стикер показывают статус задания | название вашего канала/чата/поста | заданная цель / сделанная задача. Если вы удалите задание остаток MP будует возвращен на баланс.</blockquote>',(_fmt(ul,'',-1),));kr=[]
	if ro:
		for r in ro:pi,pt,pt2,pp,pt3,pd,pa=r;ic='🟢'if pa else'⭕️';st=pt[:16]+('...'if len(pt)>16 else'');bl=f"{ic} {st} | {pd}/{pt3}";kr.append([IKB(text=bl,callback_data=f"promote_toggle_{pi}",style='primary'),IKB(text='❌',callback_data=f"promote_del_{pi}",style='danger')])
	else:txt+=_l('\n\n<blockquote><i>У вас пока нет активных заданий.</i></blockquote>')
	kr.append([IKB(text=_l('« Назад'),callback_data='promote_menu')]);kb=IKM(inline_keyboard=kr)
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
	await callback.answer()
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('promote_toggle_')))
@_loc
async def pr_pr_to(callback:types.CallbackQuery):
	uid=callback.from_user.id
	try:pi=int(callback.data.replace('promote_toggle_',''));cursor.execute('UPDATE p2p_promotions SET is_active = NOT is_active WHERE id = ? AND user_id = ? AND completed_subs < total_subs',(pi,uid));conn.commit()
	except Exception as e:logging.error(f"Error toggling promotion: {e}")
	await pro_pa(callback)
@dp.callback_query(_inl_fil(lambda c:c.data and c.data.startswith('promote_del_')))
@_loc
async def pro_pd(callback:types.CallbackQuery):
	uid=callback.from_user.id
	try:
		pi=int(callback.data.replace('promote_del_',''));cursor.execute('SELECT price_per_sub, total_subs, completed_subs FROM p2p_promotions WHERE id = ? AND user_id = ?',(pi,uid));row=cursor.fetchone()
		if row:
			pp,pt,pd=row;re=max(0,pt-pd);rm=re*pp;cursor.execute('DELETE FROM p2p_promotions WHERE id = ? AND user_id = ?',(pi,uid))
			if rm>0:cursor.execute('UPDATE users SET mp_balance = COALESCE(mp_balance, 0) + ? WHERE user_id = ?',(rm,uid))
			conn.commit();await callback.answer(_lf('Задание удалено! Возвращено {0} MP.',(_fmt(rm,'',-1),)),show_alert=True)
		else:await callback.answer(_l('Задание не найдено.'),show_alert=True)
	except Exception as e:logging.error(f"Error deleting promotion: {e}");await callback.answer(_l('Ошибка при удалении задания.'),show_alert=True)
	await pro_pa(callback)
@dp.callback_query(_inl_fil(lambda c:c.data=='promote_completed'))
@_loc
async def pr_pr_co(callback:types.CallbackQuery):
	uid=callback.from_user.id;ul=get_um(uid,get_udn(callback.from_user.id,callback.from_user.first_name))
	try:cursor.execute('\n            SELECT COUNT(*), COALESCE(SUM(completed_subs), 0)\n            FROM p2p_promotions\n            WHERE user_id = ?\n        ',(uid,));st=cursor.fetchone();ct,cs=st if st else(0,0)
	except Exception:ct,cs=0,0
	vi=cs*3;su=cs;jo=cs;txt=_lf('<tg-emoji emoji-id="5312019687746349814">✅</tg-emoji><i> {0}, твои завершенные задачи:</i>\n----------------------\n👀 Показов: <b>{1}</b>\n👥 Подписчиков: <b>{2}</b>\n👫 Вступлений: <b>{3}</b>\n----------------------\n<blockquote>ℹ️ Данная статистика показывает все задания, за все время.</blockquote>',(_fmt(ul,'',-1),_fmt(for_num(vi),'',-1),_fmt(for_num(su),'',-1),_fmt(for_num(jo),'',-1)));kb=IKM(inline_keyboard=[[IKB(text=_l('« Назад'),callback_data='promote_menu')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
	await callback.answer()
@dp.callback_query(_inl_fil(lambda c:c.data=='promote_rules'))
@_loc
async def pro_pr(callback:types.CallbackQuery):
	txt=_l('<tg-emoji emoji-id="5447644880824181073">⚠️</tg-emoji> <b>Правила добавления заданий:</b>\n----------------------\n1. Канал или чат должен быть публичным и без обязательных заявок на вступление.\n2. Запрещено рекламировать контент, нарушающий правила Telegram (мошенничество, спам, запрещенный контент).\n3. При удалении активного задания остаток неиспользованных MPOINT моментально возвращается на ваш баланс.\n4. Вы можете приостановить выполнение задания в любой момент в разделе «Активные».');kb=IKM(inline_keyboard=[[IKB(text=_l('« Назад'),callback_data='promote_menu')]])
	try:await callback.message.edit_text(txt,reply_markup=kb,parse_mode=PM.HTML)
	except Exception:await callback.message.answer(txt,reply_markup=kb,parse_mode=PM.HTML)
	await callback.answer()
@dp.message(_inl_fil(lambda message:message.text and message.from_user.id in pro_us))
@_loc
async def pro_pti(message:types.Message):
	if message.chat.type!='private':return
	uid=message.from_user.id;sd=pro_us.get(uid)
	if not sd:return
	if message.text.startswith('/'):pro_us.pop(uid,None);return
	st=sd.get('step')
	if st=='wait_chat':
		rt=message.text.strip();un=rt.replace('https://t.me/','').replace('http://t.me/','').replace('t.me/','').replace('@','').strip().split('/')[0].split('?')[0]
		if not un:await message.reply(_l('<i>Пожалуйста, укажите корректный юзернейм или ссылку (например: @channel или https://t.me/channel).</i>'),parse_mode=PM.HTML);return
		try:
			co=await bot.get_chat(f"@{un}")
			if not co:await message.reply(_lf('<i>Не удалось найти публичный канал/чат @{0}. Убедитесь, что он существует.</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
			rci=co.id;ct=co.title or un;cu=co.username or un
		except Exception as e:logging.warning(f"Failed to get_chat for @{un}: {e}");await message.reply(_lf('<i>Не удалось найти публичный канал/чат @{0}. Проверьте правильность написания и убедитесь, что канал публичный.</i>',(_fmt(un,'',-1),)),parse_mode=PM.HTML);return
		if'msg_ids'in sd:await _del_mes(message.chat.id,sd['msg_ids'],bot)
		pro_us.pop(uid,None);fn=get_udn(message.from_user.id,message.from_user.first_name)or _l('Игрок');await fin_ppc(message,uid,fn,sd,rci,ct,cu);return
	rv=par_amo(message.text.strip())
	if st=='price':
		if rv is None or rv<1:await message.reply(_l('<i>Минимальная цена — 1 MPOINT! Введите корректное число.</i>'),parse_mode=PM.HTML);return
		await han_pps(message.chat.id,uid,get_udn(message.from_user.id,message.from_user.first_name),int(rv));return
	if st=='subs':
		if rv is None or rv<1:await message.reply(_l('<i>Количество подписчиков должно быть от 1! Введите корректное число.</i>'),parse_mode=PM.HTML);return
		await han_pss(message.chat.id,uid,get_udn(message.from_user.id,message.from_user.first_name),int(rv));return
_RCP=re.compile('^([+-])(?:адм|adm)(?:\\s+(.+))?$',re.IGNORECASE)
_RCE={'check':'5312019687746349814','star':'5418238674267556907','warning':'5447644880824181073'}
def _rol_emo(name,fallback):return f'<tg-emoji emoji-id="{_RCE[name]}">{fallback}</tg-emoji>'
def _reg_hf(observer,handler,*filters):observer.register(handler,*(_inl_fil(pr)for pr in filters));observer.handlers.insert(0,observer.handlers.pop())
@_loc
def _res_rt(message,raw_target=None):
	if raw_target:
		v=raw_target.strip()
		if v.isdigit():return int(v),_l('Пользователь'),None
		if v.startswith('@'):
			fo=get_ubu(v[1:])
			if fo:return int(fo['user_id']),fo.get('first_name')or v,fo.get('username')
		return None,_l('Пользователь'),None
	re=getattr(message,'reply_to_message',None);ru=getattr(re,'from_user',None)
	if ru:return int(ru.id),get_udn(ru.id,ru.first_name)or _l('Пользователь'),ru.username
	return None,_l('Пользователь'),None
def _rol_ul(user_id,name,username=None):
	sn=html.escape(get_udn(user_id,name))
	if username:return f'<a href="tg://user?id={user_id}">{sn} (@{html.escape(username)})</a>'
	return f'<a href="tg://user?id={user_id}">{sn}</a>'
def _sav_ar(user_id,enabled,changed_by):
	if int(user_id)==OID and not enabled:return False
	cursor.execute('\n        INSERT INTO bot_admin_role_overrides (user_id, enabled, updated_by, updated_at)\n        VALUES (?, ?, ?, ?)\n        ON CONFLICT(user_id) DO UPDATE SET\n            enabled = excluded.enabled,\n            updated_by = excluded.updated_by,\n            updated_at = excluded.updated_at\n        ',(user_id,1 if enabled else 0,changed_by,datetime.now().isoformat()));conn.commit();ARO[user_id]=bool(enabled)
	if enabled and user_id not in ADMINS:ADMINS.append(user_id)
	elif not enabled and user_id in ADMINS:ADMINS.remove(user_id)
	return True
@_loc
async def _han_ar(message:types.Message):
	ma=_RCP.match((message.text or'').strip())
	if not ma:return
	ai=int(message.from_user.id)
	if not is_owner(ai):await message.reply(_lf('{0} <b>МИНЫ · УПРАВЛЕНИЕ ДОСТУПОМ</b>\n━━━━━━━━━━━━━━━━━━\n<b>Изменять роли может только владелец бота.</b>',(_fmt(_rol_emo('warning','⚠️'),'',-1),)),parse_mode=PM.HTML);return
	act=ma.group(1);ti,tn,tu=_res_rt(message,ma.group(2))
	if ti is None or ti<=0:await message.reply(_lf('{0} <b>МИНЫ · УПРАВЛЕНИЕ ДОСТУПОМ</b>\n━━━━━━━━━━━━━━━━━━\n<b>Укажите пользователя</b>\n\n<blockquote>Ответьте на сообщение пользователя или укажите его ID / username.</blockquote>\nПримеры: <code>+ADM @username</code> · <code>-adm 123456789</code>',(_fmt(_rol_emo('warning','⚠️'),'',-1),)),parse_mode=PM.HTML);return
	if is_owner(ti):await message.reply(_lf('{0} <b>Владельца нельзя понизить до администратора.</b>\nID: <code>{1}</code>',(_fmt(_rol_emo('warning','⚠️'),'',-1),_fmt(ti,'',-1))),parse_mode=PM.HTML);return
	en=act=='+';wa=is_admin(ti)
	if en and wa:res=_l('Пользователь уже является администратором.')
	elif not en and not wa:res=_l('У пользователя уже нет роли администратора.')
	else:
		try:
			if not _sav_ar(ti,en,ai):await message.reply(_lf('{0} <b>Владельца нельзя понизить до администратора.</b>\nID: <code>{1}</code>',(_fmt(_rol_emo('warning','⚠️'),'',-1),_fmt(ti,'',-1))),parse_mode=PM.HTML);return
			if en:get_ac(ti)
			_adm_log(message.from_user,'grant_admin'if en else'revoke_admin',target_id=ti,target_name=tn);res=_l('Администратор назначен.')if en else _l('Права администратора сняты.')
		except Exception:await message.reply(_lf('{0} <b>Не удалось сохранить изменение.</b>\nПроверьте доступность базы данных и повторите попытку.',(_fmt(_rol_emo('warning','⚠️'),'',-1),)),parse_mode=PM.HTML);return
	rl=_l('АДМИНИСТРАТОР')if en else _l('БЫВШИЙ АДМИНИСТРАТОР');await message.reply(_lf('🐍 <b>МИНЫ · УПРАВЛЕНИЕ ДОСТУПОМ</b>\n━━━━━━━━━━━━━━━━━━\n{0} <b>{1}</b>\n👤 ID: <code>{2}</code>\n🔗 {3}\n\n<blockquote>{4}. Изменение сохранено в SQLite и действует сразу.</blockquote>',(_fmt(_rol_emo('check','✅'),'',-1),_fmt(html.escape(res),'',-1),_fmt(ti,'',-1),_fmt(_rol_ul(ti,tn,tu),'',-1),_fmt(rl,'',-1))),parse_mode=PM.HTML)
def _rol_cf(message):return bool(message.from_user and message.text and _RCP.match(message.text.strip()))
def _mes_cn(message):
	txt=(getattr(message,'text',None)or'').strip()
	if not txt.startswith('/'):return''
	return txt.split(maxsplit=1)[0][1:].split('@',1)[0].lower()
def _pan_cf(message):txt=(getattr(message,'text',None)or'').strip().lower();return txt=='панель'or _mes_cn(message)in{'panel','панель'}
@_loc
def _pan_key():return IKM(inline_keyboard=[[IKB(text=_l('👥 Игроки'),callback_data='creator_panel:players',style='primary'),IKB(text=_l('🎮 Игры'),callback_data='creator_panel:games',style='primary')],[IKB(text=_l('💰 Экономика'),callback_data='creator_panel:economy',style='success'),IKB(text=_l('📊 Статистика'),callback_data='creator_panel:stats',style='primary')],[IKB(text=_l('📜 Журнал'),callback_data='creator_panel:journal',style='primary'),IKB(text=_l('⚙️ Система'),callback_data='creator_panel:system',style='primary')]])
@_loc
def _pan_ht(user_id):
	ud=get_user(user_id)or{};gp=int(ud.get('games')or 0);le=gp//100+1;to=msk_day();tt=int(ud.get('mp_daily_transferred')or 0)
	if ud.get('mp_daily_date')!=to:tt=0
	rl=get_uml(ud,user_id);tl='∞'if rl is None else for_num(tt+int(rl));ro=_l('👑 Владелец')if is_owner(user_id)else _l('🛡 Администратор');return _lf('🧿 <b>МИНЫ · ПАНЕЛЬ УПРАВЛЕНИЯ</b>\n━━━━━━━━━━━━━━━━━━\n{0} <b>Система:</b> РАБОТАЕТ\n👤 <b>Роль:</b> {1}\n🆔 <b>Ваш ID:</b> <code>{2}</code>\n━━━━━━━━━━━━━━━━━━\n💰 <b>Баланс:</b> {3} mCoin\n💎 <b>Очки:</b> {4} MPOINT\n{5} <b>Уровень:</b> {6} · Игр: {7}\n🔄 <b>Переводы сегодня:</b> {8} / {9} MPOINT\n━━━━━━━━━━━━━━━━━━\n<i>Выберите раздел управления:</i>',(_fmt(_rol_emo('check','✅'),'',-1),_fmt(ro,'',-1),_fmt(user_id,'',-1),_fmt(for_num(ud.get('balance')or 0),'',-1),_fmt(for_num(ud.get('mp_balance')or 0),'',-1),_fmt(_rol_emo('star','⭐'),'',-1),_fmt(le,'',-1),_fmt(for_num(gp),'',-1),_fmt(for_num(tt),'',-1),_fmt(tl,'',-1)))
@_loc
async def _sho_ap(message,user_id,edit=False):
	if not is_admin(user_id):
		txt=_lf('{0} <b>Панель доступна только администраторам.</b>\nЕсли вам выдали права, отправьте команду ещё раз.',(_fmt(_rol_emo('warning','⚠️'),'',-1),))
		if edit:await message.edit_text(txt,parse_mode=PM.HTML)
		else:await message.answer(txt,parse_mode=PM.HTML)
		return
	txt=_pan_ht(user_id);ma=_pan_key()
	if edit:await message.edit_text(txt,parse_mode=PM.HTML,reply_markup=ma)
	else:await message.answer(txt,parse_mode=PM.HTML,reply_markup=ma)
async def _han_pc(message:types.Message):await _sho_ap(message,int(message.from_user.id))
@_loc
def _pan_st(section):
	cursor.execute('SELECT COUNT(*) FROM users');uc=int(cursor.fetchone()[0]or 0)
	if section=='players':ac=sum(1 for uid in ADMINS if is_admin(uid));return _lf('👥 <b>ИГРОКИ</b>\n━━━━━━━━━━━━━━━━━━\nВсего аккаунтов: <b>{0}</b>\nАдминистраторов: <b>{1}</b>\nВладельцев: <b>{2}</b>',(_fmt(for_num(uc),'',-1),_fmt(ac,'',-1),_fmt(len(OWID),'',-1)))
	if section=='games':cursor.execute('SELECT COALESCE(SUM(games), 0) FROM users');gt=int(cursor.fetchone()[0]or 0);cursor.execute('SELECT COUNT(*) FROM games_history');hc=int(cursor.fetchone()[0]or 0);return _lf('🎮 <b>ИГРЫ</b>\n━━━━━━━━━━━━━━━━━━\nСыграно всего: <b>{0}</b>\nЗаписей в журнале: <b>{1}</b>\nДоступны: мины, башня, рулетка, слоты и другие игры бота.',(_fmt(for_num(gt),'',-1),_fmt(for_num(hc),'',-1)))
	if section=='economy':cursor.execute('SELECT COALESCE(SUM(balance), 0), COALESCE(SUM(mp_balance), 0) FROM users');row=cursor.fetchone();return _lf('💰 <b>ЭКОНОМИКА</b>\n━━━━━━━━━━━━━━━━━━\nmCoin на аккаунтах: <b>{0}</b>\nMPOINT на аккаунтах: <b>{1}</b>',(_fmt(for_num(row[0]or 0),'',-1),_fmt(for_num(row[1]or 0),'',-1)))
	if section=='stats':cursor.execute('SELECT COUNT(*), SUM(CASE WHEN COALESCE(win_amount, 0) > 0 THEN 1 ELSE 0 END), COALESCE(SUM(win_amount), 0) FROM games_history');row=cursor.fetchone();return _lf('📊 <b>СТАТИСТИКА</b>\n━━━━━━━━━━━━━━━━━━\nАккаунтов: <b>{0}</b>\nРаундов в журнале: <b>{1}</b>\nРаундов с выигрышем: <b>{2}</b>\nНачислено выигрышей: <b>{3} mCoin</b>',(_fmt(for_num(uc),'',-1),_fmt(for_num(row[0]or 0),'',-1),_fmt(for_num(row[1]or 0),'',-1),_fmt(for_num(row[2]or 0),'',-1)))
	if section=='journal':
		cursor.execute('SELECT user_id, game_type, bet, win_amount FROM games_history ORDER BY id DESC LIMIT 6');ro=cursor.fetchall()
		if ro:en='\n'.join(_lf('• <code>{0}</code> · {1} · ставка {2} · выигрыш {3}',(_fmt(int(row[0]),'',-1),_fmt(html.escape(str(row[1]or _l('игра'))),'',-1),_fmt(for_num(row[2]or 0),'',-1),_fmt(for_num(row[3]or 0),'',-1)))for row in ro)
		else:en=_l('Журнал пока пуст.')
		return _lf('📜 <b>ПОСЛЕДНИЕ ИГРЫ</b>\n━━━━━━━━━━━━━━━━━━\n{0}',(_fmt(en,'',-1),))
	if section=='system':sm=os.path.getsize(DBP)/(1024*1024)if os.path.isfile(DBP)else 0;cursor.execute('PRAGMA quick_check');in2=str(cursor.fetchone()[0]);cursor.execute('SELECT COUNT(*) FROM demo_modes WHERE enabled = 1');dc=int(cursor.fetchone()[0]or 0);return _lf('⚙️ <b>СИСТЕМА</b>\n━━━━━━━━━━━━━━━━━━\nБот: <b>online</b>\nБаза SQLite: <b>{0}</b>\nРазмер базы: <b>{1} MB</b>\nАктивных creator/demo-режимов: <b>{2}</b>',(_fmt('OK'if in2=='ok'else html.escape(in2),'',-1),_fmt(sm,f".2f",-1),_fmt(dc,'',-1)))
	raise ValueError('Unknown panel section')
@_loc
def _pan_bk():return IKM(inline_keyboard=[[IKB(text=_l('← В панель'),callback_data='creator_panel:home',style='primary')]])
@_loc
async def _ha_pa_ca(callback:types.CallbackQuery):
	uid=int(callback.from_user.id)
	if not is_admin(uid):await callback.answer(_l('Раздел доступен только администраторам.'),show_alert=True);return
	se=str(callback.data).split(':',1)[1]
	if se=='home':await _sho_ap(callback.message,uid,edit=True)
	else:
		try:txt=_pan_st(se);await callback.message.edit_text(txt,parse_mode=PM.HTML,reply_markup=_pan_bk())
		except Exception:await callback.answer(_l('Не удалось загрузить раздел панели.'),show_alert=True);return
	await callback.answer()
@_loc
def _cre_mt(enabled):
	st=_l('ВКЛЮЧЁН')if enabled else _l('ВЫКЛЮЧЕН');si=_rol_emo('check','✅')if enabled else _rol_emo('warning','⚠️');li=[_l('🧪 <b>МИНЫ · РЕЖИМ СОЗДАТЕЛЯ</b>'),'━━━━━━━━━━━━━━━━━━',_lf('{0} <b>Статус: {1}</b>',(_fmt(si,'',-1),_fmt(st,'',-1))),'']
	if enabled:li.extend([_l('Все поддерживаемые игры для вашего аккаунта используют выигрышную тестовую ветку.'),_l('<blockquote>Это изолированный demo-режим: реальные балансы, история, статистика и рейтинги не меняются. На обычные игры других пользователей режим не влияет.</blockquote>'),_l('Отключить: <code>/creator_off</code>')])
	else:li.extend([_l('Новые игры снова используют обычные случайные исходы.'),_l('<blockquote>Если при включённом режиме остался активный тестовый раунд, он завершится в demo-контексте и не изменит экономику.</blockquote>'),_l('Включить: <code>/creator_on</code>')])
	return'\n'.join(li)
@_loc
async def _set_cm(message:types.Message,enabled):
	uid=int(message.from_user.id)
	if not is_owner(uid):await message.reply(_lf('{0} <b>Режим создателя доступен только владельцам.</b>',(_fmt(_rol_emo('warning','⚠️'),'',-1),)),parse_mode=PM.HTML);return
	if not _set_dm(uid,enabled):await message.reply(_lf('{0} <b>Не удалось сохранить режим.</b>\nПроверьте доступность базы данных и повторите попытку.',(_fmt(_rol_emo('warning','⚠️'),'',-1),)),parse_mode=PM.HTML);return
	_adm_log(message.from_user,'creator_mode',target_id=uid,target_name=message.from_user.first_name,details={'enabled':bool(enabled)});await message.reply(_cre_mt(enabled),parse_mode=PM.HTML)
async def _han_co(message:types.Message):await _set_cm(message,True)
async def _ha_cr_of(message:types.Message):await _set_cm(message,False)
_reg_hf(dp.callback_query,_ha_pa_ca,lambda callback:bool(callback.data and callback.data.startswith('creator_panel:')))
_reg_hf(dp.message,_han_st,_set_pf)
_reg_hf(dp.message,_han_ar,_rol_cf)
_reg_hf(dp.message,_han_pc,_pan_cf)
_reg_hf(dp.message,_ha_cr_of,lambda message:_mes_cn(message)=='creator_off')
_reg_hf(dp.message,_han_co,lambda message:_mes_cn(message)=='creator_on')
async def on_sta(bot:Bot)->None:
	try:await ini_dp()
	except Exception as e:logging.warning(f"Database init warning: {e}")
	try:await get_redis()
	except Exception as e:logging.warning(f"Redis init warning: {e}")
	ini_cac();_res_uo();_sta_al();asyncio.create_task(che_egt());asyncio.create_task(che_tdt());asyncio.create_task(acc_st());asyncio.create_task(res_dmlt());asyncio.create_task(p2p_rut())
async def on_shu(bot:Bot)->None:await _sto_al()
AZC=['#2563eb','#10b981','#f59e0b','#8b5cf6','#ec4899','#06b6d4','#f97316','#84cc16','#e11d48','#6366f1']
class ArenaEngine:
	def __init__(self):
		self.changed=asyncio.Event();self.active_users=OrderedDict();self.hidden={row[0]for row in conn.execute('SELECT user_id FROM anonymous_players')};self.privacy_version=0;self.sockets=set();self.sessions=OrderedDict();row=conn.execute('SELECT state FROM arena_current WHERE id = 1').fetchone()
		if row:self.current_round=json.loads(row[0]);self.round_counter=self.current_round['id']
		else:
			self.round_counter=conn.execute('SELECT COALESCE(MAX(round_id), 0) FROM arena_history').fetchone()[0];self.create_new_round()
			with conn:self.save_round()
	def save_round(self):conn.execute('INSERT OR REPLACE INTO arena_current (id, state) VALUES (1, ?)',(json.dumps(self.current_round,ensure_ascii=False),))
	def join(self,round_id,user,amount):
		self.advance();r=self.current_round
		if round_id!=r['id']or r['status']not in('waiting','launching'):raise ValueError('Раунд уже запущен, дождитесь следующего!')
		if type(amount)is not int or amount<1000:raise ValueError('Минимальная ставка 1 000 m¢')
		if amount+r['totalBank']>9007199254740991:raise ValueError('Слишком большая ставка')
		pr=self.current_round
		try:
			with conn:
				up=conn.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?',(amount,user.id,amount)).rowcount
				if not up:raise ValueError('Недостаточно mCoin')
				self.current_round=deepcopy(pr);ac,re=self.add_bet(user.id,user.first_name,user.username,amount,app_ava(user))
				if not ac:raise ValueError(re)
				self.save_round()
		except Exception:self.current_round=pr;raise
	def advance(self):
		pr=self.current_round.copy()
		try:
			with conn:
				self.tick()
				if pr['status']!=self.current_round['status']:self.save_round()
		except Exception:self.current_round=pr;self.round_counter=pr['id'];raise
	def touch_user(self,user_id):
		if user_id:self.active_users[user_id]=time.monotonic();self.active_users.move_to_end(user_id)
	def get_online_count(self):
		end=time.monotonic()-60
		while self.active_users and next(iter(self.active_users.values()))<=end:self.active_users.popitem(last=False)
		return max(1,len(self.active_users))
	def create_new_round(self):now=datetime.now(MSK_TZ);self.round_counter+=1;ss=secrets.token_hex(32);rh=hashlib.sha256(f"{self.round_counter}:{ss}".encode('utf-8')).hexdigest();self.current_round={'id':self.round_counter,'server_seed':ss,'round_hash':rh,'status':'waiting','createdAt':now.isoformat(),'createdAtStr':now.strftime('%d-%m-%Y %H:%M:%S'),'statusStartedAt':time.time(),'countdownDuration':15.,'liveDuration':8.,'finishedDuration':6.,'totalBank':0,'players':[],'zones':[],'winner':None,'ballTrajectory':None}
	def compute_zones(self,players,total_bank):
		if not players:return[]
		n=len(players)
		if n==1:p=players[0];return[{'playerId':p['id'],'name':p['name'],'color':p['color'],'avatar':p['avatar'],'x':.0,'y':.0,'width':1e2,'height':1e2,'share':1e2,'labelX':5e1,'labelY':5e1,'clipPath':'none'}]
		tb=sum(p['bet']for p in players)
		if tb<=0:tb=1
		sp=sorted(players,key=lambda x:x['bet'],reverse=True);zo=[]
		def partition(p_list,x,y,w,h):
			if len(p_list)==1:p=p_list[0];sh=round(p['bet']/tb*1e2,2);zx=round(x,2);zy=round(y,2);zw=round(w,2);zh=round(h,2);zo.append({'playerId':p['id'],'name':p['name'],'color':p['color'],'avatar':p['avatar'],'x':zx,'y':zy,'width':zw,'height':zh,'share':sh,'labelX':round(zx+zw/2,2),'labelY':round(zy+zh/2,2),'clipPath':'none'});return
			tw=sum(p['bet']for p in p_list)
			if tw<=0:tw=len(p_list);we=[1]*len(p_list)
			else:we=[p['bet']for p in p_list]
			hw=tw/2.;cum=0;si=0;bd=float('inf')
			for(i,wt)in enumerate(we[:-1]):
				cum+=wt;di=abs(cum-hw)
				if di<bd:bd=di;si=i
			g1=p_list[:si+1];g2=p_list[si+1:];w1=sum(p['bet']for p in g1)if tw>len(p_list)else len(g1);ra=w1/tw
			if w>=h:wl=w*ra;wr=w-wl;partition(g1,x,y,wl,h);partition(g2,x+wl,y,wr,h)
			else:ht=h*ra;hb=h-ht;partition(g1,x,y,w,ht);partition(g2,x,y+ht,w,hb)
		partition(sp,.0,.0,1e2,1e2);return zo
	def generate_ball_trajectory(self,winner_zone,duration_sec=7.,min_bounces=7,max_bounces=12):
		xm,xm2=3.,97.;ym,ym2=3.,97.;W=xm2-xm;H=ym2-ym;x0,y0=5e1,5e1;px=max(.5,winner_zone['width']*.2);py=max(.5,winner_zone['height']*.2);tx=winner_zone['x']+px+random.uniform(0,max(.1,winner_zone['width']-2*px));ty=winner_zone['y']+py+random.uniform(0,max(.1,winner_zone['height']-2*py));tx=max(xm+1.,min(xm2-1.,tx));ty=max(ym+1.,min(ym2-1.,ty));ca=[]
		for kx in range(-12,13):
			for ky in range(-12,13):
				if kx==0 and ky==0:continue
				tb=abs(kx)+abs(ky)
				if min_bounces<=tb<=max_bounces:ca.append((kx,ky))
		if not ca:ca=[(4,4),(-4,4),(4,-4),(-4,-4),(3,4),(4,3)]
		random.shuffle(ca);kx,ky=ca[0];rt=tx-xm
		if kx>=0:vrx=kx*W+(rt if kx%2==0 else W-rt)
		else:ak=abs(kx);vrx=-ak*W+(W-rt if ak%2==1 else rt)
		Xv=xm+vrx;rt2=ty-ym
		if ky>=0:vry=ky*H+(rt2 if ky%2==0 else H-rt2)
		else:ak=abs(ky);vry=-ak*H+(H-rt2 if ak%2==1 else rt2)
		Yv=ym+vry;dt=Xv-x0;dt2=Yv-y0;ia=math.degrees(math.atan2(dt2,dt))%360;in2=[];si=math.floor((x0-xm)/W);ei=math.floor((Xv-xm)/W);mg=min(si,ei);mg2=max(si,ei)
		for gx in range(mg,mg2+1):
			if dt>0 and gx>si:
				gxv=xm+gx*W;t_d=(gxv-x0)/dt
				if 0<t_d<1:in2.append((t_d,'x'))
			elif dt<0 and gx<si+1:
				gxv=xm+gx*W;t_d=(gxv-x0)/dt
				if 0<t_d<1:in2.append((t_d,'x'))
		si2=math.floor((y0-ym)/H);ei2=math.floor((Yv-ym)/H);mg3=min(si2,ei2);mg4=max(si2,ei2)
		for gy in range(mg3,mg4+1):
			if dt2>0 and gy>si2:
				gyv=ym+gy*H;t_d=(gyv-y0)/dt2
				if 0<t_d<1:in2.append((t_d,'y'))
			elif dt2<0 and gy<si2+1:
				gyv=ym+gy*H;t_d=(gyv-y0)/dt2
				if 0<t_d<1:in2.append((t_d,'y'))
		in2.sort(key=lambda item:item[0])
		def fold_back(xv,yv):rx=(xv-xm)/W;n_x=math.floor(rx);fx=rx-n_x;rx2=xm+fx*W if n_x%2==0 else xm+(1.-fx)*W;ry=(yv-ym)/H;n_y=math.floor(ry);fy=ry-n_y;ry2=ym+fy*H if n_y%2==0 else ym+(1.-fy)*H;return rx2,ry2
		PP=7.2
		def s_to_t(s_val):sc=max(.0,min(1.,s_val));return 1.-(1.-sc)**(1./PP)
		bp2=[{'s':.0,'x':x0,'y':y0,'bounced':False}]
		for(td,_)in in2:xv=x0+td*dt;yv=y0+td*dt2;rx,ry=fold_back(xv,yv);bp2.append({'s':td,'x':rx,'y':ry,'bounced':True})
		bp2.append({'s':1.,'x':tx,'y':ty,'bounced':False});ke=[]
		for i in range(len(bp2)):
			bp=bp2[i];tv=s_to_t(bp['s'])
			if i<len(bp2)-1:nb=bp2[i+1];ds2=nb['x']-bp['x'];ds3=nb['y']-bp['y'];sa=math.degrees(math.atan2(ds3,ds2))%360
			else:sa=ke[-1]['angle']if ke else ia
			if i>0:
				pb=bp2[i-1];ds=bp['s']-pb['s']
				if ds>.1:
					ns=max(2,int(ds/.06))
					for sub in range(1,ns):ss=pb['s']+ds*sub/ns;st=s_to_t(ss);sf=sub/ns;sx=pb['x']+(bp['x']-pb['x'])*sf;sy=pb['y']+(bp['y']-pb['y'])*sf;ke.append({'t':round(st,3),'x':round(sx,2),'y':round(sy,2),'angle':round(sa,1),'bounced':False})
			ke.append({'t':round(tv,3),'x':round(bp['x'],2),'y':round(bp['y'],2),'angle':round(sa,1),'bounced':bp['bounced']})
		ke[0]['t']=.0;ke[0]['angle']=round(ia,1);ke[-1]['t']=1.;ke[-1]['x']=round(tx,2);ke[-1]['y']=round(ty,2);return{'initAngle':round(ia,2),'target':{'x':round(tx,2),'y':round(ty,2)},'keyframes':ke,'durationMs':int(duration_sec*1000)}
	def add_bet(self,user_id,user_name,user_username,bet_amount,user_avatar=None,user_color=None):
		if not self.current_round:self.create_new_round()
		r=self.current_round
		if r['status']not in['waiting','launching']:return False,'Раунд уже запущен, дождитесь следующего!'
		if bet_amount<=0:return False,'Сумма ставки должна быть больше 0!'
		self.touch_user(user_id);ex=next((p for p in r['players']if p['id']==user_id),None)
		if ex:
			ex['bet']+=bet_amount
			if user_avatar:ex['avatar']=user_avatar
			if user_name:ex['name']=user_name
			if user_username:ex['username']=user_username
		else:uc={p['color']for p in r['players']};ac=[c for c in AZC if c not in uc];co=user_color if user_color else ac[0]if ac else random.choice(AZC);av=user_avatar if user_avatar else'';r['players'].append({'id':user_id,'name':user_name or f"Игрок #{user_id}",'username':user_username or'','avatar':av,'color':co,'bet':bet_amount,'share':.0})
		r['totalBank']=sum(p['bet']for p in r['players'])
		for p in r['players']:p['share']=round(p['bet']/r['totalBank']*1e2,2)if r['totalBank']>0 else .0
		r['zones']=self.compute_zones(r['players'],r['totalBank'])
		if len(r['players'])>=2:
			if r['status']=='waiting':r['status']='launching';r['statusStartedAt']=time.time();r['countdownDuration']=15.
			elif r['status']=='launching':
				tl=r['countdownDuration']-(time.time()-r['statusStartedAt'])
				if tl<5.:r['countdownDuration']=time.time()-r['statusStartedAt']+6.
		else:r['status']='waiting'
		return True,'Ставка принята!'
	def tick(self):
		r=self.current_round
		if not r:self.create_new_round();return
		now=time.time()
		if r['status']=='launching':
			el=now-r['statusStartedAt']
			if el>=r['countdownDuration']:
				if len(r['players'])>=2:
					tb=r['totalBank'];rv=random.uniform(0,tb);cum=0;wp=r['players'][0]
					for p in r['players']:
						cum+=p['bet']
						if rv<=cum:wp=p;break
					r['winner']=wp;wz=next((z for z in r['zones']if z['playerId']==wp['id']),r['zones'][0]);r['ballDuration']=7.;tr=self.generate_ball_trajectory(wz,r['ballDuration']);r['ballAngle']=tr['initAngle'];r['ballSpeed']=11e2;r['ballTrajectory']=tr;r['ballSpawnPosition']={'x':50,'y':50};r['targetPosition']=tr['target'];r['liveStartedAt']=datetime.now(MSK_TZ).isoformat();r['status']='live';r['statusStartedAt']=now
				elif len(r['players'])==1:r['status']='waiting'
		elif r['status']=='live':
			el=now-r['statusStartedAt']
			if el>=r.get('ballDuration',9.):r['status']='finished';r['statusStartedAt']=now;self.finish_round(r)
		elif r['status']=='finished':
			el=now-r['statusStartedAt']
			if el>=r['finishedDuration']:self.create_new_round()
	def finish_round(self,r):
		ba=r['totalBank'];wi=r['winner']['id'];re={'roundId':r['id'],'id':r['id'],'totalBank':ba,'winner':r['winner'],'targetPosition':r['targetPosition'],'ballSpawnPosition':r['ballSpawnPosition'],'ballDuration':r['ballDuration'],'ballAngle':r['ballAngle'],'players':r['players'],'zones':r['zones'],'ballTrajectory':r['ballTrajectory'],'roundHash':r['round_hash'],'serverSeed':r['server_seed'],'createdAt':r['createdAtStr']};conn.execute('INSERT INTO arena_history (round_id, data) VALUES (?, ?)',(r['id'],json.dumps(pub_pla(re,self.hidden),ensure_ascii=False)));pa=conn.execute('UPDATE users SET balance = balance + ?, games = games + 1, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(ba,ba,wi)).rowcount
		if not pa:raise RuntimeError('Arena winner account missing')
		r['status']='finished';r['statusStartedAt']=time.time()
	def get_public_state(self):return pub_pla(self.round_state(),self.hidden)
	def round_state(self):
		r=self.current_round
		if not r:return None
		now=time.time();tl=0
		if r['status']=='launching':tl=max(0,int(r['countdownDuration']-(now-r['statusStartedAt'])))
		elif r['status']=='live':tl=max(0,int(r.get('ballDuration',9.)-(now-r['statusStartedAt'])))
		return{'id':r['id'],'roundHash':r.get('round_hash',''),'status':r['status'],'totalBank':r['totalBank'],'onlineCount':self.get_online_count(),'timeLeft':tl,'countdownDuration':r['countdownDuration'],'liveDuration':r.get('ballDuration',9.),'players':r['players'],'zones':r['zones'],'winner':r['winner']if r['status']in['live','finished']else None,'ballSpawnPosition':r.get('ballSpawnPosition',{'x':50,'y':50}),'targetPosition':r.get('targetPosition'),'ballAngle':r.get('ballAngle',0),'ballSpeed':r.get('ballSpeed',140),'ballDuration':r.get('ballDuration',9.),'ballTrajectory':r.get('ballTrajectory'),'liveStartedAt':r.get('liveStartedAt'),'serverTime':int(now*1000)}
def pub_pla(data,hidden):
	if not hidden:return data
	al={p['id']:f"anon-{i}"for(i,p)in enumerate(data['players'])if p['id']in hidden}
	if not al:return data
	def redact(player,key='id'):
		if not player or player[key]not in al:return player
		return dict(player,**{key:al[player[key]]},name='Аноним',avatar='',username='',anonymous=True)
	res=dict(data,players=[redact(p)for p in data['players']])
	if'zones'in data:res['zones']=[redact(z,'playerId')for z in data['zones']];res['winner']=redact(data.get('winner'))
	return res
async def set_ano(request):
	uid=request[APUS].id;en=(await req_bod(request)).get('anonymous')
	if type(en)is not bool:raise web.HTTPBadRequest(text='Укажи режим анонимности')
	ar=request.app[ARENA]
	with conn:
		if en:conn.execute('INSERT OR IGNORE INTO anonymous_players (user_id) VALUES (?)',(uid,))
		else:conn.execute('DELETE FROM anonymous_players WHERE user_id = ?',(uid,))
	if en:ar.hidden.add(uid)
	else:ar.hidden.discard(uid)
	ar.privacy_version+=1;ar.changed.set();request.app[CRASH].changed.set();return web.json_response({'anonymous':en})
CRGR=math.log(10)/6.6
def crash_x(seed):di=hashlib.sha256(seed.encode()).hexdigest();un=int(di[:13],16)/(1<<52);return max(100,math.floor(97/(1-un)+.5))
class CrashGame:
	def __init__(self):self.changed=asyncio.Event();self.viewers={};self.revision=0;row=conn.execute('SELECT state FROM crash_current WHERE id = 1').fetchone();self.round=json.loads(row[0])if row else None;self.history=[json.loads(row[0])for row in conn.execute('SELECT data FROM crash_history ORDER BY round_id DESC LIMIT 10')]
	def save(self,state):conn.execute('INSERT OR REPLACE INTO crash_current (id, state) VALUES (1, ?)',(json.dumps(state,ensure_ascii=False),))
	def begin(self,now):
		num=self.history[0]['id']+1 if self.history else 1;se=secrets.token_hex(16);po=crash_x(se);st={'id':num,'seed':se,'hash':hashlib.sha256(f"{num}:{se}".encode()).hexdigest(),'point':po,'start':now+5,'end':now+5+math.log(po/100)/CRGR,'players':[],'settled':False}
		with conn:self.save(st)
		self.round=st;self.revision+=1
	def advance(self,now,start=False):
		r=self.round
		if r and now>=r['end']and not r['settled']:
			re={'id':r['id'],'seed':r['seed'],'hash':r['hash'],'point':r['point']};lo=[p for p in r['players']if not p['payout']]
			with conn:
				conn.execute('INSERT INTO crash_history (round_id, data) VALUES (?, ?)',(r['id'],json.dumps(re)));conn.execute('DELETE FROM crash_history WHERE round_id <= ?',(r['id']-100,))
				for pl in lo:conn.execute('UPDATE users SET games = games + 1, lost = lost + ? WHERE user_id = ?',(pl['bet'],pl['id']));rec_gr(pl['id'],'crash',pl['bet'],'lose',0)
				self.save(dict(r,settled=True))
			r['settled']=True;self.history=[re,*self.history[:9]];self.revision+=1
			for pl in lo:ref_game(pl['id'],'lose',pl['bet'])
		if start and(not r or now>=r['end']+5):self.begin(now)
	def play(self,user,round_id,action,amount):
		now=time.time();self.advance(now);r=self.round
		if not r or r['id']!=round_id or r['settled']:raise web.HTTPConflict(text='Раунд уже завершён')
		bet=next((p for p in r['players']if p['id']==user.id),None)
		if action=='bet':
			if now>=r['start']or bet:raise web.HTTPConflict(text='Ставки закрыты или ставка уже принята')
			if type(amount)is not int or not 1<=amount<=9007199254740991:raise web.HTTPBadRequest(text='Укажи целое число m¢')
			pl={'id':user.id,'name':user.first_name,'username':user.username,'avatar':app_ava(user),'bet':amount,'payout':0,'at':None};up=dict(r,players=[*r['players'],pl])
			with conn:
				if not conn.execute('UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?',(amount,user.id,amount)).rowcount:raise web.HTTPConflict(text='Недостаточно mCoin')
				self.save(up)
		else:
			if now<r['start']or not bet or bet['payout']:raise web.HTTPConflict(text='Нет активной ставки')
			at=min(r['point']-1,int(100*math.exp(CRGR*(now-r['start']))));pa=min(9007199254740991,bet['bet']*at//100);pl=dict(bet,payout=pa,at=at);up=dict(r,players=[pl if p is bet else p for p in r['players']])
			with conn:
				pa2=conn.execute('UPDATE users SET balance = balance + ?, games = games + 1, max_balance = MAX(COALESCE(max_balance, 0), balance + ?) WHERE user_id = ?',(pa,pa,user.id)).rowcount
				if not pa2:raise web.HTTPConflict(text='Не удалось зачислить выигрыш')
				rec_gr(user.id,'crash',bet['bet'],'win',pa);self.save(up)
		self.round=up;self.revision+=1
		if action=='cashout':ref_game(user.id,'win',bet['bet'])
	def snapshot(self,hidden):r=self.round;now=time.time();ph='crashed'if r['settled']else'waiting'if now<r['start']else'flying';return pub_pla({'id':r['id'],'hash':r['hash'],'phase':ph,'start':r['start'],'now':now,'point':r['point']if r['settled']else None,'history':self.history,'players':r['players'],'version':self.revision},hidden)
	def own_bet(self,uid):
		for pl in self.round['players']:
			if pl['id']==uid:return{k:pl[k]for k in('bet','at','payout')}
		return None
CRASH=web.AppKey('crash',CrashGame)
async def crash_api(request):
	g=request.app[CRASH];usr=request[APUS]
	if request.method=='POST':
		act=request.match_info['action']
		if act=='bet'and is_du(usr.id):raise web.HTTPForbidden(text='Для участия отключи деморежим в боте')
		d=await req_bod(request);g.play(usr,int(request.match_info['round_id']),act,d.get('amount'));g.changed.set();request.app[ARENA].changed.set()
	else:g.advance(time.time(),start=True)
	st=g.snapshot(request.app[ARENA].hidden);return web.json_response({'crash':st,'mine':g.own_bet(usr.id),'balance':get_user(usr.id)['balance']})
async def wait_tick(ev,dt):
	try:await asyncio.wait_for(ev.wait(),dt)
	except asyncio.TimeoutError:pass
	ev.clear()
async def cra_tic(app):
	g=app[CRASH];ar=app[ARENA];la=None
	while True:
		try:
			now=time.time();g.advance(now,start=bool(g.viewers))
			if g.viewers:
				key=g.revision,now>=g.round['start'],ar.privacy_version,tuple(g.viewers)
				if la!=key:
					st=g.snapshot(ar.hidden);bi={p['id']:{k:p[k]for k in('bet','at','payout')}for p in g.round['players']};pa=json.dumps(st,ensure_ascii=False);se=[]
					for(ws,uid)in tuple(g.viewers.items()):msg='{"crash":'+pa+',"mine":'+json.dumps(bi.get(uid))+'}';se.append(asyncio.wait_for(ws.send_str(msg),1))
					await asyncio.gather(*se,return_exceptions=True);la=key
		except Exception:logging.exception('Crash update failed')
		await wait_tick(g.changed,.1 if g.viewers else .5)
ARENA=web.AppKey('arena',ArenaEngine)
APUS=getattr(web,'RequestKey',web.AppKey)('miniapp_user',object)
API_IPS={'151.106.6.50','127.0.0.1','localhost','::1'}
@lru_cache(maxsize=1024)
def _tg_data(raw):return safe_parse_webapp_init_data(BTOK,raw)
def app_uid(raw):
	try:
		d=_tg_data(raw)
		if not d.user or not-30<=time.time()-d.auth_date.timestamp()<=86400:raise ValueError
	except(ValueError,TypeError,OverflowError):raise web.HTTPUnauthorized(text='Открой приложение заново через Telegram')
	if che_ub(d.user.id):raise web.HTTPForbidden(text='Доступ ограничен')
	return d.user
@web.middleware
async def app_auth(request,handler):
	if request.method=='HEAD'and handler is are_act:return web.Response()
	if request.path.startswith(('/api/','/rounds/'))and handler is not min_ava:usr=app_uid(unquote(request.headers.get('X-Telegram-Init-Data','')));request[APUS]=usr;request.app[ARENA].touch_user(usr.id);sav_use(usr.id,usr.username,usr.first_name)
	return await handler(request)
def app_ava(user):return user.photo_url or f"/api/avatar/{user.id}"
def app_ses(request):
	se=request.app[ARENA].sessions;se2=se.get(request.cookies.get('arena_session'))
	if not se2 or se2[1]<=time.time()or che_ub(se2[0]):raise web.HTTPUnauthorized()
	return se2[0]
async def min_ava(request):
	uid=app_ses(request);dst=int(request.match_info['user_id'])
	if dst!=uid and dst in request.app[ARENA].hidden:raise web.HTTPNotFound()
	if dst!=uid and not conn.execute('SELECT 1 FROM users WHERE user_id = ?',(dst,)).fetchone():raise web.HTTPNotFound()
	try:
		ph=await bot.get_user_profile_photos(user_id=dst,limit=1)
		if ph and ph.photos:fi=await bot.download(ph.photos[0][0]);return web.Response(body=fi.read(),content_type='image/jpeg',headers={'Cache-Control':'private, max-age=3600'})
	except TErr:logging.warning('Avatar unavailable for user %s',dst)
	raise web.HTTPFound(f"https://ui-avatars.com/api/?name=U{dst}&background=2563eb&color=fff&bold=true&size=128&rounded=true")
async def app_me(request):
	usr=request[APUS];ac=get_user(usr.id);rsp=web.json_response({'user':{'id':usr.id,'first_name':ac['first_name']or usr.first_name,'username':usr.username,'avatar':app_ava(usr),'anonymous':usr.id in request.app[ARENA].hidden,'balance':ac['balance'],'mp_balance':ac['mp_balance']}});se=request.app[ARENA].sessions;to=request.cookies.get('arena_session');se2=se.get(to)
	if not se2 or se2[0]!=usr.id or se2[1]<time.time()+60:to=secrets.token_urlsafe(32);_cac_put(se,to,(usr.id,time.time()+3600));rsp.set_cookie('arena_session',to,secure=True,httponly=True,samesite='None',max_age=3600)
	return rsp
async def req_bod(request):
	try:bo=await request.json()
	except(ValueError,UnicodeError):raise web.HTTPBadRequest(text='Некорректный запрос')
	if not isinstance(bo,dict):raise web.HTTPBadRequest(text='Некорректный запрос')
	return bo
async def app_tasks(request):
	uid=request[APUS].id;ta=[{'id':t['id'],'title':t['title'],'reward':t['reward'],'url':t['url'],'currency':'MP','type':'channel','is_sponsor':True,'is_completed':False}for t in TAIN if not tas_com(uid,t['id'])];ro=conn.execute("\n        SELECT id, chat_type, chat_title, chat_username, price_per_sub\n        FROM p2p_promotions p\n        WHERE is_active = 1 AND completed_subs < total_subs AND user_id != ?\n          AND NOT EXISTS (SELECT 1 FROM user_completed_tasks WHERE user_id = ? AND task_id = 'p2p_' || p.id)\n        ORDER BY price_per_sub DESC, id DESC LIMIT 50\n    ",(uid,uid))
	for row in ro:
		un=(row['chat_username']or'').strip().lstrip('@')
		if not re.fullmatch('[A-Za-z0-9_]+',un):continue
		ta.append({'id':f"p2p_{row["id"]}",'type':row['chat_type'],'subtitle':row['chat_title'],'title':'Подписка на канал'if row['chat_type']=='channel'else'Вступление в группу','url':f"https://t.me/{un}",'reward':row['price_per_sub'],'currency':'MP','is_completed':False,'is_sponsor':False})
	return web.json_response({'tasks':ta,'mp_balance':get_user(uid)['mp_balance']})
async def app_check(request):
	uid=request[APUS].id;ti=str((await req_bod(request)).get('task_id',''));ta=next((t for t in TAIN if t['id']==ti),None)
	if tas_com(uid,ti):raise web.HTTPConflict(text='Задание уже выполнено')
	if ta:dst,re2=ta['chat'],ta['reward']
	else:
		ma=re.fullmatch('p2p_([1-9][0-9]{0,17})',ti)
		if not ma:raise web.HTTPBadRequest(text='Неизвестное задание')
		pi=int(ma[1]);pr=conn.execute('SELECT * FROM p2p_promotions WHERE id = ? AND is_active = 1 AND completed_subs < total_subs',(pi,)).fetchone()
		if not pr or pr['user_id']==uid:raise web.HTTPConflict(text='Задание недоступно')
		dst,re2=pr['chat_id'],pr['price_per_sub']
		if dst>0:dst=int(f"-100{dst}")
	if not await sub_check(uid,dst):raise web.HTTPBadRequest(text='Подписка не найдена. Подпишись и повтори проверку.')
	with conn:
		if not mar_tc(uid,ti):raise web.HTTPConflict(text='Задание уже выполнено')
		if not ta:
			ch=conn.execute('\n                UPDATE p2p_promotions SET completed_subs = completed_subs + 1,\n                    is_active = completed_subs + 1 < total_subs\n                WHERE id = ? AND user_id != ? AND is_active = 1 AND completed_subs < total_subs\n                    AND price_per_sub = ? AND chat_id = ? RETURNING completed_subs, total_subs\n            ',(pi,uid,re2,pr['chat_id'])).fetchone()
			if not ch:raise web.HTTPConflict(text='Задание уже завершено')
		up=conn.execute('UPDATE users SET mp_balance = COALESCE(mp_balance, 0) + ? WHERE user_id = ? RETURNING mp_balance',(re2,uid)).fetchone()
		if not up:raise web.HTTPConflict(text='Игрок не найден')
	if not ta and ch[0]==ch[1]:
		try:await bot.send_message(pr['user_id'],f"✅ Продвижение «{pr["chat_title"]}» завершено.\nВступили: {pr["total_subs"]} · Цена: {re2} MP · Потрачено: {pr["total_spent"]} MP")
		except TErr:logging.warning('Could not notify promotion owner %s',pr['user_id'])
	return web.json_response({'success':True,'mp_balance':up[0],'message':f"Начислено {re2} MP"})
UPG=web.AppKey('upgrade',dict)
def up_count(app):
	now=time.monotonic();active=app[UPG]
	for uid in [k for k,v in active.items()if v<=now]:del active[uid]
	return len(active)
def up_result(r,hidden):
	uid=r['uid']
	return dict(roundId=r['rid'],seedHash=hashlib.sha256(r['seed'].encode()).hexdigest(),serverSeed=r['seed'],chance=r['chance']/10,roll=r['roll'],bet=r['bet'],payout=r['pay'],multiplier=r['mul']/10000,win=r['pay']>0,name='Аноним'if uid in hidden or r['anon']else r['name']or'Игрок',time=r['ts'])
async def up_api(request):
	uid=request[APUS].id;ar=request.app[ARENA];active=request.app[UPG]
	body=await req_bod(request)if request.method=='POST'else None
	last=conn.execute('SELECT * FROM upgrades WHERE uid=? ORDER BY seq DESC LIMIT 1',(uid,)).fetchone()
	seq=last['seq']if last else 0
	if body is None:
		q=request.query.get('q','').strip().lstrip('#').upper()
		sql='SELECT * FROM upgrades';args=[];conds=[]
		if request.query.get('mine')=='1':conds.append('uid=?');args.append(uid)
		if q:
			if not re.fullmatch('[A-F0-9U]{1,25}',q):raise web.HTTPBadRequest(text='Проверь ID раунда')
			conds.append('rid GLOB ?');args.append(q+'*')
		if conds:sql+=' WHERE '+' AND '.join(conds)
		rows=conn.execute(sql+' ORDER BY id DESC LIMIT 30',args)
		return web.json_response(dict(seq=seq,balance=get_user(uid)['balance'],history=[up_result(r,ar.hidden)for r in rows]))
	amt=body.get('amount');c=body.get('chance');n=body.get('seq');speed=body.get('speed','normal')
	if type(amt)is not int or not 1<=amt<=9007199254740991:raise web.HTTPBadRequest(text='Минимальная ставка — 1 m¢')
	if type(c)is not int or not 20<=c<=800 or type(n)is not int or n<1 or speed not in('normal','fast','turbo'):raise web.HTTPBadRequest(text='Проверь параметры раунда')
	if is_du(uid):raise web.HTTPForbidden(text='Для участия отключи деморежим в боте')
	if n==seq and amt==last['bet']and c==last['chance']:return web.json_response(dict(seq=seq,balance=get_user(uid)['balance'],result=up_result(last,ar.hidden)))
	if n!=seq+1:raise web.HTTPConflict(text='Раунд уже сыгран. Баланс обновлён.')
	if active.get(uid,0)>time.monotonic():raise web.HTTPConflict(text='Дождись завершения вращения')
	usr=get_user(uid)
	if amt>usr['balance']:raise web.HTTPConflict(text='Недостаточно m¢')
	rid='U'+secrets.token_hex(12).upper();seed=secrets.token_hex(32)
	roll=int(hmac.new(seed.encode(),rid.encode(),hashlib.sha256).hexdigest()[:13],16)/16**13*100
	mul=(9400000+c//2)//c
	pay=min(9007199254740991,amt*mul//10000)if .0946<=roll<=c/10 else 0
	st='win'if pay>amt else'draw'if pay==amt else'lose'
	with conn:
		row=conn.execute('UPDATE users SET balance=balance-?+?,games=games+1,lost=lost+?,max_balance=MAX(COALESCE(max_balance,0),balance-?+?) WHERE user_id=? AND balance>=? RETURNING balance',(amt,pay,max(0,amt-pay),amt,pay,uid,amt)).fetchone()
		if not row:raise web.HTTPConflict(text='Недостаточно m¢')
		r=conn.execute('INSERT INTO upgrades(uid,seq,rid,seed,chance,roll,bet,pay,mul,name,anon,ts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?) RETURNING *',(uid,n,rid,seed,c,roll,amt,pay,mul,usr['first_name'],uid in ar.hidden,int(time.time()))).fetchone()
		rec_gr(uid,'upgrade',amt,st,pay)
	active[uid]=time.monotonic()+{'normal':3.2,'fast':1.2,'turbo':.30}[speed];ar.changed.set();ref_game(uid,st,max(0,amt-pay))
	return web.json_response(dict(seq=n,balance=row[0],result=up_result(r,ar.hidden)))
class PickGame:
	def __init__(self):self.js=threading.local();self.source=(JSR/'public/shaft.js').read_text(encoding='utf-8');self.active=dict(conn.execute('SELECT user_id, ends FROM pick_state WHERE ends > ?',(time.time(),)));self.pending=set()
	def count(self):now=time.time();self.active={uid:end for(uid,end)in self.active.items()if end>now};return len(self.active)
	def simulate(self,seed,guaranteed,free=False):
		if not hasattr(self.js,'roll'):
			import quickjs
			en=quickjs.Context();en.eval(self.source);self.js.roll=en.eval('Shaft.result')
		return json.loads(self.js.roll(seed,guaranteed,free))
	def state(self,uid):
		row=conn.execute('SELECT data FROM pick_state WHERE user_id = ?',(uid,)).fetchone()
		if row:return json.loads(row[0])
		return{'id':0,'misses':0,'limit':0,'last':None,'recent':[]}
	async def play(self,uid,body):
		amt=body.get('amount');sp=body.get('speed',1);num=body.get('id')
		if type(amt)is not int or not 100<=amt<=9007199254740991:raise web.HTTPBadRequest(text='Укажи целую ставку от 100 m¢')
		if type(sp)is not int or sp not in(1,2,3)or type(num)is not int or num<1:raise web.HTTPBadRequest(text='Проверь номер раунда и скорость')
		if is_du(uid):raise web.HTTPForbidden(text='Для участия отключи деморежим в боте')
		st=self.state(uid)
		if num==st['id']and amt==st['last']['bet']and sp==st['last']['speed']:return st
		if num!=st['id']+1 or uid in self.pending or self.active.get(uid,0)>time.time():raise web.HTTPConflict(text='Дождись завершения раунда')
		if get_user(uid)['balance']<amt:raise web.HTTPConflict(text='Недостаточно mCoin')
		free=uid==MF and bool(conn.execute('SELECT 1 FROM pick_free WHERE user_id=?',(uid,)).fetchone())
		st2=st['misses']if amt<=st['limit']else 0;se=secrets.randbits(32);self.pending.add(uid)
		try:res=await asyncio.to_thread(self.simulate,se,st2>=7,free)
		finally:self.pending.remove(uid)
		pa=min(9007199254740991,amt*res['mult']//100);mi=st2+1 if res['outcome']=='cross'else 0;start=time.time();end=start+(1.3,1,.66)[sp-1]+res['ticks']/(60*sp);res.update(seed=se,free=free,guaranteed=st2>=7,speed=sp,bet=amt,payout=pa,start=start,end=end);st={'id':num,'misses':mi,'limit':amt if mi else 0,'last':res,'recent':[res['mult'],*st['recent'][:9]]};st3='win'if pa>amt else'draw'if pa==amt else'lose'
		with conn:
			pa2=conn.execute('UPDATE users SET balance=balance-?+?, games=games+1, lost=lost+?, max_balance=MAX(COALESCE(max_balance,0),balance-?+?) WHERE user_id=? AND balance>=?',(amt,pa,max(0,amt-pa),amt,pa,uid,amt)).rowcount
			if not pa2:raise web.HTTPConflict(text='Недостаточно mCoin')
			conn.execute('INSERT OR REPLACE INTO pick_state(user_id,ends,data) VALUES(?,?,?)',(uid,end,json.dumps(st)));rec_gr(uid,'pick',amt,st3,pa)
		self.active[uid]=end;ref_game(uid,st3,max(0,amt-pa));return st
PICK=web.AppKey('pick',PickGame)
async def pick_api(request):
	g=request.app[PICK];uid=request[APUS].id
	if request.method=='POST':st=await g.play(uid,await req_bod(request));request.app[ARENA].changed.set()
	else:st=g.state(uid)
	return web.json_response({**st,'now':time.time(),'balance':get_user(uid)['balance']})
def rnd_upd(app,raw=False):ar=app[ARENA].round_state()if raw else app[ARENA].get_public_state();cr=app[CRASH].round;co={'upgrade':up_count(app),'pick':app[PICK].count(),'arena':len(ar['players'])if ar['status']!='finished'else 0,'crash':sum(not p['payout']for p in cr['players'])if cr and not cr['settled']else 0};return{'type':'round_update','round':ar,'playing':co}
async def are_act(request):return web.json_response(rnd_upd(request.app))
async def are_joi(request):
	usr=request[APUS]
	if is_du(usr.id):raise web.HTTPForbidden(text='Для участия отключи деморежим в боте')
	bo=await req_bod(request)
	try:request.app[ARENA].join(int(request.match_info['round_id']),usr,bo.get('amount'))
	except ValueError as exc:raise web.HTTPBadRequest(text=str(exc))
	request.app[ARENA].changed.set();return await are_act(request)
async def are_his(request):ro=conn.execute('SELECT data FROM arena_history ORDER BY round_id DESC LIMIT 30');return web.json_response({'history':[pub_pla(json.loads(row[0]),request.app[ARENA].hidden)for row in ro]})
async def are_rep(request):
	row=conn.execute('SELECT data FROM arena_history WHERE round_id = ?',(request.match_info['round_id'],)).fetchone()
	if not row:raise web.HTTPNotFound(text='Раунд не найден')
	return web.json_response({'round':pub_pla(json.loads(row[0]),request.app[ARENA].hidden)})
async def are_soc(request):
	or2=request.headers.get('Origin')
	if or2 and or2!=request.app[ARENA].origin:raise web.HTTPForbidden()
	uid=app_ses(request);ws=web.WebSocketResponse(heartbeat=25,max_msg_size=16384);await ws.prepare(request);ar=request.app[ARENA]
	try:
		ar.touch_user(uid);ar.sockets.add(ws);await ws.send_json(rnd_upd(request.app))
		async for msg in ws:
			if msg.data=='crash':request.app[CRASH].viewers[ws]=uid;request.app[CRASH].changed.set()
			elif msg.data=='leave_crash':request.app[CRASH].viewers.pop(ws,None)
			elif msg.data=='ping':
				try:app_ses(request)
				except web.HTTPUnauthorized:await ws.close(code=1008);break
				ar.touch_user(uid);await ws.send_str('pong')
	finally:ar.sockets.discard(ws);request.app[CRASH].viewers.pop(ws,None)
	return ws
async def are_tic(app):
	ar=app[ARENA];la=None
	while True:
		try:
			ar.advance()
			if ar.sockets:
				up=rnd_upd(app,True);st=up['round'];key=st['id'],st['status'],st['totalBank'],st['timeLeft'],st['onlineCount'],ar.privacy_version,up['playing']['crash'],up['playing']['pick'],up['playing']['upgrade']
				if key!=la:la=key;up['round']=pub_pla(st,ar.hidden);pa=json.dumps(up,ensure_ascii=False);await asyncio.gather(*(asyncio.wait_for(ws.send_str(pa),1)for ws in tuple(ar.sockets)),return_exceptions=True)
		except Exception:logging.exception('Arena update failed')
		await wait_tick(ar.changed,.5)
async def are_lif(app):
	ti=asyncio.create_task(are_tic(app));cr=asyncio.create_task(cra_tic(app))
	try:yield
	finally:ti.cancel();cr.cancel();await asyncio.gather(ti,cr,return_exceptions=True)
async def clo_as(app):await asyncio.gather(*(ws.close(code=1001)for ws in tuple(app[ARENA].sockets)),return_exceptions=True)
@lru_cache(maxsize=20)
def packed(data):return gzip.compress(data,compresslevel=4,mtime=0),hashlib.sha256(data).hexdigest()
def asset(req,data,mime,cache='no-cache'):
	z,tag=packed(data)
	h={'Cache-Control':cache,'Vary':'Accept-Encoding','ETag':'W/"'+tag+'"'}
	if any(t.value in(tag,'*')for t in req.if_none_match or ()):return web.Response(status=304,headers=h)
	if re.search(r'(?:^|,)\s*gzip\s*(?:,|$|;\s*q=(?:1(?:\.0*)?|0?\.\d*[1-9]\d*)\s*(?:,|$))',req.headers.get('Accept-Encoding',''),re.I):h['Content-Encoding']='gzip';data=z
	return web.Response(body=data,content_type=mime,headers=h)
class Rotator:
	def __init__(self,origin):self.links={'APP_URL':origin+'/app','APP_LOGO':origin+'/static/logo.svg','BOT_URL':'https://t.me/'+BNAME.lstrip('@')};self.files=[JSR/nm for nm in('2minesg.html',*JSF)];self.versions={};self.lock=asyncio.Lock();self.refresh(self.timestamps())
	def timestamps(self):return tuple(pa.stat().st_mtime_ns for pa in self.files)
	def refresh(self,mtimes):
		sc=build_js();ht=self.files[0].read_text(encoding='utf-8')
		for(key,url)in self.links.items():ht=ht.replace(f'"{key}"',json.dumps(url).replace('<','\\u003c'))
		self.filename=f"indexapp_{secrets.token_hex(6)}.js";self.html=ht.replace('/indexapp_mines.js','/'+self.filename).encode();self.versions[self.filename]=sc
		if len(self.versions)>3:del self.versions[next(iter(self.versions))]
		self.mtimes=mtimes;self.expires=time.monotonic()+60
	async def update(self):
		async with self.lock:
			mt=self.timestamps()
			if mt!=self.mtimes:await asyncio.to_thread(self.refresh,mt)
			elif time.monotonic()>=self.expires:self.refresh(mt)
	async def index(self,request):await self.update();return asset(request,self.html,'text/html','no-store')
	async def javascript(self,request):
		await self.update();nm=request.match_info.get('filename')
		if not nm:
			ad=request.remote
			if ad in{'127.0.0.1','::1'}:ad=request.headers.get('CF-Connecting-IP',ad)
			if ad not in API_IPS:raise web.HTTPForbidden()
			nm=self.filename
		if nm not in self.versions:raise web.HTTPNotFound()
		return asset(request,self.versions[nm],'application/javascript','private, no-cache')
def reg_up(app):
	root=JSR/'public/upgrade'
	src={'up.js':(build_js(UJF),'application/javascript'),'up.css':((root/'up.css').read_bytes(),'text/css')}
	for name in ('icon.png','fair.png'):src[name]=((root/name).read_bytes(),'image/png')
	for name in ('1.woff','4.woff','5.woff'):src[name]=((root/name).read_bytes(),'font/woff')
	for ext,mime in [('jpg','jpeg'),('png','png'),('svg','svg+xml')]:
		p=root/('banner.'+ext)
		if p.is_file():src['banner']=(p.read_bytes(),'image/'+mime);break
	async def page(request):return web.FileResponse(root/'index.html',headers={'Cache-Control':'no-store'})
	async def static(request):
		item=src.get(request.match_info['file'])
		if not item:raise web.HTTPNotFound()
		return asset(request,*item)
	app[UPG]={};app.router.add_get('/app/upgrade',page);app.router.add_get('/upgrade/{file}',static)
	app.router.add_get('/api/upgrade',up_api);app.router.add_post('/api/upgrade',up_api)
def reg_ga(app):
	reg_up(app)
	ro=Path(BADI)/'public';mi=ro/'mine';as2={p.name:p for p in mi.iterdir()if p.suffix in{'.jpg','.png','.css'}};co=build_js(MJF);page=(mi/'index.html').read_bytes();css=(mi/'falling.css').read_bytes();lib=(ro/'lottie_light.min.js').read_bytes();style=(ro/'m.css').read_bytes()
	async def pick_page(request):return asset(request,page,'text/html','no-store')
	async def pick_script(request):return asset(request,co,'application/javascript')
	async def pick_asset(request):
		pa=as2.get(request.match_info['file'])
		if not pa:raise web.HTTPNotFound()
		if pa.suffix=='.css':return asset(request,css,'text/css')
		return web.FileResponse(pa,headers={'Cache-Control':'public, max-age=31536000, immutable'})
	app.router.add_get('/app/pick',pick_page);app.router.add_get('/assets/falling.js',pick_script);app.router.add_get('/assets/{file}',pick_asset);an={}
	for nm in('rocket','explosion','mask','games','tasks','profile','settings'):
		with zipfile.ZipFile(ro/'animations'/f"{nm}.lottie")as ar:an[nm]=gzip.compress(ar.read('animations/animation.json'),compresslevel=2)
	async def animation(request):
		nm=request.match_info['name']
		if nm not in an:raise web.HTTPNotFound()
		return web.Response(body=an[nm],content_type='application/json',headers={'Content-Encoding':'gzip','Cache-Control':'public, max-age=86400'})
	async def frontend(request):
		nm=request.match_info['file']
		if nm=='lottie_light.min.js':return asset(request,lib,'application/javascript')
		if nm=='m.css':return asset(request,style,'text/css')
		ca='public, max-age=86400'if nm in('snow.svg','anon.png')else'no-cache';return web.FileResponse(ro/nm,headers={'Cache-Control':ca})
	app.router.add_get('/animations/{name:[a-z]+}.json',animation);app.router.add_get('/static/{file:arena\\.jpg|crash\\.jpg|pick\\.jpg|anon\\.png|snow\\.svg|m\\.css|logo\\.svg|lottie_light\\.min\\.js}',frontend)
def reg_app(app,endpoint):
	dp['miniapp_url']=endpoint._replace(path='/app').geturl();or2=endpoint._replace(path='').geturl();as2=Rotator(or2);app[ARENA]=ArenaEngine();app[CRASH]=CrashGame();app[PICK]=PickGame();reg_ga(app);app[ARENA].origin=or2;sc=json.loads((Path(BADI)/'schema.json').read_text(encoding='utf-8'));sc['servers']=[{'url':app[ARENA].origin}]
	async def api_schema(request):return web.json_response(sc)
	app.router.add_get('/schema.json',api_schema);app.cleanup_ctx.append(are_lif);app.on_shutdown.append(clo_as);app.middlewares.append(app_auth)
	for pa in('/','/app','/app/','/2minesg.html'):app.router.add_get(pa,as2.index)
	app.router.add_get('/indexapp_mines.js',as2.javascript);app.router.add_get('/{filename:indexapp_[a-f0-9]+\\.js}',as2.javascript);app.router.add_get('/api/me',app_me);app.router.add_post('/api/anonymous',set_ano);app.router.add_get('/api/pick',pick_api);app.router.add_post('/api/pick/play',pick_api);app.router.add_get('/api/crash',crash_api);app.router.add_post('/api/crash/{round_id:[0-9]{1,16}}/{action:bet|cashout}',crash_api);app.router.add_get('/api/avatar/{user_id:[0-9]{1,18}}',min_ava);app.router.add_get('/api/tasks',app_tasks);app.router.add_post('/api/tasks/check',app_check);app.router.add_get('/rounds/active',are_act);app.router.add_post('/rounds/{round_id:[0-9]+}/join',are_joi);app.router.add_get('/ws/arena',are_soc);app.router.add_get('/api/arena/history',are_his);app.router.add_get('/api/arena/replay/{round_id:[0-9]+}',are_rep)
async def health(request):return web.Response(text='ok')
def create_app():
	url=os.getenv('WEBHOOK_URL',WURL).strip();en=urlsplit(url)
	if en.scheme!='https'or not en.hostname or en.username is not None or en.path!='/webhook'or en.query or en.fragment:raise RuntimeError('Set WEBHOOK_URL to https://your-domain/webhook')
	se=os.getenv('WEBHOOK_SECRET',WSEC)
	if not re.fullmatch('[A-Za-z0-9_-]{32,256}',se):raise RuntimeError('WEBHOOK_SECRET must contain 32-256 letters, digits, underscores or hyphens')
	async def register_webhook(app):
		re2=await bot.set_webhook(url=url,secret_token=se,allowed_updates=dp.resolve_used_update_types(),drop_pending_updates=False)
		if not re2:raise RuntimeError('Telegram did not register the webhook')
		logging.info('Telegram webhook registered')
	app=web.Application();app.router.add_get('/health',health);reg_app(app,en);setup_application(app,dp,bot=bot);app.on_startup.append(register_webhook);SimpleRequestHandler(dispatcher=dp,bot=bot,secret_token=se,handle_in_background=True).register(app,path=en.path);return app
dp.startup.register(on_sta)
dp.shutdown.register(on_shu)
if __name__=='__main__':web.run_app(create_app(),host=HOST,port=PORT)
