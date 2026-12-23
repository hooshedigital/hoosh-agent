#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
html_file = pathlib.Path.home() / 'hoosh12' / 'page.html'

# خواندن HTML
html = html_file.read_text(encoding='utf-8')
print(f"✅ HTML خوانده شد: {len(html)} بایت")

# خواندن app.py
s = p.read_text(encoding='utf-8')

# پیدا کردن PAGE
idx = s.find("PAGE = ")
if idx == -1:
    print("❌ PAGE پیدا نشد")
    exit(1)

# پیدا کردن پایان PAGE
end_idx = s.find("\n\nif __name__", idx)
if end_idx == -1:
    end_idx = s.find("\n\n@app", idx)
    if end_idx == -1:
        end_idx = len(s)

# جایگزینی
new_page = f"PAGE = r'''{html}'''"
s = s[:idx] + new_page + s[end_idx:]

p.write_text(s, encoding='utf-8')
print(f"✅ PAGE جایگزین شد")
print(f"   اندازه جدید app.py: {len(s)} بایت")
