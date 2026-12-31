"""Moments from a video, for a model that sees only still pictures. python videos.py VIDEO            -> its length and size
python videos.py VIDEO OUT look|move FROM TO   -> pictures 1.jpg, 2.jpg ... and example.json in the folder OUT. Works offline, with the av add-on."""
import sys, os, json, math, re, hashlib
SIDE = 900                                                                                    # the model sees no more than this
def look_at(f):
    import av
    with av.open(f) as c:
        if not c.streams.video: raise ValueError('There are no pictures in this file.')
        s = c.streams.video[0]; n = float(s.duration * s.time_base) if s.duration else float(c.duration / 1e6) if c.duration else 0
        i = next(moments(c, s, [0.]))[1]
        if not n:                                                                             # some recordings do not say how long they are
            c.seek(0); n = max((float(p.pts * p.time_base) for p in c.demux(s) if p.pts is not None), default=0)
    return dict(seconds=round(n, 2), width=i.width, height=i.height)
def moments(c, s, T):
    "The first picture at or after each time, times rising."
    T = list(T); z = float(s.start_time * s.time_base) if s.start_time else 0.; last = None
    if T[0] > 1: c.seek(int((T[0] + z) / s.time_base), stream=s, backward=True)
    for f in c.decode(s):
        if f.time is None: continue
        last = f
        while T and f.time - z >= T[0] - 1e-3: T.pop(0); yield f.time - z, upright(f)
        if not T: return
    for t in T:
        if last is not None: yield last.time - z, upright(last)
def upright(f):
    i = f.to_image(); r = getattr(f, 'rotation', 0) or 0; return i.rotate(r, expand=True) if r else i.convert('RGB')
def small(i, n): i = i.copy(); i.thumbnail((n, n)); return i
def example(f, out, use, a, b):
    import av, numpy as np
    from PIL import Image, ImageDraw, ImageFont
    n = look_at(f)['seconds']; a = max(0., min(a, n)); b = min(b, n) if b > a else n
    if b - a < .04: a, b = max(0., a - .02), a + .05
    end = max(a, min(b, n - .02)); os.makedirs(out, exist_ok=True); F = []
    T = np.linspace(a, end, 12 if use == 'move' else 32)
    with av.open(f) as c: c.streams.video[0].codec_context.thread_type = 'AUTO'; P = [(t, small(i, SIDE)) for t, i in moments(c, c.streams.video[0], T)]
    grey = [np.asarray(small(i, 240).convert('L'), float) for _, i in P]
    if use == 'look':                                                                         # the sharpest of each quarter, and no two alike
        S = [float(np.var(4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])) for g in grey]; K = []
        for q in np.array_split(np.arange(len(P)), 4):
            k = int(max(q, key=lambda i: S[i]))
            if all(np.abs(grey[k] - grey[j]).mean() > 3 for j in K): K.append(k)
        for j, k in enumerate(K): g = os.path.join(out, f'{j + 1}.jpg'); P[k][1].save(g, quality=92); F.append(os.path.basename(g))
        times = [round(P[k][0], 2) for k in K]; change = None
    else:                                                                                     # twelve moments, evenly apart, four to a picture
        w, h = P[0][1].size; cols = max((1, 2, 4), key=lambda c: min(SIDE / (w * c), SIDE / (h * math.ceil(4 / c)))); rows = math.ceil(4 / cols); k = min(1., SIDE / (w * cols), SIDE / (h * rows)); w, h = max(1, round(w * k)), max(1, round(h * k)); font = ImageFont.load_default(max(16, h // 18))
        for j in range(3):
            o = Image.new('RGB', (w * cols + 4 * (cols - 1), h * rows + 4 * (rows - 1)), (255, 255, 255)); d = ImageDraw.Draw(o)
            for q, (t, i) in enumerate(P[j * 4:j * 4 + 4]): x, y = q % cols * (w + 4), q // cols * (h + 4); o.paste(i.resize((w, h), Image.LANCZOS), (x, y)); d.text((x + 8, y + 5), f'{t - a:.2f} s', (255, 255, 255), font=font, stroke_width=3, stroke_fill=(0, 0, 0))
            g = os.path.join(out, f'{j + 1}.jpg'); o.save(g, quality=92); F.append(os.path.basename(g))
        times = [round(t - a, 2) for t, _ in P]; m = [float(np.abs(x - y).mean()) for x, y in zip(grey, grey[1:])]; top = max(m) or 1; change = [round(x / top, 2) for x in m] if top > .3 else [0.] * len(m)
    e = dict(use=use, start=round(a, 2), end=round(b, 2), files=F, times=times, change=change); json.dump(e, open(os.path.join(out, 'example.json'), 'w', encoding='utf8'), indent=1); return e
def words(e):
    "What the model is told about the pictures of one example."
    s = e['end'] - e['start']
    if e['use'] == 'look': return f'{len(e["files"])} moments of a video, as an example for the look: shapes, cut and layers of the clothes, materials, colours, details, build of the body. Take over what the person asks for, or if they do not say, what fits the character.'
    fast = [f'{a:g} to {b:g} s' for a, b, c in zip(e['times'], e['times'][1:], e['change']) if c > .75]
    return f'12 moments of {s:.1f} seconds of a video, {s / 11:.2f} s apart, four to a picture, to be read left to right, then down; the time stands on each. An example for movement: the order and timing of the poses, how far each part goes, when it is slow or fast, what follows late (hair, cloth, soft parts), how long that swings on and how it settles.' + (f' Most changes between {", ".join(fast)}.' if fast else '')
# ---------- the shared folder: whatever lies there is used without being told
KINDS = ('.mp4', '.mov', '.webm', '.mkv', '.m4v', '.avi')
TOPICS = dict(                                                                                # a word in the name leads a video to the stages it is about
    body='body bodies figure physique build proportions muscle muscles anatomy curves waist hips legs torso', face='face faces head eyes eye lips mouth brows makeup expression',
    hair='hair hairstyle fringe bangs ponytail braid braids bun curls wig', features='tail tails wing wings horn horns scales fur feathers claws ears creature animal dragon',
    outfit='outfit outfits clothes clothing dress skirt coat jacket cape cloak shirt blouse trousers pants boots shoes gloves armor armour robe corset belt uniform costume fabric swimsuit',
    details='detail details jewelry jewellery buckle buttons trim embroidery ornament stitching accessories bag weapon pattern')
WORDS = {w: k for k, v in TOPICS.items() for w in v.split()}
HELP = """Video examples for Muse
=======================

Put videos here and Muse uses them by itself, for every character.

  look       outfits, bodies, faces, hair, details
  movement   animation and physics: walks, gestures, how hair and cloth swing

Name them by what they show. Muse chooses by the name:
  leather belt with pouches.mp4
  long coat in the wind.mp4

Only a part of a video? Put the seconds at the end of the name:
  slow walk 3-7s.mp4          uses second 3 to 7
Without seconds: of a long movement video Muse takes the 4 seconds with the most movement.

Only for one character? Make a folder with the character's name inside look or movement:
  movement/dragon/wing beat.mp4

Muse sees still moments from a video, not the video itself. It gets the one or two that fit
the stage best, and may ask for others by name. They are a help: the brief and
what you write to Muse come first. A video that is taken out of here is no longer used.
MP4, MOV, WEBM, MKV, M4V and AVI work. Nothing leaves this computer.
"""
def make_home(home):
    for k in ('look', 'movement'): os.makedirs(os.path.join(home, k), exist_ok=True)
    f = os.path.join(home, 'READ ME.txt')
    if not os.path.exists(f): open(f, 'w', encoding='utf8').write(HELP)
def seconds(name):
    "'slow walk 3-7s' -> ('slow walk', 3, 7)"
    m = re.search(r'[\s_(\[]*(\d+(?:[.,]\d+)?)\s*(?:s|sec)?\s*(?:-|\u2013|to)\s*(\d+(?:[.,]\d+)?)\s*s(?:ec)?[)\]]*$', name, re.I)
    if not m: return name, None, None
    a, b = (float(x.replace(',', '.')) for x in m.groups()); return (name[:m.start()].strip() or name, a, b) if b > a else (name, None, None)
def tokens(t): return set(re.findall(r'[^\W\d_]{3,}', t.lower()))
PLAIN = set('the and with her his their film video clip long short new old test example movie from this that for look movement'.split())
def stems(W): return {re.sub(r'(ing|es|s)$', '', w) if len(w) > 4 else w.rstrip('s') for w in W - PLAIN}
def library(home, who, stage, text='', others=()):
    "The videos that fit a stage, the best first: about this stage, for this character, words in common with the brief, the newest."
    import tags; G = tags.load(home); use = 'move' if stage in ('poses', 'motion') else 'look'; root = os.path.join(home, 'movement' if use == 'move' else 'look'); L = []; T = stems(tokens(text))
    for r, D, F in os.walk(root):
        rel = [x.lower() for x in os.path.relpath(r, root).replace('\\', '/').split('/') if x != '.']; own = who.lower() in rel
        if not own and any(x in {o.lower() for o in others} for x in rel): D[:] = []; continue
        for f in F:
            n, e = os.path.splitext(f); p = os.path.join(r, f)
            if e.lower() not in KINDS or f.startswith(('.', '~')): continue
            title, a, b = seconds(n); g = G.get(os.path.relpath(p, home).replace('\\', '/'), []); called = tags.named(text, g); W = tokens(' '.join([*rel, title, *g]).replace('-', ' ')); about = {WORDS[w] for w in W - tokens(who) if w in WORDS}
            if use == 'look' and about and not called and stage != 'brief' and stage not in about: continue
            L.append(dict(name=title, path=p, use=use, a=a, b=b, tags=g, called=called, rank=(len(called), own, stage in about, len(stems(W) & T), os.path.getmtime(p))))
    return sorted(L, key=lambda x: x['rank'], reverse=True)
def busiest(f, n, span=4.):
    "The part of a long video with the most movement."
    import av, numpy as np
    k = min(120, max(12, int(n / .5))); T = np.linspace(0, max(0, n - .05), k); G = []; at = []
    with av.open(f) as c:
        c.streams.video[0].codec_context.thread_type = 'AUTO'
        for t, i in moments(c, c.streams.video[0], T): G.append(np.asarray(small(i, 96).convert('L'), float)); at.append(t)
    d = np.array([np.abs(x - y).mean() for x, y in zip(G, G[1:])]); d = np.minimum(d, np.median(d) * 4 + .5)                 # a cut is not movement
    best = max(range(len(d)), key=lambda j: sum(d[q] for q in range(len(d)) if at[j] <= at[q] < at[j] + span) if at[j] + span <= n + .5 else -1); return at[best], min(n, at[best] + span)
def prepared(x, cache):
    "The moments of a video of the folder, made once. None if it cannot be read (it may still be being copied)."
    q = os.stat(x['path']); d = os.path.join(cache, hashlib.sha1(json.dumps([x['path'], q.st_size, int(q.st_mtime), x['use'], 1]).encode()).hexdigest()[:16]); f = os.path.join(d, 'example.json')
    if not os.path.exists(f):
        try:
            a, b = x['a'], x['b']
            if a is None: n = look_at(x['path'])['seconds']; a, b = busiest(x['path'], n) if x['use'] == 'move' and n > 8 else (0, n)
            example(x['path'], d, x['use'], a, b)
        except Exception: return None
    e = json.load(open(f, encoding='utf8')); return dict(e, id=x['name'], name=x['name'], paths=[os.path.join(d, p) for p in e['files']])

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    try: r = look_at(sys.argv[1]) if len(sys.argv) < 3 else example(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]))
    except Exception as e: r = dict(error=str(e) if isinstance(e, ValueError) and 'pictures in this' in str(e) else 'This video could not be read. Save it as an MP4 and try again.', why=f'{type(e).__name__}: {e}')
    print(json.dumps(r))
