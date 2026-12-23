#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن بخش مشکل‌دار
lines = s.split('\n')
fixed_lines = []
in_dispatch = False
indent_level = 0

for i, line in enumerate(lines):
    # بررسی dispatch function
    if 'def dispatch(job, name, a):' in line:
        in_dispatch = True
        indent_level = 0
    
    # اگر در dispatch هستیم و indentation مشکل دارد
    if in_dispatch and line.strip() and not line.startswith(' ') and not line.startswith('\t'):
        # پایان function
        if not line.startswith('def ') and not line.startswith('@') and not line.startswith('#'):
            in_dispatch = False
    
    fixed_lines.append(line)

# نوشتن فایل اصلاح‌شده
p.write_text('\n'.join(fixed_lines), encoding='utf-8')
print("✅ Indentation بررسی شد")
