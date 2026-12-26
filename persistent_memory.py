
import re
import time
import memory
from contextlib import closing

_pending = None

def category(text):
    s=text.casefold()
    if re.search(r'\b(prefer|like|favorite|favourite|love)\b',s): return 'preference'
    if re.search(r'\b(goal|priority|aim|want to)\b',s): return 'goal'
    if re.search(r'\b(project|yahuro|building)\b',s): return 'project'
    return 'personal fact'

def key(text): return ' '.join(text.casefold().split()).rstrip('.!?')

def initialize():
    with closing(memory.connect()) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS memory_categories (memory_id INTEGER PRIMARY KEY, category TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS conversation_history (id INTEGER PRIMARY KEY, question TEXT NOT NULL, answer TEXT NOT NULL)')
        for mid, text in db.execute('SELECT id,content FROM memory').fetchall():
            db.execute('INSERT OR IGNORE INTO memory_categories VALUES (?,?)',(mid,category(text)))

def save(text):
    text=text.strip()
    if not text or len(text)>2000: return 'Please provide a shorter memory, sir.'
    with closing(memory.connect()) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if any(key(t)==key(text) for (t,) in db.execute('SELECT content FROM memory')): return 'That memory already exists, sir.'
        mid=db.execute('INSERT INTO memory(content) VALUES (?)',(text,)).lastrowid
        db.execute('INSERT INTO memory_categories VALUES (?,?)',(mid,category(text)))
    return f'Memory {mid} saved as {category(text)}, sir.'

def record(question,answer):
    if not answer.strip(): return
    with closing(memory.connect()) as db, db:
        db.execute('INSERT INTO conversation_history(question,answer) VALUES (?,?)',(question[:2000],answer[:4000]))
        db.execute('DELETE FROM conversation_history WHERE id NOT IN (SELECT id FROM conversation_history ORDER BY id DESC LIMIT 30)')

def history():
    with closing(memory.connect()) as db, db:
        rows=db.execute('SELECT question,answer FROM conversation_history ORDER BY id DESC LIMIT 3').fetchall()
    return [m for q,a in reversed(rows) for m in ({'role':'user','content':q},{'role':'assistant','content':a})]

def handle(command):
    global _pending
    s=re.sub(r'^(?:(?:please|now|okay|can you|could you)\s+)+','',command.strip(),flags=re.I).rstrip('.!?')
    low=s.casefold()
    if _pending and time.monotonic()>_pending[1]: _pending=None
    if low=='cancel forget':
        _pending=None
        return 'Memory deletion cancelled, sir.'
    m=re.fullmatch(r'confirm forget memory (\d+)',low)
    if m:
        mid=int(m[1])
        if not _pending or _pending[0]!=mid: return 'No matching deletion is pending, sir.'
        _pending=None
        with closing(memory.connect()) as db, db:
            n=db.execute('DELETE FROM memory WHERE id=?',(mid,)).rowcount
            db.execute('DELETE FROM memory_categories WHERE memory_id=?',(mid,))
        return 'Saved memory deleted, sir. History and backups are unchanged.' if n else 'Memory not found, sir.'
    m=re.fullmatch(r'forget memory (\d+)',low)
    if m:
        mid=int(m[1])
        with closing(memory.connect()) as db, db: row=db.execute('SELECT content FROM memory WHERE id=?',(mid,)).fetchone()
        if not row: return 'Memory not found, sir.'
        _pending=(mid,time.monotonic()+30)
        return f'Say confirm forget memory {mid} within thirty seconds, sir.'
    m=re.fullmatch(r'(?:edit|update) memory (\d+) to (.+)',s,re.I)
    if m:
        mid,text=int(m[1]),m[2].strip()
        if len(text)>2000: return 'Please shorten that memory, sir.'
        with closing(memory.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if any(i!=mid and key(t)==key(text) for i,t in db.execute('SELECT id,content FROM memory')): return 'That memory already exists, sir.'
            if not db.execute('UPDATE memory SET content=? WHERE id=?',(text,mid)).rowcount: return 'Memory not found, sir.'
            db.execute('INSERT OR REPLACE INTO memory_categories VALUES (?,?)',(mid,category(text)))
        return f'Memory {mid} updated, sir.'
    m=re.fullmatch(r'remember(?: that)? (.+)',s,re.I)
    if m: return save(m[1])
    page_match = re.fullmatch(r'(.+?) page (\d+)', low)
    base_low, page = (page_match[1], int(page_match[2])) if page_match else (low, 1)
    if base_low in ('show memories','show my memories','list memories','what do you remember about me','what are my current priorities','show my preferences','show my goals','show my projects') or base_low.startswith('find memory '):
        if page < 1:
            return 'Please ask for page one or higher, sir.'
        with closing(memory.connect()) as db, db: rows=db.execute('SELECT m.id,m.content,c.category FROM memory m LEFT JOIN memory_categories c ON m.id=c.memory_id ORDER BY m.id DESC').fetchall()
        filt={'what are my current priorities':'goal','show my goals':'goal','show my preferences':'preference','show my projects':'project'}.get(base_low)
        if filt: rows=[r for r in rows if (r[2] or category(r[1]))==filt]
        if base_low.startswith('find memory '): rows=[r for r in rows if base_low[12:].strip() in r[1].casefold()]
        if not rows: return 'No matching saved memories, sir.'
        page_size = 8
        pages = (len(rows) + page_size - 1) // page_size
        if page > pages:
            return f'There are only {pages} page(s) of matching memories, sir.'
        chunk = rows[(page - 1) * page_size: page * page_size]
        result = 'Saved memories: ' + '; '.join(f'{i}: {t[:180]}' for i,t,c in chunk)
        result += f'. Page {page} of {pages} ({len(rows)} total).'
        if page < pages:
            result += f' Say "{base_low} page {page + 1}" for more.'
        return result
    if low.startswith(('forget ','confirm forget ','edit memory','update memory')): return 'Use a memory ID, sir. Say show memories to find it.'
    return None

initialize()
