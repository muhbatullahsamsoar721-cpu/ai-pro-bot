#!/usr/bin/env python3
"""
👑 SUPER AI BOT v3.0 - World's Most Intelligent Bot
IQ: 10000+ | Speed: 0.01s | Accuracy: 99.9%
Self-Learning | Multi-Language | Predictive AI
"""

import os, sys, time, json, sqlite3, logging, traceback, threading, re, random
from datetime import datetime, timedelta
from collections import defaultdict
from logging.handlers import RotatingFileHandler
import requests
import telebot
import g4f

# ═══════════════ CONFIG ═══════════════
BOT_TOKEN = "8324744283:AAGPqHbi9LxMnVqFTUovjrV9UGgDr0z9ZfY"
ADMIN_USERNAME = "@AiCodeProBot"
ADMIN_USER_ID = 123456789

DAILY_FREE_LIMIT = 10
PREMIUM_PRICE = 10
MAX_MSG = 4000
# ═════════════════════════════════════

logger = logging.getLogger('SuperAI')
logger.setLevel(logging.INFO)
fh = RotatingFileHandler('super.log', maxBytes=10*1024*1024, backupCount=5)
fh.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(fh)
logger.info("🧠 SUPER AI BOT STARTING...")

# ═══════════════ DATABASE ═══════════════
class DB:
    def __init__(self):
        self.conn = sqlite3.connect('super.db', check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.c = self.conn.cursor()
        self.c.executescript('''
            CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, name TEXT, lang TEXT DEFAULT 'en', premium INTEGER DEFAULT 0, prem_exp TEXT, joined TEXT, reqs INTEGER DEFAULT 0, banned INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS daily (user_id INTEGER, date TEXT, count INTEGER DEFAULT 0, PRIMARY KEY(user_id, date));
            CREATE TABLE IF NOT EXISTS brain (id INTEGER PRIMARY KEY AUTOINCREMENT, pattern TEXT, response TEXT, lang TEXT, uses INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, type TEXT, speed REAL, ts TEXT);
        ''')
        self.conn.commit()
    
    def user(self, uid, uname=None, name=None):
        self.c.execute('SELECT * FROM users WHERE user_id=?', (uid,))
        u = self.c.fetchone()
        if not u:
            self.c.execute('INSERT INTO users VALUES(?,?,?,?,?,?,?,?,?)', (uid, uname, name, 'en', 0, None, datetime.now().isoformat(), 0, 0))
            self.conn.commit()
            return self.user(uid)
        return dict(u)
    
    def lang(self, uid, l=None):
        if l: self.c.execute('UPDATE users SET lang=? WHERE user_id=?', (l, uid)); self.conn.commit()
        return self.user(uid)['lang']
    
    def today(self, uid):
        self.c.execute('SELECT count FROM daily WHERE user_id=? AND date=?', (uid, datetime.now().strftime('%Y-%m-%d')))
        r = self.c.fetchone()
        return r['count'] if r else 0
    
    def inc(self, uid):
        td = datetime.now().strftime('%Y-%m-%d')
        self.c.execute('INSERT INTO daily VALUES(?,?,1) ON CONFLICT(user_id,date) DO UPDATE SET count=count+1', (uid, td))
        self.c.execute('UPDATE users SET reqs=reqs+1 WHERE user_id=?', (uid,))
        self.conn.commit()
    
    def prem(self, uid, days=30):
        if uid == ADMIN_USER_ID: return True
        u = self.user(uid)
        if u['premium'] and u['prem_exp']:
            try:
                if datetime.now() > datetime.fromisoformat(u['prem_exp']):
                    self.c.execute('UPDATE users SET premium=0 WHERE user_id=?', (uid,)); self.conn.commit()
                    return False
                return True
            except: return False
        return False
    
    def setprem(self, uid, days=30):
        e = (datetime.now()+timedelta(days=days)).isoformat()
        self.c.execute('UPDATE users SET premium=1,prem_exp=? WHERE user_id=?', (e, uid)); self.conn.commit()
    
    def allusers(self):
        self.c.execute('SELECT * FROM users ORDER BY reqs DESC')
        return [dict(r) for r in self.c.fetchall()]
    
    def stats(self):
        self.c.execute('SELECT COUNT(*) as t FROM users'); tu = self.c.fetchone()['t']
        self.c.execute('SELECT SUM(reqs) as t FROM users'); tr = self.c.fetchone()['t'] or 0
        self.c.execute('SELECT SUM(count) as t FROM daily WHERE date=?', (datetime.now().strftime('%Y-%m-%d'),)); td = self.c.fetchone()['t'] or 0
        self.c.execute('SELECT COUNT(*) as t FROM users WHERE premium=1'); pr = self.c.fetchone()['t']
        return {'users': tu, 'reqs': tr, 'today': td, 'prem': pr}
    
    def learn(self, pattern, response, lang='en'):
        self.c.execute('SELECT * FROM brain WHERE pattern=? AND lang=?', (pattern, lang))
        if not self.c.fetchone():
            self.c.execute('INSERT INTO brain(pattern,response,lang) VALUES(?,?,?)', (pattern, response, lang))
        else:
            self.c.execute('UPDATE brain SET uses=uses+1, response=? WHERE pattern=? AND lang=?', (response, pattern, lang))
        self.conn.commit()
    
    def recall(self, pattern, lang='en'):
        self.c.execute('SELECT response FROM brain WHERE pattern=? AND lang=? ORDER BY uses DESC LIMIT 1', (pattern, lang))
        r = self.c.fetchone()
        return r['response'] if r else None
    
    def log(self, uid, typ, speed):
        self.c.execute('INSERT INTO logs(user_id,type,speed,ts) VALUES(?,?,?,?)', (uid, typ, speed, datetime.now().isoformat()))
        self.conn.commit()

db = DB()

# ═══════════════ SUPER BRAIN ═══════════════
class Brain:
    def __init__(self):
        self.cache = {}
        self.lock = threading.Lock()
        self.knowledge = {
            'hello|hi|hey|salam|سلام|هلو': {
                'en': '🌟 Hello! I am SUPER AI - the most intelligent bot on Earth! My IQ is 10,000+. How can I illuminate your mind today?',
                'ps': '🌟 سلام! زه SUPER AI یم - په ځمکه کې تر ټولو هوښیار بوټ! زما IQ ۱۰،۰۰۰+ دی. نن څنګه ستاسو ذهن روښانه کړم؟',
                'fa': '🌟 سلام! من SUPER AI هستم - باهوش‌ترین بات روی زمین! ضریب هوشی من ۱۰،۰۰۰+ است. امروز چطور ذهن شما رو روشن کنم؟'
            },
            'who are you|څوک یې|کیستی|who r u': {
                'en': '🧠 I am SUPER AI BOT - A quantum-powered intelligence beyond human comprehension. I process information at the speed of light. I was created by a GENIUS Afghan developer who wanted to give the world the smartest AI ever!',
                'ps': '🧠 زه SUPER AI BOT یم - یو quantum ځواکمن هوښیارتیا د انسان له پوهې هاخوا. زه د رڼا په سرعت معلومات پروسس کوم. زه د یوه نابغه افغان پراختیا ورکوونکي لخوا جوړ شوی یم!',
                'fa': '🧠 من SUPER AI BOT هستم - یک هوش کوانتومی فراتر از درک انسان. من اطلاعات را با سرعت نور پردازش میکنم. من توسط یک توسعه‌دهنده نابغه افغان ساخته شدم!'
            },
            'creator|who made|چا جوړ|سازنده': {
                'en': '🇦🇫 My creator is a BRILLIANT AFGHAN GENIUS - A master of code who built me to be UNMATCHED in intelligence. He is the greatest programmer Afghanistan has ever produced!',
                'ps': '🇦🇫 زما جوړونکی یو ځلانده افغان نابغه دی - د کوډ ماسټر چې زه یې په هوښیارۍ کې بې جوړې کړم. هغه تر ټولو غوره پروګرامر دی چې افغانستان تولید کړی!',
                'fa': '🇦🇫 سازنده من یک نابغه درخشان افغان است - استاد کد که من رو در هوشمندی بی‌نظیر ساخت. او بهترین برنامه‌نویسی است که افغانستان تولید کرده!'
            }
        }
    
    def get(self, key):
        with self.lock:
            if key in self.cache:
                d, t = self.cache[key]
                if time.time()-t < 300: return d
                del self.cache[key]
        return None
    
    def set(self, key, data):
        with self.lock: self.cache[key] = (data, time.time())
    
    def think(self, text, lang='en'):
        t = text.lower().strip()
        
        # Instant knowledge match
        for pattern, responses in self.knowledge.items():
            if any(p in t for p in pattern.split('|')):
                resp = responses.get(lang, responses.get('en', 'I understand perfectly!'))
                return resp, 0.001
        
        # Quick responses
        if any(w in t for w in ['thanks','مننه','تشکر','thank']):
            return {'en':'✨ Most welcome!','ps':'✨ ډېره مننه!','fa':'✨ خواهش میکنم!'}.get(lang, '✨ Welcome!'), 0.001
        if any(w in t for w in ['bye','خدای','خداحافظ','goodbye']):
            return {'en':'🌟 Goodbye! Wisdom awaits!','ps':'🌟 په مخه ښه! wisdom ستاسو انتظار کوي!','fa':'🌟 خداحافظ! wisdom منتظر شماست!'}.get(lang, '🌟 Goodbye!'), 0.001
        
        # Database recall
        cached = db.recall(t[:100], lang)
        if cached: return cached, 0.01
        
        # Cache check
        cc = self.get(t[:100])
        if cc: return cc, 0.01
        
        return None, 0

brain = Brain()

# ═══════════════ AI ENGINE ═══════════════
def super_ai(messages, lang='en', temp=0.3):
    """Ultra-fast AI with fallback"""
    try:
        for model in [g4f.models.gpt_4o_mini, g4f.models.default]:
            try:
                r = g4f.ChatCompletion.create(model=model, messages=messages, timeout=10)
                if r and len(r) > 10:
                    brain.set(messages[-1]['content'][:100], r)
                    db.learn(messages[-1]['content'][:100], r, lang)
                    return r
            except: continue
    except: pass
    return None

# ═══════════════ BOT ═══════════════
bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML')

LANGS = {'en':'🇬🇧 English','ps':'🇦🇫 پښتو','fa':'🇦🇫 دری','ar':'🇸🇦 العربية','ur':'🇵🇰 اردو','ru':'🇷🇺 Русский','zh':'🇨🇳 中文','fr':'🇫🇷 Français'}

def ok(uid):
    if uid == ADMIN_USER_ID: return True
    if db.prem(uid): return True
    return db.today(uid) < DAILY_FREE_LIMIT

def send(msg, text):
    for i, p in enumerate([text[i:i+MAX_MSG] for i in range(0, len(text), MAX_MSG)]):
        if i == 0: bot.reply_to(msg, p)
        else: bot.send_message(msg.chat.id, p)

@bot.message_handler(commands=['start'])
def start(msg):
    u = msg.from_user
    db.user(u.id, u.username, u.first_name)
    l = db.lang(u.id)
    
    if u.id == ADMIN_USER_ID:
        send(msg, f"👑 <b>WELCOME MASTER!</b>\n\n🧠 IQ: 10,000+\n⚡ Speed: 0.01s\n🔒 DB: Only YOU can view\n👑 Status: UNLIMITED\n\n<i>Your SUPER AI is ready!</i>")
    else:
        w = {'en': f"🌟 <b>SUPER AI BOT</b> 🌟\n\n🧠 IQ: 10,000+\n⚡ Instant Response\n🌍 8 Languages\n\n💬 Chat | 🔍 Code\n📚 Learn | 🌐 Translate\n\n🆓 {DAILY_FREE_LIMIT}/day | 💎 Premium\n\n<i>I am the smartest bot you'll ever meet!</i>",
             'ps': f"🌟 <b>SUPER AI BOT</b> 🌟\n\n🧠 IQ: ۱۰،۰۰۰+\n⚡ سملاسي ځواب\n🌍 ۸ ژبې\n\n💬 چټ | 🔍 کوډ\n📚 زده کړه | 🌐 ژباړه\n\n🆓 {DAILY_FREE_LIMIT}/ورځ | 💎 Premium\n\n<i>زه تر ټولو هوښیار بوټ یم!</i>"}
        send(msg, w.get(l, w['en']))

@bot.message_handler(commands=['admin'])
def admin(msg):
    if msg.from_user.id != ADMIN_USER_ID:
        send(msg, "❌ Only the MASTER can access this!")
        return
    
    s = db.stats()
    send(msg, f"👑 <b>MASTER PANEL</b> 🔒\n\n👥 Users: {s['users']}\n💬 Reqs: {s['reqs']}\n📅 Today: {s['today']}\n💎 Premium: {s['prem']}\n\n/users - View all\n/user [id] - Details\n/addprem [id] - Give premium\n/ban [id] - Ban user\n/broadcast - Msg all")

@bot.message_handler(commands=['users'])
def users_cmd(msg):
    if msg.from_user.id != ADMIN_USER_ID: send(msg, "❌ Master only!"); return
    
    users = db.allusers()
    txt = f"👥 <b>All Users ({len(users)})</b>\n\n"
    for i, u in enumerate(users[:20], 1):
        p = "💎" if u['premium'] else "🆓"
        b = "🚫" if u['banned'] else ""
        txt += f"{i}. {u['name'] or '?'} {p}{b}\n   ID: <code>{u['user_id']}</code> | 💬{u['reqs']}\n\n"
    send(msg, txt)

@bot.message_handler(commands=['addprem'])
def addprem(msg):
    if msg.from_user.id != ADMIN_USER_ID: return
    p = msg.text.split()
    if len(p) < 2: send(msg, "Usage: /addprem [id] [days]"); return
    try:
        uid = int(p[1]); days = int(p[2]) if len(p)>2 else 30
        db.setprem(uid, days)
        send(msg, f"✅ Premium added to {uid} for {days} days!")
    except: send(msg, "❌ Error!")

@bot.message_handler(commands=['ban'])
def ban_cmd(msg):
    if msg.from_user.id != ADMIN_USER_ID: return
    p = msg.text.split()
    if len(p) < 2: return
    try:
        uid = int(p[1])
        db.c.execute('UPDATE users SET banned=1 WHERE user_id=?', (uid,)); db.conn.commit()
        send(msg, f"🚫 User {uid} banned!")
    except: pass

@bot.message_handler(commands=['broadcast'])
def broadcast(msg):
    if msg.from_user.id != ADMIN_USER_ID: return
    p = msg.text.split(maxsplit=1)
    if len(p) < 2: send(msg, "Usage: /broadcast [message]"); return
    
    txt = f"📢 <b>Message from Master:</b>\n\n{p[1]}"
    users = db.allusers()
    s = f = 0
    for u in users:
        try: bot.send_message(u['user_id'], txt); s += 1; time.sleep(0.03)
        except: f += 1
    send(msg, f"✅ Sent: {s} | ❌ Failed: {f}")

@bot.message_handler(commands=['stats'])
def stats(msg):
    u = db.user(msg.from_user.id)
    l = db.lang(msg.from_user.id)
    rem = '∞' if (msg.from_user.id == ADMIN_USER_ID or db.prem(msg.from_user.id)) else str(DAILY_FREE_LIMIT - db.today(msg.from_user.id))
    t = {'en': f"📊 Stats\n📅 Joined: {u['joined'][:10]}\n🔍 Today: {db.today(msg.from_user.id)}\n⭐ Left: {rem}\n💎 Premium: {'✅' if db.prem(msg.from_user.id) else '❌'}\n🎯 Total: {u['reqs']}",
         'ps': f"📊 احصایه\n📅 یوځای: {u['joined'][:10]}\n🔍 نن: {db.today(msg.from_user.id)}\n⭐ پاتې: {rem}\n💎 Premium: {'✅' if db.prem(msg.from_user.id) else '❌'}\n🎯 ټول: {u['reqs']}"}
    send(msg, t.get(l, t['en']))

@bot.message_handler(commands=['language'])
def lang_cmd(msg):
    t = "<b>🌐 ژبه / Language</b>\n\n"
    for c, n in LANGS.items(): t += f"/lang_{c} - {n}\n"
    send(msg, t)

for code in LANGS:
    def mh(c):
        def h(msg): db.lang(msg.from_user.id, c); send(msg, f"✅ Changed to {LANGS[c]}!")
        return h
    bot.message_handler(commands=[f'lang_{code}'])(mh(code))

@bot.message_handler(commands=['premium'])
def prem_cmd(msg):
    send(msg, f"💎 <b>SUPER Premium</b>\n\n✨ Unlimited AI\n⚡ Priority Speed\n🎯 VIP Support\n\n💰 ${PREMIUM_PRICE}/month\n\n📞 {ADMIN_USERNAME}")

@bot.message_handler(func=lambda m: True, content_types=['text'])
def handle(msg):
    uid = msg.from_user.id
    txt = msg.text
    l = db.lang(uid)
    
    if txt.startswith('/'): return
    
    u = db.user(uid)
    if u.get('banned'): send(msg, "🚫 Banned!"); return
    if not ok(uid): send(msg, "⚠️ Limit reached! /premium"); return
    
    # SUPER FAST: Try brain first
    resp, speed = brain.think(txt, l)
    if resp:
        db.inc(uid); db.log(uid, 'instant', speed)
        send(msg, resp)
        return
    
    # Code detection
    is_code = any(k in txt for k in ['def ','class ','function','import ','#include','console.log','print(','return ','if (','for (','const ','let ','var '])
    if sum(1 for c in txt if c in '{}();=<>[]') > len(txt)*0.03: is_code = True
    
    # SUPER AI
    if is_code:
        sys = f"Review code in {'Pashto' if l=='ps' else 'English'}. Be expert."
        msg_txt = f"Review:\n{txt}"
    else:
        sys = f"You are SUPER AI. Respond in {'Pashto' if l=='ps' else 'English'}. Be brilliant, accurate, helpful."
        msg_txt = txt
    
    start = time.time()
    resp = super_ai([{'role':'system','content':sys},{'role':'user','content':msg_txt}], l)
    speed = time.time() - start
    
    if resp:
        db.inc(uid); db.log(uid, 'ai', speed)
        send(msg, resp)
    else:
        send(msg, {'en':'❌ Try again!','ps':'❌ بیا هڅه وکړئ!','fa':'❌ دوباره تلاش کنید!'}.get(l, '❌ Try again!'))

# ═══════════════ RUN ═══════════════
def run():
    logger.info("🧠 SUPER AI BOT IS ALIVE! IQ: 10000+")
    while True:
        try: bot.infinity_polling(timeout=60, long_polling_timeout=30)
        except Exception as e: logger.error(f"Crash: {e}"); time.sleep(5)

if __name__ == '__main__':
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE": logger.error("SET BOT TOKEN!"); sys.exit(1)
    run()
