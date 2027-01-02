"""Lets a local model in Ollama (Muse Glimmer) make a character with this kit, one stage at a time.

  python muse.py new NAME "the idea" [--ref drawing.png]    start a character
  python muse.py go NAME [--steps N] [--ask commands]      work on the current stage
  python muse.py yes NAME                                   you approve the stage: it is saved, the next one can start
  python muse.py no NAME "what should change"               send it back with your words
  python muse.py tell NAME "words"                          say or ask something; it reads it at its next step
  python muse.py back NAME STAGE                            go back to a stage (nothing is lost)
  python muse.py build NAME                                 build and take pictures again, without the model
  python muse.py film NAME                                  a short film: one turn, a wave, a step
  python muse.py export NAME                                NAME.blend, NAME.fbx and the film
  python muse.py auto NAME                                  everything by itself: all stages, second looks, files and film
  python muse.py status                                     all characters

Everything the model knows is in the character's folder, so you can stop with Ctrl+C at any time and go on with "go".
Your own rules go into rules.py. Settings are in settings.json.
"""
import argparse, base64, ctypes, http.client, io, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import rules, saves, videos, studio_quality
QUALITY=studio_quality.settings()
SET = {**dict(review_rounds=3, retries=4, picture_side=900, show_example=True), **json.load(open(os.path.join(HERE, 'settings.json'), encoding='utf8'))}
CHARS = os.path.join(KIT, 'characters')
VIDEOS = os.path.join(KIT, 'video-examples'); MODELS = os.path.join(KIT, 'model-examples')
def older():
    "Characters from before the features stage: their stage numbers move up by one."
    for n in os.listdir(CHARS) if os.path.isdir(CHARS) else []:
        f = os.path.join(CHARS, n, 'state.json')
        try: st = json.load(open(f, encoding='utf8'))
        except (OSError, ValueError): continue
        if st.get('form', 1) >= 2: continue
        up = lambda i: i + 1 if i >= 4 else i; st['stage'] = up(st['stage'])
        if st.get('kept'): st['kept'].update(at=up(st['kept']['at']), upto=up(st['kept']['upto']))
        A = os.path.join(CHARS, n, 'approved')
        for d in sorted(os.listdir(A), reverse=True) if os.path.isdir(A) else []:
            m = re.fullmatch(r'(\d)-(outfit|details|poses|motion)', d); new_ = m and os.path.join(A, f'{int(m[1]) + 1}-{m[2]}')
            if m and not os.path.exists(new_): os.rename(os.path.join(A, d), new_)
        st['form'] = 2; json.dump(st, open(f, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
read = lambda *p: open(os.path.join(*p), encoding='utf8').read()
def write(text, *p):
    f = os.path.join(*p); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + '.n', 'w', encoding='utf8', newline='\n') as h: h.write(text)
    for i in range(30):                                                                       # the app may be reading it just now
        try: return os.replace(f + '.n', f)
        except PermissionError: time.sleep(.1)
    open(f, 'w', encoding='utf8', newline='\n').write(text); os.remove(f + '.n')
EVENTS = False                                      # True: one line of JSON for each event, for the app
def emit(kind, **k):
    if EVENTS: print(json.dumps(dict(kind=kind, **k), ensure_ascii=False), flush=True)
def say(*a, end='\n'):
    if EVENTS: emit('log', text=' '.join(map(str, a)))
    else: print(*a, end=end, flush=True)

# ---------- stages: what to do, which file, which pictures, when it is done
STAGES = [
 dict(name='brief', files='brief.md', views='', task="""Write brief.md, the plan the next stages work from. Think like a character designer: a clear idea, a limited palette, one or two eye-catching features, and enough parts and small details that the figure looks rich and finished. Every wish in the person's idea must stand in the brief, as strong as they said it. Short lines, no story, about 45 lines. Headings:
# Name and idea (2 lines)
## Style (one word: realistic, anime or cartoon. Realistic: modelled like a person, real skin, strands of hair, real cloth and metal. Anime: as in modern anime games, a sculpted slender body, a drawn face with large eyes, light in clean steps, thin lines. Cartoon: simple smooth forms, flat colours, drawn outlines. Take realistic unless the idea asks for another: anime, manga, game or gacha style means anime; cartoon, toon or comic means cartoon)
## Recognisable by (3 facts you can see)
## Colours (skin, hair, eyes and every garment, each with a six-digit hex code; 2 or 3 main colours, one metal, one accent for stones or small parts)
## Body (values. Realistic style, usual woman: shoulder .84, chest .60, bust 1.0, waist .53, hip .90, arm .18, leg .46, head 1.0, neck 1.0, seat 1.1; usual man: shoulder 1.03, chest .72, bust 0, waist .63, hip .78, arm .21, leg .46, neck 1.3, seat .6. Anime style, usual woman: shoulder .80, chest .56, bust 1.0, waist .47, hip .82, arm .165, leg .41, head 1.10, legs 5.55, neck .88, seat 1.0; usual man: shoulder .98, chest .68, bust 0, waist .59, hip .77, arm .195, leg .45, head 1.05, neck 1.15, seat .6. Cartoon style, usual woman: shoulder .785, chest .515, bust .8, waist .43, hip .84, arm .145, leg .40, head 1.05, neck 1.0. Usual man: shoulder 1.0, chest .66, bust 0, waist .60, hip .78, arm .19, leg .42, neck 1.45, head 1.0. All: heel 0, or .45 for high heels)
## Face (eye colour, size and mood; brows; mouth; what makes this face its own: jaw, chin, cheeks, nose, lips)
## Hair (length, parting, fringe, sides, back, tails or ears)
## Outfit (numbered, from the skin outwards, 6 to 10 garments. For each: material, colour, where it starts and ends as body places, how loose, and its trim or hem)
## Not human (scales, fur, feathers, coat pattern, horns, claws, animal feet, muzzle, tail, wings, snake or fish body: which, where, colour, size. Write none if the character is all human)
## Inside (only if the person asks for organs, bones, muscles or fluids: which systems, which organs hold how much of what. Otherwise write none)
## Details (numbered, 6 to 10: clasps, crests, stones, buckles, pouches, straps, lacing, armour plates, seams, painted shine: on what, where, how big, which metal)
## Guessed (what neither the idea nor the drawing says)
Then call finish."""),
 dict(name='body', files='parts/10_body.py', parts='body', views='front,side,back', task="""Write parts/10_body.py: one call of realistic(...), anime(...) or figure(...) as the brief's style says (figure is the cartoon style), with the skin colour and the body values of the brief. Horns, tails, wings, scales and what is inside come in a later stage, not here.
If the person asks for another figure than the brief describes, choose the values yourself from their words and change the Body section of brief.md to match, so that the later stages know it. Take their words at full strength: "larger" is a clear step, "much larger" goes near the upper limit, and must be plain to see from the front and the side.
Build, look at the proportions, change a value if needed, then finish. The bare head and the missing clothes are right at this stage."""),
 dict(name='face', files='parts/20_face.py', parts='face', views='head_front,head_three,head_side', task="""Write parts/20_face.py: eyes(...) and mouth(...) with the values that give the mood of the brief, ears(...) if the hair leaves them free, and in the realistic style face(...).
Build and look. Check: the expression fits, brows are neither lost nor too heavy. Then finish."""),
 dict(name='hair', files='parts/30_hair.py', parts='hair', views='head_front,head_three,head_side,head_back,front,back', task="""Write parts/30_hair.py: in the realistic style hairstyle(...) alone if one of its styles fits the brief. Otherwise hair_cap(...) first, then fringe(...), then rows of locks for both sides and the back, then tails or extras. Leave the colour out of the rows: they take it from the cap.
Build and look at all six views. Check: no bare skin between fringe, sides and back; the eyes are free; length, parting and shape as in the brief; the ends look as the brief says. Then finish."""),
 dict(name='features', files='parts/35_features.py and parts/36_insides.py', parts='features,insides', views='front,three,back,trunk_inside,cutaway', task="""What is not human, and what is inside. Write parts/35_features.py with everything of the brief's section Not human, and parts/36_insides.py with everything of its section Inside; leave out the file whose section says none.
Build and look at every view. Check: each thing of the brief is there, plain to see and big enough; it grows out of the body and does not float; scales and fur end where clothes begin or run under them; both sides match; wings and tail are clear of the arms and legs. For the inside: every organ asked for is there and in its place, nothing sticks out of the body, the fluids have the right level and colour. Look closer with look, or build with the views inside, inside_side, inside_back, skeleton, muscles, head_inside. Mend, then finish."""),
 dict(name='outfit', files='parts/40_outfit.py', parts='outfit', views='front,three,back,upper,lower_three', task="""Write parts/40_outfit.py: every garment of the brief's Outfit list, from the skin outwards.
Build, then go through the numbered list one by one: is it there, where it should start and end, in its colour, with its trim? Does skin or a lower layer come through, does an edge look cut off, does anything look plain where the brief wants more? Mend, build, look again, then finish."""),
 dict(name='details', files='parts/50_details.py', parts='details,basic', views='front,three,back,upper,lower_three', task="""First compare the brief's Details list with parts/40_outfit.py and the list of what stands already (both are shown below). Many items are there: trim along edges, pleats, hem bands, cuffs, the belt buckle, the pin of a cape, the tie of a ponytail. For each item decide in a word: THERE (leave it; if it is wrong, change it in parts/40_outfit.py, never lay a second one over it) or MISSING.
Then write parts/50_details.py with the missing items only, and at least two seams or painted shines on large plain leather or cloth areas. Few, clear, well placed pieces are better than many. Each piece needs a free spot where it is seen from the front and not hidden by a cape or hair.
Build, then check each item: is it there, on its garment, neither floating nor sunk in, big enough to be seen from the front, upright, and is the whole balanced? Mend, build, look again, then finish."""),
 dict(name='poses', files='any part file', parts='outfit,details,posing', views='raise,sit,step,pose1,pose2,pose3', task="""First write parts/55_poses.py with three own poses that show who this character is (own_pose). Then call build and look at all poses. Mend what tears, stays behind or bends though it is stiff: change its loose, its bone= or its edges. Change only what is wrong; the standing figure must stay as it was approved. Check in your own poses: the weight is over the feet, hands and arms do not go through the body, tail and wings are free. Then finish."""),
 dict(name='motion', files='parts/60_motion.py', parts='motion', views='motion', task="""Write parts/60_motion.py: how the figure moves, and what is soft on it. First the soft things: spring() for bust and seat if she has them, swing() for hair, tail, cape and skirt, whatever this character has. Tails and wings from the features stage swing by themselves; move them with wag() and flap(). Add wind() if it suits the scene. Then a little scene of 12 to 25 seconds that suits the character of the brief: moves one after the other, with calm moments between them, and lively enough (a walk, a turn, a jump or sway) to show how hair, cloth and body swing and settle. End with idle(1.5) or longer. Choose a camera().
Build. You get pictures from the film with their times, and for each soft thing how far it swings in each move. Check: feet and knees natural; nothing goes through anything; hair and cape swing visibly but do not fly; bust and seat move a little in walking (1 to 3 cm), more in a jump, and are still at the end. Look closely at the fast moments with look, its pose set to a time in seconds. Mend, build again, then finish."""),
]

SYSTEM = """You are the modeller of a 3D character pipeline. You make {style} in Blender by writing short part files with a few ready commands. You act only by calling tools. One tool call at a time.
How you work: write the file, call build, read the errors and warnings, look at the picture, mend the worst fault with edit_file, build again. Same fault after two tries: use another method. When a change made things worse, undo it. When you are not sure what you see, look closer with look before you change or finish anything. The commands bring the craft: sculpted forms, folds, streaks, carved metal. You bring the design: which pieces, where, how big, which colours. Don't build by hand from basic shapes what a command makes. Call finish when the checks of the stage are met; the person then decides.
Everything you need for the stage is in these messages: don't look round in folders first. Start by writing the file of the stage. Be brief when thinking. Don't explain; act."""

def tool(name, text, **props):
    need = [k for k, v in props.items() if not v.startswith('(optional)')]
    return {'type': 'function', 'function': {'name': name, 'description': text, 'parameters': {'type': 'object', 'properties': {k: {'type': 'string', 'description': v} for k, v in props.items()}, 'required': need}}}
TOOLS = [
 tool('write_file', 'Write a whole file of the character: brief.md or parts/NN_name.py.', file='for example parts/10_body.py', content='the complete text'),
 tool('edit_file', 'Replace one passage of a file. old must occur exactly once.', file='the file', old='exact text now', new='text instead'),
 tool('read_file', 'Read a file of the character or of the kit. The files of your stage are shown to you already.', file='for example brief.md or cerberus/TODO.md'),
 tool('build', 'Build all parts in Blender. Returns errors, warnings, sizes and a picture.', views='(optional) comma list of: front, side, back, three, three_back, head_front, head_side, head_three, head_back, upper, upper_three (close from neck to thighs), lower, lower_three, raise, sit, step, pose1 to pose6 (own poses), motion (pictures from the film), and with something inside: inside, inside_side, inside_back, skeleton, muscles, cutaway, trunk_inside, head_inside'),
 tool('look', 'A large close picture of one spot, from any side. Builds first, changes nothing.', angle='from where: 0 front, 90 her left, 180 back, -90 her right, -40 three-quarter', height='the middle of the picture: a place such as chest, waist-.2, knee, or a number', size='how much it shows: 1 is a head, 2 the chest, 4 half the figure', pose='(optional) raise, sit, step, pose1 to pose6, or a time in the motion in seconds, such as 4.5'),
 tool('undo', 'Bring the part files back as they were at an earlier build of this character.', build='the number of the build, as build told you'),
 tool('run', 'Run a command in Git Bash, starting in the folder of your character (parts/, brief.md); the kit is in "$KIT". Rarely needed: only for what the other tools cannot do.', command='the command'),
 tool('finish', 'The stage is done. Only after a build without errors.', summary='what was made, and what is still imperfect'),
]

MORE = tool('see_example', 'Shows moments of another video from the person\'s folder of examples. Only if its name promises help with what you make now.', video='its name, as listed')
BACK = tool('go_back', 'Only when the person asks for a change that belongs to an earlier stage: goes back there. The later work is kept and fitted afterwards.', stage='brief, body, face, hair, features (tails, horns, scales, wings, organs), outfit, details or poses', change='what should change, in the person\'s words')

# ---------- Ollama
def ollama(path, body=None, stream=False):
    q = urllib.request.Request(SET['ollama'] + path, None if body is None else json.dumps(body).encode(), {'Content-Type': 'application/json'})
    for k in range(SET['retries'] + 1):
        try: r = urllib.request.urlopen(q, timeout=SET['timeout_minutes'] * 60); return r if stream else json.load(r)
        except urllib.error.HTTPError as e: why = f'Ollama refused: {e.code} {e.read().decode(errors="replace")[:400]}'; last = e.code < 500
        except (OSError, http.client.HTTPException) as e: why = f'Ollama does not answer at {SET["ollama"]}. Start the Ollama app and try again. ({getattr(e, "reason", e)})'; last = False
        if last or k == SET['retries']: sys.exit(why)
        say(f'  {why}\n  Trying again ({k + 1} of {SET["retries"]})'); wake(); time.sleep(SET.get('retry_seconds', 10) * (k + 1))
def wake():
    "Starts Ollama if it is not running."
    if '127.0.0.1' not in SET['ollama'] and 'localhost' not in SET['ollama']: return
    try: urllib.request.urlopen(SET['ollama'] + '/api/version', timeout=5).read(); return
    except (OSError, http.client.HTTPException): pass
    f = os.path.expandvars(r'%LOCALAPPDATA%\Programs\Ollama\ollama.exe'); f = f if os.path.exists(f) else shutil.which('ollama')
    if f: subprocess.Popen([f, 'serve'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000 if os.name == 'nt' else 0)

def ask(messages, tools, **o):
    "One answer. If Ollama breaks off in the middle, it is asked again."
    provider = SET.get('provider', 'ollama')
    if provider != 'ollama':
        import providers
        emit('busy', text=f'Waiting for {providers.LABELS.get(provider, provider)}')
        try:
            reply = providers.request(provider, messages, tools, SET['timeout_minutes'] * 60)
        except (OSError, ValueError, subprocess.SubprocessError, TypeError, AttributeError, KeyError) as e:
            print(f'{provider}: {e}', file=sys.stderr)
            raise SystemExit(42)
        if reply['content']:
            emit('delta', of='content', text=reply['content'])
            if not EVENTS: say(reply['content'])
        return reply, {}
    for k in range(SET['retries'] + 1):
        try: return ask_once(messages, tools, **o)
        except (OSError, http.client.HTTPException, json.JSONDecodeError, Broken) as e:
            if k == SET['retries']: sys.exit(f'Ollama: {e}')
            say(f'\n  The answer broke off ({type(e).__name__}: {str(e)[:200]}). Asking again ({k + 1} of {SET["retries"]})'); wake(); time.sleep(SET.get('retry_seconds', 10) * (k + 1))
class Broken(Exception): pass

def ask_once(messages, tools, temperature=None, limit=None):
    "One answer, shown while it is written. Gives the message and its figures."
    m = {'role': 'assistant', 'content': '', 'thinking': ''}; calls = []; stat = {}; t0 = time.time(); shown = ''
    body = dict(model=SET['model'], messages=messages, **({'tools': tools} if tools else {}), stream=True, think=SET['think'], keep_alive=SET['keep_loaded'],
                options=dict(num_ctx=SET['context'], num_predict=limit or SET['longest_answer'], temperature=SET['temperature'] if temperature is None else temperature, num_thread=SET['threads']))
    if QUALITY['device']!='auto': body['options']['num_gpu']=0 if QUALITY['device']=='cpu' else 999
    for line in ollama('/api/chat', body, True):
        d = json.loads(line)
        if d.get('error'): raise Broken(d['error'])
        q = d.get('message', {})
        for k in ('thinking', 'content'):
            if q.get(k):
                emit('delta', of=k, text=q[k])
                if EVENTS: m[k] += q[k]; continue
                if shown != k: say(f'\n  [{"thinks" if k == "thinking" else "says"} after {time.time() - t0:.0f} s] ', end=''); shown = k
                m[k] += q[k]; say(q[k], end='')
        calls += q.get('tool_calls') or []
        if d.get('done'): stat = d
    if not stat: raise Broken('no end of the answer came')
    if not EVENTS: say()
    if calls: m['tool_calls'] = calls
    if not m['thinking']: m.pop('thinking')
    rate = lambda a, b: stat.get(a, 0) / max(stat.get(b, 0) / 1e9, 1e-6)
    emit('stat', seconds=round(time.time() - t0), read=stat.get('prompt_eval_count', 0), wrote=stat.get('eval_count', 0), speed=round(rate('eval_count', 'eval_duration'), 1), context=SET['context'])
    if not EVENTS: say(f'  ({time.time() - t0:.0f} s; read {stat.get("prompt_eval_count", 0)} tokens, wrote {stat.get("eval_count", 0)} at {rate("eval_count", "eval_duration"):.1f}/s)')
    return m, stat

# ---------- one worker at a time, whether started here or in the app. Windows frees the lock by itself when the program ends
LOCK = os.path.join(HERE, '.working')
def lock(name=None):
    "Looking holds the lock for an instant too, so a refusal only counts when it lasts: about 5 seconds for taking it, a fifth of a second for looking."
    for i in range(26 if name else 5):
        if i: time.sleep(.2 if name else .05)
        r = try_lock(name)
        if r is (True if name else None): return r
    return r
def try_lock(name=None):
    "With a name: takes the lock, gives False if another program has it. Without: gives the name of the character being worked on, or None."
    f = open(LOCK, 'r+b' if os.path.exists(LOCK) else 'w+b', buffering=0)
    try:
        f.seek(1000)
        if os.name == 'nt': import msvcrt; msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.seek(0); who = f.read(200).decode('utf8', 'replace').strip('\0 \n'); f.close(); return False if name else who or 'another character'
    if not name: f.close(); return None
    f.seek(0); f.write(name.encode()[:190].ljust(200)); lock.held = f; return True

class Box:
    "The messages that wait for the model. Only one program at a time has them in hand: on Windows two could move the same file at once."
    def __init__(s, d): s.f = os.path.join(d, 'inbox.jsonl')
    def __enter__(s):
        s.h = open(s.f + '.lock', 'a+b', buffering=0)
        for i in range(200):
            try:
                s.h.seek(0)
                if os.name == 'nt': import msvcrt; msvcrt.locking(s.h.fileno(), msvcrt.LK_NBLCK, 1)
                else: import fcntl; fcntl.flock(s.h, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return s
            except OSError: time.sleep(.02)
        s.h.close(); raise OSError('the messages are in use')
    def __exit__(s, *a): s.h.close()                                                          # closing frees it
    def read(s): return [json.loads(x) for x in open(s.f, encoding='utf8') if x.strip()] if os.path.exists(s.f) else []
    def put(s, L):
        if L: write(''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in L), s.f)
        elif os.path.exists(s.f): os.remove(s.f)

# ---------- memory: the model and Blender may not fit together
def free_gb():
    if os.name != 'nt': return os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 2**30
    class S(ctypes.Structure): _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in 'tp ap tpf apf tv av ax'.split()]
    s = S(); s.len = ctypes.sizeof(S); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); return s.ap / 2**30
def make_room():
    if SET.get('provider', 'ollama') != 'ollama': return
    if free_gb() >= SET['blender_needs_gb']: return
    say(f'  only {free_gb():.1f} GB free: the model makes room for Blender'); ollama('/api/generate', dict(model=SET['model'], keep_alive=0))
    for _ in range(30):
        if free_gb() >= SET['blender_needs_gb']: break
        time.sleep(1)

# ---------- Blender
def paths():
    "Reads the kit's paths.sh, so that there is one place for them."
    t = read(KIT, 'paths.sh'); b = os.environ.get('BLENDER') or re.search(r'BLENDER:-([^}]+)\}', t)[1]; b = re.sub(r'^/([a-zA-Z])/', lambda m: m[1].upper() + ':/', b)
    b = b if os.path.exists(b) else shutil.which('blender'); return b or sys.exit('Blender was not found; correct paths.sh')
def bash():
    for b in (r'C:\Program Files\Git\bin\bash.exe', os.path.expandvars(r'%LOCALAPPDATA%\Programs\Git\bin\bash.exe'), shutil.which('bash')):
        if b and os.path.exists(b): return b
def unread(folder):
    "Example models that a part uses and that were not read yet, or not by this version."
    try:
        t = ''.join(read(folder, 'parts', f) for f in os.listdir(os.path.join(folder, 'parts')) if f.endswith('.py'))
        if 'piece(' not in t: return
        import models; c = os.path.join(HERE, '.cache', 'models')
        for n, p in models.files(MODELS):
            if n.lower() in t.lower() and models.known(c, p) is None: say(f'  reading the example model "{n}"'); models.read(c, p, paths())
    except OSError as e: say(f'  the example models could not be read: {e}')
def blender(folder, views, save='-', fbx='', again=False,variant="clothed"):
    most = SET["blender_minutes"] * (8 if 'film' in views else 1)                          # a film of 20 seconds is 600 pictures
    if QUALITY['pro'] and fbx: most=max(most,4320)
    args=[]
    if QUALITY['pro']:
        most=max(most, 2880 if 'film' in views else 240)
        args=['-t',str(QUALITY['threads'])]
    env={**os.environ,'MUSE_VARIANT':variant}
    out = os.path.join(folder, 'renders' if variant=='clothed' else 'renders/'+variant); rep = os.path.join(out, 'report.json'); os.makedirs(out, exist_ok=True)
    if os.path.exists(rep): os.remove(rep)
    make_room(); unread(folder); t = time.time()
    try: r = subprocess.run([paths(), '-b', *args, '--factory-startup', '--python-exit-code', '1', '-P', os.path.join(HERE, 'build.py'), '--', folder, out, views, save] + ([fbx] if fbx else []), env=env, capture_output=True, text=True, encoding='utf8', errors='replace', timeout=most * 60)
    except subprocess.TimeoutExpired: return {'errors': [f'Blender was stopped after {most} minutes: something in the newest change takes far too long. Undo it or make it simpler.'], 'warnings': [], 'objects': [], 'pictures': []}
    if not os.path.exists(rep) and not again: say('  Blender stopped without a result; once more'); return blender(folder, views, save, fbx, True, variant)
    if not os.path.exists(rep): return {'errors': ['Blender stopped: ' + '\n'.join((r.stdout + r.stderr).strip().splitlines()[-12:])], 'warnings': [], 'objects': [], 'pictures': []}
    d = json.load(open(rep, encoding='utf8')); d['seconds'] = round(time.time() - t); d['pictures'] += strips(out, d.get('strips') or []); return d
def strips(out, S):
    "Moments of the film, three beside each other, with their times."
    from PIL import Image, ImageDraw, ImageFont
    N = []
    for k, L in enumerate(S):
        I = [Image.open(os.path.join(out, n + '.png')).convert('RGBA') for n, _ in L]; w, h = I[0].size; o = Image.new('RGBA', (w * len(I), h), (228, 228, 230, 255))
        for i, (a, (_, t)) in enumerate(zip(I, L)): o.alpha_composite(a, (w * i, 0)); ImageDraw.Draw(o).text((w * i + 10, 8), f'{t} s', (0, 0, 0, 255), font=ImageFont.load_default(26))
        N.append(f'motion{k + 1}'); o.save(os.path.join(out, N[-1] + '.png'))
    return N

def sheet(folder, names, ref=None):
    "The pictures side by side, the drawing first."
    from PIL import Image, ImageDraw
    P = ([('drawing', ref)] if ref else []) + [(n.rstrip('_'), os.path.join(folder, 'renders', n + '.png')) for n in names]; H = SET['picture_height']; I = []
    for n, f in P:
        a = Image.open(f).convert('RGBA'); a = a.resize((max(1, round(a.width * H / a.height)), H), Image.LANCZOS); b = Image.new('RGB', a.size, (228, 228, 230)); b.paste(a, (0, 0), a); ImageDraw.Draw(b).text((5, 4), n, (0, 0, 0)); I.append(b)
    if not I: return None
    S = Image.new('RGB', (sum(i.width for i in I), H)); x = 0
    for i in I: S.paste(i, (x, 0)); x += i.width
    f = os.path.join(folder, 'renders', 'sheet.png'); S.save(f); return f
def encoded(f, longest=None):
    from PIL import Image
    i = Image.open(f).convert('RGB'); i.thumbnail((longest or SET['picture_width'],) * 2); b = io.BytesIO(); i.save(b, 'PNG'); return base64.b64encode(b.getvalue()).decode()

def large(f, crop=None):
    "One view as large as the model can use: the empty margin is cut off."
    from PIL import Image
    i = Image.open(f).convert('RGBA'); i = i.crop(crop) if crop else i.crop(i.getchannel('A').getbbox() or (0, 0, *i.size)); b = Image.new('RGB', i.size, (228, 228, 230)); b.paste(i, (0, 0), i); k = SET['picture_side'] / max(b.size); b = b.resize((max(1, round(b.width * k)), max(1, round(b.height * k))), Image.LANCZOS) if k < 1 else b; o = io.BytesIO(); b.save(o, 'PNG'); return base64.b64encode(o.getvalue()).decode()
def pictures(folder, names): return [(n.rstrip('_'), large(f)) for n in names for f in [os.path.join(folder, 'renders', n + '.png')] if os.path.exists(f)]
def numbered(P): return ', '.join(f'{i + 1} = {n}' for i, (n, _) in enumerate(P))

def encode(folder, out, fps=24):
    "Pictures renders/film/f*.png -> an mp4, with the av add-on (no ffmpeg needed)."
    import av, glob
    from PIL import Image
    F = sorted(glob.glob(os.path.join(folder, 'renders', 'film', 'f*.png')))
    if not F: return None
    with av.open(out, 'w', options={'movflags': 'faststart'}) as c:
        w, h = (x - x % 2 for x in Image.open(F[0]).size); s = c.add_stream('libx264', rate=fps); q = s.codec_context; q.width, q.height, q.pix_fmt, q.options = w, h, 'yuv420p', {'crf': '18'}
        for f in F:
            i = Image.open(f).convert('RGBA'); b = Image.new('RGB', i.size, (228, 228, 230)); b.paste(i, (0, 0), i)
            for p in s.encode(av.VideoFrame.from_image(b.crop((0, 0, w, h)))): c.mux(p)
        for p in s.encode(): c.mux(p)
    return out

def facts(d):
    L = [f'{len(d["errors"])} errors, {len(d["warnings"])} warnings, {len(d["objects"])} objects, {d.get("triangles", 0)} triangles, height z {d.get("height")}']
    if d.get('quality'):
        stats=d['quality']
        L.append('Rig and mesh checks: '+json.dumps({**stats,'shapes':len(stats['shapes'])}))
    if d.get('heights'): L.append('heights: ' + ', '.join(f'{k} {v}' for k, v in d['heights'].items()))
    L += d.get('motion') or []
    if d.get('inside'): L.append('inside: ' + ', '.join(sorted({re.sub(r'[.][LR]$', '', n) for n in d['inside']}))); L += ['filled: ' + ', '.join(d['filled'])] if d.get('filled') else []
    L += ['ERROR ' + e for e in d['errors'][:6]] + ['warning: ' + w for w in d['warnings'][:10]]
    O = [o for o in d['objects'] if not o['name'].endswith(('.R', ' back', ' lining', ' edge', ' lines', ' stitching', ' eyelets', ' inlay', ' stud', ' flap'))]
    L += [f'{o["name"]}: x {o["x"][0]}..{o["x"][1]}, y {o["y"][0]}..{o["y"][1]}, z {o["z"][0]}..{o["z"][1]}' for o in O[:SET['objects_listed']]]
    if len(O) > SET['objects_listed']: L.append(f'... and {len(O) - SET["objects_listed"]} more')
    return '\n'.join(L)

def style(folder, stage=None):
    "realistic or cartoon. The body stage follows the brief, every later one the body that was made."
    f = [os.path.join(folder, *p) for p in (('parts', '10_body.py'), ('brief.md',))]; body, brief = (read(x) if os.path.exists(x) else '' for x in f); body = re.sub(r'#.*', '', body); brief = re.sub(r'(?m)^(#+[^\n(]*)\([^\n]*\)', r'\1', brief)
    made = 'realistic' if re.search(r'\brealistic\s*\(', body) else 'anime' if re.search(r'\banime\s*\(', body) else 'cartoon' if re.search(r'\bfigure\s*\(', body) else None
    q = re.search(r'^#+[^\n]*\bStyle\b([^\n]*\n?[^\n]*)', brief, re.M | re.I); said = None if not q else next((k for k, p in (('realistic', 'realistic'), ('anime', 'anime|manga'), ('cartoon', 'cartoon|toon')) if re.search(p, q[1], re.I)), None)
    return (said or made if stage == 'body' else made or said) or ('cartoon' if brief else 'realistic')      # briefs from before there was a choice are cartoon
STYLES = dict(realistic='a realistic figure, as in a modern game or film,', anime='a figure as in modern anime games,', cartoon='a stylised anime-like figure')
def guide(g, look='cartoon'):
    "The commands for this stage only: a short guide is read better."
    end = dict(realistic='_real', anime='_anime').get(look, ''); real = look == 'realistic'; p = re.split(r'<!-- (\w+) -->\n', read(HERE, 'COMMANDS.md')); d = dict(zip(p[1::2], p[2::2])); f = os.path.join(HERE, 'examples', g['name'] + end + '.py'); f = f if end and os.path.exists(f) else os.path.join(HERE, 'examples', g['name'] + '.py')
    def part(k): return d[k] if not end or k + end not in d else d[k + end] + d[k] if k != 'body' and (k == 'outfit' or not real) else d[k + end]
    return p[0] + ''.join(part(k) for k in g['parts'].split(',')) + (f'\nFinished work for other characters. Learn how pieces are layered and combined, and how many it takes; do not copy the design, colours or numbers:\n```python\n{read(f)}```' if SET['show_example'] and os.path.exists(f) else '')

saves.STAGES = [g['name'] for g in STAGES]
def point(folder, title, kind='auto', files=False, often=False):
    "A restore point. If it cannot be made, the work goes on."
    try: m = saves.now_and_then(folder, title) if often else saves.make(folder, title, kind, files)
    except Exception as e: say(f'  no restore point could be made: {type(e).__name__}: {e}'); return None
    if m: say(f'  restore point: {m["title"]}'); emit('point')
    return m

# ---------- one character
class Character:
    def __init__(s, name):
        s.name = name; s.dir = os.path.join(CHARS, name); f = os.path.join(s.dir, 'state.json')
        if not os.path.exists(f): sys.exit(f'There is no character called {name!r}. Start one: python muse.py new {name} "the idea"')
        s.st = json.load(open(f, encoding='utf8')); s.stage = STAGES[s.st['stage']] if s.st['stage'] < len(STAGES) else None
    def save(s): write(json.dumps(s.st, indent=1, ensure_ascii=False), s.dir, 'state.json')
    def log(s, what, data): open(os.path.join(s.dir, 'log.jsonl'), 'a', encoding='utf8').write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), stage=s.st['stage'], what=what, data=data), ensure_ascii=False) + '\n')
    def chat(s, who, text='', **k):
        "What the person sees in the app: kept for good, unlike the model's own memory."
        e = dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), who=who, text=text, stage=s.stage['name'] if s.stage else 'finished', **k); open(os.path.join(s.dir, 'chat.jsonl'), 'a', encoding='utf8').write(json.dumps(e, ensure_ascii=False) + '\n'); emit('chat', entry=e)
    def mail(s):
        "Messages the person sent while the model was working."
        if not os.path.exists(os.path.join(s.dir, 'inbox.jsonl')): return []
        try:
            with Box(s.dir) as b: L = b.read(); b.put([])
        except OSError: return []                                                                # at the next step then
        if L: emit('read')
        return L
    def keep(s):
        "After a stage was made again: the later work comes back. What the change cannot touch stays approved, the rest is fitted to it."
        k = s.st.get('kept')
        if not k or k['at'] != s.st['stage'] - 1: return
        s.st['kept'] = None; at = STAGES[k['at']]['name']; src = os.path.join(s.dir, k['dir'], 'parts'); back_ = []
        for f in sorted(os.listdir(src)):
            if not os.path.exists(os.path.join(s.dir, 'parts', f)): shutil.copy(os.path.join(src, f), os.path.join(s.dir, 'parts', f)); back_.append(f)
        n = s.st['stage']; free = {'body': ('face', 'hair', 'features'), 'face': ('hair', 'features', 'outfit', 'details', 'poses', 'motion'), 'hair': ('features', 'outfit', 'details', 'poses', 'motion'), 'features': ('outfit', 'details', 'poses', 'motion'), 'details': ('poses', 'motion'), 'poses': ('motion',)}.get(at, ())
        while n < k['upto'] and STAGES[n]['name'] in free: n += 1
        s.st['stage'] = n; s.stage = STAGES[n] if n < len(STAGES) else None
        if s.stage and at in ('brief', 'body', 'outfit') and any(f'parts/{f}' in s.stage['files'] for f in back_): s.st['wish'] = [f'The {at} was changed after this file was made. Your file from before is below. Build first, then fit it to the new {at}: every piece must follow the new shape, cover what it should, and neither pinch, gap, float nor let anything come through.']
        s.todo(f'{at} was made again; kept from before: {", ".join(back_) or "nothing"}')
    def nothing_there(s):
        "An all-human character with nothing inside needs no features stage."
        if s.stage is not None and s.stage['name'] == 'hair' and s.st['stage'] < len(STAGES) and STAGES[s.st['stage']]['name'] == 'features' or s.st['stage'] < len(STAGES) and STAGES[s.st['stage']]['name'] == 'features':
            t = read(s.dir, 'brief.md') if os.path.exists(os.path.join(s.dir, 'brief.md')) else ''; f = lambda h: (re.search(r'(?ims)^#+[^\n]*' + h + r'[^\n]*\n(.*?)(?=^#|\Z)', t) or [None, ''])[1].strip(' \n-*.').lower(); own = any(p.startswith(('35_', '36_')) for p in s.parts())
            if not own and re.match(r'(none|nothing|no\b)', f('not human')) and re.match(r'(none|nothing|no\b)', f('inside')): s.st['stage'] += 1; s.stage = STAGES[s.st['stage']]; s.todo('features: skipped, the character is all human and nothing inside was asked for')
    def todo(s, text): open(os.path.join(s.dir, 'TODO.md'), 'a', encoding='utf8').write(f'- {time.strftime("%Y-%m-%d %H:%M")} {text}\n')
    def path(s, f):
        "A path the model gives: in the character's folder, or in the kit if it exists only there."
        a = os.path.normpath(os.path.join(s.dir, f)); b = os.path.normpath(os.path.join(KIT, f)); return b if not os.path.exists(a) and os.path.exists(b) else a
    def example(s, id):
        d = os.path.join(s.dir, 'references', 'examples', id); f = os.path.join(d, 'example.json')
        if not re.fullmatch(r'[\w-]+', id) or not os.path.exists(f): return None
        e = json.load(open(f, encoding='utf8')); return dict(e, id=id, paths=[os.path.join(d, x) for x in e['files']])
    def fitting(s):
        "The person's video examples for this stage, the newest first: looks until the details, movement for poses and motion."
        use = 'move' if s.stage['name'] in ('poses', 'motion') else 'look'; return [dict(e, note=x.get('note', '')) for x in reversed(s.st.get('examples') or []) if (e := s.example(x['id'])) and e['use'] == use][:2] if SET['look_at_pictures'] else []
    def shelf(s):
        "The person's folder of videos: used without being told. (those shown now, the names of the others)"
        if not SET['look_at_pictures']: return [], []
        try:
            videos.make_home(VIDEOS); b = os.path.join(s.dir, 'brief.md'); t = ' '.join([s.st['idea'], *(s.st.get('wish') or [])] + ([read(b)] if os.path.exists(b) else []))
            L = videos.library(VIDEOS, s.name, s.stage['name'], t, os.listdir(CHARS)); E = []; room = 2 - len(s.fitting())
            while L and len(E) < room:
                x = L.pop(0)
                emit('busy', text='Muse looks at your video examples'); e = videos.prepared(x, os.path.join(HERE, '.cache', 'videos'))
                if e: E.append(e)
                else: say(f'  the video "{x["name"]}" could not be read')
            return E, [x['name'] for x in L[:20]]
        except Exception as e: say(f'  the folder of video examples could not be used: {e}'); return [], []
    def t_see_example(s, video):
        videos.make_home(VIDEOS); L = videos.library(VIDEOS, s.name, s.stage['name'], '', os.listdir(CHARS)); x = next((x for x in L if x['name'].lower() == str(video).strip().strip('"').lower()), None); e = x and videos.prepared(x, os.path.join(HERE, '.cache', 'videos'))
        if not e: return 'There is no such video. ' + ('Names: ' + ', '.join(x['name'] for x in L[:20]) if L else ''), None
        s.showing = e; return f'The video "{e["name"]}": {videos.words(e)}', e['paths'][0]
    def parts(s): d = os.path.join(s.dir, 'parts'); return sorted(f for f in os.listdir(d) if f.endswith('.py')) if os.path.isdir(d) else []
    ref = property(lambda s: os.path.join(s.dir, s.st['ref']) if s.st.get('ref') else None)

    def library(s):
        "The person's folder of 3D models: what can be learned and used from them at this stage. (text, pictures)"
        try:
            import models, tags; b = os.path.join(s.dir, 'brief.md'); said = ' '.join([s.st['idea'], *(s.st.get('wish') or [])] + ([read(b)] if os.path.exists(b) else [])); G = tags.load(MODELS); L = models.ranked(MODELS, said); T, P = [], []; c = os.path.join(HERE, '.cache', 'models')
            if QUALITY['pro']:
                anime=style(s.dir)=='anime' or (s.stage['name']=='brief' and re.search('anime|gacha|manga',said,re.I))
                priority='hysilens|anime' if anime else 'irelia|akali|artoria|realistic'
                L.sort(key=lambda x:(not tags.named(said,G.get(x[0],[])),not re.search(priority,x[0],re.I)))
                L=L[:2 if QUALITY['hardware']=='compact' else 4]
            for n, p in L[:12]:
                M = models.known(c, p)
                if M is None: emit('busy', text=f'Reading the example model "{n}"'); make_room(); M = models.read(c, p, paths())
                if M.get('error'): say(f'  the example model "{n}" could not be read: {M["error"]}'); continue
                t = models.words(n, M, s.stage['name']) if len(T) < 4 else ''
                g = tags.named(said, G.get(n, []))
                if g: t = (t or models.words(n, M, 'all')) + f'\nThe person asked for this one: {" ".join("#" + x for x in g)}.'
                if t: T.append(t); P.append((n, os.path.join(M['dir'], 'sheet.jpg')))
            return '\n\n'.join(T), P[:2]
        except Exception as e: say(f'  the folder of example models could not be used: {e}'); return '', []
    def start(s, again=False):
        "A small, fresh conversation made from the files. Also used when the old one gets too long."
        g = s.stage; look = style(s.dir, g['name']); T = [SYSTEM.replace('{style}', STYLES[look] if g['name'] != 'brief' else 'realistic, anime or cartoon figures')]
        if QUALITY['pro']:
            T.append(studio_quality.direction(look,s.st['idea'],QUALITY))
            if QUALITY['topology']=='original': look='cartoon'; T.append('Use figure() for the procedural body regardless of the style. Use colour and detail to follow the desired finish.')
        if g['name'] != 'brief': T.append(guide(g, look))
        if rules.TEXT.strip(): T.append('Rules of the person you work for. They come first:\n' + rules.TEXT.strip())
        U = [f'Character: {s.name}. The idea, in the person\'s words: {s.st["idea"]}']
        if g['name'] != 'brief': U.append('brief.md:\n' + read(s.dir, 'brief.md'))
        if s.st.get('report') and g['name'] not in ('brief', 'body'): U.append('The model now:\n' + s.st['report'])
        U.append(f'STAGE "{g["name"]}" (file: {g["files"]})\n{g["task"]}')
        if s.st.get('wish'): U.append('The person looked at this stage and wants this changed. Do exactly this first: ' + ' / '.join(s.st['wish']) + '\n(If brief.md says otherwise, change that line of brief.md too: the later stages read it.)')
        if g['name'] == 'details' and '40_outfit.py' in s.parts():
            have = [o['name'] for o in s.st.get('built') or [] if o.get('file', '') < '50' and not re.search(r'\.R$| (trim|lining|lines|stitching|edge|under|gem|sole|heel)(\.L)?$', o['name'])]
            U.append('parts/40_outfit.py, finished in the stage before. You may change it where a detail there is wrong:\n```python\n' + read(s.dir, 'parts', '40_outfit.py') + '```' + ('\nWhat stands already: ' + ', '.join(n[:-2] if n.endswith('.L') else n for n in have) if have else ''))
        mine = [f for f in s.parts() if f'parts/{f}' in g['files']] if g['name'] != 'poses' else s.parts()
        for f in mine: U.append(f'parts/{f} as it is now:\n```python\n{read(s.dir, "parts", f)}```')
        if g['name'] == 'brief' and os.path.exists(os.path.join(s.dir, 'brief.md')): U.append('brief.md as it is now:\n' + read(s.dir, 'brief.md'))
        lib, sheets = s.library()
        if lib: U.append('The person\'s example models show the quality they want. They are a help, not an order: the idea and the brief come first. Use what fits, change its colour to suit, make the rest yourself.\n' + lib)
        if again: U.append('You have been working on this for a while. Go on from here: build, look, mend the worst fault, or finish.')
        u = {'role': 'user', 'content': '\n\n'.join(U)}
        if s.ref and SET['look_at_pictures']: u['images'] = [encoded(s.ref)]; u['content'] += '\n\nThe attached picture is the drawing to follow.' if not s.fitting() else '\n\nThe first attached picture is the drawing to follow.'
        if SET['look_at_pictures'] and s.st.get('shape_sheet') and os.path.isfile(s.path(s.st['shape_sheet'])):
            u.setdefault('images',[]).append(encoded(s.path(s.st['shape_sheet'])))
            u['content']+='\nUse the additional reconstructed front, side and top views for proportions. Ignore reconstruction artifacts and prioritize the drawing.'
        for e in s.fitting(): P = e['paths'][:4 if len(s.fitting()) == 1 else 2 if e['use'] == 'look' else 3]; u['images'] = u.get('images', []) + [encoded(p, SET['picture_side']) for p in P]; u['content'] += f'\n\nThe next {len(P)} attached pictures: {videos.words(e)}' + (f' The person wrote with it: "{e["note"]}"' if e['note'] else '')
        E, more = s.shelf(); s.st['more'] = bool(more)
        for e in E: P = e['paths'][:4 if len(E) + len(s.fitting()) == 1 else 2 if e['use'] == 'look' else 3]; u['images'] = u.get('images', []) + [encoded(p, SET['picture_side']) for p in P]; u['content'] += f'\n\nThe next {len(P)} attached pictures are from the person\'s folder of examples, "{e["name"]}": {videos.words(e)} It is a help, not an order: the idea, the brief and what the person writes come first. Take over what fits them; leave it if nothing does.'
        if more: u['content'] += '\n\nMore videos in the folder of examples, to be seen with see_example: ' + ', '.join(f'"{n}"' for n in more)
        if E and not again: s.chat('note', 'Looks at your video examples: ' + ', '.join(e['name'] for e in E))
        if sheets and SET['look_at_pictures'] and not again:
            for n, f in sheets: u['images'] = u.get('images', []) + [encoded(f, SET['picture_side'])]; u['content'] += f'\n\nThe next attached picture shows the example model "{n}": from the front, the back, and its pieces with their names.'
            s.chat('note', 'Looks at your example models: ' + ', '.join(n for n, _ in sheets))
        s.st['messages'] = [{'role': 'system', 'content': '\n\n'.join(T)}, u]; s.st['told'] = 0; s.save()
    def record(s):
        "Every text the model is given goes into log.jsonl word for word (what a tool answered is there already)."
        M = s.st['messages']
        for q in M[s.st.get('told', 0):]:
            if q['role'] in ('system', 'user'): s.log('prompt', dict(role=q['role'], content=q['content'], pictures=len(q.get('images') or [])))
        s.st['told'] = len(M)

    # ---------- the tools
    def do(s, name, a):
        if name == 'build' and s.stage and isinstance(a, dict):                                   # the views the stage needs are always there
            V = [x for x in s.stage['views'].split(',') if x]; a = dict(a, views=','.join((V + [x.strip() for x in str(a.get('views') or '').split(',') if x.strip() and x.strip() not in V])[:6]))
        "Runs one tool. Gives (text, picture or None)."
        no = rules.check(name, a, s)
        if no: return f'Not done, a rule of the person forbids it: {no}', None
        f = getattr(s, 't_' + name, None)
        if not f: return f'There is no tool {name!r}. Tools: ' + ', '.join(t['function']['name'] for t in TOOLS), None
        try: return f(**a)
        except TypeError as e: return f'Wrong inputs for {name}: {e}', None
        except (OSError, UnicodeError, subprocess.TimeoutExpired) as e: return f'{name} failed: {e}', None
    def _put(s, file, text):
        if file.endswith('.py'):
            try: compile(text, file, 'exec')
            except SyntaxError as e: write(text, s.path(file)); s.st['clean'] = False; return f'Saved {file}, but Python cannot read line {e.lineno}: {e.msg}: {(e.text or "").strip()}', None
        write(text, s.path(file)); s.st['clean'] = not file.endswith('.py') and s.st.get('clean', False); return f'Saved {file} ({len(text.splitlines())} lines).' + (' Now call build.' if file.endswith('.py') else ''), None
    def t_write_file(s, file, content):
        m = re.fullmatch(r'\s*```\w*\n(.*?)\n?```\s*', content, re.S); return s._put(file, (m[1] if m else content).rstrip() + '\n')
    def t_edit_file(s, file, old, new):
        t = open(s.path(file), encoding='utf8').read(); n = t.count(old)
        return s._put(file, t.replace(old, new)) if n == 1 else (f'Nothing changed: old occurs {n} times in {file}, it must be exactly once. ' + ('Copy more of the text around it.' if n else 'Read the file and copy it exactly, or write the whole file.'), None)
    def t_read_file(s, file): t = open(s.path(file), encoding='utf8').read(); return t[:SET['longest_result']] + ('\n[cut here]' if len(t) > SET['longest_result'] else ''), None
    def t_run(s, command):
        b = bash()
        if not b: return 'Git Bash was not found.', None
        r = subprocess.run([b, '-lc', command], cwd=s.dir, capture_output=True, text=True, encoding='utf8', errors='replace', timeout=SET['command_minutes'] * 60, env={**os.environ, 'CHERE_INVOKING': '1', 'KIT': KIT.replace(os.sep, '/')}); t = (r.stdout + r.stderr).strip()
        s.st['clean'] = False; return f'exit {r.returncode}\n' + (t if len(t) < SET['longest_result'] else t[:800] + '\n[...]\n' + t[-SET['longest_result'] + 800:]), None
    def t_build(s, views=''):
        emit('busy', text='Blender builds and takes pictures'); d = blender(s.dir, views or (s.stage['views'] if s.stage else '') or 'front,side,back,three', os.path.join(s.dir, s.name + '-now.blend')); s.st['report'] = facts(d); s.st['clean'] = bool(d['objects']) and not d['errors']; s.st['clean_build'] = [s.st['stage'], s.st.get('build', 0) + 1] if s.st['clean'] else s.st.get('clean_build'); s.st['built'] = d['objects']
        p = sheet(s.dir, d['pictures'], s.ref) if d['pictures'] else None
        if p: h = os.path.join(s.dir, 'renders', 'history'); os.makedirs(h, exist_ok=True); k = f'{len(os.listdir(h)) + 1:04d}-{s.stage["name"] if s.stage else "finished"}.png'; shutil.copy(p, os.path.join(h, k)); s.picture = 'renders/history/' + k
        s.views = list(d['pictures']); n = s.st['build'] = s.st.get('build', 0) + 1; b = os.path.join(s.dir, 'old', 'builds', str(n)); shutil.copytree(os.path.join(s.dir, 'parts'), b, dirs_exist_ok=True) if os.path.isdir(os.path.join(s.dir, 'parts')) else None
        s.save()
        if s.st['clean']: point(s.dir, f'Build {n}')
        say(f'  built in {d.get("seconds", "?")} s'); return s.st['report'] + f'\nThis was build {n}.', p
    def t_look(s, angle, height, size='2', pose=''):
        import ast
        a, z = (float(str(x).strip()) for x in (angle, size)); pose = str(pose or '').strip(); h = str(height).replace(' ', '')
        if not re.fullmatch(r'[a-z_]*[+-]?\d*\.?\d*', h) or not h: return 'height is a place such as "chest" or "waist-.2", or a number', None
        pose = re.sub(r'\s*s(ec\w*)?$', '', pose) if re.match(r'\d', pose) else pose
        if pose not in ('', 'raise', 'sit', 'step') and not re.fullmatch(r'pose[1-6]|\d+\.?\d*', pose): return 'pose is raise, sit, step, pose1 to pose6, a time in seconds such as 4.5, or leave it out', None
        emit('busy', text='Blender takes a close picture'); d = blender(s.dir, f'look:{a:g}:{h}:{min(max(z, .3), 11):g}:{pose}')
        if d['errors'] or 'look' not in d['pictures']: return '\n'.join(d['errors'] + d['warnings']) or 'No picture came.', None
        s.views = ['look']; p = os.path.join(s.dir, 'renders', 'look.png'); hd = os.path.join(s.dir, 'renders', 'history'); os.makedirs(hd, exist_ok=True); k = f'{len(os.listdir(hd)) + 1:04d}-look.png'; shutil.copy(p, os.path.join(hd, k)); s.picture = 'renders/history/' + k; return f'A closer picture: from {a:g} degrees, at {h}.', p
    def t_undo(s, build):
        b = os.path.join(s.dir, 'old', 'builds', re.sub(r'\D', '', str(build)) or '-')
        if not os.path.isdir(b): return f'There is no build {build}. The newest is {s.st.get("build", 0)}.', None
        mine = [f for f in os.listdir(b) if s.stage['name'] == 'poses' or f'parts/{f}' in s.stage['files']]
        for f in mine: shutil.copy(os.path.join(b, f), os.path.join(s.dir, 'parts', f))
        s.st['clean'] = False; return f'{", ".join(mine) or "Nothing"} as at build {build}. Now call build.', None

    def review(s):
        "A second look with fresh eyes: large single pictures, the brief, a strict list. Gives the faults, or an empty text."
        g = s.stage['name']; V = {'body': [('front', 'side', 'back', 'three')], 'face': [('head_front', 'head_three', 'head_side')], 'hair': [('head_front', 'head_three', 'head_side', 'head_back')], 'poses': [('raise', 'sit', 'step')], 'motion': [('motion',)]}.get(g, [('front', 'three', 'side', 'back'), ('upper', 'upper_three', 'lower', 'lower_three')])
        L = {'body': 'the shape, not the sizes: sizes are set by numbers and measured. Smooth outlines from neck to shoulder, waist to hip, hip to thigh; knees, calves and ankles; no ledges, dents, seams or stick-like limbs. The bare head and missing clothes are right.',
             'face': 'both eyes alike and in place, brows, mouth, the mood. The bald head is right at this stage.',
             'hair': 'both eyes free, no bald gaps between fringe, sides and back, natural uneven tips, length and parting, no single hairs that float, no knots or broad blunt lumps in the fringe, a long tail hangs in a soft curve and not like a board.',
             'poses': 'nothing tears, stays behind, stretches or comes through where limbs bend.',
             'motion': 'these are moments of one film, with their times. Posture and balance natural in every moment, feet on the floor except in a jump, knees bend forward, nothing goes through anything, hair and cloth hang or swing as real ones would. The lines are the floor.'}.get(g, 'each garment and item of the brief: is it there, does it start and end where it should, right colour; it follows the body and covers what it should; no skin or lower layer comes through: search every garment for spots, slits or streaks in the colour of the layer or trim under it; skirts and coats hang close to the hips and do not stand off like a box; a cape for one shoulder lies on one shoulder only; soles and heels fit the shoe; no gap between pieces that should meet; nothing floats, nothing is a mere ring or bar where a real object is meant; left and right belong together; no large plain area.')
        d = blender(s.dir, ','.join(v for q in V for v in q)); F = []
        if d['errors']: return 'The build has errors: ' + '; '.join(d['errors'][:3])
        aim = os.path.join(KIT, 'cerberus', 'renders', 'whole.png'); A = []
        if QUALITY['pro'] and s.ref:
            A=[('the approved design reference; compare shape, proportions and characteristic details',large(s.ref))]
        elif QUALITY['pro'] and g in ('face','hair','outfit','details'):
            _,examples=s.library()
            A=[('style benchmark only: '+n,large(path)) for n,path in examples[:1] if os.path.isfile(path)]
        elif g in ('outfit', 'details') and os.path.exists(aim):
            from PIL import Image
            w, h = Image.open(aim).size; A = [('another finished character, only to show how clean and rich the work should be', large(aim, (0, 0, round(w * .44), h)))]
        for q in V:
            P = pictures(s.dir, d['pictures'] if g == 'motion' else [v if v != 'raise' else 'raise_' for v in q]) + (A if q is V[0] else [])
            m = [{'role': 'system', 'content': 'You inspect 3D characters made by someone else, before a customer sees them. You are strict, exact and fair: you report what is really visible, never what you expect. You do not praise.'},
                 {'role': 'user', 'content': f'brief.md:\n{read(s.dir, "brief.md")}\n\n' + f'This is stage "{g}"; later stages are still missing, that is no fault' + (' (the brief\'s Details list is made next)' if g == 'outfit' else '') + f'.\nPictures: {numbered(P)}.\nLook at each picture by itself, from top to bottom. Check: {L}\nFirst write one short line per picture: what you really see. Then one line for each fault, the worst first, at most 5, in this form:\nFAULT: picture, where, what is wrong, what it should be\nOnly faults that a customer would notice. If there is none, write: NO FAULTS', 'images': [b for _, b in P]}]
            [s.log('prompt', dict(role=x['role'], content=x['content'], pictures=len(x.get('images') or []), review=True)) for x in m]; emit('step', n=1, of=1, stage=g + ', second look'); say(f'\n--- {s.name}: a second look at "{g}"'); a, _ = ask(m, None, temperature=.2, limit=SET.get('longest_look', 4000)); s.log('review', a); F += s.confirm(re.findall(r'^\W*FAULT\W*\s*(.+)$', a['content'], re.M)[:5], P)
        return '\n'.join(f'{i + 1}. {x.strip()}' for i, x in enumerate(F[:8]))
    def confirm(s, F, P):
        "Each fault is held against the pictures once more, so that work is not spoilt for a fault that is not there."
        if not F: return F
        L = '\n'.join(f'{i + 1}. {x.strip()}' for i, x in enumerate(F))
        m = [{'role': 'system', 'content': 'You check claims about pictures. Some claims are wrong. You only trust what is visible.'},
             {'role': 'user', 'content': f'Pictures: {numbered(P)}.\nSomeone claims these faults:\n{L}\nFor each claim look at the named spot and say in a few words what is there. Then give the verdict, one line for each claim, in this form:\nCLAIM 1: TRUE or FALSE', 'images': [b for _, b in P]}]
        [s.log('prompt', dict(role=x['role'], content=x['content'], pictures=len(x.get('images') or []), review=True)) for x in m]; say(f'\n--- {s.name}: are these faults really there?'); a, _ = ask(m, None, temperature=.2, limit=SET.get('longest_look', 4000)); s.log('review', a)
        no = {int(n) for n, v in re.findall(r'CLAIM\W*(\d+)\W+(TRUE|FALSE)', a['content'], re.I) if v.upper() == 'FALSE'}
        return [x for i, x in enumerate(F) if i + 1 not in no]
    def second_look(s):
        "After finish. True: the work goes on, because faults were found."
        if s.stage['name'] == 'brief' or not SET['look_at_pictures'] or s.st.get('looked', 0) >= (max(5,SET['review_rounds']) if QUALITY['pro'] else SET['review_rounds']): s.st.pop('looking', None); return False
        s.st['looking'] = True; s.save(); f = s.review(); s.st['looked'] = s.st.get('looked', 0) + 1; s.st.pop('looking', None); s.st.pop('last', None)
        s.chat('muse', 'Second look with fresh eyes: ' + ('these faults are left\n' + f if f else 'no faults found.'))
        if not f: s.save(); return False
        s.st['done'] = None
        if not s.st.get('messages'): s.start()
        s.st['messages'].append({'role': 'user', 'content': f'Not finished yet. Someone with fresh eyes looked at large pictures of your work and found:\n{f}\nTake them one by one, the worst first: look at the spot with look, and if the fault is there, mend it and build. If one is not true, leave it. Then call finish again.'}); s.save(); return True

    def t_go_back(s, stage, change):
        "The person wants something that belongs to an earlier stage: the model goes there by itself."
        N = [g['name'] for g in STAGES[:s.st['stage']]]
        if not (s.st.get('talk') or s.st.get('wish')): return 'go_back is only for a wish of the person. Do the work of this stage.', None
        if stage not in N: return 'stage is one of ' + ', '.join(N) + '. What belongs to the present stage you change here.', None
        said = [w for w in (s.st.get('wish') or []) if not w.startswith('The ')][-1:]; k = s.st.get('kept'); whole = s.st.pop('reopened', None); s.save(); back(argparse.Namespace(name=s.name, stage=stage)); s.__init__(s.name)
        if k and s.st.get('kept'): s.st['kept']['upto'] = max(s.st['kept']['upto'], k['upto'])
        if whole and s.st.get('kept'): s.st['kept']['upto'] = len(STAGES)                     # it was finished: untouched stages stay approved
        s.st['wish'] = said + ([change] if change not in said else []); s.st['moved'] = True; s.save(); s.todo(f'{stage}: the person said: "{" / ".join(said) or change}"'); return f'You are now at the stage "{stage}". The later work is kept and comes back afterwards.', None
    def t_finish(s, summary):
        if QUALITY['pro'] and QUALITY['wardrobe']=='layers' and s.stage['name']=='outfit':
            if '40_outfit.py' not in s.parts() or 'outer_layer(' not in read(s.dir,'parts','40_outfit.py'):
                return 'Separate inner and outer clothing with outer_layer() in 40_outfit.py and rebuild.', None
        if s.stage['name'] == 'brief':
            if not os.path.exists(os.path.join(s.dir, 'brief.md')): return 'Not finished: brief.md is not there yet.', None
        elif not s.st.get('clean'): return 'Not finished: call build first and mend its errors.', None
        elif s.stage['name'] != 'poses' and not any(f'parts/{f}' in s.stage['files'] for f in s.parts()): return f'Not finished: {s.stage["files"]} is not there yet.', None
        w = [x for x in (s.st.get('report') or '').splitlines() if x.startswith('warning: ') and (s.stage['name'] == 'motion' or not x.startswith('warning: motion:'))]
        if w and s.st.get('warned') != w: s.st['warned'] = w; return 'Not finished: the last build still has warnings. Mend them, or call finish again if you looked and they do no harm.\n' + '\n'.join(w), None
        s.st['done'] = summary; return 'Finished.', None

    def called(s, text):
        "What the person means by #tag: (words, pictures)"
        try:
            import tags, models; W, P = [], []; c = os.path.join(HERE, '.cache', 'models'); G = tags.load(MODELS); V = tags.load(VIDEOS)
            for n, p in models.files(MODELS):
                g = tags.named(text, G.get(n, []))
                if not g or len(W) > 2: continue
                M = models.known(c, p)
                if M is None: emit('busy', text=f'Reading the example model "{n}"'); make_room(); M = models.read(c, p, paths())
                if M.get('error'): W.append(f'#{g[0]}: the example model "{n}" could not be read ({M["error"]}). Tell the person.'); continue
                W.append(f'#{g[0]} is this: ' + models.words(n, M, 'all')); P.append(os.path.join(M['dir'], 'sheet.jpg'))
            for k, T in V.items():
                g = tags.named(text, T); p = os.path.join(VIDEOS, *k.split('/'))
                if not g or len(P) > 4 or not os.path.exists(p): continue
                t, a, b = videos.seconds(os.path.splitext(os.path.basename(p))[0]); e = videos.prepared(dict(name=t, path=p, use='move' if k.startswith('movement/') else 'look', a=a, b=b), os.path.join(HERE, '.cache', 'videos'))
                if e: W.append(f'#{g[0]} is this: {videos.words(e)}'); P += e['paths'][:3]
            return W, P
        except Exception as e: say(f'  the tags could not be used: {e}'); return [], []
    def hear(s, L):
        for x in L:
            tagged, sheets = s.called(x['text'])
            E = [e for i in x.get('examples') or [] if (e := s.example(i))]
            if E:
                s.st['examples'] = (s.st.get('examples') or []) + [dict(id=e['id'], note=x['text'][:600]) for e in E]
                x = dict(x, text=x['text'] + ''.join(f'\n[Attached: {videos.words(e)}]' for e in E) + '\n[Look at these pictures first. Then write what you take from them into brief.md, under the heading "From the examples", in 3 to 6 short lines with sizes, colours or seconds: you will not see the pictures for ever.' + (' What belongs to a later stage only goes into brief.md; it is shown to you again there.' if s.st['stage'] < len(STAGES) - 1 else '') + ']')
            said = x['text']
            if tagged: x = dict(x, text=x['text'] + ''.join(f'\n[{t}]' for t in tagged) + '\n[Use these for what the person asks. If it belongs to a later stage, write it into brief.md with its #tag: then you get it again there.]')
            s.st['messages'].append({'role': 'user', 'content': 'The person writes to you: ' + x['text'] + '\n(If it is a question, answer in plain words without a tool. If they want something changed, change it now, build and look.' + (' If it belongs to an earlier stage (' + ', '.join(g['name'] for g in STAGES[:s.st['stage']]) + '), call go_back with that stage instead.' if s.st['stage'] else '') + ')', **({'images': ([encoded(s.path(x['picture']))] if x.get('picture') else []) + [encoded(p, SET['picture_side']) for p in [p for e in E for p in e['paths']] + sheets][:6]} if (x.get('picture') or E or sheets) and SET['look_at_pictures'] else {})}); s.st['talk'] = True; s.st['wish'] = (s.st.get('wish') or [])[-5:] + [said if tagged else x['text']]
        if L: s.save()

    def go(s, steps, ask_before='nothing', refuse=None):
        if not s.st.get('stage') and not s.ref and SET.get('checkpoint'):
            import generation
            emit('busy',text='Generating the local reference image')
            try:
                s.st['ref']=generation.generate(s.dir,s.st['idea'],SET,emit)
                s.save()
                s.chat('note','Local reference generated.',picture=s.st['ref'])
            except Exception as error:
                print(str(error),file=sys.stderr)
                raise SystemExit(42)
        if not s.st.get('stage') and SET.get('shape') and not s.st.get('shape_sheet'):
            import generation
            emit('busy',text='Reconstructing local 3D reference')
            try:
                s.st['shape_sheet']=generation.reconstruct(s.dir,s.ref,SET,emit)
                s.save()
                s.chat('note','3D reference saved in references/shape.glb',picture=s.st['shape_sheet'])
            except Exception as error:
                print(str(error),file=sys.stderr)
                raise SystemExit(42)
        s.st.pop('closed', None)
        if not s.stage: say('All stages are approved. Next: python muse.py export ' + s.name + '   (or go back to a stage: python muse.py back ' + s.name + ' STAGE)'); return
        first = [] if s.st.get('waiting') else s.mail()                                                # an action that waits comes first
        if first and s.st.get('done'): s.st['was_done'] = s.st['done']; s.st['done'] = None
        if s.st.get('done') and s.st.get('looking'): s.second_look()
        if s.st.get('done'): say(f'Stage "{s.stage["name"]}" waits for you: python muse.py yes {s.name}   or   python muse.py no {s.name} "what should change"'); return
        if not s.st.get('messages'): s.start()
        if first: s.hear(first)
        silent = 0
        for n in range(1, steps + 1):
            M = s.st['messages']; wait = s.st.pop('waiting', None)
            if not wait and n > 1: s.hear(s.mail())
            if not wait:
                say(f'\n--- {s.name}, stage "{s.stage["name"]}", step {n} of {steps}')
                emit('step', n=n, of=steps, stage=s.stage['name']); s.record(); m, stat = ask(M, TOOLS + ([MORE] if s.st.get('more') else []) + ([BACK] if s.st['stage'] and (s.st.get('talk') or s.st.get('wish')) else [])); M.append(m); s.log('model', m); calls = m.get('tool_calls') or []
                if m.get('thinking') or m['content'].strip(): s.chat('muse', m['content'].strip(), thinking=m.get('thinking', '').strip())
                if not calls and s.st.get('talk') and m['content'].strip():                          # it answered the person: now it is their turn
                    s.st['talk'] = False
                    if s.st.get('was_done'): s.st['done'] = s.st.pop('was_done')
                    if s.st.pop('reopened', None): s.st.update(stage=len(STAGES), done=None, messages=None, wish=None); s.stage = None
                    s.save(); emit('turn'); say('\n  It has answered you. Your turn.'); return
                if calls: s.st['talk'] = False; s.st.pop('was_done', None)
                if any(c['function']['name'] in ('write_file', 'edit_file', 'build', 'finish') for c in calls): s.st.pop('reopened', None)
                if not calls:
                    silent += 1; cut = stat.get('done_reason') == 'length'
                    if silent > 2: say('  It answered three times without using a tool. Stopped; "go" tries again from the files.'); s.st['messages'] = None; s.save(); return
                    M.append({'role': 'user', 'content': 'Your answer was cut off because it was too long. Write a shorter file.' if cut else 'Act by calling a tool. If the stage is done, call finish.'}); s.save(); continue
                silent = 0; wait = calls
                if ask_before == 'everything' or ask_before == 'commands' and any(c['function']['name'] in ('build', 'run', 'look') for c in calls): s.st['waiting'] = calls; s.save(); [say(f'\n  WAITS: {c["function"]["name"]} {json.dumps(c["function"]["arguments"], ensure_ascii=False)}') for c in calls]; s.chat('waits', '', calls=[c['function'] for c in calls]); say('  "go" carries this out.'); return
            pics = []
            for c in wait:
                k, a = c['function']['name'], c['function'].get('arguments') or {}
                say(f'  > {k} {a.get("file") or a.get("views") or a.get("command") or a.get("summary") or ""}'); s.picture = None; emit('doing', name=k, args=a); text, pic = (f'The person said no to this: {refuse}', None) if refuse else s.do(k, a); s.chat('tool', text, name=k, args=a, picture=s.picture); say('    ' + text.replace('\n', '\n    ')); s.log('tool', dict(name=k, args=a, result=text))
                same = s.st.get('last') == [k, a, text]; s.st['last'] = [k, a, text]
                M.append({'role': 'tool', 'tool_name': k, 'content': text + ('\nThis is the same call with the same result as before. Do something else.' if same else '')})
                if pic: pics.append(pic)
            refuse = None
            s.save(); point(s.dir, s.stage['name'], often=True)
            if s.st.pop('moved', None): s.start(); continue
            if s.st.get('done') and s.second_look(): continue
            if s.st.get('done'):
                s.todo(f'{s.stage["name"]}: finished by the model. {s.st["done"]}'); s.chat('done', s.st['done']); s.st['messages'] = None; s.save()
                say(f'\nStage "{s.stage["name"]}" is ready for you. Look at {os.path.join(s.dir, "brief.md" if s.stage["name"] == "brief" else "renders" + os.sep + "sheet.png")}\nThen: python muse.py yes {s.name}   or   python muse.py no {s.name} "what should change"'); return
            seen = s.__dict__.pop('showing', None)
            if seen and SET['look_at_pictures'] and k == 'see_example': M.append({'role': 'user', 'content': f'The moments of "{seen["name"]}". Take over what fits the brief, then go on with your work.', 'images': [encoded(p, SET['picture_side']) for p in seen['paths'][:3]]})
            elif pics and SET['look_at_pictures']:
                for q in M[2:]:
                    if q.pop('images', None): q['content'] = '[an older picture]'
                P = pictures(s.dir, s.views[:5]); P = ([('the drawing', encoded(s.ref, SET['picture_side']))] if s.ref else []) + [('the example from the video, for comparison', encoded(e['paths'][0], SET['picture_side'])) for e in s.fitting()[:1] if s.views != ['look']] + P; M.append({'role': 'user', 'content': f'Pictures: {numbered(P)}. ' + ('Look closely at this spot. Is it right? If not, mend it.' if s.views == ['look'] else 'Look at each by itself. Compare them with the brief, line by line, and look for what is odd to a stranger: gaps, things that float or start nowhere, a shape other than described. Name the worst fault and mend it. Finish only when nothing worth mending is left.'), 'images': [b for _, b in P]})
            if sum(len(json.dumps(q, ensure_ascii=False)) if 'images' not in q else len(q['content']) + 4000 * len(q['images']) for q in M) / 3.2 > SET['context'] * .7: say('  its memory is nearly full: starting a fresh one from the files'); s.start(True)
            s.save()
        say(f'\nStopped after {steps} steps; nothing is lost. "go" continues.')

# ---------- what the person can do
def new(a):
    if not re.fullmatch(r'[\w-]+', a.name): sys.exit('The name may hold letters, digits, - and _ only.')
    d = os.path.join(CHARS, a.name)
    if os.path.exists(d): sys.exit(f'{a.name} exists already.')
    if a.ref and not os.path.isfile(a.ref): sys.exit(f'The drawing {a.ref} was not found.')
    for k in ('parts', 'renders', 'approved', 'references'): os.makedirs(os.path.join(d, k))
    ref = 'references/drawing' + os.path.splitext(a.ref)[1].lower() if a.ref else None
    if ref: shutil.copyfile(a.ref, os.path.join(d, ref))
    write(json.dumps(dict(idea=a.idea, ref=ref, stage=0, form=2,production={k:QUALITY[k] for k in ('quality','topology','reuse','wardrobe')}), indent=1, ensure_ascii=False), d, 'state.json'); write(f'# {a.name}\nGoal: {a.idea}\n\n', d, 'TODO.md'); say(f'Made {d}\nNext: python muse.py go {a.name}')
def yes(a):
    c = Character(a.name)
    if not c.stage: sys.exit('Everything is approved already.')
    if not c.st.get('done'): sys.exit(f'Stage "{c.stage["name"]}" is not finished yet: python muse.py go {a.name}')
    d = os.path.join(c.dir, 'approved', f'{c.st["stage"] + 1}-{c.stage["name"]}'); os.makedirs(d, exist_ok=True); shutil.copytree(os.path.join(c.dir, 'parts'), os.path.join(d, 'parts'), dirs_exist_ok=True)
    for f in ('brief.md', 'renders/sheet.png'):
        if os.path.exists(os.path.join(c.dir, f)): shutil.copy(os.path.join(c.dir, f), d)
    c.todo(f'{c.stage["name"]}: APPROVED'); c.chat('approved', f'You approved "{c.stage["name"]}".'); c.st.update(was_done=None, talk=False, waiting=None, stage=c.st['stage'] + 1, done=None, wish=None, messages=None, last=None, clean=False, looked=0, looking=None, warned=None); g = c.stage['name']; c.keep(); c.nothing_there(); c.save(); point(c.dir, f'You approved: {g}')
    say(f'Approved and saved in {d}\nNext: ' + (f'python muse.py go {a.name}   (stage "{STAGES[c.st["stage"]]["name"]}")' if c.st['stage'] < len(STAGES) else f'python muse.py export {a.name}'))
def no(a):
    c = Character(a.name); c.stage or sys.exit('Everything is approved already.'); c.todo(f'{c.stage["name"]}: the person said: "{a.words}"'); c.st.update(done=None, messages=None, looked=0, looking=None, warned=None, wish=(c.st.get('wish') or []) + [a.words]); c.save(); say(f'Noted. Next: python muse.py go {a.name}')
def put_in(c, e):
    with Box(c.dir) as b: b.put(b.read() + [e])
def tell(a):
    c = Character(a.name)
    if lock() != a.name: point(c.dir, 'Before your message: ' + (a.words if len(a.words) < 60 else a.words[:57] + '...'))
    shut = c.st.pop('closed', None)
    if shut: c.save()
    if not c.stage: c.st.update(stage=len(STAGES) - 1, done=None, messages=None, wish=None, reopened=True, looked=0, looking=None, warned=None); c.stage = STAGES[-1]; c.save()          # a finished character is opened again
    X = [i for i in (getattr(a, 'example', None) or []) if c.example(i)]; e = dict(text=a.words, **({'picture': a.picture} if a.picture else {}), **({'examples': X} if X else {}), **({'closed': shut} if shut else {})); put_in(c, e); c.chat('you', a.words, picture=a.picture, **({'examples': [f'references/examples/{i}/{f}' for i in X for f in c.example(i)['files']]} if X else {})); say(f'It reads this at its next step: python muse.py go {a.name}')
def unsend(a):
    "Takes back the newest message, if the model has not read it. Who moves the box first has it, so it is never half read."
    c = Character(a.name)
    with Box(c.dir) as b:
        L = b.read(); e = L.pop() if L else None; b.put(L)
    if not e: sys.exit('Muse has read it already, so it cannot be taken back. Stop Muse, or use the tab Restore.')
    c = Character(a.name)
    if not L and not lock() == a.name:                                                       # nothing else was asked: at rest again, as before the message
        if c.st.pop('reopened', None): c.st.update(stage=len(STAGES), done=None, messages=None, wish=None); c.stage = None
        if e.get('closed'): c.st['closed'] = e['closed']
        c.save()
    c.chat('unsent', '', of=e['text']); print('TAKEN ' + json.dumps(e, ensure_ascii=False))
def back(a):
    "Back to a stage: its files return to what you approved before it, later ones go to old/."
    c = Character(a.name); N = [g['name'] for g in STAGES]; a.stage in N or sys.exit('Stages: ' + ', '.join(N)); i = N.index(a.stage); i <= c.st['stage'] or sys.exit('That stage has not been reached yet.')
    point(c.dir, f'Before going back to the stage {a.stage}')
    old = os.path.join(c.dir, 'old', time.strftime('%Y%m%d-%H%M%S')); os.makedirs(old); shutil.copytree(os.path.join(c.dir, 'parts'), os.path.join(old, 'parts'))
    src = os.path.join(c.dir, 'approved', f'{i + 1}-{a.stage}', 'parts')                              # as it was when this stage was approved, or as it is now
    if os.path.isdir(src): shutil.rmtree(os.path.join(c.dir, 'parts')); shutil.copytree(src, os.path.join(c.dir, 'parts'))
    k = c.st['stage']; kept = dict(dir=os.path.relpath(old, c.dir), at=i, upto=k) if i < k else None
    c.st.update(looked=0, looking=None, warned=None, kept=kept, stage=i, done=None, messages=None, wish=None, waiting=None, was_done=None, talk=False, last=None, clean=False); c.stage = STAGES[i]; c.save(); c.todo(f'went back to {a.stage}; the later work is in {os.path.relpath(old, c.dir)}'); c.chat('note', f'Back to "{a.stage}". The later work is kept in {os.path.relpath(old, c.dir)}.'); say('Done.')
def build(a): c = Character(a.name); c.picture = None; t, p = c.t_build(a.views or ''); c.save(); c.chat('tool', t, name='build', args={}, picture=c.picture); say(t); say(p or 'no picture')
def wardrobe(c,d):
    if not QUALITY['pro'] or QUALITY['wardrobe']!='layers': return []
    import tempfile
    if d['errors']: raise ValueError('Fix the master before generating the wardrobe.')
    previous=set(d['wardrobe'])
    files=[]
    with tempfile.TemporaryDirectory(dir=c.dir,prefix='.wardrobe-') as tmp:
        for v in ('inner','base'):
            stem=c.name+'-'+v
            result=blender(c.dir,'',os.path.join(tmp,stem+'.blend'),os.path.join(tmp,stem+'.fbx'),variant=v)
            if result['errors']: raise ValueError('; '.join(result['errors']))
            if not set(result['wardrobe']) < previous or v=='inner' and not result['wardrobe']:
                raise ValueError('Separate wearable inner and outer garments with outer_layer() before export.')
            if result['quality']['bones']!=d['quality']['bones']:
                say('Wardrobe accessory bones differ. Check the audit before sharing animation.')
            previous=set(result['wardrobe'])
            files+= [stem+'.blend',stem+'.fbx']
        for item in os.listdir(tmp):
            src=os.path.join(tmp,item)
            if os.path.isdir(src): shutil.copytree(src,os.path.join(c.dir,item),dirs_exist_ok=True)
            else: os.replace(src,os.path.join(c.dir,item))
    return files

def export(a):
    c = Character(a.name); point(c.dir, 'Before the new finished files', files=True) if saves.finished(c.dir) else None; b, f = (os.path.join(c.dir, a.name + e) for e in ('.blend', '.fbx')); d = blender(c.dir, 'front,film', b, f); say(facts(d))
    if QUALITY['pro'] and d['errors']: sys.exit('Export failed: '+str(d['errors']))
    try: extras=wardrobe(c,d)
    except ValueError as e: sys.exit(str(e))
    if QUALITY['pro']:
        from pathlib import Path
        for suffix in (('','-inner','-base') if extras else ('',)):
            audit=Path(c.dir)/(a.name+suffix+'.audit.json')
            if not audit.is_file(): continue
            record=json.loads(audit.read_text(encoding='utf8'))
            extensions=['.audit.json']
            if record.get('vrm'): extensions.append('.vrm')
            if record.get('lod'): extensions.append('.lod.fbx')
            if record.get('glb'): extensions.append('.glb')
            if record.get('quad_file'): extensions.append('.retopo.blend')
            extras.extend(a.name+suffix+ext for ext in extensions if (audit.parent/(a.name+suffix+ext)).is_file())
        if QUALITY['target'] in ('vrchat','all') and os.path.isfile(os.path.join(c.dir,'Editor','MuseAvatar.cs')):
            extras.append('Editor/MuseAvatar.cs')
    m = encode(c.dir, os.path.join(c.dir, a.name + '.mp4'), d.get('fps', 24)); q = film_inside(c); [say(x, 'written' if x and os.path.exists(x) else 'MISSING') for x in (b, f, m)]; point(c.dir, 'With the finished files', files=True); c.chat('files', 'The finished files are ready.', files=[os.path.basename(x) for x in (b, f, m, q) if x and os.path.exists(x)]+extras)
def accept(a):
    "A stage that does not come to an end: its newest build without errors is taken."
    c = Character(a.name); k = c.st.get('clean_build'); d = k and os.path.join(c.dir, 'old', 'builds', str(k[1]))
    if c.stage['name'] == 'brief' and os.path.exists(os.path.join(c.dir, 'brief.md')): c.st.update(done='Stopped after many steps; the brief as it stands is taken.', messages=None); c.save(); return
    if not k or k[0] != c.st['stage'] or not os.path.isdir(d): sys.exit(f'Stage "{c.stage["name"]}" has no build without errors yet. "go" tries again from the files.')
    if not c.st.get('clean'): shutil.rmtree(os.path.join(c.dir, 'parts')); shutil.copytree(d, os.path.join(c.dir, 'parts'))
    c.st.update(done=f'It did not come to an end by itself; the newest build without errors (number {k[1]}) is taken.', messages=None, clean=True); c.todo(f'{c.stage["name"]}: {c.st["done"]}'); c.chat('done', c.st['done']); c.save(); say(c.st['done'])
def auto(a):
    "All stages without anybody there. A stage that gets stuck starts afresh from its files; what builds without errors is taken in the end."
    if os.name == 'nt': ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    while True:
        c = Character(a.name)
        if not c.stage: break
        for k in range(3):
            c = Character(a.name); c.go(SET['steps']); c = Character(a.name)
            if c.st.get('done'): break
            if not c.st.get('waiting'): c.st['messages'] = None; c.save()
        if not c.st.get('done'):
            accept(a)
        yes(a)
    export(a)
def film_inside(c):
    "The same film without skin, if she has something inside."
    if not any(p.startswith('36_') for p in c.parts()) or not any(p.startswith('60_') for p in c.parts()): return None
    emit('busy', text='Blender films the inside (20 to 30 minutes)'); d = blender(c.dir, 'film_inside'); return encode(c.dir, os.path.join(c.dir, c.name + '-inside.mp4'), d.get('fps', 24)) if d.get('film') else None
def film(a):
    c = Character(a.name); point(c.dir, 'Before the new film', files=True) if saves.finished(c.dir) else None; emit('busy', text='Blender films the character (a few minutes; with the stage motion 2 seconds a picture, so 20 to 30 minutes)'); d = blender(c.dir, 'film'); m = encode(c.dir, os.path.join(c.dir, a.name + '.mp4'), d.get('fps', 24)); film_inside(c); point(c.dir, 'With the new film', files=True) if m else None; say(m or facts(d)); c.chat('files' if m else 'note', 'The film is ready.' if m else facts(d), files=[a.name + '.mp4'] if m else [])
def not_running(name):
    if lock() == name: sys.exit(f'Muse is working on "{name}". Stop it first.')
def save(a):
    c = Character(a.name); m = saves.make(c.dir, (a.title or '').strip()[:80] or 'Saved by you', 'mine', files=True); say(f'Saved: {m["title"]}   ({m["id"]})')
def points(a):
    c = Character(a.name); saves.ready(c.dir)
    for m in saves.points(c.dir): say(f'{m["id"]}  {time.strftime("%d %b %H:%M", time.localtime(m["time"]))}  {m["stage"]}: {m["title"]}' + (f'  [with {", ".join(m["files"])}]' if m['files'] else ''))
def restore(a):
    not_running(a.name); c = Character(a.name)
    try: m, unread = saves.restore(c.dir, a.id)
    except ValueError as e: sys.exit(str(e))
    c = Character(a.name); c.todo(f'restored: {m["title"]} ({m["id"]})'); c.chat('restored', f'Back to "{m["title"]}" from {time.strftime("%d %b, %H:%M", time.localtime(m["time"]))}. What was there before is a restore point too.' + (' A message Muse had not read yet was set aside, because it was about the other version.' if unread else ''), picture=m.get('shown')); say(f'Restored: {m["title"]}')
def forget(a):
    try: saves.forget(Character(a.name).dir, a.id)
    except ValueError as e: sys.exit(str(e))
    say('Deleted.')
def close(a):
    not_running(a.name); c = Character(a.name); m, gone = saves.close(c.dir, a.clear); c.todo('the person is finished with this character'); c.chat('note', 'You are finished with this character.' + (f' The older restore points were deleted ({gone / 1e6:.0f} MB).' if a.clear else ' All restore points are kept.')); say('Finished.')
def reopen(a): c = Character(a.name); c.st.pop('closed', None); c.save(); c.chat('note', 'You opened this character again.'); say('Open again.')
def status(a):
    for n in sorted(os.listdir(CHARS)) if os.path.isdir(CHARS) else []:
        if os.path.exists(os.path.join(CHARS, n, 'state.json')): c = Character(n); say(f'{n}: ' + ('all approved' if not c.stage else f'stage {c.st["stage"] + 1} of {len(STAGES)}, "{c.stage["name"]}", ' + ('waits for your yes or no' if c.st.get('done') else 'to do')))

if __name__ == '__main__':
    for o in (sys.stdout, sys.stderr): o.reconfigure(encoding='utf8', errors='replace')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('--events', action='store_true', help='for the app: events as lines of JSON'); q = p.add_subparsers(dest='what', required=True)
    x = q.add_parser('new'); x.add_argument('name'); x.add_argument('idea'); x.add_argument('--ref')
    x = q.add_parser('go'); x.add_argument('name'); x.add_argument('--steps', type=int, default=SET['steps']); x.add_argument('--ask', choices=('nothing', 'commands', 'everything'), default=SET['ask_before'], help='stop before these actions are carried out: commands means build and run'); x.add_argument('--refuse', help='say no to the waiting action, with the reason')
    x = q.add_parser('tell'); x.add_argument('name'); x.add_argument('words'); x.add_argument('--picture'); x.add_argument('--example', action='append', help='a video example, made with: python videos.py VIDEO characters/NAME/references/examples/ID look|move FROM TO')
    x = q.add_parser('unsend', help='take back the newest message, if it has not been read'); x.add_argument('name')
    x = q.add_parser('back'); x.add_argument('name'); x.add_argument('stage')
    x = q.add_parser('no'); x.add_argument('name'); x.add_argument('words')
    x = q.add_parser('build'); x.add_argument('name'); x.add_argument('--views')
    x = q.add_parser('save', help='a restore point of the present state'); x.add_argument('name'); x.add_argument('title', nargs='?')
    x = q.add_parser('points', help='the restore points, newest first'); x.add_argument('name')
    for k in ('restore', 'forget'): x = q.add_parser(k); x.add_argument('name'); x.add_argument('id')
    x = q.add_parser('close', help='you are finished with this character'); x.add_argument('name'); x.add_argument('--clear', action='store_true', help='delete the older restore points')
    x = q.add_parser('reopen'); x.add_argument('name')
    older()
    for k in ('yes', 'film', 'export', 'auto', 'accept'): q.add_parser(k).add_argument('name')
    q.add_parser('status'); a = p.parse_args(); EVENTS = a.events
    if getattr(a,'name',None) and a.what!='new' and re.fullmatch(r'[\w-]+',a.name):
        QUALITY=studio_quality.settings(os.path.join(CHARS,a.name))
    if a.what in ('go', 'build', 'film', 'export', 'back', 'yes', 'no', 'auto', 'accept') and not lock(a.name): sys.exit(f'"{lock()}" is being worked on in another window. Wait until it stops: there is only memory for one at a time.')
    try: Character(a.name).go(a.steps, a.ask, a.refuse) if a.what == 'go' else dict(tell=tell, back=back, new=new, yes=yes, no=no, build=build, export=export, film=film, auto=auto, accept=accept, status=status, save=save, points=points, restore=restore, forget=forget, close=close, reopen=reopen, unsend=unsend)[a.what](a)
    except KeyboardInterrupt: say('\nStopped. "go" continues from the last finished step.')
