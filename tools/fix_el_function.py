#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن PAGE
idx = s.find("PAGE = ")
if idx == -1:
    print("❌ PAGE پیدا نشد")
    exit(1)

# اصلاح تابع el() برای پشتیبانی از عناصر HTML
old_el = 'function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e}'
new_el = 'function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined){if(typeof x==="string"||typeof x==="number")e.textContent=x;else if(x instanceof Node)e.appendChild(x)}return e}'

if old_el in s:
    s = s.replace(old_el, new_el, 1)
    print("✅ تابع el() اصلاح شد - حالا عناصر HTML را هم پشتیبانی می‌کند")
else:
    print("⚠️  الگوی el() پیدا نشد")

# ارتقای VERSION
s = s.replace("VERSION = '12.9'", "VERSION = '12.10'")
print("✅ نسخه به 12.10 ارتقا یافت")

p.write_text(s, encoding='utf-8')
