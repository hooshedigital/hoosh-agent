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

# 2. اضافه کردن کش
if 'import hashlib' not in s:
    s = s.replace("from flask import Flask, request, jsonify, Response",
                  "from flask import Flask, request, jsonify, Response\nimport hashlib\n\nCOUNCIL_VOTES_CACHE = {}\nCLAUDE_CACHE = {}", 1)
    changes += 1
    print("✅ کش اضافه شد")

# 3. اصلاح council_vote با کش
if 'cache_key = hashlib.md5' not in s:
    old_cv = """def council_vote(cmd, goal):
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
    
    if old_cv in s:
        s = s.replace(old_cv, new_cv, 1)
        changes += 1
        print("✅ council_vote با کش اصلاح شد")

# 4. اصلاح dispatch - شورا خودکار اجرا می‌کند
if 'شورا ۳/۳ تأیید کرد؛ اجرای خودکار' in s:
    old_disp = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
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
    
    new_disp = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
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
    
    if old_disp in s:
        s = s.replace(old_disp, new_disp, 1)
        changes += 1
        print("✅ dispatch اصلاح شد")

# 5. اصلاح claude_proposals - بدون تأیید جداگانه
if 'Claude نیاز به تأیید جداگانه ندارد' not in s:
    old_cp = """def claude_proposals(text):
    made = 0
    for block in re.findall(r'```(?:bash|sh|shell)?\\n(.*?)```', text, re.S):
        cmd = block.strip()
        if not cmd or risk_of(cmd) == 'blocked':
            continue
        queue_approval(cmd, 'پیشنهاد Claude: فقط با تأیید تو اجرا می‌شود', risk_of(cmd))
        made += 1
    return made"""
    
    new_cp = """def claude_proposals(text, job=None):
    made = 0
    for block in re.findall(r'```(?:bash|sh|shell)?\\n(.*?)```', text, re.S):
        cmd = block.strip()
        if not cmd or risk_of(cmd) == 'blocked':
            continue
        aid = queue_approval(cmd, 'دستور Claude - کاربر در چت تأیید می‌کند', 'claude', None, '')
        made += 1
        if job:
            note(job, 'claude_cmd', '🟣 Claude دستور پیشنهاد داد #' + aid + ': ' + cmd[:150])
    return made"""
    
    if old_cp in s:
        s = s.replace(old_cp, new_cp, 1)
        changes += 1
        print("✅ claude_proposals اصلاح شد")

# 6. اصلاح r_claude
if 'claude_proposals(ans, None)' not in s:
    s = s.replace('claude_proposals(ans)', 'claude_proposals(ans, None)', 1)
    changes += 1
    print("✅ r_claude اصلاح شد")

# 7. اضافه کردن خودتکاملی
if 'def self_evaluate():' not in s:
    evolve_code = """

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

"""
    s = s.replace("if __name__ == '__main__':", evolve_code + "\nif __name__ == '__main__':")
    changes += 1
    print("✅ خودتکاملی اضافه شد")

# 8. اضافه کردن evolve_loop به main
if 'threading.Thread(target=evolve_loop' not in s:
    old_main = """if __name__ == '__main__':
    threading.Thread(target=autopilot, daemon=True).start()"""
    new_main = """if __name__ == '__main__':
    threading.Thread(target=autopilot, daemon=True).start()
    threading.Thread(target=evolve_loop, daemon=True).start()"""
    if old_main in s:
        s = s.replace(old_main, new_main, 1)
        changes += 1
        print("✅ evolve_loop به main اضافه شد")

# 9. VERSION
s = s.replace("VERSION = '12.4'", "VERSION = '12.5'")
s = s.replace("VERSION = '12.3'", "VERSION = '12.5'")
s = s.replace("VERSION = '12.2'", "VERSION = '12.5'")
changes += 1
print("✅ نسخه به 12.5 ارتقا یافت")

p.write_text(s, encoding='utf-8')
print(f"\n✅ {changes} تغییر اعمال شد")
print("حالا بزن:")
print("  python3 -m py_compile ~/hoosh12/app.py && echo OK")
print("  sudo systemctl restart hoosh12")
