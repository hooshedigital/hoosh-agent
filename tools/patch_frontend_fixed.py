#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن بخش PAGE
page_start = s.find("PAGE = r'''")
if page_start == -1:
    print("❌ بخش PAGE پیدا نشد")
    exit(1)

page_end = s.find("'''", page_start + 10)
if page_end == -1:
    print("❌ پایان PAGE پیدا نشد")
    exit(1)

# HTML جدید با استفاده از """ به جای '''
new_html = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hoosh v12.7 - ایجنت هوشمند سرور</title>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Vazirmatn',Tahoma,sans-serif;font-size:17px;background:linear-gradient(135deg,#0a0e1a 0%,#1a1f3a 100%);color:#e5e7eb;height:100vh;display:flex;flex-direction:column;overflow:hidden}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:14px 20px;background:linear-gradient(90deg,#111a2e 0%,#1a2540 100%);border-bottom:2px solid #2563eb;box-shadow:0 2px 10px rgba(37,99,235,0.2)}
h1{font-size:22px;font-weight:700;background:linear-gradient(90deg,#60a5fa,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
button,select,input,textarea{font-family:inherit;font-size:16px;border:0;border-radius:12px;padding:10px 16px;background:#1c2944;color:#e5e7eb;transition:all 0.2s}
button{cursor:pointer;font-weight:500}
button:hover{filter:brightness(1.2);transform:translateY(-1px)}
.b{background:linear-gradient(135deg,#2563eb,#1e40af);color:#fff;font-weight:600}
.g{background:linear-gradient(135deg,#059669,#047857);color:#fff}
.r{background:linear-gradient(135deg,#dc2626,#b91c1c);color:#fff}
.v{background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff}
.s{font-size:15px;padding:8px 14px}
#mt{font-size:14px;color:#94a3b8;padding:8px 14px;background:rgba(12,20,38,0.8);border-radius:10px;border:1px solid #1e3a5f}
main{flex:1;display:flex;overflow:hidden}
#sidebar{width:280px;background:rgba(15,23,42,0.95);border-left:1px solid #1e3a5f;padding:16px;overflow-y:auto;display:flex;flex-direction:column;gap:12px}
#content{flex:1;padding:20px;overflow-y:auto;display:flex;flex-direction:column;gap:16px}
.card{background:rgba(30,41,59,0.6);border:1px solid #334155;border-radius:16px;padding:20px;backdrop-filter:blur(10px)}
.card h2{font-size:18px;font-weight:600;margin-bottom:12px;color:#60a5fa}
.stat{display:flex;justify-content:space-between;align-items:center;padding:12px;background:rgba(15,23,42,0.6);border-radius:10px;margin-bottom:8px}
.stat-label{color:#94a3b8;font-size:14px}
.stat-value{font-size:20px;font-weight:700;color:#e5e7eb}
.log{font-family:'Courier New',monospace;font-size:13px;background:#0f172a;border-radius:10px;padding:12px;max-height:300px;overflow-y:auto;color:#94a3b8;line-height:1.6}
.badge{display:inline-block;padding:4px 10px;border-radius:8px;font-size:12px;font-weight:600}
.badge-ok{background:#059669;color:#fff}
.badge-warn{background:#d97706;color:#fff}
.badge-err{background:#dc2626;color:#fff}
.task-item{padding:12px;background:rgba(15,23,42,0.6);border-radius:10px;margin-bottom:8px;border-right:3px solid #2563eb}
.task-title{font-weight:600;margin-bottom:4px}
.task-meta{font-size:13px;color:#94a3b8}
input,textarea{width:100%;margin-bottom:8px}
textarea{min-height:80px;resize:vertical}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}
</style>
</head>
<body>
<header>
<h1>🧠 Hoosh v12.7</h1>
<div id="mt">در حال بارگذاری...</div>
<button class="b s" onclick="location.reload()">🔄 بروزرسانی</button>
</header>
<main>
<div id="sidebar">
<div class="card">
<h2>⚡ عملیات سریع</h2>
<button class="b" onclick="runCmd()" style="width:100%;margin-bottom:8px">▶ اجرای دستور</button>
<button class="g" onclick="showTasks()" style="width:100%;margin-bottom:8px">📋 تسک‌ها</button>
<button class="v" onclick="showReports()" style="width:100%;margin-bottom:8px">📊 گزارش‌ها</button>
<button class="r" onclick="emergencyStop()" style="width:100%">🛑 توقف اضطراری</button>
</div>
<div class="card">
<h2>📈 آمار لحظه‌ای</h2>
<div id="stats">در حال بارگذاری...</div>
</div>
</div>
<div id="content">
<div class="card">
<h2>🎯 وضعیت سیستم</h2>
<div id="status">در حال بارگذاری...</div>
</div>
<div class="card">
<h2>📝 لاگ‌های اخیر</h2>
<div id="logs" class="log">در حال بارگذاری...</div>
</div>
</div>
</main>
<script>
const API='https://'+location.hostname+':8448/api';
let auth=localStorage.getItem('hoosh_auth')||prompt('رمز عبور:');
if(auth)localStorage.setItem('hoosh_auth',auth);
async function api(path,opt={}){
try{
const r=await fetch(API+path,{...opt,headers:{'X-Auth':auth,'Content-Type':'application/json',...(opt.headers||{})}});
if(!r.ok)throw new Error('HTTP '+r.status);
return await r.json();
}catch(e){
console.error(e);
return{ok:false,error:e.message};
}
}
async function loadStatus(){
const d=await api('/health');
const s=await api('/settings');
document.getElementById('mt').innerHTML=`<span class="badge ${d.ok?'badge-ok':'badge-err'}">${d.ok?'✅ فعال':'❌ خطا'}</span> نسخه ${d.version||'?'}`;
document.getElementById('status').innerHTML=`
<div class="stat"><span class="stat-label">وضعیت API</span><span class="stat-value">${d.ok?'✅ سالم':'❌ مشکل'}</span></div>
<div class="stat"><span class="stat-label">Claude</span><span class="stat-value">${d.claude?'✅ متصل':'❌ قطع'}</span></div>
<div class="stat"><span class="stat-label">نسخه</span><span class="stat-value">${d.version||'?'}</span></div>
<div class="stat"><span class="stat-label">خلبان خودکار</span><span class="stat-value">${s.smart_approve==='on'?'✅ روشن':'⚠️ خاموش'}</span></div>
`;
}
async function loadStats(){
const m=await api('/metrics');
document.getElementById('stats').innerHTML=`
<div class="stat"><span class="stat-label">تسک‌ها</span><span class="stat-value">${m.tasks||0}</span></div>
<div class="stat"><span class="stat-label">گزارش‌ها</span><span class="stat-value">${m.reports||0}</span></div>
<div class="stat"><span class="stat-label">API calls</span><span class="stat-value">${m.api_calls||0}</span></div>
`;
}
async function loadLogs(){
const d=await api('/logs?limit=20');
const logs=d.logs||[];
document.getElementById('logs').innerHTML=logs.map(l=>`<div>[${l.time}] ${l.level}: ${l.msg}</div>`).join('')||'لاگی موجود نیست';
}
function runCmd(){
const cmd=prompt('دستور را وارد کنید:');
if(!cmd)return;
const goal=prompt('هدف (اختیاری):')||'';
api('/execute',{method:'POST',body:JSON.stringify({cmd,goal})}).then(r=>{
alert(r.ok?'✅ دستور اجرا شد':'❌ خطا: '+(r.error||'نامشخص'));
loadLogs();
});
}
function showTasks(){
api('/tasks').then(d=>{
const tasks=d.tasks||[];
document.getElementById('content').innerHTML=`
<div class="card">
<h2>📋 تسک‌ها (${tasks.length})</h2>
${tasks.map(t=>`<div class="task-item"><div class="task-title">${t.title||t.id}</div><div class="task-meta">${t.status||'?'} - ${t.created||''}</div></div>`).join('')||'تسکی موجود نیست'}
</div>
`;
});
}
function showReports(){
api('/reports').then(d=>{
const reps=d.reports||[];
document.getElementById('content').innerHTML=`
<div class="card">
<h2>📊 گزارش‌ها (${reps.length})</h2>
${reps.map(r=>`<div class="task-item"><div class="task-title">${r.title||r.id}</div><div class="task-meta">${r.type||'?'} - ${r.created||''}</div></div>`).join('')||'گزارشی موجود نیست'}
</div>
`;
});
}
function emergencyStop(){
if(!confirm('⚠️ آیا مطمئن هستید؟ تمام عملیات متوقف می‌شود.'))return;
api('/emergency-stop',{method:'POST'}).then(r=>{
alert(r.ok?'✅ توقف شد':'❌ خطا');
loadStatus();
});
}
loadStatus();
loadStats();
loadLogs();
setInterval(()=>{loadStatus();loadStats();loadLogs();},30000);
</script>
</body>
</html>"""

# جایگزینی PAGE
old_page = s[page_start:page_end+3]
new_page = "PAGE = r'''" + new_html + "'''"
s = s.replace(old_page, new_page, 1)

p.write_text(s, encoding='utf-8')
print("✅ Frontend بروزرسانی شد")
