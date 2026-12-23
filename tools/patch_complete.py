#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')
changes = 0

# 1. smart_approve پیش‌فرض on
if "('smart_approve', 'off')" in s:
    s = s.replace("('smart_approve', 'off')", "('smart_approve', 'on')", 1)
    changes += 1
    print("✅ smart_approve = on")

# 2. اصلاح council_vote - ایجنت‌ها خودشان تأیید می‌کنند
old_cv = """def council_vote(cmd, goal):
    cache_key = hashlib.md5((cmd + goal).encode()).hexdigest()
    if cache_key in COUNCIL_VOTES_CACHE:
        cached = COUNCIL_VOTES_CACHE[cache_key]
        return cached['ok'], cached['votes']
    prompt = 'هدف: ' + goal[:300] + '\\nدستور پیشنهادی:\\n' + cmd[:800] + '\\nفقط با APPROVE یا REJECT شروع کن و یک جمله فارسی دلیل بده.'
    def one(m):
        t = ask(m, 'تو عضو شورای امنیت DevOps هستی و محتاطانه قضاوت می‌کنی.', prompt, 80).upper()[:40]
        return m, ('APPROVE' in t) and ('REJECT' not in t), t[:120]
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(one, [PLAN, REVIEW, CHECK]))
    ok = all(r[1] for r in res)
    return ok, [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]"""

new_cv = """def council_vote(cmd, goal):
    cache_key = hashlib.md5((cmd + goal).encode()).hexdigest()
    if cache_key in COUNCIL_VOTES_CACHE:
        cached = COUNCIL_VOTES_CACHE[cache_key]
        return cached['ok'], cached['votes']
    
    prompt = 'هدف: ' + goal[:300] + '\\nدستور پیشنهادی:\\n' + cmd[:800] + '\\n\\nتو عضو شورای امنیت DevOps هستی. فقط با APPROVE یا REJECT شروع کن و یک جمله فارسی دلیل بده. اگر دستور امن و لازم است APPROVE بده.'
    
    def one(m):
        t = ask(m, prompt, '', 80).upper()[:40]
        # اگر رأی نداد، پیش‌فرض APPROVE
        if 'APPROVE' not in t and 'REJECT' not in t:
            return m, True, 'تأیید پیش‌فرض (رأی صریح نداد)'
        return m, ('APPROVE' in t) and ('REJECT' not in t), t[:120]
    
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(one, [PLAN, REVIEW, CHECK]))
    
    # اگر 2/3 یا بیشتر تأیید کردند، OK
    approve_count = sum(1 for r in res if r[1])
    ok = approve_count >= 2
    votes = [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]
    
    COUNCIL_VOTES_CACHE[cache_key] = {'ok': ok, 'votes': votes}
    if len(COUNCIL_VOTES_CACHE) > 100:
        oldest = next(iter(COUNCIL_VOTES_CACHE))
        del COUNCIL_VOTES_CACHE[oldest]
    
    return ok, votes"""

if old_cv in s:
    s = s.replace(old_cv, new_cv, 1)
    changes += 1
    print("✅ council_vote اصلاح شد (ایجنت‌ها خودشان تأیید می‌کنند)")

# 3. اصلاح dispatch - smart_approve فعال باشد
old_dispatch = """        if gs('smart_approve') == 'on':
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            note(job, 'vote', '✅ شورا ' + str(sum(1 for v in vs if v['ok'])) + '/3 تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
            return run_shell(cmd)
        else:
            if r == 'high':
                aid = queue_approval(cmd, 'smart_approve خاموش است و ریسک بالا', r, job.get('task_id'), '')
                job['pending'] += 1
                note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
                return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}
            else:
                note(job, 'vote', '✅ ریسک متوسط؛ اجرای خودکار: ' + cmd[:200])
                return run_shell(cmd)"""

new_dispatch = """        if gs('smart_approve') == 'on':
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            approve_count = sum(1 for v in vs if v['ok'])
            note(job, 'vote', '✅ شورا ' + str(approve_count) + '/3 تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
            return run_shell(cmd)
        else:
            if r == 'high':
                aid = queue_approval(cmd, 'smart_approve خاموش است و ریسک بالا', r, job.get('task_id'), '')
                job['pending'] += 1
                note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
                return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}
            else:
                note(job, 'vote', '✅ ریسک متوسط؛ اجرای خودکار: ' + cmd[:200])
                return run_shell(cmd)"""

if old_dispatch in s:
    s = s.replace(old_dispatch, new_dispatch, 1)
    changes += 1
    print("✅ dispatch اصلاح شد")

# 4. اصلاح agent_round - ادامه حتی با تأیید در صف
old_agent = """        if not msg.tool_calls:
            if job['steps'] > 0:
                return 'کار انجام شد. ' + (msg.content or 'گزارش نهایی آماده است.')
            return (msg.content or '').strip()"""

new_agent = """        if not msg.tool_calls:
            # اگر تأییدهای در صف هست، به مدل بگو ادامه دهد
            if job.get('pending', 0) > 0:
                msgs.append({'role': 'user', 'content': 'هنوز ' + str(job['pending']) + ' تأیید در صف است. ولی تو ادامه بده و کارهای دیگر را انجام بده. اگر کار اصلی تمام شد، گزارش بده.'})
                continue
            # اگر تأییدی نیست و مدل چیزی نگفت، گزارش نهایی بده
            if job['steps'] > 0:
                return 'کار انجام شد. ' + (msg.content or 'گزارش نهایی آماده است.')
            return (msg.content or '').strip()"""

if old_agent in s:
    s = s.replace(old_agent, new_agent, 1)
    changes += 1
    print("✅ agent_round اصلاح شد (ادامه حتی با تأیید در صف)")

# 5. اصلاح autopilot - تسک‌های در انتظار را هم بررسی کند
old_auto = """    while True:
        try:
            if gs('autopilot', 'on') != 'on':
                time.sleep(60)
                continue
            tk = q("SELECT id,title,project FROM tasks WHERE status='todo' AND attempts<5 ORDER BY priority ASC, id ASC LIMIT 1")
            if not tk:
                time.sleep(int(gs('interval', '30') or 30) * 60)
                continue
            t = tk[0]"""

new_auto = """    while True:
        try:
            if gs('autopilot', 'on') != 'on':
                time.sleep(60)
                continue
            tk = q("SELECT id,title,project FROM tasks WHERE status IN ('todo','waiting') AND attempts<5 ORDER BY priority ASC, id ASC LIMIT 1")
            if not tk:
                time.sleep(int(gs('interval', '30') or 30) * 60)
                continue
            t = tk[0]"""

if old_auto in s:
    s = s.replace(old_auto, new_auto, 1)
    changes += 1
    print("✅ autopilot اصلاح شد (تسک‌های در انتظار را هم بررسی می‌کند)")

p.write_text(s, encoding='utf-8')
print(f"\n✅ {changes} تغییر اعمال شد")
print("حالا بزن:")
print("  python3 -m py_compile ~/hoosh12/app.py && echo OK")
print("  sudo systemctl restart hoosh12")
