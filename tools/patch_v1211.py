#!/usr/bin/env python3
import pathlib, re

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')
changes = 0

# 1. VERSION upgrade
s = s.replace("VERSION = '12.10'", "VERSION = '12.11'")
s = s.replace("VERSION = '12.9'", "VERSION = '12.11'")
s = s.replace("VERSION = '12.8'", "VERSION = '12.11'")
changes += 1

# 2. Fix dispatch - auto approve when smart_approve is on
# Find the execute_shell_command block in dispatch
old_block = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            if ok:
                note(job, 'vote', '✅ شورا ۳/۳ تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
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

new_block = """        if gs('smart_approve') == 'on':
            # FULL AUTO: council votes but execution always proceeds
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            approve_count = sum(1 for v in vs if v['ok'])
            note(job, 'vote', '🤖 شورا ' + str(approve_count) + '/3 - اجرای خودکار (' + r + '): ' + cmd[:200])
            return run_shell(cmd)
        elif r in ('medium', 'high'):
            # smart_approve off: queue for approval
            aid = queue_approval(cmd, 'smart_approve خاموش است', r, job.get('task_id'), '')
            job['pending'] += 1
            note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
            return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}"""

if old_block in s:
    s = s.replace(old_block, new_block, 1)
    changes += 1
    print("✅ dispatch: تأیید خودکار کامل")
else:
    # Try alternative pattern
    alt_old = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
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
            # smart_approve خاموش - همیشه در صف تأیید
            aid = queue_approval(cmd, 'smart_approve خاموش است', r, job.get('task_id'), '')
            job['pending'] += 1
            note(job, 'approval', '✋ در صف تأیید #' + aid + ' (' + r + '): ' + cmd[:300])
            return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}"""
    if alt_old in s:
        s = s.replace(alt_old, new_block, 1)
        changes += 1
        print("✅ dispatch: تأیید خودکار کامل (الگوی جایگزین)")
    else:
        print("⚠️ dispatch: الگو پیدا نشد - بررسی دستی لازم است")

# 3. Improve finish - better reporting
old_finish_start = "def finish(job, status):\n    cmds = sum(1 for e in job['ev'] if e['k'] == 'cmd')\n    dur = int(time.time() - job['t0'])\n    nxt = {'done': 'کار کامل شد. نتیجه را بررسی کن.',"
new_finish_start = """def finish(job, status):
    cmds = sum(1 for e in job['ev'] if e['k'] == 'cmd')
    dur = int(time.time() - job['t0'])
    
    # Smart next-step generation
    if status == 'done':
        nxt = 'کار کامل شد. می‌توانید تسک بعدی را شروع کنید.'
    elif status == 'partial':
        nxt = 'کار ناتمام است. دکمه ادامه را بزنید یا تسک را دوباره ارسال کنید.'
    elif status == 'waiting':
        nxt = 'در تب تأییدها، دستور را بررسی و تأیید کنید.'
    else:
        nxt = 'خطا را در کنسول بررسی کنید و دوباره تلاش کنید.'
    
    # Generate smart summary
    errors = sum(1 for e in job['ev'] if e['k'] == 'err')
    approvals = job.get('pending', 0)
    summary_parts = [str(cmds) + ' دستور اجرا شد']
    if errors > 0:
        summary_parts.append(str(errors) + ' خطا')
    if approvals > 0:
        summary_parts.append(str(approvals) + ' تأیید در صف')
    summary = ' | '.join(summary_parts)
    
    # Status explanation
    status_explain = {
        'done': 'کامل شد',
        'partial': 'ناتمام - قابل ادامه',
        'waiting': 'منتظر تأیید',
        'error': 'خطا'
    }.get(status, status)
    
    # Old nxt variable (kept for compatibility)
    nxt_old = {'done': 'کار کامل شد. نتیجه را بررسی کن.',"""

if old_finish_start in s:
    s = s.replace(old_finish_start, new_finish_start, 1)
    changes += 1
    print("✅ finish: گزارش‌دهی بهبود یافت")

# 4. Add self_improve function (if not exists)
if 'def self_improve(job):' not in s:
    # Find position after learn function
    learn_idx = s.find("def learn(job):")
    if learn_idx != -1:
        finish_idx = s.find("\ndef finish(job, status):", learn_idx)
        if finish_idx != -1:
            self_improve_code = '''

def self_improve(job):
    """Self-improvement: analyze operation and save insights"""
    if gs('learn', 'on') != 'on':
        return
    try:
        cmds_count = sum(1 for e in job['ev'] if e['k'] == 'cmd')
        err_count = sum(1 for e in job['ev'] if e['k'] == 'err')
        duration = int(time.time() - job['t0'])
        
        prompt = (
            "Analyze this DevOps operation and return JSON only:\\n"
            '{"strengths": [...], "weaknesses": [...], "suggestions": [...]}\\n\\n'
            "Goal: " + job['goal'][:300] + "\\n"
            "Result: " + (job['final'] or '')[:500] + "\\n"
            "Commands: " + str(cmds_count) + "\\n"
            "Errors: " + str(err_count) + "\\n"
            "Duration: " + str(duration) + "s"
        )
        analysis = ask(REVIEW, prompt, '', 400)
        q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)',
          ('last_analysis', analysis[:1000], now()))
        note(job, 'self_improve', '🧠 Self-analysis: ' + analysis[:200])
    except Exception as e:
        note(job, 'err', 'Self-improve error: ' + str(e)[:100])

'''
            s = s[:finish_idx] + self_improve_code + s[finish_idx:]
            changes += 1
            print("✅ self_improve: تابع اضافه شد")
            
            # Add call to self_improve in execute
            exec_idx = s.find("def execute(job):")
            if exec_idx != -1:
                learn_call = s.find("learn(job)", exec_idx)
                if learn_call != -1:
                    insert_pos = learn_call + len("learn(job)")
                    s = s[:insert_pos] + "\n        self_improve(job)" + s[insert_pos:]
                    changes += 1
                    print("✅ self_improve: فراخوانی در execute اضافه شد")

# 5. Improve council_vote - always vote
old_cv_return = "    ok = all(r[1] for r in res)\n    return ok, [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]"
new_cv_return = """    # If no clear vote, default to APPROVE (council must decide)
    approve_count = sum(1 for r in res if r[1])
    ok = approve_count >= 2  # 2/3 majority
    return ok, [{'m': r[0], 'ok': r[1], 'say': r[2]} for r in res]"""

if old_cv_return in s:
    s = s.replace(old_cv_return, new_cv_return, 1)
    changes += 1
    print("✅ council_vote: رأی‌دهی بهبود یافت")

# Save
p.write_text(s, encoding='utf-8')
print(f"\n✅ {changes} تغییر اعمال شد - نسخه 12.11")
