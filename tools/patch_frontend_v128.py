#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن PAGE
idx = s.find("PAGE = ")
if idx == -1:
    print("❌ PAGE پیدا نشد")
    exit(1)

# HTML جدید با داشبورد و امکانات پیشرفته
html = r'''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hoosh v12.8</title>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Vazirmatn',Tahoma,sans-serif;font-size:17px;background:linear-gradient(135deg,#0a0e1a 0%,#1a1f3a 100%);color:#e5e7eb;height:100vh;display:flex;flex-direction:column;overflow:hidden}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:14px 20px;background:linear-gradient(90deg,#111a2e 0%,#1a2540 100%);border-bottom:2px solid #2563eb}
h1{font-size:22px;font-weight:700;background:linear-gradient(90deg,#60a5fa,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
button,select,input,textarea{font-family:inherit;font-size:16px;border:0;border-radius:12px;padding:10px 16px;background:#1c2944;color:#e5e7eb;transition:all 0.2s}
button{cursor:pointer;font-weight:500}
button:hover{filter:brightness(1.2)}
.b{background:linear-gradient(135deg,#2563eb,#1e40af);color:#fff;font-weight:600}
.g{background:linear-gradient(135deg,#059669,#047857);color:#fff}
.r{background:linear-gradient(135deg,#dc2626,#b91c1c);color:#fff}
.v{background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff}
.s{font-size:15px;padding:8px 14px}
#mt{font-size:14px;color:#94a3b8;padding:8px 14px;background:rgba(12,20,38,0.8);border-radius:10px}
#pill{margin-inline-start:auto;padding:8px 18px;border-radius:999px;background:#1c2944;font-size:16px;font-weight:600;border:2px solid #2563eb}
#pill.run{background:linear-gradient(135deg,#92400e,#b45309);border-color:#f59e0b;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.7}}
nav{display:flex;gap:8px;padding:10px 20px;flex-wrap:wrap;background:rgba(17,26,46,0.95)}
nav button{padding:10px 18px;border-radius:10px;font-weight:500}
nav button.on{background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff}
main{flex:1;display:flex;min-height:0}
#left{flex:1;display:flex;flex-direction:column;min-width:0}
#view{flex:1;overflow-y:auto;padding:20px}
.bub{max-width:90%;padding:14px 18px;border-radius:16px;white-space:pre-wrap;line-height:1.9;margin:10px 0;font-size:17px}
.bub.u{background:linear-gradient(135deg,#1d4ed8,#2563eb);color:#fff;margin-left:auto}
.bub.a{background:linear-gradient(135deg,#1c2944,#2a3757);margin-right:auto}
.bub.c{background:linear-gradient(135deg,#3b1d5c,#4c1d95);border:2px solid #a78bfa;margin-right:auto}
.card{background:linear-gradient(135deg,#131d33,#1a2540);border:1px solid #22304f;border-radius:16px;padding:18px;margin-bottom:14px}
.card h3{font-size:20px;font-weight:700;color:#60a5fa;margin-bottom:12px;border-bottom:2px solid #2563eb;padding-bottom:8px}
.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:12px 0;border-bottom:1px dashed #22304f}
.row:last-child{border-bottom:0}
.meta{color:#94a3b8;font-size:15px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:12px 0}
.gc{background:linear-gradient(135deg,#0c1426,#131d33);border:1px solid #22304f;border-radius:12px;padding:12px;text-align:center}
.gl{font-size:14px;color:#94a3b8;margin-bottom:4px}
.gv{font-size:18px;font-weight:600;color:#60a5fa}
.box{border:1px solid #22304f;border-radius:14px;padding:14px;margin:10px 0;background:rgba(14,23,48,0.6)}
.box.ok{border-color:#059669;background:rgba(5,150,105,0.1)}
.box.next{border-color:#7c3aed;background:rgba(124,58,237,0.1)}
.bt{font-size:17px;color:#60a5fa;margin-bottom:6px;font-weight:600}
pre{white-space:pre-wrap;line-height:1.9;font-size:15px;background:#070b16;padding:12px;border-radius:12px;width:100%;font-family:monospace;direction:ltr;text-align:left}
details{margin-top:10px}
summary{cursor:pointer;color:#60a5fa;padding:8px 0;font-weight:600}
#bar{display:flex;flex-wrap:wrap;gap:10px;padding:14px 20px;border-top:2px solid #22304f;background:linear-gradient(90deg,#111a2e,#1a2540);align-items:flex-end}
#inp{flex:1;min-width:250px;min-height:52px;max-height:180px;resize:vertical;font-size:17px}
#right{width:480px;display:flex;flex-direction:column;border-inline-start:2px solid #22304f;background:#0a0f1d}
#right h2{font-size:19px;padding:14px;color:#60a5fa;border-bottom:2px solid #22304f;font-weight:700}
#con{flex:1;overflow-y:auto;padding:14px}
.ev{padding:10px 12px;border-radius:12px;margin-bottom:8px;background:rgba(18,27,48,0.8);border-inline-start:5px solid #334155;line-height:1.8;font-size:16px}
.ev .eh{font-size:15px;color:#94a3b8;margin-bottom:4px;font-weight:600}
.ev pre{font-size:14px;padding:8px;background:#060a14}
.ev.cmd{border-color:#fbbf24}
.ev.out{border-color:#34d399}
.ev.err{border-color:#f87171}
.ev.vote{border-color:#f0abfc}
.ev.approval{border-color:#fb923c}
.ev.check{border-color:#f0abfc}
.ev.plan{border-color:#c4b5fd}
.ev.think{border-color:#64748b}
.ev.info{border-color:#60a5fa}
.ev.model{border-color:#7dd3fc}
.help p{line-height:2.2;margin-bottom:8px;font-size:17px}
.chip{display:inline-block;padding:4px 12px;border-radius:10px;color:#fff;font-size:15px;font-weight:600;margin-inline-end:8px}
.stat-card{background:linear-gradient(135deg,#1e3a5f,#2563eb);border-radius:16px;padding:20px;text-align:center;margin-bottom:12px}
.stat-num{font-size:32px;font-weight:700;color:#fff}
.stat-label{font-size:14px;color:#94a3b8;margin-top:4px}
.progress-bar{height:8px;background:#1c2944;border-radius:4px;overflow:hidden;margin-top:8px}
.progress-fill{height:100%;background:linear-gradient(90deg,#059669,#34d399);transition:width 0.3s}
</style>
</head>
<body>
<header>
<h1>🧠 Hoosh v12.8</h1>
<span id="mt">در حال بارگذاری…</span>
<button id="spk" onclick="toggleSpk()">🔊 صدا</button>
<span id="pill">آماده</span>
</header>
<nav id="nav">
<button class="on" data-tab="dashboard">📊 داشبورد</button>
<button data-tab="agent">🤖 ایجنت</button>
<button data-tab="claude">🟣 Claude</button>
<button data-tab="plan">📋 پروژه و تسک</button>
<button data-tab="schedule">⏰ زمان‌بندی</button>
<button data-tab="appr">✋ تأییدها</button>
<button data-tab="mem">🧠 حافظه</button>
<button data-tab="reps">📄 گزارش‌ها</button>
<button data-tab="analytics">📈 تحلیل</button>
<button data-tab="set">⚙️ تنظیمات</button>
<button data-tab="help">📘 آموزش</button>
</nav>
<main>
<section id="left">
<div id="view"></div>
<div id="bar" style="display:none">
<select id="mode">
<option value="fast">⚡ سریع</option>
<option value="agent" selected>🤖 ایجنت</option>
<option value="council">🏛 شورا</option>
<option value="deep">🧠 عمیق</option>
</select>
<textarea id="inp" placeholder="هدف یا سؤال…"></textarea>
<button class="b" onclick="send()">ارسال</button>
</div>
</section>
<aside id="right">
<h2>🖥 کنسول زنده</h2>
<div id="con"></div>
</aside>
</main>
<script>
var $=function(i){return document.getElementById(i)};
var cur='dashboard',jid=null,since=0,timer=null,busy=false,spk=true;
var K=localStorage.getItem("hk")||"";
var ST={done:"کامل شد",partial:"ناتمام",waiting:"منتظر تأیید",error:"خطا"};
var STC={done:"#059669",partial:"#b45309",waiting:"#f59e0b",error:"#b91c1c"};
var TST={todo:"در انتظار",doing:"در حال انجام",done:"انجام شد",waiting:"منتظر تأیید",blocked:"مسدود"};
var TSC={todo:"#334155",doing:"#2563eb",done:"#059669",waiting:"#f59e0b",blocked:"#b91c1c"};
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e}
function btn(c,label,fn){var b=el("button",c,label);b.onclick=fn;return b}
function chip(text,color){var s=el("span","chip",text);s.style.background=color||"#334155";return s}
function pill(t,run){var p=$("pill");p.textContent=t;p.className=run?"run":""}
function api(p,o){o=o||{};o.headers=Object.assign({"Content-Type":"application/json","X-Auth":K},o.headers||{});
 return fetch(p,o).then(function(r){if(r.status===401){var n=prompt("رمز:");if(n){K=n;localStorage.setItem("hk",n);location.reload()}throw new Error("auth")}return r.json()})}
function metricsTick(){api("/api/metrics").then(function(m){
 $("mt").textContent="⚡ "+m.load+" | 💾 "+m.mem_pct+"% | 💿 "+m.disk+"%";
}).catch(function(){})}
document.querySelectorAll('nav button').forEach(function(b){
 b.onclick=function(){
  document.querySelectorAll('nav button').forEach(function(x){x.classList.remove('on')});
  b.classList.add('on');
  cur=b.dataset.tab;
  render();
 }
});
function render(){
 var v=$("view");v.innerHTML="";
 var showBar=(cur==="agent"||cur==="claude");
 var showRight=(cur==="agent");
 $("bar").style.display=showBar?"flex":"none";
 $("right").style.display=showRight?"":"none";
 if(cur==="dashboard")renderDashboard(v);
 else if(cur==="agent")renderAgent(v);
 else if(cur==="claude")renderClaude(v);
 else if(cur==="plan")renderPlan(v);
 else if(cur==="schedule")renderSchedule(v);
 else if(cur==="appr")renderAppr(v);
 else if(cur==="mem")renderMem(v);
 else if(cur==="reps")renderReps(v);
 else if(cur==="analytics")renderAnalytics(v);
 else if(cur==="set")renderSet(v);
 else if(cur==="help")renderHelp(v);
}
function renderDashboard(v){
 api("/api/dashboard").then(function(d){
  var grid=el("div","grid");
  [["📋 تسک‌ها",d.tasks.todo||0,"#2563eb"],["✅ انجام شده",d.tasks.done||0,"#059669"],["⏳ در انتظار",d.tasks.waiting||0,"#f59e0b"],["🚫 مسدود",d.tasks.blocked||0,"#b91c1c"]].forEach(function(x){
   var c=el("div","stat-card");c.style.background="linear-gradient(135deg,"+x[2]+",#1e3a5f)";
   c.appendChild(el("div","stat-num",x[1]));
   c.appendChild(el("div","stat-label",x[0]));
   grid.appendChild(c);
  });
  v.appendChild(grid);
  
  var c2=el("div","card");c2.appendChild(el("h3","","📊 آمار 24 ساعت اخیر"));
  var g2=el("div","grid");
  [["🔄 اجراها",d.recent.runs],["📝 تسک‌های جدید",d.recent.tasks],["🗂 پروژه‌ها",d.projects]].forEach(function(x){
   var c=el("div","gc");c.appendChild(el("div","gl",x[0]));c.appendChild(el("div","gv",x[1]));g2.appendChild(c);
  });
  c2.appendChild(g2);v.appendChild(c2);
  
  var c3=el("div","card");c3.appendChild(el("h3","","🎯 اولویت‌بندی تسک‌ها"));
  var g3=el("div","grid");
  Object.keys(d.priority).sort().forEach(function(p){
   var c=el("div","gc");c.appendChild(el("div","gl","اولویت "+p));c.appendChild(el("div","gv",d.priority[p]));g3.appendChild(c);
  });
  c3.appendChild(g3);v.appendChild(c3);
  
  var c4=el("div","card");c4.appendChild(el("h3","","⚡ عملیات سریع"));
  var qk=el("div","row");
  qk.appendChild(btn("b","🎯 اولویت‌بندی خودکار",function(){api("/api/tasks/prioritize",{method:"POST"}).then(function(){alert("اولویت‌بندی انجام شد");renderDashboard(v)})}));
  qk.appendChild(btn("v","⏰ زمان‌بندی",function(){cur="schedule";render()}));
  qk.appendChild(btn("g","📈 تحلیل",function(){cur="analytics";render()}));
  c4.appendChild(qk);v.appendChild(c4);
 });
}
function sec(title,text,cls){var b=el("div","box "+(cls||""));b.appendChild(el("div","bt",title));b.appendChild(el("pre","",text||"-"));return b}
function reportCard(d){
 var p={};try{p=JSON.parse(d.p1||"{}")}catch(e){p={status_fa:d.p1||"-",result:"",check:"",review:"",next:"",mode:d.mode||"",goal:d.goal||"",start:d.ts||"",end:"",cmds:0,rounds:0,calls:0,pending:0}}
 var col=STC[p.status]||"#334155";
 var box=el("div","card");box.style.borderInlineStart="6px solid "+col;
 var hd=el("div","row");hd.appendChild(chip(p.status_fa||"-",col));hd.appendChild(el("b","","📄 گزارش · Hoosh v12.8"));
 hd.appendChild(btn("s","⬇ دانلود",function(){window.open("/api/export/"+d.id+"?k="+encodeURIComponent(K))}));
 box.appendChild(hd);
 var g=el("div","grid");
 [["حالت",p.mode],["پروژه",p.project||"-"],["دستورها",p.cmds],["دورها",p.rounds],["تماس",p.calls],["مدت",p.dur+"s"]].forEach(function(f){var c=el("div","gc");c.appendChild(el("div","gl",f[0]));c.appendChild(el("div","gv",String(f[1]==null?"-":f[1])));g.appendChild(c)});
 box.appendChild(g);
 box.appendChild(sec("🎯 هدف",p.goal,""));
 box.appendChild(sec("▶ نتیجه",p.result,"ok"));
 box.appendChild(sec("🔎 تستر",p.check,""));
 box.appendChild(sec("🛡 بازبین",p.review,""));
 return box;
}
function showRun(id){api("/api/run/"+id).then(function(d){var v=$("view");v.innerHTML="";v.appendChild(btn("","← بازگشت",function(){cur="reps";render()}));v.appendChild(reportCard(d))})}
function renderAgent(v){
 v.appendChild(el("div","card",el("div","meta","کنسول زنده سمت راست")));
 var qk=el("div","row");
 [["📊 وضعیت","وضعیت سرور"],["🔧 خرابی‌ها","سرویس‌های خراب"],["💾 دیسک","فضای دیسک"]].forEach(function(x){
  qk.appendChild(btn("s",x[0],function(){$("inp").value=x[1];send()}));
 });
 qk.appendChild(btn("v s","▶️ ادامه",function(){if(jid){alert("در حال اجراست");return}api("/api/continue",{method:"POST"}).then(function(d){if(d.id){render();startJob(d.id)}else alert(d.error||"خطا")})}));
 v.appendChild(qk);
 api("/api/chat/agent").then(function(d){
  (d.items||[]).forEach(function(m){
   if(String(m.who||"").indexOf("report:")===0){var id=m.who.slice(7);var rb=el("div","row");rb.appendChild(el("span","meta",m.text));rb.appendChild(btn("v s","📄 گزارش",function(){showRun(id)}));v.appendChild(rb);return}
   var b=el("div","bub "+(m.role==="user"?"u":"a"));
   b.textContent=m.text;
   v.appendChild(b);
  });
 });
}
function renderClaude(v){
 v.appendChild(el("div","card",el("div","meta","🟣 Claude: مشاور جدا")));
 api("/api/chat/claude").then(function(d){
  (d.items||[]).forEach(function(m){
   var b=el("div","bub "+(m.role==="user"?"u":"c"));
   b.textContent=m.text;
   v.appendChild(b);
  });
 });
}
function renderPlan(v){api("/api/projects").then(function(pd){api("/api/tasks").then(function(td){
 var v=$("view");v.innerHTML="";
 var c1=el("div","card");c1.appendChild(el("h3","","🗂 پروژه‌ها"));
 var f=el("div","row");var pn=el("input");pn.placeholder="نام پروژه";var pp=el("input");pp.placeholder="مسیر";pp.style.flex="1";
 f.appendChild(pn);f.appendChild(pp);f.appendChild(btn("b","افزودن",function(){if(!pn.value.trim())return;api("/api/projects",{method:"POST",body:JSON.stringify({name:pn.value,path:pp.value})}).then(renderPlan)}));
 c1.appendChild(f);
 (pd.items||[]).forEach(function(p){var r=el("div","row");r.appendChild(el("b","",p.name));r.appendChild(el("span","meta",p.path||""));r.appendChild(btn("r s","حذف",function(){api("/api/projects/"+encodeURIComponent(p.name),{method:"DELETE"}).then(renderPlan)}));c1.appendChild(r)});
 v.appendChild(c1);
 var c2=el("div","card");c2.appendChild(el("h3","","✅ تسک‌ها"));
 var f2=el("div","row");var ti=el("input");ti.placeholder="عنوان تسک";ti.style.flex="1";
 var sp=el("select");sp.appendChild(new Option("بدون پروژه",""));(pd.items||[]).forEach(function(p){sp.appendChild(new Option(p.name,p.name))});
 var pr=el("select");[[1,"فوری"],[3,"بالا"],[5,"معمولی"],[7,"پایین"],[9,"کم"]].forEach(function(x){var o=new Option(x[1],x[0]);if(x[0]===5)o.selected=true;pr.appendChild(o)});
 f2.appendChild(ti);f2.appendChild(sp);f2.appendChild(pr);
 f2.appendChild(btn("b","افزودن",function(){if(!ti.value.trim())return;api("/api/tasks",{method:"POST",body:JSON.stringify({title:ti.value,priority:pr.value,project:sp.value})}).then(renderPlan)}));
 c2.appendChild(f2);
 (td.tasks||[]).forEach(function(t){
  var r=el("div","row");
  var k=el("input");k.type="checkbox";k.checked=t.status==="done";
  k.onchange=function(){api("/api/tasks/"+t.id,{method:"POST",body:JSON.stringify({status:k.checked?"done":"todo"})}).then(renderPlan)};
  r.appendChild(k);r.appendChild(chip(TST[t.status]||t.status,TSC[t.status]));
  if(t.project)r.appendChild(chip(t.project,"#1e3a5f"));
  r.appendChild(el("span",t.status==="done"?"meta":"",t.title));
  r.appendChild(el("span","meta","#"+t.id+" · P"+t.priority+" · "+t.attempts+" تلاش"));
  if(t.notes)r.appendChild(el("div","meta",t.notes));
  r.appendChild(btn("b s","▶ اجرا",function(){cur="agent";render();var txt=(t.project?"[پروژه: "+t.project+"] ":"")+t.title;$("inp").value=txt;send()}));
  r.appendChild(btn("r s","حذف",function(){api("/api/tasks/"+t.id,{method:"DELETE"}).then(renderPlan)}));
  c2.appendChild(r);
 });
 v.appendChild(c2);
})})}
function renderSchedule(v){
 v.appendChild(el("div","card",el("h3","","⏰ زمان‌بندی خودکار")));
 api("/api/schedule").then(function(d){
  (d.schedule||[]).forEach(function(s,i){
   var r=el("div","row");
   r.appendChild(el("b","","#"+(i+1)));
   r.appendChild(el("span","",s.title));
   r.appendChild(chip("P"+s.priority,"#2563eb"));
   r.appendChild(el("span","meta",s.estimated_time));
   v.appendChild(r);
  });
 });
}
function renderAppr(v){api("/api/approvals").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","✋ تأییدها"));
 if(!(d.items||[]).length)c.appendChild(el("div","meta","خالی"));
 (d.items||[]).forEach(function(a){
  var r=el("div","card");
  r.appendChild(el("div","meta",a.ts+" - "+a.why));
  r.appendChild(el("pre","",a.payload));
  var bt=el("div","row");
  bt.appendChild(btn("g","✔ تأیید",function(){api("/api/approvals/"+a.id,{method:"POST",body:JSON.stringify({action:"approve"})}).then(renderAppr)}));
  bt.appendChild(btn("r","✖ رد",function(){api("/api/approvals/"+a.id,{method:"POST",body:JSON.stringify({action:"reject"})}).then(renderAppr)}));
  r.appendChild(bt);
  v.appendChild(r);
 });
})}
function renderMem(v){api("/api/memory").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","🧠 حافظه"));
 var f=el("div","row");var kk=el("input");kk.placeholder="کلید";var vv=el("input");vv.placeholder="مقدار";vv.style.flex="1";
 f.appendChild(kk);f.appendChild(vv);f.appendChild(btn("b","ذخیره",function(){if(!kk.value.trim()||!vv.value.trim())return;api("/api/memory",{method:"POST",body:JSON.stringify({key:kk.value,value:vv.value})}).then(renderMem)}));
 c.appendChild(f);
 (d.items||[]).forEach(function(m){var r=el("div","row");r.appendChild(el("b","",m.k));r.appendChild(el("span","",m.v));r.appendChild(btn("r s","×",function(){api("/api/memory/"+encodeURIComponent(m.k),{method:"DELETE"}).then(renderMem)}));c.appendChild(r)});
})}
function renderReps(v){api("/api/runs").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","📄 گزارش‌ها"));
 (d.runs||[]).forEach(function(r){var row=el("div","row");row.style.cursor="pointer";row.appendChild(chip(ST[r.status]||r.status,STC[r.status]));row.appendChild(el("span","",r.goal.slice(0,110)));row.appendChild(el("span","meta",r.ts+" · "+(r.mode||"")));row.onclick=function(){showRun(r.id)};c.appendChild(row)});
 if(!(d.runs||[]).length)c.appendChild(el("div","meta","هنوز گزارشی نیست"));
})}
function renderAnalytics(v){
 v.appendChild(el("div","card",el("h3","","📈 تحلیل عملکرد")));
 api("/api/analytics").then(function(d){
  var c1=el("div","card");c1.appendChild(el("h3","","📊 عملکرد 7 روز اخیر"));
  (d.daily||[]).forEach(function(day){
   var r=el("div","row");
   r.appendChild(el("span","meta",day.date));
   r.appendChild(el("span","",day.count+" اجرا"));
   var pct=Math.round((day.success_rate||0)*100);
   r.appendChild(el("span","meta",pct+"% موفق"));
   var pb=el("div","progress-bar");var pf=el("div","progress-fill");pf.style.width=pct+"%";pb.appendChild(pf);r.appendChild(pb);
   v.appendChild(r);
  });
  v.appendChild(c1);
  
  var c2=el("div","card");c2.appendChild(el("h3","","🔄 توزیع حالت‌ها"));
  var g=el("div","grid");
  Object.keys(d.modes||{}).forEach(function(m){
   var c=el("div","gc");c.appendChild(el("div","gl",m));c.appendChild(el("div","gv",d.modes[m]));g.appendChild(c);
  });
  c2.appendChild(g);v.appendChild(c2);
  
  var c3=el("div","card");c3.appendChild(el("h3","","⏱ میانگین زمان اجرا"));
  c3.appendChild(el("div","stat-num",Math.round(d.avg_duration||0)+" ثانیه"));
  v.appendChild(c3);
 });
}
function renderSet(v){api("/api/settings").then(function(s){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","⚙️ تنظیمات"));
 function tog(label,key,note){var r=el("div","row");r.appendChild(el("span","",label));var on=s[key]==="on";
  r.appendChild(btn(on?"g":"r",on?"روشن ✔":"خاموش",function(){var o={};o[key]=on?"off":"on";api("/api/settings",{method:"POST",body:JSON.stringify(o)}).then(renderSet)}));
  if(note)r.appendChild(el("div","meta",note));c.appendChild(r)}
 tog("🛩 خلبان 24/7","autopilot","تسک‌ها را خودکار انجام می‌دهد");
 tog("🛡 تأیید هوشمند","smart_approve","ریسک متوسط خودکار");
 tog("🧠 حافظه یادگیرنده","learn");
 tog("🚨 هشدار دیسک","disk_alert");
 tog("👁 پایش","watch");
 var r=el("div","row");r.appendChild(el("span","","⏱ فاصله خلبان (دقیقه):"));var iv=el("input");iv.type="number";iv.min="5";iv.value=s.interval;iv.style.width="100px";r.appendChild(iv);
 r.appendChild(btn("b","ذخیره",function(){api("/api/settings",{method:"POST",body:JSON.stringify({interval:iv.value})}).then(renderSet)}));c.appendChild(r);
 c.appendChild(el("div","meta","🟣 Claude: "+s.claude+" | نسخه: "+s.version));
})}
function renderHelp(v){
 var v=$("view");v.innerHTML="";
 function card(title,lines){var c=el("div","card help");c.appendChild(el("h3","",title));lines.forEach(function(x){c.appendChild(el("p","",x))});v.appendChild(c)}
 card("📘 شروع سریع",["1. در تب 📊 داشبورد آمار کلی را ببینید","2. در تب 🤖 ایجنت کار را بنویسید و ارسال کنید","3. کنسول زنده سمت راست مراحل را نشان می‌دهد","4. در پایان گزارش در تب 📄 گزارش‌ها ذخیره می‌شود"]);
 card("🎯 اولویت‌بندی",["در تب 📋 پروژه و تسک، تسک‌ها را با اولویت 1-9 بسازید","اولویت 1 فوری است","در داشبورد دکمه 🎯 اولویت‌بندی خودکار را بزنید"]);
 card("⏰ زمان‌بندی",["در تب ⏰ زمان‌بندی، ترتیب اجرای تسک‌ها را ببینید","سیستم بر اساس اولویت و وابستگی زمان‌بندی می‌کند"]);
 card("📈 تحلیل",["در تب 📈 تحلیل، عملکرد 7 روز اخیر را ببینید","توزیع حالت‌ها و میانگین زمان اجرا"]);
 card("🛡 تأیید",["🟢 کم: خودکار اجرا می‌شود","🟡 متوسط: با smart_approve خودکار","🔴 بالا: همیشه با تأیید شما"]);
}
function addEv(e){var d=el("div","ev "+e.k);var h=el("div","eh");h.appendChild(document.createTextNode((e.t?e.t+" · ":"")+(e.k||"")));d.appendChild(h);d.appendChild(el("pre","",e.x));$("con").appendChild(d);$("con").scrollTop=$("con").scrollHeight}
function startJob(id){jid=id;since=0;$("con").innerHTML="";pill("در حال کار…",true);clearInterval(timer);timer=setInterval(poll,700);poll()}
function stopJob(s){clearInterval(timer);timer=null;jid=null;pill(s,false)}
function poll(){
 if(!jid||busy)return;busy=true;var id=jid;
 api("/api/job/"+id+"?since="+since).then(function(d){
  busy=false;if(id!==jid)return;
  (d.ev||[]).forEach(addEv);since=d.next;
  if(d.status==="queued"||d.status==="running"){pill(d.phase+" · "+d.elapsed+"s",true);return}
  stopJob(d.status);render();
 }).catch(function(){busy=false})}
function send(){
 var t=$("inp").value.trim();if(!t)return;
 if(cur==="claude"){sendClaude(t);return}
 if(cur!=="agent"){cur="agent";render()}
 if(jid){alert("در حال اجراست");return}
 $("inp").value="";
 api("/api/run",{method:"POST",body:JSON.stringify({goal:t,mode:$("mode").value})}).then(function(d){
  if(d.error){alert(d.error);return}
  render();startJob(d.id);
 }).catch(function(){});
}
function sendClaude(t){$("inp").value="";var v=$("view");v.appendChild(el("div","bub u",t));v.appendChild(el("div","bub c","… Claude در حال پاسخ"));pill("Claude در حال پاسخ…",true);
 api("/api/claude",{method:"POST",body:JSON.stringify({msg:t,use_ctx:false})}).then(function(d){pill("آماده",false);if(d.error)alert(d.error);renderClaude($("view"))}).catch(function(){pill("آماده",false)})}
function toggleSpk(){spk=!spk;$("spk").textContent=spk?"🔊":"🔇"}
$("inp").addEventListener("keydown",function(e){if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}});
window.addEventListener("load",function(){render();metricsTick();setInterval(metricsTick,10000);
 api("/api/live").then(function(d){if(d&&d.jid)startJob(d.jid)}).catch(function(){});
});
</script>
</body>
</html>'''

end_idx = s.find("\n\nif __name__", idx)
if end_idx == -1:
    end_idx = s.find("\n\n@app", idx)
    if end_idx == -1:
        end_idx = len(s)

new_page = f"PAGE = r'''{html}'''"
s = s[:idx] + new_page + s[end_idx:]

p.write_text(s, encoding='utf-8')
print(f"✅ فرانت‌اند v12.8 ارتقا یافت ({len(html)} بایت)")
print(f"   ✅ 11 تب: داشبورد، ایجنت، Claude، پروژه، زمان‌بندی، تأییدها، حافظه، گزارش‌ها، تحلیل، تنظیمات، آموزش")
print(f"   ✅ داشبورد عملیاتی با آمار زنده")
print(f"   ✅ زمان‌بندی خودکار")
print(f"   ✅ گزارش‌های تحلیلی")
