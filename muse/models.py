"""The folder of example models: whatever lies there is read once and its parts can be used on every character.
python models.py HOME CACHE [MODEL]   -> reads what is new and prints what is there"""
import sys, os, json, re, hashlib, subprocess, shutil, time
KINDS = ('.blend', '.fbx', '.glb', '.gltf', '.vrm', '.obj', '.usdz', '.usdc', '.usd', '.stl', '.ply'); ORDER = {k: i for i, k in enumerate(KINDS)}; VERSION = 9
HERE = os.path.dirname(os.path.abspath(__file__))
HELP = """Example models for Muse
=======================

Put 3D models here and Muse learns from them and can use their parts on every character.
In the app: open Models, or drop the file there.

What Muse takes from a model
  - the proportions of the body, as numbers for its own figure
  - hair, clothes, shoes, jewellery and other pieces with their pictures and materials:
    they are fitted to the body of the character Muse is making
  - colours and how the whole is put together

Best: BLEND, then FBX with its picture files, then GLB (they are inside), VRM. OBJ, USDZ, STL and
PLY work, but have no skeleton, so pieces fit less well.
A model with several files (pictures beside it): give it a folder of its own. ZIP and RAR: unpack first.
Name file or folder by what it shows: "steampunk aviator coat.fbx".

Scripts inside a model are never run. Nothing leaves this computer.
Use models you made, bought or may use: the licence of a model also counts for a character that
has parts of it.
"""
def make_home(home):
    os.makedirs(home, exist_ok=True); f = os.path.join(home, 'READ ME.txt')
    if not os.path.exists(f): open(f, 'w', encoding='utf8').write(HELP)
def files(home):
    "Every model once: a folder of its own counts as one, with the best kind of file in it."
    make_home(home); L = []
    for n in sorted(os.listdir(home), key=str.lower):
        p = os.path.join(home, n)
        if n.startswith(('.', '~')): continue
        if os.path.isfile(p):
            if os.path.splitext(n)[1].lower() in KINDS: L.append((os.path.splitext(n)[0], p))
            continue
        F = [os.path.join(r, f) for r, _, X in os.walk(p) for f in X if os.path.splitext(f)[1].lower() in KINDS and not f.startswith(('.', '~'))]
        manifest=os.path.join(p,'sources.json')
        if os.path.isfile(manifest):
            with open(manifest,encoding='utf8') as stream: ordered=json.load(stream)
            if isinstance(ordered,list) and ordered:
                preferred=os.path.normpath(os.path.join(p,ordered[0]))
                if preferred in F: F=[preferred]
                if preferred==os.path.join(p,'palette.style.jpg') and os.path.isfile(preferred): F=[preferred]
        if F: L.append((n, min(F, key=lambda f: (ORDER.get(os.path.splitext(f)[1].lower(),99), -os.path.getsize(f)))))
    seen = {}; out = []
    for n, p in L: k = seen[n.lower()] = seen.get(n.lower(), 0) + 1; out.append((n if k == 1 else f'{n} ({k})', p))
    return out
def place(cache,p):
    from studio_quality import settings
    quality=settings()
    version=str(VERSION) if not quality['pro'] else 'pro-2-'+str(quality['texture'])
    s=os.stat(p)
    key=f'{version}|{os.path.abspath(p).lower()}|{s.st_size}|{s.st_mtime_ns}'
    return os.path.join(cache,hashlib.sha1(key.encode()).hexdigest()[:16])
def known(cache, p):
    d = place(cache, p); f = os.path.join(d, 'model.json')
    if os.path.exists(f): return dict(json.load(open(f, encoding='utf8')), dir=d)
    f = os.path.join(d, 'error.txt'); return dict(error=open(f, encoding='utf8').read(), dir=d) if os.path.exists(f) else None
def sheet(d, M):
    from PIL import Image, ImageDraw, ImageFont
    font = next((ImageFont.truetype(f, 17) for f in (r'C:\Windows\Fonts\msyh.ttc', '/System/Library/Fonts/PingFang.ttc') if os.path.exists(f)), None) or ImageFont.load_default(17); P = [q for q in M['pieces'] if os.path.exists(os.path.join(d, f'piece{q["id"]}.png'))]; c = 4; rows = max(1, -(-len(P) // c)); S = Image.new('RGB', (840 + (c * 252 if P else 0), max(760, rows * 252)), (120, 122, 130)); g = ImageDraw.Draw(S); [S.paste(Image.open(os.path.join(d, n + '.png')).convert('RGB'), (420 * i, 0)) for i, n in enumerate(('front', 'back'))]
    for i, q in enumerate(P): x, y = 840 + i % c * 252 + 4, i // c * 252 + 4; S.paste(Image.open(os.path.join(d, f'piece{q["id"]}.png')).convert('RGB').resize((244, 244)), (x, y)); g.text((x + 6, y + 4), q['name'][:26], (255, 255, 255), font=font, stroke_width=3, stroke_fill=(0, 0, 0))
    S.save(os.path.join(d, 'sheet.jpg'), quality=90)
def own(p):
    "The folder a model has for itself, or nothing if it lies loose among the others."
    d = os.path.dirname(os.path.abspath(p)); up = d; found = ''
    while os.path.dirname(up) != up and os.path.basename(up) != 'model-examples': found = up; up = os.path.dirname(up)
    return found if os.path.basename(up) == 'model-examples' else ''
def read(cache, p, blender, minutes=10):
    "Reads a model with Blender, once. Its own scripts stay off."
    k = known(cache, p)
    if k: return k
    d = os.path.abspath(place(cache, p)); t = f'{d}.part{os.getpid()}'; os.path.isdir(t) and shutil.rmtree(t); os.makedirs(t); src = p
    if p.endswith('.style.jpg'):
        shutil.copyfile(p,os.path.join(t,'sheet.jpg'))
        with open(os.path.join(t,'model.json'),'w') as f:
            json.dump(dict(style_only=True,rig=False,pieces=[],too_large=0),f)
        try: os.replace(t,d)
        except OSError: shutil.rmtree(t,ignore_errors=True)
        return known(cache,p)
    if p.lower().endswith('.vrm'): src = os.path.join(t, 'model.glb'); shutil.copy(p, src)
    try:
        r = subprocess.run([blender, '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P', os.path.join(HERE, 'model_read.py'), '--', os.path.abspath(src), t, own(p)], capture_output=True, text=True, encoding='utf8', errors='replace', timeout=minutes * 60, cwd=t, creationflags=0x08000000 if os.name == 'nt' else 0); out = r.stdout + r.stderr; f = os.path.join(t, 'model.json')
        if not os.path.exists(f): raise ValueError('There are no shapes to be seen in this file.' if 'READ no shapes' in out else ([re.sub(r'^RuntimeError: (Error: )?', '', x).strip() for x in re.findall(r'^(?!Error: script failed)(?:\w*Error|Error:)[^\n]*', out, re.M)] or ['Blender could not open it.'])[-1][:300])
        sheet(t, json.load(open(f, encoding='utf8')))
    except (ValueError, subprocess.TimeoutExpired, OSError) as e: open(os.path.join(t, 'error.txt'), 'w', encoding='utf8').write(f'It took longer than {minutes} minutes.' if isinstance(e, subprocess.TimeoutExpired) else str(e))
    if src != p and os.path.exists(src): os.remove(src)
    try: os.path.isdir(d) and shutil.rmtree(d); os.replace(t, d)
    except OSError: shutil.rmtree(t, ignore_errors=True)                                       # the window and Muse read it at the same time
    return known(cache, p)
def ranked(home, text):
    "The models whose names share most words with the text first, then the newest."
    import tags; G = tags.load(home); W = set(re.findall(r'[a-z]{3,}', text.lower())); return sorted(files(home), key=lambda x: (-len(tags.named(text, G.get(x[0], []))), -len(W & set(re.findall(r'[a-z]{3,}', ' '.join([x[0], *G.get(x[0], [])]).lower()))), -os.path.getmtime(x[1])))
def remove(home, name):
    "Out of the library, but not deleted: it lies in the folder .removed."
    p = dict(files(home)).get(name)
    if not p: raise ValueError('That model is not there any more.')
    top = os.path.join(home, os.path.relpath(p, home).split(os.sep)[0]); d = os.path.join(home, '.removed', time.strftime('%Y%m%d-%H%M%S')); os.makedirs(d, exist_ok=True); shutil.move(top, d)
NAMES = (('floor', 0.), ('ankle', .85), ('calf', 2.6), ('knee', 3.4), ('thigh', 4.7), ('hip', 5.8), ('waist', 6.85), ('chest', 7.6), ('shoulder', 8.3), ('chin', 8.8), ('crown', 10.))
def spot(z): return min(NAMES, key=lambda n: abs(n[1] - z))[0]
def hexed(c, linear=True): f = lambda x: 12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055; return ''.join(f'{round(255 * min(max(f(x) if linear else x, 0), 1)):02x}' for x in c)
def words(name, M, stage):
    "What the model that makes characters is told about one example, for the stage it is at."
    if M.get('style_only'): return f'{name}: diffuse texture reference only. Use colour, paint and surface design. No wearable mesh.'
    L = [f'Example model "{name}", 10 units tall like yours.']; B = M.get('body')
    if 'source_rig' in M:
        src=M['source_rig']
        L.append(f"Original: {len(src['bones'])} bones and {sum(map(len,src['shapes'].values()))} shape channels. Fitted pieces use simplified weights.")
    if B and stage in ('brief', 'body', 'all'): L.append('Its proportions, measured, as values for the body: ' + ', '.join(f'{k}={v}' for k, v in B.items()) + '.')
    want = {'hair': ('hair',), 'outfit': ('worn',), 'details': ('worn', 'held'), 'features': ('worn', 'body'), 'brief': ('hair', 'worn', 'held'), 'all': ('hair', 'worn', 'held')}.get(stage, ()); P = [p for p in M['pieces'] if p['kind'] in want][:14]
    if P:
        import studio_quality
        q=studio_quality.settings()
        if q['pro'] and q['reuse']!='adapt': stage='brief'
        L.append('Pieces of it:' if stage == 'brief' else f'Pieces of it you can put on this character, fitted by themselves: piece("{name}", "NAME"). Optional: name="My name", color="3a4a6a" (another colour; leave out to keep its own), size=1.0, bone="head" (only for a stiff thing).'); L += [f'- "{p["name"]}": {spot(p["hi"][2])} to {spot(p["lo"][2])}' + (f', on {", ".join(p["on"][:3])}' if p['on'] else '') + (f', colour {" ".join(hexed(c) for c in p["colors"][:2])}' if p['colors'] else '') for p in P]
    return '\n'.join(L) if len(L) > 1 else ''
if __name__ == '__main__':
    home, cache = sys.argv[1:3]; b = os.environ.get('BLENDER') or r'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe'
    for n, p in files(home):
        if len(sys.argv) > 3 and sys.argv[3] != n: continue
        t = time.time(); M = read(cache, p, b); print(n, '|', M.get('error') or f'{len(M["pieces"])} pieces, rig {M["rig"]}', '|', round(time.time() - t), 's'); [print(words(n, M, s)) for s in ('body', 'hair', 'outfit') if not M.get('error')]
