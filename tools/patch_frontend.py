#!/usr/bin/env python3
import pathlib

p = pathlib.Path.home() / 'hoosh12' / 'app.py'
s = p.read_text(encoding='utf-8')

# پیدا کردن PAGE
idx = s.find("PAGE = '")
if idx == -1:
    print("❌ PAGE پیدا نشد")
    exit(1)

# PAGE جدید
new_page = """PAGE = r'''<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hoosh v12.7</title>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Vazirmatn',Tahoma,sans-serif;font-size:17px;background:linear-gradient(135deg,#0a0e1a 0%,#1a1f3a 100%);color:#e5e7eb;height:100vh;display:flex;flex-direction:column}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:14px 20px;background:linear-gradient(90deg,#111a2e 0%,#1a2540 100%);border-bottom:2px solid #2563eb}
h1{font-size:22px;font-weight:700;background:linear-gradient(90deg,#60a5fa,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
button,select,input,textarea{font-family:inherit;font-size:16px;border:0;border-radius:12px;padding:10px 16px;background:#1c2944;color:#e5e7eb}
button{cursor:pointer;font-weight:500}
button:hover{filter:brightness(1.2)}
.b{background:linear-gradient(135deg,#2563eb,#1e40af);color:#fff;font-weight:600}
.g{background:linear-gradient(135deg,#059669,#047857);color:#fff}
.r{background:linear-gradient(135deg,#dc2626,#b91c1c);color:#fff}
.v{background:linear-gradient(135deg,#7c3aed,#6d28d9);color:#fff}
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
.card{background:linear-gradient(135deg,#131d33,#1a2540);border:1px solid #22304f;border-radius:16px;padding:18px;margin-bottom:14px}
.card h3{font-size:20px;font-weight:700;color:#60a5fa;margin-bottom:12px;border-bottom:2px solid #2563eb;padding-bottom:8px}
.row{display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:12px 0;border-bottom:1px dashed #22304f}
.meta{color:#94a3b8;font-size:15px}
#bar{display:flex;flex-wrap:wrap;gap:10px;padding:14px 20px;border-top:2px solid #22304f;background:linear-gradient(90deg,#111a2e,#1a2540);align-items:flex-end}
#inp{flex:1;min-width:250px;min-height:52px;max-height:180px;resize:vertical;font-size:17px}
#right{width:480px;display:flex;flex-direction:column;border-inline-start:2px solid #22304f;background:#0a0f1d}
#right h2{font-size:19px;padding:14px;color:#60a5fa;border-bottom:2px solid #22304f;font-weight:700}
#con{flex:1;overflow-y:auto;padding:14px}
.ev{padding:10px 12px;border-radius:12px;margin-bottom:8px;background:rgba(18,27,48,0.8);border-inline-start:5px solid #334155;line-height:1.8;font-size:16px}
.ev.cmd{border-color:#fbbf24}
.ev.out{border-color:#34d399}
.ev.err{border-color:#f87171}
.ev.vote{border-color:#f0abfc}
.ev.info{border-color:#60a5fa}
</style>
</head>
<body>
<header>
<h1>🧠 Hoosh v12.7</h1>
<span id="mt">در حال بارگذاری…</span>
<button id="spk" onclick="toggleSpk()">🔊 صدا روشن</button>
<span id="pill">آماده</span>
</header>
<nav id="nav">
<button class="on" onclick="cur='agent';render()">🤖 ایجنت</button>
<button onclick="cur='claude';render()">🟣 Claude</button>
<button onclick="cur='tasks';render()">✅ تسک‌ها</button>
<button onclick="cur='reps';render()">📄 گزارش‌ها</button>
<button onclick="cur='set';render()">⚙️ تنظیمات</button>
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
<textarea id="inp" placeholder="هدف یا سؤال خود را بنویسید…"></textarea>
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
var cur='agent',jid=null,since=0,timer=null,busy=false,spk=true;
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e}
function btn(c,label,fn){var b=el("button",c,label);b.onclick=fn;return b}
function pill(t,run){var p=$("pill");p.textContent=t;p.className=run?"run":""}
function api(p,o){o=o||{};o.headers=Object.assign({"Content-Type":"application/json","X-Auth":localStorage.getItem("hk")||""},o.headers||{});
 return fetch(p,o).then(function(r){if(r.status===401){var n=prompt("رمز HOOSH_PASS:");if(n){localStorage.setItem("hk",n);location.reload()}throw new Error("auth")}return r.json()})}
function metricsTick(){api("/api/metrics").then(function(m){
 $("mt").textContent="⚡ بار: "+m.load+" | 💾 RAM: "+m.mem_pct+"% | 💿 دیسک: "+m.disk+"%";
}).catch(function(){})}
function render(){
 var v=$("view");v.innerHTML="";
 $("bar").style.display=(cur==="agent"||cur==="claude")?"flex":"none";
 $("right").style.display=cur==="agent"?"":"none";
 if(cur==="agent"){
  v.appendChild(el("div","card",el("div","meta","هر کار در کنسول زنده دیده می‌شود. در پایان گزارش دو صفحه‌ای ساخته می‌شود.")));
  var qk=el("div","row");
  [["📊 وضعیت","وضعیت کامل سرور را بررسی کن"],["🔧 خرابی‌ها","سرویس‌های خراب را پیدا و رفع کن"],["💾 دیسک","فضای دیسک را بررسی کن"]].forEach(function(x){
   qk.appendChild(btn("b",x[0],function(){$("inp").value=x[1];send()}));
  });
  v.appendChild(qk);
  api("/api/chat/agent").then(function(d){
   (d.items||[]).forEach(function(m){
    var b=el("div","bub "+(m.role==="user"?"u":"a"));
    b.textContent=m.text;
    v.appendChild(b);
   });
  });
 }
}
function addEv(e){var d=el("div","ev "+e.k);d.textContent=e.t+" "+e.k+": "+e.x;$("con").appendChild(d);$("con").scrollTop=$("con").scrollHeight}
function startJob(id){jid=id;since=0;$("con").innerHTML="";pill("در حال کار…",true);clearInterval(timer);timer=setInterval(poll,700);poll()}
function stopJob(s){clearInterval(timer);timer=null;jid=null;pill(s,false)}
function poll(){
 if(!jid||busy)return;busy=true;var id=jid;
 api("/api/job/"+id+"?since="+since).then(function(d){
  busy=false;if(id!==jid)return;
  (d.ev||[]).forEach(addEv);since=d.next;
  if(d.status==="queued"||d.status==="running"){pill(d.phase+" · "+d.elapsed+" ثانیه",true);return}
  stopJob(d.status);render();
 }).catch(function(){busy=false})}
function send(){
 var t=$("inp").value.trim();if(!t)return;
 if(jid){alert("یک کار در حال اجراست");return}
 $("inp").value="";
 api("/api/run",{method:"POST",body:JSON.stringify({goal:t,mode:$("mode").value})}).then(function(d){
  if(d.error){alert(d.error);return}
  render();startJob(d.id);
 }).catch(function(){});
}
function toggleSpk(){spk=!spk;$("spk").textContent=spk?"🔊 صدا روشن":"🔇 صدا خاموش"}
$("inp").addEventListener("keydown",function(e){if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send()}});
window.addEventListener("load",function(){render();metricsTick();setInterval(metricsTick,10000);
 api("/api/live").then(function(d){if(d&&d.jid)startJob(d.jid)}).catch(function(){});
});
</script>
</body>
</html>'''"""

# جایگزینی
end_idx = s.find("'''", idx + 8)
if end_idx == -1:
    # اگر PAGE قدیمی بدون ''' است
    end_idx = s.find("\n\nif __name__", idx)
    if end_idx == -1:
        end_idx = len(s)

s = s[:idx] + new_page + s[end_idx:]
p.write_text(s, encoding='utf-8')
print("✅ فرانت‌اند ارتقا یافت")
