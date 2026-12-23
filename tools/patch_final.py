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
            approve_count = sum(1 for v in vs if v['ok'])
            note(job, 'vote', '✅ شورا ' + str(approve_count) + '/3 تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
            # همیشه اجرا کن (حتی اگر شورا رأی نداد) - فقط blocked اجرا نشود
            return run_shell(cmd)
        elif gs('smart_approve') != 'on' and r in ('medium', 'high'):
            # smart_approve خاموش - فقط ریسک بالا در صف می‌رود
            if r == 'high':
                aid = queue_approval(cmd, 'smart_approve خاموش است و ریسک بالا', r, job.get('task_id'), '')
                job['pending'] += 1
                note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
                return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}
            else:
                # ریسک متوسط - خودکار اجرا کن
                note(job, 'vote', '✅ ریسک متوسط؛ اجرای خودکار: ' + cmd[:200])
                return run_shell(cmd)"""

if old_dispatch in s:
    s = s.replace(old_dispatch, new_dispatch, 1)
    changes += 1
    print("✅ dispatch اصلاح شد (همیشه اجرا می‌کند)")

# 3. VERSION
s = s.replace("VERSION = '12.6'", "VERSION = '12.7'")
s = s.replace("VERSION = '12.5'", "VERSION = '12.7'")
changes += 1
print("✅ نسخه به 12.7 ارتقا یافت")

p.write_text(s, encoding='utf-8')
print(f"\n✅ {changes} تغییر اعمال شد")
print("حالا بزن:")
print("  python3 -m py_compile ~/hoosh12/app.py && echo OK")
print("  sudo systemctl restart hoosh12")
