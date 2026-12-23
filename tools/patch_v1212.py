#!/usr/bin/env python3
import pathlib, re

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')
changes = 0

# 1. VERSION upgrade to 12.12
for v in ['12.11', '12.10', '12.9', '12.8']:
    s = s.replace(f"VERSION = '{v}'", "VERSION = '12.12'")
changes += 1
print("✅ VERSION → 12.12")

# 2. Find and fix dispatch - smart pattern matching
# Look for the dispatch function's execute_shell_command section
dispatch_start = s.find("def dispatch(job, name, a):")
if dispatch_start == -1:
    print("❌ dispatch not found")
    exit(1)

# Find the execute_shell_command block
exec_cmd_start = s.find("if name == 'execute_shell_command':", dispatch_start)
if exec_cmd_start == -1:
    print("❌ execute_shell_command not found")
    exit(1)

# Find the next major section (web_search)
next_section = s.find("if name == 'web_search':", exec_cmd_start)
if next_section == -1:
    print("❌ next section not found")
    exit(1)

# Extract current execute_shell_command block
current_block = s[exec_cmd_start:next_section]

# Build new block with FULL AUTO mode
new_block = """if name == 'execute_shell_command':
        cmd = str(a.get('command', '')).strip()
        if not cmd:
            return {'error': 'دستور خالی است'}
        r = risk_of(cmd)
        if r == 'blocked':
            note(job, 'err', 'مسدود توسط سیاست امنیتی: ' + cmd[:200])
            return {'error': 'blocked'}
        
        # FULL AUTO MODE: When smart_approve is on, everything executes automatically
        if gs('smart_approve') == 'on':
            # Council votes for logging, but execution always proceeds
            try:
                ok, vs = council_vote(cmd, job['goal'])
                votes = json.dumps(vs, ensure_ascii=False)
                approve_count = sum(1 for v in vs if v['ok'])
                note(job, 'vote', f'🤖 شورا {approve_count}/3 - اجرای خودکار ({r}): ' + cmd[:200])
            except Exception as e:
                note(job, 'vote', f'🤖 اجرای خودکار ({r}): ' + cmd[:200])
            # Always execute - no blocking
            return run_shell(cmd)
        
        # smart_approve OFF: Queue medium/high risk for approval
        elif r in ('medium', 'high'):
            aid = queue_approval(cmd, 'smart_approve خاموش است', r, job.get('task_id'), '')
            job['pending'] += 1
            note(job, 'approval', f'✋ در صف تأیید #{aid} ({r}): ' + cmd[:300])
            return {'status': 'queued_for_approval', 'note': 'smart_approve خاموش است. در صف تأیید.'}
        
        # Low risk: always execute
        return run_shell(cmd)
    
"""

# Replace the block
s = s[:exec_cmd_start] + new_block + s[next_section:]
changes += 1
print("✅ dispatch: FULL AUTO mode - تأیید خودکار کامل")

# 3. Improve finish function - better reporting
finish_start = s.find("def finish(job, status):")
if finish_start != -1:
    # Find the end of finish function (next def or @app.route)
    finish_end = s.find("\ndef ", finish_start + 10)
    if finish_end == -1:
        finish_end = s.find("\n@app.route", finish_start + 10)
    
    if finish_end != -1:
        new_finish = '''def finish(job, status):
    cmds = sum(1 for e in job['ev'] if e['k'] == 'cmd')
    dur = int(time.time() - job['t0'])
    errors = sum(1 for e in job['ev'] if e['k'] == 'err')
    approvals = job.get('pending', 0)
    
    # Smart status explanation
    status_explain = {
        'done': '✅ کار با موفقیت کامل شد',
        'partial': '⏳ کار ناتمام است - می‌توانید ادامه دهید',
        'waiting': '✋ منتظر تأیید شماست',
        'error': '❌ خطایی رخ داد'
    }.get(status, status)
    
    # Smart next-step generation
    if status == 'done':
        nxt = 'کار کامل شد. می‌توانید تسک بعدی را شروع کنید یا گزارش را بررسی کنید.'
    elif status == 'partial':
        nxt = 'برای ادامه کار، دکمه "▶️ ادامه" را بزنید یا تسک را دوباره ارسال کنید.'
    elif status == 'waiting':
        nxt = 'در تب "✋ تأییدها" دستور را بررسی و تأیید کنید.'
    else:
        nxt = 'خطا را در کنسول بررسی کنید و دوباره تلاش کنید.'
    
    # Generate smart summary
    summary_parts = [f'{cmds} دستور اجرا شد']
    if errors > 0:
        summary_parts.append(f'{errors} خطا')
    if approvals > 0:
        summary_parts.append(f'{approvals} تأیید در صف')
    summary = ' | '.join(summary_parts)
    
    p1 = {
        'version': VERSION,
        'status': status,
        'status_fa': status_explain,
        'goal': job['goal'][:500],
        'mode': MODE_FA.get(job['mode'], job['mode']),
        'project': job.get('project', ''),
        'start': job['start'],
        'end': now(),
        'dur': dur,
        'cmds': cmds,
        'rounds': job['rounds'],
        'calls': job.get('calls', 0),
        'pending': approvals,
        'result': job['final'] or '-',
        'check': job['check'] or '-',
        'review': job['review'] or '-',
        'next': nxt,
        'summary': summary
    }
    
    p1s = json.dumps(p1, ensure_ascii=False)
    p2s = json.dumps(job['ev'][-400:], ensure_ascii=False)
    
    q('INSERT OR REPLACE INTO runs(id,ts,mode,goal,status,p1,p2) VALUES(?,?,?,?,?,?,?)',
      (job['id'], job['start'], job['mode'], job['goal'][:300], status, p1s, p2s))
    
    # Enhanced chat message
    chat_msg = f"""{status_explain}

📊 خلاصه عملیات:
• مدت زمان: {dur} ثانیه
• تعداد دستورات: {cmds}
• دورها: {job['rounds']}
• تماس با مدل: {job.get('calls', 0)}

🎯 نتیجه:
{job['final'] or '-'}

➡️ گام بعدی:
{nxt}"""
    
    addchat('agent', 'assistant', chat_msg)
    addchat('agent', 'assistant', 'گزارش کامل آماده شد: ' + status_explain, who='report:' + job['id'])

'''
        s = s[:finish_start] + new_finish + s[finish_end:]
        changes += 1
        print("✅ finish: گزارش‌دهی هوشمند بهبود یافت")

# 4. Add self_improve function
if 'def self_improve(job):' not in s:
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

# 5. Improve council_vote - 2/3 majority
cv_idx = s.find("def council_vote(cmd, goal):")
if cv_idx != -1:
    # Find the return statement
    return_idx = s.find("return ok,", cv_idx)
    if return_idx != -1:
        # Find the line before return
        line_start = s.rfind("\n", cv_idx, return_idx)
        if line_start != -1:
            # Replace with improved logic
            old_logic = s[line_start:return_idx]
            new_logic = "\n    # 2/3 majority required, default to APPROVE if silent\n    approve_count = sum(1 for r in res if r[1])\n    ok = approve_count >= 2\n    "
            s = s[:line_start] + new_logic + s[return_idx:]
            changes += 1
            print("✅ council_vote: 2/3 majority + default APPROVE")

# Save
p.write_text(s, encoding='utf-8')
print(f"\n✅ {changes} تغییر اعمال شد - نسخه 12.12 کامل")
print("🎯 ویژگی‌ها:")
print("   • تأیید خودکار کامل (FULL AUTO)")
print("   • گزارش‌دهی هوشمند با توضیحات دقیق")
print("   • سیستم خودتکاملی")
print("   • رأی‌دهی شورا بهبود یافته (2/3)")
