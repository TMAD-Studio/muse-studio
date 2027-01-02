"""Restore points: the whole character as it was at a moment. characters/NAME/saves/ID/ holds the parts, the brief, the state, the approved parts and a
picture; points made with the finished files hold those too. Made by themselves after each build without errors, at each approval, every ten minutes of
work, and before anything that replaces work (going back, restoring, new finished files); by the person whenever they like."""
import os, json, time, shutil, hashlib, glob, re
STAGES = []                                                                                   # the names, set by muse.py
MINUTES = 10                                                                                  # an automatic point while Muse works, if something changed
HEAVY = 5                                                                                     # the newest automatic points that keep their finished files; the light rest stays
AT_REST = dict(messages=None, waiting=None, looking=None, last=None, talk=False, was_done=None, warned=None, moved=None)

def _json(f, d=None):
    try: return json.load(open(f, encoding='utf8'))
    except (OSError, ValueError): return d
def _put(f, x):
    with open(f + '.n', 'w', encoding='utf8', newline='\n') as h: h.write(json.dumps(x, indent=1, ensure_ascii=False))
    os.replace(f + '.n', f)
def _copy(a, b): shutil.copytree(a, b, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.new', '*.n')) if os.path.isdir(a) else os.makedirs(b, exist_ok=True)
def finished(d):
    n=os.path.basename(d)
    files=[n+s+e for s in ('','-inner','-base') for e in ('.blend','.fbx','.glb','.vrm','.retopo.blend','.lod.fbx','.audit.json')]
    return [f for f in files+[n+'.mp4',n+'-inside.mp4'] if os.path.isfile(os.path.join(d,f))]
def _sign(d, files): return [[f, os.path.getsize(os.path.join(d, f)), int(os.path.getmtime(os.path.join(d, f)))] for f in files]
def print_of(d, st):
    "The same print: the same character at the same place."
    h = hashlib.sha1(json.dumps([st.get('stage'), bool(st.get('done'))]).encode()); P = os.path.join(d, 'parts')
    for f in [os.path.join(d, 'brief.md')] + [os.path.join(P, x) for x in sorted(os.listdir(P)) if x.endswith('.py')] if os.path.isdir(P) else []:
        if os.path.exists(f): h.update(os.path.basename(f).encode() + b'\0' + open(f, 'rb').read() + b'\0')
    return h.hexdigest()
def newest_picture(d, before=None):
    H = [f for f in glob.glob(os.path.join(d, 'renders', 'history', '*.png')) if not f.endswith('-look.png')]
    H = [f for f in H if before is None or abs(os.path.getmtime(f) - before) < 180]
    return (max(H) if before is None else min(H, key=lambda f: abs(os.path.getmtime(f) - before))) if H else None
def points(d):
    "Newest first."
    L = [m for f in glob.glob(os.path.join(d, 'saves', '*', 'point.json')) if (m := _json(f))]; return sorted(L, key=lambda m: (m['time'], m['id']), reverse=True)
def place(d, id):
    p = os.path.join(d, 'saves', id)
    if not re.fullmatch(r'\d{8}-\d{6}(-\d+)?', id or '') or not os.path.exists(os.path.join(p, 'point.json')): raise ValueError('There is no such restore point.')
    return p

def _write(d, home, t, kind, title, st, parts, brief, approved, picture, files, prnt):
    k = time.strftime('%Y%m%d-%H%M%S', time.localtime(t)); id = k; i = 1
    while os.path.exists(os.path.join(home, id)): i += 1; id = f'{k}-{i}'
    tmp = os.path.join(home, '.' + id + f'-{os.getpid()}'); os.makedirs(tmp)                       # complete first, then under its name
    try:
        _copy(parts, os.path.join(tmp, 'parts'))
        if brief and os.path.exists(brief): shutil.copy2(brief, os.path.join(tmp, 'brief.md'))
        for a in sorted(os.listdir(approved)) if approved and os.path.isdir(approved) else []: _copy(os.path.join(approved, a, 'parts'), os.path.join(tmp, 'approved', a, 'parts'))
        _put(os.path.join(tmp, 'state.json'), {**st, **AT_REST})
        if picture:
            from PIL import Image
            i = Image.open(picture).convert('RGB'); i.thumbnail((1000, 500)); i.save(os.path.join(tmp, 'picture.jpg'), quality=88)
        for f in files: os.makedirs(os.path.join(tmp, 'files'), exist_ok=True); shutil.copy2(os.path.join(d, f), os.path.join(tmp, 'files', f))
        s = st.get('stage', 0); m = dict(id=id, time=t, kind=kind, title=title, stage=STAGES[s] if s < len(STAGES) else 'finished', picture=bool(picture), sheet=os.path.relpath(picture, d).replace('\\', '/') if picture else None, files=files, size=0, print=prnt, sign=_sign(d, files))
        m['size'] = sum(os.path.getsize(os.path.join(r, f)) for r, _, N in os.walk(tmp) for f in N); _put(os.path.join(tmp, 'point.json'), m)
        for n in range(20):
            try: os.rename(tmp, os.path.join(home, id)); break
            except OSError:                                                                        # a virus scanner may still hold a file, or the name was taken meanwhile
                if os.path.exists(os.path.join(home, id)): i += 1; id = f'{k}-{i}'; m['id'] = id; _put(os.path.join(tmp, 'point.json'), m)
                elif n == 19: raise
                else: time.sleep(.1)
    except BaseException: shutil.rmtree(tmp, ignore_errors=True); raise
    return m
def ready(d):
    "Characters from before there were restore points: their earlier builds become points, and the present state too."
    home = os.path.join(d, 'saves')
    if os.path.isdir(home): return
    st = _json(os.path.join(d, 'state.json'), {}); tmp = os.path.join(d, f'.saves-{os.getpid()}'); os.makedirs(tmp)
    try:
        B = [b for b in glob.glob(os.path.join(d, 'old', 'builds', '*')) if os.path.basename(b).isdigit()]
        for b in sorted(B, key=lambda b: int(os.path.basename(b))):
            t = os.stat(b).st_ctime; p = newest_picture(d, t); g = re.sub(r'^\d+-|\.png$', '', os.path.basename(p)) if p else ''
            if g not in STAGES: continue                                                        # no picture: nobody could tell what it is
            O = [f for f in glob.glob(os.path.join(d, 'approved', '*', 'brief.md')) if os.path.getmtime(f) <= t]; br = max(O, key=os.path.getmtime) if O else os.path.join(d, 'brief.md'); s = {**st, 'stage': STAGES.index(g), 'done': None, 'kept': None, 'wish': None, 'clean': False, 'looked': 0, 'reopened': None}
            _write(d, tmp, t, 'auto', f'Build {os.path.basename(b)}', s, b, br, None, p, [], 'build ' + os.path.basename(b))
        if os.path.exists(os.path.join(d, 'brief.md')): _write(d, tmp, time.time(), 'auto', 'The first complete restore point', st, os.path.join(d, 'parts'), os.path.join(d, 'brief.md'), os.path.join(d, 'approved'), newest_picture(d), finished(d), print_of(d, st))
        try: os.rename(tmp, home)
        except OSError:
            if not os.path.isdir(home): raise
    finally: shutil.rmtree(tmp, ignore_errors=True)
def make(d, title, kind='auto', files=False):
    "A restore point of the present state. An automatic one only if the newest does not show the same."
    ready(d); st = _json(os.path.join(d, 'state.json'), {}); F = finished(d) if files else []; pr = print_of(d, st); L = points(d)
    if kind == 'auto' and not files and L and L[0]['print'] == pr: return None
    if kind != 'mine' and files and any(m['print'] == pr and m.get('sign') == _sign(d, F) for m in L): return None
    m = _write(d, os.path.join(d, 'saves'), time.time(), kind, title, st, os.path.join(d, 'parts'), os.path.join(d, 'brief.md'), os.path.join(d, 'approved'), newest_picture(d), F, pr)
    for o in [x for x in points(d) if x['kind'] == 'auto' and x['files']][HEAVY:]: lighter(d, o)
    return m
def lighter(d, m):
    p = place(d, m['id']); shutil.rmtree(os.path.join(p, 'files'), ignore_errors=True); m.update(files=[], sign=[]); m['size'] = sum(os.path.getsize(os.path.join(r, f)) for r, _, N in os.walk(p) for f in N); _put(os.path.join(p, 'point.json'), m)
def now_and_then(d, stage):
    L = points(d)
    if not L or time.time() - L[0]['time'] > MINUTES * 60: return make(d, f'While Muse worked on: {stage}')

def _swap(new, old):
    "Folder new takes the place of folder old."
    away = old + '.away'; shutil.rmtree(away, ignore_errors=True)
    if os.path.isdir(old): os.rename(old, away)
    try: os.rename(new, old)
    except OSError:
        if os.path.isdir(away): os.rename(away, old)
        raise
    shutil.rmtree(away, ignore_errors=True)
def restore(d, id):
    "The character as at this point. The present state becomes a restore point first."
    p = place(d, id); m = _json(os.path.join(p, 'point.json')); now = _json(os.path.join(d, 'state.json'), {}); kept = make(d, f'Before going back to "{m["title"]}"', 'before', files=True); n = os.path.basename(d)
    tmp = os.path.join(d, 'parts.new'); shutil.rmtree(tmp, ignore_errors=True); _copy(os.path.join(p, 'parts'), tmp); _swap(tmp, os.path.join(d, 'parts'))
    if os.path.exists(os.path.join(p, 'brief.md')): shutil.copy(os.path.join(p, 'brief.md'), os.path.join(d, 'brief.md.n')); os.replace(os.path.join(d, 'brief.md.n'), os.path.join(d, 'brief.md'))
    A = os.path.join(p, 'approved')
    if os.path.isdir(A):
        for a in os.listdir(A):
            os.makedirs(os.path.join(d, 'approved', a), exist_ok=True); t = os.path.join(d, 'approved', a, 'parts.new'); shutil.rmtree(t, ignore_errors=True); _copy(os.path.join(A, a, 'parts'), t); _swap(t, os.path.join(d, 'approved', a, 'parts'))
    F = os.path.join(p, 'files')
    for f in finished(d): os.remove(os.path.join(d, f))                                              # they show the other version, and are in the point made just now or an equal one
    for f in m['files']: shutil.copy2(os.path.join(F, f), os.path.join(d, f))
    for f in glob.glob(os.path.join(d, n + '-now.blend*')): os.remove(f)                             # the last build's scene: "Build again" makes it
    box = os.path.join(d, 'inbox.jsonl'); unread = os.path.exists(box) and os.path.getsize(box) > 0
    if unread: os.replace(box, os.path.join(d, 'inbox-set-aside.jsonl'))                             # written for the other version
    st = _json(os.path.join(p, 'state.json'), {}); st.update(AT_REST, build=max(now.get('build', 0), st.get('build', 0)), closed=None, clean=False)
    _put(os.path.join(d, 'state.json'), st)
    src = os.path.join(d, m['sheet']) if m.get('sheet') else ''
    if os.path.exists(src) and src: H = os.path.join(d, 'renders', 'history'); k = f'{len(os.listdir(H)) + 1:04d}-restored.png'; shutil.copy(src, os.path.join(H, k)); shutil.copy(src, os.path.join(d, 'renders', 'sheet.png')); m['shown'] = 'renders/history/' + k
    return m, unread
def forget(d, id): shutil.rmtree(place(d, id))
def close(d, clear=False):
    "The person is finished with this character: one last complete point; the others go only if they said so."
    st = _json(os.path.join(d, 'state.json'), {}); m = make(d, 'Finished', 'mine', files=True); gone = 0
    if clear:
        for o in points(d):
            if o['id'] != m['id']: gone += o['size']; forget(d, o['id'])
    st['closed'] = time.time(); _put(os.path.join(d, 'state.json'), st); return m, gone
