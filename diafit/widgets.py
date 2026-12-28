"""Interactive pieces that run in the browser. Text from people is only ever placed with textContent."""
import streamlit as st

component = st.components.v2.component
BASE = """*{box-sizing:border-box} button{font:inherit;color:inherit;cursor:pointer;border:1.5px solid var(--st-border-color);
background:var(--st-secondary-background-color);border-radius:8px;min-height:48px;padding:8px 18px}
button.main{background:var(--st-primary-color);border-color:var(--st-primary-color);color:var(--st-background-color);font-weight:700}
button:focus-visible,input:focus-visible,[tabindex]:focus-visible{outline:3px solid var(--st-primary-color);outline-offset:3px}
button:active{transform:scale(.97)}"""

# ---------- keeps settings, journal and a running activity in this browser ----------
_store = component("diafit_store", js="""
export default function({data,setStateValue}){
  const K='diafit-coach-v1';
  try{
    if(data.wipe) localStorage.removeItem(K);
    else if(data.payload!==null) localStorage.setItem(K,data.payload);
    if(data.payload===null&&!data.wipe) setStateValue('saved',localStorage.getItem(K)||'');
  }catch(e){ if(data.payload===null) setStateValue('saved',''); }
}""")


def store(payload, wipe=False):
    r = _store(data={"payload": payload, "wipe": wipe}, key="store", on_saved_change=lambda: None)
    return r.saved if r else None


_top = component("diafit_top", js="""
export default function({data}){
  if(window._dfView===data.view)return;const first=window._dfView===undefined;window._dfView=data.view;if(first)return;
  const m=document.querySelector('[data-testid="stMain"]');if(m)m.scrollTo({top:0});
}""")


def top(view):
    """Start each new screen at the top. Without this a phone keeps the old scroll position and hides the answer."""
    _top(data={"view": view}, key="top")


# ---------- glucose dial ----------
_dial = component("diafit_dial", html="""<div class="w"><svg viewBox="0 0 320 250" aria-hidden="true"><g id="z"></g><line id="n" stroke-width="5"/>
<circle id="k" r="17"/></svg><div class="mid"><input id="v" inputmode="decimal" aria-label="Glucose now"><div id="u"></div></div></div>
<div class="row"><button id="dn" aria-label="Lower">−</button><button id="up" aria-label="Higher">+</button></div>
<p>Drag the round handle, press − or +, or tap the number to type it.</p>""", css=BASE + """
.w{position:relative;max-width:400px;margin:auto} svg{width:100%;touch-action:none;display:block;cursor:grab}
#k{fill:var(--st-background-color);stroke:var(--st-text-color);stroke-width:6}#n{stroke:none}
.mid{position:absolute;left:25%;right:25%;top:42%;text-align:center}
input{width:100%;text-align:center;font:inherit;font-size:3.6rem;font-weight:700;line-height:1.1;color:var(--st-text-color);background:none;border:0;
border-bottom:2px dashed var(--st-border-color);padding:0;border-radius:4px}
.row{display:flex;gap:16px;justify-content:center;margin-top:-6px}.row button{width:84px;font-size:1.7rem;font-weight:700}
p{text-align:center;opacity:.8;margin:12px 0 0}""", js="""
export default function({data,parentElement:r,setStateValue}){
  const $=i=>r.querySelector('#'+i),NS='http://www.w3.org/2000/svg',mm=data.unit==='mmol/L',MIN=40,MAX=320,cx=160,cy=150,R=122;
  const show=v=>mm?(v/18).toFixed(1):String(Math.round(v)),clamp=v=>Math.max(36,Math.min(540,v));
  const ang=v=>(-210+240*(Math.max(MIN,Math.min(MAX,v))-MIN)/(MAX-MIN))*Math.PI/180,pt=a=>[cx+R*Math.cos(a),cy+R*Math.sin(a)];
  $('z').replaceChildren(...data.zones.map(([a,b,c])=>{const p=document.createElementNS(NS,'path'),[x,y]=pt(ang(a)),[X,Y]=pt(ang(b));
    p.setAttribute('d',`M${x} ${y}A${R} ${R} 0 ${ang(b)-ang(a)>Math.PI?1:0} 1 ${X} ${Y}`);p.setAttribute('stroke',c);p.setAttribute('stroke-width',22);p.setAttribute('fill','none');return p}));
  let v=data.value;const s=$('v'),svg=r.querySelector('svg');
  const draw=()=>{const [x,y]=pt(ang(v));$('k').setAttribute('cx',x);$('k').setAttribute('cy',y);if(r.activeElement!==s&&document.activeElement!==s)s.value=show(v)};
  const send=()=>{s.value=show(v);draw();setStateValue('value',v)};
  $('u').textContent=data.unit;draw();
  const step=d=>{v=clamp(mm?(Math.round(v/1.8)+d)*1.8:Math.round(v)+d*5);clearTimeout(r._t);draw();s.value=show(v);r._t=setTimeout(()=>{r._t=0;send()},350)};
  // Leaving the buttons sends at once, so pressing Next straight after + can never use the old number.
  const flush=()=>{if(r._t){clearTimeout(r._t);r._t=0;send()}};for(const b of[$('up'),$('dn')]){b.onblur=b.onpointerleave=flush}
  $('up').onclick=()=>step(1);$('dn').onclick=()=>step(-1);
  s.onfocus=()=>s.select();s.onkeydown=e=>{if(e.key==='Enter')s.blur();if(e.key==='ArrowUp'){e.preventDefault();step(1)}if(e.key==='ArrowDown'){e.preventDefault();step(-1)}};
  s.onblur=()=>{const t=parseFloat(s.value.replace(',','.'));if(isFinite(t)&&t>0)v=clamp(mm?t*18:t);send()};
  const move=e=>{const b=svg.getBoundingClientRect(),k=320/b.width,x=(e.clientX-b.left)*k-cx,y=(e.clientY-b.top)*k-cy;
    let a=Math.atan2(y,x)*180/Math.PI;if(a>90)a-=360;a=Math.max(-210,Math.min(30,a));v=Math.round(MIN+(a+210)/240*(MAX-MIN));draw();s.value=show(v)};
  svg.onpointerdown=e=>{s.blur();svg.setPointerCapture(e.pointerId);svg.onpointermove=move;move(e)};
  svg.onpointerup=svg.onpointercancel=()=>{if(svg.onpointermove){svg.onpointermove=null;send()}};
}""")


def dial(value, unit, colours, on_change):
    zones = [[40, 70, colours["high risk"]], [70, 180, colours["low risk"]], [180, 320, colours["not sure"]]]
    return _dial(data={"value": float(value), "unit": unit, "zones": zones}, key="dial", on_value_change=on_change)


# ---------- read aloud ----------
_speak = component("diafit_speak", html='<button id="b"></button>', css=BASE, js="""
export default function({data,parentElement:r}){
  const b=r.querySelector('#b'),s=window.speechSynthesis;if(!s){b.style.display='none';return}
  b.textContent='🔊 Read it to me';
  b.onclick=()=>{if(s.speaking){s.cancel();b.textContent='🔊 Read it to me';return}
    const u=new SpeechSynthesisUtterance(data.text);u.lang='en';u.rate=.9;u.onend=()=>b.textContent='🔊 Read it to me';b.textContent='⏹ Stop reading';s.speak(u)};
  return()=>s.cancel();
}""")


def speak(text, key):
    _speak(data={"text": text}, key=key)


# ---------- the 2-hour track ----------
_track = component("diafit_track", html="""<svg viewBox="0 -22 640 326" role="img" aria-label="Running track showing your progress"><path id="bg"/><path id="fg"/><g id="m"></g>
<g id="who"><image width="54" height="58" x="-27" y="-46"/></g><text id="t1" x="320" y="140"></text><text id="t2" x="320" y="176"></text></svg>
<div id="s" role="status"></div><div class="row"><button id="test">🔔 Test the sound</button><button id="ask">Allow pop-up reminders</button></div>""", css=BASE + """
svg{width:100%;display:block} path{fill:none;stroke-width:30;stroke-linecap:round}#bg{stroke:var(--st-secondary-background-color)}#fg{stroke:var(--st-primary-color)}
text{text-anchor:middle;fill:var(--st-text-color);font-weight:700;font-size:40px}#t2{font-size:20px;font-weight:400}@media(max-width:640px){#t1{font-size:58px}#t2{font-size:33px}}
#s{font-size:1.2rem;font-weight:700;padding:14px 18px;border-radius:8px;background:var(--st-secondary-background-color);margin:8px 0 12px;text-align:center}
#s.due{background:var(--due);color:var(--st-background-color)}.row{display:flex;gap:10px;flex-wrap:wrap;justify-content:center}
@media (prefers-reduced-motion:no-preference){.go image{animation:b .5s ease-in-out infinite alternate}@keyframes b{to{transform:translateY(-6px)}}}""", js="""
export default function({data,parentElement:r}){
  const $=i=>r.querySelector('#'+i),d='M320 40H490A110 110 0 0 1 490 260H150A110 110 0 0 1 150 40H320',NS='http://www.w3.org/2000/svg';
  const bg=$('bg'),fg=$('fg');bg.setAttribute('d',d);fg.setAttribute('d',d);const L=bg.getTotalLength(),at=m=>bg.getPointAtLength(L*Math.min(m,120)/120);
  $('who').querySelector('image').setAttribute('href',data.dot);$('who').setAttribute('class',data.move?'go':'');$('s').style.setProperty('--due',data.due);
  $('m').replaceChildren(...data.readings.map(([m,low])=>{const c=document.createElementNS(NS,'circle'),p=at(m);c.setAttribute('cx',p.x);c.setAttribute('cy',p.y);c.setAttribute('r',8);
    c.setAttribute('fill',low?data.due:'var(--st-background-color)');c.setAttribute('stroke','var(--st-text-color)');c.setAttribute('stroke-width',3);return c}));
  const t0=performance.now()-data.elapsed*1000,last=data.last;let rang=null;
  const beep=()=>{try{const A=window._dfA||(window._dfA=new (window.AudioContext||window.webkitAudioContext)());A.resume();[0,.25,.5].forEach((w,i)=>{const o=A.createOscillator(),g=A.createGain();
    o.frequency.value=[660,880,990][i];g.gain.setValueAtTime(.25,A.currentTime+w);g.gain.exponentialRampToValueAtTime(.001,A.currentTime+w+.22);o.connect(g).connect(A.destination);o.start(A.currentTime+w);o.stop(A.currentTime+w+.24)})}catch(e){}};
  const N=window.Notification,ask=$('ask');ask.style.display=N&&N.permission==='default'?'':'none';ask.onclick=()=>N.requestPermission().then(()=>ask.style.display='none');
  $('test').onclick=beep;
  const tick=()=>{const m=(performance.now()-t0)/60000,p=at(m),s=$('s');fg.setAttribute('stroke-dasharray',`${L*Math.min(m,120)/120} ${L}`);fg.style.visibility=m<.2?'hidden':'';
    $('who').setAttribute('transform',`translate(${p.x},${p.y})`);const left=Math.max(0,Math.ceil(120-m));
    $('t1').textContent=left?(left>=60?`${Math.floor(left/60)} h ${left%60} min`:`${left} min`):'Finished';$('t2').textContent=left?'left to keep checking':'2 hours done';
    const done=m>=120,due=!done&&m-last>=15,msg=done?'The 2 hours are over. Save what happened below.':due?'Time to check your glucose':`Next check in ${Math.max(1,Math.ceil(15-(m-last)))} min`;
    if(s.textContent!==msg)s.textContent=msg;s.className=due?'due':'';
    const k=done?'done':due?'due'+last:null;
    if(k&&window._dfRang!==data.id+k){window._dfRang=data.id+k;if(data.sound)beep();if(N&&N.permission==='granted'&&document.hidden)try{new N('DiaFit Coach',{body:msg})}catch(e){}}};
  clearInterval(r._i);tick();r._i=setInterval(tick,1000);return()=>clearInterval(r._i);
}""")


def track(elapsed_s, last_min, readings, dot, move, sound, due_colour, ident):
    _track(data={"elapsed": elapsed_s, "last": last_min, "readings": readings, "dot": dot, "move": move, "sound": sound,
                 "due": due_colour, "id": ident}, key="track_view")


# ---------- step-by-step exercise player ----------
_player = component("diafit_player", html="""<div class="top"><img id="i" alt=""><div><div id="n"></div><div id="x" aria-live="polite"></div></div></div>
<div class="bar"><div id="f"></div></div><div class="row"><button id="back">Back</button><button id="next" class="main">Next step</button></div>
<div class="row"><button id="go">▶ Start timer</button><span id="c"></span><button id="say">🔊 Read step</button></div>""", css=BASE + """
.top{display:flex;gap:20px;align-items:center;min-height:150px}img{width:110px;flex:none}#n{opacity:.8}#x{font-size:1.7rem;font-weight:700;line-height:1.25}
.bar{height:12px;border-radius:6px;background:var(--st-secondary-background-color);margin:10px 0 16px;overflow:hidden}#f{height:100%;background:var(--st-primary-color);transition:width .3s}
.row{display:flex;gap:12px;align-items:center;margin-bottom:12px;flex-wrap:wrap}.row button{flex:1}#c{font-size:1.6rem;font-weight:700;min-width:92px;text-align:center}
@media (prefers-reduced-motion:no-preference){.in{animation:s .3s ease-out}@keyframes s{from{transform:translateX(24px);opacity:0}}}@media (prefers-reduced-motion:reduce){#f{transition:none}}""", js="""
export default function({data,parentElement:r}){
  const $=i=>r.querySelector('#'+i);if(r._name===data.name)return;r._name=data.name;clearInterval(r._i);
  let n=0,left=data.minutes*60,run=false;const S=data.steps,x=$('x');
  const draw=()=>{const end=n>=S.length;$('n').textContent=end?'All steps done':`Step ${n+1} of ${S.length}`;x.textContent=end?'Well done!':S[n];x.classList.remove('in');if(data.move){void x.offsetWidth;x.classList.add('in')}
    $('i').src=end?data.proud:data.dot;$('f').style.width=100*n/S.length+'%';$('back').disabled=n===0;$('next').textContent=end?'Start again':n===S.length-1?'Finish':'Next step'};
  const clock=()=>{$('c').textContent=`${Math.floor(left/60)}:${String(left%60).padStart(2,'0')}`;$('go').textContent=run?'⏸ Pause timer':left?'▶ Start timer':'Time is up'};
  $('next').onclick=()=>{n=n>=S.length?0:n+1;draw()};$('back').onclick=()=>{n=Math.max(0,n-1);draw()};
  $('go').onclick=()=>{if(left)run=!run;clock()};
  $('say').onclick=()=>{const s=window.speechSynthesis;if(!s)return;s.cancel();const u=new SpeechSynthesisUtterance(x.textContent);u.lang='en';u.rate=.9;s.speak(u)};
  if(!data.minutes){$('go').style.display=$('c').style.display='none'}else{$('go').style.display=$('c').style.display=''}
  r._i=setInterval(()=>{if(run&&left){left--;if(!left)run=false;clock()}},1000);draw();clock();return()=>{clearInterval(r._i);r._name=null};
}""")


def player(name, steps, minutes, dot, proud, move):
    _player(data={"name": name, "steps": steps, "minutes": minutes, "dot": dot, "proud": proud, "move": move}, key="player")
