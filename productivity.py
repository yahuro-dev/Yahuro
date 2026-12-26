
import ast
import math
import datetime as dt
import operator
import re
import sqlite3
import threading
import time
import urllib.parse
import webbrowser
from contextlib import closing
from pathlib import Path

DB = Path(__file__).with_name('yahuro_memory.db')

def connect():
    return sqlite3.connect(DB, timeout=10)

KINDS = ('reminder', 'timer', 'alarm')

def initialize():
    with closing(connect()) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS productivity_reminders (id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL, due REAL NOT NULL, daily INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, kind TEXT NOT NULL DEFAULT \'reminder\')')
        columns = {row[1] for row in db.execute('PRAGMA table_info(productivity_reminders)')}
        if 'kind' not in columns:
            db.execute("ALTER TABLE productivity_reminders ADD COLUMN kind TEXT NOT NULL DEFAULT 'reminder'")
            db.execute("UPDATE productivity_reminders SET kind='timer' WHERE label='Timer complete'")
            db.execute("UPDATE productivity_reminders SET kind='alarm' WHERE label='Alarm'")

def add(label, due, daily=False, kind='reminder'):
    if kind not in KINDS:
        raise ValueError('unknown reminder kind')
    initialize()
    with closing(connect()) as db, db:
        cur = db.execute('INSERT INTO productivity_reminders(label,due,daily,kind) VALUES (?,?,?,?)', (label,due.timestamp(),int(daily),kind))
        ident = cur.lastrowid
    return f'{kind.capitalize()} {ident} set for {due:%I:%M %p on %d %B}, sir.'

def clock_time(text):
    m = re.fullmatch(r'(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)', text.strip(), re.I)
    if not m: return None
    h, minute = int(m[1]), int(m[2] or 0)
    if not 1 <= h <= 12 or not 0 <= minute <= 59: return None
    h = h % 12 + (12 if m[3].lower().startswith('p') else 0)
    now = dt.datetime.now()
    due = now.replace(hour=h,minute=minute,second=0,microsecond=0)
    return due if due > now else due + dt.timedelta(days=1)

def duration(text):
    m = re.fullmatch(r'(\d{1,4})\s*(seconds?|minutes?|hours?)',text.strip())
    if not m: return None
    seconds = int(m[1]) * (3600 if m[2].startswith('hour') else 60 if m[2].startswith('minute') else 1)
    return dt.timedelta(seconds=seconds) if 0 < seconds <= 86400*7 else None

OPS = {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod}
def calculate(text):
    for a,b in [('multiplied by','*'),('divided by','/'),('times','*'),('plus','+'),('minus','-')]: text=text.replace(a,b)
    if len(text)>100: raise ValueError('Expression too long')
    tree=ast.parse(text.strip(),mode='eval')
    if sum(1 for _ in ast.walk(tree))>50: raise ValueError('Expression too complex')
    def evaluate(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float) and math.isfinite(n.value) and abs(n.value)<=1e12: return n.value
        if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub): return (-1 if isinstance(n.op,ast.USub) else 1)*evaluate(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            value=OPS[type(n.op)](evaluate(n.left),evaluate(n.right))
            if not math.isfinite(value) or abs(value)>1e15: raise ValueError('Result too large')
            return value
        raise ValueError('Unsupported operation')
    return evaluate(tree.body)

def handle(command):
    s=' '.join(command.lower().strip().rstrip('?!.,').split())
    s=re.sub(r'^(?:(?:hey yahuro|yahuro|please|can you|could you|would you)\s+)+','',s)
    s=re.sub(r'\s+please$','',s)
    if s in ('show my reminders','read my reminders','show reminders','list reminders','show my alarms','show my timers'):
        with closing(connect()) as db:
            initialize()
            rows=db.execute('SELECT id,label,due,daily,kind FROM productivity_reminders WHERE active=1 ORDER BY due').fetchall()
        return '; '.join(f'{i} ({kind}): {label}, {dt.datetime.fromtimestamp(due):%d %b %I:%M %p}'+(' daily' if daily else '') for i,label,due,daily,kind in rows) or 'No active reminders, sir.'
    m=re.fullmatch(r'cancel (reminder|timer|alarm) (\d+)',s)
    if m:
        initialize()
        with closing(connect()) as db,db:
            count=db.execute('UPDATE productivity_reminders SET active=0 WHERE id=? AND active=1 AND kind=?',(int(m[2]),m[1])).rowcount
        return 'Cancelled, sir.' if count else f'Active {m[1]} {m[2]} not found, sir.'
    m=re.fullmatch(r'set (?:a )?timer for\s+(.+)',s) if s.startswith('set ') else re.fullmatch(r'start (?:a )?(.+?) study session',s)
    if m and (s.startswith('set ') or s.endswith('study session')):
        d=duration(m[1]); return add('Study session complete' if s.endswith('study session') else 'Timer complete',dt.datetime.now()+d,kind='timer') if d else 'Specify a duration in seconds, minutes or hours, sir.'
    m=re.fullmatch(r'set (?:an )?alarm (?:for|at) (.+)',s)
    if m:
        due=clock_time(m[1]); return add('Alarm',due,kind='alarm') if due else 'Specify a time with AM or PM, sir.'
    m=re.fullmatch(r'remind me to (.+?) (every day at|daily at|at|in) (.+)',s)
    if m:
        label,kind,arg=m.groups()
        if kind=='in':
            d=duration(arg); due=dt.datetime.now()+d if d else None
        else: due=clock_time(arg)
        return add(label,due,kind in ('every day at','daily at'),kind='reminder') if due else 'Specify a valid time or duration, sir.'
    m=re.fullmatch(r'search (google|youtube)(?: for)? (.+)',s)
    if m:
        base='https://www.google.com/search?q=' if m[1]=='google' else 'https://www.youtube.com/results?search_query='
        ok=webbrowser.open(base+urllib.parse.quote_plus(m[2]))
        return 'Search sent to your browser, sir.' if ok else 'I could not launch the browser, sir.'
    if s.startswith('calculate '):
        try: return f'The answer is {calculate(s[10:]):.12g}, sir.'
        except (ValueError,ArithmeticError,SyntaxError,TypeError): return 'I could not calculate that expression, sir.'
    return None

_started=False
_speak=None

def start(speak):
    global _started, _speak
    _speak = speak
    if _started: return
    initialize()
    retry_after = {}
    def worker():
        while True:
            try:
                initialize()
                with closing(connect()) as db:
                    rows=db.execute('SELECT id,label,due,daily,kind FROM productivity_reminders WHERE active=1 AND due<=? ORDER BY due',(time.time(),)).fetchall()
                for ident,label,due,daily,kind in rows:
                    if retry_after.get(ident, 0) > time.monotonic():
                        continue
                    # Deliver first: marking inactive/advancing before speaking
                    # silently loses the reminder if speech fails.
                    try:
                        if _speak('Reminder, sir. '+label) is False:
                            raise RuntimeError('speech not delivered')
                    except Exception as e:
                        print('[Productivity delivery error]', e, flush=True)
                        retry_after[ident] = time.monotonic() + 60
                        continue
                    retry_after.pop(ident, None)
                    with closing(connect()) as db,db:
                        if daily:
                            nxt=dt.datetime.fromtimestamp(due)
                            while nxt.timestamp()<=time.time(): nxt+=dt.timedelta(days=1)
                            db.execute('UPDATE productivity_reminders SET due=? WHERE id=? AND active=1 AND due=?',(nxt.timestamp(),ident,due))
                        else:
                            db.execute('UPDATE productivity_reminders SET active=0 WHERE id=? AND active=1 AND due=?',(ident,due))
            except Exception as e: print('[Productivity error]',e,flush=True)
            time.sleep(1)
    threading.Thread(target=worker,daemon=True,name='reminders').start()
    _started=True


# --- Flexible productivity commands v2 ---
_original_handle = handle
_pending_clock = None

def duration(text):
    text = text.lower().strip().replace('-', ' ')
    m = re.fullmatch(r'(.+?)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)', text)
    if not m: return None
    raw, unit = m.groups()
    from unified_router import number
    n = int(raw) if raw.isdigit() and len(raw) <= 5 else number(raw)
    if n is None: return None
    seconds = n * (3600 if unit.startswith(('hour','hr')) else 60 if unit.startswith('min') else 1)
    return dt.timedelta(seconds=seconds) if 0 < seconds <= 604800 else None

def handle(command):
    global _pending_clock
    s = ' '.join(command.lower().strip().rstrip('?!.,').split())
    s = re.sub(r'^(?:(?:hey yahuro|yahuro|please|can you|could you|would you)\s+)+', '', s)
    s = re.sub(r'\s+please$', '', s)
    s = re.sub(r'^(set|start|star|create) the (timer|alarm|reminder)\b', r'\1 a \2', s)
    s = re.sub(r'^(set|start) a alarm\b', r'\1 an alarm', s)
    command = s
    if _pending_clock:
        label, clock, daily, expiry = _pending_clock
        _pending_clock = None
        if time.monotonic() < expiry and re.fullmatch(r'[ap]\.?\s*m\.?', s):
            due = clock_time(clock + ' ' + s.replace(' ', ''))
            return add(label, due, daily, kind='alarm' if label == 'Alarm' else 'reminder') if due else 'Invalid alarm time, sir.'
        if s in ('cancel','never mind','forget it'): return 'Cancelled, sir.'
    if s == 'start': return 'What would you like me to start, sir?'
    m = re.fullmatch(r'(?:(?:set|start|star|create)\s+)?(?:a\s+)?timer(?:\s+(?:for|of))?\s+(.+)', s)
    if not m:
        m = re.fullmatch(r'(?:(?:set|start|star|create)\s+)?(?:a\s+)?(.+?)\s+timer', s)
    if m and not re.match(r'^(?:cancel|stop|show|list|read|check|delete|how|what)\b', s):
        d = duration(m[1])
        if d:
            return add('Timer complete', dt.datetime.now()+d, kind='timer')
        return 'Specify a timer duration in seconds, minutes or hours, sir.'
    m = re.fullmatch(r'(?:cancel|stop|delete) (?:my )?(timer|alarm|reminder)', s)
    if m:
        initialize()
        with closing(connect()) as db, db:
            row = db.execute('SELECT id FROM productivity_reminders WHERE active=1 AND kind=? ORDER BY id DESC LIMIT 1', (m[1],)).fetchone()
            if not row: return f'No active {m[1]}, sir.'
            db.execute('UPDATE productivity_reminders SET active=0 WHERE id=? AND kind=?',(row[0], m[1]))
        return f'Latest {m[1]} cancelled, sir.'
    if s in ('time remaining','how much time is left','how much time is remaining','timer status','check timer','how much time is left on my timer'):
        with closing(connect()) as db:
            initialize()
            row = db.execute("SELECT due FROM productivity_reminders WHERE active=1 AND kind='timer' ORDER BY due LIMIT 1").fetchone()
        if not row: return 'No active timer, sir.'
        seconds = max(0, int(row[0]-time.time()+0.999))
        return f'{seconds//3600} hours, {(seconds%3600)//60} minutes and {seconds%60} seconds until the next timer, sir.'
    m = re.fullmatch(r'(?:set|start) (?:an )?alarm (?:for|at) (\d{1,2}(?::\d{2})?)', s)
    if m:
        _pending_clock = ('Alarm', m[1], False, time.monotonic()+45)
        return 'AM or PM, sir?'
    m = re.fullmatch(r'remind me to (.+?) (every day at|daily at|at) (\d{1,2}(?::\d{2})?)', s)
    if m:
        _pending_clock = (m[1], m[3], m[2]!='at', time.monotonic()+45)
        return 'AM or PM, sir?'
    result = _original_handle(command)
    if result is not None: return result
    if re.match(r'^(?:(?:set|start|star|create|cancel|stop|delete|show|list|check)\b.*\b(?:timer|alarm|reminder|study session)s?\b|timer\b|alarm\b|remind me\b)', s):
        return 'I could not interpret that productivity command, sir. No action was taken.'
    return None
