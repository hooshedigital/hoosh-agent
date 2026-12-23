#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن بخش dispatch
idx = s.find("def dispatch(job, name, a):")
if idx == -1:
    print("❌ dispatch پیدا نشد")
    exit(1)

# پیدا کردن بخش execute_shell_command
exec_idx = s.find("if name == 'execute_shell_command':", idx)
if exec_idx == -1:
    print("❌ execute_shell_command پیدا نشد")
    exit(1)

# پیدا کردن پایان بخش execute_shell_command
end_idx = s.find("if name == 'web_search':", exec_idx)
if end_idx == -1:
    print("❌ پایان execute_shell_command پیدا نشد")
    exit(1)

# کد جدید برای تأیید خودکار کامل
new_code = """if name == 'execute_shell_command':
        cmd = str(a.get('command', '')).strip()
        if not cmd:
            return {'error': 'دستور خالی است'}
        r = risk_of(cmd)
        if r == 'blocked':
            note(job, 'err', 'مسدود توسط سیاست امنیتی: ' + cmd[:200])
            return {'error': 'blocked'}
        
        # تأیید خودکار کامل - همه چیز اجرا می‌شود
        if gs('smart_approve') == 'on':
            # شورا رأی می‌دهد ولی همیشه اجرا می‌شود
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            approve_count = sum(1 for v in vs if v['ok'])
            note(job, 'vote', '✅ شورا ' + str(approve_count) + '/3 - اجرای خودکار (' + r + '): ' + cmd[:200])
            # همیشه اجرا کن - بدون توقف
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
                return run_shell(cmd)
        
"""

# جایگزینی
s = s[:exec_idx] + new_code + s[end_idx:]

p.write_text(s, encoding='utf-8')
print("✅ تأیید خودکار کامل اصلاح شد")
print("   حالا وقتی smart_approve روشن است، همه چیز خودکار اجرا می‌شود")
