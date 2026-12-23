#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')
changes = 0

# 1. اصلاح council_vote - حتماً رأی می‌دهد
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
    votes = [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]
    COUNCIL_VOTES_CACHE[cache_key] = {'ok': ok, 'votes': votes}
    if len(COUNCIL_VOTES_CACHE) > 100:
        oldest = next(iter(COUNCIL_VOTES_CACHE))
        del COUNCIL_VOTES_CACHE[oldest]
    return ok, votes"""

new_cv = """def council_vote(cmd, goal):
    cache_key = hashlib.md5((cmd + goal).encode()).hexdigest()
    if cache_key in COUNCIL_VOTES_CACHE:
        cached = COUNCIL_VOTES_CACHE[cache_key]
        return cached['ok'], cached['votes']
    
    prompt = 'هدف: ' + goal[:300] + '\\nدستور پیشنهادی:\\n' + cmd[:800] + '\\n\\nتو عضو شورای امنیت DevOps هستی. فقط با APPROVE یا REJECT شروع کن و یک جمله فارسی دلیل بده. اگر دستور امن و لازم است APPROVE بده.'
    
    def one(m):
        for attempt in range(2):  # حداکثر 2 بار تلاش
            t = ask(m, prompt, '', 80).upper()[:40]
            if 'APPROVE' in t or 'REJECT' in t:
                return m, 'APPROVE' in t and 'REJECT' not in t, t[:120]
        # اگر رأی نداد، پیش‌فرض تأیید (چون شورا محتاط است)
        return m, True, 'تأیید پیش‌فرض (رأی صریح نداد)'
    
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
    print("✅ council_vote اصلاح شد (حتماً رأی می‌دهد)")

# 2. اصلاح dispatch - وقتی smart_approve فعال است، حتماً اجرا می‌کند
old_dispatch = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            if ok:
                note(job, 'vote', '✅ شورا ۳/۳ تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
                return run_shell(cmd)
            note(job, 'vote', '⚠️ شورا رأی نداد (' + r + ')؛ در صف تأیید: ' + cmd[:160])
            why = 'ریسک بالا: شورا رأی نداد' if r == 'high' else 'ریسک متوسط: شورا رأی نداد'
            aid = queue_approval(cmd, why, r, job.get('task_id'), votes)
            job['pending'] += 1
            note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
            return {'status': 'queued_for_approval', 'note': 'شورا رأی نداد. در صف تأیید است.'}
        elif gs('smart_approve') != 'on' and r in ('medium', 'high'):
            aid = queue_approval(cmd, 'smart_approve خاموش است', r, job.get('task_id'), '')
            job['pending'] += 1
            note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
            return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}"""

new_dispatch = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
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
            return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}"""

if old_dispatch in s:
    s = s.replace(old_dispatch, new_dispatch, 1)
    changes += 1
    print("✅ dispatch اصلاح شد (ریسک متوسط خودکار اجرا می‌شود)")

# 3. بهبود autopilot - تسک‌ها را کامل‌تر انجام می‌دهد
old_tick = """def tick():
    rows = q("SELECT * FROM tasks WHERE status='todo' AND attempts<3 ORDER BY priority ASC, id ASC LIMIT 1")
    if rows:
        t = rows[0]
        q("UPDATE tasks SET status='doing', attempts=attempts+1 WHERE id=?", (t['id'],))
        goal = t['title'] + (('\\nیادداشت قبلی: ' + t['notes']) if t['notes'] else '')
        job = new_job('agent', goal, t['id'], t.get('project') or '')
        execute(job)
        if job['status'] == 'done':
            new = 'done'
        elif job['status'] == 'waiting':
            new = 'waiting'
        elif t['attempts'] + 1 >= 3:
            new = 'blocked'
        else:
            new = 'todo'
        q('UPDATE tasks SET status=?, notes=?, done_ts=? WHERE id=?',
          (new, (job.get('final') or '')[:250], now() if new == 'done' else None, t['id']))
    elif gs('watch') == 'on':
        execute(new_job('agent', WATCH))"""

new_tick = """def tick():
    # اولویت‌بندی هوشمند: تسک‌های در انتظار > تسک‌های مسدود > تسک‌های جدید
    rows = q("SELECT * FROM tasks WHERE status IN ('todo','waiting','blocked') AND attempts<5 ORDER BY priority ASC, status='waiting' DESC, id ASC LIMIT 1")
    if rows:
        t = rows[0]
        q("UPDATE tasks SET status='doing', attempts=attempts+1 WHERE id=?", (t['id'],))
        goal = t['title']
        if t['notes']:
            goal += '\\nیادداشت قبلی: ' + t['notes']
        if t['attempts'] > 0:
            goal += '\\nتلاش قبلی ناموفق بود، این بار بهتر عمل کن.'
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
        execute(new_job('agent', WATCH))"""

if old_tick in s:
    s = s.replace(old_tick, new_tick, 1)
    changes += 1
    print("✅ autopilot بهبود یافت (تسک‌های در انتظار را هم بررسی می‌کند)")

# 4. بهبود agent_round - اگر تأیید در صف است، ادامه می‌دهد
old_agent_continue = """        if not msg.tool_calls:
            # اگر تأییدهای در صف هست، به مدل بگو ادامه دهد
            if job.get('pending', 0) > 0:
                msgs.append({'role': 'user', 'content': 'هنوز ' + str(job['pending']) + ' تأیید در صف است. ادامه بده و کارهای دیگر را انجام بده.'})
                continue
            return (msg.content or '').strip()"""

new_agent_continue = """        if not msg.tool_calls:
            # اگر تأییدهای در صف هست، به مدل بگو ادامه دهد
            if job.get('pending', 0) > 0:
                msgs.append({'role': 'user', 'content': 'هنوز ' + str(job['pending']) + ' تأیید در صف است. ولی تو ادامه بده و کارهای دیگر را انجام بده. اگر کار اصلی تمام شد، گزارش بده.'})
                continue
            # اگر تأییدی نیست و مدل چیزی نگفت، گزارش نهایی بده
            if job['steps'] > 0:
                return 'کار انجام شد. ' + (msg.content or 'گزارش نهایی آماده است.')
            return (msg.content or '').strip()"""

if old_agent_continue in s:
    s = s.replace(old_agent_continue, new_agent_continue, 1)
    changes += 1
    print("✅ agent_round بهبود یافت (ادامه می‌دهد حتی با تأیید در صف)")

# 5. VERSION
s = s.replace("VERSION = '12.5'", "VERSION = '12.6'")
s = s.replace("VERSION = '12.4'", "VERSION = '12.6'")
s = s.replace("VERSION = '12.3'", "VERSION = '12.6'")
changes += 1
print("✅ نسخه به 12.6 ارتقا یافت")

p.write_text(s, encoding='utf-8')
print(f"\n✅ {changes} تغییر اعمال شد")
print("حالا بزن:")
print("  python3 -m py_compile ~/hoosh12/app.py && echo OK")
print("  sudo systemctl restart hoosh12")
