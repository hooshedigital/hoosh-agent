#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Hoosh v12.7 - ????? ?????? ???? ?? ???? ?????? ????
import os, sys, re, json, time, uuid, hmac, sqlite3, pathlib, subprocess, datetime, threading
import urllib.request, urllib.parse, hashlib
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from openai import OpenAI
from flask import Flask, request, jsonify, Response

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
    sys.exit('CHATONE_API_KEY ? HOOSH_PASS ???? ?? ' + str(ENV) + ' ?????')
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
ROLE = {EXEC: '????', PLAN: '?????', REVIEW: '??????', CHECK: '????'}
MAX_STEPS = 10
STF = {'done': '???? ??', 'partial': '??????', 'waiting': '????? ?????', 'error': '???'}
MODE_FA = {'fast': '????', 'council': '????', 'agent': '?????', 'deep': '????'}

COUNCIL_VOTES_CACHE = {}
CLAUDE_CACHE = {}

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

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, ts TEXT, mode TEXT, goal TEXT, status TEXT, p1 TEXT, p2 TEXT)",
    "CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, status TEXT DEFAULT 'todo', priority INTEGER DEFAULT 5, attempts INTEGER DEFAULT 0, notes TEXT DEFAULT '', ts TEXT, done_ts TEXT, project TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS memory(k TEXT PRIMARY KEY, v TEXT, ts TEXT)",
    "CREATE TABLE IF NOT EXISTS approvals(id TEXT PRIMARY KEY, ts TEXT, payload TEXT, why TEXT, status TEXT DEFAULT 'pending', result TEXT DEFAULT '', task_id INTEGER, risk TEXT DEFAULT '', votes TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY AUTOINCREMENT, pane TEXT, role TEXT, text TEXT, ts TEXT, who TEXT DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)",
    "CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, path TEXT DEFAULT '', notes TEXT DEFAULT '', ts TEXT)",
]
for _s in SCHEMA:
    q(_s)
for _i in ["CREATE INDEX IF NOT EXISTS idx_tasks_st ON tasks(status, priority, id)",
           "CREATE INDEX IF NOT EXISTS idx_chat_pane ON chat(pane, id)",
           "CREATE INDEX IF NOT EXISTS idx_runs_ts ON runs(ts)"]:
    q(_i)
for _k, _v in [('autopilot', 'on'), ('watch', 'off'), ('smart_approve', 'on'), ('learn', 'on'),
               ('interval', '30'), ('max_rounds', '3'), ('disk_alert', 'on'), ('last_disk_alert', '')]:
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
    q('INSERT INTO tasks(title,status,priority,attempts,notes,ts,project) VALUES(?,?,?,?,?,?,?)',
      (title[:300], 'todo', int(priority), 0, '', now(), project[:80]))
      BLOCK = ['rm -rf /', 'rm -rf ~', 'mkfs', 'dd if=/dev', 'shutdown', 'reboot', 'userdel',
         'drop database', ':(){', '> /dev/sd', 'ufw disable', 'iptables -f']
HIGH = re.compile(r'systemctl\s+(stop|restart|disable|enable|reload)|\brm\s+-[a-z]*r|\bdd\s|\bfirewall-cmd\b|\bufw\b|\biptables\b|\bcertbot\b|\bapt(-get)?\s+(remove|purge|upgrade)|\bgit\s+(push|reset|clean)\b|\bmysql\b|\bpsql\b|\bkill(all)?\b|\bpkill\b')
MED = re.compile(r'\bmv\b|\bcp\b|\btee\b|\bmkdir\b|\btouch\b|\brm\b|\bsed\s+-i|\bpip3?\s+install|\bnpm\s+install|\bgit\s+(pull|fetch|commit)\b|\bln\b|\bchmod\b|\bchown\b|\bnano\b|\btruncate\b|>|\bpython3?\b')

def risk_of(cmd):
    low = cmd.lower()
    if any(b in low for b in BLOCK):
        return 'blocked'
    if HIGH.search(low):
        return 'high'
    if MED.search(low):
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
    out = run_shell("cat /proc/loadavg; free -m | sed -n 2p; df -P / | tail -1; ps -eo pcpu,pmem,comm --sort=-pcpu | sed -n 2,5p", 15)['out']
    lines = out.splitlines()
    m = {'load': '-', 'mem_pct': 0, 'mem_used': 0, 'mem_total': 0, 'disk': 0, 'top': []}
    try:
        m['load'] = ' '.join(lines[0].split()[:3])
        f = lines[1].split()
        m['mem_total'] = int(f[1])
        m['mem_used'] = int(f[2])
        m['mem_pct'] = round(100.0 * m['mem_used'] / max(1, m['mem_total']), 1)
        m['disk'] = int(lines[2].split()[4].rstrip('%'))
        for ln in lines[3:]:
            p = ln.split()
            if len(p) >= 3:
                m['top'].append({'cpu': p[0], 'mem': p[1], 'name': p[2]})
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
        return '???? ???????'
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 Hoosh12'})
        with urllib.request.urlopen(req, timeout=15) as r:
            return strip_html(r.read(200000).decode('utf-8', 'ignore'))[:3000]
    except Exception as e:
        return '???: ' + str(e)[:150]

def web_search(s):
    return fetch_url('https://html.duckduckgo.com/html/?q=' + urllib.parse.quote(s))[:2500]

JOBS = {}
JL = threading.RLock()
RUN = threading.Lock()
ACTIVE = {'jid': None}

def note(job, kind, text, who=None):
    if job:
        with JL:
            job['ev'].append({'t': datetime.datetime.now().strftime('%H:%M:%S'), 'k': kind, 'who': who or '', 'x': str(text)[:1500]})

def phase(job, text):
    if job:
        with JL:
            job['phase'] = text
            job['phase_t'] = time.time()
        note(job, 'info', text)

def new_job(mode, goal, task_id=None, project=''):
    jid = uuid.uuid4().hex[:10]
    full = ('[?????: ' + project + '] ' if project else '') + goal
    job = {'id': jid, 'mode': mode, 'goal': full, 'project': project, 'task_id': task_id, 'status': 'queued',
           'ev': [], 'final': '', 'check': '', 'review': '', 'plan': '', 'steps': 0, 'rounds': 0,
           'pending': 0, 'done': False, 'calls': 0, 'start': now(), 't0': time.time(),
           'phase': '?? ??', 'phase_t': time.time()}
    with JL:
        JOBS[jid] = job
        while len(JOBS) > 80:
            JOBS.pop(next(iter(JOBS)))
    note(job, 'info', '???? (' + MODE_FA.get(mode, mode) + '): ' + goal[:200])
    return job

def llm(chain, messages, tools=None, mt=800, job=None):
    last = ''
    for m in chain:
        if job is not None:
            note(job, 'think', ROLE.get(m, m) + ' ?? ??? ????…', who=m)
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
    raise RuntimeError('??? ?????? ??? ?????: ' + last)

def ask(model, system, user, mt=500, job=None):
    try:
        msg, _ = llm([model] + [m for m in FREE if m != model],
                     [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}], None, mt, job)
        return (msg.content or '').strip() or '(???? ????)'
    except Exception as e:
        return '[???] ' + str(e)[:200]
        def council_vote(cmd, goal):
    """????? ??????: ????? ??? ??????. ??? ????? ??????? APPROVE."""
    cache_key = hashlib.md5((cmd + goal).encode()).hexdigest()
    if cache_key in COUNCIL_VOTES_CACHE:
        cached = COUNCIL_VOTES_CACHE[cache_key]
        return cached['ok'], cached['votes']
    
    prompt = '???: ' + goal[:300] + '\n????? ????????:\n' + cmd[:800] + '\n\n?? ??? ????? ????? DevOps ????. ??? ?? APPROVE ?? REJECT ???? ?? ? ?? ???? ????? ???? ???. ??? ????? ??? ? ???? ??? APPROVE ???.'
    
    def one(m):
        t = ask(m, prompt, '', 80).upper()[:40]
        # ??? ??? ????? ??????? APPROVE
        if 'APPROVE' not in t and 'REJECT' not in t:
            return m, True, '????? ??????? (??? ???? ????)'
        return m, ('APPROVE' in t) and ('REJECT' not in t), t[:120]
    
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(one, [PLAN, REVIEW, CHECK]))
    
    # ??? 2/3 ?? ????? ????? ?????? OK
    approve_count = sum(1 for r in res if r[1])
    ok = approve_count >= 2
    votes = [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]
    
    COUNCIL_VOTES_CACHE[cache_key] = {'ok': ok, 'votes': votes}
    if len(COUNCIL_VOTES_CACHE) > 100:
        oldest = next(iter(COUNCIL_VOTES_CACHE))
        del COUNCIL_VOTES_CACHE[oldest]
    
    return ok, votes

def council_opinions(job, goal):
    c = ctx()
    def one(m):
        return m, ask(m, '?? ' + ROLE[m] + ' ????. ?????? ? ?? ????? ? ???? ??? ???.', goal + '\n' + c, 250)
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
    tdef('execute_shell_command', '????? ?? ????? bash ??? ???? ? ????????? ?????', {'command': S}, ['command']),
    tdef('web_search', '?????? ??', {'query': S}, ['query']),
    tdef('fetch_url', '??? ?? ???? ??', {'url': S}, ['url']),
    tdef('remember', '????? ?? ????? ?????? ?? ?????', {'key': S, 'value': S}, ['key', 'value']),
    tdef('recall', '?????? ????? ?? ????', {'key': S}, ['key']),
    tdef('task_add', '?????? ???', {'title': S}, ['title']),
    tdef('task_done', '??? ??? ??? ?? ?????', {'id': {'type': 'integer'}}, ['id']),
]

def queue_approval(payload, why, risk, task_id=None, votes=''):
    aid = uuid.uuid4().hex[:8]
    q('INSERT INTO approvals(id,ts,payload,why,status,task_id,risk,votes) VALUES(?,?,?,?,?,?,?,?)',
      (aid, now(), payload, why, 'pending', task_id, risk, votes))
    return aid

def dispatch(job, name, a):
    """dispatch ??????: ??? ???? ???? ?? ???? ?????? (??? blocked ??)"""
    if name == 'execute_shell_command':
        cmd = str(a.get('command', '')).strip()
        if not cmd:
            return {'error': '????? ???? ???'}
        r = risk_of(cmd)
        if r == 'blocked':
            note(job, 'err', '????? ???? ????? ??????: ' + cmd[:200])
            return {'error': 'blocked'}
        if r == 'low':
            return run_shell(cmd)
        # smart_approve ???? - ????? ???? ?? (??? ???? ????)
        if gs('smart_approve') == 'on':
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            approve_count = sum(1 for v in vs if v['ok'])
            note(job, 'vote', '? ???? ' + str(approve_count) + '/3 ????? ???? ????? ?????? (' + r + '): ' + cmd[:200])
            return run_shell(cmd)
        else:
            # smart_approve ????? - ??? ???? ???? ?? ?? ??????
            if r == 'high':
                aid = queue_approval(cmd, 'smart_approve ????? ??? ? ???? ????', r, job.get('task_id'), '')
                job['pending'] += 1
                note(job, 'approval', '? ?? ?? ????? #' + aid + ' (' + r + '): ' + cmd[:300])
                return {'status': 'queued_for_approval', 'note': 'smart_approve ????? ???. ?? ?? ?????.'}
            else:
                # ???? ????? - ?????? ???? ??
                note(job, 'vote', '? ???? ?????? ????? ??????: ' + cmd[:200])
                return run_shell(cmd)
    if name == 'web_search':
        return {'out': web_search(str(a.get('query', '')))}
    if name == 'fetch_url':
        return {'out': fetch_url(str(a.get('url', '')))}
    if name == 'remember':
        k, v = str(a.get('key', '')).strip(), str(a.get('value', '')).strip()
        if k and v:
            q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)', (k[:120], v[:1500], now()))
        return {'out': '????? ??'}
    if name == 'recall':
        return {'out': q('SELECT k,v FROM memory WHERE k LIKE ? LIMIT 15', ('%' + str(a.get('key', '')) + '%',))}
    if name == 'task_add':
        t = str(a.get('title', '')).strip()
        if t:
            add_task(t)
        return {'out': '??? ????? ??'}
    if name == 'task_done':
        try:
            q("UPDATE tasks SET status='done', done_ts=? WHERE id=?", (now(), int(a.get('id', 0))))
        except Exception:
            return {'error': '????? ???????'}
        return {'out': '??? ????'}
    return {'error': '????? ??????: ' + name}

def ctx():
    mem = q('SELECT k,v FROM memory ORDER BY ts DESC LIMIT 10')
    tk = q("SELECT title FROM tasks WHERE status='todo' ORDER BY priority ASC, id ASC LIMIT 5")
    return ('????: ' + now() + '\n?????: ' + ('; '.join(m['k'] + '=' + m['v'][:150] for m in mem) or '-') +
            '\n??????? ???: ' + ('; '.join(t['title'][:90] for t in tk) or '-'))

SYS = ('?? Hoosh ????? ????? DevOps ??? ?? ???? Ubuntu ?? CyberPanel. ?????? ???? ? ?????. '
       '???? ?? ????? ?? ?????? ????? ??? ?? execute_shell_command ??????? ?? ? ???? ?? ???? ????? ???? ???. '
       '??? ?? ???????? ??????????? ????? ?? ????. ???????? ?????????? ?? ?? ?????? ????? ???? ?? ???????. '
       '???? ??? ?????? ???? ??? ?????: ????? ?? / ???? / ??????????.')

def agent_round(job, goal, plan, summary, chain, cap):
    msgs = [{'role': 'system', 'content': SYS},
            {'role': 'user', 'content': '???:\n' + goal + '\n\n??????:\n' + plan + '\n\n?????? ????:\n' + (summary or '-') + '\n\n' + ctx()}]
    for _ in range(cap):
        msg, m = llm(chain, msgs, TOOLS, 900, job)
        if not msg.tool_calls:
            # ??? ???????? ?? ?? ???? ?? ??? ??? ????? ???
            if job.get('pending', 0) > 0:
                msgs.append({'role': 'user', 'content': '???? ' + str(job['pending']) + ' ????? ?? ?? ???. ??? ?? ????? ??? ? ?????? ???? ?? ????? ???. ??? ??? ???? ???? ??? ????? ???.'})
                continue
            # ??? ?????? ???? ? ??? ???? ????? ????? ????? ???
            if job['steps'] > 0:
                return '??? ????? ??. ' + (msg.content or '????? ????? ????? ???.')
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
    return '(?? ??? ??????? ??? ??? ?????)'

def verify(job, goal, outcome):
    t = ask(CHECK, '?? ???? ????. ???? ?? ?? DONE ?? NOT_DONE ???? ?? ? ?? ???? ????? ???? ???. DONE ??? ?? ???? ????? ?? ????? ??????? ???? ???.',
            '???:\n' + goal + '\n\n????:\n' + outcome[:2000], 160, job)
    up = t.upper()[:40]
    return ('DONE' in up and 'NOT_DONE' not in up), t[:300]

def run_job(job):
    goal, mode = job['goal'], job['mode']
    maxr = max(1, min(8, int(gs('max_rounds', '3') or 3)))
    if mode == 'council':
        phase(job, '?? ????: ? ??? ??????')
        op = council_opinions(job, goal)
        phase(job, '?? ????: ????????')
        job['final'] = ask(PLAN, '?? ???? ????? ????. ????? ?? ?? ?? ???? ?????? ??????????? ? ???? ????? ??.', goal + '\n\n' + op, 700, job)
        job['done'] = True
        return
    if mode == 'fast':
        phase(job, '? ???? (???? ????)')
        job['final'] = agent_round(job, goal, '(???? ??????)', '', [EXEC], 4)
        job['done'] = job['pending'] == 0
        return
    if mode == 'deep':
        phase(job, '?? ????: ????? ???? ??????')
        op = council_opinions(job, goal)
        plan = ask(PLAN, '?? ???? ????. ?? ????? ?? ?????? ?????? ???? ?? ?????? ? ????? ????.', goal + '\n\n' + op, 600, job)
        maxr = min(8, maxr + 2)
    else:
        phase(job, '?? ?????: ??????')
        plan = ask(PLAN, '?? ????? DevOps ????. ?????? ? ????? ???? ????? ?? ?????? ??? ?????.', goal + '\n' + ctx(), 350, job)
    job['plan'] = plan
    note(job, 'plan', plan, who=PLAN)
    summary = ''
    for r in range(1, maxr + 1):
        job['rounds'] = r
        phase(job, '?? ??? ' + str(r) + ' ?? ' + str(maxr) + ': ????? ?????')
        before = job['steps']
        final = agent_round(job, goal, plan, summary, [EXEC, PLAN, REVIEW, CHECK], MAX_STEPS)
        job['final'] = final
        phase(job, '?? ????: ???? ?? ????')
        ok, why = verify(job, goal, final)
        job['check'] = why
        job['done'] = ok
        note(job, 'check', ('? ' if ok else '? ') + why, who=CHECK)
        if ok or job['steps'] == before or job['pending']:
            break
        summary = ask(PLAN, '?? ? ?? ????? ?????: ?? ????? ??? ?? ?????? ??? ????.', final + '\n' + why, 250, job)
    phase(job, '?? ??????: ??? ?????')
    job['review'] = ask(REVIEW, '?? ? ?? ????? ???? ?? ??? ??? ????? ?? ???.', (job['final'] or '')[:1500], 120, job)
    note(job, 'review', job['review'], who=REVIEW)

def learn(job):
    if gs('learn', 'on') != 'on' or not job.get('final'):
        return
    t = ask(REVIEW, '??? JSON ???? [{"k":"???? ?????","v":"?????"}] ?? ?????? ? ????? ?????? ? ???? (???? ?????? ??? ?????? ????? ?????). ??? ???? ???? [] ???.',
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
        note(job, 'info', '?? ' + str(n) + ' ???? ?????? ?? ????? ????? ??')

def finish(job, status):
    cmds = sum(1 for e in job['ev'] if e['k'] == 'cmd')
    dur = int(time.time() - job['t0'])
    nxt = {'done': '??? ???? ??. ????? ?? ????? ??.',
           'waiting': '??????? ?? ?? ?? ? ????? ??? ??? ?? ????? ???.',
           'partial': '????? ??? ?? ??? ???? ???.',
           'error': '??? ?? ?? ????? ???? ? ?????? ???? ??.'}.get(status, '')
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
    addchat('agent', 'assistant', '????? ????? ??: ' + STF.get(status, status), who='report:' + job['id'])

def execute(job):
    status = 'error'
    with JL:
        job['status'] = 'running'
    ACTIVE['jid'] = job['id']WATCH = '[???? ???????????] ????? ???????? (lscpd? lsws? mariadb)? ????? ?? ? ?????? ???? journalctl ?? ????? ??. ??? ?????? ???.'

def tick():
    rows = q("SELECT * FROM tasks WHERE status IN ('todo','waiting','blocked') AND attempts<5 ORDER BY priority ASC, status='waiting' DESC, id ASC LIMIT 1")
    if rows:
        t = rows[0]
        q("UPDATE tasks SET status='doing', attempts=attempts+1 WHERE id=?", (t['id'],))
        goal = t['title']
        if t['notes']:
            goal += '\n??????? ????: ' + t['notes']
        if t['attempts'] > 0:
            goal += '\n???? ???? ?????? ???? ??? ??? ???? ??? ??.'
        job = new_job('agent', goal, t['id'], t.get('project') or '')
        execute(job)
        if job['status'] == 'done':
            new = 'done'
            note_text = '? ????? ??: ' + (job.get('final') or '')[:200]
        elif job['status'] == 'waiting':
            new = 'waiting'
            note_text = '? ????? ?????: ' + (job.get('final') or '')[:200]
        else:
            new = 'blocked' if t['attempts'] + 1 >= 5 else 'todo'
            note_text = '?? ????? ??????: ' + (job.get('final') or '')[:200]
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
        add_task('?????: ???? ???? ' + str(m['disk']) + '% ?? ???? ????????? ??????? ?? ???? ?? ? ??????? ???????? ??? ??? (???? ??? ???? ?????)', 2)
        ss('last_disk_alert', today)

LAST = {'t': 0.0}
def autopilot():
    while True:
        time.sleep(20)
        try:
            disk_guard()
            if gs('autopilot', 'on') != 'on':
                continue
            every = max(5, int(gs('interval', '30') or 30)) * 60
            if time.time() - LAST['t'] < every or RUN.locked():
                continue
            with RUN:
                LAST['t'] = time.time()
                tick()
        except Exception as e:
            print('autopilot:', e, flush=True)

CLAUDE_SYS = ('?? Claude ????? ????? ???? DevOps ???? ???? CyberPanel ??? ?????. ?????? ???? ? ????. '
              '????? ?? ???? ???? ???????? ????? ?????? ? ???????? ???????? ?? ?? ???? ```bash ???????? ? ???? ?? ???? ?? ???????.')

def claude_reply(use_ctx):
    hist = q("SELECT role,text FROM chat WHERE pane='claude' ORDER BY id DESC LIMIT 14")[::-1]
    while hist and hist[0]['role'] != 'user':
        hist.pop(0)
    sysm = CLAUDE_SYS
    if use_ctx:
        sysm += '\n????? ????:\n' + server_snapshot()
    msgs = [{'role': 'system', 'content': sysm}] + [{'role': h['role'], 'content': h['text']} for h in hist]
    r = claude.chat.completions.create(model=C_MODEL, messages=msgs, max_tokens=1000)
    return (r.choices[0].message.content or '').strip() or '(???? ????)'

def claude_proposals(text):
    made = 0
    for block in re.findall(r'```(?:bash|sh|shell)?\n(.*?)```', text, re.S):
        cmd = block.strip()
        if not cmd or risk_of(cmd) == 'blocked':
            continue
        queue_approval(cmd, '????? Claude - ????? ?? ?? ????? ??????', 'claude', None, '')
        made += 1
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
        return jsonify({'error': '???? ???? ???'}), 400
    mode = d.get('mode') if d.get('mode') in MODE_FA else 'agent'
    job = new_job(mode, goal, None, str(d.get('project') or '')[:80])
    addchat('agent', 'user', goal)
    threading.Thread(target=run_locked, args=(job,), daemon=True).start()
    return jsonify({'id': job['id']})

@app.route('/api/continue', methods=['POST'])
def r_continue():
    rows = q('SELECT goal,p1 FROM runs ORDER BY ts DESC LIMIT 1')
    if not rows:
        return jsonify({'error': '???? ???? ??? ????'}), 404
    try:
        p = json.loads(rows[0]['p1'] or '{}')
    except Exception:
        p = {}
    goal = '????? ? ????? ??? ???? ?? ???? ?????? ???? ???.\n??? ????: ' + rows[0]['goal'] + '\n????? ????: ' + str(p.get('result', ''))[-1200:]
    job = new_job('agent', goal)
    addchat('agent', 'user', '?? ?????')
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
            return jsonify({'error': '??? ???? ??? (???? ????? ????????? ???)'}), 404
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
        return jsonify({'error': '???? ????'}), 400
    if not C_MODEL:
        return jsonify({'error': 'CLAUDE_MODEL ????? ????'}), 400
    addchat('claude', 'user', msg, who='claude')
    try:
        ans = claude_reply(bool(d.get('use_ctx')))
    except Exception as e:
        ans = '???? Claude: ' + str(e)[:300]
    made = claude_proposals(ans) if not ans.startswith('????') else 0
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
        return jsonify({'error': '???? ??? ?? ????? ????? ???'}), 404
    a = rows[0]
    if act != 'approve':
        q("UPDATE approvals SET status='rejected' WHERE id=?", (aid,))
        return jsonify({'msg': '?? ??'})
    if risk_of(a['payload']) == 'blocked':
        q("UPDATE approvals SET status='rejected', result='blocked' WHERE id=?", (aid,))
        return jsonify({'error': '??? ????? ???? ????? ?????? ????? ???'}), 400
    res = run_shell(a['payload'], 120)
    q("UPDATE approvals SET status='approved', result=? WHERE id=?", (json.dumps(res, ensure_ascii=False)[:4000], aid))
    addchat('agent', 'assistant', '? ???? ?? (????? ??)\n' + a['payload'][:600] + '\nexit=' + str(res['exit']), who='exec')
    return jsonify({'msg': '???? ?? (exit=' + str(res['exit']) + ')', 'result': res})

@app.route('/api/runs')
def r_runs():
    return jsonify({'runs': q('SELECT id,ts,mode,goal,status FROM runs ORDER BY ts DESC LIMIT 300')})

@app.route('/api/run/<rid>')
def r_run1(rid):
    r = q('SELECT id,ts,mode,goal,status,p1,p2 FROM runs WHERE id=?', (rid,))
    if not r:
        return jsonify({'error': '???? ???'}), 404
    return jsonify(r[0])

@app.route('/api/export/<rid>')
def r_export(rid):
    r = q('SELECT p1 FROM runs WHERE id=?', (rid,))
    if not r:
        return Response('not found', status=404, mimetype='text/plain')
    p = json.loads(r[0]['p1'] or '{}')
    lines = ['# ????? Hoosh v' + str(p.get('version', '')), '', '?????: ' + str(p.get('status_fa', '')),
             '???: ' + str(p.get('goal', '')), '', '## ?????', str(p.get('result', '')), '',
             '## ????', str(p.get('check', '')), '', '## ??????', str(p.get('review', '')), '',
             '## ??? ????', str(p.get('next', ''))]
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
    out['claude'] = C_MODEL or '(????? ????)'
    out['version'] = VERSION
    return jsonify(out)

PAGE = r'''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hoosh v12.7 - ????? ?????? ????</title>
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
#mt{font-size:14px;color:#94a3b8;padding:8px 14px;background:rgba(12,20,38,0.8);border-radius:10px;border:1px solid #22304f}
#pill{margin-inline-start:auto;padding:8px 18px;border-radius:999px;background:linear-gradient(135deg,#1c2944,#2a3757);font-size:16px;font-weight:600;border:2px solid #2563eb}
#pill.run{background:linear-gradient(135deg,#92400e,#b45309);border-color:#f59e0b;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.7}}
nav{display:flex;gap:8px;padding:10px 20px;flex-wrap:wrap;background:rgba(17,26,46,0.95);border-bottom:1px solid #22304f}
nav button{padding:10px 18px;border-radius:10px;font-weight:500}
nav button.on{background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff;box-shadow:0 2px 8px rgba(124,58,237,0.4)}
main{flex:1;display:flex;min-height:0}
#left{flex:1;display:flex;flex-direction:column;min-width:0}
#view{flex:1;overflow-y:auto;padding:20px}
.bub{max-width:90%;padding:14px 18px;border-radius:16px;white-space:pre-wrap;line-height:1.9;margin:10px 0;font-size:17px;box-shadow:0 2px 8px rgba(0,0,0,0.3)}
.bub.u{background:linear-gradient(135deg,#1d4ed8,#2563eb);color:#fff;margin-left:auto}
.bub.a{background:linear-gradient(135deg,#1c2944,#2a3757);margin-right:auto}
.bub.c{background:linear-gradient(135deg,#3b1d5c,#4c1d95);border:2px solid #a78bfa;margin-right:auto}
.badge{display:inline-block;font-size:14px;padding:3px 12px;border-radius:999px;color:#fff;font-weight:600;margin-inline-end:8px;box-shadow:0 2px 4px rgba(0,0,0,0.3)}
.chip{display:inline-block;padding:4px 12px;border-radius:10px;color:#fff;font-size:15px;font-weight:600;margin-inline-end:8px}
.card{background:linear-gradient(135deg,#131d33,#1a2540);border:1px solid #22304f;border-radius:16px;padding:18px;margin-bottom:14px;box-shadow:0 4px 12px rgba(0,0,0,0.3)}
.card h3{font-size:20px;font-weight:700;color:#60a5fa;margin-bottom:12px;border-bottom:2px solid #2563eb;padding-bottom:8px}
.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:12px 0;border-bottom:1px dashed #22304f}
.row:last-child{border-bottom:0}
.meta{color:#94a3b8;font-size:15px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:12px 0}
.gc{background:linear-gradient(135deg,#0c1426,#131d33);border:1px solid #22304f;border-radius:12px;padding:12px;text-align:center}
.gl{font-size:14px;color:#94a3b8;margin-bottom:4px}
.gv{font-size:18px;font-weight:600;color:#60a5fa}
.box{border:1px solid #22304f;border-radius:14px;padding:14px;margin:10px 0;background:rgba(14,23,48,0.6)}
.box.ok{border-color:#059669;background:rgba(5,150,105,0.1)}
.box.next{border-color:#7c3aed;background:rgba(124,58,237,0.1)}
.bt{font-size:17px;color:#60a5fa;margin-bottom:6px;font-weight:600}
pre{white-space:pre-wrap;line-height:1.9;font-size:15px;background:#070b16;padding:12px;border-radius:12px;width:100%;font-family:'Courier New',monospace;direction:ltr;text-align:left}
details{margin-top:10px}
summary{cursor:pointer;color:#60a5fa;padding:8px 0;font-weight:600}
#bar{display:flex;flex-wrap:wrap;gap:10px;padding:14px 20px;border-top:2px solid #22304f;background:linear-gradient(90deg,#111a2e,#1a2540);align-items:flex-end}
#inp{flex:1;min-width:250px;min-height:52px;max-height:180px;resize:vertical;font-size:17px}
#right{width:480px;display:flex;flex-direction:column;border-inline-start:2px solid #22304f;background:linear-gradient(135deg,#0a0f1d,#0f1729)}
#right h2{font-size:19px;padding:14px;color:#60a5fa;border-bottom:2px solid #22304f;display:flex;justify-content:space-between;align-items:center;font-weight:700}
#con{flex:1;overflow-y:auto;padding:14px}
.ev{padding:10px 12px;border-radius:12px;margin-bottom:8px;background:rgba(18,27,48,0.8);border-inline-start:5px solid #334155;line-height:1.8;font-size:16px}
.ev .eh{font-size:15px;color:#94a3b8;margin-bottom:4px;font-weight:600}
.ev pre{font-size:14px;padding:8px;background:#060a14}
.ev.cmd{border-color:#fbbf24}
.ev.out{border-color:#34d399}
.ev.err{border-color:#f87171}
.ev.vote{border-color:#f0abfc}
.ev.approval{border-color:#fb923c}
.ev.check{border-color:#f0abfc}
.ev.plan{border-color:#c4b5fd}
.ev.think{border-color:#64748b}
.ev.info{border-color:#60a5fa}
.ev.model{border-color:#7dd3fc}
.ev.cmd pre,.ev.out pre{direction:ltr;text-align:left;font-family:Consolas,monospace}
.help p{line-height:2.2;margin-bottom:8px;font-size:17px}
#mob{display:none}
@media(max-width:1024px){#right{display:none;position:fixed;inset:0;width:100%;z-index:9}#right.open{display:flex}#mob{display:inline-block}body{font-size:16px}.bub{font-size:16px}h1{font-size:20px}}
@media(max-width:640px){header{padding:10px}nav{padding:8px 10px}#view{padding:12px}#bar{padding:10px}.card{padding:14px}}
</style>
</head>
<body>
<header>
<h1>?? Hoosh v12.7</h1>
<span id="mt">?? ??? ????????…</span>
<button id="mob" class="v s" onclick="$('right').classList.add('open')">?? ?????</button>
<button onclick="mic()" title="???? ?? ?????">?? ????</button>
<button id="spk" onclick="toggleSpk()" title="????/????? ???? ???">?? ??? ????</button>
<span id="pill">?????</span>
</header>
<nav id="nav"></nav>
<main>
<section id="left">
<div id="view"></div>
<div id="bar" style="display:none">
<select id="mode" title="?????? ???? ???">
<option value="fast">? ???? (?? ???? ???????)</option>
<option value="agent" selected>?? ????? (?????? + ???? + ????)</option>
<option value="council">?? ???? (????? ? ???)</option>
<option value="deep">?? ???? (???? + ????? + ??????)</option>
</select>
<select id="proj" style="display:none" title="?????? ?????"></select>
<textarea id="inp" placeholder="??? ?? ???? ??? ?? ???????… (Enter = ?????? Shift+Enter = ?? ????)"></textarea>
<button class="b" onclick="send()" title="????? ???????">?????</button>
</div>
</section>
<aside id="right">
<h2><span>?? ????? ????: ???? ?? ??? ??????</span><button class="r s" onclick="$('right').classList.remove('open')">????</button></h2>
<div id="con"></div>
</aside>
</main>
<script>
var $=function(i){return document.getElementById(i)};
var AG={"qwen3.8-flash":{n:"????",c:"#f59e0b"},"gemma-4-31b":{n:"?????",c:"#a78bfa"},"gemma-4-26b":{n:"??????",c:"#34d399"},"gpt-oss-20b":{n:"????",c:"#60a5fa"},"claude":{n:"Claude",c:"#f472b6"}};
var K=localStorage.getItem("hk")||"",cur="agent",jid=null,since=0,timer=null,busy=false,spk=true;
var TABS=[["agent","?? ?????"],["claude","?? Claude"],["plan","?? ????? ? ???"],["appr","? ???????"],["mem","?? ?????"],["reps","?? ????????"],["set","?? ???????"],["help","?? ?????"]];
var ST={queued:"?? ??",running:"?? ??? ???",done:"???? ??",partial:"??????",waiting:"????? ?????",error:"???"};
var STC={queued:"#2563eb",running:"#2563eb",done:"#059669",partial:"#b45309",waiting:"#f59e0b",error:"#b91c1c"};
var TST={todo:"?? ??????",doing:"?? ??? ?????",done:"????? ??",waiting:"????? ?????",blocked:"?????"};
var TSC={todo:"#334155",doing:"#2563eb",done:"#059669",waiting:"#f59e0b",blocked:"#b91c1c"};
var EVL={info:"?? ?????",plan:"?? ??????",model:"?? ??? ???",cmd:"?? ????? ?????",out:"?? ?????",check:"?? ????",review:"?? ??????",approval:"? ???? ?? ?????",vote:"?? ??? ????",think:"?? ?? ??? ???",err:"? ???"};
var RISK={low:["??","#059669"],medium:["?????","#f59e0b"],high:["????","#b91c1c"],claude:["Claude","#f472b6"]};
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
function btn(c,label,fn){var b=el("button",c,label);b.onclick=fn;return b}
function chip(text,color){var s=el("span","chip",text);s.style.background=color||"#334155";return s}
function badge(who){var a=AG[who];var s=el("span","badge",a?a.n:"?????");s.style.background=a?a.c:"#475569";return s}
function pill(t,run){var p=$("pill");p.textContent=t;p.className=run?"run":""}
function api(p,o){o=o||{};o.headers=Object.assign({"Content-Type":"application/json","X-Auth":K},o.headers||{});
 return fetch(p,o).then(function(r){if(r.status===401){var n=prompt("??? HOOSH_PASS ?? ???? ????:");if(n){K=n;localStorage.setItem("hk",n);location.reload()}throw new Error("auth")}return r.json()})}
function metricsTick(){api("/api/metrics").then(function(m){
 $("mt").textContent="? ???: "+m.load+" | ?? RAM: "+m.mem_pct+"% | ?? ????: "+m.disk+"% | ?? CPU: "+m.cpus+" ????";
 $("mt").style.color=m.disk>=90?"#f87171":(m.disk>=80?"#fbbf24":"#94a3b8");
}).catch(function(){})}
function nav(){var n=$("nav");n.innerHTML="";TABS.forEach(function(t){var b=el("button","",t[1]);if(t[0]===cur)b.className="on";b.onclick=function(){cur=t[0];nav();render()};n.appendChild(b)})}
function render(){
 var ag=cur==="agent";
 $("right").style.display=ag?"":"none";$("mob").style.display=ag?"":"none";
 $("bar").style.display=(ag||cur==="claude")?"flex":"none";
 $("mode").style.display=ag?"":"none";
 $("inp").placeholder=cur==="claude"?"???? ??? ?? ?? Claude ?????? (??? ?? ????? ???)…":"??? ?? ???? ??? ?? ??????? (Enter = ?????)";
 ({agent:vAgent,claude:vClaude,plan:vPlan,appr:vAppr,mem:vMem,reps:vReps,set:vSet,help:vHelp})[cur]();
}
function addEv(e){var d=el("div","ev "+e.k);var h=el("div","eh");if(e.who&&AG[e.who])h.appendChild(badge(e.who));h.appendChild(document.createTextNode((e.t?e.t+" · ":"")+(EVL[e.k]||e.k)));d.appendChild(h);d.appendChild(el("pre","",e.x));var c=$("con");c.appendChild(d);c.scrollTop=c.scrollHeight}
function startJob(id){jid=id;since=0;$("con").innerHTML="";pill("?? ??? ???…",true);clearInterval(timer);timer=setInterval(poll,700);poll()}
function stopJob(s){clearInterval(timer);timer=null;jid=null;pill(ST[s]||s,false)}
function poll(){
 if(!jid||busy)return;busy=true;var id=jid;
 api("/api/job/"+id+"?since="+since).then(function(d){
  busy=false;if(id!==jid)return;
  if(d.error){stopJob("error");return}
  (d.ev||[]).forEach(addEv);since=d.next;
  if(d.status==="queued"||d.status==="running"){pill(d.phase+" · "+d.elapsed+" ?????",true);return}
  stopJob(d.status);
  vAgent(function(){appendReport(id)});
 }).catch(function(){busy=false})}
function sec(title,text,cls){var b=el("div","box "+(cls||""));b.appendChild(el("div","bt",title));b.appendChild(el("pre","",text||"-"));return b}
function reportCard(d){
 var p={};try{p=JSON.parse(d.p1||"{}")}catch(e){p={status_fa:d.p1||"-",result:"",check:"",review:"",next:"",mode:d.mode||"",goal:d.goal||"",start:d.ts||"",end:"",cmds:0,rounds:0,calls:0,pending:0}}
 var col=STC[p.status]||"#334155";
 var box=el("div","card");box.style.borderInlineStart="6px solid "+col;
 var hd=el("div","row");hd.appendChild(chip(p.status_fa||"-",col));hd.appendChild(el("b","","?? ????? ?? ??????? · Hoosh v12.7"));
 hd.appendChild(btn("s","? ?????? ?????",function(){window.open("/api/export/"+d.id+"?k="+encodeURIComponent(K))}));
 box.appendChild(hd);
 var g=el("div","grid");
 [["????",p.mode],["?????",p.project||"-"],["???????",p.cmds],["?????",p.rounds],["???? ?? ???",p.calls],["??? (?????)",p.dur],["????? ???",p.pending]].forEach(function(f){var c=el("div","gc");c.appendChild(el("div","gl",f[0]));c.appendChild(el("div","gv",String(f[1]==null?"-":f[1])));g.appendChild(c)});
 box.appendChild(g);
 box.appendChild(sec("?? ???",p.goal,""));
 box.appendChild(sec("? ?????",p.result,"ok"));
 box.appendChild(sec("?? ???? ? ????",p.check,""));
 box.appendChild(sec("?? ??? ??????",p.review,""));
 box.appendChild(sec("? ??? ????",p.next,"next"));
 var det=el("details");det.appendChild(el("summary","","?? ???? ?: ?????? ???? ??????"));
 var ev=[];try{ev=JSON.parse(d.p2||"[]")}catch(e){}
 ev.forEach(function(e){var x=el("div","ev "+e.k);var h=el("div","eh");if(e.who&&AG[e.who])h.appendChild(badge(e.who));h.appendChild(document.createTextNode((e.t?e.t+" · ":"")+(EVL[e.k]||e.k)));x.appendChild(h);x.appendChild(el("pre","",e.x));det.appendChild(x)});
 box.appendChild(det);
 return box;
}
function appendReport(id){if(cur!=="agent")return;api("/api/run/"+id).then(function(d){if(d.error)return;$("view").appendChild(reportCard(d));$("view").scrollTop=$("view").scrollHeight}).catch(function(){})}
function showRun(id){api("/api/run/"+id).then(function(d){var v=$("view");v.innerHTML="";v.appendChild(btn("","? ?????? ?? ????? ????????",function(){cur="reps";nav();render()}));v.appendChild(reportCard(d))}).catch(function(){})}
function speak(t){if(!spk||!window.speechSynthesis||!t)return;try{speechSynthesis.cancel();var u=new SpeechSynthesisUtterance(t.slice(0,200));var vs=speechSynthesis.getVoices();for(var i=0;i<vs.length;i++){if(/^fa/i.test(vs[i].lang)){u.voice=vs[i];break}}u.lang="fa-IR";speechSynthesis.speak(u)}catch(e){}}
function toggleSpk(){spk=!spk;$("spk").textContent=spk?"?? ??? ????":"?? ??? ?????";if(spk)speak("??? ???? ??")}
function mic(){var S=window.SpeechRecognition||window.webkitSpeechRecognition;if(!S){alert("????? ?? ?????? Chrome ??????? ????");return}if(!window.isSecureContext){alert("???????? ??? ??? HTTPS ??? ??????");return}var r=new S();r.lang="fa-IR";r.onresult=function(e){$("inp").value=e.results[0][0].transcript;send()};r.start()}
function quickBar(){
 var qk=el("div","row");
 [["?? ????? ????","????? ???? ???? ?? ????? ??: ????????? ????? ??? ??? ? ????? ????? ???"],
  ["?? ????????? ????","????????? ???? ?? ???? ??? ??? ???? ??? ??? ????? ??? ? ????? ?? ?? ???? ????? ??"],
  ["?? ????????","????????? ~/apps ?? ????? ?? ? ????? git ?????? ?? ????? ???"],
  ["?? ????","???? ???? ? ????????? ??????? ?? ???? ?? ? ????? ???"],
  ["?? ?????","????? ?????? ??? ???????? ?? ?? journalctl ????? ??"]
 ].forEach(function(x){qk.appendChild(btn("s",x[0],function(){$("inp").value=x[1];send()}))});
 qk.appendChild(btn("v s","?? ????? ????? ???",function(){if(jid){alert("?? ??? ?? ??? ??????");return}api("/api/continue",{method:"POST"}).then(function(d){if(d.id){startJob(d.id)}else alert(d.error||"???")})}));
 return qk;
}
function vAgent(after){api("/api/chat/agent").then(function(d){
 var v=$("view");v.innerHTML="";
 var intro=el("div","card");intro.appendChild(el("div","meta","?? ??? ?? ????? ???? ??? ???? ???? ??????. ?? ????? ?? ???? ????? ?? ??????? ????? ?????? ? ?? ?? ?? ???????? ???????."));
 intro.appendChild(quickBar());v.appendChild(intro);
 (d.items||[]).forEach(function(m){
  if(String(m.who||"").indexOf("report:")===0){var id=m.who.slice(7);var rb=el("div","row");rb.appendChild(el("span","meta",m.text));rb.appendChild(btn("v s","?? ??? ???? ?????",function(){showRun(id)}));v.appendChild(rb);return}
  var b=el("div","bub "+(m.role==="user"?"u":"a"));b.appendChild(document.createTextNode(m.text));v.appendChild(b);
 });
 v.scrollTop=v.scrollHeight;
 if(after)after();
}).catch(function(){})}
function sendClaude(t){$("inp").value="";var v=$("view");v.appendChild(el("div","bub u",t));v.appendChild(el("div","bub c","… Claude ?? ??? ???? ???"));pill("Claude ?? ??? ????…",true);
 api("/api/claude",{method:"POST",body:JSON.stringify({msg:t,use_ctx:false})}).then(function(d){pill("?????",false);if(d.error)alert(d.error);else if(d.proposals)alert(d.proposals+" ????? ???????? ?? ?? ??????? ???. ??? ?? ????? ??? ???? ??????.");vClaude()}).catch(function(){pill("?????",false);vClaude()})}
function vClaude(){api("/api/chat/claude").then(function(d){
 var v=$("view");v.innerHTML="";
 var h=el("div","card");h.appendChild(el("div","meta","?? Claude: ????? ??? ? ???????. ??? ????? ??????? ?? ?? ??? ????. ???????? ???????? ??? ?? ?? ? ??????? ??????? ? ???? ????? ??? ???? ????????."));
 h.appendChild(btn("r s","??? ???? ?????? Claude",function(){if(confirm("??? ?????? Claude ??? ????"))api("/api/claude/clear",{method:"POST"}).then(vClaude)}));
 v.appendChild(h);
 (d.items||[]).forEach(function(m){var b=el("div","bub "+(m.role==="user"?"u":"c"));if(m.role!=="user")b.appendChild(badge("claude"));b.appendChild(document.createTextNode(m.text));v.appendChild(b)});
 v.scrollTop=v.scrollHeight;
}).catch(function(){})}
function vPlan(){api("/api/projects").then(function(pd){api("/api/tasks").then(function(td){
 var v=$("view");v.innerHTML="";
 var c1=el("div","card");c1.appendChild(el("h3","","?? ???????? — ?????? ?? ?? ????? ??? ???? ?? ????? ????? ?? ?????"));
 var f=el("div","row");var pn=el("input");pn.placeholder="??? ?????";var pp=el("input");pp.placeholder="???? ??? ???? (???????)";pp.style.flex="1";
 f.appendChild(pn);f.appendChild(pp);f.appendChild(btn("b","?????? ?????",function(){if(!pn.value.trim())return;api("/api/projects",{method:"POST",body:JSON.stringify({name:pn.value,path:pp.value})}).then(vPlan)}));
 c1.appendChild(f);
 (pd.items||[]).forEach(function(p){var r=el("div","row");r.appendChild(el("b","",p.name));r.appendChild(el("span","meta",p.path||""));r.appendChild(btn("r s","???",function(){api("/api/projects/"+encodeURIComponent(p.name),{method:"DELETE"}).then(vPlan)}));c1.appendChild(r)});
 v.appendChild(c1);
 var c2=el("div","card");c2.appendChild(el("h3","","? ?????? — ?????? ???? = ??????. ????? ?? ???????? ?????? ???? ??????."));
 var f2=el("div","row");var ti=el("input");ti.placeholder="????? ???…";ti.style.flex="1";
 var sp=el("select");sp.appendChild(new Option("???? ?????",""));(pd.items||[]).forEach(function(p){sp.appendChild(new Option(p.name,p.name))});
 var pr=el("select");[[1,"????"],[3,"????"],[5,"??????"],[7,"?????"],[9,"??"]].forEach(function(x){var o=new Option(x[1],x[0]);if(x[0]===5)o.selected=true;pr.appendChild(o)});
 f2.appendChild(ti);f2.appendChild(sp);f2.appendChild(pr);
 f2.appendChild(btn("b","??????",function(){if(!ti.value.trim())return;api("/api/tasks",{method:"POST",body:JSON.stringify({title:ti.value,priority:pr.value,project:sp.value})}).then(vPlan)}));
 c2.appendChild(f2);
 (td.tasks||[]).forEach(function(t){
  var r=el("div","row");
  var k=el("input");k.type="checkbox";k.checked=t.status==="done";
  k.onchange=function(){api("/api/tasks/"+t.id,{method:"POST",body:JSON.stringify({status:k.checked?"done":"todo"})}).then(vPlan)};
  r.appendChild(k);r.appendChild(chip(TST[t.status]||t.status,TSC[t.status]));
  if(t.project)r.appendChild(chip(t.project,"#1e3a5f"));
  r.appendChild(el("span",t.status==="done"?"meta":"",t.title));
  r.appendChild(el("span","meta","#"+t.id+" · ?????? "+t.priority+" · ???? "+t.attempts));
  if(t.notes)r.appendChild(el("div","meta",t.notes));
  if(t.status==="waiting"||t.status==="blocked")r.appendChild(btn("g s","? ??????",function(){api("/api/tasks/"+t.id,{method:"POST",body:JSON.stringify({status:"todo"})}).then(vPlan)}));
  r.appendChild(btn("b s","? ???? ????",function(){cur="agent";nav();var txt=(t.project?"[?????: "+t.project+"] ":"")+t.title;$("inp").value=txt;send()}));
  r.appendChild(btn("r s","???",function(){api("/api/tasks/"+t.id,{method:"DELETE"}).then(vPlan)}));
  c2.appendChild(r);
 });
 v.appendChild(c2);
})})}
function vAppr(){api("/api/approvals").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","? ??????? — ???? ???? ? ?????????? Claude ????? ?? ????? ??? ???? ???????"));
 if(window.lastRep)c.appendChild(el("pre","",window.lastRep));
 var it=d.items||[];if(!it.length)c.appendChild(el("div","meta","?? ???? ???"));
 it.forEach(function(a){
  var key=a.risk||"low";if(a.why.indexOf("Claude")>=0)key="claude";
  var r=el("div","card");
  var top=el("div","row");var rk=RISK[key]||RISK.low;top.appendChild(chip(rk[0],rk[1]));top.appendChild(el("span","meta",a.ts+" · "+a.why));r.appendChild(top);
  r.appendChild(el("pre","",a.payload));
  var votes=[];try{votes=JSON.parse(a.votes||"[]")}catch(e){}
  if(votes.length){var vr=el("div","row");votes.forEach(function(x){vr.appendChild(badge(x.m)); vr.appendChild(el("span","meta",(x.ok?"? ?????":"? ??")+" — "+(x.say||"")))});r.appendChild(vr)}
  var bt=el("div","row");
  bt.appendChild(btn("g","? ????? ? ????",function(){api("/api/approvals/"+a.id,{method:"POST",body:JSON.stringify({action:"approve"})}).then(function(x){window.lastRep=x.error?("???: "+x.error):(x.msg+"\n"+((x.result&&(x.result.out||x.result.err))||""));vAppr()})}));
  bt.appendChild(btn("r","? ??",function(){api("/api/approvals/"+a.id,{method:"POST",body:JSON.stringify({action:"reject"})}).then(function(){window.lastRep="";vAppr()})}));
  r.appendChild(bt);c.appendChild(r);
 });
 v.appendChild(c);
}).catch(function(){})}
function vMem(){api("/api/memory").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","?? ????? — ????? ??? ??????? ?? ?? ?? ??? ???????? ???????? ???? ?? ?????? ????? ???????"));
 var f=el("div","row");var kk=el("input");kk.placeholder="???? (????? ????.cyberpanel)";var vv=el("input");vv.placeholder="?????";vv.style.flex="1";
 f.appendChild(kk);f.appendChild(vv);f.appendChild(btn("b","?????",function(){if(!kk.value.trim()||!vv.value.trim())return;api("/api/memory",{method:"POST",body:JSON.stringify({key:kk.value,value:vv.value})}).then(vMem)}));
 c.appendChild(f);
 (d.items||[]).forEach(function(m){var r=el("div","row");r.appendChild(el("b","",m.k));r.appendChild(el("span","",m.v));r.appendChild(el("span","meta",m.ts));r.appendChild(btn("r s","×",function(){api("/api/memory/"+encodeURIComponent(m.k),{method:"DELETE"}).then(vMem)}));c.appendChild(r)});
 v.appendChild(c);
}).catch(function(){})}
function vReps(){api("/api/runs").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","?? ???????? — ???????? ?? ????????? ?? ????? ??? ????????"));
 (d.runs||[]).forEach(function(r){var row=el("div","row");row.style.cursor="pointer";row.appendChild(chip(ST[r.status]||r.status,STC[r.status]));row.appendChild(el("span","",r.goal.slice(0,110)));row.appendChild(el("span","meta",r.ts+" · "+(r.mode||"")));row.onclick=function(){showRun(r.id)};c.appendChild(row)});
 if(!(d.runs||[]).length)c.appendChild(el("div","meta","???? ?????? ????"));
 v.appendChild(c);
}).catch(function(){})}
function vSet(){api("/api/settings").then(function(s){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","?? ???????"));
 function tog(label,key,note){var r=el("div","row");r.appendChild(el("span","",label));var on=s[key]==="on";
  r.appendChild(btn(on?"g":"r",on?"???? ?":"?????",function(){var o={};o[key]=on?"off":"on";api("/api/settings",{method:"POST",body:JSON.stringify(o)}).then(vSet)}));
  if(note)r.appendChild(el("div","meta",note));c.appendChild(r)}
 tog("?? ????? 24/7 (??????? ??? ?? ?? ?????? ???? ?? ????? ????? ??????)","autopilot","???? ???? ????? ?? ????? ??? ??????.");
 tog("?? ????? ?????? ?? ???? (???? ????? ?????? ?? ??? ???????)","smart_approve","???? ???? ????? ?? ????? ??? ???????? ???? ??? ??? ??????.");
 tog("?? ????? ????????? (???????? ?????? ??? ?? ?? ???)","learn");
 tog("?? ????? ?????? ???? (???? ????? ?? 90% ?? ??? ??? ???????)","disk_alert");
 tog("?? ???? ??????? ??????????? (???? ???? ????)","watch");
 var r=el("div","row");r.appendChild(el("span","","? ?????? ????? (?????? ????? 5):"));var iv=el("input");iv.type="number";iv.min="5";iv.value=s.interval;iv.style.width="100px";r.appendChild(iv);
 r.appendChild(btn("b","?????",function(){api("/api/settings",{method:"POST",body:JSON.stringify({interval:iv.value})}).then(vSet)}));c.appendChild(r);
 var r2=el("div","row");r2.appendChild(el("span","","?? ?????? ??? ?? ??? (1 ?? 8):"));var mr=el("input");mr.type="number";mr.min="1";mr.max="8";mr.value=s.max_rounds;mr.style.width="100px";r2.appendChild(mr);
 r2.appendChild(btn("b","?????",function(){api("/api/settings",{method:"POST",body:JSON.stringify({max_rounds:mr.value})}).then(vSet)}));c.appendChild(r2);
 c.appendChild(el("div","meta","?? Claude: "+s.claude+" · ????: "+s.version));
 v.appendChild(c);
}).catch(function(){})}
function vHelp(){
 var v=$("view");v.innerHTML="";
 function card(title,lines){var c=el("div","card help");c.appendChild(el("h3","",title));lines.forEach(function(x){c.appendChild(el("p","",x))});v.appendChild(c)}
 card("?? ???? ????",["1. ?? ?? ?? ????? ???? ??? ?? ?????? ???? ? ??? ??? ?? ???????? ????? «????? ???? ? ?? ?? ????? ??».","2. ????? ???? ??? ???? ?? ????? ?? ???? ??????: ??? ?? ??? ???? ?????? ?????? ????.","3. ?? ????? ???? ????? ?? ??????? ??????. ????? ??? ?????? ???? ??? ? ?? «? ?????? ?????» ????????? ?? ?? ?????? ????."]);
 card("?? ???????? ???",["? ????: ?? ???? ?????? ????. ???? ???? ? ??? ????.","?? ?????: ????? ?????? ???????? ???? ???? ??????? ???? ?? ???? ???????? ? ??? ?????? ??? ??? ??? ????? ??????.","?? ????: ?? ? ??? ?????? ??? ??????? ? ???? ???????? ??????. ??? ?????? ???? ???????.","?? ????: ???? ?????? ?? ????? ?????? ? ?? ?????? ????? ????? ??????? ?????? ??? ????? ??????. ????????? ? ??????????? ????."]);
 card("?? ???? ? ?????",["?? ??: ???????????. ?????? ???? ??????.","?? ?????: ????? ????? (cp? mkdir? pip install? git pull). ?? ????? ?????? ???? ?????? ?????? ??? ??? ??? ?????.","?? ????: ????????? ?? ???? ?????? ???????? ???????? ??? ??????? git push. ????? ?? ????? ???.","? ?????: ???????? ????????? (??? rm -rf /) ???? ???? ????????."]);
 card("?? ????? ? ???",["????? ?????? ? ?????? ?? ?? ?? ??? ????. ????? ?????? ????? ?? ?? ??? ???????.","?????? 1 ???? ???. ????? 24/7 (??? ???? ????) ?????? ?? ?? ?????? ???? ?? ????? ????? ??????.","??? ???? ??? ??? ?????? ?????? ????? ?????? ? ????????? ?? «? ??????» ????? ????."]);
 card("?? Claude",["Claude ????? ??? ? ??????? ??? ? ??????? ?????? ??? ??? ???????.","???????? ???????? Claude ??? ?? ?? ? ??????? ??????? ? ???? ????? ??? ???? ????????."]);
 card("?? ???? ??????",["???? API ? ??? ?? ??? ???? ~/.v3_agent_env ??? ????? ? ?? ?? ?? ????? ??????? ??? ?????.","?? ????? ? ?????? ?????? ???? ?????? ?? ???? ?????? ????? ??????? ?? ?? ???? ?????? ???????."]);
 card("?? ????? ? ??? (???? ???????????)",["?? ???? ?? ?? ~/hoosh12/app.new.py ??????? ? ?????: bash ~/hoosh12/tools/upgrade.sh","??????? ??? ?????? ?? ???????? ??? ????? ???????? ????? ?? ????????? ?????? ? ??? ????? ????? ?? ????? ??? ?????????.","?????????? ?? ~/hoosh12/backups ????? ? ??????? ?????? ??? ????????."]);
}
$("inp").addEventListener("keydown",function(e){if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}});
function send(){
 var t=$("inp").value.trim();if(!t)return;
 if(cur==="claude"){sendClaude(t);return}
 if(cur!=="agent"){cur="agent";nav();render()}
 if(jid){alert("?? ??? ?? ??? ??????? ??? ???? ?? ????? ???? ???");return}
 $("inp").value="";
 api("/api/run",{method:"POST",body:JSON.stringify({goal:t,mode:$("mode").value})}).then(function(d){
  if(d.error){alert(d.error);$("inp").value=t;return}
  vAgent();startJob(d.id);
 }).catch(function(){$("inp").value=t});
}
window.addEventListener("load",function(){
 nav();render();metricsTick();setInterval(metricsTick,10000);
 api("/api/live").then(function(d){if(d&&d.jid)startJob(d.jid)}).catch(function(){});
 api("/api/status").then(function(d){addEv({t:"",k:"info",who:"",x:d.text||""})}).catch(function(){});
});
</script>
</body>
</html>'''

if __name__ == '__main__':
    threading.Thread(target=autopilot, daemon=True).start()
    kw = {'host': '0.0.0.0', 'port': PORT, 'threaded': True}
    if os.path.exists(CERT) and os.path.exists(PKEY):
        kw['ssl_context'] = (CERT, PKEY)
    print('Hoosh v' + VERSION + ' port ' + str(PORT), flush=True)
    app.run(**kw)
    
    try:
        run_job(job)
        status = 'done' if job['done'] else ('waiting' if job['pending'] else 'partial')
        learn(job)
    except Exception as e:
        job['final'] = job['final'] or ('???: ' + str(e)[:300])
        note(job, 'err', str(e)[:300])
    finally:
        ACTIVE['jid'] = None
    job['status'] = status
    finish(job, status)
    phase(job, STF.get(status, status))
    return status

def run_locked(job):
    if RUN.locked():
        phase(job, '? ?? ??? ????? ????? ??? ????')
    with RUN:
        execute(job)
        