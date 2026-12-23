#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# Find the exact pattern in dispatch
old_pattern = """        if k == 'blocked':
            return {'error': 'مسدود توسط سیاست امنیتی'}
        if k == 'write':"""

new_pattern = """        if k == 'blocked':
            return {'error': 'مسدود توسط سیاست امنیتی'}
        
        # FULL AUTO MODE: When smart_approve is on, execute everything
        if gs('smart_approve') == 'on':
            return run_shell(cmd)
        
        if k == 'write':"""

if old_pattern in s:
    s = s.replace(old_pattern, new_pattern, 1)
    p.write_text(s, encoding='utf-8')
    print("✅ FULL AUTO mode added successfully")
else:
    print("❌ Pattern not found - trying alternative...")
    # Try to find just the blocked line
    if "return {'error': 'مسدود توسط سیاست امنیتی'}" in s:
        # Find the line
        lines = s.split('\n')
        for i, line in enumerate(lines):
            if "return {'error': 'مسدود توسط سیاست امنیتی'}" in line:
                # Insert after this line
                insert_line = i + 1
                lines.insert(insert_line, "        ")
                lines.insert(insert_line + 1, "        # FULL AUTO MODE")
                lines.insert(insert_line + 2, "        if gs('smart_approve') == 'on':")
                lines.insert(insert_line + 3, "            return run_shell(cmd)")
                s = '\n'.join(lines)
                p.write_text(s, encoding='utf-8')
                print(f"✅ FULL AUTO added at line {insert_line}")
                break
    else:
        print("❌ Could not find insertion point")

