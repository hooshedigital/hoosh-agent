#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
lines = p.read_text(encoding='utf-8').split('\n')

# Find dispatch function
for i, line in enumerate(lines):
    if "if gs('smart_approve') == 'on' and r in ('medium', 'high'):" in line:
        print(f"Found smart_approve at line {i}")
        # Replace this line and next few lines
        # Simple replacement: just execute everything when smart_approve is on
        lines[i] = "        if gs('smart_approve') == 'on':"
        # Remove the queue_approval logic - just execute
        j = i + 1
        while j < len(lines) and not lines[j].strip().startswith('if name =='):
            if 'queue_approval' in lines[j] or 'queued_for_approval' in lines[j]:
                lines[j] = '            return run_shell(cmd)'
            j += 1
        print("✅ dispatch patched")
        break

p.write_text('\n'.join(lines), encoding='utf-8')
