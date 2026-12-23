#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# Find PAGE
page_start = s.find("PAGE = ")
if page_start == -1:
    print("❌ PAGE not found")
    exit(1)

# Find end of PAGE
page_end = s.find("'''", page_start + 10)
if page_end == -1:
    print("❌ PAGE end not found")
    exit(1)

# Modern, clean CSS
new_css = '''<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Vazirmatn',system-ui,sans-serif;font-size:16px;background:#0a0e1a;color:#e5e7eb;height:100vh;display:flex;flex-direction:column}
header{padding:12px 20px;background:#111a2e;border-bottom:1px solid #2563eb;display:flex;align-items:center;gap:12px}
h1{font-size:20px;color:#60a5fa;font-weight:700}
button,select,input,textarea{font-family:inherit;font-size:15px;border:0;border-radius:8px;padding:8px 14px;background:#1c2944;color:#e5e7eb;cursor:pointer}
button:hover{background:#2563eb}
.b{background:#2563eb;color:#fff}
.g{background:#059669;color:#fff}
.r{background:#dc2626;color:#fff}
nav{display:flex;gap:6px;padding:8px 20px;background:#0f1424;border-bottom:1px solid #1c2340;flex-wrap:wrap}
nav button{padding:8px 16px;border-radius:6px;font-size:14px}
nav button.on{background:#7c3aed;color:#fff}
main{flex:1;display:flex;min-height:0}
#left{flex:1;display:flex;flex-direction:column}
#view{flex:1;overflow-y:auto;padding:16px}
.card{background:#131d33;border:1px solid #22304f;border-radius:12px;padding:16px;margin-bottom:12px}
.card h3{font-size:18px;color:#60a5fa;margin-bottom:10px}
.row{display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #1c2340;flex-wrap:wrap}
.bub{max-width:85%;padding:12px 16px;border-radius:12px;margin:8px 0;font-size:15px;line-height:1.7}
.bub.u{background:#2563eb;color:#fff;margin-left:auto}
.bub.a{background:#1c2944;margin-right:auto}
#bar{display:flex;gap:8px;padding:12px 20px;border-top:1px solid #22304f;background:#0f1424}
#inp{flex:1;min-height:48px;resize:vertical}
#right{width:400px;border-left:1px solid #22304f;background:#0a0f1d;display:flex;flex-direction:column}
#con{flex:1;overflow-y:auto;padding:12px}
.ev{padding:8px;border-radius:8px;margin-bottom:6px;background:#131d33;font-size:14px}
.ev.cmd{border-left:3px solid #fbbf24}
.ev.out{border-left:3px solid #34d399}
.ev.err{border-left:3px solid #f87171}
pre{background:#070b16;padding:10px;border-radius:6px;font-size:13px;overflow-x:auto;direction:ltr;text-align:left}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px;margin:10px 0}
.gc{background:#0c1426;border:1px solid #22304f;border-radius:8px;padding:10px;text-align:center}
.gl{font-size:13px;color:#94a3b8}
.gv{font-size:16px;font-weight:600;color:#60a5fa}
@media(max-width:900px){#right{display:none}}
</style>'''

# Replace CSS
css_start = s.find('<style>', page_start)
css_end = s.find('</style>', css_start)
if css_start != -1 and css_end != -1:
    s = s[:css_start] + new_css + s[css_end:]
    print("✅ Modern CSS applied")

p.write_text(s, encoding='utf-8')
