#!/usr/bin/env python3
# Hoosh v12 — ایجنت سرور. یک فایل، یک دیتابیس، یک سرویس.
# ۴ مدل رایگان: شورا، برنامه، اجرای امن، تستر، بازبین. Claude: بخش جدا، فقط با ارسال دستی.
import os, sys, re, json, time, uuid, hmac, sqlite3, pathlib, subprocess, datetime, threading
import urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from openai import OpenAI
from flask import Flask, request, jsonify, Response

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
CLAUDE_MODEL = (os.getenv('CLAUDE_MODEL') or '').strip()
CLAUDE_BASE = os.getenv('CLAUDE_BASE_URL', BASE)
CLAUDE_KEY = os.getenv('CLAUDE_KEY') or KEY
PORT = int(os.getenv('HOOSH_PORT', '8443'))
CERT = os.getenv('HOOSH_SSL_CERT', str(ROOT / 'ssl' / 'fullchain.pem'))
PKEY = os.getenv('HOOSH_SSL_KEY', str(ROOT / 'ssl' / 'privkey.pem'))

DATA = ROOT / 'data'
DATA.mkdir(parents=True, exist_ok=True)
client = OpenAI(api_key=KEY, base_url=BASE, timeout=90, max_retries=0)
claude = OpenAI(api_key=CLAUDE_KEY, base_url=CLAUDE_BASE, timeout=180, max_retries=0)

EXEC, PLAN, REVIEW, CHECK = 'qwen3.8-flash', 'gemma-4-31b', 'gemma-4-26b', 'gpt-oss-20b'
FREE = [EXEC, PLAN, REVIEW, CHECK]
ROLE = {PLAN: 'معمار', EXEC: 'مجری', REVIEW: 'بازبین', CHECK: 'تستر'}
MAX_STEPS, MAX_ROUNDS = 12, 3
STF = {'done': '✅ کامل شد', 'partial': '⏳ ناتمام', 'waiting': '✋ منتظر تأیید تو', 'error': '❌ خطا'}

# ---------- دیتابیس ----------
DBL = threading.RLock()
DB = sqlite3.connect(str(DATA / 'hoosh12.db'), check_same_thread=False)
DB.row_factory = sqlite3.Row

def q(sql, a=()):
    with DBL:
        rows = [dict(r) for r in DB.execute(sql, a).fetchall()]
        DB.commit()
    return rows

for _s in [
    "CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, ts TEXT, mode TEXT, goal TEXT, status TEXT, p1 TEXT, p2 TEXT)",
    "CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, status TEXT DEFAULT 'todo', priority INTEGER DEFAULT 5, attempts INTEGER DEFAULT 0, notes TEXT DEFAULT '', ts TEXT, done_ts TEXT)",
    "CREATE TABLE IF NOT EXISTS memory(k TEXT PRIMARY KEY, v TEXT, ts TEXT)",
    "CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, ts TEXT, payload TEXT, why TEXT, status TEXT DEFAULT 'pending', result TEXT DEFAULT '', task_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY AUTOINCREMENT, pane TEXT, role TEXT, text TEXT, ts TEXT)",
    "CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)",
]:
    q(_s)
for _k, _v in [('autopilot', 'off'), ('watch', 'off'), ('interval', '30')]:
    q('INSERT OR IGNORE INTO settings(k,v) VALUES(?,?)', (_k, _v))
q("UPDATE tasks SET status='todo' WHERE status='doing'")

def now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

def gs(k, d=''):
    r = q('SELECT v FROM settings WHERE k=?', (k,))
    return r[0]['v'] if r else d

def ss(k, v):
    q('INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)', (k, str(v)))

def addchat(pane, role, text):
    q('INSERT INTO chat(pane,role,text,ts) VALUES(?,?,?,?)', (pane, role, str(text)[:8000], now()))

# ---------- امنیت دستور ----------
BLOCK = ['rm -rf /', 'rm -rf ~', 'mkfs', 'dd if=', 'shutdown', 'reboot', 'userdel',
         'drop database', ':(){', '> /dev/sd', 'ufw disable', 'iptables -f']
WRITE = [re.compile(p) for p in [
    r'\b(rm|mv|cp|tee|chmod|chown|kill|pkill|killall|ln|crontab|apt|apt-get|dpkg|nano|vi|vim|docker|mysql|mysqldump|certbot|ufw|firewall-cmd|useradd|usermod|passwd|touch|mkdir|rmdir|truncate|dd|python3?|bash|sh|perl|node|npm|pip3?)\b',
    r'\bsystemctl\s+(restart|stop|start|enable|disable|reload|kill|daemon-reload|reset-failed)\b',
    r'\bgit\s+(pull|push|reset|checkout|clone|commit|merge|rebase|stash|clean|fetch)\b',
    r'\bsed\s+-i', r'-delete\b', r'-exec\b']]

def classify(cmd):
    low = cmd.lower()
    if any(b in low for b in BLOCK):
        return 'blocked'
    t = re.sub(r'\d*>>?\s*/dev/null|\d*>&\d|&>\s*/dev/null', ' ', low)
    if '>' in t:
        return 'write'
    if any(p.search(t) for p in WRITE):
        return 'write'
    return 'read'

def run_shell(cmd, timeout=60):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout, executable='/bin/bash')
        return {'exit': p.returncode, 'out': (p.stdout or '')[:2000], 'err': (p.stderr or '')[-600:]}
    except subprocess.TimeoutExpired:
        return {'exit': -2, 'out': '', 'err': 'timeout'}
    except Exception as e:
        return {'exit': -3, 'out': '', 'err': str(e)[:200]}

def server_snapshot():
    r = run_shell('systemctl is-active lscpd lsws mariadb 2>&1; df -h / | tail -1; free -m | sed -n 2p; uptime', 20)
    return r['out'] or r['err']

# ---------- وب ----------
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

# ---------- مدل‌ها ----------
def llm(models, messages, tools=None, mt=800, job=None):
    last = ''
    for m in models:
        if job is not None:
            note(job, 'think', ROLE.get(m, 'مدل') + ' (' + m + ') در حال پاسخ…')
        try:
            kw = {'model': m, 'messages': messages, 'max_tokens': mt}
            if tools:
                kw['tools'] = tools
                kw['tool_choice'] = 'auto'
            r = client.chat.completions.create(**kw)
            return r.choices[0].message, m
        except Exception as e:
            last = str(e)[:200]
            if job is not None:
                note(job, 'err', m + ': ' + last)
    raise RuntimeError('همه مدل‌ها خطا دادند: ' + last)

def ask(model, system, user, mt=500, job=None):
    try:
        msg, _ = llm([model] + [m for m in FREE if m != model],
                     [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}], None, mt, job)
        return (msg.content or '').strip() or '(بدون پاسخ)'
    except Exception as e:
        return '[خطا] ' + str(e)[:200]

# ---------- ابزارهای ایجنت ----------
S = {'type': 'string'}

def tdef(n, d, p, r):
    return {'type': 'function', 'function': {'name': n, 'description': d,
            'parameters': {'type': 'object', 'properties': p, 'required': r}}}

TOOLS = [
    tdef('execute_shell_command', 'اجرای یک دستور bash روی سرور؛ خروجی، خطا و exit code برمی‌گرداند', {'command': S}, ['command']),
    tdef('web_search', 'جستجوی وب', {'query': S}, ['query']),
    tdef('fetch_url', 'متن ساده یک صفحه وب', {'url': S}, ['url']),
    tdef('remember', 'ذخیره یک حقیقت ماندگار در حافظه', {'key': S, 'value': S}, ['key', 'value']),
    tdef('recall', 'جستجوی حافظه با کلید', {'key': S}, ['key']),
    tdef('task_add', 'افزودن تسک به تسک‌بورد', {'title': S}, ['title']),
    tdef('task_done', 'تیک زدن تسک با شناسه عددی', {'id': {'type': 'integer'}}, ['id']),
]

# ---------- جاب‌ها و کنسول ----------
JOBS = {}
JL = threading.RLock()
RUN = threading.Lock()
ACTIVE = {'jid': None}

def note(job, kind, text):
    with JL:
        job['ev'].append({'t': datetime.datetime.now().strftime('%H:%M:%S'), 'k': kind, 'x': str(text)[:1500]})

def phase(job, text):
    with JL:
        job['phase'] = text
        job['phase_t'] = time.time()
    note(job, 'info', text)

def new_job(mode, goal, task_id=None):
    jid = uuid.uuid4().hex[:10]
    job = {'id': jid, 'mode': mode, 'goal': goal, 'task_id': task_id, 'status': 'queued', 'ev': [],
           'final': '', 'check': '', 'review': '', 'plan': '', 'steps': 0, 'rounds': 0, 'pending': 0,
           'done': False, 'start': now(), 'phase': 'در صف', 'phase_t': time.time(), 'p1': '', 'p2': ''}
    with JL:
        JOBS[jid] = job
        while len(JOBS) > 80:
            JOBS.pop(next(iter(JOBS)))
    note(job, 'info', 'شروع: ' + goal[:200])
    return job

def ctx():
    mem = q('SELECT k,v FROM memory ORDER BY ts DESC LIMIT 10')
    tk = q("SELECT title FROM tasks WHERE status='todo' ORDER BY priority,id LIMIT 5")
    return ('زمان سرور: ' + now() + '\nحافظه: ' + ('; '.join(m['k'] + '=' + m['v'][:150] for m in mem) or '-')
            + '\nتسک‌های باز: ' + ('; '.join(t['title'][:100] for t in tk) or '-'))

def dispatch(job, name, a):
    if name == 'execute_shell_command':
        cmd = str(a.get('command', '')).strip()
        if not cmd:
            return {'error': 'دستور خالی است'}
        k = classify(cmd)
        if k == 'blocked':
            return {'error': 'مسدود توسط سیاست امنیتی'}
        if k == 'write':
            aid = uuid.uuid4().hex[:8]
            q('INSERT INTO approvals(id,ts,payload,why,status,task_id) VALUES(?,?,?,?,?,?)',
              (aid, now(), cmd, 'دستور تغییردهنده؛ نیاز به تأیید تو', 'pending', job.get('task_id')))
            job['pending'] += 1
            note(job, 'approval', '✋ نیاز به تأیید #' + aid + ': ' + cmd[:300])
            return {'status': 'queued_for_approval',
                    'note': 'منتظر تأیید کاربر است. با دستورهای فقط‌خواندنی ادامه بده و این را در گزارش صریح بیاور.'}
        return run_shell(cmd)
    if name == 'web_search':
        return {'out': web_search(str(a.get('query', '')))}
    if name == 'fetch_url':
        return {'out': fetch_url(str(a.get('url', '')))}
    if name == 'remember':
        k = str(a.get('key', '')).strip()
        v = str(a.get('value', '')).strip()
        if k and v:
            q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)', (k[:120], v[:1500], now()))
        return {'out': 'ذخیره شد'}
    if name == 'recall':
        return {'out': q('SELECT k,v FROM memory WHERE k LIKE ? LIMIT 15', ('%' + str(a.get('key', '')) + '%',))}
    if name == 'task_add':
        t = str(a.get('title', '')).strip()
        if t:
            q('INSERT INTO tasks(title,status,priority,attempts,notes,ts) VALUES(?,?,?,?,?,?)',
              (t[:300], 'todo', 5, 0, '', now()))
        return {'out': 'تسک اضافه شد'}
    if name == 'task_done':
        try:
            tid = int(a.get('id', 0))
        except Exception:
            return {'error': 'شناسه نامعتبر'}
        q("UPDATE tasks SET status='done', done_ts=? WHERE id=?", (now(), tid))
        return {'out': 'تیک خورد'}
    return {'error': 'ابزار ناشناس: ' + name}

# ---------- حلقهٔ ایجنت ----------
SYS = ('تو Hoosh هستی؛ ایجنت DevOps روی یک سرور Ubuntu با CyberPanel. فارسی، دقیق و کوتاه. '
       'برای هر وضعیت یا عملیات سروری فقط از ابزار execute_shell_command استفاده کن و چیزی را بدون خروجی ادعا نکن. '
       'اول با دستورهای فقط‌خواندنی وضعیت را بسنج، بعد اقدام کن. دستورهای تغییردهنده را هم بفرست؛ سیستم آن‌ها را برای تأیید کاربر نگه می‌دارد و تو باید آن‌ها را در گزارش صریح بیاوری. '
       'برای دانش بیرونی از web_search و fetch_url استفاده کن و حقایق مهم را با remember ذخیره کن. '
       'وقتی کار واقعاً تمام شد، دیگر ابزار صدا نزن و بنویس: انجام شد / شاهد (خروجی‌ها) / باقی‌مانده.')

def agent_round(job, goal, plan, summary):
    msgs = [{'role': 'system', 'content': SYS},
            {'role': 'user', 'content': 'هدف:\n' + goal + '\n\nبرنامه:\n' + plan + '\n\nپیشرفت قبلی:\n' + (summary or '-') + '\n\n' + ctx()}]
    for _ in range(MAX_STEPS):
        msg, _m = llm([EXEC, PLAN, REVIEW, CHECK], msgs, TOOLS, 1000, job)
        if not msg.tool_calls:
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
            note(job, 'cmd', label[:400])
            res = dispatch(job, t.function.name, a)
            s = json.dumps(res, ensure_ascii=False, default=str)
            note(job, 'out', s[:700])
            msgs.append({'role': 'tool', 'tool_call_id': t.id, 'name': t.function.name, 'content': s[:1800]})
    return '(به سقف گام‌های این دور رسیدم)'

def council_opinions(job, goal):
    c = ctx()
    def one(m):
        return m, ask(m, 'تو ' + ROLE[m] + ' هستی. حداکثر ۴ خط فارسی و عملی نظر بده.', goal + '\n' + c, 250)
    out = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for m, t in ex.map(one, [PLAN, EXEC, REVIEW, CHECK]):
            note(job, 'model', ROLE[m] + ' (' + m + '): ' + t[:600])
            out.append(ROLE[m] + ': ' + t)
    return '\n'.join(out)

def verify(job, goal, outcome):
    t = ask(CHECK, 'تو تستر هستی. پاسخ را با یکی از دو کلمه DONE یا NOT_DONE شروع کن و یک جمله فارسی دلیل بده. DONE فقط وقتی مجاز است که خروجی دستورها شاهد انجام کامل هدف باشد.',
            'هدف:\n' + goal + '\n\nادعای ایجنت:\n' + outcome[:2000], 160, job)
    up = t.upper()[:40]
    return ('DONE' in up and 'NOT_DONE' not in up), t[:300]

def run_goal(job):
    goal, mode = job['goal'], job['mode']
    if mode == 'council':
        phase(job, '🏛 شورای ۴ مدل: مشورت موازی')
        op = council_opinions(job, goal)
        phase(job, '🧩 داور: جمع‌بندی')
        job['final'] = ask(PLAN, 'تو داور نهایی هستی. نظرهای تیم را ترکیب کن و یک پاسخ واحد، فارسی و عملی بده.', goal + '\n' + op, 700, job)
        job['done'] = True
        return
    if mode == 'hybrid':
        phase(job, '🏛 شورای ۴ مدل: طراحی برنامه')
        op = council_opinions(job, goal)
        phase(job, '🧩 داور: برنامه واحد')
        plan = ask(PLAN, 'تو داور نهایی هستی. از نظرهای تیم یک برنامه اجرایی واحد با حداکثر ۵ مرحله فارسی بساز.', goal + '\n' + op, 450, job)
    else:
        phase(job, '📐 معمار: طراحی برنامه')
        plan = ask(PLAN, 'تو معمار DevOps هستی. حداکثر ۵ مرحله عملی و کوتاه به فارسی؛ فقط فهرست.', goal + '\n' + ctx(), 300, job)
    job['plan'] = plan
    note(job, 'plan', plan)
    summary = ''
    for r in range(1, MAX_ROUNDS + 1):
        job['rounds'] = r
        phase(job, '🔁 دور ' + str(r) + ' از ' + str(MAX_ROUNDS) + ': اجرای ایجنت')
        before = job['steps']
        final = agent_round(job, goal, plan, summary)
        job['final'] = final
        phase(job, '🔎 تستر: سنجش نتیجه با شاهد')
        ok, why = verify(job, goal, final)
        job['check'] = why
        job['done'] = ok
        note(job, 'check', ('✅ ' if ok else '⏳ ') + why)
        if ok or job['steps'] == before or job['pending']:
            break
        summary = ask(PLAN, 'در ۵ خط فارسی بنویس: چه انجام شد، چه مانده و گام بعدی.', final + '\n' + why, 250, job)
    phase(job, '🛡 بازبین: نقد گزارش')
    job['review'] = ask(REVIEW, 'در ۲ خط فارسی ریسک یا نقص این گزارش را بگو.', job['final'][:1500], 120, job)
    note(job, 'review', job['review'])

def finish(job, status):
    cmds = sum(1 for e in job['ev'] if e['k'] == 'cmd')
    nxt = {'done': 'کار کامل است؛ نتیجه را بررسی کن.',
           'waiting': 'تأییدها را در تب ✋ بررسی کن، سپس ▶️ ادامه بزن.',
           'partial': '▶️ ادامه آخرین کار را بزن.',
           'error': 'خطا را در صفحه ۲ ببین و دوباره تلاش کن.'}[status]
    p1 = ['══ صفحه ۱: خلاصه اجرایی ══',
          'وضعیت: ' + STF[status],
          'هدف: ' + job['goal'][:400],
          'شروع: ' + job['start'] + '   |   پایان: ' + now(),
          'دستورهای اجراشده: ' + str(cmds) + '   |   دورها: ' + str(job['rounds']) + '   |   تأییدهای باز: ' + str(job['pending']),
          '', '▶ نتیجه:', job['final'] or '-', '',
          '🔎 تستر: ' + (job['check'] or '-'),
          '🛡 بازبین: ' + (job['review'] or '-'),
          '', 'گام بعدی: ' + nxt]
    p2 = ['══ صفحه ۲: جزئیات عملیات ══'] + [e['t'] + '  ' + e['k'] + '  ' + e['x'][:400] for e in job['ev']]
    job['p1'] = '\n'.join(p1)
    job['p2'] = '\n'.join(p2)
    q('INSERT OR REPLACE INTO runs(id,ts,mode,goal,status,p1,p2) VALUES(?,?,?,?,?,?,?)',
      (job['id'], job['start'], job['mode'], job['goal'][:300], status, job['p1'], job['p2']))
    addchat('agent', 'assistant', (job['final'] or '-') + '\n\n🔎 ' + (job['check'] or '') + '\n📄 گزارش دو صفحه‌ای در تب گزارش‌ها')

def execute(job):
    status = 'error'
    with JL:
        job['status'] = 'running'
    ACTIVE['jid'] = job['id']
    try:
        run_goal(job)
        if job['pending'] and not job['done']:
            status = 'waiting'
        elif job['done']:
            status = 'done'
        else:
            status = 'partial'
    except Exception as e:
        job['final'] = job['final'] or ('خطا: ' + str(e)[:300])
        note(job, 'err', str(e)[:300])
        status = 'error'
    finally:
        ACTIVE['jid'] = None
    finish(job, status)
    job['status'] = status
    phase(job, STF[status])
    return status

def run_locked(job):
    if RUN.locked():
        phase(job, '⏸ در صف؛ منتظر پایان کار جاری')
    with RUN:
        execute(job)

# ---------- خلبان ۲۴/۷ (فقط مدل‌های رایگان، حالت اجرا، تغییرات با تأیید) ----------
WATCH = ('[پایش فقط‌خواندنی] وضعیت سرویس‌ها (lscpd، lsws، mariadb)، دیسک، رم و خطاهای تازه journalctl را بررسی کن. '
         'هیچ تغییری نده. اگر مشکل جدی بود فقط گزارش بده.')

def tick():
    rows = q("SELECT * FROM tasks WHERE status='todo' AND attempts<3 ORDER BY priority, id LIMIT 1")
    if rows:
        t = rows[0]
        q("UPDATE tasks SET status='doing', attempts=attempts+1 WHERE id=?", (t['id'],))
        goal = t['title'] + (('\nیادداشت قبلی: ' + t['notes']) if t['notes'] else '')
        job = new_job('agent', goal, t['id'])
        execute(job)
        if job['status'] == 'done':
            new = 'done'
        elif job['status'] == 'waiting':
            new = 'waiting'
        else:
            new = 'blocked' if t['attempts'] + 1 >= 3 else 'todo'
        q('UPDATE tasks SET status=?, notes=?, done_ts=? WHERE id=?',
          (new, (job.get('final') or '')[:250], now() if new == 'done' else None, t['id']))
    elif gs('watch') == 'on':
        job = new_job('agent', WATCH)
        execute(job)

LAST = {'t': 0.0}

def autopilot():
    while True:
        time.sleep(20)
        try:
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

# ---------- Claude: بخش جدا، فقط با ارسال دستی ----------
CLAUDE_SYS = ('تو Claude هستی؛ مشاور ارشد DevOps برای سرور CyberPanel این کاربر. فارسی، دقیق و عملی. '
              'دستور را خودت اجرا نمی‌کنی؛ فقط تحلیل، برنامه و دستورهای پیشنهادی همراه با ریسک هر کدام می‌دهی. تصمیم نهایی با کاربر است.')

def claude_reply(use_ctx):
    hist = q("SELECT role,text FROM chat WHERE pane='claude' ORDER BY id DESC LIMIT 14")[::-1]
    while hist and hist[0]['role'] != 'user':
        hist.pop(0)
    sysm = CLAUDE_SYS
    if use_ctx:
        sysm += '\nوضعیت لحظه‌ای سرور:\n' + server_snapshot()
    msgs = [{'role': 'system', 'content': sysm}] + [{'role': h['role'], 'content': h['text']} for h in hist]
    r = claude.chat.completions.create(model=CLAUDE_MODEL, messages=msgs, max_tokens=1800)
    return (r.choices[0].message.content or '').strip() or '(پاسخ خالی)'

# ---------- Flask ----------
app = Flask(__name__)

@app.before_request
def guard():
    if request.path.startswith('/api/') and request.path != '/api/health':
        got = request.headers.get('X-Auth', '')
        if not hmac.compare_digest(got.encode('utf-8'), PASS.encode('utf-8')):
            return jsonify({'error': 'auth'}), 401

@app.route('/')
def index():
    return Response(PAGE, mimetype='text/html; charset=utf-8')

@app.route('/api/health')
def r_health():
    return jsonify({'ok': True, 'claude': bool(CLAUDE_MODEL)})

@app.route('/api/run', methods=['POST'])
def r_run():
    d = request.get_json(silent=True) or {}
    goal = (d.get('goal') or '').strip()
    if not goal:
        return jsonify({'error': 'پیام خالی است'}), 400
    mode = d.get('mode') if d.get('mode') in ('hybrid', 'agent', 'council') else 'hybrid'
    job = new_job(mode, goal)
    addchat('agent', 'user', goal)
    threading.Thread(target=run_locked, args=(job,), daemon=True).start()
    return jsonify({'id': job['id']})

@app.route('/api/continue', methods=['POST'])
def r_continue():
    d = request.get_json(silent=True) or {}
    rows = q('SELECT goal,p1 FROM runs ORDER BY ts DESC LIMIT 1')
    if not rows:
        return jsonify({'error': 'هنوز کاری ثبت نشده'}), 404
    mode = d.get('mode') if d.get('mode') in ('hybrid', 'agent', 'council') else 'agent'
    goal = ('ادامه و تکمیل کار قبلی تا وقتی واقعاً تمام شود. هدف قبلی: ' + rows[0]['goal']
            + '\nگزارش قبلی:\n' + (rows[0]['p1'] or '')[-1500:])
    job = new_job(mode, goal)
    addchat('agent', 'user', '▶️ ادامه آخرین کار')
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
        out = {'status': j['status'], 'phase': j['phase'], 'elapsed': int(time.time() - j['phase_t']),
               'ev': j['ev'][since:], 'next': len(j['ev']),
               'final': j['final'] if j['status'] not in ('queued', 'running') else ''}
    return jsonify(out)

@app.route('/api/live')
def r_live():
    return jsonify({'jid': ACTIVE['jid']})

@app.route('/api/chat/<pane>')
def r_chat(pane):
    if pane not in ('agent', 'claude'):
        return jsonify({'items': []})
    rows = q('SELECT role,text,ts FROM chat WHERE pane=? ORDER BY id DESC LIMIT 120', (pane,))
    return jsonify({'items': rows[::-1]})

@app.route('/api/claude', methods=['POST'])
def r_claude():
    d = request.get_json(silent=True) or {}
    msg = (d.get('msg') or '').strip()
    if not msg:
        return jsonify({'error': 'پیام خالی است'}), 400
    if not CLAUDE_MODEL:
        return jsonify({'error': 'CLAUDE_MODEL در فایل env تنظیم نشده است'}), 400
    addchat('claude', 'user', msg)
    try:
        ans = claude_reply(bool(d.get('use_ctx')))
    except Exception as e:
        ans = 'خطای Claude: ' + str(e)[:300]
    addchat('claude', 'assistant', ans)
    return jsonify({'reply': ans})

@app.route('/api/claude/clear', methods=['POST'])
def r_claude_clear():
    q("DELETE FROM chat WHERE pane='claude'")
    return jsonify({'ok': True})

@app.route('/api/status')
def r_status():
    return jsonify({'text': server_snapshot()})

@app.route('/api/tasks', methods=['GET', 'POST'])
def r_tasks():
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        t = (d.get('title') or '').strip()
        if t:
            try:
                pr = int(d.get('priority', 5) or 5)
            except (TypeError, ValueError):
                pr = 5
            q('INSERT INTO tasks(title,status,priority,attempts,notes,ts) VALUES(?,?,?,?,?,?)',
              (t[:300], 'todo', pr, 0, '', now()))
        return jsonify({'ok': True})
    return jsonify({'tasks': q("SELECT id,title,status,priority,attempts,notes,ts FROM tasks "
                               "ORDER BY CASE status WHEN 'done' THEN 1 ELSE 0 END, priority, id DESC LIMIT 300")})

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
        k = (d.get('key') or '').strip()
        v = (d.get('value') or '').strip()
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
    return jsonify({'items': q("SELECT id,ts,payload,why FROM approvals WHERE status='pending' ORDER BY ts DESC LIMIT 100")})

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
    if classify(a['payload']) == 'blocked':
        q("UPDATE approvals SET status='rejected', result='blocked' WHERE id=?", (aid,))
        return jsonify({'error': 'این دستور توسط سیاست امنیتی مسدود است'}), 400
    res = run_shell(a['payload'], 120)
    q("UPDATE approvals SET status='approved', result=? WHERE id=?",
      (json.dumps(res, ensure_ascii=False)[:4000], aid))
    addchat('agent', 'assistant', '✔ دستور تأییدشده اجرا شد:\n' + a['payload'] + '\nexit=' + str(res['exit'])
            + '\n' + ((res['out'] or res['err'])[-600:]))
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

@app.route('/api/settings', methods=['GET', 'POST'])
def r_set():
    if request.method == 'POST':
        d = request.get_json(silent=True) or {}
        for k in ('autopilot', 'watch'):
            if d.get(k) in ('on', 'off'):
                ss(k, d[k])
        if 'interval' in d:
            try:
                ss('interval', str(max(5, min(1440, int(d['interval'])))))
            except (TypeError, ValueError):
                pass
    return jsonify({'autopilot': gs('autopilot', 'off'), 'watch': gs('watch', 'off'),
                    'interval': gs('interval', '30'), 'claude': CLAUDE_MODEL or '(تنظیم نشده)'})

# ---------- صفحه ----------
PAGE = r'''<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Hoosh v12</title>
<style>
*{box-sizing:border-box;margin:0}
body{font-family:Tahoma,"Segoe UI",Arial,sans-serif;font-size:17px;background:#0b1020;color:#e5e7eb;height:100vh;display:flex;flex-direction:column;overflow:hidden}
header{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 14px;background:#111a2e;border-bottom:1px solid #22304f}
h1{font-size:19px;color:#7dd3fc;margin-inline-end:8px}
button,select,input,textarea{font:inherit;font-size:16px;border:0;border-radius:10px;padding:9px 14px;background:#1c2944;color:#e5e7eb}
button{cursor:pointer}button:hover{filter:brightness(1.15)}
.b{background:#2563eb;color:#fff}.g{background:#059669;color:#fff}.r{background:#b91c1c;color:#fff}.v{background:#7c3aed;color:#fff}.s{font-size:14px;padding:6px 11px}
#pill{margin-inline-start:auto;padding:7px 14px;border-radius:999px;background:#1c2944;font-size:15px;max-width:60%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#pill.run{background:#92400e;color:#fff}
nav{display:flex;gap:6px;padding:8px 12px;flex-wrap:wrap;border-bottom:1px solid #22304f}
nav button.on{background:#7c3aed;color:#fff}
main{flex:1;display:flex;min-height:0}
#left{flex:1;display:flex;flex-direction:column;min-width:0}
#view{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.bub{max-width:88%;padding:12px 15px;border-radius:14px;white-space:pre-wrap;line-height:1.9}
.bub.u{align-self:flex-start;background:#1d4ed8;color:#fff}
.bub.a{align-self:flex-end;background:#1c2944}
.bub.c{align-self:flex-end;background:#3b1d5c;border:1px solid #7c3aed}
.card{background:#131d33;border:1px solid #22304f;border-radius:14px;padding:14px;width:100%}
.card h3{font-size:18px;color:#7dd3fc;margin-bottom:10px}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:10px 0;border-bottom:1px dashed #22304f}
.tag{font-size:14px;padding:3px 10px;border-radius:8px;background:#2a3757}
.queued,.running{background:#2563eb}.done{background:#059669}.partial{background:#92400e}.waiting{background:#f59e0b;color:#111}.blocked,.error{background:#b91c1c}.todo{background:#334155}
.dn{text-decoration:line-through;color:#64748b}
.meta{color:#94a3b8;font-size:14px}
pre{white-space:pre-wrap;line-height:1.9;font-size:16px;background:#070b16;padding:12px;border-radius:10px;width:100%}
.qk{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px}
#bar{display:flex;flex-wrap:wrap;gap:8px;padding:10px 12px;border-top:1px solid #22304f;background:#111a2e;align-items:flex-end}
#inp{flex:1;min-width:200px;min-height:48px;max-height:160px;resize:vertical}
#right{width:440px;display:flex;flex-direction:column;border-inline-start:1px solid #22304f;background:#0a0f1d}
#right h2{font-size:17px;padding:12px;color:#7dd3fc;border-bottom:1px solid #22304f;display:flex;justify-content:space-between;align-items:center;gap:8px}
#con{flex:1;overflow-y:auto;padding:10px}
.ev{padding:8px 10px;border-radius:10px;margin-bottom:7px;white-space:pre-wrap;background:#121b30;border-inline-start:4px solid #334155;line-height:1.8;font-size:16px}
.ev b{display:block;font-size:14px;color:#94a3b8;font-weight:normal}
.ev.cmd{border-color:#fbbf24;direction:ltr;text-align:left;font-family:Consolas,monospace;font-size:14px}
.ev.out{border-color:#34d399;direction:ltr;text-align:left;font-family:Consolas,monospace;font-size:14px}
.ev.err{border-color:#f87171}.ev.check{border-color:#f0abfc}.ev.model{border-color:#7dd3fc}.ev.approval{border-color:#fb923c}.ev.plan{border-color:#c4b5fd}.ev.think{border-color:#64748b}.ev.info{border-color:#60a5fa}
#mob{display:none}
#mob.off,#right.off{display:none!important}
#login{position:fixed;inset:0;background:rgba(5,8,16,.92);display:none;align-items:center;justify-content:center;z-index:99}
#login .card{max-width:380px;text-align:center}
@media(max-width:950px){#right{display:none;position:fixed;inset:0;width:100%;z-index:9}#right.open{display:flex}#mob{display:inline-block}}
</style></head><body>
<header>
<h1>🧠 Hoosh v' + VERSION + '</h1>
<span id="pill">آماده</span>
<button id="mob" class="v s">🖥 کنسول</button>
<button id="mic" onclick="mic()">🎤 صحبت</button>
<button id="spk" onclick="toggleSpk()">🔊 صدا روشن</button>
</header>
<nav id="nav"></nav>
<main>
<section id="left">
<div id="view"></div>
<div id="bar">
<select id="mode"><option value="hybrid">🧠 هیبرید: شورا + اجرا + تستر</option><option value="agent">🤖 فقط اجرا (کم‌توکن)</option><option value="council">🏛 فقط مشورت شورا</option></select>
<label id="ctxl" class="meta" style="display:none"><input type="checkbox" id="ctx" style="width:auto"> همراه با وضعیت لحظه‌ای سرور</label>
<textarea id="inp" placeholder="هدف یا سؤال را بنویس (Enter = ارسال، Shift+Enter = خط جدید)"></textarea>
<button id="sendb" class="b" onclick="send()">ارسال</button>
</div>
</section>
<aside id="right">
<h2><span>🖥 کنسول زنده: الان چه کار می‌کنم</span><button class="r s" onclick="$('right').classList.remove('open')">بستن</button></h2>
<div id="con"></div>
</aside>
</main>
<div id="login"><div class="card"><h3>ورود به Hoosh</h3><p class="meta">رمز HOOSH_PASS را وارد کن</p>
<input id="lpass" type="password" style="width:100%;margin:12px 0" onkeydown="if(event.key==='Enter')doLogin()">
<button class="b" style="width:100%" onclick="doLogin()">ورود</button></div></div>
<script>
var $=function(i){return document.getElementById(i)};
var K=localStorage.getItem('hk')||'',cur='agent',jid=null,since=0,timer=null,liveT=null,busy=false,spk=true,lastMsg='';
var TABS=[['agent','🤖 ایجنت'],['claude','🟣 Claude'],['tasks','✅ تسک‌ها'],['appr','✋ تأییدها'],['mem','🧠 حافظه'],['reps','📄 گزارش‌ها'],['set','⚙️ تنظیمات']];
var ST={queued:'⏳ در صف',running:'⏳ در حال کار',done:'✅ کامل شد',partial:'⏳ ناتمام — ▶️ ادامه بزن',waiting:'✋ منتظر تأیید تو',error:'❌ خطا'};
var LBL={info:'ℹ️ وضعیت',plan:'📋 برنامه',model:'🧠 نظر مدل',cmd:'🔧 اجرا',out:'📤 نتیجه',check:'🔎 تستر',review:'🛡 بازبین',approval:'✋ نیاز به تأیید',think:'⏳ مدل در حال فکر',err:'❌ خطا'};

function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
function btn(c,label,fn){var b=el('button',c,label);b.onclick=fn;return b}
function pill(t,run){var p=$('pill');p.textContent=t;p.className=run?'run':''}
function api(p,o){
  o=o||{};
  o.headers=Object.assign({'Content-Type':'application/json','X-Auth':K},o.headers||{});
  return fetch(p,o).then(function(r){
    if(r.status===401){showLogin();throw new Error('auth')}
    return r.json().catch(function(){return {error:'پاسخ نامعتبر از سرور (کد '+r.status+')'}});
  });
}
function showLogin(){$('login').style.display='flex';setTimeout(function(){$('lpass').focus()},50)}
function doLogin(){var v=$('lpass').value.trim();if(!v)return;K=v;localStorage.setItem('hk',v);$('login').style.display='none';boot()}

function boot(){
  nav();render();attachLive();
  if(!liveT)liveT=setInterval(attachLive,4000);
  api('/api/status').then(function(d){addEv({t:'',k:'info',x:d.text||''})}).catch(function(){});
}
function attachLive(){if(jid)return;api('/api/live').then(function(d){if(d&&d.jid)startJob(d.jid)}).catch(function(){})}

function nav(){var n=$('nav');n.innerHTML='';TABS.forEach(function(t){var b=el('button','',t[1]);if(t[0]===cur)b.className='on';b.onclick=function(){cur=t[0];nav();render()};n.appendChild(b)})}
function render(){
  var ag=cur==='agent';
  $('right').classList.toggle('off',!ag);
  $('mob').classList.toggle('off',!ag);
  $('bar').style.display=(ag||cur==='claude')?'flex':'none';
  $('mode').style.display=ag?'':'none';
  $('ctxl').style.display=cur==='claude'?'':'none';
  $('inp').placeholder=cur==='claude'?'سؤال از Claude (فقط با ارسال تو)…':'هدف یا سؤال را بنویس (Enter = ارسال)';
  ({agent:vAgent,claude:vClaude,tasks:vTasks,appr:vAppr,mem:vMem,reps:vReps,set:vSet})[cur]();
}

function addEv(e){var d=el('div','ev '+e.k);d.appendChild(el('b','',(e.t?e.t+'  ':'')+(LBL[e.k]||e.k)));d.appendChild(document.createTextNode(e.x));var c=$('con');c.appendChild(d);c.scrollTop=c.scrollHeight}
function startJob(id){jid=id;since=0;$('con').innerHTML='';pill('⏳ در حال کار…',true);clearInterval(timer);timer=setInterval(poll,700);poll()}
function stopJob(s){clearInterval(timer);timer=null;jid=null;pill(ST[s]||s,false)}
function poll(){
  if(!jid||busy)return;
  busy=true;var id=jid;
  api('/api/job/'+id+'?since='+since).then(function(d){
    busy=false;
    if(id!==jid)return;
    if(d.error){stopJob('error');return}
    (d.ev||[]).forEach(addEv);
    since=d.next;
    if(d.status==='queued'||d.status==='running'){pill('⏳ '+d.phase+' · '+d.elapsed+' ثانیه',true);return}
    stopJob(d.status);
    if(cur==='agent')vAgent();
    speak(d.final||'');
  }).catch(function(){busy=false});
}

function speak(t){
  if(!spk||!window.speechSynthesis||!t)return;
  try{
    speechSynthesis.cancel();
    var u=new SpeechSynthesisUtterance(t.slice(0,220));
    var vs=speechSynthesis.getVoices();
    for(var i=0;i<vs.length;i++){if(/^fa/i.test(vs[i].lang)){u.voice=vs[i];break}}
    u.lang='fa-IR';speechSynthesis.speak(u);
  }catch(e){}
}
function toggleSpk(){spk=!spk;$('spk').textContent=spk?'🔊 صدا روشن':'🔇 صدا خاموش';if(spk)speak('صدا روشن شد')}
function mic(){
  var S=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!S){alert('این مرورگر تشخیص گفتار ندارد. از Chrome استفاده کن.');return}
  var r=new S();r.lang='fa-IR';r.interimResults=false;
  $('mic').className='r';
  r.onresult=function(e){$('inp').value=e.results[0][0].transcript;$('mic').className='';send()};
  r.onerror=function(e){$('mic').className='';alert('خطای میکروفون: '+e.error)};
  r.onend=function(){$('mic').className=''};
  r.start();
}

function quick(txt){$('inp').value=txt;send()}
function cont(){
  if(jid){alert('یک کار در حال اجراست');return}
  api('/api/continue',{method:'POST',body:JSON.stringify({mode:$('mode').value})}).then(function(d){
    if(d.error){alert(d.error);return}
    vAgent();startJob(d.id);
  }).catch(function(){});
}
function send(){
  var t=$('inp').value.trim();
  if(!t)return;
  if(cur==='claude'){sendClaude(t);return}
  if(cur!=='agent'){cur='agent';nav();render()}
  if(jid){alert('یک کار در حال اجراست؛ صبر کن تا کنسول کامل شود');return}
  $('inp').value='';
  api('/api/run',{method:'POST',body:JSON.stringify({goal:t,mode:$('mode').value})}).then(function(d){
    if(d.error){alert(d.error);$('inp').value=t;return}
    vAgent();startJob(d.id);
  }).catch(function(){$('inp').value=t});
}
function sendClaude(t){
  $('inp').value='';
  var v=$('view');
  v.appendChild(el('div','bub u',t));
  v.appendChild(el('div','bub c','… Claude در حال پاسخ است'));
  v.scrollTop=v.scrollHeight;
  pill('🟣 Claude در حال پاسخ…',true);
  api('/api/claude',{method:'POST',body:JSON.stringify({msg:t,use_ctx:$('ctx').checked})}).then(function(d){
    pill('آماده',false);
    if(d.error)alert(d.error);
    vClaude();
  }).catch(function(){pill('آماده',false);vClaude()});
}

function vAgent(){
  api('/api/chat/agent').then(function(d){
    var v=$('view');v.innerHTML='';
    var qk=el('div','qk');
    [['📊 وضعیت کامل','وضعیت کامل سرور را بررسی کن: سرویس‌ها، دیسک، رم، لود؛ و گزارش فارسی بده'],
     ['🔧 سرویس‌های خراب','سرویس‌های خراب را پیدا کن؛ اگر رفعش امن است انجام بده و نتیجه را با شاهد گزارش کن'],
     ['📁 پروژه‌ها','پروژه‌های ~/apps را بررسی کن و وضعیت git هرکدام را گزارش بده'],
     ['💾 دیسک','فضای دیسک و بزرگ‌ترین پوشه‌ها را پیدا کن و گزارش بده'],
     ['🚨 خطاها','آخرین خطاهای مهم سرویس‌ها را از journalctl خلاصه کن']
    ].forEach(function(x){qk.appendChild(btn('s',x[0],function(){quick(x[1])}))});
    qk.appendChild(btn('v s','▶️ ادامه آخرین کار',cont));
    v.appendChild(qk);
    (d.items||[]).forEach(function(m){v.appendChild(el('div','bub '+(m.role==='user'?'u':'a'),m.text))});
    v.scrollTop=v.scrollHeight;
  }).catch(function(){});
}

function vClaude(){
  api('/api/chat/claude').then(function(d){
    var v=$('view');v.innerHTML='';
    var h=el('div','card');
    h.appendChild(el('div','meta','🟣 Claude: بخش جدا و مشاور اضطراری. هیچ ایجنت رایگانی به آن وصل نیست و فقط با ارسال دستی تو پاسخ می‌دهد. دستور اجرا نمی‌کند؛ دستورهای پیشنهادی را خودت بررسی و اجرا کن.'));
    h.appendChild(btn('r s','پاک کردن گفتگوی Claude',function(){
      if(confirm('گفتگوی Claude پاک شود؟'))api('/api/claude/clear',{method:'POST'}).then(vClaude);
    }));
    v.appendChild(h);
    (d.items||[]).forEach(function(m){v.appendChild(el('div','bub '+(m.role==='user'?'u':'c'),m.text))});
    v.scrollTop=v.scrollHeight;
  }).catch(function(){});
}

function vTasks(){
  api('/api/tasks').then(function(d){
    var v=$('view');v.innerHTML='';
    var c=el('div','card');
    c.appendChild(el('h3','','✅ تسک‌بورد — اگر خلبان روشن باشد، تسک‌های باز را یکی‌یکی تا تکمیل انجام می‌دهد'));
    var f=el('div','row');
    var ti=el('input');ti.placeholder='عنوان تسک…';ti.style.flex='1';
    var pr=el('select');
    [1,3,5,7,9].forEach(function(p){var o=el('option','','اولویت '+p);o.value=p;if(p===5)o.selected=true;pr.appendChild(o)});
    f.appendChild(ti);f.appendChild(pr);
    f.appendChild(btn('b','افزودن',function(){
      if(!ti.value.trim())return;
      api('/api/tasks',{method:'POST',body:JSON.stringify({title:ti.value,priority:pr.value})}).then(vTasks);
    }));
    c.appendChild(f);
    (d.tasks||[]).forEach(function(t){
      var r=el('div','row');
      var k=el('input');k.type='checkbox';k.checked=t.status==='done';
      k.onchange=function(){api('/api/tasks/'+t.id,{method:'POST',body:JSON.stringify({status:k.checked?'done':'todo'})}).then(vTasks)};
      r.appendChild(k);
      r.appendChild(el('span','tag '+t.status,t.status));
      r.appendChild(el('span',t.status==='done'?'dn':'',t.title));
      r.appendChild(el('span','meta','#'+t.id+' · تلاش '+t.attempts));
      if(t.notes)r.appendChild(el('div','meta',t.notes));
      if(t.status==='waiting'||t.status==='blocked'){
        r.appendChild(btn('g s','↺ دوباره',function(){api('/api/tasks/'+t.id,{method:'POST',body:JSON.stringify({status:'todo'})}).then(vTasks)}));
      }
      r.appendChild(btn('r s','حذف',function(){api('/api/tasks/'+t.id,{method:'DELETE'}).then(vTasks)}));
      c.appendChild(r);
    });
    v.appendChild(c);
  }).catch(function(){});
}

function vAppr(){
  api('/api/approvals').then(function(d){
    var v=$('view');v.innerHTML='';
    var c=el('div','card');
    c.appendChild(el('h3','','✋ تأییدها — هیچ دستور تغییردهنده‌ای بدون تأیید تو اجرا نمی‌شود'));
    if(lastMsg)c.appendChild(el('pre','',lastMsg));
    var it=d.items||[];
    if(!it.length)c.appendChild(el('div','meta','صف خالی است'));
    it.forEach(function(a){
      var r=el('div','row');r.style.flexDirection='column';r.style.alignItems='stretch';
      r.appendChild(el('div','meta',a.ts+'  ·  '+a.why));
      r.appendChild(el('pre','',a.payload));
      var bt=el('div','row');
      bt.appendChild(btn('g','✔ تأیید و اجرا',function(){
        api('/api/approvals/'+a.id,{method:'POST',body:JSON.stringify({action:'approve'})}).then(function(x){
          lastMsg=x.error?('خطا: '+x.error):(x.msg+'\n'+((x.result&&(x.result.out||x.result.err))||''));
          vAppr();
        });
      }));
      bt.appendChild(btn('r','✖ رد',function(){
        api('/api/approvals/'+a.id,{method:'POST',body:JSON.stringify({action:'reject'})}).then(function(){lastMsg='';vAppr()});
      }));
      r.appendChild(bt);c.appendChild(r);
    });
    v.appendChild(c);
  }).catch(function(){});
}

function vMem(){
  api('/api/memory').then(function(d){
    var v=$('view');v.innerHTML='';
    var c=el('div','card');
    c.appendChild(el('h3','','🧠 حافظه بلندمدت — ایجنت این‌ها را در هر کار می‌بیند'));
    var f=el('div','row');
    var kk=el('input');kk.placeholder='کلید (مثلاً دامنه.اصلی)';
    var vv=el('input');vv.placeholder='مقدار';vv.style.flex='1';
    f.appendChild(kk);f.appendChild(vv);
    f.appendChild(btn('b','ذخیره',function(){
      if(!kk.value.trim()||!vv.value.trim())return;
      api('/api/memory',{method:'POST',body:JSON.stringify({key:kk.value,value:vv.value})}).then(vMem);
    }));
    c.appendChild(f);
    (d.items||[]).forEach(function(m){
      var r=el('div','row');
      r.appendChild(el('b','',m.k));r.appendChild(el('span','',m.v));
      r.appendChild(btn('r s','×',function(){api('/api/memory/'+encodeURIComponent(m.k),{method:'DELETE'}).then(vMem)}));
      c.appendChild(r);
    });
    v.appendChild(c);
  }).catch(function(){});
}

function vReps(){
  api('/api/runs').then(function(d){
    var v=$('view');v.innerHTML='';
    var c=el('div','card');
    c.appendChild(el('h3','','📄 گزارش‌ها — ماندگار؛ با ری‌استارت یا توسعه پاک نمی‌شوند'));
    (d.runs||[]).forEach(function(r){
      var row=el('div','row');row.style.cursor='pointer';
      row.appendChild(el('span','tag '+r.status,ST[r.status]||r.status));
      row.appendChild(el('span','',r.goal.slice(0,110)));
      row.appendChild(el('span','meta',r.ts));
      row.onclick=function(){showRun(r.id)};
      c.appendChild(row);
    });
    if(!(d.runs||[]).length)c.appendChild(el('div','meta','هنوز گزارشی نیست'));
    v.appendChild(c);
  }).catch(function(){});
}
function showRun(id){
  api('/api/run/'+id).then(function(d){
    var v=$('view');v.innerHTML='';
    v.appendChild(btn('','← بازگشت',vReps));
    v.appendChild(el('h3','','📄 صفحه ۱: خلاصه اجرایی'));
    v.appendChild(el('pre','',d.p1||''));
    v.appendChild(el('h3','','📄 صفحه ۲: جزئیات عملیات'));
    v.appendChild(el('pre','',d.p2||''));
  }).catch(function(){});
}

function vSet(){
  api('/api/settings').then(function(s){
    var v=$('view');v.innerHTML='';
    var c=el('div','card');
    c.appendChild(el('h3','','⚙️ تنظیمات'));
    function tog(label,key,note){
      var r=el('div','row');r.appendChild(el('span','',label));
      var on=s[key]==='on';
      r.appendChild(btn(on?'g':'r',on?'روشن ✔':'خاموش',function(){
        var o={};o[key]=on?'off':'on';
        api('/api/settings',{method:'POST',body:JSON.stringify(o)}).then(vSet);
      }));
      if(note)r.appendChild(el('div','meta',note));
      c.appendChild(r);
    }
    tog('🛩 خلبان ۲۴/۷ (تسک‌های باز را تا تکمیل انجام می‌دهد)','autopilot','خلبان فقط از مدل‌های رایگان و حالت اجرا استفاده می‌کند. Claude هیچ‌وقت خودکار صدا زده نمی‌شود. دستورهای تغییردهنده همیشه به تأییدها می‌روند.');
    tog('👁 پایش دوره‌ای فقط‌خواندنی (وقتی تسکی نیست)','watch');
    var r=el('div','row');r.appendChild(el('span','','⏱ فاصلهٔ خلبان (دقیقه):'));
    var iv=el('input');iv.type='number';iv.min='5';iv.value=s.interval;iv.style.width='110px';
    r.appendChild(iv);
    r.appendChild(btn('b','ذخیره',function(){
      api('/api/settings',{method:'POST',body:JSON.stringify({interval:iv.value})}).then(vSet);
    }));
    c.appendChild(r);
    c.appendChild(el('div','row','🟣 مدل Claude: '+s.claude));
    v.appendChild(c);
  }).catch(function(){});
}

$('inp').addEventListener('keydown',function(e){if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send()}});
$('mob').onclick=function(){$('right').classList.add('open')};
window.addEventListener('load',boot);
</script></body></html>'''

if __name__ == '__main__':
    threading.Thread(target=autopilot, daemon=True).start()
    kw = {'host': '0.0.0.0', 'port': PORT, 'threaded': True}
    if os.path.exists(CERT) and os.path.exists(PKEY):
        kw['ssl_context'] = (CERT, PKEY)
    else:
        kw['port'] = 8085
    print('Hoosh v12 on port', kw['port'], 'ssl' if 'ssl_context' in kw else 'plain', flush=True)
    app.run(**kw)
