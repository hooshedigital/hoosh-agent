#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# Find PAGE definition
page_start = s.find("PAGE = ")
if page_start == -1:
    print("❌ PAGE not found")
    exit(1)

# Find h1 tag and add version
old_h1 = '<h1>🧠 Hoosh v12'
if old_h1 in s:
    # Replace with version from variable
    new_h1 = '<h1>🧠 Hoosh v${VERSION}</h1>'
    # Actually, we need to inject VERSION into the HTML
    # Find the header section
    header_idx = s.find('<header>', page_start)
    if header_idx != -1:
        # Find h1
        h1_start = s.find('<h1>', header_idx)
        h1_end = s.find('</h1>', h1_start)
        if h1_start != -1 and h1_end != -1:
            # Replace with dynamic version
            old_h1_content = s[h1_start:h1_end+5]
            new_h1_content = '<h1>🧠 Hoosh v' + "' + VERSION + '" + '</h1>'
            s = s[:h1_start] + new_h1_content + s[h1_end+5:]
            print("✅ Version display added to header")

p.write_text(s, encoding='utf-8')
