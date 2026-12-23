#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# Check if smart_approve logic exists
if "smart_approve" not in s:
    print("⚠️ smart_approve not found - adding FULL AUTO logic...")
    
    # Find dispatch function
    dispatch_idx = s.find("def dispatch(job, name, a):")
    if dispatch_idx == -1:
        print("❌ dispatch not found")
        exit(1)
    
    # Find execute_shell_command
    exec_idx = s.find("if name == 'execute_shell_command':", dispatch_idx)
    if exec_idx == -1:
        print("❌ execute_shell_command not found")
        exit(1)
    
    # Find the return statement after risk check
    # Look for pattern: if k == 'blocked': ... return {'error': 'blocked'}
    blocked_idx = s.find("return {'error': 'blocked'}", exec_idx)
    if blocked_idx == -1:
        print("❌ blocked check not found")
        exit(1)
    
    # Find the next line after blocked return
    next_line_idx = s.find("\n", blocked_idx) + 1
    
    # Insert FULL AUTO logic
    full_auto_code = """        
        # FULL AUTO MODE: Execute everything when smart_approve is on
        if gs('smart_approve') == 'on':
            return run_shell(cmd)
"""
    
    s = s[:next_line_idx] + full_auto_code + s[next_line_idx:]
    p.write_text(s, encoding='utf-8')
    print("✅ FULL AUTO mode added")
else:
    print("✅ smart_approve already exists")
    
    # Check if it's properly implemented
    if "if gs('smart_approve') == 'on':" in s:
        print("✅ FULL AUTO logic found")
    else:
        print("⚠️ smart_approve exists but logic may need adjustment")

