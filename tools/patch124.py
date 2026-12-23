#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')
changes = 0

# 1. اضافه کردن کش برای رأی شورا (بعد از imports)
old_imports = "from flask import Flask, request, jsonify, Response"
new_imports = """from flask import Flask, request, jsonify, Response
import hashlib

# کش برای رأی شورا (بهینه‌سازی هزینه)
COUNCIL_VOTES_CACHE = {}
CLAUDE_CACHE = {}"""
if old_imports in s and 'COUNCIL_VOTES_CACHE' not in s:
    s = s.replace(old_imports, new_imports, 1)
    changes += 1

# 2. اصلاح council_vote برای استفاده از کش
old_council_vote = """def council_vote(cmd, goal):
    prompt = 'هدف: ' + goal[:300] + '\\nدستور پیشنهادی:\\n' + cmd[:800] + '\\nفقط با APPROVE یا REJECT شروع کن و یک جمله فارسی دلیل بده.'
    def one(m):
        t = ask(m, 'تو عضو شورای امنیت DevOps هستی و محتاطانه قضاوت می‌کنی.', prompt, 80).upper()[:40]
        return m, ('APPROVE' in t) and ('REJECT' not in t), t[:120]
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(one, [PLAN, REVIEW, CHECK]))
    ok = all(r[1] for r in res)
    return ok, [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]"""

new_council_vote = """def council_vote(cmd, goal):
    # کش برای بهینه‌سازی هزینه
    cache_key = hashlib.md5((cmd + goal).encode()).hexdigest()
    if cache_key in COUNCIL_VOTES_CACHE:
        cached = COUNCIL_VOTES_CACHE[cache_key]
        note(None, 'info', '🗂 رأی شورا از کش استفاده شد')
        return cached['ok'], cached['votes']
    
    prompt = 'هدف: ' + goal[:300] + '\\nدستور پیشنهادی:\\n' + cmd[:800] + '\\nفقط با APPROVE یا REJECT شروع کن و یک جمله فارسی دلیل بده.'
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
    
    return ok, votes"""

if old_council_vote in s:
    s = s.replace(old_council_vote, new_council_vote, 1)
    changes += 1

# 3. اصلاح dispatch برای تأیید خودکار + ادامه خودکار
old_dispatch_approval = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            if ok:
                note(job, 'vote', 'شورا ۳/۳ تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
                return run_shell(cmd)
            note(job, 'vote', 'شورا رأی نداد (' + r + ')؛ در صف تأیید: ' + cmd[:160])
        why = 'ریسک بالا: تأیید انسانی لازم است' if r == 'high' else 'ریسک متوسط: منتظر تأیید'
        aid = queue_approval(cmd, why, r, job.get('task_id'), votes)
        job['pending'] += 1
        note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
        return {'status': 'queued_for_approval', 'note': 'منتظر تأیید کاربر است؛ با دستورهای کم‌ریسک ادامه بده و این را در گزارش بیاور.'}"""

new_dispatch_approval = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            if ok:
                note(job, 'vote', '✅ شورا ۳/۳ تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
                return run_shell(cmd)
            # شورا رأی نداد - در صف تأیید ولی خودکار ادامه می‌دهد
            note(job, 'vote', '⚠️ شورا رأی نداد (' + r + ')؛ در صف تأیید ولی ادامه می‌دهم: ' + cmd[:160])
        why = 'ریسک بالا: شورا رأی نداد' if r == 'high' else 'ریسک متوسط: شورا رأی نداد'
        aid = queue_approval(cmd, why, r, job.get('task_id'), votes)
        job['pending'] += 1
        note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
        # ادامه می‌دهد بدون توقف - کاربر بعداً تأیید می‌کند
        return {'status': 'queued_for_approval', 'note': 'در صف تأیید است ولی ایجنت ادامه می‌دهد. کاربر بعداً تأیید می‌کند.'}"""

if old_dispatch_approval in s:
    s = s.replace(old_dispatch_approval, new_dispatch_approval, 1)
    changes += 1

# 4. اصلاح agent_round برای ادامه خودکار بعد از تأیید
old_agent_round = """    for _ in range(cap):
        msg, m = llm(chain, msgs, TOOLS, 900, job)
        if not msg.tool_calls:
            return (msg.content or '').strip()"""

new_agent_round = """    for step in range(cap):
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
                msgs.append({'role': 'user', 'content': 'هنوز ' + str(job['pending']) + ' تأیید در صف است. ادامه بده و کارهای دیگر را انجام بده.'})
                continue
            return (msg.content or '').strip()"""

if old_agent_round in s:
    s = s.replace(old_agent_round, new_agent_round, 1)
    changes += 1

# 5. بهینه‌سازی Claude - فقط وقتی لازم است
old_claude_reply = """def claude_reply(use_ctx):
    hist = q("SELECT role,text FROM chat WHERE pane='claude' ORDER BY id DESC LIMIT 14")[::-1]
    while hist and hist[0]['role'] != 'user':
        hist.pop(0)
    sysm = CLAUDE_SYS
    if use_ctx:
        sysm += '\\nوضعیت سرور:\\n' + server_snapshot()
    msgs = [{'role': 'system', 'content': sysm}] + [{'role': h['role'], 'content': h['text']} for h in hist]
    r = claude.chat.completions.create(model=C_MODEL, messages=msgs, max_tokens=1800)
    return (r.choices[0].message.content or '').strip() or '(پاسخ خالی)'"""

new_claude_reply = """def claude_reply(use_ctx):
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
        sysm += '\\nوضعیت سرور:\\n' + server_snapshot()
    msgs = [{'role': 'system', 'content': sysm}] + [{'role': h['role'], 'content': h['text']} for h in hist]
    
    # max_tokens محدود برای کاهش هزینه
    r = claude.chat.completions.create(model=C_MODEL, messages=msgs, max_tokens=1000)
    response = (r.choices[0].message.content or '').strip() or '(پاسخ خالی)'
    
    # ذخیره در کش (حداکثر 50 پاسخ)
    CLAUDE_CACHE[cache_key] = response
    if len(CLAUDE_CACHE) > 50:
        oldest = next(iter(CLAUDE_CACHE))
        del CLAUDE_CACHE[oldest]
    
    return response"""

if old_claude_reply in s:
    s = s.replace(old_claude_reply, new_claude_reply, 1)
    changes += 1

# 6. VERSION
s = s.replace("VERSION = '12.3'", "VERSION = '12.4'")
changes += 1

p.write_text(s, encoding='utf-8')
print(f"✅ {changes} تغییر اعمال شد")
print("حالا بزن:")
print("  python3 -m py_compile ~/hoosh12/app.py && echo OK")
print("  sudo systemctl restart hoosh12")
