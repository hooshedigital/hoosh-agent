#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن تابع finish
idx = s.find("def finish(job, status):")
if idx == -1:
    print("❌ finish پیدا نشد")
    exit(1)

# پیدا کردن پایان تابع finish
end_idx = s.find("\ndef execute(job):", idx)
if end_idx == -1:
    print("❌ پایان finish پیدا نشد")
    exit(1)

# کد جدید برای گزارش‌دهی بهتر
new_finish = """def finish(job, status):
    cmds = sum(1 for e in job['ev'] if e['k'] == 'cmd')
    dur = int(time.time() - job['t0'])
    
    # تولید توضیحات دقیق‌تر
    status_explain = {
        'done': '✅ کار با موفقیت کامل شد',
        'partial': '⏳ کار ناتمام است - می‌توانید ادامه دهید',
        'waiting': '✋ منتظر تأیید شماست',
        'error': '❌ خطایی رخ داد - لطفاً بررسی کنید'
    }.get(status, status)
    
    # تولید گام بعدی هوشمند
    if status == 'done':
        next_step = 'کار کامل شد. می‌توانید تسک بعدی را شروع کنید یا گزارش را بررسی کنید.'
    elif status == 'partial':
        next_step = 'برای ادامه کار، دکمه "▶️ ادامه" را بزنید یا تسک را دوباره ارسال کنید.'
    elif status == 'waiting':
        next_step = 'در تب "✋ تأییدها" دستور را بررسی و تأیید کنید.'
    else:
        next_step = 'خطا را در کنسول بررسی کنید و دوباره تلاش کنید.'
    
    # ساخت گزارش کامل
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
        'pending': job['pending'],
        'result': job['final'] or '-',
        'check': job['check'] or '-',
        'review': job['review'] or '-',
        'next': next_step,
        'summary': generate_summary(job)
    }
    
    p1s = json.dumps(p1, ensure_ascii=False)
    p2s = json.dumps(job['ev'][-400:], ensure_ascii=False)
    
    q('INSERT OR REPLACE INTO runs(id,ts,mode,goal,status,p1,p2) VALUES(?,?,?,?,?,?,?)',
      (job['id'], job['start'], job['mode'], job['goal'][:300], status, p1s, p2s))
    
    # اضافه کردن به چت با توضیحات کامل
    chat_msg = f"""{status_explain}

📊 خلاصه عملیات:
• مدت زمان: {dur} ثانیه
• تعداد دستورات: {cmds}
• دورها: {job['rounds']}
• تماس با مدل: {job.get('calls', 0)}

🎯 نتیجه:
{job['final'] or '-'}

➡️ گام بعدی:
{next_step}"""
    
    addchat('agent', 'assistant', chat_msg)
    addchat('agent', 'assistant', 'گزارش کامل آماده شد: ' + status_explain, who='report:' + job['id'])

def generate_summary(job):
    """تولید خلاصه هوشمند از عملیات"""
    cmds = [e for e in job['ev'] if e['k'] == 'cmd']
    if not cmds:
        return 'هیچ دستوری اجرا نشد'
    
    summary_parts = []
    summary_parts.append(f"✅ {len(cmds)} دستور اجرا شد")
    
    # بررسی موفقیت
    errors = [e for e in job['ev'] if e['k'] == 'err']
    if errors:
        summary_parts.append(f"⚠️ {len(errors)} خطا رخ داد")
    
    # بررسی تأییدها
    if job.get('pending', 0) > 0:
        summary_parts.append(f"✋ {job['pending']} تأیید در صف")
    
    return ' | '.join(summary_parts)
"""

# جایگزینی
s = s[:idx] + new_finish + s[end_idx:]

p.write_text(s, encoding='utf-8')
print("✅ گزارش‌دهی بهبود یافت")
print("   - توضیحات دقیق‌تر")
print("   - خلاصه هوشمند")
print("   - گام بعدی خودکار")
