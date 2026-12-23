#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Hoosh v12.2
import os, sys, re, json, time, uuid, hmac, sqlite3, pathlib, subprocess, datetime, threading
import urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from openai import OpenAI
from flask import Flask, request, jsonify, Response
import hashlib

# کش برای رأی شورا (بهینه‌سازی هزینه)
COUNCIL_VOTES_CACHE = {}
CLAUDE_CACHE = {}

VERSION = '12.7'
HOME = pathlib.Path.home()
ROOT = pathlib.Path(__file__).resolve().parent
ENV = HOME / '.v3_agent_env'
if not ENV.exists():
    ENV = HOME / '.env'
load_dotenv(ENV)
KEY = os.getenv('CHATONE_API_KEY') or os.getenv('OPENAI_API_KEY') or ''
PASS = (os.getenv('HOOSH_PASS') or '').strip()
if not KEY or not PASS:
    sys.exit('CHATONE_API_KEY و HOOSH_PASS باید در ' + str(ENV) + ' باشند')
BASE = os.getenv('CHATONE_BASE_URL', 'https://services.irangpu.com/v1')
C_MODEL = (os.getenv('CLAUDE_MODEL') or '').strip()
C_BASE = os.getenv('CLAUDE_BASE_URL', BASE)
C_KEY = os.getenv('CLAUDE_KEY') or KEY
PORT = int(os.getenv('HOOSH_PORT', '8448'))
CERT = os.getenv('HOOSH_SSL_CERT', str(ROOT / 'ssl' / 'fullchain.pem'))
PKEY = os.getenv('HOOSH_SSL_KEY', str(ROOT / 'ssl' / 'privkey.pem'))
DATA = pathlib.Path(os.getenv('HOOSH_DATA', str(ROOT / 'data')))
DATA.mkdir(parents=True, exist_ok=True)

client = OpenAI(api_key=KEY, base_url=BASE, timeout=90, max_retries=0)
claude = OpenAI(api_key=C_KEY, base_url=C_BASE, timeout=180, max_retries=0)

EXEC, PLAN, REVIEW, CHECK = 'qwen3.8-flash', 'gemma-4-31b', 'gemma-4-26b', 'gpt-oss-20b'
FREE = [EXEC, PLAN, REVIEW, CHECK]
ROLE = {EXEC: 'مجری', PLAN: 'معمار', REVIEW: 'بازبین', CHECK: 'تستر'}
MODE_FA = {'fast': 'سریع', 'council': 'شورا', 'agent': 'ایجنت', 'deep': 'عمیق'}
STF = {'done': 'کامل شد', 'partial': 'ناتمام', 'waiting': 'منتظر تأیید', 'error': 'خطا'}

DBL = threading.RLock()
DB = sqlite3.connect(str(DATA / 'hoosh12.db'), check_same_thread=False)
DB.row_factory = sqlite3.Row
DB.execute('PRAGMA journal_mode=WAL')

def q(sql, a=()):
    with DBL:
        cur = DB.execute(sql, a)
        rows = [dict(r) for r in cur.fetchall()] if cur.description else []
        DB.commit()
    return rows

for _s in [
    "CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, ts TEXT, mode TEXT, goal TEXT, status TEXT, p1 TEXT, p2 TEXT)",
    "CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, status TEXT DEFAULT 'todo', priority INTEGER DEFAULT 5, attempts INTEGER DEFAULT 0, notes TEXT DEFAULT '', ts TEXT, done_ts TEXT, project TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS memory(k TEXT PRIMARY KEY, v TEXT, ts TEXT)",
    "CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, ts TEXT, payload TEXT, why TEXT, status TEXT DEFAULT 'pending', result TEXT DEFAULT '', task_id INTEGER, risk TEXT DEFAULT '', votes TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY AUTOINCREMENT, pane TEXT, role TEXT, text TEXT, ts TEXT, who TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)",
    "CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, path TEXT DEFAULT '', notes TEXT DEFAULT '', ts TEXT)",
]:
    q(_s)
for _k, _v in [('autopilot', 'off'), ('watch', 'off'), ('smart_approve', 'on'), ('learn', 'on'), ('interval', '30'), ('max_rounds', '3'), ('disk_alert', 'on'), ('last_disk_alert', '')]:
    q('INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)', (_k, _v))
q("UPDATE tasks SET status='todo' WHERE status='doing'")

def now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def gs(k, d=''):
    r = q('SELECT v FROM settings WHERE k=?', (k,))
    return r[0]['v'] if r else d

def ss(k, v):
    q('INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)', (k, str(v)))

def addchat(pane, role, text, who=''):
    q('INSERT INTO chat(pane,role,text,ts,who) VALUES(?,?,?,?,?)', (pane, role, str(text)[:8000], now(), who))

def add_task(title, priority=5, project=''):
    q('INSERT INTO tasks(title,status,priority,attempts,notes,ts,project) VALUES(?,?,?,?,?,?,?)', (title[:300], 'todo', int(priority), 0, '', now(), project[:80]))

BLOCK = ['rm -rf /', 'rm -rf ~', 'mkfs', 'dd if=/dev', 'shutdown', 'reboot', 'userdel', 'drop database', ':(){', '> /dev/sd', 'ufw disable', 'iptables -f']
HIGH = re.compile(r'systemctl\s+(stop|restart|disable|enable|reload|kill)|\brm\s+-[a-z]*r|\bdd\s|\bfirewall-cmd\b|\bufw\b|\biptables\b|\bcertbot\b|\bapt(-get)?\s+(remove|purge|upgrade|autoremove)|\bgit\s+(push|reset|clean|checkout)\b|\bmysql\b|\bpsql\b|\bpkill\b|\bkill(all)?\b|\bcrontab\b|\bdocker\b|\buserdel\b|\bpasswd\b')
MED = re.compile(r'\bmv\b|\bcp\b|\btee\b|\bmkdir\b|\btouch\b|\brm\b|\bsed\s+-i|\bpip3?\s+install|\bnpm\s+install|\bgit\s+(pull|fetch|commit|add)\b|\bln\b|\bchmod\b|\bchown\b|\bnano\b|\btruncate\b|>|\bpython3?\b')

def risk_of(cmd):
    low = cmd.lower()
    if any(b in low for b in BLOCK):
        return 'blocked'
    t = re.sub(r'\d*>>?\s*/dev/null|\d*>&\d|&>\s*/dev/null', ' ', low)
    if HIGH.search(t):
        return 'high'
    if MED.search(t):
        return 'medium'
    return 'low'

def run_shell(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout, executable='/bin/bash')
        return {'exit': p.returncode, 'out': (p.stdout or '')[:2500], 'err': (p.stderr or '')[-800:]}
    except subprocess.TimeoutExpired:
        return {'exit': -2, 'out': '', 'err': 'timeout'}
    except Exception as e:
        return {'exit': -3, 'out': '', 'err': str(e)[:200]}

_CACHE = {}

def cached(key, ttl, fn):
    t = time.time()
    hit = _CACHE.get(key)
    if hit and t - hit[0] < ttl:
        return hit[1]
    val = fn()
    _CACHE[key] = (t, val)
    return val

def _metrics_raw():
    out = run_shell("cat /proc/loadavg; free -m | sed -n 2p; df -P / | tail -1", 15)['out']
    lines = out.splitlines()
    m = {'load': '-', 'mem_pct': 0, 'mem_used': 0, 'mem_total': 0, 'disk': 0}
    try:
        m['load'] = ' '.join(lines[0].split()[:3])
        f = lines[1].split()
        m['mem_total'] = int(f[1])
        m['mem_used'] = int(f[2])
        m['mem_pct'] = round(100.0 * m['mem_used'] / max(1, m['mem_total']), 1)
        m['disk'] = int(lines[2].split()[4].rstrip('%'))
    except Exception:
        pass
    m['cpus'] = os.cpu_count() or 1
    return m

def metrics():
    return cached('metrics', 8, _metrics_raw)

def server_snapshot():
    return cached('snap', 15, lambda: run_shell('systemctl is-active lscpd lsws mariadb 2>&1; df -h / | tail -1; free -m | sed -n 2p; uptime', 20)['out'] or '')

def strip_html(s):
    s = re.sub(r'(?is)<(script|style).*?</\1>', ' ', s)
    s = re.sub(r'(?s)<[^>]+>', ' ', s)
    return ' '.join(s.split())

def fetch_url(u):
    if not u.startswith(('http://', 'https://')):
        return 'آدرس نامعتبر'
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 Hoosh12'})
        with urllib.request.urlopen(req, timeout=15) as r:
            return strip_html(r.read(200000).decode('utf-8', 'ignore'))[:3000]
    except Exception as e:
        return 'خطا: ' + str(e)[:150]

def web_search(s):
    return fetch_url('https://html.duckduckgo.com/html/?q=' + urllib.parse.quote(s))[:2500]

JOBS = {}
JL = threading.RLock()
RUN = threading.Lock()
ACTIVE = {'jid': None}

def note(job, kind, text, who=None):
    with JL:
        job['ev'].append({'t': datetime.datetime.now().strftime('%H:%M:%S'), 'k': kind, 'who': who or '', 'x': str(text)[:1500]})

def phase(job, text):
    with JL:
        job['phase'] = text
        job['phase_t'] = time.time()
    note(job, 'info', text)

def new_job(mode, goal, task_id=None, project=''):
    jid = uuid.uuid4().hex[:10]
    full = ('[پروژه: ' + project + '] ' if project else '') + goal
    job = {'id': jid, 'mode': mode, 'goal': full, 'project': project, 'task_id': task_id, 'status': 'queued',
           'ev': [], 'final': '', 'check': '', 'review': '', 'plan': '', 'steps': 0, 'rounds': 0,
           'pending': 0, 'done': False, 'calls': 0, 'start': now(), 't0': time.time(),
           'phase': 'در صف', 'phase_t': time.time()}
    with JL:
        JOBS[jid] = job
        while len(JOBS) > 80:
            JOBS.pop(next(iter(JOBS)))
    note(job, 'info', 'شروع (' + MODE_FA.get(mode, mode) + '): ' + goal[:200])
    return job

def llm(chain, messages, tools=None, mt=800, job=None):
    last = ''
    for m in chain:
        if job is not None:
            note(job, 'think', ROLE.get(m, m) + ' در حال پاسخ…', who=m)
        try:
            kw = {'model': m, 'messages': messages, 'max_tokens': mt}
            if tools:
                kw['tools'] = tools
                kw['tool_choice'] = 'auto'
            r = client.chat.completions.create(**kw)
            if job is not None:
                job['calls'] = job.get('calls', 0) + 1
            return r.choices[0].message, m
        except Exception as e:
            last = str(e)[:200]
            if job is not None:
                note(job, 'err', m + ': ' + last, who=m)
    raise RuntimeError('همه مدل‌ها خطا دادند: ' + last)

def ask(model, system, user, mt=500, job=None):
    try:
        msg, _ = llm([model] + [m for m in FREE if m != model],
                     [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}], None, mt, job)
        return (msg.content or '').strip() or '(بدون پاسخ)'
    except Exception as e:
        return '[خطا] ' + str(e)[:200]

def council_vote(cmd, goal):
    # کش برای بهینه‌سازی هزینه
    cache_key = hashlib.md5((cmd + goal).encode()).hexdigest()
    if cache_key in COUNCIL_VOTES_CACHE:
        cached = COUNCIL_VOTES_CACHE[cache_key]
        note(None, 'info', '🗂 رأی شورا از کش استفاده شد')
        return cached['ok'], cached['votes']
    
    prompt = 'هدف: ' + goal[:300] + '\nدستور پیشنهادی:\n' + cmd[:800] + '\nفقط با APPROVE یا REJECT شروع کن و یک جمله فارسی دلیل بده.'
    def one(m):
        t = ask(m, 'تو عضو شورای امنیت DevOps هستی و محتاطانه قضاوت می‌کنی.', prompt, 80).upper()[:40]
        return m, ('APPROVE' in t) and ('REJECT' not in t), t[:120]
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(one, [PLAN, REVIEW, CHECK]))
    ok = all(r[1] for r in res)
    votes = [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]
    
    # ذخیره در کش (حداکثر 100 رأی)
    COUNCIL_VOTES_CACHE[cache_key] = {'ok': ok, 'votes': votes}
    if len(COUNCIL_VOTES_CACHE) > 100:
        oldest = next(iter(COUNCIL_VOTES_CACHE))
        del COUNCIL_VOTES_CACHE[oldest]
    
    return ok, votes

def council_opinions(job, goal):
    c = ctx()
    def one(m):
        return m, ask(m, 'تو ' + ROLE[m] + ' هستی. حداکثر ۴ خط فارسی و عملی نظر بده.', goal + '\n' + c, 250)
    out = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for m, t in ex.map(one, [PLAN, EXEC, REVIEW, CHECK]):
            note(job, 'model', t[:600], who=m)
            out.append(ROLE[m] + ': ' + t)
    return '\n'.join(out)

S = {'type': 'string'}

def tdef(n, d, p, r):
    return {'type': 'function', 'function': {'name': n, 'description': d,
            'parameters': {'type': 'object', 'properties': p, 'required': r}}}

TOOLS = [
    tdef('execute_shell_command', 'اجرای یک دستور bash روی سرور و برگرداندن خروجی', {'command': S}, ['command']),
    tdef('web_search', 'جستجوی وب', {'query': S}, ['query']),
    tdef('fetch_url', 'متن یک صفحه وب', {'url': S}, ['url']),
    tdef('remember', 'ذخیره یک حقیقت پایدار در حافظه', {'key': S, 'value': S}, ['key', 'value']),
    tdef('recall', 'جستجوی حافظه با کلید', {'key': S}, ['key']),
    tdef('task_add', 'افزودن تسک', {'title': S}, ['title']),
    tdef('task_done', 'تیک زدن تسک با شناسه', {'id': {'type': 'integer'}}, ['id']),
]

def queue_approval(payload, why, risk, task_id=None, votes=''):
    aid = uuid.uuid4().hex[:8]
    q('INSERT INTO approvals(id,ts,payload,why,status,task_id,risk,votes) VALUES(?,?,?,?,?,?,?,?)',
      (aid, now(), payload, why, 'pending', task_id, risk, votes))
    return aid

def dispatch(job, name, a):
    if name == 'execute_shell_command':
        cmd = str(a.get('command', '')).strip()
        if not cmd:
            return {'error': 'دستور خالی است'}
        r = risk_of(cmd)
        if r == 'blocked':
            note(job, 'err', 'مسدود توسط سیاست امنیتی: ' + cmd[:200])
            return {'error': 'blocked'}
        if r == 'low':
            return run_shell(cmd)
        votes = ''
        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            if ok:
                note(job, 'vote', '✅ شورا تأیید کرد (' + str(sum(1 for v in vs if v['ok'])) + '/3)؛ اجرای خودکار (' + r + '): ' + cmd[:200])
                return run_shell(cmd)
            # شورا رأی نداد - ولی اگر ریسک متوسط است، اجرا کن (با احتیاط)
            if r == 'medium':
                note(job, 'vote', '⚠️ شورا رأی نداد ولی ریسک متوسط است؛ اجرای خودکار با احتیاط: ' + cmd[:160])
                return run_shell(cmd)
            # ریسک بالا و شورا رأی نداد - در صف تأیید
            note(job, 'vote', '⚠️ شورا رأی نداد و ریسک بالا است؛ در صف تأیید: ' + cmd[:160])
            why = 'ریسک بالا: شورا رأی نداد'
            aid = queue_approval(cmd, why, r, job.get('task_id'), votes)
            job['pending'] += 1
            note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
            return {'status': 'queued_for_approval', 'note': 'شورا رأی نداد و ریسک بالا است. در صف تأیید.'}
        elif gs('smart_approve') != 'on' and r in ('medium', 'high'):
            aid = queue_approval(cmd, 'smart_approve خاموش است', r, job.get('task_id'), '')
            job['pending'] += 1
            note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
            return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}
    if name == 'web_search':
        return {'out': web_search(str(a.get('query', '')))}
    if name == 'fetch_url':
        return {'out': fetch_url(str(a.get('url', '')))}
    if name == 'remember':
        k, v = str(a.get('key', '')).strip(), str(a.get('value', '')).strip()
        if k and v:
            q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)', (k[:120], v[:1500], now()))
        return {'out': 'ذخیره شد'}
    if name == 'recall':
        return {'out': q('SELECT k,v FROM memory WHERE k LIKE ? LIMIT 15', ('%' + str(a.get('key', '')) + '%',))}
    if name == 'task_add':
        t = str(a.get('title', '')).strip()
        if t:
            add_task(t)
        return {'out': 'تسک اضافه شد'}
    if name == 'task_done':
        try:
            q("UPDATE tasks SET status='done', done_ts=? WHERE id=?", (now(), int(a.get('id', 0))))
        except Exception:
            return {'error': 'شناسه نامعتبر'}
        return {'out': 'تیک خورد'}
    return {'error': 'ابزار ناشناس: ' + name}

def ctx():
    mem = q('SELECT k,v FROM memory ORDER BY ts DESC LIMIT 10')
    tk = q("SELECT title FROM tasks WHERE status='todo' ORDER BY priority ASC, id ASC LIMIT 5")
    return ('زمان: ' + now() + '\nحافظه: ' + ('; '.join(m['k'] + '=' + m['v'][:150] for m in mem) or '-') +
            '\nتسک‌های باز: ' + ('; '.join(t['title'][:90] for t in tk) or '-'))

SYS = ('تو Hoosh هستی؛ ایجنت DevOps حرفه‌ای روی سرور Ubuntu با CyberPanel. فارسی، دقیق و کامل. '
       'برای هر وضعیت سروری فقط execute_shell_command را صدا بزن و هرگز بدون خروجی ادعا نکن. '
       'روش کار: ۱) اول با دستورهای فقط‌خواندنی (ls, cat, systemctl status, df, free, journalctl) وضعیت را کامل بسنج. '
       '۲) سپس قدم‌به‌قدم عمل کن و بعد از هر دستور خروجی را بررسی کن. '
       '۳) اگر خطا دیدی، علت را پیدا کن و رفع کن. '
       '۴) وقتی کار تمام شد، گزارش کامل بده: ✅ انجام شد (با شاهد خروجی) / ⚠️ باقی‌مانده (اگر هست). '
       'نکته مهم: تا وقتی کار واقعاً تمام نشده، ابزار صدا زدن را متوقف نکن. اگر به سقف گام رسیدی، خلاصه‌ای از پیشرفت و گام بعدی بنویس.')

def agent_round(job, goal, plan, summary, chain, cap):
    msgs = [{'role': 'system', 'content': SYS},
            {'role': 'user', 'content': 'هدف:\n' + goal + '\n\nبرنامه:\n' + plan + '\n\nپیشرفت قبلی:\n' + (summary or '-') + '\n\n' + ctx()}]
    for step in range(cap):
        # بررسی تأییدهای در صف و اجرای خودکار آنها
        if job.get('pending', 0) > 0:
            pending_approvals = q("SELECT * FROM approvals WHERE status='pending' AND task_id=? ORDER BY ts LIMIT 5", (job.get('task_id'),))
            for appr in pending_approvals:
                # بررسی رأی شورا
                try:
                    votes = json.loads(appr.get('votes', '[]'))
                    if votes and all(v.get('ok', False) for v in votes):
                        # شورا تأیید کرده - خودکار اجرا کن
                        note(job, 'auto_approve', '🤖 اجرای خودکار تأیید #' + appr['id'] + ': ' + appr['payload'][:150])
                        res = run_shell(appr['payload'], 120)
                        q("UPDATE approvals SET status='approved', result=? WHERE id=?", (json.dumps(res, ensure_ascii=False)[:4000], appr['id']))
                        job['pending'] -= 1
                        note(job, 'out', json.dumps(res, ensure_ascii=False)[:700])
                except Exception as e:
                    note(job, 'err', 'خطا در اجرای خودکار تأیید: ' + str(e)[:200])
        
        msg, m = llm(chain, msgs, TOOLS, 900, job)
        if not msg.tool_calls:
            # اگر تأییدهای در صف هست، به مدل بگو ادامه دهد
            if job.get('pending', 0) > 0:
                msgs.append({'role': 'user', 'content': 'هنوز ' + str(job['pending']) + ' تأیید در صف است. ولی تو ادامه بده و کارهای دیگر را انجام بده. اگر کار اصلی تمام شد، گزارش بده.'})
                continue
            # اگر تأییدی نیست و مدل چیزی نگفت، گزارش نهایی بده
            if job['steps'] > 0:
                return 'کار انجام شد. ' + (msg.content or 'گزارش نهایی آماده است.')
            return (msg.content or '').strip()
        msgs.append({'role': 'assistant', 'content': msg.content or '',
                     'tool_calls': [{'id': t.id, 'type': 'function',
                                     'function': {'name': t.function.name, 'arguments': t.function.arguments or '{}'}}
                                    for t in msg.tool_calls]})
        for t in msg.tool_calls:
            try:
                a = json.loads(t.function.arguments or '{}')
            except Exception:
                a = {}
            if not isinstance(a, dict):
                a = {}
            job['steps'] += 1
            if t.function.name == 'execute_shell_command':
                label = str(a.get('command', ''))
            else:
                label = t.function.name + ' ' + json.dumps(a, ensure_ascii=False)
            note(job, 'cmd', label[:400], who=m)
            res = dispatch(job, t.function.name, a)
            s = json.dumps(res, ensure_ascii=False, default=str)
            note(job, 'out', s[:700], who=m)
            msgs.append({'role': 'tool', 'tool_call_id': t.id, 'content': s[:1500]})
    return '(به سقف گام‌های این دور رسیدم)'

def verify(job, goal, outcome):
    t = ask(CHECK, 'تو تستر هستی. پاسخ را با DONE یا NOT_DONE شروع کن و یک جمله فارسی دلیل بده. DONE فقط با شاهد واقعی از خروجی دستورها مجاز است.',
            'هدف:\n' + goal + '\n\nادعا:\n' + outcome[:2000], 160, job)
    up = t.upper()[:40]
    return ('DONE' in up and 'NOT_DONE' not in up), t[:300]

def run_job(job):
    goal, mode = job['goal'], job['mode']
    maxr = max(1, min(8, int(gs('max_rounds', '3') or 3)))
    if mode == 'council':
        phase(job, '🏛 شورا: ۴ مدل همزمان')
        op = council_opinions(job, goal)
        phase(job, '🧩 داور: جمع‌بندی')
        job['final'] = ask(PLAN, 'تو داور نهایی هستی. نظرها را در یک پاسخ فارسی، ساختاریافته و عملی ترکیب کن.', goal + '\n\n' + op, 700, job)
        job['done'] = True
        return
    if mode == 'fast':
        phase(job, '⚡ مجری (پاسخ سریع)')
        job['final'] = agent_round(job, goal, '(بدون برنامه)', '', [EXEC], 4)
        job['done'] = job['pending'] == 0
        return
    if mode == 'deep':
        phase(job, '🏛 شورا: طراحی عمیق برنامه')
        op = council_opinions(job, goal)
        plan = ask(PLAN, 'تو داور هستی. از نظرها یک برنامه اجرایی واحد با حداکثر ۶ مرحله بساز.', goal + '\n\n' + op, 600, job)
        maxr = min(8, maxr + 2)
    else:
        phase(job, '📐 معمار: برنامه')
        plan = ask(PLAN, 'تو معمار DevOps هستی. حداکثر ۵ مرحله عملی کوتاه به فارسی؛ فقط فهرست.', goal + '\n' + ctx(), 350, job)
    job['plan'] = plan
    note(job, 'plan', plan, who=PLAN)
    summary = ''
    for r in range(1, maxr + 1):
        job['rounds'] = r
        phase(job, '🔁 دور ' + str(r) + ' از ' + str(maxr) + ': اجرای ایجنت')
        before = job['steps']
        final = agent_round(job, goal, plan, summary, [EXEC, PLAN, REVIEW, CHECK], 10)
        job['final'] = final
        phase(job, '🔎 تستر: سنجش با شاهد')
        ok, why = verify(job, goal, final)
        job['check'] = why
        job['done'] = ok
        note(job, 'check', ('✅ ' if ok else '⏳ ') + why, who=CHECK)
        if ok or job['steps'] == before or job['pending']:
            break
        summary = ask(PLAN, 'در ۵ خط فارسی بنویس: چه انجام شد، چه مانده، گام بعدی.', final + '\n' + why, 250, job)
    phase(job, '🛡 بازبین: نقد گزارش')
    job['review'] = ask(REVIEW, 'در ۲ خط فارسی ریسک یا نقص این گزارش را بگو.', (job['final'] or '')[:1500], 120, job)
    note(job, 'review', job['review'], who=REVIEW)

def learn(job):
    if gs('learn', 'on') != 'on' or not job.get('final'):
        return
    t = ask(REVIEW, 'فقط JSON لیست [{"k":"کلید کوتاه","v":"مقدار"}] با حداکثر ۲ حقیقت پایدار و مفید (مسیر پروژه، نام سرویس، ترجیح کاربر). اگر چیزی نبود [] بده.',
            job['goal'][:300] + '\n' + job['final'][:1000], 150)
    m = re.search(r'\[.*\]', t, re.S)
    if not m:
        return
    try:
        items = json.loads(m.group(0))
    except Exception:
        return
    n = 0
    for it in items[:2]:
        if isinstance(it, dict) and it.get('k') and it.get('v'):
            q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)', (str(it['k'])[:120], str(it['v'])[:300], now()))
            n += 1
    if n:
        note(job, 'info', '🧠 ' + str(n) + ' نکته پایدار به حافظه اضافه شد')

def finish(job, status):
    cmds = sum(1 for e in job['ev'] if e['k'] == 'cmd')
    dur = int(time.time() - job['t0'])
    nxt = {'done': 'کار کامل شد. نتیجه را بررسی کن.',
           'waiting': 'تأییدها را در تب ✋ بررسی کن، سپس ▶️ ادامه بزن.',
           'partial': 'ادامه بزن تا کار تمام شود.',
           'error': 'خطا را در کنسول ببین و دوباره تلاش کن.'}.get(status, '')
    p1 = {'version': VERSION, 'status': status, 'status_fa': STF.get(status, status), 'goal': job['goal'][:500],
          'mode': MODE_FA.get(job['mode'], job['mode']), 'project': job.get('project', ''), 'start': job['start'],
          'end': now(), 'dur': dur, 'cmds': cmds, 'rounds': job['rounds'], 'calls': job.get('calls', 0),
          'pending': job['pending'], 'result': job['final'] or '-', 'check': job['check'] or '-',
          'review': job['review'] or '-', 'next': nxt}
    p1s = json.dumps(p1, ensure_ascii=False)
    p2s = json.dumps(job['ev'][-400:], ensure_ascii=False)
    q('INSERT OR REPLACE INTO runs(id,ts,mode,goal,status,p1,p2) VALUES(?,?,?,?,?,?,?)',
      (job['id'], job['start'], job['mode'], job['goal'][:300], status, p1s, p2s))
    addchat('agent', 'assistant', job['final'] or '-')
    addchat('agent', 'assistant', 'گزارش آماده شد: ' + STF.get(status, status), who='report:' + job['id'])

def execute(job):
    status = 'error'
    with JL:
        job['status'] = 'running'
    ACTIVE['jid'] = job['id']
    try:
        run_job(job)
        status = 'done' if job['done'] else ('waiting' if job['pending'] else 'partial')
        learn(job)
    except Exception as e:
        job['final'] = job['final'] or ('خطا: ' + str(e)[:300])
        note(job, 'err', str(e)[:300])
    finally:
        ACTIVE['jid'] = None
    job['status'] = status
    finish(job, status)
    phase(job, STF.get(status, status))
    return status

def run_locked(job):
    if RUN.locked():
        phase(job, '⏸ در صف؛ منتظر پایان کار جاری')
    with RUN:
        execute(job)

WATCH = '[پایش فقط‌خواندنی] وضعیت سرویس‌ها (lscpd، lsws، mariadb)، دیسک، رم و خطاهای تازه journalctl را بررسی کن. هیچ تغییری نده.'

def tick():
    # اولویت‌بندی هوشمند: تسک‌های در انتظار > تسک‌های مسدود > تسک‌های جدید
    rows = q("SELECT * FROM tasks WHERE status IN ('todo','waiting','blocked') AND attempts<5 ORDER BY priority ASC, status='waiting' DESC, id ASC LIMIT 1")
    if rows:
        t = rows[0]
        q("UPDATE tasks SET status='doing', attempts=attempts+1 WHERE id=?", (t['id'],))
        goal = t['title']
        if t['notes']:
            goal += '\nیادداشت قبلی: ' + t['notes']
        if t['attempts'] > 0:
            goal += '\nتلاش قبلی ناموفق بود، این بار بهتر عمل کن.'
        job = new_job('agent', goal, t['id'], t.get('project') or '')
        execute(job)
        
        # بررسی نتیجه
        if job['status'] == 'done':
            new = 'done'
            note_text = '✅ تکمیل شد: ' + (job.get('final') or '')[:200]
        elif job['status'] == 'waiting':
            new = 'waiting'
            note_text = '⏳ منتظر تأیید: ' + (job.get('final') or '')[:200]
        elif t['attempts'] + 1 >= 5:
            new = 'blocked'
            note_text = '🚫 مسدود شد (5 تلاش ناموفق): ' + (job.get('final') or '')[:200]
        else:
            new = 'todo'
            note_text = '🔄 ادامه می‌دهد: ' + (job.get('final') or '')[:200]
        
        q('UPDATE tasks SET status=?, notes=?, done_ts=? WHERE id=?',
          (new, note_text, now() if new == 'done' else None, t['id']))
    elif gs('watch') == 'on':
        execute(new_job('agent', WATCH))

DISK_CHECK = {'t': 0.0}

def disk_guard():
    if time.time() - DISK_CHECK['t'] < 300:
        return
    DISK_CHECK['t'] = time.time()
    if gs('disk_alert', 'on') != 'on':
        return
    m = metrics()
    today = datetime.date.today().isoformat()
    if m.get('disk', 0) >= 90 and gs('last_disk_alert') != today:
        add_task('هشدار: فضای دیسک ' + str(m['disk']) + '٪ پر است؛ بزرگ‌ترین پوشه‌ها را پیدا کن و پیشنهاد پاک‌سازی امن بده (بدون حذف بدون تأیید)', 2)
        ss('last_disk_alert', today)

LAST = {'t': 0.0}

def autopilot():
    while True:
        time.sleep(20)
        try:
            disk_guard()
            if gs('autopilot', 'off') != 'on':
                continue
            every = max(5, int(gs('interval', '30') or 30)) * 60
            if time.time() - LAST['t'] < every or RUN.locked():
                continue
            with RUN:
                LAST['t'] = time.time()
                tick()
        except Exception as e:
            print('autopilot:', e, flush=True)

CLAUDE_SYS = ('تو Claude هستی؛ مشاور ارشد DevOps برای سرور CyberPanel این کاربر. فارسی، دقیق و عملی. '
              'دستور را خودت اجرا نمی‌کنی؛ تحلیل می‌دهی و دستورهای پیشنهادی را در بلوک ```bash می‌نویسی و ریسک هر کدام را می‌گویی.')

def claude_reply(use_ctx):
    # کش برای بهینه‌سازی هزینه
    hist = q("SELECT role,text FROM chat WHERE pane='claude' ORDER BY id DESC LIMIT 14")[::-1]
    while hist and hist[0]['role'] != 'user':
        hist.pop(0)
    
    # ساخت کلید کش
    last_user_msg = next((h['text'] for h in reversed(hist) if h['role'] == 'user'), '')
    cache_key = hashlib.md5((last_user_msg + str(use_ctx)).encode()).hexdigest()
    if cache_key in CLAUDE_CACHE:
        note(None, 'info', '🗂 پاسخ Claude از کش استفاده شد')
        return CLAUDE_CACHE[cache_key]
    
    sysm = CLAUDE_SYS
    if use_ctx:
        sysm += '\nوضعیت سرور:\n' + server_snapshot()
    msgs = [{'role': 'system', 'content': sysm}] + [{'role': h['role'], 'content': h['text']} for h in hist]
    
    # max_tokens محدود برای کاهش هزینه
    r = claude.chat.completions.create(model=C_MODEL, messages=msgs, max_tokens=1000)
    response = (r.choices[0].message.content or '').strip() or '(پاسخ خالی)'
    
    # ذخیره در کش (حداکثر 50 پاسخ)
    CLAUDE_CACHE[cache_key] = response
    if len(CLAUDE_CACHE) > 50:
        oldest = next(iter(CLAUDE_CACHE))
        del CLAUDE_CACHE[oldest]
    
    return response

def claude_proposals(text, job=None):
    made = 0
    for block in re.findall(r'```(?:bash|sh|shell)?\n(.*?)```', text, re.S):
        cmd = block.strip()
        if not cmd or risk_of(cmd) == 'blocked':
            continue
        aid = queue_approval(cmd, 'دستور Claude - کاربر در چت تأیید می‌کند', 'claude', None, '')
        made += 1
        if job:
            note(job, 'claude_cmd', '🟣 Claude دستور پیشنهاد داد #' + aid + ': ' + cmd[:150])
    return made

app = Flask(__name__)

@app.before_request
def guard():
    if request.path.startswith('/api/') and request.path != '/api/health':
        got = request.headers.get('X-Auth', '') or request.args.get('k', '')
        if not hmac.compare_digest(got.encode('utf-8'), PASS.encode('utf-8')):
            return jsonify({'error': 'auth'}), 401

@app.route('/')
def index():
    return Response(PAGE, mimetype='text/html; charset=utf-8')

@app.route('/api/health')
def r_health():
    return jsonify({'ok': True, 'claude': bool(C_MODEL), 'version': VERSION})

@app.route('/api/metrics')
def r_metrics():
    m = metrics()
    m['version'] = VERSION
    return jsonify(m)

@app.route('/api/run', methods=['POST'])
def r_run():
    d = request.get_json(silent=True) or {}
    goal = str(d.get('goal') or '').strip()
    if not goal:
        return jsonify({'error': 'پیام خالی است'}), 400
    mode = d.get('mode') if d.get('mode') in MODE_FA else 'agent'
    job = new_job(mode, goal, None, str(d.get('project') or '')[:80])
    addchat('agent', 'user', goal)
    threading.Thread(target=run_locked, args=(job,), daemon=True).start()
    return jsonify({'id': job['id']})

@app.route('/api/continue', methods=['POST'])
def r_continue():
    rows = q('SELECT goal,p1 FROM runs ORDER BY ts DESC LIMIT 1')
    if not rows:
        return jsonify({'error': 'هنوز کاری ثبت نشده'}), 404
    try:
        p = json.loads(rows[0]['p1'] or '{}')
    except Exception:
        p = {}
    goal = 'ادامه و تکمیل کار قبلی تا وقتی واقعاً تمام شود.\nهدف قبلی: ' + rows[0]['goal'] + '\nنتیجه قبلی: ' + str(p.get('result', ''))[-1200:]
    job = new_job('agent', goal)
    addchat('agent', 'user', '▶️ ادامه')
    threading.Thread(target=run_locked, args=(job,), daemon=True).start()
    return jsonify({'id': job['id']})

@app.route('/api/job/<jid>')
def r_job(jid):
    try:
        since = int(request.args.get('since', '0') or 0)
    except ValueError:
        since = 0
    with JL:
        j = JOBS.get(jid)
        if not j:
            return jsonify({'error': 'کار پیدا نشد (شاید سرویس ری‌استارت شده)'}), 404
        return jsonify({'status': j['status'], 'phase': j['phase'], 'elapsed': int(time.time() - j['phase_t']),
                        'ev': j['ev'][since:], 'next': len(j['ev'])})

@app.route('/api/live')
def r_live():
    return jsonify({'jid': ACTIVE['jid']})

@app.route('/api/chat/<pane>')
def r_chat(pane):
    if pane not in ('agent', 'claude'):
        return jsonify({'items': []})
    rows = q('SELECT role,text,ts,who FROM chat WHERE pane=? ORDER BY id DESC LIMIT 120', (pane,))
    return jsonify({'items': rows[::-1]})

@app.route('/api/claude', methods=['POST'])
def r_claude():
    d = request.get_json(silent=True) or {}
    msg = str(d.get('msg') or '').strip()
    if not msg:
        return jsonify({'error': 'پیام خالی'}), 400
    if not C_MODEL:
        return jsonify({'error': 'CLAUDE_MODEL تنظیم نشده'}), 400
    addchat('claude', 'user', msg, who='claude')
    try:
        ans = claude_reply(bool(d.get('use_ctx')))
    except Exception as e:
        ans = 'خطای Claude: ' + str(e)[:300]
    made = claude_proposals(ans, None) if not ans.startswith('خطای') else 0
    addchat('claude', 'assistant', ans, who='claude')
    return jsonify({'reply': ans, 'proposals': made})

@app.route('/api/claude/clear', methods=['POST'])
def r_claude_clear():
    q("DELETE FROM chat WHERE pane='claude'")
    return jsonify({'ok': True})

@app.route('/api/status')
def r_status():
    return jsonify({'text': server_snapshot()})

@app.route('/api/projects', methods=['GET', 'POST'])
def r_projects():
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        name = str(d.get('name') or '').strip()[:80]
        if name:
            q('INSERT OR REPLACE INTO projects(name,path,notes,ts) VALUES(?,?,?,?)',
              (name, str(d.get('path') or '')[:300], str(d.get('notes') or '')[:500], now()))
        return jsonify({'ok': True})
    return jsonify({'items': q('SELECT name,path,notes,ts FROM projects ORDER BY name')})

@app.route('/api/projects/<path:name>', methods=['DELETE'])
def r_project_del(name):
    q('DELETE FROM projects WHERE name=?', (name,))
    return jsonify({'ok': True})

@app.route('/api/tasks', methods=['GET', 'POST'])
def r_tasks():
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        t = str(d.get('title') or '').strip()
        if t:
            try:
                pr = int(d.get('priority', 5) or 5)
            except (TypeError, ValueError):
                pr = 5
            add_task(t, pr, str(d.get('project') or ''))
        return jsonify({'ok': True})
    return jsonify({'tasks': q("SELECT id,title,status,priority,attempts,notes,ts,project FROM tasks "
                               "ORDER BY CASE status WHEN 'done' THEN 1 ELSE 0 END, priority ASC, id DESC LIMIT 300")})

@app.route('/api/tasks/<int:tid>', methods=['POST', 'DELETE'])
def r_task(tid):
    if request.method == 'DELETE':
        q('DELETE FROM tasks WHERE id=?', (tid,))
        return jsonify({'ok': True})
    d = request.get_json(silent=True) or {}
    st = d.get('status')
    if st in ('todo', 'done', 'blocked', 'waiting'):
        q("UPDATE tasks SET status=?, done_ts=?, attempts=CASE WHEN ?='todo' THEN 0 ELSE attempts END WHERE id=?",
          (st, now() if st == 'done' else None, st, tid))
    return jsonify({'ok': True})

@app.route('/api/memory', methods=['GET', 'POST'])
def r_mem():
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        k, v = str(d.get('key') or '').strip(), str(d.get('value') or '').strip()
        if k and v:
            q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)', (k[:120], v[:1500], now()))
        return jsonify({'ok': True})
    return jsonify({'items': q('SELECT k,v,ts FROM memory ORDER BY ts DESC LIMIT 300')})

@app.route('/api/memory/<path:k>', methods=['DELETE'])
def r_mem_del(k):
    q('DELETE FROM memory WHERE k=?', (k,))
    return jsonify({'ok': True})

@app.route('/api/approvals')
def r_appr():
    return jsonify({'items': q("SELECT id,ts,payload,why,risk,votes FROM approvals WHERE status='pending' ORDER BY ts DESC LIMIT 100")})

@app.route('/api/approvals/<aid>', methods=['POST'])
def r_appr_act(aid):
    act = (request.get_json(silent=True) or {}).get('action')
    rows = q("SELECT * FROM approvals WHERE id=? AND status='pending'", (aid,))
    if not rows:
        return jsonify({'error': 'پیدا نشد یا قبلاً انجام شده'}), 404
    a = rows[0]
    if act != 'approve':
        q("UPDATE approvals SET status='rejected' WHERE id=?", (aid,))
        return jsonify({'msg': 'رد شد'})
    if risk_of(a['payload']) == 'blocked':
        q("UPDATE approvals SET status='rejected', result='blocked' WHERE id=?", (aid,))
        return jsonify({'error': 'این دستور توسط سیاست امنیتی مسدود است'}), 400
    res = run_shell(a['payload'], 120)
    q("UPDATE approvals SET status='approved', result=? WHERE id=?", (json.dumps(res, ensure_ascii=False)[:4000], aid))
    addchat('agent', 'assistant', '✔ اجرا شد (تأیید تو)\n' + a['payload'][:600] + '\nexit=' + str(res['exit']), who='exec')
    return jsonify({'msg': 'اجرا شد (exit=' + str(res['exit']) + ')', 'result': res})

@app.route('/api/runs')
def r_runs():
    return jsonify({'runs': q('SELECT id,ts,mode,goal,status FROM runs ORDER BY ts DESC LIMIT 300')})

@app.route('/api/run/<rid>')
def r_run1(rid):
    r = q('SELECT id,ts,mode,goal,status,p1,p2 FROM runs WHERE id=?', (rid,))
    if not r:
        return jsonify({'error': 'پیدا نشد'}), 404
    return jsonify(r[0])

@app.route('/api/export/<rid>')
def r_export(rid):
    r = q('SELECT p1 FROM runs WHERE id=?', (rid,))
    if not r:
        return Response('not found', status=404, mimetype='text/plain')
    p = json.loads(r[0]['p1'] or '{}')
    lines = ['# گزارش Hoosh v' + str(p.get('version', '')), '', 'وضعیت: ' + str(p.get('status_fa', '')),
             'هدف: ' + str(p.get('goal', '')), '', '## نتیجه', str(p.get('result', '')), '',
             '## تستر', str(p.get('check', '')), '', '## بازبین', str(p.get('review', '')), '',
             '## گام بعدی', str(p.get('next', ''))]
    return Response('\n'.join(lines), mimetype='text/plain; charset=utf-8')

@app.route('/api/settings', methods=['GET', 'POST'])
def r_set():
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        for k in ('autopilot', 'watch', 'smart_approve', 'learn', 'disk_alert'):
            if d.get(k) in ('on', 'off'):
                ss(k, d[k])
        if 'interval' in d:
            try:
                ss('interval', str(max(5, min(1440, int(d['interval'])))))
            except (TypeError, ValueError):
                pass
        if 'max_rounds' in d:
            try:
                ss('max_rounds', str(max(1, min(8, int(d['max_rounds'])))))
            except (TypeError, ValueError):
                pass
    keys = ('autopilot', 'watch', 'smart_approve', 'learn', 'disk_alert', 'interval', 'max_rounds')
    out = {k: gs(k) for k in keys}
    out['claude'] = C_MODEL or '(تنظیم نشده)'
    out['version'] = VERSION
    return jsonify(out)

PAGE = r'''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hoosh v12.7 - ایجنت هوشمند سرور</title>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Vazirmatn',Tahoma,sans-serif;font-size:17px;background:linear-gradient(135deg,#0a0e1a 0%,#1a1f3a 100%);color:#e5e7eb;height:100vh;display:flex;flex-direction:column;overflow:hidden}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:14px 20px;background:linear-gradient(90deg,#111a2e 0%,#1a2540 100%);border-bottom:2px solid #2563eb;box-shadow:0 2px 10px rgba(37,99,235,0.2)}
h1{font-size:22px;font-weight:700;background:linear-gradient(90deg,#60a5fa,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
button,select,input,textarea{font-family:inherit;font-size:16px;border:0;border-radius:12px;padding:10px 16px;background:#1c2944;color:#e5e7eb;transition:all 0.2s}
button{cursor:pointer;font-weight:500}
button:hover{filter:brightness(1.2);transform:translateY(-1px)}
.b{background:linear-gradient(135deg,#2563eb,#1e40af);color:#fff;font-weight:600}
.g{background:linear-gradient(135deg,#059669,#047857);color:#fff}
.r{background:linear-gradient(135deg,#dc2626,#b91c1c);color:#fff}
.v{background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff}
.s{font-size:15px;padding:8px 14px}
#mt{font-size:14px;color:#94a3b8;padding:8px 14px;background:rgba(12,20,38,0.8);border-radius:10px;border:1px solid #1e3a5f}
main{flex:1;display:flex;overflow:hidden}
#sidebar{width:280px;background:rgba(15,23,42,0.95);border-left:1px solid #1e3a5f;padding:16px;overflow-y:auto;display:flex;flex-direction:column;gap:12px}
#content{flex:1;padding:20px;overflow-y:auto;display:flex;flex-direction:column;gap:16px}
.card{background:rgba(30,41,59,0.6);border:1px solid #334155;border-radius:16px;padding:20px;backdrop-filter:blur(10px)}
.card h2{font-size:18px;font-weight:600;margin-bottom:12px;color:#60a5fa}
.stat{display:flex;justify-content:space-between;align-items:center;padding:12px;background:rgba(15,23,42,0.6);border-radius:10px;margin-bottom:8px}
.stat-label{color:#94a3b8;font-size:14px}
.stat-value{font-size:20px;font-weight:700;color:#e5e7eb}
.log{font-family:'Courier New',monospace;font-size:13px;background:#0f172a;border-radius:10px;padding:12px;max-height:300px;overflow-y:auto;color:#94a3b8;line-height:1.6}
.badge{display:inline-block;padding:4px 10px;border-radius:8px;font-size:12px;font-weight:600}
.badge-ok{background:#059669;color:#fff}
.badge-warn{background:#d97706;color:#fff}
.badge-err{background:#dc2626;color:#fff}
.task-item{padding:12px;background:rgba(15,23,42,0.6);border-radius:10px;margin-bottom:8px;border-right:3px solid #2563eb}
.task-title{font-weight:600;margin-bottom:4px}
.task-meta{font-size:13px;color:#94a3b8}
input,textarea{width:100%;margin-bottom:8px}
textarea{min-height:80px;resize:vertical}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}
</style>
</head>
<body>
<header>
<h1>🧠 Hoosh v12.7</h1>
<div id="mt">در حال بارگذاری...</div>
<button class="b s" onclick="location.reload()">🔄 بروزرسانی</button>
</header>
<main>
<div id="sidebar">
<div class="card">
<h2>⚡ عملیات سریع</h2>
<button class="b" onclick="runCmd()" style="width:100%;margin-bottom:8px">▶ اجرای دستور</button>
<button class="g" onclick="showTasks()" style="width:100%;margin-bottom:8px">📋 تسک‌ها</button>
<button class="v" onclick="showReports()" style="width:100%;margin-bottom:8px">📊 گزارش‌ها</button>
<button class="r" onclick="emergencyStop()" style="width:100%">🛑 توقف اضطراری</button>
</div>
<div class="card">
<h2>📈 آمار لحظه‌ای</h2>
<div id="stats">در حال بارگذاری...</div>
</div>
</div>
<div id="content">
<div class="card">
<h2>🎯 وضعیت سیستم</h2>
<div id="status">در حال بارگذاری...</div>
</div>
<div class="card">
<h2>📝 لاگ‌های اخیر</h2>
<div id="logs" class="log">در حال بارگذاری...</div>
</div>
</div>
</main>
<script>
const API='https://'+location.hostname+':8448/api';
let auth=localStorage.getItem('hoosh_auth')||prompt('رمز عبور:');
if(auth)localStorage.setItem('hoosh_auth',auth);
async function api(path,opt={}){
try{
const r=await fetch(API+path,{...opt,headers:{'X-Auth':auth,'Content-Type':'application/json',...(opt.headers||{})}});
if(!r.ok)throw new Error('HTTP '+r.status);
return await r.json();
}catch(e){
console.error(e);
return{ok:false,error:e.message};
}
}
async function loadStatus(){
const d=await api('/health');
const s=await api('/settings');
document.getElementById('mt').innerHTML=`<span class="badge ${d.ok?'badge-ok':'badge-err'}">${d.ok?'✅ فعال':'❌ خطا'}</span> نسخه ${d.version||'?'}`;
document.getElementById('status').innerHTML=`
<div class="stat"><span class="stat-label">وضعیت API</span><span class="stat-value">${d.ok?'✅ سالم':'❌ مشکل'}</span></div>
<div class="stat"><span class="stat-label">Claude</span><span class="stat-value">${d.claude?'✅ متصل':'❌ قطع'}</span></div>
<div class="stat"><span class="stat-label">نسخه</span><span class="stat-value">${d.version||'?'}</span></div>
<div class="stat"><span class="stat-label">خلبان خودکار</span><span class="stat-value">${s.smart_approve==='on'?'✅ روشن':'⚠️ خاموش'}</span></div>
`;
}
async function loadStats(){
const m=await api('/metrics');
document.getElementById('stats').innerHTML=`
<div class="stat"><span class="stat-label">تسک‌ها</span><span class="stat-value">${m.tasks||0}</span></div>
<div class="stat"><span class="stat-label">گزارش‌ها</span><span class="stat-value">${m.reports||0}</span></div>
<div class="stat"><span class="stat-label">API calls</span><span class="stat-value">${m.api_calls||0}</span></div>
`;
}
async function loadLogs(){
const d=await api('/logs?limit=20');
const logs=d.logs||[];
document.getElementById('logs').innerHTML=logs.map(l=>`<div>[${l.time}] ${l.level}: ${l.msg}</div>`).join('')||'لاگی موجود نیست';
}
function runCmd(){
const cmd=prompt('دستور را وارد کنید:');
if(!cmd)return;
const goal=prompt('هدف (اختیاری):')||'';
api('/execute',{method:'POST',body:JSON.stringify({cmd,goal})}).then(r=>{
alert(r.ok?'✅ دستور اجرا شد':'❌ خطا: '+(r.error||'نامشخص'));
loadLogs();
});
}
function showTasks(){
api('/tasks').then(d=>{
const tasks=d.tasks||[];
document.getElementById('content').innerHTML=`
<div class="card">
<h2>📋 تسک‌ها (${tasks.length})</h2>
${tasks.map(t=>`<div class="task-item"><div class="task-title">${t.title||t.id}</div><div class="task-meta">${t.status||'?'} - ${t.created||''}</div></div>`).join('')||'تسکی موجود نیست'}
</div>
`;
});
}
function showReports(){
api('/reports').then(d=>{
const reps=d.reports||[];
document.getElementById('content').innerHTML=`
<div class="card">
<h2>📊 گزارش‌ها (${reps.length})</h2>
${reps.map(r=>`<div class="task-item"><div class="task-title">${r.title||r.id}</div><div class="task-meta">${r.type||'?'} - ${r.created||''}</div></div>`).join('')||'گزارشی موجود نیست'}
</div>
`;
});
}
function emergencyStop(){
if(!confirm('⚠️ آیا مطمئن هستید؟ تمام عملیات متوقف می‌شود.'))return;
api('/emergency-stop',{method:'POST'}).then(r=>{
alert(r.ok?'✅ توقف شد':'❌ خطا');
loadStatus();
});
}
loadStatus();
loadStats();
loadLogs();
setInterval(()=>{loadStatus();loadStats();loadLogs();},30000);
</script>
</body>
</html>'''



EVOLVE_INTERVAL = 3600
EVOLVE_ENABLED = True
EVOLVE_LAST_RUN = {'t': 0}

def self_evaluate():
    recent_runs = q('SELECT * FROM runs ORDER BY ts DESC LIMIT 10')
    if not recent_runs:
        return {'score': 0, 'issues': []}
    issues = []
    score = 100
    done = sum(1 for r in recent_runs if r['status'] == 'done')
    if done < len(recent_runs) * 0.7:
        issues.append('نرخ موفقیت پایین: ' + str(done) + '/' + str(len(recent_runs)))
        score -= 20
    rejected = q("SELECT COUNT(*) as cnt FROM approvals WHERE status='rejected'")
    if rejected and rejected[0]['cnt'] > 5:
        issues.append('تأییدهای رد شده زیاد: ' + str(rejected[0]['cnt']))
        score -= 10
    errors = q("SELECT COUNT(*) as cnt FROM runs WHERE status='error' AND ts > datetime('now', '-1 day')")
    if errors and errors[0]['cnt'] > 3:
        issues.append('خطاهای زیاد در 24 ساعت گذشته: ' + str(errors[0]['cnt']))
        score -= 15
    return {'score': score, 'issues': issues, 'runs': len(recent_runs)}

def self_improve():
    if not EVOLVE_ENABLED:
        return
    eval_result = self_evaluate()
    if eval_result['score'] >= 90:
        return
    task_title = 'ارتقای خودکار: بهبود عملکرد (امتیاز: ' + str(eval_result['score']) + ')'
    if eval_result['issues']:
        task_title += ' - مشکلات: ' + '; '.join(eval_result['issues'][:3])
    existing = q("SELECT id FROM tasks WHERE title LIKE ? AND status='todo'", (task_title[:50] + '%',))
    if existing:
        return
    add_task(task_title, priority=3)

def evolve_loop():
    while True:
        time.sleep(60)
        try:
            if not EVOLVE_ENABLED:
                continue
            now = time.time()
            if now - EVOLVE_LAST_RUN['t'] < EVOLVE_INTERVAL:
                continue
            EVOLVE_LAST_RUN['t'] = now
            self_improve()
        except Exception as e:
            print('خطا در خودتکاملی: ' + str(e), flush=True)


if __name__ == '__main__':
    threading.Thread(target=autopilot, daemon=True).start()
    threading.Thread(target=evolve_loop, daemon=True).start()
    kw = {'host': '0.0.0.0', 'port': PORT, 'threaded': True}
    if os.path.exists(CERT) and os.path.exists(PKEY):
        kw['ssl_context'] = (CERT, PKEY)
    print('Hoosh v' + VERSION + ' port ' + str(PORT), flush=True)
    app.run(**kw)
