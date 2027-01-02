# Movement and physics. build.py runs this file, so everything there is known here.
# A part file (parts/60_motion.py) writes down WHAT moves, one after the other; from that come smooth curves for the whole skeleton, feet that stay where they stand,
# and a simulation at 120 steps a second of all that is soft: bust and seat on springs, hair, tails, cape and skirt as hanging chains that swing, lag, settle and are kept out of the body.
# The result is stored as ordinary keyframes on ordinary bones: it plays in Blender and goes into the FBX.
FPS, SUB, GRAV = 30, 4, 57.7                          # one unit is 17 cm (she is 10 units tall), so this is real gravity
MO = dict(on=False, t=0., last=0., x=0., y=0., yaw=0., add=[], body=[], steps=[], air=[], cam=[], spring={}, swing={}, names=[])
RANGE = dict(hip_side=1.2, hip_forward=1.2, hip_up=2.5, hip_turn=60, hip_tilt=25, hip_bend=60, spine_turn=60, spine_tilt=35, spine_bend=70, head_turn=75, head_tilt=35, head_nod=50,
             arm_out=(-10, 165), arm_forward=(-60, 170), elbow=(0, 140), elbow_up=(-60, 140), wrist=60)
_two = ('arm_out', 'arm_forward', 'elbow', 'elbow_up', 'wrist')
def _num(v, lo, hi, what):
    try: v = float(v)
    except (TypeError, ValueError): raise PartError(f'{what} is a number, got {v!r}')
    _need(lo <= v <= hi, f'{what} is {lo:g} to {hi:g}, got {v:g}'); return v
def _add(ch, keys, t0): MO['add'].append((ch, [(t0 + t, v) for t, v in keys]))
def _begin(name):
    if not MO['on']: MO['on'] = True; MO['t'] = .4; MO['body'].append((0., 0., 0., 0.))
    MO['last'] = MO['t']; MO['names'].append((round(MO['t'], 2), name)); _need(MO['t'] < 60, 'the film is longer than 60 seconds: make it shorter'); return MO['t']
def _stay(): MO['body'].append((MO['t'], MO['x'], MO['y'], MO['yaw']))
def _go(d): a = math.radians(MO['yaw']); return MO['x'] + d * math.sin(a), MO['y'] - d * math.cos(a)

def spring(what, speed=None, settle=None, amount=1.0):
    "What wobbles on a spring: bust or seat."
    _need(what in ('bust', 'seat', 'belly', 'thighs', 'arms'), "spring() takes 'bust', 'seat', 'belly', 'thighs' or 'arms'; hair, cape, skirt and tails use swing()"); d = dict(bust=(2.3, .9), seat=(3.0, .6), belly=(3.2, .6), thighs=(3.8, .45), arms=(4.5, .4))[what]
    MO['spring'][what] = (_num(d[0] if speed is None else speed, 1.2, 6, 'speed (swings a second)'), _num(d[1] if settle is None else settle, .2, 3, 'settle (seconds)'), _num(amount, 0, 2, 'amount'))
def swing(what, weight=.5, settle=1.0, amount=1.0):
    "What hangs and swings: hair, cape, skirt, or the name of a tail."
    _need(what in ('hair', 'cape', 'skirt', 'tail'), "swing() takes 'hair', 'tail', 'cape' or 'skirt'; bust and seat use spring()"); MO['swing'][what] = (_num(weight, 0, 1, 'weight'), _num(settle, .2, 4, 'settle (seconds)'), _num(amount, 0, 2, 'amount'))

G0 = GRAV
def gravity(strength=1.0):
    "How strong gravity is: 1 on earth, .17 on the moon, 0 weightless, 2 heavy. Write it before the moves."
    global GRAV
    _need(not MO['on'], 'gravity() comes before the first move'); GRAV = G0 * max(_num(strength, 0, 4, 'strength'), .02)
def wind(speed=5, angle=180, gusts=.5, start=0, seconds=None, up=0):
    "Wind on hair, cloth, tails and wings. speed in metres a second: 2 a breeze, 6 fresh, 12 strong, 20 a storm. angle: where it comes from, 0 from the front of the stage, 90 from her left, 180 from behind."
    v = _num(speed, 0, 40, 'speed'); a = math.radians(_num(angle, -360, 360, 'angle')); s = _num(start, 0, 60, 'start'); MO.setdefault('wind', []).append((s, s + _num(seconds, .2, 60, 'seconds') if seconds is not None else 99., np.array((-math.sin(a), math.cos(a), _num(up, -1, 1, 'up'))) * v / .17, _num(gusts, 0, 1, 'gusts')))
def wind_at(T):
    "The wind at every step, in units a second, with its gusts."
    W = np.zeros((len(T), 3))
    for i, (a, b, v, g) in enumerate(MO.get('wind', [])):
        n = .5 * np.sin(T * 1.9 + i) + .3 * np.sin(T * 4.3 + 1.7 * i + .8) + .2 * np.sin(T * 9.1 + 2.1); sw = .28 * g * (np.sin(T * 1.3 + 2) + .5 * np.sin(T * 3.7)); m = ss((T - a) / .8) * ss((b - T) / .8) * (1 + g * .75 * n); c, s = np.cos(sw), np.sin(sw); W += np.stack([(v[0] * c - v[1] * s) * m, (v[0] * s + v[1] * c) * m, v[2] * m + np.linalg.norm(v[:2]) * .10 * g * n * m], 1)
    return W
def idle(seconds=1.5):
    "Stands, breathes and shifts the weight a little."
    s = _num(seconds, .2, 20, 'seconds'); t = _begin('idle'); _stay()
    if s >= 2: _add('hip_side', [(0, 0), (s * .45, .09), (s, 0)], t); _add('hip_tilt', [(0, 0), (s * .45, -1.2), (s, 0)], t); _add('spine_tilt', [(0, 0), (s * .5, 1.2), (s, 0)], t); _add('head_turn', [(0, 0), (s * .3, 7), (s * .7, -4), (s, 0)], t)
    MO['t'] = t + s; _stay()
def walk(steps=6, stride=3.0, pace=1.8, sway=1.0, bounce=1.0, arms=1.0):
    "Walks the way she faces. stride: units from foot to foot. pace: steps a second."
    n = int(_num(steps, 2, 30, 'steps')); D = _num(stride, .8, 4.4, 'stride'); T = 1 / _num(pace, .8, 3, 'pace'); sway, bounce, arms = (_num(v, 0, 2, k) for v, k in ((sway, 'sway'), (bounce, 'bounce'), (arms, 'arms'))); t = _begin('walk'); _stay(); pos = [0.] + [D * (k + .5) for k in range(n - 1)]; pos.append(pos[-1]); q = min(1, D / 3)
    C = {k: [(0, 0)] for k in ('hip_side', 'hip_tilt', 'hip_turn', 'spine_turn', 'spine_tilt', 'hip_up', 'arm_forward.L', 'arm_forward.R', 'elbow.L', 'elbow.R', 'spine_bend', 'head_turn')}
    for k in range(n):
        s = 1 if k % 2 == 0 else -1; land = (k + 1) * T; mid = land - .42 * T; e = 0 if k == n - 1 else 1; x, y = _go(pos[k + 1]); MO['steps'].append(('.L' if s > 0 else '.R', t + land - .80 * T, t + land, x, y, MO['yaw'], 30 * q, .34 * q)); bx, by = _go((pos[k + 1] + pos[k]) / 2); MO['body'].append((t + land, bx, by, MO['yaw']))
        C['hip_side'].append((mid, -s * .15 * sway)); C['hip_tilt'].append((mid, 3.6 * s * sway)); C['spine_tilt'].append((mid, -4.0 * s * sway)); C['hip_up'] += [(mid + .1 * T, .03), (land + .1 * T, -.13 * bounce * e)]
        C['hip_turn'].append((land, -6 * s * q * e)); C['spine_turn'].append((land, 10 * s * q * e)); C['head_turn'].append((land + .04, -4 * s * q * e)); a = 20 * q * arms * e
        for L, z in (('.L', -s), ('.R', s)): C['arm_forward' + L].append((land + .05 * T, a if z > 0 else -a * .7)); C['elbow' + L].append((land + .14 * T, (26 if z > 0 else 9) * q * arms * e))
        C['spine_bend'].append((land, 2.5 * e))
    end = n * T + .35
    for k, v in C.items(): _add(k, v + [(end, 0)], t)
    MO['x'], MO['y'] = _go(pos[-1]); MO['t'] = t + end; _stay()
def turn(degrees=180, pace=2.0):
    "Turns on the spot with small steps. + to her left, - to her right."
    d = _num(degrees, -1080, 1080, 'degrees'); T = 1 / _num(pace, .8, 4, 'pace'); n = max(2, math.ceil(abs(d) / 42)); t = _begin('turn'); _stay(); s = 1 if d > 0 else -1; y0 = MO['yaw']
    for k in range(n + 1):
        f = ('.L', '.R')[(k + (s < 0)) % 2]; land = (k + 1) * T; MO['steps'].append((f, t + land - .72 * T, t + land, MO['x'], MO['y'], y0 + d * min(1, (k + 1.) / n), 13, .22)); z = 1 if f == '.L' else -1; _add('hip_side', [(land - .9 * T, 0), (land - .4 * T, -.10 * z), (land + .1 * T, 0)], t); _add('hip_up', [(land - .9 * T, 0), (land - .4 * T, .02), (land, -.07), (land + .4 * T, 0)], t)
        MO['body'].append((t + land, MO['x'], MO['y'], y0 + d * min(1, (k + 1) / (n + .5))))
    e = (n + 1) * T; _add('head_turn', [(0, 0), (T, 16 * s), (e - T, 10 * s), (e + .1, 0)], t); _add('spine_turn', [(0, 0), (T, 7 * s), (e - T, 5 * s), (e + .25, -2 * s), (e + .5, 0)], t); [_add('arm_out' + L, [(0, 0), (e * .5, 9), (e + .4, 0)], t) for L in ('.L', '.R')]; MO['yaw'] = y0 + d; MO['t'] = t + e + .45; _stay()
def jump(height=1.0, times=1):
    "Crouch, push, flight under real gravity, landing that gives in the knees."
    h = _num(height, .2, 4, 'height'); n = int(_num(times, 1, 8, 'times')); v = math.sqrt(2 * GRAV * h)
    for i in range(n):
        t = _begin('jump'); _stay(); dn = min(1.35, .62 + .35 * h); up = .10; bend = .28; tp = 2 * (dn + up) / v; c = .42; v2 = math.sqrt(v * v + 2 * GRAV * bend); a = (v + v2) / GRAV; ld = min(1.5, .65 + .40 * h); tl = 2 * (ld + up - bend) / v2;   # she lands with bent knees
        o = c + tp; g = o + a; r = g + tl; e = r + .75
        MO['air'].append((t, c, o, g, r, e, v, dn, up, ld)); _add('spine_bend', [(0, 0), (c, 24), (o, 2), (o + a / 2, -4), (g, 6), (r + .04, 22), (e, 0)], t); _add('hip_bend', [(0, 0), (c, 12), (o, 0), (g, 4), (r, 12), (e, 0)], t); _add('hip_forward', [(0, 0), (c, -.30), (o, 0), (g, 0), (r, -.26), (e, 0)], t); _add('head_nod', [(0, 0), (c, -16), (o, -6), (o + a / 2, 4), (r + .06, -12), (e, 0)], t)
        for L in ('.L', '.R'): _add('arm_forward' + L, [(0, 0), (c, -13), (o + .05, 48), (o + a / 2 + .05, 58), (g + .08, 34), (r + .16, -4), (e, 0)], t); _add('arm_out' + L, [(0, 0), (c, 16), (o + a / 2, 24), (r, 20), (e, 0)], t); _add('elbow' + L, [(0, 0), (c, 18), (o, 34), (g, 30), (r + .08, 24), (e, 0)], t)
        MO['t'] = t + e; _stay()
def sway(times=4, amount=1.0, pace=1.1):
    "Weight from hip to hip, with soft knees."
    n = int(_num(times, 1, 30, 'times')); A = _num(amount, .1, 2, 'amount'); T = 1 / _num(pace, .4, 3, 'pace'); t = _begin('sway'); _stay(); K = {k: [(0, 0)] for k in ('hip_side', 'hip_tilt', 'spine_tilt', 'hip_turn', 'hip_up', 'head_tilt')}; e = n * T + .5
    for i in range(n): s = 1 if i % 2 == 0 else -1; m = (i + .6) * T; K['hip_side'].append((m, .34 * s * A)); K['hip_tilt'].append((m + .03, -7 * s * A)); K['spine_tilt'].append((m + .08, 8 * s * A)); K['hip_turn'].append((m + .05, 5 * s * A)); K['head_tilt'].append((m + .14, 4 * s * A)); K['hip_up'] += [(m - .5 * T, -.20 * A), (m, -.04 * A)]
    for k, v in K.items(): _add(k, v + [(e, 0)], t)
    for L, z in (('.L', 1), ('.R', -1)): _add('arm_out' + L, [(0, 0), (.5 * T, 14 * A), (e - .5, 14 * A), (e, 0)], t); _add('elbow' + L, [(0, 0), (.5 * T, 38), (e - .5, 38), (e, 0)], t); _add('arm_forward' + L, [(0, 0)] + [((i + .7) * T, 12 * A * z * (1 if i % 2 else -1)) for i in range(n)] + [(e, 0)], t)
    MO['t'] = t + e; _stay()
def wave(arm='right', times=3):
    "Raises an arm and waves."
    _need(arm in ('right', 'left'), 'arm is right or left'); n = int(_num(times, 1, 12, 'times')); L, s = ('.R', -1) if arm == 'right' else ('.L', 1); t = _begin('wave'); _stay(); u = .65; T = .46; e = u + n * T; f = e + .75
    _add('arm_out' + L, [(0, 0), (u, 66), (e, 64), (f, 0)], t); _add('elbow_up' + L, [(0, 0), (u, 100)] + [q for i in range(n) for q in ((u + (i + .5) * T, 62), (u + (i + 1) * T, 100))] + [(f - .1, 0)], t); _add('wrist' + L, [(0, 0), (u, 8)] + [q for i in range(n) for q in ((u + (i + .5) * T + .07, -12), (u + (i + 1) * T + .07, 10))] + [(f, 0)], t)
    _add('spine_tilt', [(0, 0), (u, -4 * s), (e, -4 * s), (f, 0)], t); _add('hip_side', [(0, 0), (u, -.10 * s), (e, -.10 * s), (f, 0)], t); _add('head_tilt', [(0, 0), (u + .1, 6 * s), (e, 6 * s), (f, 0)], t); MO['t'] = t + f; _stay()
def look_around(degrees=38):
    "Looks to her left, then to her right."
    d = _num(degrees, 5, 70, 'degrees'); t = _begin('look_around'); _stay(); _add('head_turn', [(0, 0), (.5, d), (1.1, d * .95), (1.8, -d), (2.4, -d * .95), (3.0, 0)], t); _add('spine_turn', [(0, 0), (.65, d * .3), (1.1, d * .3), (1.95, -d * .3), (2.4, -d * .3), (3.1, 0)], t); _add('head_nod', [(0, 0), (.25, 4), (.5, -2), (1.4, 5), (1.8, -2), (3, 0)], t); MO['t'] = t + 3.1; _stay()
def bow(degrees=40):
    d = _num(degrees, 5, 65, 'degrees'); t = _begin('bow'); _stay(); _add('hip_bend', [(0, 0), (.7, d * .55), (1.3, d * .55), (2.1, 0)], t); _add('spine_bend', [(0, 0), (.75, d * .45), (1.3, d * .45), (2.1, 0)], t); _add('hip_forward', [(0, 0), (.7, -d * .011), (1.3, -d * .011), (2.1, 0)], t); _add('head_nod', [(0, 0), (.8, 14), (1.3, 14), (2.2, 0)], t); MO['t'] = t + 2.3; _stay()
def hands_on_hips(seconds=1.6, side=None):
    "Puts the hands on the hips, elbows out to the sides, holds them there and lowers them again. The arms find the place by themselves."
    s = _num(seconds, .3, 15, 'seconds'); _need(side in (None, 'left', 'right'), "side is 'left', 'right' or None for both hands"); t = _begin('hands_on_hips'); _stay(); MO.setdefault('onhips', []).append((t, .75, s, side))
    _add('hip_side', [(0, 0), (.8, .12), (.8 + s, .12), (1.6 + s, 0)], t); _add('hip_tilt', [(0, 0), (.8, -2.5), (.8 + s, -2.5), (1.6 + s, 0)], t); _add('spine_tilt', [(0, 0), (.8, 2), (.8 + s, 2), (1.6 + s, 0)], t); MO['t'] = t + 1.65 + s; _stay()
def _hip_reach():
    "Joint angles that bring the palm to the side of the hip, over the clothes."
    A, E, H = (np.array(JOINTS[k][0], float) for k in ('upperarm.L', 'forearm.L', 'hand.L')); tip = np.array(JOINTS['hand.L'][1], float); hl = np.linalg.norm(tip - H); z = LAND['waist'] - .36 * (LAND['waist'] - LAND['hip']); ang = math.radians(74)     # a little in front of the side
    r = float(_trunk(np.array([[math.sin(ang), -math.cos(ang), z]]))[0]) if 'torso' in MO else .75; n = np.array((math.sin(ang), -math.cos(ang), 0)); goal = n * (r + .13) + (0, 0, z); want = _un(np.array((-.30, -.62, -.72))); want = _un(want - n * (want @ n) - n * .10)
    def arm(v):
        o, f, u, e, w = v.T; U = _R('Y', -o) @ _R('X', -f); F = U @ _R('Y', -u) @ _R('X', -e - 1.5); K = F @ _R('Y', -w); el = A + _ap(U, E - A); wr = el + _ap(F, H - E); d = _ap(K, _un(tip - H)); return el, wr, d
    def cost(v):
        el, wr, d = arm(v); palm = wr + d * hl * .40; rr = np.hypot(wr[:, 0], wr[:, 1]); ro = _trunk(wr) if 'torso' in MO else .7; return 30 * np.sum((palm - goal) ** 2, 1) + 1.2 * np.sum((d - want) ** 2, 1) + .6 * np.maximum(0, 1.9 - el[:, 0]) ** 2 + .8 * (el[:, 1] - .30) ** 2 + 40 * np.maximum(0, ro + .10 - rr) ** 2 + 2e-5 * np.sum(v ** 2 * (.2, .2, .2, .2, 1), 1)
    lo, hi = np.array((0, -55, -58, 0, -50.)), np.array((100, 60, 60, 135, 50.)); rng = np.random.default_rng(3); v = lo + (hi - lo) * rng.random((6000, 5)); sg = (hi - lo) * .12
    for _ in range(45): k = v[np.argsort(cost(v))[:40]]; v = np.concatenate([k, np.clip(k[rng.integers(0, 40, 1500)] + rng.normal(size=(1500, 5)) * sg, lo, hi)]); sg = sg * .86
    b = v[np.argmin(cost(v))]; el, wr, d = arm(b[None]); gap = float(np.linalg.norm(wr[0] + d[0] * hl * .40 - goal)); gap > .22 and report['warnings'].append(f'motion: the hands stay {gap * 17:.0f} cm away from the hips: the arms are too short or the clothes too wide'); return b
def _hands_to_hips():
    for t, u, s, side in MO.pop('onhips', []):
        under = {q['over'] for q in OBJ.values() if q.get('over')}; v = MO.get('hipreach'); v = MO['hipreach'] = _hip_reach() if v is None else v
        for L, n in (('.L', 'left'), ('.R', 'right')):
            if side not in (None, n) or side is None and L in under and len(under) < 2: continue      # an arm under a small cape stays down: its elbow would come through
            for ch, x in zip(('arm_out', 'arm_forward', 'elbow_up', 'elbow', 'wrist'), v):      # first out to the side, then in to the hip: no way through the skirt
                _add(ch + L, [(0, 0), (u * .55, x * .55 + (22 if ch == 'arm_out' else 0)), (u, x), (u + s, x), (u + s + .35, x * .5 + (20 if ch == 'arm_out' else 0)), (u + s + .85, 0)], t)
            _add('grip' + L, [(0, 0), (u, 20), (u + s, 20), (u + s + .7, 0)], t)
def keys(channel, points, at=0):
    "Your own movement of one joint on top of the newest move: (seconds, value) points, joined by a soft curve. It starts and ends at 0."
    b, _, L = str(channel).partition('.'); _need(b in RANGE, f'channel is one of {", ".join(RANGE)}; got {channel!r}'); _need(L in ('L', 'R') if b in _two else not L, f'{b} needs .L or .R' if b in _two else f'{b} has no side'); P = _pts(points, 2, 1, 'points'); _need((np.diff(P[:, 0]) > 0).all() and P[0, 0] >= 0, 'the seconds must rise'); r = RANGE[b]; lo, hi = r if isinstance(r, tuple) else (-r, r)
    _need(P[:, 1].min() >= lo and P[:, 1].max() <= hi, f'{b} is {lo:g} to {hi:g}')
    if not MO['on']: _begin('keys'); _stay()
    P = [tuple(p) for p in P]; P = ([(max(0, P[0][0] - .4), 0)] if P[0][1] and P[0][0] > 0 else []) + P; gap = np.diff([p[0] for p in P]); fast = [abs(b_[1] - a_[1]) / g for a_, b_, g in zip(P, P[1:], gap)]; _need(not fast or max(fast) < (900 if 'hip_' not in b or b in ('hip_turn', 'hip_tilt', 'hip_bend') else 14), 'that is faster than a body moves: give it more time between the points')
    if P[0][1]: P = [(P[0][0], 0)] + [(t + .4, v) for t, v in P]
    if P[-1][1]: P.append((P[-1][0] + .5, 0))
    t0 = MO['last'] + _num(at, 0, 60, 'at'); _add(b + ('.' + L if L else ''), P, t0); MO['t'] = max(MO['t'], t0 + P[-1][0]); _stay()
def camera(points):
    "From where the film is taken: (seconds, angle) points. 0 front, 90 her left, 180 back."
    P = _pts(points, 2, 1, 'points'); MO['cam'] = [tuple(p) for p in P]
HAIRS, TAILS, BUST = {}, [], [0.]
def _noted(k, f):
    "Remembers which pieces a hair command made."
    def g(*a, **q):
        old = set(OBJ); f(*a, **q); new = [n for n in OBJ if n not in old]; HAIRS.update({n: k for n in new})
        if k == 'tail': TAILS.append(new)
    return g
for k_ in ('hair_cap', 'locks', 'fringe', 'tail'): API[k_] = _noted(k_, API[k_])
def _figure(*a, _f=API['figure'], **q): BUST[0] = float(q.get('bust', .8)); return _f(*a, **q)
API['figure'] = _figure
API.update(spring=spring, swing=swing, idle=idle, walk=walk, turn=turn, hands_on_hips=hands_on_hips, jump=jump, sway=sway, wave=wave, look_around=look_around, bow=bow, keys=keys, camera=camera, wind=wind, gravity=gravity)

# ---------- curves
def _curve(T, K):
    "A soft curve through points that never overshoots them (monotone cubic)."
    K = sorted(K); x = np.array([k[0] for k in K], float); y = np.array([k[1] for k in K], float); keep_ = np.r_[True, np.diff(x) > 1e-6]; x, y = x[keep_], y[keep_]
    if len(x) == 1: return np.full(len(T), y[0])
    h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(x))
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = np.clip(np.searchsorted(x, T, 'right') - 1, 0, len(h) - 1); u = np.clip((T - x[i]) / h[i], 0, 1); return (2 * u**3 - 3 * u**2 + 1) * y[i] + (u**3 - 2 * u**2 + u) * h[i] * m[i] + (3 * u**2 - 2 * u**3) * y[i + 1] + (u**3 - u**2) * h[i] * m[i + 1]
def _soft(a, s):
    "Evens out a row of values over about s seconds."
    n = max(1, int(s * FPS * SUB)); k = np.exp(-.5 * (np.arange(-3 * n, 3 * n + 1) / n) ** 2); k /= k.sum(); a = np.asarray(a, float); f = lambda c: np.convolve(np.pad(c, 3 * n, 'edge'), k, 'valid'); return f(a) if a.ndim == 1 else np.stack([f(a[:, i]) for i in range(a.shape[1])], 1)
def _most(a, s): n = max(1, int(s * FPS * SUB)); p = np.pad(a, n, 'edge'); return np.lib.stride_tricks.sliding_window_view(p, 2 * n + 1).max(1)
def _R(ax, deg):
    t = np.radians(np.atleast_1d(np.asarray(deg, float))); c, s, o, z = np.cos(t), np.sin(t), np.ones(len(t)), np.zeros(len(t)); return np.stack([np.stack(r, -1) for r in dict(X=((o, z, z), (z, c, -s), (z, s, c)), Y=((c, z, s), (z, o, z), (-s, z, c)), Z=((c, -s, z), (s, c, z), (z, z, o)))[ax]], 1)
def _ap(Q, v): return np.einsum('...ij,...j->...i', Q, v)
def _un(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def _between(a, b):
    "The smallest turn that brings direction a to direction b, for whole rows."
    a, b = _un(a), _un(b); v = np.cross(a, b); c = np.sum(a * b, -1)[..., None, None]; K = np.zeros(v.shape + (3,)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]; return np.eye(3) + K + K @ K / np.maximum(1 + c, 1e-3)
def _frame(d, p): z = _un(d); x = _un(np.cross(p, z)); return np.stack([x, np.cross(z, x), z], -1)

def body_motion():
    "All moves -> for every bone of the skeleton its turn Q and the place P of its joint, 120 times a second."
    _hands_to_hips(); n = int(math.ceil((MO['t'] + .6) * FPS)) + 1; T = np.arange((n - 1) * SUB + 1) / (FPS * SUB); N = len(T); C = {}
    for ch, K in MO['add']: C[ch] = C.get(ch, 0) + _curve(T, K)
    g = lambda k: C.get(k, np.zeros(N)); br = np.sin(T * 2 * np.pi * .27); R0 = {k: np.array(v[0], float) for k, v in JOINTS.items()}; J2 = {k: np.array(v[1], float) for k, v in JOINTS.items()}
    for k in list(C):
        if k.partition('.')[0] in _two or k.startswith(('spine', 'head')): C[k] = _soft(C[k], .035)
    B = sorted({b[0]: b for b in MO['body']}.values()); bx, by, yaw = (_soft(_curve(T, [(b[0], b[i]) for b in B]), .10) for i in (1, 2, 3)); hz = g('hip_up') - .05; F = {}; lift = np.zeros(N); pit = np.zeros(N)
    for t, c, o, gr, r, e, v, dn, up, ld in MO['air']:
        t_ = T - t; hz += np.where((t_ >= 0) & (t_ < c), -dn * ss(t_ / c), 0); q = (t_ >= c) & (t_ < o); hz += np.where(q, -dn + (dn + up) * ((t_ - c) / (o - c)) ** 2, 0); q = (t_ >= o) & (t_ < gr); f = v * (t_ - o) - GRAV / 2 * (t_ - o) ** 2; hz += np.where(q, up + f, 0); lift += np.where(q, f + .28 * np.clip((t_ - o) / (gr - o), 0, 1), 0); q = (t_ >= gr) & (t_ < r); k = (t_ - gr) / (r - gr); hz += np.where(q, up - .28 - (ld + up - .28) * (1 - (1 - k) ** 2), 0); q = (t_ >= r) & (t_ < e); hz += np.where(q, -ld * (1 - ss((t_ - r) / (e - r))), 0)
        pit += _curve(T, [(t + c + (o - c) * .35, 0), (t + o, 27), (t + (o + gr) / 2, 36), (t + gr, 20), (t + gr + .07, 0)])
    # feet: where they stand, and the arc from one stand to the next
    for L in ('.L', '.R'):
        A = R0['foot' + L]; toe = J2['foot' + L]; ball = np.array((A[0], A[1] + (toe[1] - A[1]) * .72, 0.)); heel = np.array((A[0], A[1] + .16, 0.)); S = [q for q in MO['steps'] if q[0] == L]; x, y, w, z = np.zeros(N), np.zeros(N), np.zeros(N), np.zeros(N); p = pit.copy()
        for _, a, b, sx, sy, sw, up, clear in sorted(S, key=lambda q: q[1]):
            u = np.clip((T - a) / (b - a), 0, 1); s = u * u * (3 - 2 * u); x += (sx - x[-1]) * s; y += (sy - y[-1]) * s; w += (sw - w[-1]) * s; z += clear * np.sin(np.pi * u) ** 1.4; d = b - a; p += _curve(T, [(a - .55 * d, 0), (a + .06 * d, up), (a + .5 * d, up * .2), (b, -up * .42), (b + .30 * d, 0)])
        s_ = 1 if L == '.L' else -1; x = x + s_ * g('foot_out' + L) * np.cos(np.radians(yaw)) + g('foot_forward' + L) * np.sin(np.radians(yaw)); y = y + s_ * g('foot_out' + L) * np.sin(np.radians(yaw)) - g('foot_forward' + L) * np.cos(np.radians(yaw)); z = z + g('foot_up' + L); p = p + g('foot_pitch' + L); w = w + s_ * g('foot_turn' + L)
        Q = _R('Z', w) @ _R('X', p); pv = np.where((p > 0)[:, None], ball, heel); P = _ap(Q, A - pv) + _ap(_R('Z', w), pv) + np.stack([x, y, z + lift], 1); F[L] = (Q, P, w)
    Y = _R('Z', yaw); H = R0['hips']; off = _ap(Y, np.stack([g('hip_side'), -g('hip_forward'), np.zeros(N)], 1)); axis = np.array((0, H[1], 0)); HP = np.stack([bx, by, H[2] + hz], 1) + _ap(Y, axis) + off; HQ = Y @ _R('Z', g('hip_turn')) @ _R('Y', g('hip_tilt')) @ _R('X', g('hip_bend')); Q = {'hips': HQ}; need = np.zeros(N); G = {}
    for L in ('.L', '.R'):
        a, k, f = R0['thigh' + L], R0['shin' + L], R0['foot' + L]; l1, l2 = np.linalg.norm(k - a), np.linalg.norm(f - k); G[L] = (a, k, f, l1, l2); hp = HP + _ap(HQ, a - H); d = hp - F[L][1]; flat_ = np.sqrt(np.maximum(((l1 + l2) * .988) ** 2 - d[:, 0] ** 2 - d[:, 1] ** 2, .5)); need = np.maximum(need, d[:, 2] - flat_)
    need = _soft(_most(need, .05), .035) * (need.max() > 1e-4); HP = HP - np.stack([0 * need, 0 * need, need], 1); P = {'hips': HP}
    def child(k, par, q): P[k] = P[par] + _ap(Q[par], R0[k] - R0[par]); Q[k] = Q[par] @ q
    child('spine', 'hips', _R('Z', g('spine_turn') * .45 - g('hip_turn') * .5) @ _R('Y', g('spine_tilt') * .5) @ _R('X', g('spine_bend') * .5 + br * .35)); child('chest', 'spine', _R('Z', g('spine_turn') * .55 - g('hip_turn') * .3) @ _R('Y', g('spine_tilt') * .5) @ _R('X', g('spine_bend') * .5 - br * .8))
    child('neck', 'chest', _R('Z', g('head_turn') * .4) @ _R('Y', g('head_tilt') * .4 - g('spine_tilt') * .3) @ _R('X', g('head_nod') * .4 - g('spine_bend') * .15 + br * .3)); child('head', 'neck', _R('Z', g('head_turn') * .6) @ _R('Y', g('head_tilt') * .6 - g('spine_tilt') * .4) @ _R('X', g('head_nod') * .6 - g('spine_bend') * .2))
    for L, s in (('.L', -1), ('.R', 1)):
        child('upperarm' + L, 'chest', _R('Y', s * (g('arm_out' + L) + br * .5)) @ _R('X', -g('arm_forward' + L))); child('forearm' + L, 'upperarm' + L, _R('Y', s * g('elbow_up' + L)) @ _R('X', -g('elbow' + L) - 1.5)); child('hand' + L, 'forearm' + L, _R('Y', s * g('wrist' + L)))
        a, k, f, l1, l2 = G[L]; hp = HP + _ap(HQ, a - H); an = F[L][1]; d = an - hp; D = np.clip(np.linalg.norm(d, axis=1), abs(l1 - l2) + .05, (l1 + l2) * .9995); u = _un(d); rest = _un(f - a); fw0 = np.array((0, -1., 0)); fw = _un(_ap(HQ, fw0) + _ap(_R('Z', F[L][2]), fw0)); hint0 = k - a - rest * ((k - a) @ rest); pole = lambda dr, w: _un(w - dr * np.sum(w * dr, -1, keepdims=True)); c = (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D); b = np.sqrt(np.maximum(l1 * l1 - (c * l1) ** 2, 0)); kn = hp + u * (c * l1)[:, None] + pole(u, fw) * b[:, None]
        f0 = np.tile(fw0, (N, 1)); A0 = _frame(np.tile(k - a, (N, 1)), f0); B0 = _frame(np.tile(f - k, (N, 1)), f0); Q['thigh' + L] = _frame(kn - hp, fw) @ A0.transpose(0, 2, 1); Q['shin' + L] = _frame(an - kn, fw) @ B0.transpose(0, 2, 1); P['thigh' + L], P['shin' + L] = hp, kn; Q['foot' + L], P['foot' + L] = F[L][0], hp * 0 + kn + _ap(Q['shin' + L], f - k)
    if CAPES:                                                                             # in motion the cape is thrown back behind the arms and stays there, so that no arm has to come through it
        for L, s in (('.L', 1), ('.R', -1)):
            op = 42 * np.ones(N); ba = _soft(_most(ss(-g('arm_forward' + L) / 16), .20), .12); z_ = JOINTS['upperarm.L'][0][2]; r = np.array((s * .1, 0, z_)); R0['cape' + L] = r; k = op / 42; hi = _soft(ss((g('arm_out' + L) - 28) / 40), .08); fo = _soft(ss(g('arm_forward' + L) / 45), .08); ou = _soft(ss(np.maximum(g('arm_out' + L) / 24, g('arm_forward' + L) / 45)), .08); mv = np.stack([s * np.maximum(.20 * k, .30 * ba) + s * .08 * ou, np.maximum(.10 * k, .36 * ba) + .12 * ou * (1 - 1.6 * fo), .24 * ou + .08 * fo + .34 * hi], 1); P['cape' + L] = P['chest'] + _ap(Q['chest'], r + mv - R0['chest']); Q['cape' + L] = Q['chest'] @ _R('X', 15 * ba) @ _R('Z', s * op)
    finger_motion(C, Q, P, R0); MO.update(T=T, frames=n, bodyxy=np.stack([bx, by], 1), yawt=yaw, feet=F); return Q, P, R0

# ---------- what is soft: bones and weights
SOFT, SHEET = {}, []
def soft_places():
    "Where bust and seat are, from the body itself."
    if 'Body' not in OBJ: return
    V, tg = OBJ['Body']['V'], np.array([t.partition('.')[0] for t in OBJ['Body']['tags']]); L = LAND
    for k, bone, lo, hi, sg, R in (('bust', 'chest', L['waist'] + .25, L['shoulder'] - .15, -1, (.60, .80, .66)), ('seat', 'hips', L['crotch'] - .15, L['waist'] - .2, 1, (.74, .75, .80))):
        if k not in MO['spring']: continue
        for s, e in ((1, '.L'), (-1, '.R')):
            ok = np.isin(tg, ('Torso', 'Leg')) & (V[:, 0] * s > .08) & (abs(V[:, 0]) < .95) & (V[:, 2] > lo) & (V[:, 2] < hi); p = V[ok]; p = p[np.argsort(-sg * p[:, 1])[:40]]; ap = p.mean(0); SOFT[k + e] = dict(k=k, bone=bone, apex=ap, root=ap - np.array((0, sg * .55, -.10)), R=np.array(R), sg=sg)
    A = JOINTS; P_ = [('belly', 'hips', '', np.array((0, 0, L['belly'])), -1, (.62, .60, .62), .30)] + [('thighs', 'thigh', e, np.array((A['thigh.L'][0][0] * s, 0, L['crotch'] - .55)), 1, (.46, .60, .85), .22) for s, e in ((1, '.L'), (-1, '.R'))] + [('arms', 'upperarm', e, (A['upperarm.L'][0] * .45 + A['upperarm.L'][1] * .55) * (s, 1, 1), 1, (.30, .34, .60), .10) for s, e in ((1, '.L'), (-1, '.R'))]
    for k, bone, e, c, sg, R, dp in P_:
        if k in MO['spring']: q = V[(np.abs(V[:, 2] - c[2]) < .1) & (np.abs(V[:, 0] - c[0]) < .16)]; y = q[:, 1].max() if sg > 0 else q[:, 1].min(); SOFT[k + e] = dict(k=k, bone=bone + e, apex=np.array((c[0], y, c[2])), root=np.array((c[0], y - sg * dp - .05, c[2] + .05)), R=np.array(R), sg=sg)
def soft_weight(V, d):
    x = V - (d['apex'] - np.array((0, d['sg'] * .12, 0))); r = np.linalg.norm(x / d['R'], axis=1); s = np.sign(round(d['apex'][0], 3)); side = ss((V[:, 0] * s + .05) / .16) if s else 1; arm = np.abs(V[:, 0]) > abs(JOINTS['upperarm.L'][0][0]) - .06 if d['k'] == 'arms' else 1; return ss((1.12 - r) / .80) * side * arm
def sheets():
    "Hair, tails, cape and skirt become a net of hanging chains: columns round the figure, rows from where they hang to the hem."
    L = LAND; tails = [[n for n in T_ if n.endswith(e) if ' tie' not in n] for T_ in TAILS for e in (('.L', '.R') if any(n.endswith('.L') for n in T_) else ('',))]; rest = [n for n, k in HAIRS.items() if k in ('hair_cap', 'locks')]; todo = []
    if 'hair' in MO['swing'] and rest: todo.append(('hair', rest, 'head', L['eye'] + .05, 11, (-140, 140)))
    if 'tail' in MO['swing']: todo += [('tail', v, 'head', None, 1, None) for v in tails]
    cp = [n for n, q in OBJ.items() if q.get('cape')]
    if 'cape' in MO['swing'] and cp: todo.append(('cape', cp, 'chest', L['shoulder'] - .30, 13, None))
    sk = {}; [sk.setdefault(n.replace(' lining', '').replace(' trim', ''), []).append(n) for n, q in OBJ.items() if q.get('tag') == 'Skirt']
    if 'skirt' in MO['swing']: todo += [('skirt', v, 'hips', None, 13, (-180, 180)) for v in sk.values()]
    for w in ('hair', 'tail', 'cape', 'skirt'):
        if w in MO['swing'] and not any(t[0] == w for t in todo): report['warnings'].append(f'swing({w!r}): there is no {w} on this character')
    for kind, names_, bone, z0, nc, rng in todo:
        V = np.concatenate([OBJ[n]['V'] for n in names_ if ' lines' not in n or kind != 'hair']); cy = float(np.mean(OBJ['Head']['V'][:, 1])) if kind == 'hair' else 0.; a = np.degrees(np.arctan2(V[:, 0], V[:, 1] - cy)); top = V[:, 2].max(); z0 = z0 if z0 is not None else top - (.12 if kind == 'tail' else .35)
        if kind == 'tail': A = np.zeros(1); lo = np.array([np.percentile(V[:, 2], .5)])
        else:
            lo_, hi_ = rng or np.percentile(a, (1, 99)); A = np.linspace(lo_, hi_, nc); step = A[1] - A[0]; lo = np.array([np.percentile(V[abs(a - c) < step * .6, 2], 1) if (abs(a - c) < step * .6).sum() > 20 else z0 for c in A])
        ln = z0 - lo; long = float(np.median(ln[ln > .15])) if (ln > .15).any() else 0
        if long < .25: continue
        lo = np.minimum(lo, z0 - .25); nr = int(np.clip(round(long / (.42 if kind == 'hair' else .75)), 2, 7)); G = np.zeros((len(A), nr + 1, 3))
        for c, ac in enumerate(A):
            for r in range(nr + 1):
                z = z0 - (z0 - lo[c]) * r / nr; dz = max((z0 - lo[c]) / nr * .5, .12)
                if kind == 'tail': m = abs(V[:, 2] - z) < dz; G[c, r] = (*V[m].mean(0)[:2], z) if m.any() else G[c, r - 1] + (0, 0, z - G[c, r - 1, 2]); continue
                w = np.exp(-3 * (((a - ac) / (step * .5)) ** 2 + ((V[:, 2] - z) / dz) ** 2)); rad = np.hypot(V[:, 0], V[:, 1] - cy); q = (w @ rad) / w.sum() if w.sum() > .5 else np.hypot(G[c, r - 1, 0], G[c, r - 1, 1] - cy) if r else .5; t = math.radians(ac); G[c, r] = (q * math.sin(t), cy + q * math.cos(t), z)
        SHEET.append(dict(kind=kind, names=names_, bone=bone, z0=z0, lo=lo, A=A, G=G, cy=cy, nr=nr, id=f'{kind}{len(SHEET) + 1}'))
def torso_shape():
    "How far the trunk with its clothes reaches at every height and angle: what hangs on it may not go deeper."
    L = LAND; V = np.concatenate([q['V'][np.array([t.startswith('Torso') for t in q['tags']])] for n, q in OBJ.items() if q.get('tags') and len(q['tags']) == len(q['V']) and any(t.startswith('Torso') for t in q['tags'])]); Z = np.arange(L['crotch'] - .1, L['shoulder'] - .05, .12); a = np.degrees(np.arctan2(V[:, 0], V[:, 1])); rad = np.hypot(V[:, 0], V[:, 1]); T_ = np.zeros((len(Z), 36))
    zi = np.round((V[:, 2] - Z[0]) / .12).astype(int); ai = np.round((a + 180) / 10).astype(int) % 36; ok = (zi >= 0) & (zi < len(Z)); np.maximum.at(T_, (zi[ok], ai[ok]), rad[ok])
    for _ in range(12):
        if (T_ > 0).all(): break
        nb = np.maximum(np.roll(T_, 1, 1), np.roll(T_, -1, 1)); T_ = np.where(T_ > 0, T_, nb)
    MO['torso'] = (Z, T_)
    if 'Head' in OBJ:                                                                     # the same for the head, so that no strand sinks into a cheek
        V = OBJ['Head']['V']; cy = float(np.mean(V[:, 1])); Z = np.arange(V[:, 2].min(), V[:, 2].max(), .06); a = np.degrees(np.arctan2(V[:, 0], V[:, 1] - cy)); rad = np.hypot(V[:, 0], V[:, 1] - cy); T_ = np.zeros((len(Z), 36)); zi = np.clip(np.round((V[:, 2] - Z[0]) / .06).astype(int), 0, len(Z) - 1); np.maximum.at(T_, (zi, np.round((a + 180) / 10).astype(int) % 36), rad)
        for _ in range(18): T_ = np.where(T_ > 0, T_, np.maximum(np.roll(T_, 1, 1), np.roll(T_, -1, 1)))
        MO['skull'] = (Z, T_, cy)
def _skull(p):
    "The head's reach at points given in its own space, and their distance from its middle."
    Z, T_, cy = MO['skull']; q = p - (0, cy, 0); u = np.clip((p[..., 2] - Z[0]) / .06, 0, len(Z) - 1.001); v = (np.degrees(np.arctan2(q[..., 0], q[..., 1])) + 180) / 10 % 36; i, j = u.astype(int), v.astype(int) % 36; u, v = u - i, v - np.floor(v); k = (j + 1) % 36; r_ = (T_[i, j] * (1 - v) + T_[i, k] * v) * (1 - u) + (T_[i + 1, j] * (1 - v) + T_[i + 1, k] * v) * u; return np.where((p[..., 2] > Z[0]) & (p[..., 2] < Z[-1]), r_, 0), q
def _trunk(p):
    "The trunk's reach at points given in its own space."
    Z, T_ = MO['torso']; u = np.clip((p[..., 2] - Z[0]) / .12, 0, len(Z) - 1.001); v = (np.degrees(np.arctan2(p[..., 0], p[..., 1])) + 180) / 10 % 36; i, j = u.astype(int), v.astype(int) % 36; u, v = u - i, v - np.floor(v); k = (j + 1) % 36; r_ = (T_[i, j] * (1 - v) + T_[i, k] * v) * (1 - u) + (T_[i + 1, j] * (1 - v) + T_[i + 1, k] * v) * u; return np.where((p[..., 2] > Z[0] - .15) & (p[..., 2] < Z[-1] + .1), r_, 0)
def soft_bones(ad):
    for n, d in SOFT.items(): e = ad.edit_bones.new(n); e.head = d['root']; e.tail = d['apex']; e.parent = ad.edit_bones[d['bone']]
    for S in SHEET:
        S['b'] = [[f'{S["id"]}.{c + 1:02d}.{r + 1}' for r in range(S['nr'])] for c in range(len(S['A']))]
        for c, row in enumerate(S['b']):
            for r, n in enumerate(row): e = ad.edit_bones.new(n); e.head = S['G'][c, r]; e.tail = S['G'][c, r + 1]; e.parent = ad.edit_bones[S['bone'] if r == 0 else row[r - 1]]
def sheet_weights(n, V, W):
    "A piece that hangs: its old bones at the top, the chains further down."
    S = next((S for S in SHEET if n in S['names']), None)
    if not S: return W
    if 'pw' not in S:                                                                     # which old bones carry each joint of the net
        from mathutils.kdtree import KDTree
        kd = KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); ks = list(W); M_ = np.stack([np.broadcast_to(W[k], (len(V),)) for k in ks], 1); S['pk'] = ks; S['pw'] = np.array([[M_[[i for _, i, _ in kd.find_n(Vector(p), 8)]].mean(0) for p in c] for c in S['G']])
    nc, nr = len(S['A']), S['nr']; a = np.degrees(np.arctan2(V[:, 0], V[:, 1] - S['cy'])); ci = np.interp(a, S['A'], np.arange(nc)) if nc > 1 else np.zeros(len(V)); c0 = np.minimum(ci.astype(int), max(nc - 2, 0)); cf = ci - c0; lo = np.interp(ci, np.arange(nc), S['lo']); u = np.clip((S['z0'] - V[:, 2]) / (S['z0'] - lo) * nr + .5, 0, nr); j = np.minimum(u.astype(int), nr - 1); f = u - j; f = f * f * (3 - 2 * f); keep_ = np.ones(len(V))
    if S['kind'] == 'hair':
        keep_ = ss((180 - abs(a) - 30) / 22); r_, q_ = _skull(V); keep_ = keep_ * (1 - ss((abs(a) - 75) / 25) * (1 - ss((np.hypot(q_[:, 0], q_[:, 1]) - r_ - .04) / .16)))      # what lies on a cheek stays there
    out = {}; old = np.where(j == 0, 1 - f, 0); part = [(j, 1 - f), (j + 1, f)]
    for cc, cw in ((c0, 1 - cf), (np.minimum(c0 + 1, nc - 1), cf)):
        for jj, jw in part:
            for c in np.unique(cc):
                for r in np.unique(jj):
                    if r == 0: continue
                    m = (cc == c) & (jj == r); x = np.where(m, cw * jw * keep_, 0)
                    if x.max() > .004: b = S['b'][c][r - 1]; out[b] = out.get(b, 0) + x
    left = 1 - sum(out.values()) if out else np.ones(len(V))
    for k, w in W.items(): out[k] = out.get(k, 0) + w * left
    return out

def on_shoulders(V, W):
    "Cloth that lies on a shoulder is lifted by it when the arm moves: most over the shoulder itself, less and less towards neck and hem."
    x, _, z = JOINTS['upperarm.L'][0]; m = {'upperarm' + e: .62 * ss((s * V[:, 0] - .30 * x) / (.95 * x)) * ss((V[:, 2] - z + .95) / 1.0) for e, s in (('.L', 1), ('.R', -1))}; left = 1 - sum(m.values()); out = {k: w * left for k, w in W.items()}; out.update(m); return out

# ---------- the simulation
def _caps(Q, P, R0):
    L = LAND; J2 = {k: np.array(v[1], float) for k, v in JOINTS.items()}; hy = float(np.mean(OBJ['Head']['V'][:, 1])) if 'Head' in OBJ else 0; K = [('head', (0, hy, L['ear'] + .30), (0, hy - .06, L['mouth'] + .1), .56, 'h')]
    for s in ('.L', '.R'): K += [('upperarm' + s, R0['upperarm' + s], J2['upperarm' + s], .46, 'hct'), ('forearm' + s, R0['forearm' + s], J2['forearm' + s], .48, 'ct'), ('hand' + s, R0['hand' + s], J2['hand' + s], .42, 'ct'), ('thigh' + s, R0['thigh' + s], J2['thigh' + s], .54, 'cs'), ('shin' + s, R0['shin' + s], J2['shin' + s], .42, 'cs')]
    if globals().get('REAL', {}).get('v'): K = real_limbs(K)
    return [dict(k=k, a0=np.array(a, float), b0=np.array(b, float), a=P[k] + _ap(Q[k], np.array(a, float) - R0[k]), b=P[k] + _ap(Q[k], np.array(b, float) - R0[k]), r=r, on=on) for k, a, b, r, on in K]
def _near(p, a, b): d = b - a; return a + d * np.clip((p - a) @ d / (d @ d), 0, 1)[..., None]
def simulate(Q, P, R0):
    "Gives every soft bone its own Q, P and R0 at every step."
    T = MO['T']; N = len(T); dt = 1 / (FPS * SUB); info = []; WI = wind_at(T); blow = MO.get('wind'); caps = _caps(Q, P, R0)
    for n, d in SOFT.items():                                                             # a mass on a spring, carried by the chest or the hips
        sp, st, am = MO['spring'][d['k']]; b = d['bone']; w = 2 * math.pi * sp * (1.03 if n.endswith('.L') else .97); z = 3 / st; lim = dict(bust=.30, seat=.17, belly=.12, thighs=.10, arms=.06)[d['k']]; q = P[b] + _ap(Q[b], d['apex'] - R0[b]); vq = np.gradient(q, dt, axis=0); x = q[0].copy(); v = vq[0].copy(); X = np.zeros((N, 3)); k3 = np.array((1.35, 1.7, 1.)) * w * w
        for i in range(N):
            e = Q[b][i].T @ (x - q[i]); a = -Q[b][i] @ (k3 * e * (1 + 2.5 * (np.linalg.norm(e) / lim) ** 2)) - 2 * z * (v - vq[i]) + .55 * (np.array((0, 0, -GRAV)) + Q[b][i] @ np.array((0, 0, G0))) + .035 * (WI[i] - v * 0); v = v + a * dt; x = x + v * dt; X[i] = x
        X = _soft(X, .018) - q; m = np.linalg.norm(X, axis=1); X = X * (lim * np.tanh(m / lim * am) / np.maximum(m, 1e-9))[:, None]; root = d['root']; r = P[b] + _ap(Q[b], root - R0[b]); arm = _ap(Q[b], d['apex'] - root); R0[n] = root; P[n] = r + X * .45; Q[n] = _between(arm, arm + X * .55) @ Q[b]; m = np.linalg.norm(X, axis=1); up = X[:, 2]; info.append((n, d['k'], m)); d['X'] = X
    for S in SHEET:
        wt, st, am = MO['swing'][S['kind']]; G = S['G']; nc, nr = G.shape[0], S['nr']; tag = S['kind'][0] if S['kind'] != 'skirt' else 's'; D = np.einsum('crk,kNi->Ncri', S['pw'], np.stack([P[k] - _ap(Q[k], R0[k]) for k in S['pk']])) + np.einsum('crk,kNij,crj->Ncri', S['pw'], np.stack([Q[k] for k in S['pk']]), G, optimize=True)
        L = np.linalg.norm(np.diff(G, axis=1), axis=2); rest = _un(np.diff(G, axis=1)); Y = _R('Z', MO['yawt']); C = [c for c in caps if tag in c['on']]; far, side = [], []
        for c in C:                                                                       # no nearer than at the start, and always on the same side of an arm
            e = D[0] - _near(D[0], c['a'][0], c['b'][0]); q = np.linalg.norm(e, axis=-1); far.append(np.minimum(c['r'] + .05, .97 * q)); ar = S['kind'] == 'cape' and c['on'] in ('ct', 'hct'); far[-1][:, 2:] = c['r'] + .05 if ar else far[-1][:, 2:]; far[-1][:, 1] = np.maximum(far[-1][:, 1], .40) if ar and 'upperarm' in c['k'] else far[-1][:, 1]; side.append(_un(e) @ Q['chest'][0] if S['kind'] == 'cape' and c['on'] in ('ct', 'hct') else None); c['reach'] = q < 2.2
        rr_ = np.linalg.norm(G[..., :2], axis=-1); tm = np.minimum(_trunk(G) + .05, np.maximum(rr_ * .985, 0)); trim_ = tm - _trunk(G)                                # margin over the trunk, never more than it has when she stands
        if 'skull' in MO: tr_, q_ = _skull(G); rq = np.hypot(q_[..., 0], q_[..., 1]) - tr_; fr_ = ss((np.abs(np.degrees(np.arctan2(q_[..., 0], q_[..., 1]))) - 70) / 35); trim_h = np.minimum(.07, rq - .01) * (1 - fr_) + (rq - .004) * fr_      # beside the face no nearer than at rest
        ln = L.sum(1).mean(); f0 = math.sqrt(GRAV / max(ln, .4)) / (2 * math.pi); hz = f0 * (2.2 - .9 * wt); zeta = min(3 / st / (2 * math.pi * hz), .9); hang = dict(hair=.45, tail=.75, cape=.35, skirt=.35)[S['kind']] * min(1, (GRAV / G0) ** .5); air = .5 + 1.2 * (1 - wt)
        E = _un((1 - hang) * _un(np.diff(D, axis=2)) + hang * np.einsum('crj,Nij->Ncri', rest, Y)) * L[None, :, :, None]; W_ = np.concatenate([D[:, :, :1], D[:, :, :1] + np.cumsum(E, 2)], 2); n2 = 2; dt = 1 / (FPS * SUB * n2)      # W_: where every joint would hang by itself
        w = 2 * math.pi * hz * np.linspace(1.9, .8, nr + 1)[None, :, None]; Lh = np.linalg.norm(np.diff(W_[0], axis=0), axis=-1) if nc > 1 else None; x = W_[0].copy(); v = np.zeros_like(x); O = np.zeros((N, nc, nr + 1, 3)); at_ = lambda A, i, k: A[i] + (A[min(i + 1, N - 1)] - A[i]) * (k / n2); im = np.ones((1, nr + 1, 1)); im[:, 0] = 0
        def tie(p, a, b, l, only, s=1.):
            "Keeps two rows of joints at their distance; only: no further apart, but free to come nearer."
            d = p[b] - p[a]; q = np.linalg.norm(d, axis=-1, keepdims=True); e = (q - l[..., None]) / np.maximum(q, 1e-9); e = np.maximum(e, 0) if only else e; wa, wb = np.broadcast_to(im, p.shape)[a][..., :1], np.broadcast_to(im, p.shape)[b][..., :1]; m = d * e * s / np.maximum(wa + wb, 1e-9); p[a] += m * wa; p[b] -= m * wb
        A_ = slice(None); ph_ = np.arange(nc)[:, None] + np.arange(nr + 1)[None] * .8; reach_ = np.linspace(0, 1, nr + 1)[None, :, None] ** .6
        for i_ in range(-240, N):                                                         # first two seconds of standing still, so that it hangs at rest when the film starts
            i = max(i_, 0)
            for k_ in range(n2):
                k = k_ if i_ >= 0 else 0; g_ = at_(W_, i, k); vg = (W_[min(i + 1, N - 1)] - W_[i]) * FPS * SUB if i_ >= 0 else 0; ac = -w * w * (x - g_) - 2 * zeta * w * (v - vg) - air * v; ac = ac + (np.array((0, 0, .5 * (G0 - GRAV))) if GRAV < G0 else 0) + (air * .75 * dict(hair=.8, tail=.9, cape=1., skirt=.75)[S['kind']] * WI[i] * (1 + .35 * np.sin(T[i] * 6.1 + ph_ * 1.9))[..., None] * reach_ if blow else 0); p = x + dt * (v + dt * ac); p[:, 0] = g_[:, 0]
                for _ in range(2):
                    for r in range(nr): tie(p, (A_, r), (A_, r + 1), L[:, r], False)
                    if nc > 1:
                        for o_ in (0, 1): a = np.arange(o_, nc - 1, 2); tie(p, a, a + 1, Lh[a] * 1.08, True, .5)
                for r in range(nr):                                                       # nothing folds back on itself
                    u = _un(p[:, r + 1] - p[:, r]); gb = _un(g_[:, r + 1] - g_[:, r]); an = np.arccos(np.clip(np.sum(u * gb, -1), -1, 1)); lm = dict(hair=.8, tail=1.15, cape=1.1, skirt=.62)[S['kind']]; ex = (.25 * np.clip((an - lm) / np.maximum(an, 1e-6), 0, 1))[:, None]; p[:, r + 1] = p[:, r] + _un(u + (gb - u) * ex) * L[:, r:r + 1]
                R_ = 0
                for m, cp in enumerate(C):                                                # soft contact: a part of the depth at every small step, so nothing jumps
                    a, b = at_(cp['a'], i, k), at_(cp['b'], i, k); nq = _near(p, a, b); d = p - nq; q = np.linalg.norm(d, axis=-1); F_ = far[m]; way = d / np.maximum(q, 1e-6)[..., None]; dp = np.clip(F_ - q, 0, None)
                    if side[m] is not None:                                               # cloth stays on its side of an arm that comes fast
                        s0 = side[m] @ Q['chest'][i].T; al = np.sum(d * s0, -1); la = np.linalg.norm(d - al[..., None] * s0, axis=-1); w_ = ss((F_ - la) / F_ * 1.6) * (al > -1.6) * cp['reach'] * ss((F_ * .5 - al) / F_); d2 = np.clip(np.sqrt(np.maximum(F_ ** 2 - la ** 2, 0)) - al, 0, 1.2); R_ = R_ + s0 * (d2 * w_)[..., None]; dp = dp * (1 - w_)
                    R_ = R_ + way * dp[..., None]
                if 'skull' in MO and S['kind'] in ('hair', 'tail'):
                    pl = (p - P['head'][i]) @ Q['head'][i] + R0['head']; tr, q_ = _skull(pl); rh = np.hypot(q_[..., 0], q_[..., 1]); dp = np.where(tr > 0, np.clip(tr + trim_h - rh, 0, .5), 0); R_ = R_ + 2.2 * ((q_ * (1, 1, 0) / np.maximum(rh, 1e-6)[..., None]) @ Q['head'][i].T) * dp[..., None]
                if 'torso' in MO:
                    pc = (p - P['chest'][i]) @ Q['chest'][i] + R0['chest']; wz = ss((pc[..., 2] - LAND['waist'] + .2) / .5); bend_ = max(math.acos(float(np.clip((Q['hips'][i] @ (0, 0, 1)) @ (Q['thigh' + s_][i] @ (0, 0, 1)), -1, 1))) for s_ in ('.L', '.R'))
                    for bn, w_ in (('chest', wz), ('hips', 1 - wz)):
                        pl = pc if bn == 'chest' else (p - P['hips'][i]) @ Q['hips'][i] + R0['hips']; rh = np.hypot(pl[..., 0], pl[..., 1]); tr = _trunk(pl) + (.03 + .26 * float(ss(bend_ / 1.1)) * ss((pl[..., 1] / np.maximum(rh, 1e-6) - .1) / .6) * ss((LAND['waist'] - pl[..., 2]) / .6) if S['kind'] == 'skirt' else 0); dp = np.where(_trunk(pl) > 0, np.clip(tr + trim_ - rh, 0, .8), 0) * w_; R_ = R_ + 1.6 * ((pl * (1, 1, 0) / np.maximum(rh, 1e-6)[..., None]) @ Q[bn][i].T) * dp[..., None]
                push_ = np.linalg.norm(R_, axis=-1, keepdims=True); p = p + R_ * im * .16; p[..., 2] = np.maximum(p[..., 2], .06); v = (p - x) / dt; v[:, 0] = 0; v = v - (v - vg) * np.minimum(push_ / .2, 1) * .06
                if S['kind'] in ('hair', 'tail'): u_ = R_ / np.maximum(push_, 1e-9); v = v - u_ * np.minimum(np.maximum(np.sum((v - vg) * u_, -1, keepdims=True), 0), push_ * .16 / dt) * im      # a strand that touches the head does not bounce off it
                x = p
                if nc > 2: e = v.copy(); e[1:-1] = (v[:-2] + v[2:]) / 2; e[0], e[-1] = v[1], v[-2]; v = v + (e - v) * .06      # cloth is stiff enough to calm its own ripples
            if i_ >= 0: O[i] = x
        O = D + (O - D) * am if am != 1 else O; O = _soft(O.reshape(N, -1), .02).reshape(O.shape); O[:, :, 0] = D[:, :, 0]
        for r in range(1, nr + 1): O[:, :, r] = O[:, :, r - 1] + _un(O[:, :, r] - O[:, :, r - 1]) * L[None, :, r - 1:r]
        S['O'], S['D'] = O, D; loc = np.einsum('Nji,Ncrj->Ncri', Q[S['bone']], O - P[S['bone']][:, None, None]); info.append((S['id'], S['kind'], np.minimum(np.linalg.norm(loc - loc[0], axis=3), np.linalg.norm((O - D) - (O[:1] - D[:1]), axis=3))[:, :, -1].max(1)))      # what an arm lifts does not count as swinging
    return info
def sheet_turns(S, O, Q, idx=slice(None)):
    "Joints of a net -> turn and place of its bones."
    M_ = np.einsum('crk,kNij->Ncrij', S['pw'], np.stack([Q[k][idx] for k in S['pk']])); U, _, Vt = np.linalg.svd(M_); Qb = U @ Vt; R = {}
    for c, row in enumerate(S['b']):
        for r, n in enumerate(row): q = Qb[:, c, r]; d0 = S['G'][c, r + 1] - S['G'][c, r]; R[n] = (_between(_ap(q, d0), O[:, c, r + 1] - O[:, c, r]) @ q, O[:, c, r], S['G'][c, r])
    return R
def _basis(R):
    "World turns and places -> what Blender keeps per bone, relative to its parent."
    ml = {b.name: np.array(b.matrix_local) for b in rig.data.bones}; M4 = {}; out = {}
    for b in rig.data.bones:
        if b.name not in R: continue
        q, p, r = R[b.name]; m = np.zeros((len(q), 4, 4)); m[:, :3, :3] = q; m[:, :3, 3] = p - _ap(q, r); m[:, 3, 3] = 1; M4[b.name] = m @ ml[b.name]
    for b in rig.data.bones:
        if b.name in M4: out[b.name] = np.linalg.inv(ml[b.name]) @ M4[b.name] if not b.parent else np.linalg.inv(np.linalg.inv(ml[b.parent.name]) @ ml[b.name]) @ np.linalg.inv(M4[b.parent.name]) @ M4[b.name]
    return out
def _quat(m):
    q = np.array([Matrix(x[:3, :3].tolist()).to_quaternion()[:] for x in m]); s = np.cumprod(np.r_[1, np.where(np.sum(q[1:] * q[:-1], 1) < 0, -1, 1)]); return q * s[:, None]
def make_motion():
    "Moves, simulation, keyframes and the measurements."
    Q, P, R0 = body_motion(); info = simulate(Q, P, R0); at = slice(None, None, SUB); R = {k: (Q[k][at], P[k][at], R0[k]) for k in Q}
    for S in SHEET: R.update(sheet_turns(S, S['O'][at], Q, at))
    R.update({k: (q[at], p[at], r) for k, (q, p, r) in chain_motion(Q, P, R0, MO['T']).items()}); info += [(k, 'tail' if 'ail' in k else k, c['swing']) for k, c in CH.items()]
    R.update({k: (q[at], p[at], r) for k, (q, p, r) in inside_motion(Q, P, R0, MO['T']).items()})
    B = _basis(R); act = bpy.data.actions.new('Motion'); rig.animation_data_create().action = act; n = MO['frames']; F_ = np.arange(1, n + 1.)
    for k, m in B.items():
        for path, v in (('rotation_quaternion', _quat(m)), ('location', m[:, :3, 3])):
            if path == 'location' and abs(v).max() < 1e-4: continue
            for i in range(v.shape[1]):
                fc = act.fcurve_ensure_for_datablock(rig, f'pose.bones["{k}"].{path}', index=i, group_name=k); fc.keyframe_points.add(n); fc.keyframe_points.foreach_set('co', np.stack([F_, v[:, i]], 1).ravel()); fc.keyframe_points.foreach_set('interpolation', np.ones(n, int)); fc.update()
    MO['act'] = act; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, n; T = MO['T']; X = []
    for k in ('foot.L', 'foot.R'):                                                        # a standing foot must stand
        f = MO['feet'][k[4:]]; err = np.linalg.norm(P[k] - f[1], axis=1).max()
        if err > .06: report['warnings'].append(f'motion: the {"left" if k[-1] == "L" else "right"} leg is too short for a step at {T[np.linalg.norm(P[k] - f[1], axis=1).argmax()]:.1f} s: smaller stride')
    X.append(f'motion {T[-1]:.1f} s: ' + ', '.join(f'{a} at {t:g}' for t, a in MO['names'])); seen = set(); ends = MO['t']
    for nme, k, m in info:
        if k in seen and k not in ('tail', 'skirt'): continue
        seen.add(k); E = [a for a, _ in MO['names']] + [T[-1] + 1.]; X.append(f'{nme.partition(".")[0].rstrip("0123456789")} swings away from its place by: ' + ', '.join(f'{a} {m[(T >= t) & (T < u)].max() * 17:.1f} cm' for (t, a), u in zip(MO['names'], E[1:]) if ((T >= t) & (T < u)).any()) + ('; at rest at the end' if np.ptp(m[-int(.5 * FPS * SUB):]) * 17 < .6 else f'; NOT yet at rest at the end, still moves {np.ptp(m[-int(.5 * FPS * SUB):]) * 17:.1f} cm'))
    for nme, k, m in info:
        if m[-1] > .12 and k in ('bust', 'seat'): report['warnings'].append(f'motion: {nme} still moves at the end: finish with idle(1.5)')
    has = {'bust': BUST[0] > .4, 'cape': any(q.get('cape') for q in OBJ.values()), 'hair': bool(HAIRS), 'skirt': any(q.get('tag') == 'Skirt' for q in OBJ.values()), 'tail': bool(TAILS)}
    if CH: has['tail'] = has['tail'] and 'tail' in MO['swing']
    for k, h in has.items():
        if h and k not in MO['swing'] and k not in MO['spring']: report['warnings'].append(f'motion: the {k} is stiff: add {"spring" if k == "bust" else "swing"}("{k}")')
    if MO['t'] <= .41 or not MO['names']: report['warnings'].append('motion: there are no moves yet')
    rough = lambda A: np.abs(np.diff(A[at], 4, axis=0)).reshape(len(A[at]) - 4, -1).max(1)           # trembling from picture to picture: what is left after a smooth curve is taken out
    for nme, A in [(S['id'], S['O']) for S in SHEET] + [(k, d['X']) for k, d in SOFT.items()] + [(k, P[k]) for k in ('head', 'hand.L', 'hand.R', 'shin.L', 'shin.R')]: r_ = rough(A); report.setdefault('rough', {})[nme] = [round(float(np.median(r_)), 3), round(float(np.percentile(r_, 95)), 3), round(float(r_.max()), 3), round(float(T[at][r_.argmax()]), 1)]
    report['motion'] = X + report.get('inside_moves', []) + ([f'wind up to {np.linalg.norm(wind_at(T), axis=1).max() * .17:.0f} m/s'] if MO.get('wind') else []); rig.animation_data.action = None
def place_soft():
    "In a still pose the nets hang where their old bones would hold them."
    if not SHEET or not rig: return
    B = rig.pose.bones; ks = set(JOINTS) | {k for S in SHEET for k in S['pk']}; Q, P0 = {}, {}
    for k in ks: m = np.array(B[k].matrix @ rig.data.bones[k].matrix_local.inverted()); Q[k] = m[None, :3, :3]; P0[k] = m[:3, 3]
    R = {k: (Q[k], (P0[k] + Q[k][0] @ np.array(rig.data.bones[k].head_local))[None], np.array(rig.data.bones[k].head_local)) for k in ks}
    for S in SHEET:
        O = np.einsum('crk,ki->cri', S['pw'], np.stack([P0[k] for k in S['pk']])) + np.einsum('crk,kij,crj->cri', S['pw'], np.stack([Q[k][0] for k in S['pk']]), S['G']); R.update(sheet_turns(S, O[None], Q))
    for k, m in _basis(R).items():
        if k not in ks: B[k].matrix_basis = Matrix(m[0].tolist())
    bpy.context.view_layer.update()

# ---------- pictures of it
def floor_lines():
    c = MO['bodyxy'].mean(0); m = M(); R = 26; col = _col('b9bac2')
    for k in range(-R, R + 1, 2):
        for ax in (0, 1):
            a = [round(c[0] / 2) * 2, round(c[1] / 2) * 2]; p = np.zeros((4, 3)); w = .022; p[:, ax] = a[ax] + k + np.array((-w, w, w, -w)); p[:, 1 - ax] = a[1 - ax] + np.array((-R, -R, R, R)); p[:, 2] = -.02; n = len(m.v); m.v += [tuple(q) for q in p]; m.f.append((n, n + 1, n + 2, n + 3)); m.c += [col] * 4; m.w += [1.] * 4
    o = m.obj('Floor lines', MATS['plain'], 'Stage', 0, False); o.visible_shadow = False; return o
def motion_frame(name, f, follow, ang, **k):
    "One picture of the motion at frame f."
    i = min(f * SUB, len(MO['T']) - 1); c = follow[i]; o = globals()['pose']; ft = globals()['turn_face']; globals()['pose'] = lambda p: sc.frame_set(f + 1); globals()['turn_face'] = lambda a: ft(a - MO['yawt'][i]); rig.animation_data.action = MO['act']
    try: shot(name, ang, 'motion', k.pop('el', 7), (c[0], c[1], k.pop('z', TOP / 2 - .05)), **k)
    finally: globals()['pose'] = o; globals()['turn_face'] = ft
def seen_from_behind(ca):
    "Tells when the camera looks at her back for long."
    T = MO['T']; rel = (ca - MO['yawt'] + 180) % 360 - 180; b = np.abs(rel) > 105; i = 0
    for (t, a), u in zip(MO['names'], [q[0] for q in MO['names'][1:]] + [T[-1]]):
        m = (T >= t) & (T <= u)
        if a in ('wave', 'hands_on_hips', 'look_around', 'bow') and m.any() and np.abs(np.median(rel[m])) > 62: y = MO['yawt'][m][0]; report['warnings'].append(f'motion: {a} at {t:g} s is seen from {"behind" if np.abs(np.median(rel[m])) > 115 else "the side"}, so it does not read. She stands turned to {y:.0f} degrees: camera() needs an angle between {y - 45:.0f} and {y + 45:.0f} there')
    while i < len(b):
        j = i
        while j < len(b) and b[j] == b[i]: j += 1
        if b[i] and (j - i) / (FPS * SUB) > 4: m = (i + j) // 2; y = MO['yawt'][m]; report['warnings'].append(f'motion: from {T[i]:.1f} to {T[j - 1]:.1f} s the camera sees only her back. She has turned to {y:.0f} degrees; for a view of her front, camera() needs angles near {y - 30:.0f} to {y + 30:.0f} there')
        i = j
def motion_views(kind):
    F = _soft(MO['bodyxy'], .35); T = MO['T']; ca = _soft(_curve(T, MO['cam'] or [(0, -30)]), .2); kind == 'strips' and seen_from_behind(ca); n = MO['frames']; fl = floor_lines(); top = TOP + 1.2 + max([a[6] ** 2 / 2 / GRAV for a in MO['air']], default=0)
    try:
        if kind == 'film':
            D_ = os.path.join(OUTDIR, 'film'); os.makedirs(D_, exist_ok=True); [os.remove(x) for x in glob.glob(D_ + '/f*.png')]
            for f in range(n): motion_frame(os.path.join('film', f'f{f:04d}'), f, F, ca[min(f * SUB, len(T) - 1)], wide=max(9.2, WIDE * 1.25), tall=top + (2.6 if any('wing' in c for c in CH.values()) else 1.5 if CH else 0), px=70); report['pictures'].pop()
            report['film'] = n; report['fps'] = FPS; return
        e = np.concatenate([d['X'] for d in SOFT.values()], 1) if SOFT else None; pick = np.linspace(8, n - 6, 15); hit = {}
        pick = sorted({int(p) for p in pick}); S_ = []
        for j, f in enumerate(pick):
            nm = f'm{j:02d}'; motion_frame(nm, f, F, ca[min(f * SUB, len(T) - 1)], wide=max(7.6, WIDE * 1.2), tall=top + (2.6 if any('wing' in c for c in CH.values()) else 1.5 if CH else 0), px=75); report['pictures'].pop(); S_.append([nm, round(f / FPS, 1)]); g_ = bpy.context.evaluated_depsgraph_get(); cp = [q['o'] for k, q in OBJ.items() if q.get('cape') and not k.endswith((' trim', ' lining'))]; li = [(k, q['o']) for k, q in OBJ.items() if k in ('Hand.L', 'Hand.R')]
            for c in cp:
                t = BVHTree.FromObject(c, g_)
                for k, o in li:
                    if t.overlap(BVHTree.FromObject(o, g_)): hit.setdefault((c.name, k), []).append(round(f / FPS, 1))
        report['strips'] = [S_[i:i + 3] for i in range(0, len(S_), 3)]; report['warnings'] += [f'motion: {k} touches or goes through {c} at {", ".join(map(str, v))} s: look there' for (c, k), v in hit.items()]
    finally: bpy.data.objects.remove(fl); rig.animation_data.action = None; sc.frame_set(1)
