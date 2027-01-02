# Hair, clothes, trims, armour and their materials. Run by build.py after forms.py, inside its namespace.
# The metalwork, leather and painted lines are the kit's own builders (cerberus/trim.py), laid on surfaces found on this body.
_CB = os.path.join(os.path.dirname(HERE), 'cerberus')
K_ = {k: globals()[k] for k in ('bpy', 'math', 'np', 'Vector', 'BVHTree', 'lin', 'crom', 'M', 'lock', 'flat', 'toon', 'LINE', 'tab', 'ss', 'TAU', 'C', 'sc')}
K_.update(HERE=_CB, side=lambda G, s: np.asarray(G, float) * (-1 if s < 0 else 1, 1, 1), add=lambda o, rule: o)
exec(compile(open(os.path.join(_CB, 'trim.py'), encoding='utf8').read(), 'trim.py', 'exec'), K_)
K_['HERE'] = os.path.join(HERE, '.cache'); os.makedirs(K_['HERE'], exist_ok=True)
INK = K_['INK']; HINK = flat('Line hair dark', '3a1c1c', True)
CAM = (-.42, .45, .80)
MATS.update(leather=K_['LEATHER'], suede=K_['MATT'], silver=K_['SILVER'], gold=K_['GOLD'], gem=K_['GEM'],
    cloth=K_['banded']('Fabric', CAM, [(.26, '5f4f58'), (.48, '87767c'), (.66, 'c4b4b2'), (.82, 'f3ebe6'), (.94, 'ffffff')], INK, [(.95, '000000'), (1, '140d08')], None, .10, (7, 7, 1.6)),
    silk=K_['banded']('Silk', CAM, [(.28, '5a4858'), (.50, '8f7c88'), (.68, 'd0c2c6'), (.84, 'ffffff')], INK, [(.86, '000000'), (.93, '2a2422'), (.975, '5c524c')], (.18, '1c1618'), .16, (6, 6, 1.0)),
    metal=K_['SILVER'], fur=toon('Fur', 'b9a6a6', INK, lo=.2, hi=.32), hair=toon('Hair shine', 'b08a92', HINK, lo=.20, hi=.28))
_PAINTED = ('cloth', 'silk', 'leather', 'suede', 'silver', 'metal')
SPARE = ('Line', 'Paint')
_rg = lambda name: np.random.default_rng(sum(ord(c) * (i + 3) for i, c in enumerate(name)))

# ---------- surfaces: every part of the body as seen from its own axis, always with the outermost layer worn so far
_SF = {}; _VER = {'n': 0}; SHEETS = []; SKIRTS = []
_TAGS = dict(Torso=('Torso', 'Leg'), Arm=('Arm',), Leg=('Leg', 'Foot'), Neck=('Neck', 'Torso'), Wrap=('Torso', 'Arm', 'Neck'), Head=('Head',))
def _axis(k, z):
    z = np.asarray(z, float)
    if k in ('Torso', 'Wrap'): return 0 * z, np.interp(z, [LAND['hip'], LAND['waist'], LAND['shoulder']], [-.05, -.30, .05])
    if k == 'Head': return 0 * z, 0 * z - .08
    if k == 'Neck': return 0 * z, 0 * z + np.interp(z, [LAND['neck'], LAND['chin']], [.04, -.02])
    f = FIG; P = [f['sh'], f['el'], f['wr']] if k == 'Arm' else [(f['hx'], -.04, LAND['hip']), f['kn'], f['an']]; P = np.array(P)[::-1]; return np.interp(z, P[:, 2], P[:, 0]), np.interp(z, P[:, 2], P[:, 1])
def _span(k): L = LAND; return dict(Torso=(L['crotch'] - .1, L['neck'] + .1), Wrap=(L['wrist'], L['neck'] + .1), Arm=(L['wrist'] - .02, L['shoulder'] + .02), Leg=(.05, L['hip'] - .05), Neck=(L['neck'] - .3, L['chin'] + .1), Head=(L['chin'] + .1, L['crown'] - .06))[k]
def surf(k):
    "Distances from the axis of a part, on a grid of heights and angles."
    _need(k in _TAGS, f'on={k!r}: use Torso, Arm, Leg, Neck or Head (Head lies on the hair)'); _need(BODY, 'figure() comes first')
    if k in _SF and _SF[k][0] == _VER['n']: return _SF[k][1]
    lo, hi = _span(k); Z = np.linspace(lo, hi, max(12, int((hi - lo) / .04))); A = np.arange(0, 360, 4.); V = BODY['V'] + BODY['N'] * BODY['cover'][:, None]; ok = np.isin(BODY['tag'], _TAGS[k]) & ((BODY['side'] > 0) if k in ('Arm', 'Leg') else True); F = [f for f in BODY['F'] if ok[f[0]] and ok[f[1]] and ok[f[2]] and ok[f[-1]]]; V = [Vector(v) for v in V]
    if k == 'Head':                                                               # the outside of the hair, without tails
        V, F = [], []
        for n_, q_ in OBJ.items():
            if n_.startswith(('Head', 'Hair', 'Fringe', 'Side')) and not n_.endswith((' lines', ' tie')): n = len(V); m_ = q_['o'].data; V += [v.co.copy() for v in m_.vertices]; F += [tuple(i + n for i in p.vertices) for p in m_.polygons]
        _need(F, 'on="Head" needs a head or hair first')
    for kk, v, f in SHEETS:
        if kk == k or (kk == 'Torso' and k == 'Wrap'): n = len(V); V = V + [Vector(p) for p in v]; F = F + [tuple(i + n for i in q) for q in f]
        elif kk == 'Arm' and k == 'Wrap':                                             # bracelets and cuffs, on both arms
            for s in (1, -1): n = len(V); V = V + [Vector((s * p[0], p[1], p[2])) for p in v]; F = F + [tuple(i + n for i in q) for q in f]
    T = BVHTree.FromPolygons(V, F); R = np.full((len(Z), len(A)), np.nan); cx, cy = _axis(k, Z)
    for i, z in enumerate(Z):
        for j, a in enumerate(np.radians(A)):
            d = Vector((math.sin(a), -math.cos(a), 0)); h = T.ray_cast(Vector((cx[i], cy[i], z)) + d * 4, -d, 4)
            if h[0] is not None: R[i, j] = 4 - h[3]
        r = R[i]; g = np.isfinite(r)
        if k in ('Arm', 'Leg') and g.any(): r[g & (r > 1.7 * np.nanmedian(r))] = np.nan; g = np.isfinite(r)
        if g.sum() > 8: R[i] = np.interp(A, A[g], r[g], period=360)
    g = np.isfinite(R[:, 0]); _need(g.sum() > 3, f'{k} has no surface'); R = np.stack([np.interp(Z, Z[g], R[g, j]) for j in range(len(A))], 1)
    H = R.copy(); aa = np.radians(A)                                           # cloth that hangs spans the hollows
    X, Y = R * np.sin(aa), R * np.cos(aa); ds, dc = np.sin(aa), np.cos(aa)
    for j in range(2, 30, 2):
        for q in range(2, 30, 3):
            x0, y0, x1, y1 = np.roll(X, j, 1), np.roll(Y, j, 1), np.roll(X, -q, 1), np.roll(Y, -q, 1); ex, ey = x1 - x0, y1 - y0; den = ds * ey - dc * ex
            with np.errstate(all='ignore'): t = np.where(np.abs(den) > 1e-6, (x0 * ey - y0 * ex) / den, 0)
            H = np.maximum(H, np.where(t < 3, t, 0))
    for _ in range(3): Q = np.pad(H, ((1, 1), (0, 0)), 'edge'); H = .5 * H + .125 * (np.roll(H, 1, 1) + np.roll(H, -1, 1) + Q[2:] + Q[:-2])
    _SF[k] = (_VER['n'], dict(Z=Z, A=A, R=R, H=H)); return _SF[k][1]
def spot(k, a, z, off=0, drape=0.):
    "Points on a part: angle in degrees (0 front, 90 her left or outside, 180 back), height, distance from the surface."
    a, z, off = (np.asarray(v, float) for v in np.broadcast_arrays(a, z, off)); s = surf(k); G = s['R'] if not drape else s['R'] * (1 - drape) + s['H'] * drape
    def rd(a, z): u = np.clip((z - s['Z'][0]) / (s['Z'][1] - s['Z'][0]), 0, len(s['Z']) - 1.001); v = (a % 360) / 4; i, j = u.astype(int), v.astype(int) % 90; u = u - i; v = v - np.floor(v); j2 = (j + 1) % 90; return (G[i, j] * (1 - v) + G[i, j2] * v) * (1 - u) + (G[i + 1, j] * (1 - v) + G[i + 1, j2] * v) * u
    def P(a, z): r = rd(a, z); cx, cy = _axis(k, z); t = np.radians(a); return np.stack([cx + r * np.sin(t), cy - r * np.cos(t), z], -1)
    p = P(a, z); da = P(a + 6, z) - P(a - 6, z); dz = P(a, z + .06) - P(a, z - .06); n = np.cross(da, dz); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; return p + n * off[..., None]
def _chart(k, a0, z0, drape=0.):
    "The kit's kind of surface, S(x, row, off) in hundredths of a unit round (a0, z0): x to her left, row downwards."
    r = float(np.linalg.norm((spot(k, a0 + 8, z0) - spot(k, a0 - 8, z0)))) / 16; return lambda x, row, off=0: spot(k, a0 + np.asarray(x, float) / 100 / max(r, 1e-4), z0 - np.asarray(row, float) / 100, off, drape)
def _patch(k, a0, z0, w, h):
    "A smooth bowed patch for stiff pieces: it follows the big curve under it and not the creases."
    S = _chart(k, a0, z0, .8); c = S(0, 0); u = S(w, 0) - S(-w, 0); u /= np.linalg.norm(u); v = S(0, h) - S(0, -h); v -= u * (v @ u); v /= np.linalg.norm(v); n = np.cross(v, u); n *= 1 if n @ (S(0, 0, .1) - c) > 0 else -1; g = np.linspace(-1, 1, 9); X, Y = (q.ravel() for q in np.meshgrid(g * w, g * h)); Q = S(X, Y) - c; x, y, e = Q @ u, Q @ v, Q @ n
    B = np.stack([np.ones_like(x), x, y, -x * x, -y * y], 1); k_ = np.linalg.lstsq(B, e, rcond=None)[0]; k_[3:] = np.maximum(k_[3:], 0); k_[0] += max(0, np.percentile(e - B @ k_, 97)) + .006
    def P(x, row, off=0):
        x, row, off = (np.asarray(q, float) for q in np.broadcast_arrays(x, row, off)); X, Y = x / 100, row / 100; z = k_[0] + k_[1] * X + k_[2] * Y - k_[3] * X * X - k_[4] * Y * Y; m = n - u * (k_[1] - 2 * k_[3] * X)[..., None] - v * (k_[2] - 2 * k_[4] * Y)[..., None]; m /= np.linalg.norm(m, axis=-1, keepdims=True); return c + u * X[..., None] + v * Y[..., None] + n * z[..., None] + m * off[..., None]
    return P
def _where(k, a, z): p = spot(k, a, z); return np.array(p, float)

# ---------- putting a piece in place
def _place(m, name, mat, bone='auto', at=None, mirror=False, outline=.007, where='Clothes', sharp=0, thick=0):
    "Like _finish, and it keeps the exact shading of carved metal."
    _need(mat in MATS, f'mat must be one of {", ".join(MATS)}'); made = []
    for L, s in ((('.L', 1), ('.R', -1)) if mirror else (('', 1),)):
        n = name + L; _need(n not in OBJ, f'the name {n!r} is already used in {OBJ[n]["part"] if n in OBJ else ""}: that piece stands already. Leave this one out, or change it there'); q = M(); f_ = lambda P: np.asarray(P, float).reshape(-1, 3) * (s, 1, 1)
        q.v = [tuple(p) for p in f_(m.v)]; q.f = [tuple(f) if s > 0 else tuple(f[::-1]) for f in m.f]; q.c = list(m.c); q.w = list(m.w)
        if hasattr(m, 'ln'): q.f = list(m.f); q.ln = [(a, b, f_(c).reshape(np.shape(c))) for a, b, c in m.ln]; q.own = m.own; q.flip = s < 0
        if hasattr(m, 'shell'): k = m.shell; q.shell = M(); q.shell.v = [tuple(p) for p in f_(k.v)]; q.shell.f = [f if s > 0 else f[::-1] for f in k.f]; q.shell.c = list(k.c); q.shell.w = list(k.w)
        before = set(bpy.data.objects); o = K_['done'](q, n, MATS[mat], '', outline if mat != 'plain' else 0, sharp or 180); o.visible_shadow = False
        if thick: t = o.modifiers.new('Thickness', 'SOLIDIFY'); t.thickness = thick; t.offset = -1; o.modifiers.move(len(o.modifiers) - 1, 0)
        OBJ[n] = dict(o=o, bone=(bone + L if mirror and bone in ('hand', 'forearm', 'upperarm', 'thigh', 'shin', 'foot') else bone), part=CUR['file'], fixed=1); made.append(o)
        if at is not None: OBJ[n]['stiff'] = np.array(at, float) * (s, 1, 1)
        for e in set(bpy.data.objects) - before - {o}: OBJ[n + ' edge'] = dict(OBJ[n], o=e); made.append(e)
    return made
def _tone(c, dark=1.): return np.clip(c * dark, 0, 1)
def _ridge(p, n, w, h, col, m, closed, style='metal'):
    "A raised edge along points with outward normals."
    T = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; B = np.cross(T, n); B /= np.linalg.norm(B, axis=1)[:, None] + 1e-9
    if style == 'metal': G, k = K_['knife'](p, n, B, w, h, col)
    else: a = np.radians([-160, -120, -75, -25, 25, 75, 120, 160]); G = np.stack([p + B * w * math.sin(t) + n * (h * max(-.4, math.cos(t))) for t in a], 1); k = np.stack([col * (.62 + .38 * max(0, math.cos(t))) for t in a])
    if closed: G = np.concatenate([G, G[:1]])
    m.grid(G, np.tile(k, (len(G), 1, 1)), caps=not closed)
def _loops(F):
    "The open edges of a mesh, as closed rows of vertex numbers."
    E = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): E[(a, b)] = 1
    nx = {}
    for a, b in E:
        if (b, a) not in E: nx.setdefault(b, []).append(a)
    out = []
    while nx:
        s = next(iter(nx)); r = [s]; c = s
        while c in nx:
            d = nx[c].pop()
            if not nx[c]: del nx[c]
            if d == s: break
            r.append(d); c = d
        if len(r) > 12: out.append(r)
    return out
def _even(P, step=.02, it=6):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]; n = max(16, int(d[-1] / step)); Q = np.vstack([P, P[:1]]); u = np.linspace(0, d[-1], n, endpoint=False); P = np.stack([np.interp(u, d, Q[:, i]) for i in range(3)], 1)
    for _ in range(it): P = .5 * P + .25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    return P
class _Metals(dict):
    def __missing__(s, k): raise PartError(f'metal {k!r} is not known: use one of {", ".join(s)}')
_METAL = _Metals({'silver': ('silver', 'c3b4ac'), 'gold': ('gold', 'd2a656'), 'steel': ('silver', '9aa0aa'), 'bronze': ('silver', 'b08050'), 'black': ('silver', '4a4650'), 'copper': ('silver', 'c07a58'), 'brass': ('gold', 'c9a24b')})
def _trimkind(t):
    "A trim is a metal name, or a colour for cloth piping."
    return (_METAL[t][0], _col(_METAL[t][1]), 'metal') if t in _METAL else ('leather', _col(t), 'cord')
def _edges(name, V, F, trim, width, skip=None, src=None):
    mat, col, style = _trimkind(trim); m = M(); T = BVHTree.FromPolygons([Vector(v) for v in V], F); keep = []
    for r in _loops(F):
        p = _even(V[r]);
        if skip is not None and skip(p): continue
        n = np.array([T.find_nearest(Vector(q))[1] for q in p]); c = V.mean(0)
        for _ in range(4): n = n + np.roll(n, 1, 0) + np.roll(n, -1, 0); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        _ridge(p + n * .004, n, width, width * (1.0 if style == 'metal' else .8), col, m, True, style); keep.append(p)
    if len(m.v): made = _place(m, name + ' trim', mat, 'auto', None, False, .006); OBJ[name + ' trim']['like'] = 1
def _poly(edge, a):
    "An edge: one height, or a list of (angle, height) from 0 front to 180 back, the same on both sides."
    if np.ndim(edge) == 0: return np.full(np.shape(a), _h(edge))
    q = sorted((float(x), _h(z)) for x, z in edge); return np.interp(np.abs((np.asarray(a) + 180) % 360 - 180), [x for x, _ in q], [z for _, z in q])

def _shell(name, parts, rules, color, mat, loose, drape, folds, thick, hem=None, trim=None, trim_width=.022, outline=.008, skip=None, side=0, puff=0):
    "Clothing grown from the skin itself: the faces of the body inside the rules, moved outwards. rules: (which tags, distance inside, how to put a point on the edge)."
    V, N, F, tag = BODY['V'], BODY['N'], BODY['F'], BODY['tag']; ok = np.isin(tag, parts);
    if side: ok &= BODY['side'] == side
    d = np.full(len(V), 9.); P = V.copy()
    for who, dist, _ in rules: w = np.isin(tag, who); d = np.where(w, np.minimum(d, dist(V)), d)
    inn = ok & (d >= 0); keep = [f for f in F if any(inn[i] for i in f) and all(ok[i] for i in f)]; _need(len(keep) > 20, f'{name}: nothing of the body lies between these edges'); u = np.array(sorted({i for f in keep for i in f})); pr = np.array([(a, b) for f in keep for a in f for b in f if d[a] < 0 <= d[b]])               # points outside slide along the skin onto the edge itself
    if len(pr): a, b = pr.T; k_ = (-d[a] / np.maximum(d[b] - d[a], 1e-6))[:, None]; s_ = np.zeros_like(V); np.add.at(s_, a, V[a] + (V[b] - V[a]) * k_); c_ = np.bincount(a, minlength=len(V)); o_ = c_ > 0; P[o_] = s_[o_] / c_[o_][:, None]
    for lp in _loops(keep):
        for _ in range(24 if globals().get('REAL', {}).get('v') else 5): P[lp] = .5 * P[lp] + .25 * (np.roll(P[lp], 1, 0) + np.roll(P[lp], -1, 0))
    ix = np.full(len(V), -1); ix[u] = np.arange(len(u)); f2 = [tuple(int(ix[i]) for i in f) for f in keep]; c0 = BODY['cover'][u]; base = P[u]; n_ = N[u]
    E = np.array([(a, b) for f in f2 for a, b in zip(f, f[1:] + f[:1])]); cnt = np.bincount(E[:, 0], minlength=len(u))[:, None] + 1e-9; q = base + n_ * (c0 + loose)[:, None]
    for _ in range(int(150 * drape)): s = np.zeros_like(q); np.add.at(s, E[:, 0], q[E[:, 1]]); q = .4 * q + .6 * s / cnt
    l0 = ((q - base) * n_).sum(1); need = c0 + loose * .7; lift = np.maximum(l0, need)
    for _ in range(26): s = np.zeros(len(u)); np.add.at(s, E[:, 0], lift[E[:, 1]]); lift = np.maximum(need, .4 * lift + .6 * s / cnt[:, 0])
    s = 0; slide = (q - base) - n_ * l0[:, None]; slide *= (ss(np.maximum(d[u], 0) / .15) * min(1, drape * 1.6))[:, None]
    real_ = globals().get('REAL', {}).get('v'); folds = folds * (.35 if globals().get('REAL', {}).get('anime') else 1)
    if folds and not real_:                                                                    # soft creases, most of them where limbs bend and at the waist
        x, y, z = base.T; g = _rg(name); p1, p2, p3 = g.uniform(0, 6.28, 3); near = np.exp(-((z - LAND['waist']) / .35) ** 2) + np.exp(-((z - LAND['knee']) / .3) ** 2)  + .8 * np.exp(-((z - LAND['crotch']) / .3) ** 2) + .28
        w = np.sin(z * 9 + 4 * np.sin(np.arctan2(x - np.sign(x) * .4, -y) * 1.5 + p1) + p2) * np.sin(z * 4 + x * 5 + p3); lift = lift + folds * .034 * near * np.clip(np.abs(w), 0, 1) ** .7 * np.clip((d[u]) / .12, 0, 1) * np.where(tag[u] == 'Arm', .25, 1)
    arm_ = np.isin(tag[u], ('Arm',)) if folds or puff else None
    if puff:                                                                     # a wide sleeve: full above its end, gathered in small pleats where it closes
        cx, cy = _axis('Arm', base[:, 2]); an_ = np.arctan2(np.abs(base[:, 0]) - cx, -(base[:, 1] - cy)); top_ = LAND['shoulder']; e_ = base[arm_, 2].min(); t_ = np.clip((top_ - base[:, 2]) / (top_ - e_), 0, 1)
        full = ss((t_ - .06) / .55) * (1 - .93 * ss((t_ - .80) / .20)); pl = np.abs(np.sin(an_ * 5 + 1.5 * np.sin(t_ * 5))) * ss((t_ - .55) / .4) * .030 + np.abs(np.sin(an_ * 1.5 + t_ * 7)) * .022 * full
        lift = lift + arm_ * (puff * full + pl * min(1, puff / .06))
    R = base + n_ * lift[:, None] + slide; 
    if real_:
        R = _drape(R, u, f2, E, cnt, d[u], loose, (arm_ if puff else 0) * np.ones(len(u)))
        if folds and loose >= .012: k_ = np.cross(R[[q[2] for q in f2]] - R[[q[0] for q in f2]], R[[q[-1] for q in f2]] - R[[q[1] for q in f2]]); g_ = np.zeros_like(R); [np.add.at(g_, [q[i] for q in f2], k_) for i in range(3)]; g_ /= np.linalg.norm(g_, axis=1)[:, None] + 1e-9; R = R + g_ * _wrinkles(R, tag[u], d[u], name, folds)[:, None]
        lift = np.clip(((R - base) * n_).sum(1), c0 + loose * .5, .5)
    c = _col(color); K = np.tile(c, (len(u), 1))
    if hem: t = np.clip((R[:, 2] - R[:, 2].min()) / (np.ptp(R[:, 2]) + 1e-9), 0, 1)[:, None]; K = _col(hem) + (c - _col(hem)) * ss(t / .8)
    K = K * (.70 + .30 * ss(np.maximum(d[u], 0) / .07))[:, None]                    # a little darker right at the edge
    m = M(); m.add(R, f2, K); _place(m, name, mat, 'auto', None, False, outline, thick=thick); o = OBJ[name]; o['src'] = u; real_ and _outward(o['o'], n_); globals().get('REAL', {}).get('anime') and _unfolded(o['o'], E, cnt, (tag[u] == 'Foot') * ss((FIG['foot'][0].min() + .42 - R[:, 1]) / .12) * ss((.36 - R[:, 2]) / .10) if (tag[u] == 'Foot').any() else None); o['tags'] = [OBJ['Body']['tags'][i] for i in u]
    BODY['cover'][u] = np.maximum(BODY['cover'][u], lift + thick * .5 + (trim_width * 1.1 * (d[u] < .06) if trim else 0)); BODY.setdefault('deep', np.zeros(len(V))); BODY['deep'][ok] = np.maximum(BODY['deep'][ok], np.where(d[ok] < 8.9, d[ok], 0)); _VER['n'] += 1
    if trim: _edges(name, R + n_ * .004, f2, trim, trim_width, skip)
    return R, f2
def _unfolded(o, E, cnt, toes=None):
    "No drawn line where cloth is folded tightly in itself (between toes, in the armpit): it would show as scribbles."
    me = o.data; q = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', q); q = q.reshape(-1, 3); s = q.copy()
    for _ in range(30): a = np.zeros_like(s); np.add.at(a, E[:, 0], s[E[:, 1]]); s = .3 * s + .7 * a / cnt
    s /= np.linalg.norm(s, axis=1)[:, None] + 1e-9; w = np.clip(((q * s).sum(1) - .55) / .3, 0, 1)
    for _ in range(2): x = w.copy(); np.minimum.at(x, E[:, 0], w[E[:, 1]] + .3); w = x
    if toes is not None: w = np.minimum(w, 1 - toes)
    ix = np.nonzero(w < .99)[0]; md = o.modifiers.get('Outline')
    if not len(ix) or not md: return
    g = o.vertex_groups.get('Line')
    if not g: g = o.vertex_groups.new(name='Line'); g.add(list(range(len(w))), 1., 'REPLACE'); md.vertex_group = 'Line'
    old = {v.index: next((e.weight for e in v.groups if e.group == g.index), 0.) for v in me.vertices if w[v.index] < .99}
    for i in ix: g.add([int(i)], min(old[int(i)], float(w[i])), 'REPLACE')
def _cut(edge, k, up):
    "Rule: keep what lies below (up=1) or above (up=-1) an edge on part k."
    who = {'Torso': ('Torso', 'Neck'), 'Arm': ('Arm',), 'Leg': ('Leg', 'Foot'), 'All': ('Torso', 'Leg', 'Neck', 'Foot')}[k]
    def at(P): cx, cy = _axis('Torso' if k in ('Torso', 'All') else k, P[:, 2]); return _poly(edge, np.degrees(np.arctan2((np.abs(P[:, 0]) - cx) if k in ('Arm', 'Leg') else P[:, 0], -(P[:, 1] - cy))))
    def put(P): Q = P.copy(); Q[:, 2] = at(P); return Q
    return who, (lambda P: (at(P) - P[:, 2]) * up), put
_NECK = dict(high=lambda: LAND['neck'] + .20, round=lambda: [(0, LAND['neck'] - .16), (40, LAND['neck'] - .04), (90, LAND['neck'] + .06), (180, LAND['neck'] + .04)], v=lambda: [(0, LAND['chest'] + .16), (24, LAND['neck'] - .12), (60, LAND['neck'] + .04), (180, LAND['neck'] + .04)], deep=lambda: [(0, LAND['chest'] - .16), (30, LAND['neck'] - .22), (62, LAND['neck'] + .03), (180, LAND['neck'] + .03)],
    square=lambda: [(0, LAND['chest'] + .22), (33, LAND['chest'] + .24), (40, LAND['neck'] - .05), (180, LAND['neck'] + .02)], strapless=lambda: [(0, LAND['chest'] + .14), (28, LAND['chest'] + .27), (52, LAND['chest'] + .12), (75, LAND['chest'] - .20), (110, LAND['chest'] - .28), (180, LAND['chest'] - .34)])
def _over(b0):
    "What hangs from the waist already (a skirt) counts as a layer for a top written after it: the top then lies over it."
    old = BODY['cover'].copy(); V, N = BODY['V'], BODY['N']
    for T, z0, z1 in SKIRTS:
        for i in np.nonzero(np.isin(BODY['tag'], ('Torso', 'Leg')) & (V[:, 2] > max(z0, b0 - .15)) & (V[:, 2] < z1 + .02))[0]:
            p = V[i]; cx, cy = (float(q) for q in _axis('Torso', p[2])); a = math.atan2(p[0] - cx, -(p[1] - cy)); r = math.hypot(p[0] - cx, p[1] - cy); out = 0; z = min(float(p[2]), z1 - .01)
            for k in (-.16, -.08, 0, .08, .16):
                d = Vector((math.sin(a + k), -math.cos(a + k), 0)); h = T.ray_cast(Vector((cx, cy, z)) + d * 4, -d, 4)
                if h[0] is not None: out = max(out, 4 - h[3])
            if out > r: BODY['cover'][i] = max(BODY['cover'][i], (out - r + .015) / max(.6, abs(N[i][0] * math.sin(a) - N[i][1] * math.cos(a))))
    return old
def shirt(name, color, neck='round', bottom='hip', sleeve='wrist', loose=.03, drape=.5, folds=1., mat='cloth', trim=None, trim_width=.022, hem=None, open_=0, puff=0):
    "A top grown from the body: tunic, shirt, bodice, corset, jacket. neck: high, round, v, deep, square, strapless, a height or [(angle, height), ...]. sleeve: where the sleeves end, or None. open_: how wide it stands open down the front, one number or (at the neck, at the hem). puff: how much the sleeves billow."
    _need(name not in OBJ, f'the name {name!r} is already used in {OBJ[name]["part"] if name in OBJ else ""}: that piece stands already. Leave this one out, or change it there'); e = _NECK[neck]() if isinstance(neck, str) and neck in _NECK else neck; R = [_cut(e, 'Torso', 1), _cut(bottom, 'All', -1)]; parts = ['Torso', 'Neck', 'Leg']
    if sleeve is not None: parts.append('Arm'); R.append(_cut(sleeve, 'Arm', -1)); R.append((('Arm',), _cut(e, 'Torso', 1)[1], lambda P: P))
    else:
        x0 = float(FIG['sh'][0]) - .10; z0 = float(FIG['zt'](300))
        def put(P): Q = P.copy(); Q[:, 0] = np.sign(P[:, 0]) * np.minimum(np.abs(P[:, 0]), x0); return Q
        R.append((('Torso',), lambda P: np.where(P[:, 2] > float(FIG['zt'](272)), x0 + .55 * (1 - ss((P[:, 2] - float(FIG['zt'](272))) / (float(FIG['zt'](238)) - float(FIG['zt'](272))))) - np.abs(P[:, 0]), 9), put))      # the armhole widens downwards, so that the bust stays covered
    if open_:
        o1, o2 = (open_, open_) if np.ndim(open_) == 0 else open_; zb = float(np.min(_poly(bottom, np.arange(0, 181, 5.)))); zt_ = LAND['neck']; _need(0 < min(o1, o2) and max(o1, o2) <= .9, 'open_ is .05 to .9')
        R.append((('Torso', 'Neck', 'Leg'), lambda P: np.where(P[:, 1] < _axis('Torso', P[:, 2])[1], np.abs(P[:, 0]) - .5 * np.interp(P[:, 2], [zb, zt_], [o2, o1]), 9.), None))
    b0 = float(np.min(_poly(bottom, np.arange(0, 181, 5.)))); S_ = [q for q in SKIRTS if b0 < q[2] - .12]; old = _over(b0) if S_ else None
    if S_ and b0 < LAND['crotch'] + .1: report['warnings'].append(f'{name} is written after a skirt and ends below the crotch: there it follows the legs, inside the skirt. Let it end at "hip" and make the lower part as skirt(..., open_=60) after it')
    _shell(name, parts, R, color, mat, loose, drape, folds, .016, hem, trim, trim_width, puff=puff)
    if S_: on_ = np.zeros(len(old), bool); on_[OBJ[name]['src']] = True; BODY['cover'] = np.where(on_, BODY['cover'], old); _VER['n'] += 1
def trousers(name, color, top='waist', bottom='ankle', loose=.03, drape=.6, folds=.8, mat='cloth', trim=None, trim_width=.02):
    "Trousers, shorts or leggings. bottom: where the legs end."
    _shell(name, ['Torso', 'Leg', 'Foot'], [_cut(top, 'Torso', 1), _cut(bottom, 'Leg', -1)], color, mat, loose, drape, folds, .014, None, trim, trim_width)
def sleeves(name, color, top='elbow', bottom='wrist', loose=.03, drape=.3, folds=.6, mat='leather', trim=None, trim_width=.02):
    "Something round both arms: bracers, arm wraps, long glove shafts. top, bottom: heights or [(angle, height), ...] for pointed edges."
    _shell(name, ['Arm'], [_cut(top, 'Arm', 1), _cut(bottom, 'Arm', -1)], color, mat, loose, drape, folds, .014, None, trim, trim_width)
def stockings(name, color, top='thigh', bottom='ankle', loose=.015, drape=.1, folds=0, mat='cloth', trim=None, trim_width=.02):
    "Something round both legs: stockings, leg wraps, greaves of leather."
    _shell(name, ['Leg', 'Foot'], [_cut(top, 'Leg', 1), _cut(bottom, 'Leg', -1)], color, mat, loose, drape, folds, .012, None, trim, trim_width)
def boots(name, color, top='knee', loose=.035, folds=.7, mat='leather', sole="2a1c1a", trim=None, trim_width=.022, cuff=None, heel='block'):
    "Boots with soles, and heels where figure(heel=...) lifts the feet. top: height or [(angle, height), ...]. cuff: colour of a turned-down top. heel: block or slim."
    _need(heel in ('block', 'slim'), 'heel is block or slim')
    R_, _ = _shell(name, ['Leg', 'Foot'], [_cut(top, 'Leg', 1)], color, mat, loose, .35, folds, .012, None, trim, trim_width); y, w, b = FIG['foot']; flat_ = globals().get('REAL', {}).get('v') and FIG['heel'] <= .12; x0 = FIG['an'][0]; n = 40; Y, W, Bt = (crom(q, n)[:, 0] for q in (y, w, b)); Y = Y + np.linspace(.035, -.05, n); W = np.maximum(W, .02) + .035; X = x0 + .045 * np.clip((FIG['an'][1] - Y) / .6, 0, 1); c = _col(sole); m = M(); G = []
    for h, k in ((0, 0), (0, 1.), (1, 1.0), (1, 0)): pass
    top_ = Bt + .035; low = np.maximum(Bt - .05, 0); ring = lambda k, z: np.vstack([np.stack([X + W * k, Y, z], 1), np.stack([X - W * k, Y, z], 1)[::-1]]); m.grid([ring(.05, low), ring(.94, low), ring(1.0, low + .012), ring(1.0, top_), ring(.85, top_ + .01)], c, caps=False); (_sole(name, sole, R_) if flat_ else _heeled(name, sole, R_, heel) if globals().get('REAL', {}).get('v') else _place(m, name + ' sole', 'leather', 'foot', None, True, .007, sharp=40))
    if FIG['heel'] > .12 and not globals().get('REAL', {}).get('v'):
        h = Bt[0] - .02; m = M(); a = np.linspace(0, TAU, 24, endpoint=False); m.grid([np.stack([x0 + r * np.cos(a), Y[0] - .13 + r * np.sin(a) + .04 * (1 - t), np.full(24, h * t)], 1) for t, r in ((0, .045), (.03, .055), (.5, .06), (.85, .085), (1, .11))], c); _place(m, name + ' heel', 'leather', 'foot', None, True, .007)
    if cuff: t = max(_poly(top, 0.), .5) if np.ndim(top) else _h(top); band(name + ' cuff', 'Leg', t + .03, t - .22, cuff, loose=[.035, .07], mat=mat, mirror=True)
def _heeled(name, color, R, kind):
    "Sole and heel measured on the finished boot, so that they fit it."
    P = R[(R[:, 0] > 0) & (R[:, 2] < FIG['heel'] + .5)]; hz = P[P[:, 1] > FIG['an'][1] - .02][:, 2].min(); y1 = P[P[:, 2] < hz + .16][:, 1].max(); y0 = P[:, 1].min(); n = 44; Y = np.linspace(y1, y0, n); lo, hi, B = [], [], []
    for y in Y:
        q = P[np.abs(P[:, 1] - y) < .035]; b = q[:, 2].min(); q = q[q[:, 2] < b + .12]; B.append(b); lo.append(q[:, 0].min()); hi.append(q[:, 0].max())
    sm_ = lambda q, k: np.convolve(np.pad(np.array(q), k, 'edge'), np.hanning(2 * k + 3)[1:-1] / np.hanning(2 * k + 3)[1:-1].sum(), 'valid'); B, lo, hi = sm_(B, 3), sm_(lo, 4), sm_(hi, 4); X, W = (lo + hi) / 2, (hi - lo) / 2 + .014; e = np.linspace(-1, 1, n); W = W * np.maximum(1 - np.abs(e) ** 9, .02) ** .5; Y = Y + .02 * -e; c = _col(color); m = M()
    low = np.maximum(B - .035, -.05); top_ = B + .03; ring = lambda k, z: np.vstack([np.stack([X + W * k, Y, z], 1), np.stack([X - W * k, Y, z], 1)[::-1]]); m.grid([ring(.05, low), ring(.93, low), ring(1.0, low + .012), ring(1.0, top_), ring(.86, top_ + .008)], c, caps=False); _place(m, name + ' sole', 'leather', 'foot', None, True, .006, sharp=40)
    fl = float(low.min()); l = .22 if kind == 'block' else .17; a = np.linspace(0, TAU, 36, endpoint=False); s_ = lambda v: np.sign(v) * np.abs(v) ** .6; yc = y1 + .012 - l / 2; w = float(np.interp(-yc, -Y, W)) * .96; x = float(np.interp(-yc, -Y, X)); end = (.78, .80) if kind == 'block' else (.42, .34); m = M(); G = []
    for t in (0, .04, .3, .6, .85, 1):
        k = t ** 1.4 if kind == 'block' else t ** 2.2; ky, kx = end[0] + (1 - end[0]) * k, end[1] + (1 - end[1]) * k; ky, kx = (ky * .95, kx * .95) if t == 0 else (ky, kx); yy = yc + (1 - ky) * l * .22 + l / 2 * ky * s_(np.cos(a)); xx = x + w * kx * s_(np.sin(a)); G.append(np.stack([xx, yy, fl + (np.interp(-yy, -Y, low) + .02 - fl) * t], 1))
    m.grid(G, c); _place(m, name + ' heel', 'leather', 'foot', None, True, .006, sharp=40)
def gloves(color, top=None, loose=.012, mat='leather', name='Glove', fingers=True, trim=None):
    "Gloves over both hands. top: where the cuff ends, for example 'wrist+.4'."
    _need('Hand.L' in OBJ, 'figure() comes first'); me = OBJ['Hand.L']['o'].data; me.update(); m = M(); c = _col(color); wz = LAND['wrist']; V = np.array([v.co for v in me.vertices]); N = np.array([v.normal for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]
    if not fingers: ok = V[:, 2] > wz - .36; F = [f for f in F if all(ok[i] for i in f)]
    m.add(V + N * (loose + .006), F, c); _finish(m, name, mat, 'Clothes', 'hand', .007, True); _shell(name + ' cuff', ['Arm'], [_cut(top if top is not None else wz + .35, 'Arm', 1)], color, mat, loose + .012, .2, .4, .012, None, trim, .02)

# ---------- cloth that hangs
def _sheet(name, G, K, mat, bone, closed, lining=None, thick=.016, trim=None, trim_width=.022, keep=None, outline=.009, tag=None):
    G = np.array(G); n, w = G.shape[:2]; m = M(); m.grid(G, np.array(K), closed=closed, caps=False); F = m.f if keep is None else [f for f in m.f if keep(f[0] // w, f[0] % w)]; m.f = F; 
    if keep is not None:
        P_ = G.reshape(-1, 3).copy()
        for lp in _loops(F):
            if len(lp) < 90:
                for _ in range(8): P_[lp] = .5 * P_[lp] + .25 * (np.roll(P_[lp], 1, 0) + np.roll(P_[lp], -1, 0))
        G = P_.reshape(G.shape); m.v = [tuple(p) for p in P_]
    N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; in_ = (N * ((G - G.mean((0, 1))) * (1, 1, 0))).sum() < 0; N *= -1 if in_ else 1
    if lining: k = M(); k.v = [tuple(p) for p in (G - N * thick).reshape(-1, 3)]; k.f = [f[::-1] for f in F]; k.c = [tuple(np.array(_col(lining)) * (1 if True else 1))] * len(k.v); k.w = [1.] * len(k.v); _place(k, name + ' lining', mat, bone, None, False, 0)
    _place(m, name, mat, bone, None, False, outline, thick=0 if lining else thick)
    if trim: _edges(name, (G + N * .004).reshape(-1, 3), [f[::-1] for f in F] if in_ else F, trim, trim_width)
    for q in (name, name + ' lining', name + ' trim'):
        if q in OBJ: OBJ[q].pop('like', None); OBJ[q]['bone'] = bone; OBJ[q]['cape' if tag is None else 'tag'] = 1 if tag is None else tag
    return N
def _lengths(t0, bottom, A):
    "One height, or [(angle, height), ...] from 0 front to 180 back: the lowest place, and how much of that length each column has."
    b = _poly(bottom, A); return float(b.min()), (t0 - b) / (t0 - float(b.min()))
def skirt(name, color, top='waist', bottom='knee', flare=.35, folds=14, depth=.05, mat='cloth', open_=0, open_at=0, lining=None, hem=None, trim=None, trim_width=.022, ragged=0, loose=.04, style='soft'):
    "A skirt, coat tails or a tunic's lower half. style: soft (waving folds) or pleated (sharp pressed pleats, close at the hips, hem= is a clean band). bottom: height or [(angle, height), ...]. flare: how much wider at the hem. folds, depth: number and depth of the pleats. open_: width of a slit in degrees at angle open_at. ragged: 0 to 1, torn hem."
    _need(style in ('soft', 'pleated'), 'style is soft or pleated'); pl = style == 'pleated'; t0 = _h(top); n = 220 if not pl else max(220, int(folds) * 14); A = np.linspace(open_at + open_ / 2, open_at + 360 - open_ / 2, n, endpoint=not open_ == 0); b0, len_ = _lengths(t0, bottom, A); _need(t0 > b0 + .1, 'top must be higher than bottom'); zmin = LAND['crotch'] + .15; g = _rg(name); p1 = g.uniform(0, 6.28); H = 60; hang, holes = _rag(name, n, H, ragged); hang = hang * len_; c = _col(color); hc = _col(hem) if hem else c; big = None; G = []; K = []; zf = min(LAND['hip'] + .2, t0 - .1)
    for i, t in enumerate(np.linspace(0, 1, H)):
        z = t0 - (t0 - b0) * t; zz = max(z, zmin); p = spot('Torso', A, np.full(n, zz), loose, .85); cx, cy = _axis('Torso', zz); r = np.hypot(p[:, 0], p[:, 1] - cy); big = r if big is None else np.maximum(big, r); r = big + flare * ss(t * .9 + .1) * (1 + .15 * (t0 - z)); a = np.radians(A)
        if pl:                                                                     # knife pleats: each face slopes in and the next one starts in front of it
            u = (A * folds / 360 + 1e-6) % 1; f = np.where(u < .84, 1 - u / .84, (u - .84) / .16); s_ = t0 - z; r = big + flare * float(np.clip((zf - z) / max(zf - b0, .1), 0, 1)) ** 1.15 + depth * (.22 + .78 * float(ss(s_ / .8))) * f; crease = np.exp(-((u - .84) / .07) ** 2); tone = (.97 - .10 * (u / .84).clip(0, 1) - .42 * crease * float(.35 + .65 * ss(s_ / .5))) * (.80 + .20 * float(sm(t / .05)))
            G.append(np.stack([r * np.sin(a), cy - r * np.cos(a), t0 - (t0 - z) * hang], 1)); K.append((hc if hem and (1 - t) * (t0 - b0) < .13 else c) * tone[:, None]); continue
        f = np.sin(a * folds + .5 * np.sin(a * 3 + p1)); f = np.sign(f) * np.abs(f) ** .75; r = r + depth * f * ss(t * 2.2) * (1 + .5 * t); G.append(np.stack([r * np.sin(a), cy - r * np.cos(a), t0 - (t0 - z) * hang], 1)); K.append((c + (hc - c) * ss((t - .55) / .45)) * (.80 + .20 * ss((f + 1) / 1.1))[:, None] * (.78 + .22 * sm(t / .06)))
    _sheet(name, G, K, mat, 'auto', open_ == 0, lining, .016, trim, trim_width, holes, tag='Skirt'); q_ = M(); q_.grid(np.array(G), np.array(K), closed=open_ == 0, caps=False); SKIRTS.append((BVHTree.FromPolygons([Vector(p) for p in q_.v], [tuple(f) for f in q_.f]), b0, t0)); SHEETS.append(('Torso', np.array(G)[:H // 2].reshape(-1, 3), [f for f in OBJ[name]['o'].data.polygons and [tuple(p.vertices) for p in OBJ[name]['o'].data.polygons] if max(f) < H // 2 * n])); _VER['n'] += 1
def _rag(name, n, H, r):
    "Torn cloth: how much of its length each column keeps, and which faces are holes."
    if not r: return np.ones(n), None
    g = _rg(name); x = np.linspace(0, 1, n); k = max(7, int(9 + 6 * r)); e = np.zeros(n)
    for q, h, w in zip(np.sort(g.uniform(0, 1, k)), g.uniform(.15, 1, k) * r * .34, g.uniform(.02, .055, k)): e = np.maximum(e, h * np.clip(1 - np.abs(x - q) / w, 0, 1) ** 1.3)
    holes = [(g.uniform(.05, .95), g.uniform(.60, .9), g.uniform(.008, .015), g.uniform(.03, .06)) for _ in range(int(9 * r))]
    return 1 - e, (lambda i, j: all(((j / n - a) / w) ** 2 + ((i / H - b) / h) ** 2 > 1 for a, b, w, h in holes))
def _lift_over(G, s, gap=.075):
    "A small cape lies outside every edge, trim and epaulette under it."
    G = np.array(G); sh = G.shape; T = []; lo, hi = G.min((0, 1)) - .1, G.max((0, 1)) + .1
    for n, q in OBJ.items():
        if n.startswith(('Hair', 'Fringe', 'Side ', 'Head', 'Neck')) or n.endswith('.R' if s > 0 else '.L') or q.get('tag') == 'Skirt' or not ('src' in q or 'like' in q or q.get('tag') in ('Arm', 'Torso')): continue
        V = np.array([v.co[:] for v in q['o'].data.vertices])
        if len(V) and (V.max(0) > lo).all() and (V.min(0) < hi).all(): T.append(V)
    if not T: return G
    from mathutils.kdtree import KDTree
    V = np.concatenate(T); V = V[((V > lo) & (V < hi)).all(1)]; kd = KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); push = np.zeros(sh[:2])
    N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; N *= -1 if (N * ((G - G.mean((0, 1))) * (1, 1, 0))).sum() < 0 else 1
    for i in range(sh[0]):
        for j in range(sh[1]):
            p = G[i, j]; k = [V[x] for _, x, _ in kd.find_range(Vector(p), .16)]
            if k: e = np.array(k) - p; h = e @ N[i, j]; side_ = np.linalg.norm(e - h[:, None] * N[i, j], axis=1) < .05; push[i, j] = max(0, (h[side_].max() + gap) if side_.any() else 0)
    push = np.minimum(push, .2); keep_ = push.copy()
    for _ in range(24): Q = np.pad(push, 1, 'edge'); push = np.maximum(keep_, .25 * (Q[2:, 1:-1] + Q[:-2, 1:-1] + Q[1:-1, 2:] + Q[1:-1, :-2]))
    return G + N * push[..., None]
def cape(name, color, top='neck', bottom='calf', spread=95, flare=.55, folds=9, depth=.07, off=.08, mat='cloth', lining=None, hem=None, trim=None, trim_width=.024, ragged=0, clasp=None, pin=None, pin_gem=None, pin_side='right', side=None, point=0):
    "A cape lying on the shoulders and falling down the back. spread: degrees to each side of the back (80 leaves the arms free, 130 covers them). clasp: metal name for a chain across the chest. pin: metal name for one round brooch on a shoulder (pin_side), where a strap of the cape crosses the chest. side: 'left' or 'right' for a small cape on one shoulder only, over that arm (spread 60 to 75). bottom: height or [(angle, height), ...]. point: how much longer the middle of the hem is, for a pointed cape."
    _need(side in (None, 'left', 'right'), "side is 'left', 'right' or None for both shoulders"); _need(0 <= point <= 2, 'point is 0 to 2'); mid_ = 180 if side is None else 106 if side == 'left' else 254; spread = min(spread, 78) if side else spread
    off = max(off, .15) if side else off; t0 = _h(top); b0 = float(np.min(_poly(bottom, np.arange(0, 181, 5.)))); _need(t0 > b0 + .5, 'top must be well above bottom'); _need(20 <= spread <= 178, 'spread is 20 to 178'); n = 200; H = 90; S0 = LAND['shoulder']; lo = LAND['elbow'] if spread < 95 and not side else LAND['wrist'] + .1; fan = lambda z: 180 + (A - 180) * (1 if spread >= 95 or side else .62 + .38 * float(ss((S0 + .05 - z) / .9))); A = np.linspace(mid_ - spread, mid_ + spread, n); a = np.radians(A); c = _col(color); hc = _col(hem) if hem else c; G = []; K = []; hang, holes = _rag(name, n, H, ragged); hang = hang * _lengths(t0, bottom, A)[1] * (1 + point / (t0 - b0) * (1 - np.abs(A - mid_) / spread)); big = np.zeros(n); p1 = _rg(name).uniform(0, 6.28); TT = np.linspace(0, 1, H) ** 1.35; BIG = []
    for t in TT:
        z = t0 - (t0 - b0) * t; zz = max(z, lo); p = spot('Wrap', fan(z), np.full(n, zz), off, .9); cx, cy = _axis('Wrap', zz); r = np.hypot(p[:, 0], p[:, 1] - cy); big = np.maximum(big, r)
        for _ in range(2): big = np.maximum(big, np.convolve(np.pad(big, 6, 'edge'), np.ones(13) / 13, 'valid'))
        BIG.append(big)
    BIG = np.array(BIG); flare = flare * (.30 if side else 1 if spread < 95 else .45); keep_ = BIG.copy()
    for _ in range(60): Q = np.pad(BIG, ((1, 1), (0, 0)), 'edge'); BIG = np.maximum(.5 * BIG + .25 * (Q[2:] + Q[:-2]), keep_ * .985)
    for t, big in zip(TT, BIG):
        z = t0 - (t0 - b0) * t; cy = _axis('Wrap', max(z, lo))[1]; a = np.radians(fan(z)); q = ss((S0 - z) / max(S0 - b0, .5)); r = big + flare * q; f = np.sin((a - math.pi) * folds + .4 * np.sin(a * 5 + p1)); f = np.sign(f) * np.abs(f) ** .7; w_ = depth * f * ss((S0 + .02 - z) / .9) * (1 + .7 * q); r = r + (np.where(w_ < 0, w_ * min(1, (off - .10) / (depth * 1.7 + 1e-6)), w_) if side else w_)   # a fold never dips into the sleeve or cuff under it
        G.append(np.stack([r * np.sin(a), cy - r * np.cos(a) * (1 + .0 * q), t0 - (t0 - z) * hang - .03 * f * q], 1)); K.append((c + (hc - c) * ss((t - .5) / .5)) * (.76 + .24 * ss((f + 1) / 1.1))[:, None])
    if side: G = _lift_over(G, 1 if side == 'left' else -1)
    _sheet(name, G, K, mat, 'chest', False, lining, .034, trim, trim_width, holes)
    if side:
        s_ = 1 if side == 'left' else -1; e_ = 106 - spread; L_ = LAND
        for q in (name, name + ' lining', name + ' trim'):
            if q in OBJ: OBJ[q]['over'] = '.L' if s_ > 0 else '.R'
        if pin or clasp:
            strap(name + ' strap', color, [(s_ * x, z) for x, z in ((e_ + 14, S0 - .02), (e_ - 14, S0 - .20), (-14, L_['chest'] + .22), (-48, L_['chest'] - .02), (-80, L_['chest'] - .14), (-112, L_['chest'] - .06), (-148, L_['chest'] + .22), (-176, S0 - .06))], width=.10, mat=mat, lift=.035)
            ornament(name + ' brooch', 'Torso', s_ * (e_ + 4), S0 - .09, (.25, .25), 'round', metal=pin or clasp, gem=pin_gem, lift=.09)
        return
    if clasp: G = np.array(G); i = 6; x, y = G[i, 0], G[i, -1]; mid = spot('Torso', 0., x[2] - .16, .05); chain(name + ' chain', [tuple(x), tuple(x * .55 + mid * .45 - (0, 0, .02)), tuple(mid), tuple(y * .55 + mid * .45 - (0, 0, .02)), tuple(y)], clasp)
    if pin:
        s_ = -1 if pin_side == 'right' else 1; e_ = min(180 - spread, 80); strap(name + ' strap', color, [(e_ + 6, S0 + .02), (e_ * .5, S0 - .10), (0, S0 - .20), (-e_ * .5, S0 - .10), (-e_ - 6, S0 + .02)], width=.13, mat=mat, lift=.045)
        ornament(name + ' brooch', 'Torso', s_ * e_ * .74, S0 - .05, (.27, .27), 'round', metal=pin, gem=pin_gem, lift=.075)
def hood(name, color, up=False, lining=None, mat='cloth', trim=None, size=1.0, trim_width=.024):
    "A hood: down it lies in folds round the neck and on the back, up it frames the face."
    c = _col(color); s = FIG['sc'] * size; n = 120;
    if up:
        A = np.linspace(38, 322, n); a = np.radians(A); G = []; K = []; top = LAND['crown'] + .16 * size
        for t in np.linspace(0, 1, 60):
            z = top - (top - LAND['neck'] + .05) * t; q = math.sqrt(max(0, 1 - (1 - min(t / .62, 1)) ** 2)); w = (.03 + (.72 - .16 * ss((t - .6) / .4)) * q) * size; b = (.05 + (.92 - .30 * ss((t - .6) / .4)) * q) * size; fr = .62 * q * size; cy = -.02; y = np.where(np.cos(a) > 0, cy - fr * np.cos(a) * 1.0, cy - b * np.cos(a)); G.append(np.stack([w * np.sin(a), y, np.full(n, z) + .06 * np.cos(a) * q], 1)); K.append(np.tile(c * (.85 + .15 * math.cos(t * 9)), (n, 1)))
        _sheet(name, G, K, mat, 'head', False, lining or color, .03, trim, trim_width); return
    z0 = LAND['neck'] + .16; m = M(); a = np.linspace(0, TAU, n, endpoint=False); G = []; K = []; g = _rg(name).uniform(0, 6.28); k = (1 - np.cos(a)) / 2
    for u in np.linspace(0, TAU, 40, endpoint=False):                                 # a thick soft ring, low in front, a bag at the back
        r0 = .27 + .12 * k; w = (.10 + .13 * k ** 1.5) * size; h = (.12 + .20 * k ** 2) * size; f = 1 + .10 * np.sin(u * 3 + a * 2 + g) + .05 * np.sin(u * 5 - a * 5); r = r0 + w * (1 + np.cos(u)) * f * .9; z = z0 - .17 * (1 - k) - .10 * k + h * np.sin(u) * f - .24 * k ** 2 * (1 + np.cos(u)) * size; G.append(np.stack([r * np.sin(a) * 1.25, .05 - r * np.cos(a), z], 1)); K.append(np.tile(c, (n, 1)) * (.72 + .28 * ss((np.sin(u * 3 + a * 2 + g) + 1) / 1.2))[:, None])
    G = np.array(G); f = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % 40) * n + (j + 1) % n, ((i + 1) % 40) * n + j) for i in range(40) for j in range(n)]; m.add(G.reshape(-1, 3), f, np.array(K).reshape(-1, 3)); _place(m, name, mat, 'chest', None, False, .010)
def band(name, on, top, bottom, color, loose=.03, mat='leather', bone='auto', mirror=None, trim=None, trim_width=.02, thick=.02, drape=.3, folds=0):
    "A closed band round Torso, Arm, Leg or Neck between two heights: belt, sash, cuff, collar. top and bottom may be [(angle, height), ...]. loose: one number or [top, bottom]."
    if 'epaul' in name.lower(): report['warnings'].append(f'{name}: a band looks like two bare lines round the arm there. Take it out and use epaulettes("{name}", "{color}")')
    if on == 'Head' and bone == 'auto': bone = 'head'
    mirror = on in ('Arm', 'Leg') if mirror is None else mirror; n = 140; A = np.linspace(0, 360, n, endpoint=False); T, B = _poly(top, A), _poly(bottom, A); _need((T > B).all(), 'top must be higher than bottom'); lo_, hi_ = _span(on); _need(T.max() <= hi_ + .12 and B.min() >= lo_ - .12, f'{name}: {on} reaches only from {lo_:.2f} to {hi_:.2f}, this band lies outside it and would float'); L = np.array(loose, float).ravel(); H = max(8, int((T - B).max() / .025)); G = []; c = _col(color); g = _rg(name).uniform(0, 6.28); K = []
    for t in np.linspace(0, 1, H): l = np.interp(t, np.linspace(0, 1, len(L)), L); w = np.sin(t * 11 + 2.2 * np.sin(np.radians(A) * 2 + g) + g) * folds * .02 * math.sin(math.pi * t); G.append(spot(on, A, T + (B - T) * t, l + w, drape)); K.append(np.tile(c * (.80 + .20 * sm(min(t, 1 - t) / .12)), (n, 1)))
    G = np.array(G); m = M(); m.grid(G, np.array(K), caps=False); made = _place(m, name, mat, bone, None, mirror, .008, thick=thick)
    for L_ in (('.L', '.R') if mirror else ('',)): OBJ[name + L_]['tag'] = on if on != 'Neck' else 'Neck'
    if trim:
        mt, col, st = _trimkind(trim); k = M()
        for e, z in ((0, T), (-1, B)): p = _even(G[e], .02, 3); n_ = np.cross(np.roll(p, -1, 0) - np.roll(p, 1, 0), (0, 0, 1.)); n_ *= np.sign((n_ * (p - p.mean(0))).sum()); n_ /= np.linalg.norm(n_, axis=1)[:, None]; _ridge(p + n_ * .006, n_, trim_width, trim_width, col, k, True, st)
        _place(k, name + ' trim', mt, bone, None, mirror, .006)
        for L_ in (('.L', '.R') if mirror else ('',)): OBJ[name + ' trim' + L_]['tag'] = on
    if on in ('Torso', 'Arm', 'Leg') and float(np.max(T - B)) > .02: SHEETS.append((on, G.reshape(-1, 3) , m.f)); _VER['n'] += 1
def belt(name, color, z='waist', height=.16, tilt=0, loose=.035, mat='leather', trim=None, buckle='silver', on='Torso'):
    "A belt with a buckle. tilt: how much lower it hangs on her left side (minus: right)."
    z = _h(z); n = 160; A = np.linspace(0, 360, n, endpoint=False); Z = z - tilt * np.sin(np.radians(A)); G = [spot(on, A, Z + height * (.5 - t), loose + .012 * math.sin(math.pi * t), .8) for t in np.linspace(0, 1, 9)]; c = _col(color); m = M(); m.grid(G, np.array([np.tile(c * (.7 + .3 * sm(min(t, 1 - t) / .2)), (n, 1)) for t in np.linspace(0, 1, 9)]), caps=False); _place(m, name, mat, 'auto', None, False, .008, thick=.03); OBJ[name]['tag'] = 'Torso'; k = M(); L = K_['lin']('1a0f0e')
    for t in (.14, .86): q = spot(on, np.append(A, 360), np.append(Z, Z[0]) + height * (.5 - t), loose + .016, .8); _ridge(q[:-1], (lambda v: v / np.linalg.norm(v, axis=1)[:, None])((q[:-1] - q[:-1].mean(0)) * (1, 1, 0)), .006, .008, c * .45, k, True, 'cord')
    _place(k, name + ' stitching', 'leather', 'auto', None, False, 0); OBJ[name + ' stitching']['tag'] = 'Torso'; SHEETS.append((on, np.array(G).reshape(-1, 3), m.f)); _VER['n'] += 1
    if trim: mt, col, st = _trimkind(trim); k = M(); [_ridge(_even(np.array(G[e]), .02, 2), (lambda p: (lambda v: v / np.linalg.norm(v, axis=1)[:, None])((p - p.mean(0)) * (1, 1, 0)))(_even(np.array(G[e]), .02, 2)), .016, .016, col, k, True, st) for e in (0, -1)]; _place(k, name + ' trim', mt, 'auto', None, False, .006); OBJ[name + ' trim']['tag'] = 'Torso'
    if buckle: ornament(name + ' buckle', on, 0, z, (height * 1.25, height * 1.35), 'buckle', metal=buckle)

# ---------- lines, trims, metal
def _runs(on, points, n=None):
    P = np.array([(float(a), _h(z)) for a, z in points]); k = n or max(10, int(14 * len(P))); return crom(P, k)
def piping(name, on, points, width=.02, trim='silver', mirror=None, closed=False, lift=.004):
    "A raised line laid on a surface through (angle, height) points: metal ridge, cord, strap edge, lacing."
    if on == 'Torso' and any(abs(float(b[0]) - float(a[0])) > 55 and abs(_h(b[1]) - _h(a[1])) > .8 for a, b in zip(points, points[1:])): report['warnings'].append(f'{name} jumps from one side of the body to the other and lies as a loose cord across it. All points of one piping are ONE line: write a second piping for the other side')
    mirror = on in ('Arm', 'Leg') if mirror is None else mirror; mt, col, st = _trimkind(trim); m = M(); q = _runs(on, points, 24 * len(points)); p = spot(on, q[:, 0], q[:, 1], lift, .3); n = spot(on, q[:, 0], q[:, 1], lift + .05, .3) - p; n /= np.linalg.norm(n, axis=1)[:, None]; _ridge(p, n, width, width, col, m, closed, st); _place(m, name, mt, 'auto', None, mirror, .006)
    for L in (('.L', '.R') if mirror else ('',)): OBJ[name + L]['tag'] = 'Torso' if on == 'Wrap' else on
def strap(name, color, points, width=.09, mat='leather', lift=.03, buckle=None, on='Torso'):
    "A flat strap over the chest or round a limb through (angle, height) points: quiver strap, harness, lacing."
    q = _runs(on, points, 90); c = _col(color); p = spot(on, q[:, 0], q[:, 1], lift, .7)
    for _ in range(12): p[1:-1] = .5 * p[1:-1] + .25 * (p[2:] + p[:-2])
    n = spot(on, q[:, 0], q[:, 1], lift + .06, .7) - spot(on, q[:, 0], q[:, 1], lift, .7); n /= np.linalg.norm(n, axis=1)[:, None]; T = np.gradient(p, axis=0); B = np.cross(T, n); B /= np.linalg.norm(B, axis=1)[:, None]; w = width / 2; G = np.stack([p - B * w - n * .012, p - B * w + n * .010, p - B * w * .86 + n * .016, p - B * w * .74 + n * .008, p + B * w * .74 + n * .008, p + B * w * .86 + n * .016, p + B * w + n * .010, p + B * w - n * .012], 1); m = M(); m.grid(G, np.tile(np.stack([c * k for k in (.6, .8, 1.15, .55, 1, 1.15, .8, .6)]), (len(G), 1, 1))); mir = on in ('Arm', 'Leg'); _place(m, name, mat, 'auto', None, mir, .007)
    for L in (('.L', '.R') if mir else ('',)): OBJ[name + L]['tag'] = on
    if buckle: a, z = q[30]; ornament(name + ' buckle', on, a, z, (width * 1.3, width * 1.5), 'buckle', metal=buckle, lift=lift)
def _under(p):
    "The colour of the garment that lies under a point."
    best = (9, None)
    for n, q in OBJ.items():
        if n.endswith((' trim', ' lines', ' trim.L', ' trim.R', '.R')) or 'Col' not in q['o'].data.color_attributes: continue
        m_ = q['o'].data; V = np.empty(len(m_.vertices) * 3); m_.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        if not len(V): continue
        d = np.linalg.norm(V - p, axis=1); i = int(d.argmin())
        if d[i] < best[0] - .004: best = (d[i], np.array(m_.color_attributes['Col'].data[i].color[:3]))
    return best[1]
def _streak(name, p, color):
    "A streak of light is a lighter tone of what it lies on."
    c = _under(p); lit = None if c is None else np.minimum(c * 2.2 + .025, 1)
    if color and lit is not None:
        g = _col(color); u, v = g - g.mean(), c - c.mean()
        if np.linalg.norm(u) > .08 and np.linalg.norm(v) > .01 and u @ v / (np.linalg.norm(u) * np.linalg.norm(v)) < .3: report['warnings'].append(f'{name}: this shine has another colour than the garment under it and looks like a scratch. Leave color= out: then it is a lighter tone of the garment')
    return _col(color) if color or lit is None else lit
def seam(name, on, points, color=None, width=.0065, mirror=None, shine=False):
    "A fine drawn line on cloth or leather: seam, crease, stitching. shine: a bright painted streak instead."
    mirror = on in ('Arm', 'Leg') if mirror is None else mirror; m = M(); S = lambda x, r, o=0: spot(on, x, -np.asarray(r, float), np.asarray(o, float) + .006); q = _runs(on, points, 8 * len(points)); n = len(q); p = spot(on, q[:, 0], q[:, 1], .010); nr = spot(on, q[:, 0], q[:, 1], .05) - p; nr /= np.linalg.norm(nr, axis=1)[:, None]; B = np.cross(np.gradient(p, axis=0), nr); B /= np.linalg.norm(B, axis=1)[:, None]
    g_ = _streak(name, p[len(p) // 2], color) if shine else None
    for k, (w, c) in enumerate(((width, _col(color or '1e1216')),) if not shine else ((width * 2.6, g_ * .55), (width * 1.0, g_))): W = (w * np.sin(np.pi * np.clip(np.linspace(0, 1, n), .03, .97)) ** .6)[:, None]; m.grid(np.stack([p - B * W + nr * .002 * k, p + nr * (.003 + .002 * k), p + B * W + nr * .002 * k, p - nr * .004], 1), c)
    _place(m, name, 'plain', 'auto', None, mirror, 0)
    for L in (('.L', '.R') if mirror else ('',)): OBJ[name + L]['tag'] = on
def lacing(name, color, on='Torso', angle=0, top='chest', bottom='waist', width=.16, rows=6, trim=None):
    "Crossed laces between two rows of eyelets."
    a, b = _h(top), _h(bottom); m = M(); c = _col(color); e = M(); S = _chart(on, angle, (a + b) / 2, .4); hh = (a - b) * 50; W = width * 50; Y = np.linspace(-hh, hh, rows); w = _where(on, angle, (a + b) / 2)
    for i, y in enumerate(Y):
        for s in (-1, 1):
            q = np.linspace(0, TAU, 14, endpoint=False); p = S(s * W + 2.2 * np.cos(q), y + 2.2 * np.sin(q), .02); n = S(0, y, .06) - S(0, y, .02); n = n / np.linalg.norm(n); _ridge(p, np.tile(n, (14, 1)), .008, .010, _col(_METAL['silver'][1]), e, True)
            if i < rows - 1: t = np.linspace(0, 1, 12); p = S(s * W * (1 - 2 * t), y + (Y[i + 1] - y) * t, .03 + .014 * np.sin(np.pi * t) * (1 if s > 0 else .3)); n = np.tile(n, (12, 1)); _ridge(p, n, .014, .012, c, m, False, 'cord')
    _place(m, name, 'leather', 'auto', w, on in ('Arm', 'Leg'), .005); _place(e, name + ' eyelets', 'silver', 'auto', w, on in ('Arm', 'Leg'), .004)
def chain(name, points, metal='gold', width=.02, bone='chest'):
    "A cord or fine chain through 3D points."
    mt, col, _ = _trimkind(metal); P = crom(np.array(points, float), 120); m = M(); u = np.linspace(0, TAU, 10, endpoint=False); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; G = []; K = []
    for i, (p, t) in enumerate(zip(P, T)): b = np.cross(t, (0, 0, 1.) if abs(t[2]) < .9 else (0, 1., 0)); b /= np.linalg.norm(b); n = np.cross(b, t); r = width * (.72 + .28 * abs(math.sin(i * .9))); G.append(p + r * (np.outer(np.cos(u), b) + np.outer(np.sin(u), n))); K.append(np.tile(col * (.7 + .5 * abs(math.sin(i * .9))), (10, 1)))
    m.grid(G, np.array(K)); _place(m, name, mt, bone, None, False, .006)
_wr, _pl, _rc = K_['wr_'], K_['pl_'], K_['rc_']
def _mm(q): return [(-p[0], *p[1:]) for p in q]
def _design(style, w, h, co):
    "Carved shapes in hundredths of a unit; w, h half sizes. Gives parts, the hole for an inlay, and gems (x, row, half w, half h)."
    both = lambda *q: [x for p in q for x in (_wr(*p[0], **(p[1] if len(p) > 1 else {})), _wr(*_mm(p[0]), **(p[1] if len(p) > 1 else {})))]; t = max(min(w, h) * .11, .7); P = lambda *q: [(x * w, y * h) for x, y in q]; W = lambda *q: [(x * w, y * h, k * t) for x, y, k in q]; ring = lambda *q: q + tuple((-x, y) for x, y in q[::-1] if abs(x) > 1e-6)
    if style == 'shield':
        o = P(*ring((0, -1), (.45, -.82), (1, -.72), (.92, -.1), (.62, .45), (0, 1))); return [_pl(o, co, lip=1, h=.9, ridge=[[(0, -h * .9), (0, h * .9)]], rise=t * 1.2, reach=w * .8)] + both((W((0, -1, .8), (.45, -.82, 1.1), (1, -.72, .5)),), (W((1, -.72, .5), (.92, -.1, 1.2), (.62, .45, 1.2), (0, 1, .5)),), (W((.12, -.5, .2), (.55, -.42, .8), (.5, .05, .7), (.12, .5, .2)), dict(base=.7))), None, [(0, -h * .12, w * .17, h * .24)]
    if style == 'diamond':
        o = P(*ring((0, -1), (.35, -.35), (1, 0), (.35, .4), (0, 1))); f = [(x * .52, y * .56) for x, y in o]; return [_pl(o, co, holes=[f], lip=.6, h=.8)] + both((W((0, -1, .3), (.35, -.35, 1.3), (1, 0, .3)),), (W((1, 0, .3), (.35, .4, 1.3), (0, 1, .3)),), (W((0, -.62, .3), (.2, -.22, .8), (.54, 0, .5)),), (W((.54, 0, .5), (.2, .24, .8), (0, .62, .3)),)), f, [(0, 0, w * .16, h * .30)]
    if style == 'wings':
        return [_pl(P(*ring((0, -.55), (.2, -.1), (.16, .4), (0, 1))), co, lip=.5, h=.8)] + both((W((0, -.2, 1.4), (.3, -.62, 1.7), (.68, -.95, 1.3), (1, -1, .2)),), (W((.05, 0, 1.4), (.42, -.28, 1.5), (.78, -.40, 1.0), (.98, -.62, .2)),), (W((.05, .2, 1.2), (.4, .08, 1.3), (.72, .10, .8), (.86, -.12, .2)),), (W((.04, .4, 1.0), (.3, .42, 1.0), (.5, .3, .2)),), (W((.68, -.95, .8), (.62, -.6, .8), (.42, -.28, .9)),), (W((0, 1, .3), (.17, .4, 1.1), (.2, -.1, 1.1), (0, -.55, .4)),)), None, [(0, .15, w * .09, h * .30)]
    if style == 'spike':
        o = P(*ring((0, -1), (.55, -.3), (1, .1), (.5, .35), (0, 1))); return [_pl(o, co, lip=.8, h=.7, ridge=[[(0, -h), (0, h)]], rise=t, reach=w)] + both((W((0, -1, .2), (.55, -.3, 1.3), (1, .1, .6)),), (W((1, .1, .6), (.5, .35, 1.3), (0, 1, .2)),)), None, [(0, 0, w * .20, h * .26)]
    if style == 'scroll':
        return both((W((0, .9, .4), (.35, .45, 1.2), (.3, -.1, 1.4), (.62, -.45, 1.3), (.95, -.2, 1), (.78, .12, .8), (.6, -.05, .3)),), (W((0, -.95, .3), (.22, -.5, 1.1), (.05, -.1, 1.0), (.3, .3, .9), (.62, .45, .2)),), (W((.3, -.1, .8), (.5, .2, .8), (.85, .5, .15)),)), None, [(0, .1, w * .10, h * .2)]
    if style == 'buckle':
        o = P(*ring((0, -1), (.86, -1), (1, -.8), (1, .8), (.86, 1), (0, 1))); f = P(*ring((0, -.62), (.66, -.62), (.66, .62), (0, .62))); return [_pl(o, co, holes=[f], lip=.7, h=1.1), _wr((-w * .75, 0, t * .7), (w * .2, 0, t * .6), (w * .95, 0, t * .5), base=.7)], f, []
    if style == 'round':
        a = np.linspace(0, TAU, 28, endpoint=False); o = [(w * math.cos(q), h * math.sin(q)) for q in a]; i = [(w * .62 * math.cos(q), h * .62 * math.sin(q)) for q in np.append(a, 0)]; return [_pl(o, co, lip=1, h=.9)] + [_wr(*[(x, y, t * .8) for x, y in i], base=.5)], None, [(0, 0, w * .32, h * .32)]
    if style == 'star':
        o = [(w * r * math.sin(q), -h * r * math.cos(q)) for q, r in zip(np.linspace(0, TAU, 16, endpoint=False), [1, .42, .72, .42] * 4)]; return [_pl(o, co, lip=.6, h=.8)] + [_wr((0, 0, t), (w * r * math.sin(q) * .95, -h * r * math.cos(q) * .95, .2), base=.5) for q, r in zip(np.linspace(0, TAU, 8, endpoint=False), [1, .72] * 4)], None, [(0, 0, w * .17, h * .17)]
    if style == 'leaf':
        o = P(*ring((0, -1), (.5, -.5), (.8, .05), (.5, .6), (0, 1))); return [_pl(o, co, lip=.5, h=.6, ridge=[[(0, -h), (0, h)]], rise=t, reach=w)] + [_wr((0, -h, .2), (0, 0, t), (0, h, .4), base=.8)] + both(*[(W((0, y + .28, .6), (.3, y + .08, .5), (.55, y - .12, .15)), dict(base=.7)) for y in (-.45, -.1, .25)]), None, []
    raise PartError('style is shield, diamond, wings, spike, scroll, buckle, round, star or leaf')
STYLES = ('shield', 'diamond', 'wings', 'spike', 'scroll', 'buckle', 'round', 'star', 'leaf')
def ornament(name, on, angle, height, size, style='shield', metal='silver', plate_=None, inlay=None, gem=None, mirror=None, lift=.012, turn=0, bone='auto'):
    "A carved piece of metalwork: brooch, buckle, kneecap, crest. size: (width, height). gem: colour of its stone. inlay: colour behind openings. mirror: also on the other side."
    if on == 'Head' and bone == 'auto': bone = 'head'
    _need(style in STYLES, f'style is one of {", ".join(STYLES)}'); _need(metal in _METAL, f'metal is one of {", ".join(_METAL)}'); z = _h(height); mirror = (on in ('Arm', 'Leg')) if mirror is None else mirror; w, h = (float(x) * 50 for x in (size if np.ndim(size) else (size, size))); _need(1.5 <= w <= 90 and 1.5 <= h <= 120, 'size is .03 to 1.8 wide and up to 2.4 high'); S0 = _patch(on, angle, z, w, h); r = math.radians(turn); S = (lambda x, row, off=0: S0(np.asarray(x, float) * math.cos(r) - np.asarray(row, float) * math.sin(r), np.asarray(x, float) * math.sin(r) + np.asarray(row, float) * math.cos(r), off)) if turn else S0
    mt, col, _ = _trimkind(metal); old = dict(K_['CO']); K_['CO'].update(silver=col, sdark=col * .5, slight=np.minimum(col * 1.55, 1), gold=col); at = _where(on, angle, z) + 0; pl = _col(plate_) if plate_ else col * .62
    try:
        parts, hole, gems = _design(style, w, h, pl); m = M(); big = max(w, h); K_['carve'](m, S, parts, lift=lift, step=max(1.1, big / 26), res=max(.45, big / 75), thick=.03, free=.4); _place(m, name, mt, bone, at, mirror, .007, 'Accessories', sharp=32)
        if hole is not None and inlay: q = M(); K_['plate'](q, S, hole, .004, 1, _col(inlay), lift=lift * .4, thick=.02); _place(q, name + ' inlay', 'leather', bone, at, mirror, .004, 'Accessories')
        if gem and gems:
            K_['CO'].update(gem=_col(gem), gemlit=np.minimum(_col(gem) * 1.4 + .25, 1)); q = M(); [K_['gem'](q, S, (x, y), max(a, 1.2), max(b, 1.4), lift=lift + .016 + .012 * min(big / 20, 1.5), up=.03 + .02 * min(big / 20, 1.5)) for x, y, a, b in gems]; _place(q, name + ' gem', 'gem', bone, at, mirror, .006, 'Accessories', sharp=30)
    finally: K_['CO'].clear(); K_['CO'].update(old)
def jewel(name, on, angle, height, size, color, metal='silver', mirror=None, bone='auto', lift=.012):
    "One cut stone in a metal setting."
    ornament(name, on, angle, height, size, 'round', metal=metal, gem=color, mirror=mirror, bone=bone, lift=lift)
def epaulettes(name, color, trim='gold', fringe='gold', length=.46, width=.34, mat='cloth', button='gold', side=None):
    "Shoulder tabs of a uniform: cloth with an edge, a button at the neck side and a fringe at the outer end. fringe=None: without. A shoulder under a small cape is left out."
    _need(.2 <= length <= .8 and .15 <= width <= .6, 'length is .2 to .8 and width .15 to .6'); _need(side in (None, 'left', 'right'), "side is 'left', 'right' or None for both"); under = {q['over'] for q in OBJ.values() if q.get('over')}; V, F = [], []
    for n, q in OBJ.items():
        if 'src' in q or n == 'Body': k = len(V); me = q['o'].data; V += [v.co.copy() for v in me.vertices]; F += [tuple(i + k for i in p.vertices) for p in me.polygons]
    T = BVHTree.FromPolygons(V, F); sh = np.array(FIG['sh'], float); made = 0
    for L, s in (('.L', 1), ('.R', -1)):
        if L in under or (side and (side == 'left') != (s > 0)): continue
        made += 1; x1 = sh[0] + .10; U_ = np.linspace(0, 1, 34); W_ = np.linspace(-1, 1, 17); half = width / 2 * np.where(U_ > .72, np.sqrt(np.maximum(1 - ((U_ - .72) / .285) ** 2, 0)), 1); half = np.maximum(half * (.82 + .18 * U_), .012); G = np.zeros((34, 17, 3))
        for i, u in enumerate(U_):
            for j, w in enumerate(W_):
                x, y = x1 - length * (1 - u), sh[1] + .02 + half[i] * w; h = T.ray_cast(Vector((s * x, y, LAND['chin'])), Vector((0, 0, -1)), 3); G[i, j] = (x, y, h[0].z if h[0] is not None else np.nan)
        z = G[..., 2]; _need(np.isfinite(z).mean() > .7, f'{name}: there is no shoulder to lie on'); z[~np.isfinite(z)] = np.nanmin(z); base = z.copy()
        for _ in range(30): Q = np.pad(z, 1, 'edge'); z = np.maximum(.25 * (Q[2:, 1:-1] + Q[:-2, 1:-1] + Q[1:-1, 2:] + Q[1:-1, :-2]), base)
        G[..., 2] = z + .035; N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; N *= np.sign(N[..., 2:3]); flip = np.array((s, 1, 1)); c = _col(color); m = M(); P_ = G * flip; m.grid(P_ if s < 0 else P_[:, ::-1], np.tile(c, (34, 17, 1)), closed=False, caps=False); _place(m, name + L, mat, 'auto', None, False, .008, thick=.03); OBJ[name + L]['tag'] = 'Torso'
        rim = np.vstack([G[:, 0], G[-1, 1:-1], G[::-1, -1], G[0, -2:0:-1]]); rn = np.vstack([N[:, 0], N[-1, 1:-1], N[::-1, -1], N[0, -2:0:-1]]); mt, col, st = _trimkind(trim); k = M(); _ridge((rim + rn * .006) * flip, rn * flip, .022, .02, col, k, True, st); _place(k, name + ' edge' + L, mt, 'auto', None, False, .006); OBJ[name + ' edge' + L]['tag'] = 'Torso'
        if button: p = G[5, 8]; mt, col, _ = _trimkind(button); k = M(); a = np.linspace(0, TAU, 18, endpoint=False); k.grid([(p + np.stack([.045 * r * np.cos(a), .045 * r * np.sin(a), np.full(18, .012 + .03 * h)], 1)) * flip for r, h in ((1.0, -.5), (1, .1), (.85, .5), (.5, .85), (.08, 1))][::s], col, caps=False); _place(k, name + ' button' + L, mt, 'auto', None, False, .005); OBJ[name + ' button' + L]['tag'] = 'Torso'
        if fringe:
            mt, col, _ = _trimkind(fringe); k = M(); o = [i for i in range(len(rim)) if rim[i, 0] > x1 - length * .30]; R_ = crom(rim[o], 26); a = np.linspace(0, TAU, 7, endpoint=False); mid = np.array((x1 - length * .30, sh[1] + .02))
            for i, p in enumerate(R_):
                d = p[:2] - mid; d /= np.linalg.norm(d) + 1e-9; l = .19 + .012 * math.sin(i * 2.4); C_ = [p + np.array((d[0] * .05 * math.sin(t * 1.6), d[1] * .05 * math.sin(t * 1.6), -l * t)) for t in np.linspace(0, 1, 6)]
                k.grid([(q + np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1)) * flip for q, r in zip(C_, (.014, .016, .016, .017, .017, .010))][::s], col * (.88 + .12 * (i % 2)), caps=True)
            _place(k, name + ' fringe' + L, mt, 'auto', None, False, .004); OBJ[name + ' fringe' + L]['tag'] = 'Torso'
    _need(made, f'{name}: this shoulder lies under the cape')
def armor(name, on, top, bottom, angle=0, spread=70, metal='silver', plate_=None, ridge=True, layers=1, lift=.03, flare=.02, gem=None, inlay=None, rich=True, mirror=None, point=.12, bone='auto'):
    "Bent armour plates over a part: bracer, greave, pauldron, breastplate, tassets. spread: degrees to each side of angle. point: how far the ends run into a point. layers: plates that overlap from top to bottom."
    _need(5 <= spread <= 120, f'{name}: spread is 5 to 120 degrees to each side. A strap or ring that goes all the way round is a band(...), with ornament(..., "buckle") as its buckle')
    t0, b0 = _h(top), _h(bottom); _need(t0 > b0 + .08, 'top must be higher than bottom'); mirror = on in ('Arm', 'Leg') if mirror is None else mirror; mt, col, _ = _trimkind(metal); old = dict(K_['CO']); K_['CO'].update(silver=col, sdark=col * .5, slight=np.minimum(col * 1.55, 1)); pl = _col(plate_) if plate_ else col * .62; zc = (t0 + b0) / 2; S0 = _chart(on, angle, zc, .8); r = float(np.linalg.norm(spot(on, angle + 8, zc) - spot(on, angle - 8, zc))) / 16; m = M(); step = (t0 - b0) / layers
    try:
        for i in range(layers):
            z1, z0 = t0 - i * step, t0 - (i + 1) * step - (.05 if i < layers - 1 else 0); w = spread * r * 100 * (1 - .06 * i); a, b = (zc - z1) * 100, (zc - z0) * 100; p = point * 100; k = lift + .012 * (layers - 1 - i); S = lambda x, row, off=0, a=a, b=b, k=k: S0(x, row, np.asarray(off, float) + flare * np.clip((np.asarray(row, float) - a) / (b - a), 0, 1) ** 2)
            o = [(0, a - p), (w * .55, a - p * .25), (w, a + (b - a) * .10), (w * .97, a + (b - a) * .55), (w * .62, b - p * .2), (0, b + p)]; o = o + [(-x, y) for x, y in o[::-1] if x]; e = max(1.0, min(w, (b - a)) * .035); q = [_pl(o, pl, lip=1, h=.9, ridge=[[(0, a - p), (0, b + p)]] if ridge else (), rise=1.6, reach=w * .7)]
            for l in ([(0, a - p, e), (w * .55, a - p * .25, e * 1.2), (w, a + (b - a) * .10, e * .7)], [(w, a + (b - a) * .10, e * .7), (w * .97, a + (b - a) * .55, e), (w * .62, b - p * .2, e * 1.2), (0, b + p, e * .6)]): q += [_wr(*l), _wr(*_mm(l))]
            if rich:
                c_ = (a + b) / 2; sc2 = lambda f, g: [(x * f, c_ + (y - c_) * g) for x, y in o]; q.append(_rc(sc2(.70, .74), .8, _col(inlay) if inlay else None)); half = [p for p in sc2(.72, .76)][:6]; q += [_wr(*[(x, y, e * .55) for x, y in half], base=.3), _wr(*[(-x, y, e * .55) for x, y in half], base=.3)]
                for f in (.26, .50): q += [_wr(*[(s * x * w, c_ + (b - a) * y, e * k) for x, y, k in ((f * .55, -.30, .15), (f, -.08, .5), (f * .8, .14, .4), (f * .25, .32, .1))], base=.1) for s in (1, -1)]
            big = max(w, (b - a) / 2); K_['carve'](m, S, q, lift=k, step=max(1.2, big / 24), res=max(.5, big / 70), thick=.025, free=.4)
        at = _where(on, angle, zc); _place(m, name, mt, bone, at, mirror, .007, 'Accessories', sharp=32)
        if gem: q = M(); K_['CO'].update(gem=_col(gem), gemlit=np.minimum(_col(gem) * 1.4 + .25, 1)); g = min(spread * r * 100, (t0 - b0) * 50) * .2; K_['gem'](q, S0, (0, 0), g * .7, g * 1.5, lift=lift + .03, up=.05); _place(q, name + ' gem', 'gem', bone, at, mirror, .006, 'Accessories', sharp=30)
    finally: K_['CO'].clear(); K_['CO'].update(old)
def pouch(name, color, angle=70, height='hip', size=(.30, .30, .14), flap=None, metal='silver', on='Torso', mirror=False, mat='leather'):
    "A belt bag with a flap, stitching and a stud. size: (width, height, depth)."
    z = _h(height); W, H, B = (float(x) for x in size); p = spot(on, angle, z, .01, .8); g = spot(on, angle, z, .1, .8) - p; q = np.array((g[0], g[1], 0)); q /= np.linalg.norm(q); u = np.cross((0, 0, 1.), q); a = np.linspace(0, TAU, 48, endpoint=False); f = lambda v, e: np.sign(v) * np.abs(v) ** e; c = _col(color); fc = _col(flap) if flap else c * .8; at = p
    def block(rows, col, o): m = M(); m.grid([p + q * (B / 2 + o) + np.outer(f(np.cos(a), .45) * W / 2 * k, u) + np.outer(f(np.sin(a), .45) * B / 2 * d, q) + np.array((0, 0, h)) for h, k, d in rows], np.array([np.tile(col * s, (48, 1)) for s in np.linspace(1, .72, len(rows))])); return m
    _place(block([(H * .5, .82, .8), (H * .47, .95, .95), (H * .1, 1.02, 1.06), (-H * .3, 1.04, 1.12), (-H * .46, .97, 1.0), (-H * .5, .84, .8)], c, 0), name, mat, 'auto', at, mirror, .008); _place(block([(H * .54, .80, .84), (H * .52, 1.0, 1.06), (H * .2, 1.07, 1.18), (H * .0, 1.06, 1.22), (-H * .03, 1.02, 1.18)], fc, .004), name + ' flap', mat, 'auto', at, mirror, .008)
    m = M(); e = _col(_METAL[metal][1]); s = np.linspace(0, TAU, 16, endpoint=False); o = p + q * (B * 1.09 + .012) + np.array((0, 0, H * .06)); m.grid([o + np.outer(np.cos(s) * r, u) + np.outer(np.sin(s) * r, (0, 0, 1.)) + q * h for r, h in ((.032, 0), (.032, .012), (.022, .024), (.002, .028))], e); _place(m, name + ' stud', _METAL[metal][0], 'auto', at, mirror, .005)

# ---------- hair
HAIR = {}
_CC = np.array((0, .30, 1.95)); _hoff = lambda: np.array((0, -.17, FIG['chin']))
def _egg_r(d, vol): d = np.asarray(d, float); q = np.array((1.40, 1.42 if d[1] < 0 else 1.50, 1.46 if d[2] > 0 else 1.80)); q = q + (vol - 1) * np.array((.35, .35, .30)); return 1 / np.linalg.norm(d / q)
_TUCK = [.24]
def _hp(ang, z, vol=1., lift=0.):
    "A point of the hair's round form: angle and height (head units); below the ears it falls straight."
    a = math.radians(ang); dz = z - _CC[2]; rx = 1.40 + .35 * (vol - 1); ry = (1.42 if math.cos(a) > 0 else 1.50) + .35 * (vol - 1); top = 1.46 + .30 * (vol - 1); k = math.sqrt(max(0, 1 - min(1, dz / top) ** 2)) if dz > 0 else 1 - _TUCK[0] * sm((-dz - .25) / 1.75); r = k / math.hypot(math.sin(a) / rx, math.cos(a) / ry) + lift; return np.array((r * math.sin(a), _CC[1] - r * math.cos(a), z))
def _hu(z): return (_h(z) - FIG['chin']) / FIG['sc']
_FREE = {}
def _clear(p, gap=.05):
    "Keeps hair outside body and clothes (world units)."
    if _FREE.get('n') != _VER['n']: V = BODY['V'] + BODY['N'] * BODY['cover'][:, None]; _FREE.update(n=_VER['n'], t=BVHTree.FromPolygons([Vector(v) for v in V], BODY['F']))
    if p[2] > LAND['neck'] + .1:                                                      # outside the face
        if _FREE.get('h') is not OBJ['Head']['o']: q = OBJ['Head']['o'].data; _FREE.update(h=OBJ['Head']['o'], ht=BVHTree.FromPolygons([v.co.copy() for v in q.vertices], [tuple(f.vertices) for f in q.polygons]))
        c = Vector((0, float(p[1]) * .2, float(p[2]))); d = Vector(p) - c; l = d.length
        if l < 1e-6: return p
        d /= l; h = _FREE['ht'].ray_cast(c + d * 4, -d, 4); return np.array(c + d * (4 - h[3] + gap * .7)) if h[0] is not None and 4 - h[3] + gap * .7 > l else p
    g = sm((LAND['neck'] + .1 - p[2]) / .45); x, y, z = (float(v) for v in p); fr = y < .02; lim = .36 if fr else .46; x = math.copysign(abs(x) - max(0, abs(x) - lim) * g, x)      # in front of the arms or behind them, never round them
    h = _FREE['t'].ray_cast(Vector((x, -4 if fr else 4, z)), Vector((0, 1 if fr else -1, 0)), 8)
    if h[0] is not None: y = min(y, h[0].y - gap) if fr else max(y, h[0].y + gap)
    return np.array((x, y, z))
def _hex(c): return ''.join(f'{int(round(255 * float(np.clip(12.92 * v if v < .0031308 else 1.055 * v ** (1 / 2.4) - .055, 0, 1)))):02x}' for v in c)
def _hues(color, shine=None, tip=None): c = _col(color); g = c / max(c.max(), 1e-3); return dict(c=c, lt=_col(shine) if shine else np.minimum(c * 2.2 + .10 * g + .06, 1), dk=c * .45, ink=c * .22, tip=_col(tip) if tip else None)
def _hairmat(h):
    "Outline and shade in the hair's own hue."
    g = h['c'] / max(h['c'].max(), 1e-3); MATS['hair'] = toon('Hair ' + _hex(h['c']), _hex(.30 + .16 * g), flat('Line hair ' + _hex(h['c']), _hex(h['c'] * .16 + .002), True), lo=.20, hi=.28)
def _strandtone(h, j, a, z0, amt=.8, dark=.45, root=0., span=None):
    a1, a2, a3 = a; z0 = z0 + .03 * math.sin(a1 * 3); amt = amt * (.55 + .45 * abs(math.sin(a2 * 2)))
    def f(p, t, u):
        q = (p - _hoff()) / FIG['sc']; n = np.abs(np.sin(u * 6.3 + a1)) ** .7; hi = ss((q[2] - (z0 - .02 - .11 * n)) / .035) * ss((z0 + .045 * np.abs(np.sin(u * 5 + a2)) - q[2]) / .035) * (1 - ss((np.abs(u) - .70) / .2)) * (.15 + .85 * ss((np.sin(u * 8 + a1) + .15) / .5)) * amt; b = h['c'] * (1 + j); dk = h['dk']; lt = h['lt']
        if h['tip'] is not None: g = sm((t - .35) / .5); b = b * (1 - g) + h['tip'] * g; dk = dk * (1 - g) + h['tip'] * .45 * g
        c = np.tile(b, (len(u), 1)) * (1 - .14 * np.abs(u) ** 4 - .14 * ss((np.sin(u * 9 + a3) - .30) / .4) - .10 * ss((np.sin(u * 17 + a2) - .35) / .4))[:, None]; c = c + (lt - c) * hi[:, None]; return np.clip(c + (dk - c) * max(dark * sm((t - .55) / .45), root * sm((.16 - t) / .16)), 0, 1)
    return f
def _wisp(m, lines, P, w, thk, h, g, j=0, z0=2.40, nlines=2, amt=.8, dark=.45, root=0., nrm=None, n=60, k=26, ink=.35, center=None):
    "One lock with streaks, a jagged shine, dark tip and fine drawn lines. P in world units."
    P = crom(P, n); w = np.maximum(crom(w, n)[:, 0], .0015); c0 = _hoff() + _CC * FIG['sc'] if center is None else np.array(center); N = P - c0 if nrm is None else np.broadcast_to(np.asarray(nrm, float), P.shape).copy();
    if nrm is None: N[:, 2] *= np.clip(1 - (c0[2] - P[:, 2]) / 1.0, .05, 1) * np.where(P[:, 2] < c0[2], .3, 1)
    N /= np.linalg.norm(N, axis=1)[:, None]; lock(m, [tuple(p) for p in P], w, thk, None, tone=_strandtone(h, j, g.uniform(0, 6.28, 3), z0, amt, dark, root), nrm=N, n=n, k=k, ink=ink); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = N - T * (N * T).sum(1)[:, None]; N /= np.linalg.norm(N, axis=1)[:, None]; B = np.cross(T, N)
    for _ in range(nlines):
        f = g.uniform(-.7, .7); a = g.uniform(.05, .4); b = min(a + g.uniform(.3, .5), .92); ix = np.linspace(a * (n - 1), b * (n - 1), 14).astype(int); q = P[ix] + B[ix] * (f * w[ix])[:, None] + N[ix] * (w[ix] * thk * math.sqrt(1 - f * f) + .0025)[:, None]; W = g.uniform(.0016, .0032); lock(lines, [tuple(x) for x in q], [0, W, W, W * .8, 0], 1., h['ink'], nrm=N[ix[7]], n=24, k=5)
def hair_cap(color, part=0, volume=1.0, shine=None, front='hairline', side='eye', back='chin', name='Hair', locks_=26, up=False):
    "The hair on the skull, combed from the parting, with streaks, a band of shine and drawn strands. part: angle of the parting (0 middle, 25 her left). volume: 1 full, .7 flat, 1.3 thick. up=True: combed back to a tail or bun."
    _need('Head' in OBJ, 'figure() comes first'); h = _hues(color, shine); HAIR.update(h=h, vol=volume, part=part, name=name); _hairmat(h); g = _rg(name); s, o = FIG['sc'], _hoff(); F0, S0, B0 = _hu(front), _hu(side), _hu(back); n = 360; A = np.linspace(-180, 180, n, endpoint=False); lo = np.interp(np.abs(A), [0, 30, 44, 54, 64, 82, 105, 135, 180], [F0, F0 - .05, F0 - .10 if up else min(F0 - .3, 2.0), (F0 * .6 + S0 * .4) if up else 1.55, (F0 + S0) / 2 if up else 1.3, S0, S0 - .25, B0 + .1, B0]); ed = np.cumsum(g.uniform(.6, 1.4, locks_)); ed = np.r_[0, ed] / ed[-1]; cj = g.uniform(-.06, .05, locks_); ps = math.sin(math.radians(part)) * .75; pole = np.array((ps, -.55 if not up else -1.2, 0.)); G = []; K = []; H = 84
    def pt(f, t, k=1.):
        a = f * 360 - 180; z1 = float(np.interp(a, A, lo, period=360)); low_ = max(0., .5 - max(z1, 0.)) * float(sm((abs(a) - 105) / 30)); e = _hp(a, max(z1, .0) + low_, volume); d0 = np.array((pole[0], pole[1], 0)); top = 1.46 + .30 * (volume - 1); r0 = _CC + np.array((pole[0], pole[1] - .30, top * math.sqrt(max(.05, 1 - (pole[0] / 1.4) ** 2 - ((pole[1] - .3) / 1.42) ** 2)))); u = r0 - _CC; v = e - _CC; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u = u / lu; v = v / lv; w = math.acos(np.clip(u @ v, -1, 1)); d = (math.sin((1 - t) * w) * u + math.sin(t * w) * v) / max(math.sin(w), 1e-6); 
        if up: q_ = sm((abs(a) - 70) / 80); d = d * (1 - q_) + ((1 - t) ** 2 * u + 2 * t * (1 - t) * np.array((v[0] * .5, .45, 1.15)) * 1.3 + t * t * v) * q_       # over the crown to the nape
        d /= np.linalg.norm(d); z = 0; R = _egg_r(d, volume)
        p = _CC + d * R
        if p[2] < _CC[2]: q = _hp(a, p[2], volume); m_ = sm((_CC[2] - p[2]) / .5); p = p * (1 - m_) + q * m_ * 1.0
        if low_: q = _hp(a, p[2] - low_, volume) if p[2] < _CC[2] else p; p = p + (q - p) * sm((t - .6) / .4)                  # a low nape: over the crown first, then straight down
        return _CC + (p - _CC) * k * (1 - (0 if up else .055 * sm((2.75 - p[2]) / .9))) * (1 - .10 * sm((t - .80) / .20))
    for t in np.linspace(.0, 1, H) ** 1.0:
        row = []; kr = []
        for i in range(n):
            f = i / n; j = min(np.searchsorted(ed, f, 'right') - 1, locks_ - 1); v = 2 * (f - ed[j]) / (ed[j + 1] - ed[j]) - 1; p = pt(f, t, 1 - .024 * (1 - math.sqrt(max(0, 1 - v * v))) * sm(t * 6)); row.append(p); c = h['c'] * (1 + cj[j]) * (1 - .08 * abs(v) ** 3) * (1 - .10 * sm((math.sin(v * 9 + j) - .35) / .4)); c = c + (h['dk'] - c) * max(.55 * sm((t - .75) / .25), .30 * sm((.05 - t) / .05)); z0 = 2.55 + .09 * math.sin(j * 2.1); hi = float(ss((p[2] - (z0 - .03 - .12 * abs(math.sin(v * 7 + j)))) / .04) * ss((z0 + .05 * abs(math.sin(v * 5 + j)) - p[2]) / .04)) * float(ss((.92 - abs(v)) / .2)); kr.append(np.clip(c + (h['lt'] - c) * .5 * abs(math.sin(j * 1.7)) * hi, 0, 1))
        G.append(np.array(row) * s + o); K.append(kr)
    m = M(); m.grid(np.array(G), np.array(K), caps=False); _place(m, name, 'hair', 'head', None, False, .008, 'Hair'); L = M(); RINGS['Hair cap'] = np.array(G)
    def line(q, w): q = np.array(q) * s + o; lock(L, [tuple(x) for x in q], [0, w * s, w * s, w * s * .8, 0], 1., h['ink'], center=tuple(_CC * s + o), n=40, k=5)
    for e in ed[:-1]:
        a, b = g.uniform(.02, .10), g.uniform(.75, .95); line([pt(e, t, 1.003) for t in np.linspace(a, b, 9)], .008)
        for _ in range(3): f = (e + g.uniform(.006, .035)) % 1; a = g.uniform(.05, .55); line([pt(f, t, 1.002) for t in np.linspace(a, a + g.uniform(.2, .4), 7)], .005)
    if abs(part) < 170 and not up: line([_CC + (np.array((ps * 1.0, y, 0)) + (0, -.30, 0) - 0) * 1 + np.array((0, 0, (1.46 + .3 * (volume - 1)) * math.sqrt(max(.02, 1 - (ps / 1.4) ** 2 - ((y - .30) / 1.45) ** 2)) + .004)) for y in np.linspace(-.95, .75, 9)], .011)
    _place(L, name + ' lines', 'plain', 'head', None, False, 0, 'Hair')
def _pair(v, k, f=float): v = v if isinstance(v, (list, tuple)) else (v, v); _need(len(v) == 2, f'{k} is one value or two: first and last lock'); return f(v[0]), f(v[1])
def locks(name, count, start, end, tip, width=.17, sweep=0, curl=0, wave=0, lift=.03, vary=.10, root='part', ends='pointed', thick=.15, color=None, tip_color=None, shine=None, layers=1, under=True, loose=None, hook=None, free=True):
    "Locks of hair that fall from the parting over the head, in clumps of different length that taper and bend in at the tips. start, end: angles where they hang (0 front, 90 her left, -90 her right, 180 back). tip: height or landmark. tip, sweep, width may be two values, for the first and the last lock. curl: tips turn out (+) or in (-). wave: size of waves in long hair. ends: pointed, blunt (nearly one length) or wild."
    _need(HAIR, 'hair_cap() comes first'); _need(1 <= count <= 60, 'count is 1 to 60'); _need(ends in ('pointed', 'blunt', 'wild'), 'ends is pointed, blunt or wild'); h = _hues(color, shine, tip_color) if color else dict(HAIR['h'], tip=_col(tip_color) if tip_color else None); vol = HAIR['vol']; s, o = FIG['sc'], _hoff(); t0, t1 = _pair(tip, 'tip', _h); s0, s1 = _pair(sweep, 'sweep'); w0, w1 = _pair(width, 'width'); g = _rg(name); m = M(); L = M(); px = math.sin(math.radians(HAIR['part'])) * .75; top = 1.46 + .30 * (vol - 1); far = lambda a: abs((a + 180) % 360 - 180); vary = vary * dict(pointed=1, blunt=.55, wild=1.9)[ends]; back = far((start + end) / 2) > 100; hook = (9 if ends != 'blunt' else 4) if hook is None else hook; old = _TUCK[0]; _TUCK[0] = .24 if (min(t0, t1) - o[2]) / s > -1.0 else .10
    def path(an, sw, tz, li, wv=0, cu=0., hk=0., a0=0., wh=0.):
        zt_ = (tz - o[2]) / s; an0 = an - sw; y0 = -.42 + .30 * far(an0) / 90 if far(an0) < 120 else .1; r0 = np.array((px + .10 * math.sin(math.radians(an0)), y0, _CC[2] + top * math.sqrt(max(.05, 1 - (px / 1.4) ** 2 - ((y0 - .3) / 1.42) ** 2)))); zr = 1.95 if root == 'part' else _hu(root); zr = max(zr, zt_ + .25); P = []
        if root == 'part':
            e = _hp(eyefree(an0 + sw * .15, zr, zt_, wh), zr, vol, li); u = (r0 - _CC) / np.linalg.norm(r0 - _CC); v = (e - _CC) / np.linalg.norm(e - _CC); W = math.acos(np.clip(u @ v, -1, 1))
            for t in (0, .33, .68): d = (math.sin((1 - t) * W) * u + math.sin(t * W) * v) / max(math.sin(W), 1e-6); d /= np.linalg.norm(d); P.append(_CC + d * (_egg_r(d, vol) + li * min(1, t * 2)))
        N = max(6, int((zr - zt_) / .45))
        for t in np.linspace(0, 1, N):
            z = zr + (zt_ - zr) * t; a_ = an0 + sw * (.15 + .85 * t ** 1.3) + wv * 40 * math.sin(t * N * .9 + a0) * sm(t * 2) / max(1, N / 5) + hk * sm((t - .55) / .45) ** 1.6; a_ = eyefree(a_, z, zt_, wh); P.append(_hp(a_, z, vol, (li if root == 'part' else li * min(1, .2 + t * 3)) + (cu - .05) * sm((t - .55) / .45) ** 1.5 / s - (.10 if z < 1.6 and far(a_) < 60 and free else 0) * sm((1.9 - z) / .8)))
        Q = crom(np.array([_clear(p * s + o) for p in P]), 16 * len(P))                # one even sweep, without the corners between the pieces
        for _ in range(140 if not wv else 40): Q[1:-1] += .5 * ((Q[:-2] + Q[2:]) / 2 - Q[1:-1])
        P1 = np.array([_clear(q) for q in Q[8:]]) - Q[8:]
        for _ in range(60): P1[1:-1] += .5 * ((P1[:-2] + P1[2:]) / 2 - P1[1:-1]); P1[-1] = P1[-2]
        Q[8:] += P1
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; k = max(9, len(P), int(d[-1] / s / .42)); return np.stack([np.interp(np.linspace(0, d[-1], k), d, Q[:, i]) for i in range(3)], 1)
    def eyefree(a, z, zt_, wh):
        "Beside the face a lock passes outside the eye and may come in again below it."
        b = (a + 180) % 360 - 180
        if zt_ > 1.35 or abs(b) > 80 or not free: return a
        lim = math.degrees(math.asin(min(.98, (1.0 + wh) / (1.40 + .35 * (vol - 1))))) if wh < .37 else 80; g_ = sm((2.35 - z) / .5) * sm((z - .55) / .55); return a + math.copysign(max(0, lim - abs(b)) * g_, b)
    taper = dict(pointed=[.35, .75, 1., .96, .66, .28, .01], blunt=[.35, .75, 1., 1., .92, .55, .03], wild=[.35, .75, 1., .85, .5, .2, .01], long=[.30, .70, 1., .88, .56, .24, .01])[ends if thick > .125 else 'long']; prof = lambda n: np.interp(np.linspace(0, 1, n), [0, .10, .35, .62, .82, .94, 1], taper)
    span = lambda tz: abs(LAND['crown'] - tz)
    if under and count > 2:                                                      # a darker row underneath, so that gaps show hair and not skin
        hu = dict(h, c=h['c'] * .62, lt=h['c'] * .62, dk=h['c'] * .34)
        for i in range(count):
            q = min((i + .5) / count, 1); an = start + (end - start) * q; sw = s0 + (s1 - s0) * q; tz = t0 + (t1 - t0) * q; P = path(an, sw, tz + span(tz) * (.05 + vary * g.uniform(-.3, .5)), (lift - .045) / s, wave, min(curl, 0) - .03, wh=(w0 + (w1 - w0) * q) * .3 / s); _wisp(m, L, P, (w0 + (w1 - w0) * q) * .55 * prof(len(P)), .15, hu, g, 0, 2.45, 0, amt=0, n=44, k=14)
    pat = (.1, -.75, .55, -.25, .9, -.5, .3, -1.)
    for ly in range(layers):
        for i in range(count):
            q = .5 if count == 1 else min((i + (.5 * (ly % 2) if layers > 1 else 0)) / (count - 1), 1); an = start + (end - start) * q + g.uniform(-2.5, 2.5) * (count > 2); sw = s0 + (s1 - s0) * q; tz = t0 + (t1 - t0) * q; w = (w0 + (w1 - w0) * q) * g.uniform(.66, 1.32); up = ly * .16 * span(tz); tz = tz - vary * .8 * pat[(i * 3 + ly * 5) % 8] * span(tz) + up; li = (lift + .009 * (i % 3) + .016 * ly + (.022 if free and far(an) < 80 else 0)) / s; ph = g.uniform(0, 6.28); side = 1 if ((an + 180) % 360 - 180) > 0 else -1; hk = hook * g.uniform(.4, 1.3) * (-side * (1.9 if free and abs((an + 180) % 360 - 180) < 72 else 1) if not back else g.choice((-1, 1))); cu = curl + g.uniform(-.02, .02); P = path(an, sw, tz, li, wave, cu, hk, ph, w * .42 / s)
            _wisp(m, L, P, w / 2 * prof(len(P)), thick, h, g, g.uniform(-.06, .05), 2.42, 3 if w > .1 else 1, n=60 + 6 * max(0, len(P) - 9), k=26, root=0 if root == 'part' else .35, ink=.8)
            if w > .09 and count > 1:                                               # partners under it, which show beside its tip
                for b in range(2 if w > .16 else 1):
                    e = (-1, 1)[(i + b) % 2]; k_ = g.uniform(.03, .16) * (.4 if ends == 'blunt' else 1); d = e * math.degrees(w * .20 / (1.4 * s)); Q = path(an + d, sw, tz + k_ * span(tz) * .7, li - .008 / s, wave, cu + g.uniform(0, .02), hk + e * g.uniform(3, 8), ph, w * .3 / s); _wisp(m, L, Q, w * .30 * prof(len(Q)), thick, h, g, g.uniform(-.10, .02), 2.42, 0, amt=.3, n=54, k=16, ink=.8)
    for i in range(loose if loose is not None else (2 if count > 4 else 0)):         # single hairs that stand off a little
        q = g.uniform(.05, .95); an = start + (end - start) * q; tz = t0 + (t1 - t0) * q; P = path(an, s0 + (s1 - s0) * q, tz + g.uniform(-.02, .25) * span(tz), (lift + .016) / s, wave, curl + .035, g.uniform(-14, 14)); _wisp(m, L, P, .016 * prof(len(P)), .6, h, g, .05, 2.45, 0, amt=.2, n=50, k=8)
    _TUCK[0] = old; _place(m, name, 'hair', 'head', None, False, .0065, 'Hair'); _place(L, name + ' lines', 'plain', 'head', None, False, 0, 'Hair')
def fringe(name='Fringe', style='straight', length='brow', part=None, width=92, count=9, lock_width=.20, lift=.022, **old):
    "Hair over the forehead, fanned out from the parting of hair_cap. style: straight, swept_left, swept_right (towards that side of the picture's person), parted, side_long. length: height of the tips. width: degrees it spans in all."
    _need(style in ('straight', 'swept_left', 'swept_right', 'parted', 'side_long'), 'style is straight, swept_left, swept_right, parted or side_long'); z = _h(length); a = width / 2; f = dict(vary=.17, lift=lift, width=lock_width, thick=.12, loose=1, under=False, free=False); u = dict(f, lift=lift * .3, vary=.04, loose=0, width=lock_width * 1.3, hook=2); hp = float(HAIR.get('part', 0)) if part is None else part
    if globals().get('REAL', {}).get('anime'): count += 3; f.update(width=lock_width * .74, vary=.12, hook=3, curl=.035, thick=.13, loose=0); u.update(width=lock_width, hook=1, curl=.01)      # drawn hair: slim pointed locks that end free of the forehead
    def fan(n, k, a0, a1, z0, z1, pull, **q):
        "Locks from a0 to a1; each starts nearer to the parting than it ends."
        locks(n + ' under', max(3, k - 2), a0, a1, (z0 + .10, z1 + .10), sweep=((a0 - hp) * pull * .8, (a1 - hp) * pull * .8), **dict(u, **q)); locks(n, k, a0, a1, (z0, z1), sweep=((a0 - hp) * pull, (a1 - hp) * pull), **dict(f, **q))
    if style == 'straight': fan(name, count, -a, a, z - .06, z - .06, .30); fan(name + ' side left', 2, a * .86, a * 1.12, z - .12, z - .24, .35); fan(name + ' side right', 2, -a * .86, -a * 1.12, z - .12, z - .24, .35)
    elif style == 'parted': k = max(5, (count + 2) // 2); [fan(name + e, k, hp + s * 9, s * a, z + .20, z - .22, .45) for e, s in ((' left', 1), (' right', -1))]
    else:
        s = -1 if style == 'swept_right' else 1; p0 = hp if s * hp < 0 else -s * 8; n1 = max(3, round(count * (a - abs(p0)) / width)); d = .12 if style != 'side_long' else .40
        fan(name, count - n1 + 2, p0 - s * 10, s * a, z + .04, z - d, .50); fan(name + ' short', n1, p0 - s * 14, -s * a, z + .02, z - .16, .30); [fan(name + e, 2, q * a * .82, q * a * 1.14, z - .06, z - .24, .35) for e, q in ((' side left', 1), (' side right', -1))]
def tail(name, angle=180, height='hairline', length=3.0, width=.55, wave=.12, color=None, tip_color=None, tie='6f5143', out=.35, mirror=False, strands=14, spread=1.0):
    "A pony tail, or twin tails with mirror=True. angle, height: where it is tied; length in units; wave: how it swings; out: how far it arches away; spread: thickness at its fullest."
    _need(HAIR, 'hair_cap() comes first'); h = dict(HAIR['h'], tip=_col(tip_color) if tip_color else None) if not color else _hues(color, None, tip_color); s, o = FIG['sc'], _hoff(); q = _hp(angle, _hu(height), HAIR['vol'], .02); d = q - _CC; d[2] *= .6; d /= np.linalg.norm(d); T0 = q * s + o; g = _rg(name); C_ = []; n = 60; an_ = globals().get('REAL', {}).get('anime'); bow = lambda t: (.075 * length * math.sin(math.pi * min(1, t * 1.15)) + .06 * length * t ** 3 + wave * 1.0 * math.sin(t * 8.5 + .6) * float(sm(t * 2.5))) if an_ else 0; sd = np.cross(d, (0, 0, 1.)); sd /= np.linalg.norm(sd)
    for t in np.linspace(0, 1, n): r = out * (1 - math.exp(-t * 6)) + .10 * t + bow(t); C_.append(_clear(T0 + d * r * (1, 1, .35) + np.array((0, 0, .16 * math.sin(min(t * 9, math.pi)) - length * max(0, t - .05) ** 1.05)) + sd * wave * math.sin(t * 7.5 + .4) * sm(t * 3) + d * wave * .7 * math.sin(t * 6 + 1.8) * sm(t * 3), .22));
    C_ = np.array(C_); T = np.gradient(C_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; m = M(); L = M(); R = width / 2 * spread * np.interp(np.linspace(0, 1, n), [0, .05, .22, .6, .85, 1], [.30, .62, 1, .92, .6, .25]); U = np.cross(T, d); U /= np.linalg.norm(U, axis=1)[:, None]; V = np.cross(T, U)
    core = [C_[i] + np.outer(np.cos(a_ := np.linspace(0, TAU, 24, endpoint=False)) * R[i] * .72, U[i]) + np.outer(np.sin(a_) * R[i] * .62, V[i]) for i in range(int(n * .86))]; m.grid(core, h['c'] * .5)
    for i in range(strands):
        e = i * TAU / strands * 2 + .3 * math.sin(i * 2.1); a, b = (0, g.uniform(.80, 1.0)) if i < strands * .6 else (g.uniform(.1, .5), g.uniform(.75, 1.0)); ix = np.linspace(a * (n - 1), b * (n - 1), 12); tw = g.uniform(.3, .8) * (1 if i % 2 else -1); at = lambda A: np.stack([np.interp(ix, np.arange(n), A[:, k]) for k in range(3)], 1); r = np.interp(ix, np.arange(n), R); u = np.linspace(0, 1, 12); ph = e + tw * u * 1.6; dr = np.cos(ph)[:, None] * at(U) + np.sin(ph)[:, None] * at(V); loose = 1 + (.55 * np.sin(np.pi * u) ** 2 if i % 5 == 4 else 0) + .35 * ss((u - .75) / .25); P = at(C_) + dr * (r * .80 * loose)[:, None]
        w = width * (.30 if i < strands * .6 else .20) * np.interp(u, [0, .12, .4, .75, 1], [.45 if a == 0 else .05, .9, 1, .7, .02]) * (.45 if i % 5 == 4 else 1); _wisp(m, L, P, w, .28, h, g, g.uniform(-.06, .05), 2.3, 4, nrm=crom(dr, 90), n=90, k=20)
    tm = {}; _place(m, name, 'hair', 'head', None, mirror, .008, 'Hair'); _place(L, name + ' lines', 'plain', 'head', None, mirror, 0, 'Hair')
    if tie:
        r = R[2] * 1.12; k = M(); mt, col, _ = _trimkind(tie); a = np.linspace(0, TAU, 40, endpoint=False)
        for z in (-.03, .01, .05): p = C_[2] + T[2] * z + np.outer(np.cos(a) * r, U[2]) + np.outer(np.sin(a) * r, V[2]); nn = p - C_[2] - T[2] * z; _ridge(p, nn / np.linalg.norm(nn, axis=1)[:, None], .024, .024, col, k, True, 'cord')
        _place(k, name + ' tie', mt, 'head', None, mirror, .006)
def ears(kind='human', skin="f6d3b8", color=None, inner="d8a0a0", size=1.0):
    "human, elf (long, pointed) or cat / wolf ears on top (color: the fur)."
    s, o = FIG['sc'], _hoff(); m = M(); c = _col(skin)
    if kind in ('human', 'elf'):
        L = (.42 if kind == 'human' else 1.25) * size; b = np.array((.98, .28, 1.15)); a = np.linspace(0, 1, 26); d = np.array((.30, .22, .75) if kind == 'human' else (.62, .42, .52)); d /= np.linalg.norm(d); e = np.array((.15, .95, -.25)); e /= np.linalg.norm(e); nn = np.cross(d, e); G = []; K = []
        for t in a: w = (.30 * size) * (np.interp(t, [0, .15, .45, .8, 1], [.35, .75, 1, .8, .25]) if kind == 'human' else np.interp(t, [0, .12, .35, .7, 1], [.4, .85, 1, .5, .02])); p = b + d * (L * 1.35 * t - .28 * size) - e * .05 * t; q = np.linspace(0, TAU, 24, endpoint=False); G.append((p + np.outer(np.cos(q) * w, e) + np.outer(np.sin(q) * w * .22 - .10 * w * np.cos(q) ** 2, nn)) * s + o); K.append(np.where((np.sin(q) < -.2)[:, None] & (np.abs(np.cos(q)) < .62)[:, None], c * (.86, .66, .62), c))
        m.grid(np.array(G), np.array(K)); _place(m, 'Ears', 'skin', 'head', None, True, .007, 'Head'); return
    _need(kind in ('cat', 'wolf'), 'kind is human, elf, cat or wolf'); fc = _col(color) if color else HAIR['h']['c']; A, B, C2, T = (np.array(p, float) for p in ((.55, -.16, 3.10), (1.32, .30, 2.72), (.62, 1.05, 2.72), (1.32, -.10, 3.10 + (1.15 if kind == 'wolf' else .95) * size))); G = []; K = []
    for t in np.linspace(0, 1, 34):
        k = (1 - t) ** .92; sag = .10 * math.sin(math.pi * t); a, b, e = [p * k + T * (1 - k) + np.array(q) * sag for p, q in ((A, (-.05, 0, -.6)), (B, (.35, .1, 0)), (C2, (-.1, .9, .2)))]; u = np.linspace(0, 1, 22)[:, None]; P1 = (1 - u) ** 2 * a + 2 * u * (1 - u) * (e * 1.75 - (a + b) * .375) + u ** 2 * b; v = np.linspace(0, 1, 16)[1:-1, None]; mid = (a + b) / 2 * .62 + e * .38; P2 = (1 - v) ** 2 * b + 2 * v * (1 - v) * mid + v ** 2 * a; G.append(np.concatenate([P1, P2]) * s + o); K.append(np.concatenate([np.tile(fc * (.92 - .12 * math.sin(t * 9) ** 2), (22, 1)), np.tile(_col(inner) * (.6 + .4 * t), (14, 1))]))
    m.grid(np.array(G), np.array(K)); _place(m, 'Animal ears', 'hair', 'head', None, True, .008, 'Hair')

# ---------- after all parts: skin under clothes goes, shade where pieces touch, painted noise
def settle():
    if BODY and 'deep' in BODY and 'Body' in OBJ:
        me = OBJ['Body']['o'].data; d = BODY['deep']; co = BODY['V'] - BODY['N'] * (.035 * ss((d - .03) / .08))[:, None]; me.vertices.foreach_set('co', co.ravel()); me.update()
    near = [q['o'] for n, q in OBJ.items() if 'trim' in n or 'buckle' in n or 'stiff' in q or n.endswith(' tie')]; soft = [q['o'] for n, q in OBJ.items() if q.get('src') is not None or n.split('.')[0] in ('Belt', 'Glove')]
    if near and soft: K_['contact'](soft, near, .8, 5.0, .50)
    names = {MATS[k].name for k in _PAINTED}; K_['painted']([q['o'] for q in OBJ.values() if q['o'].data.materials and q['o'].data.materials[0].name in names])
    if 'Head' in OBJ and HAIR: pass
def wear(name, on, top, bottom, color, loose=.03, mat='cloth', mirror=None, trim=None, folds=0, **k): return band(name, on, top, bottom, color, loose=loose, mat=mat, mirror=mirror, trim=trim, folds=folds)
API.update(shirt=shirt, trousers=trousers, sleeves=sleeves, stockings=stockings, boots=boots, gloves=gloves, skirt=skirt, cape=cape, hood=hood, band=band, belt=belt, wear=wear, piping=piping, strap=strap, seam=seam, lacing=lacing, chain=chain, ornament=ornament, jewel=jewel, armor=armor, epaulettes=epaulettes, pouch=pouch, hair_cap=hair_cap, locks=locks, fringe=fringe, tail=tail, ears=ears, spot=lambda on, angle, height, off=0: tuple(float(v) for v in spot(on, angle, _h(height), off)))
API.pop('skeleton', None)
