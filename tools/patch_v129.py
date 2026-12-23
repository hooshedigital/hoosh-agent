#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# 1. ارتقای VERSION
s = s.replace("VERSION = '12.8'", "VERSION = '12.9'")

# 2. اصلاح dispatch - تأیید خودکار کامل
old_dispatch = """        if gs('smart_approve') == 'on':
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

new_dispatch = """        if gs('smart_approve') == 'on':
            # تأیید خودکار کامل - همه چیز اجرا می‌شود
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            approve_count = sum(1 for v in vs if v['ok'])
            note(job, 'vote', '✅ شورا ' + str(approve_count) + '/3 - اجرای خودکار (' + r + '): ' + cmd[:200])
            # همیشه اجرا کن (حتی اگر شورا رأی نداد)
            return run_shell(cmd)
        else:
            # smart_approve خاموش - فقط ریسک بالا در صف می‌رود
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
    print("✅ dispatch اصلاح شد - تأیید خودکار کامل")

# 3. اصلاح council_vote - حتماً رأی می‌دهد
old_cv = """def council_vote(cmd, goal):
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
        # اگر رأی نداد، پیش‌فرض APPROVE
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
    print("✅ council_vote اصلاح شد - حتماً رأی می‌دهد")

p.write_text(s, encoding='utf-8')
print(f"✅ بک‌اند v12.9 ارتقا یافت")
