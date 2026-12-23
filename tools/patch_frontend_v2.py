#!/usr/bin/env python3
import pathlib, re

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن بخش PAGE
page_start = s.find("PAGE = r'''")
page_end = s.find("'''", page_start + 10)

if page_start == -1 or page_end == -1:
    print("❌ بخش PAGE پیدا نشد")
    exit(1)

# نسخه جدید PAGE - فقط تغییرات ضروری
new_page = r'''PAGE = r'''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hoosh v12.6 - ایجنت هوشمند سرور</title>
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
#mt{font-size:14px;color:#94a3b8;padding:8px 14px;background:rgba(12,20,38,0.8);border-radius:10px;border:1px solid #22304f}
#pill{margin-inline-start:auto;padding:8px 18px;border-radius:999px;background:linear-gradient(135deg,#1c2944,#2a3757);font-size:16px;font-weight:600;border:2px solid #2563eb}
#pill.run{background:linear-gradient(135deg,#92400e,#b45309);border-color:#f59e0b;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.7}}
nav{display:flex;gap:8px;padding:10px 20px;flex-wrap:wrap;background:rgba(17,26,46,0.95);border-bottom:1px solid #22304f}
nav button{padding:10px 18px;border-radius:10px;font-weight:500}
nav button.on{background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff;box-shadow:0 2px 8px rgba(124,58,237,0.4)}
main{flex:1;display:flex;min-height:0}
#left{flex:1;display:flex;flex-direction:column;min-width:0}
#view{flex:1;overflow-y:auto;padding:20px}
.bub{max-width:90%;padding:14px 18px;border-radius:16px;white-space:pre-wrap;line-height:1.9;margin:10px 0;font-size:17px;box-shadow:0 2px 8px rgba(0,0,0,0.3)}
.bub.u{background:linear-gradient(135deg,#1d4ed8,#2563eb);color:#fff;margin-left:auto}
.bub.a{background:linear-gradient(135deg,#1c2944,#2a3757);margin-right:auto}
.bub.c{background:linear-gradient(135deg,#3b1d5c,#4c1d95);border:2px solid #a78bfa;margin-right:auto}
.badge{display:inline-block;font-size:14px;padding:3px 12px;border-radius:999px;color:#fff;font-weight:600;margin-inline-end:8px;box-shadow:0 2px 4px rgba(0,0,0,0.3)}
.chip{display:inline-block;padding:4px 12px;border-radius:10px;color:#fff;font-size:15px;font-weight:600;margin-inline-end:8px}
.card{background:linear-gradient(135deg,#131d33,#1a2540);border:1px solid #22304f;border-radius:16px;padding:18px;margin-bottom:14px;box-shadow:0 4px 12px rgba(0,0,0,0.3)}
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
pre{white-space:pre-wrap;line-height:1.9;font-size:15px;background:#070b16;padding:12px;border-radius:12px;width:100%;font-family:'Courier New',monospace;direction:ltr;text-align:left}
details{margin-top:10px}
summary{cursor:pointer;color:#60a5fa;padding:8px 0;font-weight:600}
#bar{display:flex;flex-wrap:wrap;gap:10px;padding:14px 20px;border-top:2px solid #22304f;background:linear-gradient(90deg,#111a2e,#1a2540);align-items:flex-end}
#inp{flex:1;min-width:250px;min-height:52px;max-height:180px;resize:vertical;font-size:17px}
#right{width:480px;display:flex;flex-direction:column;border-inline-start:2px solid #22304f;background:linear-gradient(135deg,#0a0f1d,#0f1729)}
#right h2{font-size:19px;padding:14px;color:#60a5fa;border-bottom:2px solid #22304f;display:flex;justify-content:space-between;align-items:center;font-weight:700}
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
.ev.cmd pre,.ev.out pre{direction:ltr;text-align:left;font-family:Consolas,monospace}
.help p{line-height:2.2;margin-bottom:8px;font-size:17px}
#mob{display:none}
@media(max-width:1024px){#right{display:none;position:fixed;inset:0;width:100%;z-index:9}#right.open{display:flex}#mob{display:inline-block}body{font-size:16px}.bub{font-size:16px}h1{font-size:20px}}
@media(max-width:640px){header{padding:10px}nav{padding:8px 10px}#view{padding:12px}#bar{padding:10px}.card{padding:14px}}
</style>
</head>
<body>
<header>
<h1>🧠 Hoosh v12.6</h1>
<span id="mt">در حال بارگذاری…</span>
<button id="mob" class="v s" onclick="$('right').classList.add('open')">🖥 کنسول</button>
<button onclick="mic()" title="صحبت با ایجنت">🎤 صحبت</button>
<button id="spk" onclick="toggleSpk()" title="روشن/خاموش کردن صدا">🔊 صدا روشن</button>
<span id="pill">آماده</span>
</header>
<nav id="nav"></nav>
<main>
<section id="left">
<div id="view"></div>
<div id="bar" style="display:none">
<select id="mode" title="انتخاب حالت کار">
<option value="fast">⚡ سریع (یک مدل، کم‌توکن)</option>
<option value="agent" selected>🤖 ایجنت (برنامه + اجرا + تستر)</option>
<option value="council">🏛 شورا (مشورت ۴ مدل)</option>
<option value="deep">🧠 عمیق (شورا + ایجنت + بازبین)</option>
</select>
<select id="proj" style="display:none" title="انتخاب پروژه"></select>
<textarea id="inp" placeholder="هدف یا سؤال خود را بنویسید… (Enter = ارسال، Shift+Enter = خط جدید)"></textarea>
<button class="b" onclick="send()" title="ارسال درخواست">ارسال</button>
</div>
</section>
<aside id="right">
<h2><span>🖥 کنسول زنده: الان چه کار می‌کنم</span><button class="r s" onclick="$('right').classList.remove('open')">بستن</button></h2>
<div id="con"></div>
</aside>
</main>
<script>
var $=function(i){return document.getElementById(i)};
var AG={"qwen3.8-flash":{n:"مجری",c:"#f59e0b"},"gemma-4-31b":{n:"معمار",c:"#a78bfa"},"gemma-4-26b":{n:"بازبین",c:"#34d399"},"gpt-oss-20b":{n:"تستر",c:"#60a5fa"},"claude":{n:"Claude",c:"#f472b6"}};
var K=localStorage.getItem("hk")||"",cur="agent",jid=null,since=0,timer=null,busy=false,spk=true;
var TABS=[["agent","🤖 ایجنت"],["claude","🟣 Claude"],["plan","📋 پروژه و تسک"],["appr","✋ تأییدها"],["mem","🧠 حافظه"],["reps","📄 گزارش‌ها"],["set","⚙️ تنظیمات"],["help","📘 آموزش"]];
var ST={queued:"در صف",running:"در حال کار",done:"کامل شد",partial:"ناتمام",waiting:"منتظر تأیید",error:"خطا"};
var STC={queued:"#2563eb",running:"#2563eb",done:"#059669",partial:"#b45309",waiting:"#f59e0b",error:"#b91c1c"};
var TST={todo:"در انتظار",doing:"در حال انجام",done:"انجام شد",waiting:"منتظر تأیید",blocked:"مسدود"};
var TSC={todo:"#334155",doing:"#2563eb",done:"#059669",waiting:"#f59e0b",blocked:"#b91c1c"};
var EVL={info:"ℹ️ وضعیت",plan:"📋 برنامه",model:"🧠 نظر مدل",cmd:"🔧 اجرای دستور",out:"📤 نتیجه",check:"🔎 تستر",review:"🛡 بازبین",approval:"✋ نیاز به تأیید",vote:"🗳 رأی شورا",think:"💭 در حال فکر",err:"❌ خطا"};
var RISK={low:["کم","#059669"],medium:["متوسط","#f59e0b"],high:["بالا","#b91c1c"],claude:["Claude","#f472b6"]};

function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined&&x!==null)e.textContent=x;return e}
function btn(c,label,fn){var b=el("button",c,label);b.onclick=fn;return b}
function chip(text,color){var s=el("span","chip",text);s.style.background=color||"#334155";return s}
function badge(who){var a=AG[who];var s=el("span","badge",a?a.n:"سیستم");s.style.background=a?a.c:"#475569";return s}
function pill(t,run){var p=$("pill");p.textContent=t;p.className=run?"run":""}
function api(p,o){o=o||{};o.headers=Object.assign({"Content-Type":"application/json","X-Auth":K},o.headers||{});
 return fetch(p,o).then(function(r){if(r.status===401){var n=prompt("رمز HOOSH_PASS را وارد کنید:");if(n){K=n;localStorage.setItem("hk",n);location.reload()}throw new Error("auth")}return r.json()})}

function metricsTick(){api("/api/metrics").then(function(m){
 $("mt").textContent="⚡ بار: "+m.load+" | 💾 RAM: "+m.mem_pct+"% | 💿 دیسک: "+m.disk+"% | 🖥 CPU: "+m.cpus+" هسته";
 $("mt").style.color=m.disk>=90?"#f87171":(m.disk>=80?"#fbbf24":"#94a3b8");
}).catch(function(){})}

function nav(){var n=$("nav");n.innerHTML="";TABS.forEach(function(t){var b=el("button","",t[1]);if(t[0]===cur)b.className="on";b.onclick=function(){cur=t[0];nav();render()};n.appendChild(b)})}
function render(){
 var ag=cur==="agent";
 $("right").style.display=ag?"":"none";$("mob").style.display=ag?"":"none";
 $("bar").style.display=(ag||cur==="claude")?"flex":"none";
 $("mode").style.display=ag?"":"none";
 $("inp").placeholder=cur==="claude"?"سؤال خود را از Claude بپرسید (فقط با ارسال شما)…":"هدف یا سؤال خود را بنویسید (Enter = ارسال)";
 ({agent:vAgent,claude:vClaude,plan:vPlan,appr:vAppr,mem:vMem,reps:vReps,set:vSet,help:vHelp})[cur]();
}

function addEv(e){var d=el("div","ev "+e.k);var h=el("div","eh");if(e.who&&AG[e.who])h.appendChild(badge(e.who));h.appendChild(document.createTextNode((e.t?e.t+" · ":"")+(EVL[e.k]||e.k)));d.appendChild(h);d.appendChild(el("pre","",e.x));var c=$("con");c.appendChild(d);c.scrollTop=c.scrollHeight}
function startJob(id){jid=id;since=0;$("con").innerHTML="";pill("در حال کار…",true);clearInterval(timer);timer=setInterval(poll,700);poll()}
function stopJob(s){clearInterval(timer);timer=null;jid=null;pill(ST[s]||s,false)}
function poll(){
 if(!jid||busy)return;busy=true;var id=jid;
 api("/api/job/"+id+"?since="+since).then(function(d){
  busy=false;if(id!==jid)return;
  if(d.error){stopJob("error");return}
  (d.ev||[]).forEach(addEv);since=d.next;
  if(d.status==="queued"||d.status==="running"){pill(d.phase+" · "+d.elapsed+" ثانیه",true);return}
  stopJob(d.status);
  vAgent(function(){appendReport(id)});
 }).catch(function(){busy=false})}

function sec(title,text,cls){var b=el("div","box "+(cls||""));b.appendChild(el("div","bt",title));b.appendChild(el("pre","",text||"-"));return b}
function reportCard(d){
 var p={};try{p=JSON.parse(d.p1||"{}")}catch(e){p={status_fa:d.p1||"-",result:"",check:"",review:"",next:"",mode:d.mode||"",goal:d.goal||"",start:d.ts||"",end:"",cmds:0,rounds:0,calls:0,pending:0}}
 var col=STC[p.status]||"#334155";
 var box=el("div","card");box.style.borderInlineStart="6px solid "+col;
 var hd=el("div","row");hd.appendChild(chip(p.status_fa||"-",col));hd.appendChild(el("b","","📄 گزارش دو صفحه‌ای · Hoosh v12.6"));
 hd.appendChild(btn("s","⬇ دانلود گزارش",function(){window.open("/api/export/"+d.id+"?k="+encodeURIComponent(K))}));
 box.appendChild(hd);
 var g=el("div","grid");
 [["حالت",p.mode],["پروژه",p.project||"-"],["دستورها",p.cmds],["دورها",p.rounds],["تماس با مدل",p.calls],["مدت (ثانیه)",p.dur],["تأیید باز",p.pending]].forEach(function(f){var c=el("div","gc");c.appendChild(el("div","gl",f[0]));c.appendChild(el("div","gv",String(f[1]==null?"-":f[1])));g.appendChild(c)});
 box.appendChild(g);
 box.appendChild(sec("🎯 هدف",p.goal,""));
 box.appendChild(sec("▶ نتیجه",p.result,"ok"));
 box.appendChild(sec("🔎 شاهد و تستر",p.check,""));
 box.appendChild(sec("🛡 نقد بازبین",p.review,""));
 box.appendChild(sec("➡ گام بعدی",p.next,"next"));
 var det=el("details");det.appendChild(el("summary","","📄 صفحه ۲: جزئیات کامل عملیات"));
 var ev=[];try{ev=JSON.parse(d.p2||"[]")}catch(e){}
 ev.forEach(function(e){var x=el("div","ev "+e.k);var h=el("div","eh");if(e.who&&AG[e.who])h.appendChild(badge(e.who));h.appendChild(document.createTextNode((e.t?e.t+" · ":"")+(EVL[e.k]||e.k)));x.appendChild(h);x.appendChild(el("pre","",e.x));det.appendChild(x)});
 box.appendChild(det);
 return box;
}
function appendReport(id){if(cur!=="agent")return;api("/api/run/"+id).then(function(d){if(d.error)return;$("view").appendChild(reportCard(d));$("view").scrollTop=$("view").scrollHeight}).catch(function(){})}
function showRun(id){api("/api/run/"+id).then(function(d){var v=$("view");v.innerHTML="";v.appendChild(btn("","← بازگشت به فهرست گزارش‌ها",function(){cur="reps";nav();render()}));v.appendChild(reportCard(d))}).catch(function(){})}

function speak(t){if(!spk||!window.speechSynthesis||!t)return;try{speechSynthesis.cancel();var u=new SpeechSynthesisUtterance(t.slice(0,200));var vs=speechSynthesis.getVoices();for(var i=0;i<vs.length;i++){if(/^fa/i.test(vs[i].lang)){u.voice=vs[i];break}}u.lang="fa-IR";speechSynthesis.speak(u)}catch(e){}}
function toggleSpk(){spk=!spk;$("spk").textContent=spk?"🔊 صدا روشن":"🔇 صدا خاموش";if(spk)speak("صدا روشن شد")}
function mic(){var S=window.SpeechRecognition||window.webkitSpeechRecognition;if(!S){alert("لطفاً از مرورگر Chrome استفاده کنید");return}if(!window.isSecureContext){alert("میکروفون فقط روی HTTPS کار می‌کند");return}var r=new S();r.lang="fa-IR";r.onresult=function(e){$("inp").value=e.results[0][0].transcript;send()};r.start()}

function quickBar(){
 var qk=el("div","row");
 [["📊 وضعیت کامل","وضعیت کامل سرور را بررسی کن: سرویس‌ها، دیسک، رم، لود و گزارش فارسی بده"],
  ["🔧 سرویس‌های خراب","سرویس‌های خراب را پیدا کن؛ اگر رفعش امن است انجام بده و نتیجه را با شاهد گزارش کن"],
  ["📁 پروژه‌ها","پروژه‌های ~/apps را بررسی کن و وضعیت git هرکدام را گزارش بده"],
  ["💾 دیسک","فضای دیسک و بزرگ‌ترین پوشه‌ها را پیدا کن و گزارش بده"],
  ["🚨 خطاها","آخرین خطاهای مهم سرویس‌ها را از journalctl خلاصه کن"]
 ].forEach(function(x){qk.appendChild(btn("s",x[0],function(){$("inp").value=x[1];send()}))});
 qk.appendChild(btn("v s","▶️ ادامه آخرین کار",function(){if(jid){alert("یک کار در حال اجراست");return}api("/api/continue",{method:"POST"}).then(function(d){if(d.id){startJob(d.id)}else alert(d.error||"خطا")})}));
 return qk;
}
function vAgent(after){api("/api/chat/agent").then(function(d){
 var v=$("view");v.innerHTML="";
 var intro=el("div","card");intro.appendChild(el("div","meta","هر کار در کنسول زنده سمت راست دیده می‌شود. در پایان یک کادر گزارش دو صفحه‌ای ساخته می‌شود و در تب 📄 گزارش‌ها می‌ماند."));
 intro.appendChild(quickBar());v.appendChild(intro);
 (d.items||[]).forEach(function(m){
  if(String(m.who||"").indexOf("report:")===0){var id=m.who.slice(7);var rb=el("div","row");rb.appendChild(el("span","meta",m.text));rb.appendChild(btn("v s","📄 باز کردن گزارش",function(){showRun(id)}));v.appendChild(rb);return}
  var b=el("div","bub "+(m.role==="user"?"u":"a"));b.appendChild(document.createTextNode(m.text));v.appendChild(b);
 });
 v.scrollTop=v.scrollHeight;
 if(after)after();
}).catch(function(){})}

function sendClaude(t){$("inp").value="";var v=$("view");v.appendChild(el("div","bub u",t));v.appendChild(el("div","bub c","… Claude در حال پاسخ است"));pill("Claude در حال پاسخ…",true);
 api("/api/claude",{method:"POST",body:JSON.stringify({msg:t,use_ctx:false})}).then(function(d){pill("آماده",false);if(d.error)alert(d.error);else if(d.proposals)alert(d.proposals+" دستور پیشنهادی به تب تأییدها رفت. فقط با تأیید شما اجرا می‌شود.");vClaude()}).catch(function(){pill("آماده",false);vClaude()})}
function vClaude(){api("/api/chat/claude").then(function(d){
 var v=$("view");v.innerHTML="";
 var h=el("div","card");h.appendChild(el("div","meta","🟣 Claude: مشاور جدا و اضطراری. هیچ ایجنت رایگانی به آن وصل نیست. دستورهای پیشنهادی فقط به تب ✋ تأییدها می‌روند و بدون تأیید شما اجرا نمی‌شوند."));
 h.appendChild(btn("r s","پاک کردن گفتگوی Claude",function(){if(confirm("آیا گفتگوی Claude پاک شود؟"))api("/api/claude/clear",{method:"POST"}).then(vClaude)}));
 v.appendChild(h);
 (d.items||[]).forEach(function(m){var b=el("div","bub "+(m.role==="user"?"u":"c"));if(m.role!=="user")b.appendChild(badge("claude"));b.appendChild(document.createTextNode(m.text));v.appendChild(b)});
 v.scrollTop=v.scrollHeight;
}).catch(function(){})}

function vPlan(){api("/api/projects").then(function(pd){api("/api/tasks").then(function(td){
 var v=$("view");v.innerHTML="";
 var c1=el("div","card");c1.appendChild(el("h3","","🗂 پروژه‌ها — تسک‌ها را به پروژه وصل کنید تا ایجنت زمینه را بداند"));
 var f=el("div","row");var pn=el("input");pn.placeholder="نام پروژه";var pp=el("input");pp.placeholder="مسیر روی سرور (اختیاری)";pp.style.flex="1";
 f.appendChild(pn);f.appendChild(pp);f.appendChild(btn("b","افزودن پروژه",function(){if(!pn.value.trim())return;api("/api/projects",{method:"POST",body:JSON.stringify({name:pn.value,path:pp.value})}).then(vPlan)}));
 c1.appendChild(f);
 (pd.items||[]).forEach(function(p){var r=el("div","row");r.appendChild(el("b","",p.name));r.appendChild(el("span","meta",p.path||""));r.appendChild(btn("r s","حذف",function(){api("/api/projects/"+encodeURIComponent(p.name),{method:"DELETE"}).then(vPlan)}));c1.appendChild(r)});
 v.appendChild(c1);
 var c2=el("div","card");c2.appendChild(el("h3","","✅ تسک‌ها — اولویت کمتر = مهم‌تر. خلبان از بالاترین اولویت شروع می‌کند."));
 var f2=el("div","row");var ti=el("input");ti.placeholder="عنوان تسک…";ti.style.flex="1";
 var sp=el("select");sp.appendChild(new Option("بدون پروژه",""));(pd.items||[]).forEach(function(p){sp.appendChild(new Option(p.name,p.name))});
 var pr=el("select");[[1,"فوری"],[3,"بالا"],[5,"معمولی"],[7,"پایین"],[9,"کم"]].forEach(function(x){var o=new Option(x[1],x[0]);if(x[0]===5)o.selected=true;pr.appendChild(o)});
 f2.appendChild(ti);f2.appendChild(sp);f2.appendChild(pr);
 f2.appendChild(btn("b","افزودن",function(){if(!ti.value.trim())return;api("/api/tasks",{method:"POST",body:JSON.stringify({title:ti.value,priority:pr.value,project:sp.value})}).then(vPlan)}));
 c2.appendChild(f2);
 (td.tasks||[]).forEach(function(t){
  var r=el("div","row");
  var k=el("input");k.type="checkbox";k.checked=t.status==="done";
  k.onchange=function(){api("/api/tasks/"+t.id,{method:"POST",body:JSON.stringify({status:k.checked?"done":"todo"})}).then(vPlan)};
  r.appendChild(k);r.appendChild(chip(TST[t.status]||t.status,TSC[t.status]));
  if(t.project)r.appendChild(chip(t.project,"#1e3a5f"));
  r.appendChild(el("span",t.status==="done"?"meta":"",t.title));
  r.appendChild(el("span","meta","#"+t.id+" · اولویت "+t.priority+" · تلاش "+t.attempts));
  if(t.notes)r.appendChild(el("div","meta",t.notes));
  if(t.status==="waiting"||t.status==="blocked")r.appendChild(btn("g s","↺ دوباره",function(){api("/api/tasks/"+t.id,{method:"POST",body:JSON.stringify({status:"todo"})}).then(vPlan)}));
  r.appendChild(btn("b s","▶ همین حالا",function(){cur="agent";nav();var txt=(t.project?"[پروژه: "+t.project+"] ":"")+t.title;$("inp").value=txt;send()}));
  r.appendChild(btn("r s","حذف",function(){api("/api/tasks/"+t.id,{method:"DELETE"}).then(vPlan)}));
  c2.appendChild(r);
 });
 v.appendChild(c2);
})})}

function vAppr(){api("/api/approvals").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","✋ تأییدها — ریسک بالا و پیشنهادهای Claude همیشه با تأیید شما اجرا می‌شوند"));
 if(window.lastRep)c.appendChild(el("pre","",window.lastRep));
 var it=d.items||[];if(!it.length)c.appendChild(el("div","meta","صف خالی است"));
 it.forEach(function(a){
  var key=a.risk||"low";if(a.why.indexOf("Claude")>=0)key="claude";
  var r=el("div","card");
  var top=el("div","row");var rk=RISK[key]||RISK.low;top.appendChild(chip(rk[0],rk[1]));top.appendChild(el("span","meta",a.ts+" · "+a.why));r.appendChild(top);
  r.appendChild(el("pre","",a.payload));
  var votes=[];try{votes=JSON.parse(a.votes||"[]")}catch(e){}
  if(votes.length){var vr=el("div","row");votes.forEach(function(x){vr.appendChild(badge(x.m)); vr.appendChild(el("span","meta",(x.ok?"✔ تأیید":"✖ رد")+" — "+(x.say||"")))});r.appendChild(vr)}
  var bt=el("div","row");
  bt.appendChild(btn("g","✔ تأیید و اجرا",function(){api("/api/approvals/"+a.id,{method:"POST",body:JSON.stringify({action:"approve"})}).then(function(x){window.lastRep=x.error?("خطا: "+x.error):(x.msg+"\n"+((x.result&&(x.result.out||x.result.err))||""));vAppr()})}));
  bt.appendChild(btn("r","✖ رد",function(){api("/api/approvals/"+a.id,{method:"POST",body:JSON.stringify({action:"reject"})}).then(function(){window.lastRep="";vAppr()})}));
  r.appendChild(bt);c.appendChild(r);
 });
 v.appendChild(c);
}).catch(function(){})}

function vMem(){api("/api/memory").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","🧠 حافظه — ایجنت این نکته‌ها را در هر کار می‌بیند؛ نکته‌های تازه هم خودکار اضافه می‌شوند"));
 var f=el("div","row");var kk=el("input");kk.placeholder="کلید (مثلاً مسیر.cyberpanel)";var vv=el("input");vv.placeholder="مقدار";vv.style.flex="1";
 f.appendChild(kk);f.appendChild(vv);f.appendChild(btn("b","ذخیره",function(){if(!kk.value.trim()||!vv.value.trim())return;api("/api/memory",{method:"POST",body:JSON.stringify({key:kk.value,value:vv.value})}).then(vMem)}));
 c.appendChild(f);
 (d.items||[]).forEach(function(m){var r=el("div","row");r.appendChild(el("b","",m.k));r.appendChild(el("span","",m.v));r.appendChild(el("span","meta",m.ts));r.appendChild(btn("r s","×",function(){api("/api/memory/"+encodeURIComponent(m.k),{method:"DELETE"}).then(vMem)}));c.appendChild(r)});
 v.appendChild(c);
}).catch(function(){})}

function vReps(){api("/api/runs").then(function(d){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","📄 گزارش‌ها — ماندگار؛ با ری‌استارت یا توسعه پاک نمی‌شوند"));
 (d.runs||[]).forEach(function(r){var row=el("div","row");row.style.cursor="pointer";row.appendChild(chip(ST[r.status]||r.status,STC[r.status]));row.appendChild(el("span","",r.goal.slice(0,110)));row.appendChild(el("span","meta",r.ts+" · "+(r.mode||"")));row.onclick=function(){showRun(r.id)};c.appendChild(row)});
 if(!(d.runs||[]).length)c.appendChild(el("div","meta","هنوز گزارشی نیست"));
 v.appendChild(c);
}).catch(function(){})}

function vSet(){api("/api/settings").then(function(s){
 var v=$("view");v.innerHTML="";
 var c=el("div","card");c.appendChild(el("h3","","⚙️ تنظیمات"));
 function tog(label,key,note){var r=el("div","row");r.appendChild(el("span","",label));var on=s[key]==="on";
  r.appendChild(btn(on?"g":"r",on?"روشن ✔":"خاموش",function(){var o={};o[key]=on?"off":"on";api("/api/settings",{method:"POST",body:JSON.stringify(o)}).then(vSet)}));
  if(note)r.appendChild(el("div","meta",note));c.appendChild(r)}
 tog("🛩 خلبان 24/7 (تسک‌های باز را از اولویت بالا تا تکمیل انجام می‌دهد)","autopilot","ریسک بالا همیشه به تأیید شما می‌رود.");
 tog("🛡 تأیید هوشمند با شورا (ریسک متوسط خودکار با رأی یکپارچه)","smart_approve","ریسک بالا همیشه با تأیید شما می‌ماند؛ شورا فقط نظر می‌دهد.");
 tog("🧠 حافظه یادگیرنده (نکته‌های پایدار بعد از هر کار)","learn");
 tog("🚨 هشدار خودکار دیسک (وقتی بیشتر از 90٪ پر شد، تسک می‌سازد)","disk_alert");
 tog("👁 پایش دوره‌ای فقط‌خواندنی (وقتی تسکی نیست)","watch");
 var r=el("div","row");r.appendChild(el("span","","⏱ فاصلهٔ خلبان (دقیقه، حداقل 5):"));var iv=el("input");iv.type="number";iv.min="5";iv.value=s.interval;iv.style.width="100px";r.appendChild(iv);
 r.appendChild(btn("b","ذخیره",function(){api("/api/settings",{method:"POST",body:JSON.stringify({interval:iv.value})}).then(vSet)}));c.appendChild(r);
 var r2=el("div","row");r2.appendChild(el("span","","🔁 حداکثر دور هر کار (1 تا 8):"));var mr=el("input");mr.type="number";mr.min="1";mr.max="8";mr.value=s.max_rounds;mr.style.width="100px";r2.appendChild(mr);
 r2.appendChild(btn("b","ذخیره",function(){api("/api/settings",{method:"POST",body:JSON.stringify({max_rounds:mr.value})}).then(vSet)}));c.appendChild(r2);
 c.appendChild(el("div","meta","🟣 Claude: "+s.claude+" · نسخه: "+s.version));
 v.appendChild(c);
}).catch(function(){})}

function vHelp(){
 var v=$("view");v.innerHTML="";
 function card(title,lines){var c=el("div","card help");c.appendChild(el("h3","",title));lines.forEach(function(x){c.appendChild(el("p","",x))});v.appendChild(c)}
 card("📘 شروع سریع",["1. در تب 🤖 ایجنت حالت کار را انتخاب کنید و هدف خود را بنویسید؛ مثلاً «وضعیت دیسک و رم را بررسی کن».","2. کنسول زنده سمت راست هر مرحله را نشان می‌دهد: مدل در حال فکر، دستور، نتیجه، تستر.","3. در پایان کادر گزارش دو صفحه‌ای می‌آید. صفحهٔ دوم جزئیات کامل است و با «⬇ دانلود گزارش» می‌توانید آن را دانلود کنید."]);
 card("🧠 حالت‌های کار",["⚡ سریع: یک مدل، کمترین توکن. برای سؤال و کار کوچک.","🤖 ایجنت: معمار برنامه می‌سازد، مجری اجرا می‌کند، تستر با شاهد می‌سنجد، و اگر ناتمام بود دور بعد ادامه می‌دهد.","🏛 شورا: هر ۴ مدل همزمان نظر می‌دهند و داور جمع‌بندی می‌کند. هیچ دستوری اجرا نمی‌شود.","🧠 عمیق: شورا برنامه را طراحی می‌کند و تا دورهای بیشتر ادامه می‌دهد؛ بازبین نقد نهایی می‌دهد. دقیق‌ترین و پرمصرف‌ترین حالت."]);
 card("🛡 ریسک و تأیید",["🟢 کم: فقط‌خواندنی. خودکار اجرا می‌شود.","🟡 متوسط: تغییر محدود (cp، mkdir، pip install، git pull). با تأیید هوشمند شورا خودکار می‌شود اگر همه رأی بدهند.","🔴 بالا: ری‌استارت یا توقف سرویس، فایروال، دیتابیس، حذف گسترده، git push. همیشه با تأیید شما.","⛔ مسدود: دستورهای فاجعه‌بار (مثل rm -rf /) هرگز اجرا نمی‌شوند."]);
 card("📋 پروژه و تسک",["پروژه بسازید و تسک‌ها را به آن وصل کنید. ایجنت زمینهٔ پروژه را در نظر می‌گیرد.","اولویت 1 فوری است. خلبان 24/7 (اگر روشن باشد) تسک‌ها را از اولویت بالا تا تکمیل انجام می‌دهد.","اگر تسکی پنج بار ناتمام بماند، مسدود می‌شود و می‌توانید با «↺ دوباره» آزادش کنید."]);
 card("🟣 Claude",["Claude مشاور جدا و اضطراری است و هیچ‌وقت خودکار صدا زده نمی‌شود.","دستورهای پیشنهادی Claude فقط به تب ✋ تأییدها می‌روند و بدون تأیید شما اجرا نمی‌شوند."]);
 card("🔐 نکات امنیتی",["کلید API و رمز را فقط داخل ~/.v3_agent_env نگه دارید و در چت یا خروجی ترمینال چاپ نکنید.","با دکمهٔ ⬇ دانلود گزارش، لینک دانلود با کلید دسترسی ساخته می‌شود؛ آن را برای دیگران نفرستید."]);
 card("🔧 ارتقا و تست (برای توسعه‌دهنده)",["کد جدید را در ~/hoosh12/app.new.py بگذارید و بزنید: bash ~/hoosh12/tools/upgrade.sh","اسکریپت اول سینتکس را می‌سنجد، تست داخلی می‌گیرد، سرویس را ری‌استارت می‌کند و اگر سلامت نبود، به نسخهٔ قبل برمی‌گردد.","پشتیبان‌ها در ~/hoosh12/backups هستند و هیچ‌وقت خودکار حذف نمی‌شوند."]);
}

$("inp").addEventListener("keydown",function(e){if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}});
function send(){
 var t=$("inp").value.trim();if(!t)return;
 if(cur==="claude"){sendClaude(t);return}
 if(cur!=="agent"){cur="agent";nav();render()}
 if(jid){alert("یک کار در حال اجراست؛ صبر کنید تا کنسول کامل شود");return}
 $("inp").value="";
 api("/api/run",{method:"POST",body:JSON.stringify({goal:t,mode:$("mode").value})}).then(function(d){
  if(d.error){alert(d.error);$("inp").value=t;return}
  vAgent();startJob(d.id);
 }).catch(function(){$("inp").value=t});
}
window.addEventListener("load",function(){
 nav();render();metricsTick();setInterval(metricsTick,10000);
 api("/api/live").then(function(d){if(d&&d.jid)startJob(d.jid)}).catch(function(){});
 api("/api/status").then(function(d){addEv({t:"",k:"info",who:"",x:d.text||""})}).catch(function(){});
});
</script>
</body>
</html>'''

s = s[:page_start] + new_page + s[page_end+3:]
p.write_text(s, encoding='utf-8')
print("✅ فرانت‌اند v12.6 با موفقیت ارتقا یافت")
print("حالا بزن:")
print("  python3 -m py_compile ~/hoosh12/app.py && echo OK")
print("  sudo systemctl restart hoosh12")
