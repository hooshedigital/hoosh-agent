#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن تابع learn
idx = s.find("def learn(job):")
if idx == -1:
    print("learn not found")
    exit(1)

# پیدا کردن پایان learn
end_idx = s.find("\ndef finish(job, status):", idx)
if end_idx == -1:
    print("finish not found after learn")
    exit(1)

# کد خودتکاملی (بدون کاراکتر فارسی در triple-quoted)
self_improve_code = '''

def self_improve(job):
    """Self-improvement system - analyze operations and suggest improvements"""
    if gs('learn', 'on') != 'on':
        return
    
    # Analyze operation
    analysis_prompt = (
        "You are a senior DevOps engineer. Analyze this operation:\\n\\n"
        "Goal: " + job['goal'][:300] + "\\n"
        "Result: " + job['final'][:500] + "\\n"
        "Commands: " + str(sum(1 for e in job['ev'] if e['k'] == 'cmd')) + "\\n"
        "Errors: " + str(sum(1 for e in job['ev'] if e['k'] == 'err')) + "\\n"
        "Duration: " + str(int(time.time() - job['t0'])) + " seconds\\n\\n"
        "Please:\\n"
        "1. Identify strengths and weaknesses\\n"
        "2. Suggest improvements (max 3)\\n"
        "3. Identify repeating patterns\\n\\n"
        "Return only JSON: {\"strengths\": [...], \"weaknesses\": [...], \"suggestions\": [...]}"
    )
    
    try:
        analysis = ask(REVIEW, analysis_prompt, '', 400)
        
        # Save to memory
        q('INSERT OR REPLACE INTO memory(k,v,ts) VALUES(?,?,?)',
          ('last_analysis', analysis[:1000], now()))
        
        # Add to report
        note(job, 'self_improve', 'Self-improvement analysis: ' + analysis[:200])
        
    except Exception as e:
        note(job, 'err', 'Self-improve error: ' + str(e)[:100])

'''

# اضافه کردن قبل از finish
s = s[:end_idx] + self_improve_code + s[end_idx:]

# اضافه کردن فراخوانی self_improve در execute
exec_idx = s.find("def execute(job):")
if exec_idx != -1:
    learn_call_idx = s.find("learn(job)", exec_idx)
    if learn_call_idx != -1:
        # اضافه کردن self_improve بعد از learn
        insert_pos = learn_call_idx + len("learn(job)")
        s = s[:insert_pos] + "\n        self_improve(job)" + s[insert_pos:]
        print("✅ self_improve added to execute")

p.write_text(s, encoding='utf-8')
print("✅ Self-improvement system added")
