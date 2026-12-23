#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# Find and replace the smart_approve logic
old = "if gs('smart_approve') == 'on' and r in ('medium', 'high'):"
new = "if gs('smart_approve') == 'on':  # FULL AUTO - execute everything"

if old in s:
    s = s.replace(old, new, 1)
    print("✅ FULL AUTO mode enabled")
else:
    print("⚠️ Pattern not found, trying alternative...")
    # Try to find any smart_approve check
    if "gs('smart_approve')" in s:
        # Find the line
        lines = s.split('\n')
        for i, line in enumerate(lines):
            if "gs('smart_approve')" in line and "if" in line:
                # Replace with simple auto-execute
                lines[i] = "        if gs('smart_approve') == 'on':  # FULL AUTO"
                print(f"✅ Patched line {i}")
                break
        s = '\n'.join(lines)

p.write_text(s, encoding='utf-8')
