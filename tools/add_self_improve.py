#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# اضافه کردن تابع خودتکاملی بعد از تابع learn
idx = s.find("def learn(job):")
if idx == -1:
    print("❌ learn پیدا نشد")
    exit(1)

# پیدا کردن پایان learn
end_idx = s.find("\ndef finish(job, status):", idx)
if end_idx == -1:
    print("❌ پایان learn پیدا نشد")
    exit(1)

# کد خودتکاملی
self_improve_code = """

def self_improve(job):
    """سیستم خودتکاملی - تحلیل عملیات و پیشنهاد بهبود"""
    if gs('learn', 'on') != 'on':
        return
    
    # تحلیل عملیات
    analysis_prompt = f"""تو یک مهندس ارشد DevOps هستی. عملیات زیر را تحلیل کن:

هدف: {job['goal'][:300]}
نتیجه: {job['final'][:500]}
تعداد دستورات: {sum(1 for e in job['ev'] if e['k'] == 'cmd')}
خطاها: {sum(1 for e in job['ev'] if e['k'] == 'err')}
مدت زمان: {int(time.time() - job['t0'])} ثانیه

لطفاً:
1. نقاط قوت و ضعف را شناسایی کن
2. پیشنهادات بهبود بده (حداکثر 3 مورد)
3. اگر الگویی تکراری است، آن را شناسایی کن

فقط JSON برگردان: {{"strengths": [...], "weaknesses": [...], "suggestions": [...]}}"""
    
    try:
        analysis = ask(REVIEW, analysis_prompt, '', 400)
        
        # ذخیره در حافظه
        q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)',
          ('last_analysis', analysis[:1000], now()))
        
        # اضافه کردن به گزارش
        note(job, 'self_improve', '🧠 تحلیل خودتکاملی: ' + analysis[:200])
        
    except Exception as e:
        note(job, 'err', 'خطا در خودتکاملی: ' + str(e)[:100])

"""

# اضافه کردن قبل از finish
s = s[:end_idx] + self_improve_code + s[end_idx:]

# اضافه کردن فراخوانی self_improve در execute
exec_idx = s.find("def execute(job):")
if exec_idx != -1:
    # پیدا کردن learn(job) در execute
    learn_call_idx = s.find("learn(job)", exec_idx)
    if learn_call_idx != -1:
        # اضافه کردن self_improve بعد از learn
        s = s[:learn_call_idx + len("learn(job)")] + "\n        self_improve(job)" + s[learn_call_idx + len("learn(job)"):]
        print("✅ self_improve به execute اضافه شد")

p.write_text(s, encoding='utf-8')
print("✅ سیستم خودتکاملی اضافه شد")
print("   - تحلیل خودکار عملیات")
print("   - شناسایی نقاط قوت و ضعف")
print("   - ذخیره در حافظه")
