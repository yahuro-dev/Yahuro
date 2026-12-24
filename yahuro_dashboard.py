"""Start the local Yahuro room console from the folder containing yahuro.py."""
import ast
import base64
import subprocess
import contextlib
import io
import json
import multiprocessing as mp
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import secrets
import sys
import threading
import time
import tokenize
import traceback
import types
import webbrowser

ENTRY = Path(__file__).resolve().with_name("yahuro.py")
DEVICES = {"light", "fan"}
ROOM = {f"{d} {v}" for d in DEVICES for v in ("on", "off")}

HTML = r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Yahuro · Room console</title>
<style>
:root{color-scheme:dark;--paper:#f3e6eb;--sub:#b6a4ac;--edge:#34242c;--rose:#e8a3b9;--wine:#782843;--mono:Consolas,'Liberation Mono',monospace}
*{box-sizing:border-box}body{margin:0;background:#030203;color:var(--paper);font:15px 'Segoe UI',Arial,sans-serif}main{max-width:1510px;margin:auto;padding:0 4vw 24px}header,footer,.row,.head{display:flex;align-items:center;justify-content:space-between;gap:14px}header{height:83px;border-bottom:1px solid var(--edge)}.brand{display:flex;align-items:center;gap:12px;font-size:23px;letter-spacing:.22em;font-weight:600}.mark{width:28px;height:30px;background:linear-gradient(145deg,#f5b5c9,#822341 70%);clip-path:polygon(0 0,28% 0,50% 37%,72% 0,100% 0,62% 61%,62% 100%,38% 100%,38% 61%)}.mono,.k,button,.status,footer,time{font-family:var(--mono)}.k{font-size:11px;letter-spacing:.13em;text-transform:uppercase;color:var(--sub)}.status{font-size:12px;color:#ceb8c1}.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--rose);margin-right:8px}.dot.off{background:#766571}.layout{display:grid;grid-template-columns:minmax(0,1fr) 306px;gap:22px;margin-top:24px}.core,.card,.chat{border:1px solid var(--edge);border-radius:15px;background:#0c090c}.core{position:relative;min-height:444px;overflow:hidden;background:radial-gradient(ellipse at 50% 50%,#190811 0,#080508 56%,#060406 85%)}.core:before{content:'';position:absolute;inset:0;background-image:radial-gradient(#a96d8b45 .8px,transparent .8px);background-size:17px 17px;mask-image:linear-gradient(100deg,#000,transparent 47%,#000);opacity:.5}.head{position:relative;padding:21px 23px}.core canvas{display:block;width:100%;height:clamp(300px,40vh,450px)}.corefoot{text-align:center;position:relative;padding:0 0 22px}.corefoot strong{display:block;font:500 25px Georgia,serif;letter-spacing:.01em}.corefoot span{font:10px var(--mono);letter-spacing:.17em;color:var(--rose);text-transform:uppercase}.cards{display:flex;flex-direction:column;gap:14px}.card{padding:20px}.card h2,.chat h2{font-size:18px;margin:0 0 12px;font-weight:500}.device{padding:13px 0;border-top:1px solid #2a1c23}.device:last-child{padding-bottom:0}.device small{display:block;color:var(--sub);font-size:11px;margin-top:4px}.seg{display:flex;gap:3px;padding:3px;background:#050405;border:1px solid var(--edge);border-radius:20px}.seg button{border:0;border-radius:15px;padding:6px 11px;background:transparent}.seg .active{background:var(--wine);color:#fff}.actions{display:flex;gap:7px;flex-wrap:wrap}button{cursor:pointer;color:#eadbe1;background:#1e141a;border:1px solid #50343f;padding:8px 12px;border-radius:7px;font-size:12px}button:focus-visible{outline:2px solid var(--rose)}button:disabled{opacity:.35;cursor:default}button:hover:enabled{border-color:var(--rose);color:white}.pair{display:grid;grid-template-columns:76px 1fr;gap:8px;font-size:12px;line-height:1.45;margin-bottom:15px}.pair span:nth-child(odd){color:var(--sub)}.card .k{display:block;margin:0 0 10px}.chat{margin-top:17px;padding:18px 23px}.chat h2{margin:0}.entries{max-height:178px;overflow:auto;margin-top:10px}.entry{display:grid;grid-template-columns:62px 1fr;gap:12px;border-top:1px solid #281c23;padding:9px 0;color:#e4d3da;line-height:1.4}.entry b{font:11px var(--mono);color:var(--rose);text-transform:uppercase;padding-top:3px}.empty{color:var(--sub);font-size:13px}pre{max-height:180px;overflow:auto;white-space:pre-wrap;color:#d8c5ce}footer{padding:15px 2px 0;color:var(--sub);font-size:11px}@media(max-width:800px){.layout{grid-template-columns:1fr}.cards{display:grid;grid-template-columns:1fr 1fr}.core{min-height:0}}@media(max-width:540px){.cards{grid-template-columns:1fr}main{padding:0 15px 18px}header{height:63px}.core canvas{height:290px}}
.resources{margin:17px 0 0;padding:16px 23px;background:#0c090c;border:1px solid var(--edge);border-radius:15px}.meters{display:grid;grid-template-columns:repeat(3,1fr) 1.4fr;gap:24px;margin-top:13px}.meters label{display:block;color:var(--sub);font:11px var(--mono)}.meters output{display:block;font:15px var(--mono);padding:6px 0}.meters meter{display:block;width:100%;height:7px;accent-color:var(--wine)}.meters meter::-webkit-meter-optimum-value{background:#aa526e}@media(max-width:650px){.meters{grid-template-columns:1fr 1fr}}
</style>
<main><header><div class="brand"><i class="mark"></i>YAHURO</div><span class="status"><i id="dot" class="dot off"></i><span id="service">Connecting</span></span></header>
<div class="layout"><section class="core"><div class="head"><span class="k">Voice core</span><span class="k" id="clock"></span></div><canvas id="orb" aria-label="Animated wine-red voice orb"></canvas><div class="corefoot"><strong id="orbstate">Starting</strong><span id="orbsub">Voice activity</span></div></section>
<aside class="cards"><section class="card"><span class="k">ESP32</span><h2>Room controls</h2><div id="devices"></div></section><section class="card"><span class="k">System status</span><h2>Assistant</h2><div class="pair"><span>Process</span><span id="process">Connecting</span><span>Input</span><span id="input">Awaiting microphone</span><span>Microphone</span><span id="mic">Unknown</span></div><div class="actions"><button id="micbtn">Pause mic</button><button id="start">Start</button><button id="stop">Stop</button></div></section></aside></div>
<section class="resources"><span class="k">System usage</span><div class="meters"><div><label for="cpuVal">CPU</label><output id="cpuVal">Sampling…</output><meter id="cpuBar" min="0" max="100"></meter></div><div><label for="ramVal">RAM</label><output id="ramVal">Sampling…</output><meter id="ramBar" min="0" max="100"></meter></div><div><label for="gpuVal">GPU · busiest engine</label><output id="gpuVal">Sampling…</output><meter id="gpuBar" min="0" max="100"></meter></div><div><label for="wifiVal">Network · download / upload</label><output id="wifiVal">Sampling…</output></div></div></section>
<section class="chat"><div class="row"><h2>Conversation</h2><button id="debug">Debug log</button></div><div class="entries" id="entries"></div><pre id="logs" hidden></pre></section><footer><span id="notice" role="status"></span></footer></main>
<script>
const el=id=>document.getElementById(id);let state={},busy=false,chatKey='',tick=0,last=0,orbitClock=0;
for(const name of ['light','fan']){const row=document.createElement('div');row.className='row device';row.innerHTML='<div>'+name[0].toUpperCase()+name.slice(1)+'<small id="'+name+'label">Unknown</small></div><div class="seg"></div>';for(const v of ['off','on']){const b=document.createElement('button');b.textContent=v.toUpperCase();b.id=name+v;b.setAttribute('aria-label',name+' '+v);b.onclick=()=>act(name+' '+v);row.lastChild.append(b)}el('devices').append(row)}
function showUsage(m){
    const pct=v=>Number.isFinite(v)?Math.round(v)+'%':'Unavailable';
    const rate=v=>v>=1048576?(v/1048576).toFixed(1)+' MiB/s':v>=1024?(v/1024).toFixed(1)+' KiB/s':v>0&&v<1?'<1 B/s':Math.round(v)+' B/s';
    const ram=m?.ramTotal>0&&Number.isFinite(m.ramUsed)?100*m.ramUsed/m.ramTotal:null;
    for(const [key,value] of [['cpu',m?.cpu],['gpu',m?.gpu],['ram',ram]]){
        const bar=el(key+'Bar');
        bar.style.visibility=Number.isFinite(value)?'visible':'hidden';
        bar.value=value??0;
        el(key+'Val').textContent=m?(key==='ram'&&ram!==null?m.ramUsed.toFixed(1)+' / '+m.ramTotal.toFixed(1)+' GiB':pct(value)):'Sampling…';
    }
    const net=el('wifiVal');
    if (!m || !Array.isArray(m.network)) {net.textContent=m?'Unavailable':'Sampling…';return;}
    net.replaceChildren();
    if(!m.network.length){net.textContent='No active adapters';return;}
    for(const item of m.network){
        const row=document.createElement('div'),title=document.createElement('small');
        title.textContent=item.kind===item.name?item.name:item.kind+' · '+item.name;
        title.style.cssText='display:block;color:var(--sub);margin:4px 0;font-size:11px';
        const value=item.status==='unavailable'?'Counters unavailable':item.status==='sampling'?'Measuring…':
            item.down===0&&item.up===0?'Idle': '↓ '+rate(item.down)+'   ↑ '+rate(item.up);
        row.append(title,document.createTextNode(value));net.append(row);
    }
}
function paint(s){state=s;showUsage(s.usage);const running=s.process==='Running',paused=s.paused,mode=s.speaking?'Speaking':paused?'Mic paused':s.mode;el('orbstate').textContent=mode;el('orbsub').textContent=s.reply?s.reply:mode.toLowerCase()==='standby'?'Wake up · Exit · Make yourself ready · Baby':'Voice activity';el('process').textContent=el('service').textContent=s.process;el('dot').classList.toggle('off',!running);el('mic').textContent=running?(paused?'Paused':'Enabled'):'Inactive';el('input').textContent=s.input||'Awaiting microphone';el('micbtn').textContent=paused?'Resume mic':'Pause mic';el('micbtn').disabled=busy||!running;el('start').disabled=busy||s.process!=='Stopped';el('stop').disabled=busy||s.process==='Stopped';el('notice').textContent=s.notice||'';for(const name of ['light','fan']){let v=s.devices[name];el(name+'label').textContent=v==='unknown'?'Unconfirmed':v==='pending'?'Sending…':v==='failed'?'Unverified':v.toUpperCase()+' · last verified';for(const val of ['on','off']){const b=el(name+val);b.classList.toggle('active',v===val);b.setAttribute('aria-pressed',String(v===val));b.disabled=busy||!running||v==='pending'}}
let key=JSON.stringify(s.chat);if(key!==chatKey){chatKey=key;let box=el('entries');box.replaceChildren();if(!s.chat.length){const p=document.createElement('span');p.className='empty';p.textContent='Waiting for conversation';box.append(p)}for(const [who,words] of s.chat){let d=document.createElement('div');d.className='entry';let a=document.createElement('b'),b=document.createElement('span');a.textContent=who;b.textContent=words;d.append(a,b);box.append(d)}box.scrollTop=box.scrollHeight}if(!el('logs').hidden)el('logs').textContent=s.log.join('\n')}
const token=location.hash.slice(1);async function update(){const r=await fetch('/state',{headers:{'X-Yahuro':token},cache:'no-store'});if(!r.ok)throw Error('Dashboard connection failed');paint(await r.json())}
async function act(command){if(busy)return;busy=true;paint(state);try{const r=await fetch('/action',{method:'POST',headers:{'X-Yahuro':token,'Content-Type':'application/json'},body:JSON.stringify({command})});if(!r.ok)throw Error(await r.text());await update()}catch(e){state.notice=e.message}finally{busy=false;if(state.chat)paint(state)}}
el('start').onclick=()=>act('start');el('stop').onclick=()=>act('stop');el('micbtn').onclick=()=>act(state.paused?'resume':'pause');el('debug').onclick=()=>{el('logs').hidden=!el('logs').hidden;paint(state)};
async function poll(){try{await update()}catch{el('notice').textContent='Dashboard disconnected';document.querySelectorAll('button').forEach(b=>b.disabled=true)}setTimeout(poll,450)}
const cv=el('orb'),ctx=cv.getContext('2d'),tau=2*Math.PI;
function render(now){
  requestAnimationFrame(render);
  const speaking=state.speaking;
  if(document.hidden || now-last<(speaking?41:75)) return;
  const dt=Math.min(.12,(now-last)/1000);
  last=now;
  tick+=dt*(speaking?1.4:.38);
  orbitClock=(orbitClock+dt*(speaking?1:.55))%7.2;
  const w=cv.clientWidth,h=cv.clientHeight,dpr=Math.min(devicePixelRatio,1.65);
  if(!w||!h) return;
  if(cv.width!==Math.round(w*dpr)||cv.height!==Math.round(h*dpr)){
    cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr);
  }
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
  ctx.save();ctx.translate(w/2,h/2);
  const R=Math.min(w*.34,h*.37),t=tick;
  const pulse=speaking?.5+.5*Math.sin(4.2*t)*Math.cos(1.6*t):.12;
  function bloom(radius,stops){
    const g=ctx.createRadialGradient(0,0,0,0,0,radius);
    for(const [p,c] of stops) g.addColorStop(p,c);
    ctx.fillStyle=g;ctx.fillRect(-radius,-radius,2*radius,2*radius);
  }
  bloom(R*1.33,[[0,'#aa1948'],[.34,'#5c0c2bd9'],[.74,'#44091d70'],[1,'#26041200']]);
  // A rotating shell of sparks, with the back hemisphere in shadow.
  for(let i=0;i<1150;i++){
    const y=1-2*(i+.5)/1150,s=Math.sqrt(1-y*y),a=i*2.39996+t*.18;
    const z=s*Math.sin(a),r=R*(1.04+.11*Math.sin(i*43.2+t*.34));
    ctx.fillStyle=z>.55?'#ec678c':z>0?'#ad3759':'#6c243c';
    const size=(.7+.75*(.5+z*.5))*(R/130);
    ctx.fillRect(s*Math.cos(a)*r,y*r,size,size);
  }
  // Tilted filament loops weave through the luminous center.
  function loop(a,flat,r,color,width){
    ctx.beginPath();ctx.ellipse(0,0,r,r*flat,a,0,tau);
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
  }
  for(let i=0;i<20;i++)
    loop(i*2.4+t*.12,.18+.54*(.5+.5*Math.sin(i*7+t*.3)),R*(.54+.13*Math.sin(i*2.1)), '#b8385b99',.7);
  // Radial flares travel outward as the assistant speaks.
  for(let i=0;i<22;i++){
    const a=i*2.39996+.13*Math.sin(i+t*.32),c=Math.cos(a),s=Math.sin(a);
    const length=R*(.65+.52*(.5+.5*Math.sin(i*17.4+t*.8))+.09*pulse);
    const grad=ctx.createLinearGradient(0,0,c*length,s*length);
    grad.addColorStop(0,'#ff9aad');grad.addColorStop(.42,'#b42b54cc');grad.addColorStop(1,'#ac214400');
    ctx.strokeStyle=grad;ctx.lineWidth=(i%4===0?2:1)*R/120;
    ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(c*length,s*length);ctx.stroke();
  }
  const turn=Math.floor(orbitClock/1.2),p=Math.min(1,(orbitClock%1.2)/.92);
  for(let k=0;k<3;k++){
    const step=turn%3,slide=k<step?1:k===step?p*p*(3-2*p):0;
    const a=k*1.03-.53+(turn<3?slide:1-slide)*[.88,-.72,.98][k];
    const r=R*(.89+.045*k);
    loop(a,.34+.065*k,r,'#93193980',4*R/130);
    loop(a,.34+.065*k,r,'#db496d',1.5*R/130);
  }
  bloom(R*(.32+.055*pulse),[[0,'#ffe1dd'],[.3,'#ff9aa9'],[.47,'#f3587e'],[.63,'#bc254dc2'],[1,'#a81e4400']]);
  ctx.restore();
  el('clock').textContent=new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'});
}
requestAnimationFrame(render);if(location.protocol!=='file:')poll();
</script></html>
'''


VOICE_MODEL = "voYOUR_API_KEY.15"
MODEL_DIR = ENTRY.parent / ".yahuro-fast" / VOICE_MODEL
WAKE = {"wake up", "exit", "make yourself ready", "baby"}
PHRASES = {phrase: (device, setting)
           for device in ("light", "fan") for setting in ("on", "off")
           for phrase in (f"turn {setting} the {device}", f"turn {setting} {device}",
                          f"switch the {device} {setting}", f"{device} {setting}")}
# English-model pronunciations for short spoken confirmations, only after a prompt.
AFFIRM = {"yes", "yess", "yeah", "positive", "haan", "han", "hahn", "hmm", "hm", "hmmm", "mm hmm", "mhm"}
DECLINE = {"no", "nope", "negative", "cancel"}
CONFIRM_SECONDS = 18
NEGATIVE = [f"do not {phrase}" for phrase in PHRASES]


def prepare_standby():
    import importlib.util
    import tempfile
    import urllib.request
    import zipfile
    if importlib.util.find_spec("vosk") is None:
        subprocess.run([sys.executable, "-m", "pip", "install", "vosk"], check=True)
    if (MODEL_DIR / "am" / "final.mdl").is_file():
        return
    print("Downloading the 40 MB offline standby phrase model…", flush=True)
    MODEL_DIR.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=MODEL_DIR.parent) as tmp:
        archive = Path(tmp) / "model.zip"
        with urllib.request.urlopen("https://alphacephei.com/vosk/models/" + VOICE_MODEL + ".zip",
                                    timeout=90) as source, archive.open("wb") as target:
            import shutil
            shutil.copyfileobj(source, target)
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(tmp)
        candidate = Path(tmp) / VOICE_MODEL
        if not (candidate / "am" / "final.mdl").is_file():
            raise RuntimeError("Standby model download was incomplete.")
        candidate.rename(MODEL_DIR)


# Speech selects from fixed local inventory queries.
SPEC_FIELDS = {
    "laptop": ("Win32_ComputerSystem", "Manufacturer Model"),
    "processor": ("Win32_Processor", "Name NumberOfCores NumberOfLogicalProcessors"),
    "graphics": ("Win32_VideoController", "Name DriverVersion"),
    "memory": ("Win32_PhysicalMemory", "Manufacturer PartNumber Capacity ConfiguredClockSpeed"),
    "storage": ("Win32_DiskDrive", "Model Size"),
    "drive space": ('Win32_LogicalDisk -Filter "DriveType=3"', "DeviceID FreeSpace Size"),
    "Windows": ("Win32_OperatingSystem", "Caption OSArchitecture BuildNumber"),
    "motherboard": ("Win32_BaseBoard", "Manufacturer Product"),
    "BIOS": ("Win32_BIOS", "Manufacturer SMBIOSBIOSVersion"),
    "display": ("Win32_VideoController", "CurrentHorizontalResolution CurrentVerticalResolution CurrentRefreshRate"),
    "network": ('Win32_NetworkAdapter -Filter "PhysicalAdapter=True"', "Name"),
    "audio": ("Win32_SoundDevice", "Name"),
    "camera": ('Win32_PnPEntity -Filter "PNPClass=\'Camera\' OR PNPClass=\'Image\'"', "Name"),
    "battery": ("Win32_Battery", "Name EstimatedChargeRemaining"),
}
SPEC_TOPICS = {
    "drive space": r"free space|space left|disk space|drive space|storage left|free storage|space.*free",
    "processor": r"cpu|processor|cores?|threads?", "memory": r"ram|memory",
    "graphics": r"gpu|graphics|video card", "display": r"resolution|refresh rate|display|screen",
    "storage": r"storage|disks?|drives?|ssd", "motherboard": r"motherboard|baseboard",
    "BIOS": r"bios|firmware", "Windows": r"windows|operating system|os",
    "network": r"network|wi fi|wifi|ethernet", "audio": r"audio|sound",
    "camera": r"camera|webcam", "battery": r"battery", "laptop": r"laptop|computer|pc",
}
SPEC_LABELS = {
    "NumberOfCores": "cores", "NumberOfLogicalProcessors": "logical processors",
    "ConfiguredClockSpeed": "configured memory speed", "EstimatedChargeRemaining": "charge in percent",
    "CurrentHorizontalResolution": "width in pixels", "CurrentVerticalResolution": "height in pixels",
    "CurrentRefreshRate": "refresh rate in hertz", "SMBIOSBIOSVersion": "version",
}
_spec_cache = {}


def spec_report(topics):
    now = time.monotonic()
    missing = [k for k in topics if k not in _spec_cache or now - _spec_cache[k][0] >
               (10 if k in ("battery", "drive space") else 300)]
    if missing:
        script = ["[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)", "$r=@{}"]
        for k in missing:
            query, fields = SPEC_FIELDS[k]
            script.append(f"try {{ $r['{k}']=@(Get-CimInstance {query} -ErrorAction Stop | "
                          f"Select-Object {','.join(fields.split())}) }} catch {{}}")
        script.append("ConvertTo-Json -InputObject $r -Compress -Depth 4")
        encoded = base64.b64encode("\n".join(script).encode("utf-16le")).decode("ascii")
        try:
            result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                                     "-EncodedCommand", encoded], capture_output=True, check=True,
                                    encoding="utf-8-sig", timeout=16,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            data = json.loads(result.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            data = {}
        for k in missing:
            entries = []
            for row in data.get(k, []):
                parts = []
                for field in SPEC_FIELDS[k][1].split():
                    value = row.get(field)
                    if value is None or value == "":
                        continue
                    label = SPEC_LABELS.get(field, re.sub(r"(?<=[a-z])(?=[A-Z])", " ", field).lower())
                    if field in ("FreeSpace", "Size", "Capacity"):
                        value = f"{int(value) / 2**30:.1f} GiB"
                    parts.append(str(value).strip() if field in ("Name","Caption") else f"{label} {value}")
                if parts:
                    entries.append(", ".join(parts))
            if entries:
                _spec_cache[k] = (now, ". ".join(entries))
            else:
                _spec_cache.pop(k, None)
    return ". ".join(f"{k}: {_spec_cache.get(k, (0, 'unavailable'))[1]}" for k in topics) + ", sir."


def hardware_reply(text, readings):
    words = re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()
    words = re.sub(r"\b([cg]) p u\b", r"\1pu", words)
    words = re.sub(r"\br a m\b", "ram", words).removeprefix("and ").removesuffix(" please")
    if re.fullmatch(r"(?:(?:what are|show me|give me|tell me|list|read out) )?"
                    r"(?:(?:all|of|my|the|full|pc|system|hardware|laptop|computer) )*"
                    r"(?:specs|specifications|system information)", words):
        return spec_report(list(SPEC_FIELDS))
    system = re.fullmatch(
        r"(?:(?:what is|what s|whats|check|show me|tell me) )?(?:(?:my|the|current) )*"
        r"(?:system|pc|computer|laptop) (?:usage|uses|status|load)(?: right now)?", words)
    match = re.fullmatch(
        r"(?:(?:what about|how about|what is|what s|whats|how is|how s|check|show me|tell me) )?"
        r"(?:(?:my|the|current) )*(cpu|gpu|ram|memory)(?: and (?:my |the )?(cpu|gpu|ram|memory))?"
        r"(?: (?:current )?(?:status|usage|uses|load|utilization))?(?: right now)?", words)
    if not (system or match):
        inquiry = re.match(r"(?:what|which|how (?:many|much)|check|show|tell|list|give)\b", words)
        personal = re.search(r"\b(?:my|this laptop|this computer|this pc|do i have|am i using|is installed)\b", words)
        if inquiry and (personal or words.startswith(("check ", "what about ", "show me "))):
            topics = [k for k, pattern in SPEC_TOPICS.items() if re.search(r"\b(?:" + pattern + r")\b", words)]
            if len(topics) > 1 and "laptop" in topics:
                topics.remove("laptop")
            if "drive space" in topics and "storage" in topics:
                topics.remove("storage")
            if topics:
                return spec_report(topics)
        return None
    if words in ("what is ram", "what is memory"):
        return None
    stamp, cpu, gpu, used, total = readings[:]
    fresh = stamp > 0 and time.monotonic() - stamp <= 15
    clauses = []
    devices = ("cpu", "ram", "gpu") if system else dict.fromkeys(filter(None, match.groups()))
    for device in devices:
        if device in ("ram", "memory"):
            if fresh and 0 <= used <= total and total > 0:
                clauses.append(f"You're using {used:.1f} of {total:.1f} GiB of usable RAM")
            else:
                clauses.append("I don't have a current RAM reading")
            continue
        value = cpu if device == "cpu" else gpu
        name = "CPU usage" if device == "cpu" else "Your busiest GPU engine"
        if fresh and 0 <= value <= 100:
            clauses.append(f"{name} is at {value:.0f} percent")
        else:
            clauses.append(f"I don't have a current {device.upper()} reading")
    return ". ".join(clauses) + ", sir."


def load_awake_whisper():
    cache = ENTRY.parent / ".yahuro-fast"
    packages = cache / ("whisper-packages-" + sys.implementation.cache_tag)
    if packages.is_dir():
        sys.path.insert(0, str(packages))
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2,
                             download_root=str(cache / "whisper-models"), local_files_only=True)
    except Exception as exc:
        print(f"[Audio] Whisper base.en unavailable ({exc}). Using the original awake recognizer.", flush=True)
        return None
    print("[Audio] Awake recognizer: Whisper base.en (local)", flush=True)
    return model


def awake_transcript(model, audio):
    import numpy as np
    pcm = audio.get_raw_data(convert_width=2)
    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
    if samples.size < 2:
        return ""
    if audio.sample_rate != 16000:
        ratio = audio.sample_rate / 16000
        width = min(samples.size, round(ratio))
        if width > 1:
            samples = np.convolve(samples, np.ones(width, np.float32) / width, mode="same")
        samples = np.interp(np.arange(0, len(samples) - 1, ratio),
                            np.arange(len(samples)), samples).astype(np.float32)
    segments, _ = model.transcribe(samples, language="en", beam_size=3,
                                   condition_on_previous_text=False)
    return " ".join(segment.text.strip() for segment in segments).lower().strip(" .!?,")


def install_standby(tree, module, emit, readings, awake_model=None):
    """Gate the normal microphone at recognition time, before transcripts reach print or chat."""
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    listen = functions.get("listen")
    if listen is None:
        raise RuntimeError("Cannot enable standby filtering: listen() was not found.")
    calls = [n for n in ast.walk(listen) if isinstance(n, ast.Call)
             and ast.unparse(n.func) == "recognizer.recognize_google"]
    if len(calls) != 1:
        raise RuntimeError("Cannot enable standby filtering: unexpected main microphone code.")
    call = calls[0]
    call.args.insert(0, call.func)
    call.func = ast.Name(id="_dashboard_recognize", ctx=ast.Load())
    model = None
    pending = None
    grammars = {}

    def grammar_for(include_replies):
        if include_replies not in grammars:
            phrases = WAKE | set(PHRASES) | set(NEGATIVE) | {"[unk]"}
            if include_replies:
                phrases |= AFFIRM | DECLINE
            vocabulary = {word for phrase in phrases for word in phrase.split()}
            known = {word for word in vocabulary if model.vosk_model_find_word(word) >= 0}
            grammars[include_replies] = json.dumps(sorted(
                phrase for phrase in phrases if all(word in known for word in phrase.split())
            ))
        return grammars[include_replies]

    # Use the already-open Windows default mic throughout the reply window.
    # A soft, one-syllable answer can be shorter than listen()'s speech-start gate.
    input_calls = [n for n in ast.walk(listen) if isinstance(n, ast.Call)
                   and ast.unparse(n.func) == "recognizer.listen"]
    if len(input_calls) != 1:
        raise RuntimeError("Unexpected microphone capture code in listen().")
    capture = input_calls[0]
    capture.args.insert(0, capture.func)
    capture.func = ast.Name(id="_dashboard_capture", ctx=ast.Load())

    class ConfirmedReply(str):
        pass

    def capture_reply(original, source, *args, **kwargs):
        nonlocal pending
        if not getattr(module, "standby", False):
            pending = None
        if not pending:
            return original(source, *args, **kwargs)
        import vosk
        command, deadline = pending
        decoder = vosk.KaldiRecognizer(model, source.SAMPLE_RATE, grammar_for(True))
        decoder.SetWords(True)
        emit("reply", f"{command[0].title()} {command[1]} · Listening for yes or no")
        def parse(raw):
            words = json.loads(raw).get("result", [])
            if not words:
                return ""
            tokens = [w["word"] for w in words]
            phrase = " ".join(tokens)
            # Reject a possible veto even when recognition is uncertain.
            if any(token in DECLINE or token == "not" for token in tokens):
                return "no"
            if all(0.88 <= w.get("conf", 0) <= 1 for w in words):
                if phrase in AFFIRM:
                    return "yes"
                if phrase in PHRASES:
                    # Route a changed request back through the gate for a fresh prompt.
                    return phrase
                if phrase in WAKE:
                    return "wake up"
            # A partial correction must not leave the previous command armed.
            if phrase in WAKE or any(t in DEVICES or t in ("on", "off") for t in tokens):
                return "no"
            return ""
        try:
            while time.monotonic() < deadline:
                if module.gui_bridge.paused or not module.gui_bridge.commands.empty():
                    pending = None
                    raise module.sr.WaitTimeoutError()
                block = source.stream.read(source.CHUNK)
                if not block:
                    raise OSError("Microphone stream ended during confirmation.")
                if decoder.AcceptWaveform(block):
                    reply = parse(decoder.Result())
                    if reply:
                        # A manual command may have arrived during a blocking read.
                        if (module.gui_bridge.paused or not module.gui_bridge.commands.empty()
                                or not getattr(module, "standby", False)
                                or time.monotonic() >= deadline):
                            raise module.sr.WaitTimeoutError()
                        return ConfirmedReply(reply)
                    emit("reply", "Reply unclear · say yes, positive, or no")
            pending = None
            emit("notice", "No clear confirmation. Device command expired.")
            raise module.sr.WaitTimeoutError()
        finally:
            emit("reply", "")

    def safe_capture(*args, **kwargs):
        nonlocal pending
        try:
            return capture_reply(*args, **kwargs)
        except Exception:
            pending = None
            raise

    module._dashboard_capture = safe_capture

    def recognize(original, audio, *args, **kwargs):
        if isinstance(audio, ConfirmedReply):
            return str(audio)
        if not getattr(module, "standby", False):
            if awake_model is None:
                return original(audio, *args, **kwargs)
            started = time.monotonic()
            text = awake_transcript(awake_model, audio)
            print(f"[Whisper] {text!r} in {time.monotonic()-started:.2f}s decode", flush=True)
            if text in ("", "you"):
                raise module.sr.UnknownValueError()
            if re.fullmatch(r"in the (?:off|on)[ -]light", text):
                module.speak("Please repeat the light command, sir.")
                raise module.sr.UnknownValueError()
            return "turn off light" if text == "turn the off light" else text
        import vosk
        nonlocal model
        if model is None:
            vosk.SetLogLevel(-1)
            model = vosk.Model(str(MODEL_DIR))
        awaiting = pending is not None and time.monotonic() <= pending[1]
        replies = (AFFIRM | DECLINE) if awaiting else set()
        decoder = vosk.KaldiRecognizer(model, 16000, grammar_for(awaiting))
        decoder.SetWords(True)
        pcm = audio.get_raw_data(convert_rate=16000, convert_width=2)
        parts = []
        for i in range(0, len(pcm), 8000):
            if decoder.AcceptWaveform(pcm[i:i+8000]):
                parts.extend(json.loads(decoder.Result()).get("result", []))
        parts.extend(json.loads(decoder.FinalResult()).get("result", []))
        text = " ".join(word["word"] for word in parts)
        if (text not in WAKE and text not in PHRASES and text not in replies) or any(w.get("conf",0)<0.88 for w in parts):
            raise module.sr.UnknownValueError()
        if awaiting and text in AFFIRM:
            return "yes"
        if awaiting and text in DECLINE:
            return "no"
        return text

    selecting_device = threading.Event()

    def choose_device(setting):
        nonlocal model

        def interrupted():
            return (module.gui_bridge.paused or getattr(module, "standby", False)
                    or not module.gui_bridge.commands.empty())

        if interrupted():
            return ""
        selecting_device.set()
        try:
            import vosk
            if model is None:
                vosk.SetLogLevel(-1)
                model = vosk.Model(str(MODEL_DIR))
            choices = {phrase: device for device in ("light", "fan")
                       for phrase in (device, f"the {device}", f"{device} please",
                                      f"the {device} please", f"turn {setting} the {device}",
                                      f"turn {setting} {device}")}
            # Keep device names out of the spoken prompt to reduce speaker echo.
            if interrupted():
                return ""
            module.speak(f"Which device should I turn {setting}, sir?")
            if interrupted():
                return ""
            with module.sr.Microphone() as source:
                grammar = json.dumps([*choices, "cancel", "no", "[unk]"])
                decoder = vosk.KaldiRecognizer(model, source.SAMPLE_RATE, grammar)
                decoder.SetWords(True)
                emit("reply", "Say light, fan, or cancel")
                print("[Audio] Ready for device: light, fan, or cancel", flush=True)
                deadline = time.monotonic() + CONFIRM_SECONDS
                while time.monotonic() < deadline:
                    if interrupted():
                        return ""
                    block = source.stream.read(source.CHUNK)
                    if interrupted():
                        return ""
                    if time.monotonic() >= deadline:
                        phrase = ""
                        break
                    if not block:
                        raise OSError("Microphone stream ended.")
                    if not decoder.AcceptWaveform(block):
                        continue
                    words = json.loads(decoder.Result()).get("result", [])
                    if not words or any(w.get("conf", 0) < .88 for w in words):
                        continue
                    phrase = " ".join(w["word"] for w in words)
                    if phrase in choices or phrase in ("cancel", "no"):
                        break
                else:
                    phrase = ""
            # Decoding and closing the stream may also block.
            if interrupted():
                return ""
            if time.monotonic() >= deadline:
                phrase = ""
            if phrase in choices:
                print(f"You: {phrase}", flush=True)
                return f"turn {setting} the {choices[phrase]}"
            if phrase:
                print(f"You: {phrase}", flush=True)
                module.speak("Cancelled, sir.")
            else:
                module.speak("I missed the device, sir. Please say the full command.")
        except Exception as exc:
            if interrupted():
                return ""
            emit("error", f"Device reply microphone or recognizer: {exc}")
            module.speak("I couldn't capture the device name, sir. Please say the full command.")
        finally:
            selecting_device.clear()
            emit("reply", "")
        return ""

    def gate(fn):
        def guarded(*args, **kwargs):
            nonlocal pending
            if pending is not None and time.monotonic() > pending[1]:
                pending = None
                emit("notice", "Confirmation expired. Say the device command again.")
            text = fn(*args, **kwargs)
            if not getattr(module, "standby", False):
                pending = None
                words = re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()
                if re.fullmatch(r"(?:please )?(?:standby mode|stand by mode|stand by one|10 by mode|ten by mode)(?: please)?", words):
                    return "standby mode"
                partial = re.fullmatch(r"(?:please )?(?:turn|switch) (on|off)(?: please)?", words)
                if partial:
                    return choose_device(partial[1])
                reply = hardware_reply(text, readings)
                if reply:
                    module.speak(reply)
                    return ""
                return text
            if module.gui_bridge.paused or (pending and not module.gui_bridge.commands.empty()):
                pending = None
                return ""
            # Normalize only within the restricted standby command vocabulary.
            text = " ".join(str(text or "").strip().strip(" .!?,").lower().split())
            if text in WAKE:
                pending = None
                return "wake up"
            if pending is not None and time.monotonic() > pending[1]:
                pending = None
            if pending and text and text not in AFFIRM and text not in DECLINE and text not in PHRASES:
                pending = None
                emit("notice", "Confirmation cancelled. Say the device command again.")
                return ""
            if text in DECLINE and pending:
                pending = None
                module.speak("Cancelled, sir.")
            elif text in AFFIRM and pending:
                (device, setting), _ = pending
                pending = None
                try:
                    ok = module.room.control(device, setting)
                except Exception:
                    ok = False
                emit("room", (device, setting if ok else "failed"))
                module.speak(f"{device.title()} {setting}, sir." if ok else "Device state unverified, sir.")
            elif text in PHRASES:
                command = PHRASES[text]
                pending = None
                device, setting = command
                module.speak(f"Should I turn {setting} the {device}, sir?")
                pending = (command, time.monotonic()+CONFIRM_SECONDS)
            return ""
        return guarded

    def awake_only(fn):
        def guarded(*args, **kwargs):
            if not getattr(module, "standby", False) and not selecting_device.is_set():
                return fn(*args, **kwargs)
        return guarded

    module._dashboard_recognize = recognize
    module._dashboard_gate = gate
    module._dashboard_awake = awake_only
    listen.decorator_list.insert(0, ast.Name(id="_dashboard_gate", ctx=ast.Load()))
    for name in ("barge_in_listener", "greet_on_motion"):
        if name in functions:
            functions[name].decorator_list.insert(0, ast.Name(id="_dashboard_awake", ctx=ast.Load()))


def dispatch_room(module, request, emit):
    # The deadline travels with each request through the local process pipe.
    command, deadline = request
    device, setting = command.split()
    try:
        ok = time.monotonic() < deadline and module.room.control(device, setting)
    except Exception:
        ok = False
    emit("manual_result", (device, setting if ok else "failed", deadline))


def backend(pipe, entry, readings):
    lock = threading.Lock()
    def emit(event, value):
        with lock:
            pipe.send((event, value))

    module = types.ModuleType("__main__")

    class Output(io.TextIOBase):
        local = threading.local()
        def write(self, text):
            lines = (getattr(self.local, "tail", "") + text).split("\n")
            self.local.tail = lines.pop()
            for line in lines:
                if line.strip():
                    if getattr(self.local, "manual", False) and line.strip().startswith("[ESP32] Verified:"):
                        # A manual verification also arrives as a correlated result.
                        emit("manual_log", line.strip())
                    else:
                        emit("backend_line", (line.strip(), getattr(module, "standby", None)))
            return len(text)

    output = Output()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        try:
            prepare_standby()
            with tokenize.open(entry) as source:
                tree = ast.parse(source.read(), filename=str(entry))
            fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "speak")
            fn.decorator_list.insert(0, ast.Name(id="_orb_speech", ctx=ast.Load()))
            def speech(fn):
                def tracked(*args, **kwargs):
                    emit("voice", 1)
                    try:
                        return fn(*args, **kwargs)
                    finally:
                        emit("voice", -1)
                return tracked

            module.__file__ = str(entry)
            module._orb_speech = speech
            install_standby(tree, module, emit, readings, load_awake_whisper())

            def watch_microphone():
                previous = None
                while True:
                    bridge = getattr(module, "gui_bridge", None)
                    value = getattr(bridge, "paused", None)
                    if value is not None and bool(value) != previous:
                        previous = bool(value)
                        emit("mic", previous)
                    time.sleep(0.4)
            threading.Thread(target=watch_microphone, daemon=True).start()

            def controls():
                while True:
                    try:
                        command = pipe.recv()
                    except (EOFError, OSError):
                        return
                    try:
                        if isinstance(command, tuple) and command[0] in ROOM:
                            output.local.manual = True
                            try:
                                dispatch_room(module, command, emit)
                            finally:
                                output.local.manual = False
                        elif command in ("pause", "resume"):
                            module.gui_bridge.paused = command == "pause"
                            emit("mic", module.gui_bridge.paused)
                    except Exception as exc:
                        emit("error", str(exc))
            threading.Thread(target=controls, daemon=True).start()
            sys.path.insert(0, str(entry.parent))
            sys.argv = [str(entry)]
            sys.modules["__main__"] = module
            exec(compile(ast.fix_missing_locations(tree), str(entry), "exec"), module.__dict__)
        except (Exception, SystemExit):
            emit("error", traceback.format_exc())
        finally:
            pipe.close()


class Console:
    def __init__(self):
        self.lock = threading.RLock()
        self.readings = mp.Array("d", [0, -1, -1, -1, -1])
        self.proc = self.pipe = None
        self.epoch = self.voices = 0
        self.deadlines = {}
        self.chat_revision = 0
        self.state = dict(process="Stopped", mode="Stopped", paused=False, speaking=False,
                          devices=dict(light="unknown", fan="unknown"), input="", notice="", chat=[], log=[])

    def reset(self, process):
        self.deadlines.clear()
        self.voices = 0
        self.state.update(reply="",process=process, mode=process, paused=False, speaking=False, input="",
                          devices=dict(light="unknown", fan="unknown"))

    def start(self):
        if self.proc and self.proc.is_alive():
            return
        self.epoch += 1
        generation = self.epoch
        parent, child = mp.Pipe()
        process = mp.Process(target=backend, args=(child, ENTRY, self.readings))
        process.start()
        child.close()
        self.proc, self.pipe = process, parent
        self.reset("Starting")
        self.state["notice"] = ""
        def reader():
            try:
                while True:
                    event, value = parent.recv()
                    with self.lock:
                        if generation != self.epoch:
                            return
                        # Voice observations cannot acknowledge a dashboard click.
                        self.event("room_observed" if event == "room" else event, value)
            except (EOFError, OSError):
                pass
            finally:
                with self.lock:
                    if generation == self.epoch:
                        self.reset("Stopped")
                parent.close()
        threading.Thread(target=reader,daemon=True).start()

    def stop(self):
        self.epoch += 1
        if self.proc and self.proc.is_alive():
            self.proc.terminate()
            self.proc.join(1)
            if self.proc.is_alive():
                self.proc.kill()
                self.proc.join(1)
        if self.pipe:
            self.pipe.close()
        self.proc = self.pipe = None
        self.reset("Stopped")
        self.state["notice"] = "Assistant stopped."

    def action(self, cmd):
        with self.lock:
            if cmd == "start":
                self.start()
            elif cmd == "stop":
                self.stop()
            elif self.state["process"] != "Running":
                raise ValueError("Wait for the assistant to start.")
            elif cmd in ROOM or cmd in ("pause","resume"):
                if cmd in ROOM:
                    device = cmd.split()[0]
                    if self.state["devices"][device] == "pending":
                        raise ValueError("Waiting for device confirmation.")
                    deadline = time.monotonic() + 12
                    self.pipe.send((cmd, deadline))
                    self.state["devices"][device] = "pending"
                    self.deadlines[device] = deadline
                else:
                    self.pipe.send(cmd)
            else:
                raise ValueError("Unknown control.")

    def event(self, event, value):
        s = self.state
        if event == "backend_line":
            # The main loop can clear standby without printing a new [STATE] line.
            # Take the flag at the moment of output, before filtering this transcript.
            line, standby = value
            if standby is True:
                s["mode"] = "Standby"
            elif standby is False and s["mode"] == "Standby":
                s["mode"] = "Listening"
            event, value = "line", line
        if event == "voice":
            self.voices = max(0,self.voices+value)
            s["speaking"] = bool(self.voices)
        elif event == "mic":
            s["paused"] = bool(value)
        elif event == "manual_log":
            s["log"].append(value)
        elif event == "manual_result":
            dev, setting, deadline = value
            if self.deadlines.get(dev) == deadline:
                self.event("room", (dev, setting if time.monotonic() < deadline else "failed"))
        elif event == "room_observed":
            if value[0] not in self.deadlines:
                self.event("room", value)
        elif event == "room":
            dev, setting = value
            s["devices"][dev] = setting
            self.deadlines.pop(dev,None)
            s["notice"] = dev.title()+(" · command unverified" if setting=="failed" else " · "+setting.upper()+" verified")
        elif event == "reply":
            s["reply"] = value
        elif event == "notice":
            s["notice"] = value
        elif event == "error":
            message = str(value or "").strip()
            s["notice"] = message.splitlines()[-1] if message else "Backend reported an unspecified error."
            s["log"].append(message or s["notice"])
        elif event == "line":
            if s["mode"].lower() == "standby" and value.startswith(("You:", "[Barge-in heard]")):
                utterance = value.partition(":")[2].strip().lower()
                if utterance not in WAKE and utterance not in PHRASES and utterance not in {"yes", "no"}:
                    return
            if value == "Yahuro is listening...":
                return
            s["log"].append(value)
            if value.startswith("[STATE] "):
                s.update(process="Running",mode=value[8:].strip().title())
            if value.startswith("[Audio] Windows default input:"):
                s["input"] = value.partition(":")[2].strip()
            verified = re.fullmatch(r"\[ESP32\] Verified: (LIGHT|FAN) (ON|OFF)",value)
            if verified:
                self.event("room_observed",[x.lower() for x in verified.groups()])
            if value.startswith(("You:", "Yahuro:")):
                who, _, words = value.partition(":")
                s["chat"].append((who,words.strip()))
                del s["chat"][:-60]
                self.chat_revision += 1
        del s["log"][:-180]

    def snapshot(self, compact=False, known_chat=None):
        with self.lock:
            for device,deadline in list(self.deadlines.items()):
                if time.monotonic() >= deadline:
                    self.event("room",(device,"failed"))
            snapshot = self.state.copy()
            if compact:
                snapshot.pop("log", None)
                snapshot["chatRevision"] = str(self.chat_revision)
                if known_chat == snapshot["chatRevision"]:
                    snapshot.pop("chat", None)
            if time.monotonic() - getattr(self, "usage_time", time.monotonic()) > 15:
                snapshot["usage"] = {}
            return json.dumps(snapshot).encode()


WINDOWS_SAMPLER = r'''$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$previous = @{}
$timer = [Diagnostics.Stopwatch]::StartNew()
while ($true) {
    $m = @{cpu=$null; ramUsed=$null; ramTotal=$null; gpu=$null; network=$null}
    try {
        $cpu = Get-CimInstance Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'"
        if ($null -ne $cpu.PercentProcessorTime) { $m.cpu = [int]$cpu.PercentProcessorTime }
    } catch {}
    try {
        $os = Get-CimInstance Win32_OperatingSystem -Property TotalVisibleMemorySize,FreePhysicalMemory
        $m.ramTotal = [double]$os.TotalVisibleMemorySize / 1MB
        $m.ramUsed = $m.ramTotal - [double]$os.FreePhysicalMemory / 1MB
    } catch {}
    try {
        $engines = @{}
        foreach ($row in (Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -Property Name,UtilizationPercentage)) {
            if ($row.Name -match '^pid_[0-9]+_(luid_.+)$') {
                $engines[$Matches[1]] += [double]$row.UtilizationPercentage
            }
        }
        if ($engines.Count) { $m.gpu = [math]::Min(100, ($engines.Values | Measure-Object -Maximum).Maximum) }
    } catch {}
    try {
        $native = @{}
        try {
            foreach ($adapter in (Get-NetAdapterStatistics -Name '*' -IncludeHidden)) {
                $native[$adapter.Name] = $adapter
            }
        } catch {}
        $now = $timer.Elapsed.TotalSeconds
        $next = @{}
        $rows = @()
        foreach ($nic in [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
            if ($nic.OperationalStatus -ne 'Up') { continue }
            if ($nic.Description -match 'Wi-Fi Direct') { $kind = 'Hotspot / Wi-Fi Direct' }
            elseif ($nic.NetworkInterfaceType -eq 'Wireless80211') { $kind = 'Wi-Fi' }
            elseif ($nic.NetworkInterfaceType -in @('Ethernet','GigabitEthernet','FastEthernetFx','FastEthernetT')) { $kind = 'Ethernet' }
            else { continue }
            $row = @{kind=$kind; name=$nic.Name; status='unavailable'; down=$null; up=$null}
            try {
                $stat = $native[$nic.Name]
                if ($null -ne $stat.ReceivedBytes -and $null -ne $stat.SentBytes) {
                    $rx = [double]$stat.ReceivedBytes
                    $tx = [double]$stat.SentBytes
                    $provider = 'native'
                } else {
                    $stat = $nic.GetIPStatistics()
                    $rx = [double]$stat.BytesReceived
                    $tx = [double]$stat.BytesSent
                    $provider = 'dotnet'
                }
                $key = "$($nic.Id):$provider"
                $old = $previous[$key]
                $next[$key] = @($rx,$tx,$now)
                $row.status = 'sampling'
                if ($null -ne $old -and $now -gt $old[2] -and $rx -ge $old[0] -and $tx -ge $old[1]) {
                    $row.down = ($rx - $old[0]) / ($now - $old[2])
                    $row.up = ($tx - $old[1]) / ($now - $old[2])
                    $row.status = 'active'
                }
            } catch {}
            $rows += $row
        }
        $m.network = $rows
        $previous = $next
    } catch { $previous=@{} }
    [Console]::WriteLine(($m | ConvertTo-Json -Compress))
    Start-Sleep -Seconds 3
}
'''

def start_metrics(app):
    def publish(sample):
        with app.lock:
            app.state["usage"] = sample
            app.usage_time = time.monotonic()
            values = [sample.get(key) for key in ("cpu", "gpu", "ramUsed", "ramTotal")]
            app.readings[:] = [app.usage_time] + [
                v if type(v) in (float, int) and v >= 0 else -1 for v in values
            ]
    if sys.platform != "win32":
        publish({})
        return None
    # Keep the built-in sampler for installations without the optional bindings.
    try:
        import yahuro_metrics
        return yahuro_metrics.start(publish)
    except (ImportError, OSError, RuntimeError):
        pass
    command = base64.b64encode(WINDOWS_SAMPLER.encode("utf-16le")).decode("ascii")
    try:
        proc = subprocess.Popen(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive",
                                 "-EncodedCommand", command], stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
    except OSError:
        publish({})
        return None
    def read_samples():
        try:
            for line in proc.stdout:
                try:
                    sample = json.loads(line)
                    if isinstance(sample, dict):
                        publish(sample)
                except ValueError:
                    continue
        finally:
            proc.stdout.close()
            publish({})
    threading.Thread(target=read_samples, daemon=True).start()
    return proc


def load_desktop():
    import importlib
    try:
        return importlib.import_module("webview")
    except ModuleNotFoundError as exc:
        if exc.name != "webview":
            raise SystemExit(f"Cannot load Yahuro's desktop component: {exc}") from exc
    print("Installing pywebview for the Yahuro desktop window...", flush=True)
    command = [sys.executable, "-m", "pip", "install", "pywebview"]
    try:
        subprocess.run(command, check=True)
        importlib.invalidate_caches()
        return importlib.import_module("webview")
    except (ImportError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Desktop setup failed for {sys.executable}: {exc}") from exc


def show_desktop(server, url, webview):
    webview.create_window("Yahuro", url, width=1100, height=720, min_size=(600, 440),
                          background_color="#080407")
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        webview.start(gui="edgechromium")
    finally:
        server.shutdown()
        worker.join()


def main():
    if not ENTRY.is_file():
        raise SystemExit("Start from the Yahuro folder containing yahuro.py.")
    launched = time.monotonic()
    desktop = load_desktop() if sys.platform == "win32" else None
    app = Console()
    app.reset("Starting")
    token = secrets.token_urlsafe(32)
    sampler = None
    launch_pending = True

    def start_services():
        nonlocal sampler, launch_pending
        with app.lock:
            if not launch_pending:
                return
            launch_pending = False
            elapsed = time.monotonic() - launched
            app.event("line", f"[Startup] Dashboard connected after {elapsed:.2f}s")
            try:
                app.start()
            except Exception as exc:
                app.reset("Stopped")
                app.event("error", f"Assistant startup failed: {exc}")
            sampler = start_metrics(app)

    try:
        page = ENTRY.with_name("yahuro_console.html").read_bytes()
        if not page.rstrip().endswith(b"</html>"):
            raise ValueError("Incomplete dashboard template")
    except (OSError, ValueError):
        page = HTML.encode()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,status,data,kind):
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            with contextlib.suppress(ConnectionError): self.wfile.write(data)
        def allowed(self):
            return secrets.compare_digest(self.headers.get("X-Yahuro",""),token)
        def do_GET(self):
            if self.path == "/":
                self.reply(200,page,"text/html; charset=utf-8")
            elif self.path in ("/state", "/state?compact=1") and self.allowed():
                data = app.snapshot(compact=self.path.endswith("?compact=1"),
                                    known_chat=self.headers.get("X-Yahuro-Chat"))
                self.reply(200,data,"application/json")
                start_services()
            else: self.send_error(404)
        def do_POST(self):
            if self.path != "/action" or not self.allowed():
                self.send_error(403)
                return
            try:
                size = int(self.headers.get("Content-Length",0))
                if not 0 < size < 256: raise ValueError("Invalid request")
                cmd = json.loads(self.rfile.read(size))["command"]
                app.action(cmd)
            except (ValueError,TypeError,KeyError,OSError) as exc:
                self.reply(409,str(exc).encode(),"text/plain")
                return
            self.reply(200,b"{}","application/json")
    server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
    url = f"http://127.0.0.1:{server.server_port}/#{token}"
    if sys.platform != "win32":
        print("Yahuro dashboard:",url,flush=True)
    print("Close the Yahuro window to end the session." if sys.platform == "win32" else
          "Keep this terminal open. Ctrl+C closes the dashboard and assistant.")
    try:
        if sys.platform == "win32":
            show_desktop(server, url, desktop)
        else:
            webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with app.lock:
            launch_pending = False
        if callable(sampler):
            sampler()
        elif sampler and sampler.poll() is None:
            sampler.kill()
            sampler.wait()
        server.server_close()
        app.action("stop")


if __name__=="__main__":
    mp.freeze_support()
    if sys.platform == "win32" and sys.stderr is None:
        import ctypes
        try:
            with (ENTRY.parent / "yahuro-startup.log").open("w", encoding="utf-8", buffering=1) as log:
                with contextlib.redirect_stderr(log), contextlib.redirect_stdout(log):
                    try:
                        main()
                    except (Exception, SystemExit):
                        traceback.print_exc()
                        raise
        except (Exception, SystemExit) as exc:
            ctypes.windll.user32.MessageBoxW(0, str(exc), "Yahuro could not start", 16)
            sys.exit(1)
    else:
        main()
