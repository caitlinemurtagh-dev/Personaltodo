import os, sqlite3, secrets, io, textwrap
from flask import Flask, request, jsonify, Response, send_file, render_template_string
from PIL import Image, ImageDraw, ImageFont
app=Flask(__name__)
def db():
    c=sqlite3.connect(os.environ.get('DB_PATH','/data/tasks.db'))
    c.row_factory=sqlite3.Row
    c.execute('CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, text TEXT NOT NULL)')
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
    with db() as c: return [dict(x) for x in c.execute('SELECT * FROM tasks ORDER BY id')]
@app.route('/api/tasks',methods=['GET','POST'])
def api():
    if request.method=='POST':
        t=str((request.get_json(silent=True) or {}).get('text','')).strip()
        if not t or len(t)>500: return jsonify(error='Enter 1–500 characters'),400
        with db() as c: c.execute('INSERT INTO tasks(text) VALUES (?)',(t,))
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
        d.rounded_rectangle((120,y+9,161,y+50),radius=6,outline='#F5F5F0',width=3)
        for line in lines:
            d.text((195,y),line,font=font(48),fill='#F5F5F0');y+=64
        y+=30
    if not ts: d.text((120,y),"You're all caught up!",font=font(48),fill='#F5F5F0')
    out=io.BytesIO();im.save(out,format='PNG');out.seek(0)
    return send_file(out,mimetype='image/png')
@app.get('/')
def home():
    return render_template_string("""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="apple-mobile-web-app-capable" content="yes"><title>To Do</title><style>body{background:#1c1c1e;color:#f5f5f0;font:17px system-ui;margin:0}main{max-width:540px;margin:auto;padding:70px 24px}h1{font-size:48px;letter-spacing:3px;margin:0}p{color:#a1a1aa}form{display:flex;gap:8px;margin:32px 0}input,button,a{font:inherit}input{min-width:0;flex:1;background:#303033;color:white;border:1px solid #555;border-radius:10px;padding:14px}button{background:#f5f5f0;color:#1c1c1e;border:0;border-radius:10px;padding:12px}li{display:flex;align-items:center;gap:14px;padding:18px 0;border-bottom:1px solid #444;overflow-wrap:anywhere}li button{background:transparent;border:1px solid #aaa;width:25px;height:25px;padding:0;flex-shrink:0}ul{padding:0}a{color:#ccc}#error{color:#ffaaaa}</style></head><body><main><h1>TO DO</h1><p id="count"></p><form id="form"><input id="task" maxlength="500" required placeholder="Add a task"><button>Add</button></form><div id="error"></div><ul id="list"></ul><a href="/wallpaper.png">View Lock Screen wallpaper</a></main><script>
const list=document.querySelector('#list'),err=document.querySelector('#error'),input=document.querySelector('#task');
async function call(url,opts){const r=await fetch(url,opts);if(!r.ok)throw Error('Request failed');return r.json()}
function show(ts){document.querySelector('#count').textContent=ts.length+' outstanding '+(ts.length===1?'task':'tasks');list.replaceChildren();for(const t of ts){const li=document.createElement('li'),b=document.createElement('button'),s=document.createElement('span');b.setAttribute('aria-label','Complete '+t.text);s.textContent=t.text;b.onclick=async()=>{try{show(await call('/api/tasks/'+t.id,{method:'DELETE'}))}catch(e){err.textContent=e.message}};li.append(b,s);list.append(li)}}
document.querySelector('#form').onsubmit=async e=>{e.preventDefault();try{show(await call('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:input.value})}));input.value='';err.textContent=''}catch(e){err.textContent=e.message}};call('/api/tasks').then(show).catch(e=>err.textContent=e.message);
</script></body></html>""")
