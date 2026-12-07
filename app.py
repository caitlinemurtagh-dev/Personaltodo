import os, sqlite3, secrets, io, textwrap
from datetime import date
from flask import Flask, request, jsonify, Response, send_file, render_template_string
from PIL import Image, ImageDraw, ImageFont
app=Flask(__name__)
def db():
    c=sqlite3.connect(os.environ.get('DB_PATH','/data/tasks.db'))
    c.row_factory=sqlite3.Row
    c.execute('CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, text TEXT NOT NULL)')
    cols={r[1] for r in c.execute('PRAGMA table_info(tasks)')}
    if 'priority' not in cols: c.execute("ALTER TABLE tasks ADD COLUMN priority TEXT NOT NULL DEFAULT 'medium'")
    if 'due' not in cols: c.execute("ALTER TABLE tasks ADD COLUMN due TEXT NOT NULL DEFAULT ''")
    c.commit()
    return c
@app.before_request
def auth():
    if request.path=='/health': return
    key=os.environ.get('APP_PASSWORD','')
    a=request.authorization
    supplied=request.headers.get('X-API-Key','') or (a.password if a else '')
    if not key or not secrets.compare_digest(supplied,key):
        return Response('Authentication required',401,{'WWW-Authenticate':'Basic realm="Personal To Do"'})
@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    return r
@app.get('/health')
def health(): return 'ok'
def tasks():
    with db() as c: return [dict(x) for x in c.execute("SELECT * FROM tasks ORDER BY CASE priority WHEN 'urgent' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, CASE WHEN due='' THEN 1 ELSE 0 END, due, id")]
@app.route('/api/tasks',methods=['GET','POST'])
def api():
    if request.method=='POST':
        t=str((request.get_json(silent=True) or {}).get('text','')).strip()
        if not t or len(t)>500: return jsonify(error='Enter 1–500 characters'),400
        data=request.get_json(silent=True) or {}
        p=data.get('priority','medium'); due=data.get('due','') or ''
        if p not in ('urgent','medium','low'): return jsonify(error='Invalid priority'),400
        try:
            if due: due=date.fromisoformat(due).isoformat()
        except (ValueError,TypeError): return jsonify(error='Invalid due date'),400
        with db() as c: c.execute('INSERT INTO tasks(text,priority,due) VALUES (?,?,?)',(t,p,due))
    return jsonify(tasks())
@app.delete('/api/tasks/<int:id>')
def complete(id):
    with db() as c: c.execute('DELETE FROM tasks WHERE id=?',(id,))
    return jsonify(tasks())
@app.get('/wallpaper.png')
def wallpaper():
    ts=tasks()
    im=Image.new('RGB',(1290,2796),'#1C1C1E')
    d=ImageDraw.Draw(im)
    def font(n,b=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
    d.text((120,850),'TO DO',font=font(90,True),fill='#F5F5F0')
    d.text((120,970),f'{len(ts)} outstanding '+('task' if len(ts)==1 else 'tasks'),font=font(43),fill='#A1A1AA')
    d.line((120,1060,1170,1060),fill='#52525B',width=3)
    y=1120
    for i,t in enumerate(ts):
        lines=textwrap.wrap(t['text'],width=34) or ['']
        if y+len(lines)*64>2280:
            d.text((120,y),f'+ {len(ts)-i} more in app',font=font(38),fill='#A1A1AA');break
        d.rounded_rectangle((120,y+9,161,y+50),radius=6,outline={'urgent':'#E99A96','medium':'#D9B575','low':'#91B9A5'}[t['priority']],width=3)
        for line in lines:
            d.text((195,y),line,font=font(48),fill='#F5F5F0');y+=64
        if t['due'] and y+48<2280:
            d.text((195,y),'Due '+t['due'],font=font(32),fill='#A1A1AA');y+=48
        y+=30
    if not ts: d.text((120,y),"You're all caught up!",font=font(48),fill='#F5F5F0')
    out=io.BytesIO();im.save(out,format='PNG');out.seek(0)
    return send_file(out,mimetype='image/png')
@app.get('/')
def home():
    return render_template_string("""<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><title>Personal | Tasks</title><style>
*{box-sizing:border-box}body{background:#17181b;color:#f5f5f0;font:15px -apple-system,BlinkMacSystemFont,system-ui,sans-serif;margin:0}main{max-width:650px;margin:auto;padding:48px 22px 80px}header{display:flex;justify-content:space-between;align-items:center}.eyebrow{font-size:11px;letter-spacing:2px;color:#a5a6ad;text-transform:uppercase}h1{font-size:36px;letter-spacing:-1.6px;margin:8px 0}p{color:#a5a6ad;margin:5px 0 24px}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:24px 0}.stat{border:1px solid #34353b;border-radius:12px;padding:14px;background:#202126}.stat strong{display:block;font-size:27px;margin-top:8px}.urgent{--accent:#e99a96}.medium{--accent:#d9b575}.low{--accent:#91b9a5}.stat span{color:var(--accent);font-size:12px}form{background:#222329;border:1px solid #36373d;border-radius:16px;padding:18px;margin:24px 0}label{display:block;font-size:12px;color:#b9bac0;margin-bottom:7px}input,select,button{font:inherit}input,select{color:#f5f5f0;background:#191a1e;border:1px solid #414249;border-radius:8px;padding:12px;width:100%;min-width:0;color-scheme:dark}input{font-size:16px}.fields{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0}button{cursor:pointer;border:0;border-radius:8px;background:#e8e9e4;color:#191a1e;padding:12px;font-weight:600}form button{width:100%}section{margin-top:30px}h2{font-size:13px;letter-spacing:.8px;text-transform:uppercase;color:var(--accent);display:flex;align-items:center;gap:8px}h2:before{content:'';width:7px;height:7px;background:var(--accent);border-radius:50%}ul{list-style:none;padding:0;margin:0;border:1px solid #34353b;border-radius:12px;overflow:hidden}li{display:flex;gap:14px;align-items:flex-start;background:#202126;padding:17px;overflow-wrap:anywhere}li+li{border-top:1px solid #34353b}li button{background:transparent;border:1.5px solid var(--accent);width:22px;height:22px;flex-shrink:0;padding:0;border-radius:6px}li small{display:block;color:#a5a6ad;margin-top:6px}.overdue{color:#e99a96}a{color:#bfc1c8;text-decoration:none;font-size:13px}footer{margin-top:36px;border-top:1px solid #34353b;padding-top:20px}#error{color:#e99a96}.empty{padding:25px;color:#a5a6ad;text-align:center;border:1px dashed #414249;border-radius:12px}
</style></head><body><main><header><div class="eyebrow">Personal workspace</div><a href="/wallpaper.png">Wallpaper ↗</a></header><h1>My tasks</h1><p id="count"></p><div class="stats"><div class="stat urgent"><span>Urgent</span><strong id="urgent">0</strong></div><div class="stat medium"><span>Medium</span><strong id="medium">0</strong></div><div class="stat low"><span>Low</span><strong id="low">0</strong></div></div><form id="form"><label for="task">New task</label><input id="task" maxlength="500" required placeholder="What needs to get done?"><div class="fields"><div><label for="priority">Priority</label><select id="priority"><option value="urgent">Urgent</option><option value="medium" selected>Medium</option><option value="low">Low</option></select></div><div><label for="due">Due date (optional)</label><input type="date" id="due"></div></div><button>Add task</button></form><div id="error" role="alert"></div><div id="list"></div><footer><a href="/wallpaper.png">View Lock Screen wallpaper ↗</a></footer></main><script>
const $=id=>document.getElementById(id),list=$('list'),err=$('error'),input=$('task');
async function call(url,opts){const r=await fetch(url,opts);if(!r.ok)throw Error('Request failed');return r.json()}
function show(ts){$('count').textContent=ts.length+' outstanding '+(ts.length===1?'task':'tasks');list.replaceChildren();const today=new Date();today.setHours(0,0,0,0);for(const p of ['urgent','medium','low']){const items=ts.filter(t=>t.priority===p);$(p).textContent=items.length;if(!items.length)continue;const sec=document.createElement('section'),h=document.createElement('h2'),ul=document.createElement('ul');sec.className=p;h.textContent=p+' · '+items.length;for(const t of items){const li=document.createElement('li'),b=document.createElement('button'),s=document.createElement('div');b.setAttribute('aria-label','Complete '+t.text);s.textContent=t.text;if(t.due){const small=document.createElement('small'),d=new Date(t.due+'T00:00:00');small.textContent=(d<today?'Overdue · ':'Due · ')+d.toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'});if(d<today)small.className='overdue';s.append(small)}b.onclick=async()=>{try{show(await call('/api/tasks/'+t.id,{method:'DELETE'}))}catch(e){err.textContent=e.message}};li.append(b,s);ul.append(li)}sec.append(h,ul);list.append(sec)}if(!ts.length){const e=document.createElement('div');e.className='empty';e.textContent='All caught up. Enjoy the clear space.';list.append(e)}}
$('form').onsubmit=async e=>{e.preventDefault();try{show(await call('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:input.value,priority:$('priority').value,due:$('due').value})}));input.value='';$('due').value='';err.textContent=''}catch(e){err.textContent=e.message}};call('/api/tasks').then(show).catch(e=>err.textContent=e.message);
</script></body></html>""")
