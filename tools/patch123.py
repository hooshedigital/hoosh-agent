#!/usr/bin/env python3
import pathlib, re

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')
changes = 0

# 1. smart_approve پیش‌فرض on
s = s.replace("('smart_approve', 'off')", "('smart_approve', 'on')", 1)
changes += 1

# 2. ریسک بالا هم با رأی یکپارچه شورا خودکار اجرا شود
old = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            if ok and r == 'medium':
                note(job, 'vote', 'شورا تأیید کرد؛ اجرای خودکار: ' + cmd[:200])
                return run_shell(cmd)
            note(job, 'vote', 'نظر شورا (' + ('تأیید' if ok else 'رد') + ')؛ تصمیم نهایی با تو: ' + cmd[:160])"""
new = """        if gs('smart_approve') == 'on' and r in ('medium', 'high'):
            ok, vs = council_vote(cmd, job['goal'])
            votes = json.dumps(vs, ensure_ascii=False)
            if ok:
                note(job, 'vote', 'شورا ۳/۳ تأیید کرد؛ اجرای خودکار (' + r + '): ' + cmd[:200])
                return run_shell(cmd)
            note(job, 'vote', 'شورا رأی نداد (' + r + ')؛ در صف تأیید: ' + cmd[:160])"""
if old in s:
    s = s.replace(old, new, 1)
    changes += 1
else:
    print("⚠️  الگوی ۲ پیدا نشد")

# 3. گزارش: اگر p1 JSON نبود، متنی نمایش بده
old = """function reportCard(d){
 var p={};try{p=JSON.parse(d.p1||"{}")}catch(e){}"""
new = """function reportCard(d){
 var p={};try{p=JSON.parse(d.p1||"{}")}catch(e){p={status_fa:d.p1||"-",result:"",check:"",review:"",next:"",mode:d.mode||"",goal:d.goal||"",start:d.ts||"",end:"",cmds:0,rounds:0,calls:0,pending:0}}"""
if old in s:
    s = s.replace(old, new, 1)
    changes += 1
else:
    print("⚠️  الگوی ۳ پیدا نشد")

# 4. کیفیت: max_tokens بالاتر
s = s.replace("'max_tokens': 900", "'max_tokens': 1200")
s = s.replace("'max_tokens': 800", "'max_tokens': 1000")
changes += 1

# 5. SYS prompt بهتر
old_sys = """SYS = ('تو Hoosh هستی؛ ایجنت DevOps روی یک سرور Ubuntu با CyberPanel. فارسی، دقیق و کوتاه. '
       'برای هر وضعیت یا عملیات سروری فقط از execute_shell_command استفاده کن و چیزی را بدون خروجی ادعا نکن. '
       'اول با دستورهای فقط‌خواندنی وضعیت را بسنج. دستورهای تغییردهنده را هم بفرست؛ سیستم ریسک را می‌سنجد. '
       'اگر نتیجه queued_for_approval بود، در گزارش بیاور. وقتی کار واقعاً تمام شد، بنویس: انجام شد / شاهد / باقی‌مانده.')"""
new_sys = """SYS = ('تو Hoosh هستی؛ ایجنت DevOps حرفه‌ای روی سرور Ubuntu با CyberPanel. فارسی، دقیق و کامل. '
       'برای هر وضعیت سروری فقط execute_shell_command را صدا بزن و هرگز بدون خروجی ادعا نکن. '
       'روش کار: ۱) اول با دستورهای فقط‌خواندنی (ls, cat, systemctl status, df, free, journalctl) وضعیت را کامل بسنج. '
       '۲) سپس قدم‌به‌قدم عمل کن و بعد از هر دستور خروجی را بررسی کن. '
       '۳) اگر خطا دیدی، علت را پیدا کن و رفع کن. '
       '۴) وقتی کار تمام شد، گزارش کامل بده: ✅ انجام شد (با شاهد خروجی) / ⚠️ باقی‌مانده (اگر هست). '
       'نکته مهم: تا وقتی کار واقعاً تمام نشده، ابزار صدا زدن را متوقف نکن. اگر به سقف گام رسیدی، خلاصه‌ای از پیشرفت و گام بعدی بنویس.')"""
if old_sys in s:
    s = s.replace(old_sys, new_sys, 1)
    changes += 1
else:
    print("⚠️  الگوی ۵ پیدا نشد")

# 6. VERSION
s = s.replace("VERSION = '12.2'", "VERSION = '12.3'")
changes += 1

p.write_text(s, encoding='utf-8')
print(f"✅ {changes} تغییر اعمال شد")
print("حالا بزن:")
print("  python3 -m py_compile ~/hoosh12/app.py && echo OK")
print("  sudo systemctl restart hoosh12")
