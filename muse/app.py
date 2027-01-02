"""Muse Studio: the desktop window for muse.py. Start it with the shortcut, or: python app.py
Runs only on this computer (127.0.0.1). The work itself is done by muse.py, which this program starts and listens to."""
import base64, ctypes, http.server, json, mimetypes, os, re, secrets, shutil, socket, subprocess, sys, threading, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.dirname(HERE); CHARS = os.path.join(KIT, 'characters'); PORT = int(os.environ.get('MUSE_PORT', 8787))
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
TOKEN = secrets.token_urlsafe(24); NOWIN = 0x08000000 if os.name == 'nt' else 0
PY = sys.executable.replace('pythonw.exe', 'python.exe')
jload = lambda f, d=None: json.load(open(f, encoding='utf8')) if os.path.exists(f) else d
def stages():
    r = subprocess.run([PY, '-X', 'utf8', '-c', f'import sys,json;sys.path.insert(0,{HERE!r});sys.dont_write_bytecode=True;import muse;muse.older();print(json.dumps([g["name"] for g in muse.STAGES]))'], capture_output=True, text=True, creationflags=NOWIN); return json.loads(r.stdout)
STAGES = stages()
import saves, providers, studio_quality, archives, generation
import atexit
tracking_job=None
tracking_lock=threading.Lock()
def tracking(q):
    global tracking_job
    with tracking_lock:
        running=tracking_job is not None and tracking_job.poll() is None
        if q.get('stop') and running:
            tracking_job.terminate()
            tracking_job.wait(timeout=5)
            tracking_job=None
            running=False
        if q.get('start') and not running:
            port,index=int(q['port']),int(q['camera'])
            if not (1024<=port<=65535 and 0<=index<=15): raise Oops('Check camera index and UDP port.')
            rt=generation.RUNTIME
            exe=rt/'tracking'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
            if not exe.exists() or not (rt/'face_landmarker.task').exists(): raise Oops('Install the Muse tracking runtime.')
            with (rt/'tracking.log').open('w',encoding='utf8') as log:
                tracking_job=subprocess.Popen([str(exe),'-B',os.path.join(HERE,'tracker.py'),str(port),str(index),q.get('output','vmc')],
                                             stdout=log,stderr=log,creationflags=NOWIN)
            running=True
        return dict(running=running,failed=not running and tracking_job is not None)
atexit.register(tracking,{'stop':True})
claude_confirmed = False  # Never persist a billing acknowledgement across launches.
saves.STAGES = STAGES

class Oops(Exception): pass
def folder(name):
    d = os.path.join(CHARS, name)
    if not re.fullmatch(r'[\w-]+', name or '') or not os.path.exists(os.path.join(d, 'state.json')): raise Oops('There is no such character.')
    return d
def inside(d, rel):
    f = os.path.realpath(os.path.join(d, rel))
    if not f.startswith(os.path.realpath(d) + os.sep): raise Oops('That file is outside the character folder.')
    return f

# ---------- events for the window
class Bus:
    def __init__(s): s.L = []; s.n = 0; s.asked = True; s.open = 0; s.c = threading.Condition()
    def put(s, **e):
        with s.c: s.n += 1; e['id'] = s.n; s.L.append(e); s.L = s.L[-3000:]; s.c.notify_all()
    def since(s, k, wait=20):
        with s.c:
            if s.n <= k: s.c.wait_for(lambda: s.n > k, wait)
            return [e for e in s.L if e['id'] > k]
bus = Bus()

# ---------- one job at a time: the model needs nearly all the memory
class Job:
    p = None; name = what = None; t = 0; live = {}; lock = threading.Lock(); auto = False
job = Job()
def awake(on):
    if os.name == 'nt': ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if on else 0x80000000)
def muse(*a, wait=True):
    r = subprocess.run([PY, '-X', 'utf8', os.path.join(HERE, 'muse.py'), *a], capture_output=True, text=True, encoding='utf8', errors='replace', creationflags=NOWIN, stdin=subprocess.DEVNULL)
    if r.returncode: raise Oops((r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else 'It did not work.')
    return r.stdout
def outside():
    "The character that a command line works on, started without this window."
    import muse as m
    return None if job.p else m.lock()
def start(name, *a, auto=False, again=0):
    folder(name); o = outside()
    if o: raise Oops(f'"{o}" is being worked on from a command line. Wait until that stops.')
    with job.lock:
        if job.p: raise Oops(f'"{job.name}" is being worked on. Stop it first, or wait: there is only memory for one at a time.')
        env = {**os.environ, 'MUSE_CLAUDE_CREDITS_OFF': '1' if claude_confirmed else '0'}
        job.p = subprocess.Popen([PY, '-X', 'utf8', '-u', os.path.join(HERE, 'muse.py'), '--events', *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding='utf8', errors='replace', env=env, creationflags=NOWIN); job.name, job.what, job.t, job.live, job.auto, job.again = name, a[0], time.time(), {}, auto, again
    threading.Thread(target=listen, args=(job.p, name, a), daemon=True).start(); bus.put(kind='job', name=name, on=True, what=a[0])
def listen(p, name, a):
    try: hear(p, name, a)
    except Exception as e:                                                                     # never leave the window hanging
        p.kill(); job.p = None; job.live = {}; awake(False); bus.put(kind='trouble', name=name, text=f'{type(e).__name__}: {e}'); bus.put(kind='job', name=name, on=False, what=a[0])
def hear(p, name, a):
    awake(True); rest = []
    for line in p.stdout:
        try: e = json.loads(line); assert isinstance(e, dict) and 'kind' in e
        except (ValueError, AssertionError): rest.append(line.rstrip()); continue
        if e['kind'] == 'step': job.live = dict(step=e, thinking='', content='', t=time.time())
        if e['kind'] == 'delta' and e['of'] in job.live: job.live[e['of']] += e['text']
        if e['kind'] in ('busy', 'doing'): job.live = dict(job.live, busy=e.get('text') or 'Muse carries out the step', t=time.time())
        if e['kind'] == 'chat' and e['entry']['who'] == 'muse': job.live = dict(job.live, thinking='', content='', busy='Muse is preparing the next step')
        bus.put(**{**e, 'name': name})
    code = p.wait(); awake(False); auto = job.auto
    with job.lock: job.p = None; job.live = {}
    if code and rest and not getattr(p, 'stopped', False): bus.put(kind='trouble', name=name, text='\n'.join(rest[-6:]))
    bus.put(kind='job', name=name, on=False, what=a[0])
    if code == 42: return  # Never auto-retry or auto-approve a failed provider call.
    s = jload(os.path.join(CHARS, name, 'state.json'), {})
    if auto and not getattr(p, 'stopped', False) and a[0] == 'go':                                 # "go on by itself"
        try:
            if not s.get('done') and not s.get('waiting') and s['stage'] < len(STAGES):            # it broke off or ran out of steps: from the files again, three times at most
                if job.again < 3:
                    if code: time.sleep(30)
                    start(name, *a, auto=True, again=job.again + 1)
                else:
                    try: muse('accept', name); s = jload(os.path.join(CHARS, name, 'state.json'), {})
                    except Exception: bus.put(kind='trouble', name=name, text='Muse has no build without errors for this stage after four goes. Look at the pictures and tell it what to do.')
            if s.get('done'):
                muse('yes', name); bus.put(kind='state', name=name); last = jload(os.path.join(CHARS, name, 'state.json'), {}).get('stage', 0) >= len(STAGES); start(name, *(('export', name) if last else ('go', name)), auto=not last)
        except Oops as e: bus.put(kind='trouble', name=name, text=str(e))
def stop():
    with job.lock: p = job.p
    if not p: return
    p.stopped = True
    if os.name == 'nt': subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True, creationflags=NOWIN)
    else: p.kill()

def unread(d):
    try: return [json.loads(x)['text'] for x in open(os.path.join(d, 'inbox.jsonl'), encoding='utf8') if x.strip()]
    except (OSError, ValueError, KeyError): return []
def unsend(q):
    "Gives the message back, so that it can be changed and sent again."
    d = folder(q['name'])
    try: r = muse('unsend', q['name'])
    finally: bus.put(kind='state', name=q['name'])
    e = json.loads(re.search(r'^TAKEN (.*)$', r, re.M)[1]); X = [(i, jload(os.path.join(d, 'references', 'examples', i, 'example.json'))) for i in e.get('examples') or []]
    return dict(text=e['text'], picture=e.get('picture'), examples=[dict(x, id=i, files=[f'references/examples/{i}/{n}' for n in x['files']]) for i, x in X if x])
def halt(name):
    "Stops the work on this character and waits until it has ended."
    for i in range(100):
        if not job.p or job.name != name: return
        if i % 25 == 0: stop()
        time.sleep(.1)
    raise Oops('The work could not be stopped. Try again in a moment.')
def old_ones():
    "Characters from before there were restore points get theirs."
    for n in os.listdir(CHARS) if os.path.isdir(CHARS) else []:
        if re.fullmatch(r'[\w-]+', n) and os.path.exists(os.path.join(CHARS, n, 'state.json')):
            try: saves.ready(os.path.join(CHARS, n)); bus.put(kind='state', name=n)
            except Exception as e: bus.put(kind='trouble', name=n, text=f'No restore points could be made from the earlier builds: {e}')

# ---------- what the window asks for
def listing():
    L = []; o = outside()
    for n in os.listdir(CHARS) if os.path.isdir(CHARS) else []:
        s = jload(os.path.join(CHARS, n, 'state.json')) if re.fullmatch(r'[\w-]+', n) else None
        if s: r = os.path.join(CHARS, n, 'renders', 'sheet.png'); L.append(dict(name=n, stage=s['stage'], done=bool(s.get('done')), waiting=bool(s.get('waiting')), closed=bool(s.get('closed')), running=bool(job.p and job.name == n), outside=o == n, changed=os.path.getmtime(os.path.join(CHARS, n, 'state.json')), idea=s['idea']))
    return sorted(L, key=lambda x: -x['changed'])
def character(name):
    d = folder(name); s = jload(os.path.join(d, 'state.json')); f = os.path.join(d, 'chat.jsonl'); F = []
    chat = [json.loads(x) for x in open(f, encoding='utf8') if x.strip()] if os.path.exists(f) else []
    for r, D, N in os.walk(d):
        D[:] = [x for x in sorted(D) if x not in ('film', '__pycache__', 'saves') and not x.startswith('.saves')]
        for n in sorted(N):
            p = os.path.join(r, n); F.append(dict(path=os.path.relpath(p, d).replace('\\', '/'), size=os.path.getsize(p), time=os.path.getmtime(p)))
    run = bool(job.p and job.name == name); o = outside() == name
    return dict(name=name, production=s.get('production'), idea=s['idea'], ref=s.get('ref'), stage=s['stage'], done=s.get('done'), closed=bool(s.get('closed')), unread=unread(d), points=[{k: v for k, v in m.items() if k not in ('print', 'sign', 'sheet')} for m in saves.points(d)], waiting=[c['function'] for c in s.get('waiting') or []], chat=chat[-600:], files=F, running=run or o, outside=o, what=job.what if run else None, live=dict(job.live, age=time.time() - job.live.get('t', time.time())) if run else {}, last=bus.n)
def ollama(p, t=3): return json.load(urllib.request.urlopen(jload(os.path.join(HERE, 'settings.json'))['ollama'] + p, timeout=t))
def system(_=None):
    import importlib, muse as m
    d = dict(free=round(m.free_gb(), 1), ollama=False, loaded=[], models=[])
    d['provider'] = jload(os.path.join(HERE, 'settings.json')).get('provider', 'ollama')
    d['clients'] = {k: bool(providers.executable(k)) for k in ('codex', 'claude')}
    d['tracking']=tracking({})['running']
    try: d['models'] = [x['name'] for x in ollama('/api/tags')['models']]; d['loaded'] = [x['name'] for x in ollama('/api/ps')['models']]; d['ollama'] = True
    except (OSError, ValueError): pass
    t = open(os.path.join(HERE, 'rules.py'), encoding='utf8').read(); body = re.search(r'TEXT = """(.*?)"""', t, re.S); code = [x for x in t.split('def check', 1)[-1].splitlines()[1:] if x.strip() and not x.strip().startswith('#')]
    d['norules'] = not (body and body[1].strip()) and [x.strip() for x in code] == ['return None']; return d
KNOWN = dict(output=str,shape=str,camera=int,port=int,checkpoint=str,adapter=str,strength=float,seed=int,model=str, think=lambda v: False if v in ('off', 'false', False) else v, ask_before=str, context=int, threads=int, temperature=float, steps=int, review_rounds=int, longest_answer=int, look_at_pictures=bool, blender_needs_gb=float)
def settings(q):
    global claude_confirmed
    f = os.path.join(HERE, 'settings.json'); s = jload(f)
    s.setdefault('provider', 'ollama')
    for key,value in dict(output='vmc',shape='',camera=0,port=39540,checkpoint='',adapter='',strength=.45,seed=1234).items(): s.setdefault(key,value)
    for k,choices in studio_quality.OPTIONS.items(): s.setdefault(k,choices[0])
    if q.get('set'):
        if q['set'].get('output','vmc') not in ('vmc','vrchat'): raise Oops('Unknown tracking format.')
        if not 0<=int(q['set'].get('camera',0))<=15 or not 1024<=int(q['set'].get('port',39540))<=65535:
            raise Oops('Camera must be 0–15 and UDP port 1024–65535.')
        try: generation.validate({**s,**q['set']})
        except (TypeError,ValueError) as e: raise Oops(str(e))
        provider = q['set'].get('provider', s['provider'])
        if provider not in providers.LABELS: raise Oops('Unknown provider.')
        if provider == 'claude' and q.get('credits_off') is not True:
            raise Oops('Disable usage credits in Claude Settings → Usage and confirm before saving.')
        for k,values in studio_quality.OPTIONS.items():
            if k in q['set'] and q['set'][k] not in values: raise Oops('Invalid '+k)
        if (provider != s['provider'] or any(q['set'].get(k,s[k])!=s[k] for k in studio_quality.OPTIONS)) and (job.p or outside() or shelf.now):
            raise Oops('Wait for the current job to finish or stop it before switching providers.')
        switching_to_local = provider == 'ollama' and provider != s['provider']
        s['provider'] = provider
        if q.get('apply_to'):
            with job.lock:
                if job.p or outside(): raise Oops('Finish or stop the current job first.')
                d=folder(q['apply_to'])
                fstate=os.path.join(d,'state.json')
                state=jload(fstate)
                if state.get('waiting'): raise Oops('Resolve the pending action first.')
                saves.make(d,'Before changing production options','mine',True)
                state.update(production={k:q['set'].get(k,s[k]) for k in ('quality','topology','reuse','wardrobe')},
                             messages=None,looking=None,looked=0)
                put(fstate,json.dumps(state,indent=1,ensure_ascii=False))
        for k, v in q['set'].items():
            if k in KNOWN: s[k] = KNOWN[k](v)
            elif k in studio_quality.OPTIONS: s[k]=v
        put(f, json.dumps(s, indent=1, ensure_ascii=False) + '\n')
        if switching_to_local: threading.Thread(target=wake_ollama, daemon=True).start()
        claude_confirmed = provider == 'claude'
    if 'rules' in q:
        try: compile(q['rules'], 'rules.py', 'exec')
        except SyntaxError as e: raise Oops(f'Not saved: line {e.lineno} of the rules is not valid Python ({e.msg}).')
        put(os.path.join(HERE, 'rules.py'), q['rules'])
    return dict(settings=s,catalog=generation.catalog(), credits_off=claude_confirmed, rules=open(os.path.join(HERE, 'rules.py'), encoding='utf8').read())
def put(f, text): open(f + '.new', 'w', encoding='utf8', newline='\n').write(text); os.replace(f + '.new', f)

def signin(q):
    global claude_confirmed
    name = q.get('provider')
    if name not in ('codex', 'claude'): raise Oops('Choose Codex or Claude first.')
    exe = providers.executable(name)
    if not exe: raise Oops(f'Install {providers.LABELS[name]} first.')
    if name == 'claude': claude_confirmed = False
    args = ['auth', 'login', '--claudeai'] if name == 'claude' else ['login']
    subprocess.Popen([exe, *args], cwd=os.path.expanduser('~'), env=providers.client_env(),
                     creationflags=getattr(subprocess, 'CREATE_NEW_CONSOLE', 0))
    return {'started': True}
def go(name, auto=False, refuse=None):
    s = jload(os.path.join(HERE, 'settings.json')); start(name, 'go', name, '--ask', s['ask_before'], *(['--refuse', refuse] if refuse else []), auto=auto)
FILMS = ('.mp4', '.mov', '.webm', '.mkv', '.m4v', '.avi')
def video(name, called, body, size):
    "A video from the window, written to the character's folder piece by piece."
    d = folder(name); e = os.path.splitext(called)[1].lower()
    if e not in FILMS: raise Oops('The video must be an MP4, MOV, WEBM, MKV, M4V or AVI file.')
    if shutil.disk_usage(d).free < size + 2e9: raise Oops('There is not enough free space on the drive for this video.')
    os.makedirs(os.path.join(d, 'references'), exist_ok=True); r = f'references/video-{time.strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(2)}{e}'; f = os.path.join(d, r); left = size
    try:
        with open(f, 'wb') as h:
            while left > 0:
                b = body.read(min(left, 1 << 20))
                if not b: raise Oops('The video did not arrive completely.')
                h.write(b); left -= len(b)
        return dict(videos_(f), path=r)
    except BaseException:
        if os.path.exists(f): os.remove(f)
        raise
def videos_(*a):
    r = subprocess.run([PY, '-X', 'utf8', os.path.join(HERE, 'videos.py'), *map(str, a)], capture_output=True, text=True, encoding='utf8', errors='replace', creationflags=NOWIN, stdin=subprocess.DEVNULL, timeout=600)
    try: x = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): x = dict(error='This video could not be read. Save it as an MP4 and try again.')
    if x.get('error'): raise Oops(x['error'])
    return x
def moments(q):
    "The pictures Muse would see of a part of a video."
    d = folder(q['name']); f = inside(d, q['path'])
    if not f.lower().endswith(FILMS): raise Oops('That is not a video.')
    id = time.strftime('%Y%m%d-%H%M%S-') + secrets.token_hex(2); x = videos_(f, os.path.join(d, 'references', 'examples', id), 'move' if q.get('use') == 'move' else 'look', float(q.get('from') or 0), float(q.get('to') or 0)); return dict(x, id=id, files=[f'references/examples/{id}/{n}' for n in x['files']])
# ---------- the folder of example models
import models as library, tags
VIDEOS = os.path.join(KIT, 'video-examples')
def film_list():
    G = tags.load(VIDEOS); L = []
    for k in ('look', 'movement'):
        for r, _, F in os.walk(os.path.join(VIDEOS, k)):
            for f in F:
                p = os.path.join(r, f); n = os.path.relpath(p, VIDEOS).replace('\\', '/')
                if f.lower().endswith(FILMS) and not f.startswith(('.', '~')): L.append(dict(key=n, name=os.path.splitext(f)[0], use=k, size=os.path.getsize(p), tags=G.get(n, []), only='/'.join(n.split('/')[1:-1])))
    return sorted(L, key=lambda x: x['key'].lower())
def tag(q):
    h = VIDEOS if q.get('video') else MODELS; k = str(q.get('key') or '')
    if k not in ([v['key'] for v in film_list()] if q.get('video') else [n for n, _ in library.files(MODELS)]): raise Oops('That example is not there any more.')
    return dict(tags=tags.put(h, k, [str(t) for t in q.get('tags') or []]))
def all_tags(q=None):
    d = {}
    for n, _ in library.files(MODELS): [d.setdefault(t, []).append(n) for t in tags.load(MODELS).get(n, [])]
    for v in film_list(): [d.setdefault(t, []).append(v['name']) for t in v['tags']]
    return dict(tags=d)
MODELS = os.path.join(KIT, 'model-examples'); READ_IN = os.path.join(HERE, '.cache', 'models')
class Shelf:
    def __init__(s): s.now = None; s.full = False; s.t = None; s.lock = threading.Lock()
    def wake(s):
        with s.lock:
            if not (s.t and s.t.is_alive()): s.t = threading.Thread(target=s.run, daemon=True); s.t.start()
    def run(s):
        import muse as m
        while x := next(((n, p) for n, p in library.files(MODELS) if library.known(READ_IN, p) is None), None):
            if job.p or outside() or m.free_gb() < m.SET['blender_needs_gb']: s.full = True; time.sleep(5); continue  # Muse or another Blender has the memory
            s.full = False; s.now = x[0]
            try:
                if library.read(READ_IN, x[1], m.paths()) is None: break
            except Exception: break
            finally: s.now = None
shelf = Shelf()
def models_(q=None):
    if q and q.get('preserve'):
        if job.p or outside() or shelf.now: raise Oops('Wait until the worker is idle.')
        src=dict(library.files(MODELS)).get(q['preserve'])
        if not src: raise Oops('Choose an existing example.')
        top=os.path.join(MODELS,os.path.relpath(src,MODELS).split(os.sep)[0])
        parent=os.path.join(KIT,'source-projects')
        os.makedirs(parent,exist_ok=True)
        import tempfile
        dest=tempfile.mkdtemp(dir=parent,prefix='reference-')
        if os.path.isdir(top):
            for path,dirs,files in os.walk(top):
                dirs[:]=[d for d in dirs if not os.path.islink(os.path.join(path,d)) and not os.path.isjunction(os.path.join(path,d))]
                for filename in files:
                    f=os.path.join(path,filename)
                    if os.path.islink(f) or os.path.splitext(filename)[1].lower() not in archives.FORMATS|archives.MEDIA: continue
                    target=os.path.join(dest,os.path.relpath(f,top))
                    os.makedirs(os.path.dirname(target),exist_ok=True)
                    shutil.copy2(f,target)
        else: shutil.copy2(src,dest)
        if os.name=='nt': os.startfile(dest)
        return dict(folder=dest)
    if q and q.get('remove'):
        if shelf.now == q['remove']: raise Oops('It is being read. Try again in a minute.')
        try: library.remove(MODELS, q['remove'])
        except (ValueError, OSError) as e: raise Oops(str(e))
    if q and q.get('drop'):
        if q['drop'] not in [v['key'] for v in film_list()]: raise Oops('That video is not there any more.')
        t = os.path.join(VIDEOS, '.removed', time.strftime('%Y%m%d-%H%M%S')); os.makedirs(t, exist_ok=True); shutil.move(inside(VIDEOS, q['drop']), t)
    if q and q.get('open'): h = VIDEOS if q['open'] == 'videos' else MODELS; os.makedirs(h, exist_ok=True); os.startfile(h) if os.name == 'nt' else subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', h])
    L = []; G = tags.load(MODELS)
    for n, p in library.files(MODELS):
        M = library.known(READ_IN, p); x = dict(name=n, tags=G.get(n, []), size=os.path.getsize(p), kind='Style sheet' if p.endswith('.style.jpg') else os.path.splitext(p)[1][1:].upper())
        if M is None: x['state'] = 'reading' if shelf.now == n else 'memory' if shelf.full else 'waiting'
        elif M.get('error'): x.update(state='error', error=M['error'])
        else: x.update(state='ready', key=os.path.basename(M['dir']), rig=M['rig'], body=M.get('body'), pieces=[dict(name=p['name'], kind=p['kind'], colors=[library.hexed(c) for c in p['colors'][:3]]) for p in M['pieces'] if p['kind'] in ('hair', 'worn', 'held')], too_large=M['too_large'])
        if M and M.get('source_rig'):
            src=M['source_rig']
            x['rigInfo']=f"Source: {len(src['bones'])} bones · {sum(map(len,src['shapes'].values()))} shape channels"
        L.append(x)
    if any(x['state'] in ('waiting', 'reading', 'memory') for x in L): shelf.wake()
    return dict(models=L, videos=film_list(), preserve=studio_quality.settings()['reuse']=='preserve')
def model(called, body, size, use=''):
    "A model from the window, written to the folder of example models."
    n = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', ' ', os.path.basename(called.replace('\\', '/'))).strip(' .'); b, e = os.path.splitext(n)
    home = os.path.join(VIDEOS, use) if use in ('look', 'movement') else MODELS
    if home != MODELS and (e.lower() not in FILMS or not b): raise Oops('The video must be an MP4, MOV, WEBM, MKV, M4V or AVI file.')
    pack=e.lower() in archives.PACK
    if pack and (job.p or outside() or shelf.now): raise Oops('Import archives while Muse is idle.')
    if home == MODELS and not pack and (e.lower() not in library.KINDS or not b): raise Oops('The model must be a BLEND, FBX, GLB, GLTF, VRM, OBJ, USDZ, STL or PLY file.')
    library.make_home(MODELS); os.makedirs(home, exist_ok=True)
    if shutil.disk_usage(home).free < size + 2e9: raise Oops('There is not enough free space on the drive for this model.')
    f = os.path.join(home, n); k = 2
    while os.path.exists(f): f = os.path.join(home, f'{b} {k}{e}'); k += 1
    t = os.path.join(home, '.' + os.path.basename(f) + '.part'); left = size
    try:
        with open(t, 'wb') as h:
            while left > 0:
                c = body.read(min(left, 1 << 20))
                if not c: raise Oops('The model did not arrive completely.')
                h.write(c); left -= len(c)
        if pack:
            try: archives.unpack(t,home,b)
            except (ValueError, OSError, subprocess.SubprocessError) as error: raise Oops(str(error))
            os.remove(t)
        else: os.replace(t, f)
    except BaseException:
        if os.path.exists(t): os.remove(t)
        raise
    return models_()
def picture(d, q):
    m = re.match(r'data:image/(png|jpe?g|webp);base64,(.+)', q or '', re.S)
    if not m: raise Oops('The picture must be a PNG, JPG or WEBP file.')
    r = f'references/sent-{time.strftime("%Y%m%d-%H%M%S")}.{m[1].replace("jpeg", "jpg")}'; f = os.path.join(d, r); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'wb').write(base64.b64decode(m[2])); return r
def new(q):
    n = re.sub(r'[^\w-]+', '-', q.get('name', '').strip()).strip('-').lower(); a = ['new', n, q.get('idea', '').strip()]
    if not n or not a[2]: raise Oops('A name and an idea are needed.')
    if q.get('picture'):
        t = os.path.join(HERE, '.window'); os.makedirs(os.path.join(t, 'references'), exist_ok=True); a += ['--ref', os.path.join(t, picture(t, q['picture']))]
    muse(*a); d = folder(n); s = jload(os.path.join(d, 'state.json')); open(os.path.join(d, 'chat.jsonl'), 'a', encoding='utf8').write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), who='you', text=a[2], stage='brief', picture=s.get('ref')), ensure_ascii=False) + '\n')
    if not job.p: go(n, bool(q.get('auto')))
    return dict(name=n)
def send(q):
    d = folder(q['name']); text = q.get('text', '').strip(); pic = picture(d, q['picture']) if q.get('picture') else q.get('shown'); s = jload(os.path.join(d, 'state.json'))
    if not text: raise Oops('Write something first.')
    if pic and not os.path.exists(inside(d, pic)): raise Oops('That picture is gone.')
    muse('tell', q['name'], text, *(['--picture', pic] if pic else []), *[y for i in (q.get('examples') or [])[:3] if re.fullmatch(r'[\w-]+', str(i)) for y in ('--example', str(i))]); bus.put(kind='state', name=q['name'])
    if not job.p and not outside() and not s.get('waiting'): go(q['name'], bool(q.get('auto')))
    return dict(running=bool(job.p))
def act(q):
    n, w = q['name'], q['what']; d = folder(n)
    if w == 'start': go(n, bool(q.get('auto')))
    elif w == 'allow': go(n, bool(q.get('auto')))
    elif w == 'refuse': go(n, refuse=q.get('text') or 'not now')
    elif w == 'stop': stop()
    elif w == 'yes':
        muse('yes', n); bus.put(kind='state', name=n)
        if q.get('go') and jload(os.path.join(d, 'state.json'))['stage'] < len(STAGES): go(n, bool(q.get('auto')))
    elif w in ('back', 'archive') and job.p and job.name == n: raise Oops('Stop the work first.')
    elif w == 'back': muse('back', n, q['stage']); bus.put(kind='state', name=n)
    elif w in ('build', 'film', 'export'): start(n, w, n)
    elif w == 'save': muse('save', n, str(q.get('title') or '')[:80]); bus.put(kind='state', name=n)
    elif w in ('restore', 'forget', 'close', 'reopen'):
        if w in ('restore', 'close'): halt(n)
        muse(w, n, *([str(q.get('id'))] if w in ('restore', 'forget') else []), *(['--clear'] if w == 'close' and q.get('clear') else [])); bus.put(kind='state', name=n)
    elif w == 'archive':
        a = os.path.join(CHARS, '_archive'); os.makedirs(a, exist_ok=True); shutil.move(d, os.path.join(a, f'{n}-{time.strftime("%Y%m%d-%H%M%S")}')); bus.put(kind='state', name=n)
    else: raise Oops('Unknown action.')
    return {}
def save(q):
    f = inside(folder(q['name']), q['path'])
    if not f.endswith(('.md', '.py')): raise Oops('Only .md and .py files can be changed here.')
    if q['path'].endswith('.py'):
        try: compile(q['text'], q['path'], 'exec')
        except SyntaxError as e: raise Oops(f'Not saved: line {e.lineno} is not valid Python ({e.msg}).')
    put(f, q['text']); return {}
def show(q):
    d = folder(q['name']); f = inside(d, q['path']) if q.get('path') else d
    if os.name != 'nt': subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', f])
    elif q.get('path') and not q.get('open'): subprocess.Popen(['explorer', '/select,', os.path.normpath(f)])
    elif os.path.isdir(f) or f.endswith(('.blend', '.png', '.jpg', '.mp4', '.md')):
        if f.endswith('.blend'): import muse as m; subprocess.Popen([m.paths(), f])
        else: os.startfile(f)
    else: subprocess.Popen(['explorer', '/select,', os.path.normpath(f)])
    return {}
POST = dict(moments=moments, unsend=unsend, new=new, send=send, act=act, save=save, show=show, settings=settings, system=system, models=models_, tag=tag, tags=all_tags)
POST['signin'] = signin
POST['tracking']=tracking

class Web(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(s, *a): pass
    def out(s, body, kind='application/json; charset=utf-8', code=200, **h):
        body = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode(); s.send_response(code); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(body))); s.send_header('Cache-Control', 'no-store'); s.send_header('X-Content-Type-Options', 'nosniff'); [s.send_header(k.replace('_', '-'), v) for k, v in h.items()]; s.end_headers(); s.wfile.write(body)
    def mine(s): return s.headers.get('Host', '') in (f'127.0.0.1:{PORT}', f'localhost:{PORT}')
    def do_GET(s):
        if not s.mine(): return s.out('no', code=403)
        u = urllib.parse.urlsplit(s.path); q = dict(urllib.parse.parse_qsl(u.query)); p = urllib.parse.unquote(u.path)
        try:
            if p == '/': return s.out(open(os.path.join(HERE, 'app.html'), encoding='utf8').read().replace('__TOKEN__', TOKEN).replace('"__STAGES__"', json.dumps(STAGES)), 'text/html; charset=utf-8', Content_Security_Policy="default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self'")
            if p == '/ping': return s.out({'app': 'muse-studio'})
            if p == '/icon.png': return s.out(open(os.path.join(HERE, 'icon.png'), 'rb').read(), 'image/png')
            if p == '/api/list': return s.out(listing())
            if p == '/api/character': return s.out(character(q['name']))
            if p == '/api/events':
                bus.open += 1; bus.asked = True
                try: L = bus.since(int(q.get('since', 0)))
                finally: bus.open -= 1
                return s.out(L)
            if m := re.fullmatch(r'/model/([0-9a-f]{16})', p): return s.file(inside(READ_IN, m[1] + '/sheet.jpg'))
            if p.startswith('/example/') and p.lower().endswith(FILMS): return s.file(inside(VIDEOS, p.removeprefix('/example/')))
            if p.startswith('/file/'): _, _, n, r = p.split('/', 3); return s.file(inside(folder(n), r))
            s.out('not here', code=404)
        except Oops as e: s.out({'error': str(e)}, code=400)
        except (FileNotFoundError, KeyError, ValueError) as e: s.out({'error': f'{type(e).__name__}: {e}'}, code=404)
        except ConnectionError: pass
    def file(s, f):
        n = os.path.getsize(f); kind = 'text/plain; charset=utf-8' if f.endswith(('.py', '.md', '.json', '.jsonl')) else mimetypes.guess_type(f)[0] or 'application/octet-stream'; m = re.match(r'bytes=(\d*)-(\d*)$', s.headers.get('Range', '')); a, b = 0, n - 1
        if kind in ('text/html', 'image/svg+xml'): kind = 'text/plain; charset=utf-8'
        if m and (m[1] or m[2]): a, b = (int(m[1]), min(int(m[2] or n - 1), n - 1)) if m[1] else (max(0, n - int(m[2])), n - 1)
        else: m = None
        if a > b and n: return s.out('', code=416, Content_Range=f'bytes */{n}')
        s.send_response(206 if m else 200); [s.send_header(k, v) for k, v in (('Content-Type', kind), ('Content-Length', str(b - a + 1)), ('Accept-Ranges', 'bytes'), ('Cache-Control', 'no-cache'), ('X-Content-Type-Options', 'nosniff'), *([('Content-Range', f'bytes {a}-{b}/{n}')] if m else []))]; s.end_headers()
        with open(f, 'rb') as h:
            h.seek(a); left = b - a + 1
            while left > 0 and (c := h.read(min(left, 1 << 18))): s.wfile.write(c); left -= len(c)
    def do_POST(s):
        u = urllib.parse.urlsplit(s.path)
        if u.path in ('/api/video', '/api/model'):                                                             # large, so it is not read into memory
            s.close_connection = True
            if not s.mine() or not secrets.compare_digest(s.headers.get('X-Token', ''), TOKEN): return s.out({'error': 'This window is out of date. Close it and open Muse Studio again.'}, code=403)
            q = dict(urllib.parse.parse_qsl(u.query))
            n = int(s.headers.get('Content-Length', 0))
            try: return s.out(model(q.get('called', ''), s.rfile, n, q.get('use', '')) if u.path == '/api/model' else video(q.get('name', ''), q.get('called', ''), s.rfile, n))
            except Oops as e: return s.out({'error': str(e)}, code=400)
            except ConnectionError: return
            except Exception as e: return s.out({'error': f'{type(e).__name__}: {e}'}, code=500)
        body = s.rfile.read(min(int(s.headers.get('Content-Length', 0)), 60_000_000))
        if not s.mine() or not secrets.compare_digest(s.headers.get('X-Token', ''), TOKEN): return s.out({'error': 'This window is out of date. Close it and open Muse Studio again.'}, code=403)
        f = POST.get(s.path.removeprefix('/api/'))
        try: s.out(f(json.loads(body or b'{}')) if f else {'error': 'not here'}, code=200 if f else 404)
        except Oops as e: s.out({'error': str(e)}, code=400)
        except ConnectionError: pass
        except Exception as e: s.out({'error': f'{type(e).__name__}: {e}'}, code=500)

def wake_ollama():
    if jload(os.path.join(HERE, 'settings.json')).get('provider', 'ollama') != 'ollama': return
    try: ollama('/api/version', 2)
    except (OSError, ValueError):
        f = os.path.expandvars(r'%LOCALAPPDATA%\Programs\Ollama\ollama.exe'); f = f if os.path.exists(f) else shutil.which('ollama')
        if f and '127.0.0.1' in jload(os.path.join(HERE, 'settings.json'))['ollama']: subprocess.Popen([f, 'serve'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
def window(url):
    "Opens Chrome as a plain window without tabs. Only Chrome: never Edge, and not the normal browser either, since that may be Edge."
    for b in (r'%ProgramFiles%\Google\Chrome\Application\chrome.exe', r'%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe', r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe'):
        b = os.path.expandvars(b)
        if os.path.exists(b): subprocess.Popen([b, f'--app={url}', f'--user-data-dir={os.path.join(HERE, ".window", "chrome")}', '--no-first-run', '--no-default-browser-check', '--window-size=1500,950']); return
    text = f'Muse Studio needs Google Chrome, which was not found.\n\nInstall Chrome, or open this address in a browser you like while this message is open:\n{url}'
    if os.name == 'nt': ctypes.windll.user32.MessageBoxW(None, text, 'Muse Studio', 0x40)
    else: print(text)
def main():
    url = f'http://127.0.0.1:{PORT}/'
    try: there = json.load(urllib.request.urlopen(url + 'ping', timeout=2)).get('app') == 'muse-studio'
    except (OSError, ValueError): there = False
    if there: window(url); return                                                              # it is already running: only a new window
    http.server.ThreadingHTTPServer.allow_reuse_address = False
    w = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Web); w.daemon_threads = True; threading.Thread(target=w.serve_forever, daemon=True).start()
    threading.Thread(target=wake_ollama, daemon=True).start(); threading.Thread(target=old_ones, daemon=True).start()
    if '--no-window' in sys.argv: print(url, flush=True); threading.Event().wait()
    window(url); quiet = 0                                                                      # the browser may live on after its window, so count how long no window has asked
    while quiet < 60 or job.p:                                                                  # closed during work: the stage is finished first
        time.sleep(2); quiet = 0 if bus.asked else quiet + 2; bus.asked = bus.open > 0
if __name__ == '__main__': main()
