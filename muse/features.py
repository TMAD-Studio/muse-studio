# What is not human: scales, fur and feathers over the skin, coat patterns, horns, animal tails, wings, claws, paws, hooves, spikes, muzzles, and tails in place of legs.
# Also chains of bones for anything that bends, own poses, and fingers that close. build.py runs this file after motion.py.
CH = {}                                               # chains of bones: name -> dict(parent, G joints, ...)
POSES = []
COVERS = {'Torso': False, 'Neck': False, 'Arm': True, 'Leg': True}
_dir = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-9)
def _pipe(m, pts, r, col, k=16, n=None, flat_=1.0, cap=True, wob=None):
    "A tube along points; col is one colour or one per ring."
    P = np.asarray(pts, float); n = n or max(12, len(P) * 6); p = crom(P, n); w = np.maximum(crom(np.broadcast_to(np.asarray(r, float), (len(P),)).astype(float), n)[:, 0], .002); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; a = np.linspace(0, TAU, k, endpoint=False); G = []; X = None
    for i in range(n):
        X = np.cross(T[i], (1, 0, 0) if abs(T[i][0]) < .9 else (0, 1, 0)) if X is None else X; X = _dir(X - T[i] * (X @ T[i])); B = np.cross(T[i], X); w_ = w[i] * (1 if wob is None else wob(i / (n - 1), a)); G.append(p[i] + np.outer(np.cos(a) * w_, B) + flat_ * np.outer(np.sin(a) * w_, X))
    if cap: G = [p[0] - T[0] * w[0] * .6 + (G[0] - p[0]) * .5] + G + [p[-1] + T[-1] * w[-1] * .6 + (G[-1] - p[-1]) * .5]
    C_ = np.asarray(col, float)
    if C_.ndim == 2: C_ = np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(C_)), C_[:, j]) for j in range(3)], 1); C_ = np.vstack([C_[:1], C_, C_[-1:]]) if cap else C_; C_ = np.repeat(C_, k, 0)
    m.grid(np.array(G), C_); return p, T

# ---------- bones for what bends
def bones(name, points, parent='hips', count=None, mirror=False, weight=.5, settle=.8):
    "A chain of bones through points, from where it is joined to its tip. Give any piece bone=name and it bends with it."
    P = _pts(points); _need(parent in JOINTS or parent + '.L' in JOINTS, f'parent is a bone: {", ".join(k for k in JOINTS if not k.endswith(".R"))}'); n = int(_num(count or min(8, max(2, len(P))), 1, 16, 'count')); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(crom(P, 80), axis=0), axis=1))]; G = np.stack([np.interp(np.linspace(0, d[-1], n + 1), d, crom(P, 80)[:, j]) for j in range(3)], 1)
    for L, s in ((('.L', 1), ('.R', -1)) if mirror else (('', 1),)):
        k = name + L; _need(k not in CH and k not in JOINTS and k not in OBJ, f'the name {k!r} is already used'); pa = parent + L if parent + '.L' in JOINTS else parent; _need(pa in JOINTS, f'{parent} has two sides: mirror=True, or parent="{parent}.L"')
        CH[k] = dict(parent=pa, G=G * (s, 1, 1), side=s, weight=_num(weight, 0, 1, 'weight'), settle=_num(settle, .1, 4, 'settle'), base=name, b=[f'{k}.{i + 1}' for i in range(n)])
def chain_bones(ad):
    for c in CH.values():
        for i, b in enumerate(c['b']): e = ad.edit_bones.new(b); e.head, e.tail = c['G'][i], c['G'][i + 1]; e.parent = ad.edit_bones[c['parent'] if i == 0 else c['b'][i - 1]]
    for k, (p, par, _) in fingers().items():
        for i in range(len(p)-1): e = ad.edit_bones.new(f'{k}{i + 1}{par[-2:]}'); e.head, e.tail = p[i], p[i + 1]; e.parent = ad.edit_bones[par if i == 0 else f'{k}{i}{par[-2:]}']
def fingers():
    out = {}
    for f, q in FIG.get('fingers', {}).items():
        for L, s in (('.L', 1), ('.R', -1)): q_ = np.array(q) * (s, 1, 1); ax = _dir(np.cross(q_[1] - q_[0], q_[3] - q_[1])); out[f'{f}{L}.'] = (q_ if QUALITY['pro'] else np.array([q_[0], q_[1], q_[3]]), 'hand' + L, ax)
    return out
def chain_weights(k, V):
    c = CH[k]; G = c['G']; n = len(G) - 1
    if 'wing' in c:                                                                       # a wing bends along lines across it, and never pulls at the back
        x = (G - G[0]) @ c['wing'][0]; u = np.clip(np.interp((V - G[0]) @ c['wing'][0], x, np.arange(n + 1.)) - .5, 0, n - 1); j = np.minimum(u.astype(int), n - 2); f = u - j; f = f * f * (3 - 2 * f); return {c['b'][i]: np.where(j == i, 1 - f, 0) + np.where(j + 1 == i, f, 0) for i in range(n)}
    best = np.full(len(V), 9e9); u = np.zeros(len(V))
    for i in range(n): d = G[i + 1] - G[i]; t = (V - G[i]) @ d / (d @ d + 1e-9); t = np.clip(t, -.5 if i == 0 else 0, 1); q = np.linalg.norm(V - G[i] - np.clip(t, 0, 1)[:, None] * d, axis=1); s = q < best; best[s] = q[s]; u[s] = i + t[s]
    u = np.clip(u + .5, 0, n); j = np.minimum(u.astype(int), n - 1); f = u - j; f = f * f * (3 - 2 * f); W = {}
    for b, w in ((j, 1 - f), (j + 1, f)):
        for i in np.unique(b): nm = c['parent'] if i == 0 else c['b'][i - 1]; W[nm] = W.get(nm, 0) + np.where(b == i, w, 0)
    return W
def finger_weights(V, bone):
    L = bone[-2:]; F_ = {k: v for k, v in fingers().items() if v[1] == bone}; a, b, _ = JOINTS[bone]
    if not F_: return {bone: np.ones(len(V))}
    seg = lambda p, q: np.linalg.norm(V - p - np.clip((V - p) @ (q - p) / ((q - p) @ (q - p)), 0, 1)[:, None] * (q - p), axis=1) + .004
    N_ = [bone]; kn = np.mean([v[0][0] for k, v in F_.items() if not k.startswith('thumb')], 0); D = [seg(a, a + (kn - a) * .85) * .55]
    for k, (p, _, _) in F_.items(): N_ += [f'{k}1{L}', f'{k}2{L}']; D += [seg(p[0] + (p[1] - p[0]) * .2, p[1]), seg(p[1], p[2])]
    for k,(p,_,_) in F_.items():
        if len(p)>3:
            N_.append(f'{k}3{L}')
            D.append(seg(p[2],p[3]))
    D = np.array(D).T; w = (D.min(1)[:, None] / D) ** 7; w[w < .05] = 0; w /= w.sum(1)[:, None]; return {n: w[:, i] for i, n in enumerate(N_)}
def chain_motion(Q, P, R0, T, still=False):
    "Moves of the chains, with a soft lag that grows towards the tip."
    C = {}
    for ch, K in MO['add']:
        if ch.partition('.')[0] in {c['base'] for c in CH.values()}: C[ch] = C.get(ch, 0) + _curve(T, K)
    N = len(T); dt = 1 / (FPS * SUB); R = {}; WI = wind_at(T)
    for nm, c in CH.items():
        G = c['G']; n = len(G) - 1; pa = c['parent']; Qp, Pp = Q[pa], P[pa]; g = lambda k: C.get(f'{c["base"]}.{k}', np.zeros(N)); d0 = np.diff(G, axis=0); ln = np.linalg.norm(d0, axis=1); h = _dir((G[-1] - G[0]) * (1, 1, 0) + (0, 1e-4, 0)); up_ax = np.cross(h, (0, 0, 1.)); acc = np.tile(np.eye(3), (N, 1, 1)); X = [np.tile(G[0], (N, 1))]; wg = c.get('wing'); AC = []; beat = lambda ph: sum(w[2] * ss((T - w[0]) / .3) * ss((w[1] - T) / .3) * np.sin(TAU * w[3] * (T - w[0]) - ph) for w in MO.get('wags', []) if w[4] == c['base'] and w[5] == 'up'); on = sum(w[2] * ss((T - w[0]) / .3) * ss((w[1] - T) / .3) for w in MO.get('wags', []) if w[4] == c['base'] and w[5] == 'up')
        for i in range(n if wg else 0):                                                   # a wing beats as one piece from the shoulder, up and down with a sweep to the front; the tip follows late
            if i == 0: acc = acc @ _axis_turn(-np.cross(wg[0], wg[1]), g('up') + .22 * on + .32 * beat(0)) @ _axis_turn(-np.cross(wg[0], wg[2]), g('side') + .14 * on - .28 * beat(.9))
            else: acc = acc @ _axis_turn(-np.cross(wg[0], wg[2]), (g('curl') - .62 * beat(.9 + .5 * i)) / (n - 1))
            AC.append(acc); X.append(X[-1] + _ap(acc, d0[i]))
        for i in range(0 if wg else n):
            lag = i * .55; sh = 1 / n; si = g('side') * sh + sum(w[2] * 2 * (i + 1) / (n * (n + 1)) * ss((T - w[0]) / .4) * ss((w[1] - T) / .4) * np.sin(TAU * w[3] * (T - w[0]) - lag) for w in MO.get('wags', []) if w[4] == c['base'] and w[5] == 'side'); up = g('up') * sh + g('curl') * 2 * (i + 1) / (n * (n + 1)) + sum(w[2] * 2 * (n - i) / (n * (n + 1)) * ss((T - w[0]) / .3) * ss((w[1] - T) / .3) * np.sin(TAU * w[3] * (T - w[0]) - lag * .9) for w in MO.get('wags', []) if w[4] == c['base'] and w[5] == 'up')
            acc = acc @ _R('Z', si * (1 if c['side'] > 0 else -1)) @ _axis_turn(up_ax, up); X.append(X[-1] + _ap(acc, d0[i]))
        X = np.stack(X, 1); D = Pp[:, None] + np.einsum('Nij,Ncj->Nci', Qp, X - R0[pa]); O = D
        if not still:
            O = np.zeros_like(D); x = D[0].copy(); v = np.zeros_like(x); hz = np.linspace(7, 2.6 - 1.2 * c['weight'], n + 1)[:, None]; w = TAU * hz; z = np.clip(3 / c['settle'] / w, .12, .9); vd = np.gradient(D, dt, axis=0)
            legs = [(P['thigh' + s], P['shin' + s], .40) for s in ('.L', '.R')] + [(P['shin' + s], P['foot' + s], .32) for s in ('.L', '.R')] if pa == 'hips' and not FIG.get('nolegs') else []; keep = [np.minimum(r_, .95 * np.linalg.norm(D[0] - _near(D[0], a[0], b[0]), axis=-1)) for a, b, r_ in legs]
            soft_ = np.linspace(0, .55, n + 1)[:, None] ** 1.2 * (.4 + c['weight']); drag_ = np.linspace(0, 1, n + 1)[:, None] * (1.5 - c['weight']); i_c = len(nm)
            for i in range(N):
                a = -w * w * (x - D[i]) - 2 * z * w * (v - vd[i]) + soft_ * (np.array((0, 0, -GRAV)) + Qp[i] @ np.array((0, 0, G0))) + (WI[i] - v * 0) * drag_ * (1 + .3 * math.sin(T[i] * 5.3 + i_c)); v = v + a * dt; q = x + v * dt; q[0] = D[i, 0]
                for (la, lb, r_), kp in zip(legs, keep): e = q - _near(q, la[i], lb[i]); l_ = np.linalg.norm(e, axis=-1, keepdims=True); q += e / np.maximum(l_, 1e-6) * np.clip(kp[:, None] - l_, 0, None) * .3
                for r in range(n): q[r + 1] = q[r] + _dir(q[r + 1] - q[r]) * ln[r]
                q[:, 2] = np.maximum(q[:, 2], np.minimum(.12, G[:, 2])); v = (q - x) / dt; x = q; O[i] = x
            O = _soft(O.reshape(N, -1), .02).reshape(O.shape); O[:, 0] = D[:, 0]
            for r in range(n): O[:, r + 1] = O[:, r] + _un(O[:, r + 1] - O[:, r]) * ln[r]
            if wg:                                                                        # give and wind: sideways in the plane only as a whole, so the skin never creases
                u_ = np.stack([_un(D[:, r + 1] - D[:, r]) for r in range(n)], 1); e = np.stack([_un(O[:, r + 1] - O[:, r]) for r in range(n)], 1) - u_; dw = np.einsum('Nij,Njk,k->Ni', Qp, AC[0], wg[1]); nw = np.einsum('Nij,Njk,k->Ni', Qp, AC[0], -np.cross(wg[0], wg[1])); s_ = np.einsum('Nri,Ni->Nr', e, dw); a_ = np.clip(-s_.mean(1), -.5, .5) * .7; e -= s_[..., None] * dw[:, None]
                for r in range(n): q = _un(u_[:, r] + e[:, r]); q = q * np.cos(a_)[:, None] + np.cross(nw, q) * np.sin(a_)[:, None] + nw * (np.einsum('Ni,Ni->N', nw, q) * (1 - np.cos(a_)))[:, None]; O[:, r + 1] = O[:, r] + q * ln[r]
            loc = np.einsum('Nji,Ncj->Nci', Qp, O - Pp[:, None]); c['swing'] = np.linalg.norm(loc[:, -1] - loc[0, -1], axis=1)
        for i, b in enumerate(c['b']): qa = Qp @ AC[i] if wg else Qp; R[b] = (_between(_ap(qa, d0[i]), O[:, i + 1] - O[:, i]) @ qa, O[:, i], G[i])
    return R
def _axis_turn(ax, deg):
    t = np.radians(np.asarray(deg, float)); K = np.array(((0, -ax[2], ax[1]), (ax[2], 0, -ax[0]), (-ax[1], ax[0], 0))); return np.eye(3) + np.sin(t)[:, None, None] * K + (1 - np.cos(t))[:, None, None] * (K @ K)
def finger_motion(C, Q, P, R0):
    for k, (p, par, ax) in fingers().items():
        L = par[-2:]; f = k.partition('.')[0]; g = C.get('grip' + L, 0) if f != 'thumb' else C.get('grip' + L, 0) * .55 + C.get('thumb' + L, 0); g = g + C.get(f + L, 0) if f in ('index', 'middle', 'ring', 'little') else g; g = np.broadcast_to(np.asarray(g, float), (len(Q[par]),)); q1 = Q[par] @ _axis_turn(ax, g * .85); a, b = f'{k}1{L}', f'{k}2{L}'; Q[a], P[a], R0[a] = q1, P[par] + _ap(Q[par], p[0] - R0[par]), p[0]; Q[b], P[b], R0[b] = q1 @ _axis_turn(ax, g), P[a] + _ap(q1, p[1] - p[0]), p[1]
        if len(p)>3:
            c=f'{k}3{L}'
            Q[c],P[c],R0[c]=Q[b] @ _axis_turn(ax,g*.55),P[b]+_ap(Q[b],p[2]-p[1]),p[2]
RANGE.update({'grip': (-15, 95), 'index': (-95, 95), 'middle': (-95, 95), 'ring': (-95, 95), 'little': (-95, 95), 'thumb': (-40, 70), 'foot_forward': (-3.5, 3.5), 'foot_out': (-1, 3), 'foot_up': (0, 5), 'foot_pitch': (-60, 90), 'foot_turn': (-60, 60)})
_two = _two + ('grip', 'index', 'middle', 'ring', 'little', 'thumb', 'foot_forward', 'foot_out', 'foot_up', 'foot_pitch', 'foot_turn'); HAND_ = ('grip', 'index', 'middle', 'ring', 'little', 'thumb')
def _keys2(channel, points, at=0, _f=keys):
    b, _, k = str(channel).partition('.')
    if b not in {c['base'] for c in CH.values()}: return _f(channel, points, at)
    _need(k in ('side', 'up', 'curl'), f'{b} moves with "{b}.side", "{b}.up" or "{b}.curl" (degrees from root to tip)'); P = [tuple(p) for p in _pts(points, 2, 1, 'points')]; _need(all(abs(p[1]) <= 220 for p in P), 'degrees are -220 to 220'); P = ([(0, 0)] if P[0][0] > 0 else []) + P
    if not MO['on']: _begin('keys'); _stay()
    if P[0][1]: P = [(0, 0)] + [(t + .4, v) for t, v in P]
    if P[-1][1]: P.append((P[-1][0] + .5, 0))
    t0 = MO['last'] + _num(at, 0, 60, 'at'); _add(channel, P, t0); MO['t'] = max(MO['t'], t0 + P[-1][0]); _stay()
def _wag(name, deg, times, pace, ax, at):
    _need(name in {c['base'] for c in CH.values()}, f'there is no {name!r} that bends; there are: {", ".join(sorted({c["base"] for c in CH.values()})) or "none"}'); _need(MO['on'], 'write a move such as idle(3) first: this plays during it'); d = _num(deg, 0, 160, 'degrees'); z = _num(pace, .1, 5, 'pace'); t = MO['last'] + _num(at, 0, 60, 'at'); e = t + _num(times, .5, 100, 'times') / z; MO.setdefault('wags', []).append((t, e, d, z, name, ax)); MO['t'] = max(MO['t'], e); _stay()
def wag(name='Tail', degrees=60, times=4, pace=1.0, at=0): "Swings a tail from side to side during the move written before it."; _wag(name, degrees, times, pace, 'side', at)
def flap(name='Wings', degrees=70, times=5, pace=1.6, at=0): "Beats the wings during the move written before it."; _wag(name, degrees, times, pace, 'up', at)
def own_pose(name, angle=-25, **ch):
    "A pose of your own: channels as in keys(), written with _L and _R: own_pose('Archer', arm_out_L=80, elbow_R=110). angle: from where the picture is taken."
    _need(len(POSES) < 6, 'at most 6 poses'); C = {}
    for k, v in ch.items():
        k = re.sub(r'_(L|R|side|up|curl)$', r'.\1', k) if k not in RANGE else k; b, _, L = k.partition('.')
        if b in {c['base'] for c in CH.values()}: C[k] = _num(v, -220, 220, k); continue
        _need(b in RANGE, f'{k!r} is no channel; there are {", ".join(RANGE)}, and for a chain NAME_side, NAME_up, NAME_curl'); _need(L in ('L', 'R') if b in _two else not L, f'{b} needs _L or _R' if b in _two else f'{b} has no side'); r = RANGE[b]; lo, hi = r if isinstance(r, tuple) else (-r, r); C[k] = _num(v, lo, hi, k)
    POSES.append((str(name), float(angle), C))
def set_own_pose(name):
    C = next(c for n, _, c in POSES if n == name); old = dict(MO); MO.update(on=True, t=1., x=0., y=0., yaw=0., add=[(k, [(0., v), (2., v)]) for k, v in C.items()], body=[(0., 0., 0., 0.), (2., 0., 0., 0.)], steps=[], air=[], wags=[])
    try: Q, P, R0 = body_motion(); T = MO['T']; i = [len(T) - 1]; Q, P = {k: v[i] for k, v in Q.items()}, {k: v[i] for k, v in P.items()}; R = {k: (Q[k], P[k], R0[k]) for k in Q}; R.update(chain_motion(Q, P, R0, T[i], True))
    finally: MO.clear(); MO.update(old)
    for k, m in _basis(R).items(): rig.pose.bones[k].matrix_basis = Matrix(m[0].tolist())
    bpy.context.view_layer.update()

# ---------- scales, fur, feathers
def _cover(kind, name, on, color, top, bottom, angle, spread, size, length, lift, tip, vary, rows=None):
    _need(on in COVERS, 'on is Torso, Neck, Arm or Leg'); zt_, zb_ = _h(top), _h(bottom); _need(zt_ > zb_ + .05, 'top must be higher than bottom'); lo, hi = _span(on); zt_, zb_ = min(zt_, hi - .02), max(zb_, lo + .02); s = _num(size, .04, .6, 'size'); sp = _num(spread, 5, 180, 'spread'); c = _col(color); tc = _col(tip) if tip else c * (.72 if kind == 'scales' else .86); g = _rg(name); m = M(); step = s * dict(scales=.55, fur=.62, feathers=.50)[kind]; Z = np.arange(zb_, zt_, step); Ln = length or s * dict(scales=1.15, fur=2.3, feathers=2.0)[kind]
    nu, nv = (5, 6) if kind != 'fur' else (3, 6); u = np.linspace(-1, 1, nu); v = np.linspace(0, 1, nv); wd = dict(scales=np.interp(v, [0, .3, .6, .82, .94, 1], [.55, .95, 1, .72, .38, .06]), fur=np.interp(v, [0, .3, .7, 1], [.7, 1, .6, .03]), feathers=np.interp(v, [0, .25, .7, .92, 1], [.35, .9, 1, .62, .12]))[kind]
    total = 0
    for i, z in enumerate(Z):                                                             # from the lowest row up: each row lies over the one below
        r = np.linalg.norm(spot(on, angle + 4, z) - spot(on, angle - 4, z)) / math.radians(8); r = max(r, np.linalg.norm(spot(on, angle + 94, z) - spot(on, angle + 86, z)) / math.radians(8)) if sp > 60 else r; da = math.degrees(s * .92 / max(r, .05)); n = max(1, int(2 * sp / da)); A = angle + (np.arange(n) - (n - 1) / 2 + (.5 if i % 2 else 0) * (1 if sp < 178 else 1)) * (2 * sp / n); A = A[np.abs(A - angle) <= sp + (.5 * da if sp >= 178 else 0)]
        edge = np.clip(np.minimum(z - zb_, zt_ - z) / (3 * s) + .55, .55, 1)
        for a in A:
            k = edge * np.clip((sp - abs(a - angle)) / da * .25 + .6, .6, 1) if sp < 178 else edge; k *= 1 + vary * g.uniform(-1, 1); l_ = Ln * k; p = spot(on, a, z); n_ = _dir(spot(on, a, z, .1) - p); dn = spot(on, a, max(z - .08, lo)) - p; dn = _dir(dn - n_ * (dn @ n_)); sd = np.cross(dn, n_); dn = _dir(dn + sd * g.uniform(-1, 1) * (.05 if kind == 'scales' else .22)); sd = np.cross(dn, n_); w_ = s * .56 * k
            U, V_ = np.meshgrid(u, v); W_ = wd[:, None]; out_ = lift + dict(scales=.10, fur=.34, feathers=.16)[kind] * l_ * V_ ** (1.3 if kind != 'fur' else .9) + (1 - U ** 2) * w_ * dict(scales=.30, fur=.45, feathers=.22)[kind] * W_ - .02 * (V_ < .05); pt = p + (U * W_ * w_)[..., None] * sd + (V_ * l_)[..., None] * dn + out_[..., None] * n_
            cc = c * (1 + .10 * g.uniform(-1, 1)); col = cc + (tc - cc) * (ss((V_ - .45) / .55) * .9)[..., None]; col = col * (1 - .28 * (np.abs(U) < .15) * (kind == 'feathers') * 1.)[..., None] * (.80 + .20 * ss(V_ / .3))[..., None]; m.grid(pt, np.clip(col, 0, 1), closed=False, caps=False); total += 1
    _need(total, 'nothing fits there: larger region or smaller size'); _need(total < 9000, f'{total} pieces are too many: larger size or a smaller region')
    made = _finish(m, name, dict(scales='leather', fur='fur', feathers='cloth')[kind], 'Accessories', 'auto', .0045, COVERS[on], fix=False)
    for o in made: OBJ[o.name]['tag'] = on; OBJ[o.name]['skin_piece'] = 1
    a_, z_ = np.degrees(np.arctan2(BODY['V'][:, 0], -BODY['V'][:, 1])), BODY['V'][:, 2]; ok = np.isin(BODY['tag'], _TAGS[on]) & (z_ < zt_) & (z_ > zb_ - Ln * .6)
    if sp < 178 and on in ('Torso', 'Neck'): ok &= np.abs((a_ - angle + 180) % 360 - 180) < sp
    BODY['cover'][ok] = np.maximum(BODY['cover'][ok], lift + Ln * .10 + s * .1); _VER['n'] += 1
def scales(name, on, color, top, bottom, angle=0, spread=180, size=.14, tip=None, vary=.10): "Overlapping scales on Torso, Neck, Arm or Leg."; _cover('scales', name, on, color, top, bottom, angle, spread, size, None, .006, tip, vary)
def fur(name, on, color, top, bottom, angle=0, spread=180, size=.12, length=None, tip=None, vary=.25): "Tufts of fur, lying downwards."; _cover('fur', name, on, color, top, bottom, angle, spread, size, length, .004, tip, vary)
def feathers(name, on, color, top, bottom, angle=0, spread=180, size=.18, length=None, tip=None, vary=.12): "Overlapping feathers."; _cover('feathers', name, on, color, top, bottom, angle, spread, size, length, .006, tip, vary)
def pattern(kind, color, on='Body', top='crown', bottom='floor', angle=0, spread=180, size=.25, strength=1.0):
    "Colour in the skin itself: spots, stripes, belly (a lighter front), fade (stronger towards the bottom), fill."
    _need(kind in ('spots', 'stripes', 'belly', 'fade', 'fill'), 'kind is spots, stripes, belly, fade or fill'); _need(BODY, 'figure() comes first'); T_ = dict(Body=('Body', None), Torso=('Body', ('Torso', 'Neck')), Arm=('Body', ('Arm',)), Leg=('Body', ('Leg', 'Foot')), Neck=('Body', ('Neck',)), Head=('Head', None), Hand=('Hand', None)); _need(on in T_, f'on is one of {", ".join(T_)}'); nm, tg = T_[on]; c = _col(color); a0, a1 = _h(bottom), _h(top); st = _num(strength, 0, 1, 'strength'); s = _num(size, .04, 2, 'size'); g = _rg(kind + color)
    for n in [k for k in OBJ if k == nm or k.startswith(nm + '.')]:
        me = OBJ[n]['o'].data; N = len(me.vertices); V = np.empty(N * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); at = me.color_attributes['Col']; C_ = np.empty(N * 4); at.data.foreach_get('color', C_); C_ = C_.reshape(-1, 4); a = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - (.1 if on != 'Head' else 0)))); w = ss((V[:, 2] - a0 + .05) / .1) * ss((a1 - V[:, 2] + .05) / .1) * (ss((spread - np.abs((a - angle + 180) % 360 - 180)) / 14 + .5) if spread < 180 else 1)
        if tg: w = w * np.isin(BODY['tag'], tg)
        if kind == 'spots':
            A_ = V[g.permutation(N)][:4000]; keep = []
            for p in A_:
                if all(np.sum((p - q) ** 2) > (1.35 * s) ** 2 for q in keep): keep.append(p)
                if len(keep) > 420: break
            from mathutils.kdtree import KDTree
            kd = KDTree(len(keep)); [kd.insert(p, i) for i, p in enumerate(keep)]; kd.balance(); r_ = g.uniform(.24, .46, len(keep)) * s; e = np.array([(lambda q: q[2] - r_[q[1]])(kd.find(Vector(p))) for p in V]); e += .03 * s * np.sin(V @ (31., 17., 23.) / max(s * 4, .3)); w = w * ss(.5 - e / .03)
        elif kind == 'stripes': f = V[:, 2] / s + .55 * np.sin(np.abs(V[:, 0]) * 3.1 / max(s * 3, .4) + V[:, 1] * 2.3) + .25 * np.sin(V[:, 2] * 1.7 / s); w = w * ss((np.sin(f * TAU) - .15) / .35) * ss((np.abs(np.degrees(np.arctan2(V[:, 0], -V[:, 1]))) - 12) / 30)
        elif kind == 'belly': w = w * ss((62 - np.abs(a)) / 26) * (np.isin(BODY['tag'], ('Torso', 'Neck', 'Leg')) if nm == 'Body' else 1)
        elif kind == 'fade': w = w * ss((a1 - V[:, 2]) / max(a1 - a0, .1) * 1.1)
        C_[:, :3] += (c - C_[:, :3]) * (w * st)[:, None]; at.data.foreach_set('color', C_.ravel())

# ---------- horns, spikes, claws
def _skull_at(angle, height, off=0.):
    "A point on the head (over the hair, if there is some) and the way out of it."
    _need('Head' in OBJ, 'figure() comes first'); s, o = FIG['sc'], _hoff(); q = _hp(angle, _hu(height), HAIR.get('vol', 1.) if HAIR else .93, off); d = _dir(q - _CC); return q * s + o, d
def horns(style='curved', color="3a3238", length=1.2, width=.17, angle=38, height='hairline+.1', tip=None, rings=8, name='Horns'):
    "ram, curved, straight, dragon (sweeps back), antlers, stubs, unicorn. angle and height: where they grow."
    ST = ('ram', 'curved', 'straight', 'dragon', 'antlers', 'stubs', 'unicorn'); _need(style in ST, f'style is one of {", ".join(ST)}'); one = style == 'unicorn'; angle = 0 if one else angle; L = _num(length, .1, 4, 'length') * (.35 if style == 'stubs' else 1); w = _num(width, .03, .5, 'width'); p, d = _skull_at(angle, height, -.12); c = _col(color); tc = _col(tip) if tip else np.minimum(c * 1.9 + .05, 1); m = M(); up = np.array((0, 0, 1.)); bk = np.array((0, 1., 0)); ot = np.array((1., 0, 0))
    if style == 'ram': r = L * .30; ax = np.linspace(0, 1, 9); pts = [p + ot * (.16 + .62 * t) * L * .6 + (bk * math.sin(t * 5.4) * r + up * (math.cos(t * 5.4) - 1) * r * 1.0) * (1 - .35 * t) + up * .12 * math.sin(math.pi * min(1, t * 3)) for t in ax]
    elif style == 'curved': pts = [p + L * (d * .18 * t + ot * .55 * math.sin(t * 2.0) * .7 + up * (t * .92) - bk * .18 * t * t) for t in np.linspace(0, 1, 7)]
    elif style == 'dragon': pts = [p + L * (d * .15 * t + bk * .85 * t + up * (.62 * t - .30 * t * t + .22 * t ** 3) + ot * .16 * t) for t in np.linspace(0, 1, 7)]
    elif one: pts = [p + L * t * _dir((0, -.62, .78)) for t in np.linspace(0, 1, 4)]
    elif style == 'antlers': pts = [p + L * (ot * .55 * math.sin(t * 1.9) + up * t * .95 + bk * (.25 * math.sin(t * 3) - .1 * t)) for t in np.linspace(0, 1, 7)]
    else: pts = [p + L * t * _dir(d * .7 + up * .8) for t in np.linspace(0, 1, 4)]
    k = len(pts); T_ = np.linspace(0, 1, k); rad = w * (1 - T_ ** 1.5 * .96) if style != 'antlers' else w * .55 * (1 - .75 * T_); wob = (lambda t, a: 1 + .055 * abs(math.sin(t * rings * math.pi)) - .03) if rings and style not in ('antlers', 'unicorn') else (lambda t, a: 1 + .07 * np.sin(2 * a - t * 26)) if one else None
    P_, _ = _pipe(m, pts, rad, np.stack([c + (tc - c) * t ** 1.6 for t in T_]), 20, 70, wob=wob)
    if style == 'antlers':
        for t, a_, l_ in ((.22, -.9, .38), (.45, -.6, .42), (.62, .5, .34), (.80, -.4, .26)): q = P_[int(t * 69)]; e = _dir(P_[min(69, int(t * 69) + 3)] - q); f = _dir(e + _dir(np.cross(e, ot)) * a_ - bk * .5 + up * .3); _pipe(m, [q, q + f * L * l_ * .5, q + f * L * l_ * .95 + up * L * l_ * .25], [w * .34, w * .24, .012], np.stack([c, c, tc]), 12, 16)
    _place(m, name, 'leather', 'head', None, not one, .008, 'Accessories')
def spikes(name, color, points=None, count=9, size=.28, on='back', tip=None, bone='auto'):
    "A row of spikes: down the back, along a chain (on='Tail'), or through your own points."
    n = int(_num(count, 1, 40, 'count')); sz = _num(size, .04, 1.5, 'size'); c = _col(color); tc = _col(tip) if tip else np.minimum(c * 1.6 + .04, 1); m = M()
    if on in CH: G = crom(CH[on]['G'], n + 2)[1:-1]; F_ = np.gradient(crom(CH[on]['G'], n + 2), axis=0)[1:-1]; up = [(_dir(np.cross(np.cross(f, (0, 0, 1.)), f)) if abs(_dir(f)[2]) < .97 else np.array((0, 1., 0))) for f in F_]; r = CH[on].get('r', np.full(9, .1)); G = [g + u * np.interp(i / max(n - 1, 1), np.linspace(0, 1, len(r)), r) * .8 for i, (g, u) in enumerate(zip(G, up))]; bone = on
    elif points is not None: G = crom(_pts(points), n); F_ = np.gradient(G, axis=0) if n > 1 else [np.array((0, 0, -1.))]; up = [np.array((0, 1., .25))] * n
    else: G = [_where('Torso', 180, z) for z in np.linspace(LAND['neck'] - .05, LAND['hip'] + .15, n)]; F_ = [np.array((0, 0, -1.))] * n; up = [_dir((0, 1., .35))] * n
    for i, (g, f, u) in enumerate(zip(G, F_, up)): k = sz * (.55 + .45 * math.sin(math.pi * (i + .8) / (n + .6))); f = _dir(f); _pipe(m, [g - u * .06, g + u * k * .5 + f * k * .12, g + u * k + f * k * .42], [k * .30, k * .19, .006], np.stack([c, c, tc]), 10, 9, .45)
    o = _finish(m, name, 'leather', 'Accessories', bone, .006, False)
    if on not in CH and points is None: OBJ[name]['tag'] = 'Torso'
def claws(color="2a2226", on='hands', length=.16):
    "Claws at the ends of the fingers or toes."
    _need(on in ('hands', 'feet'), "on is 'hands' or 'feet'"); c = _col(color); m = M(); l_ = _num(length, .03, .8, 'length')
    if on == 'hands':
        for f, q in FIG['fingers'].items(): q = np.array(q); d = _dir(q[3] - q[2]); b = _dir(np.cross(np.cross(q[1] - q[0], q[3] - q[1]), d)); r = .034; _pipe(m, [q[3] - d * .05, q[3] + d * l_ * .5 - b * .0, q[3] + d * l_ + b * l_ * .28], [r, r * .72, .004], np.stack([c, c, np.minimum(c * 1.6 + .03, 1)]), 10, 10)
        _finish(m, 'Claws', 'leather', 'Accessories', 'hand', .004, True)
    else:
        a = FIG['an']
        for x, y in ((-.10, -.60), (-.035, -.63), (.03, -.62), (.09, -.58), (.14, -.53)): p = np.array((a[0] + .045 + x, a[1] + y, .07)); _pipe(m, [p + (0, .06, .01), p + (0, -l_ * .5, .02), p + (0, -l_, -.05)], [.034, .026, .004], c, 10, 10)
        _finish(m, 'Toe claws', 'leather', 'Accessories', 'foot', .004, True)
def feet(kind='paws', color="6a4a38", pad="3a2a28"):
    "paws, hooves or talons round the feet. Leave boots out then."
    _need(kind in ('paws', 'hooves', 'talons'), 'kind is paws, hooves or talons'); c = _col(color); dk = _col(pad); a = FIG['an']; m = M(); bx = a[0] + .02
    if kind == 'hooves':
        G = []; K = []
        for z, rx, yf, yb, k in ((.0, .235, -.66, .24, .8), (.10, .23, -.63, .23, .9), (.26, .20, -.52, .215, 1), (.36, .19, -.40, .21, 1.05)): t = np.linspace(0, TAU, 36, endpoint=False); y = (yf + yb) / 2 - (yb - yf) / 2 * np.cos(t); x = rx * pw(np.sin(t), .85); y += .10 * np.exp(-(t - 0) ** 2 / .012) + .10 * np.exp(-(t - TAU) ** 2 / .012); G.append(np.stack([bx + x, a[1] - .07 + y, np.full(36, z)], 1)); K.append(np.tile(dk * k, (36, 1)))
        m.grid(np.array(G), np.array(K)); _finish(m, 'Hooves', 'leather', 'Accessories', 'foot', .008, True); k = M(); _pipe(k, [(bx, a[1] - .02, .30), (a[0], a[1] + .02, a[2]), (a[0], a[1] + .01, a[2] + .45)], [.235, .215, .16], c, 26, 24, wob=lambda t, q: 1 + .05 * np.sin(q * 9 + t * 5)); _finish(k, 'Fetlock', 'fur', 'Accessories', 'foot', .007, True)
    elif kind == 'paws':
        _pipe(m, [(a[0], a[1] + .16, .16), (bx, a[1] - .10, .21), (bx + .02, a[1] - .42, .17)], [.17, .24, .22], c, 26, 24, .85); _egg(m, (a[0], a[1] + .02, .30), (.19, .20, .24), col=c)
        for x, y in ((-.16, -.56), (-.055, -.64), (.06, -.64), (.165, -.56)): _egg(m, (bx + x, a[1] + y, .10), (.082, .12, .10), col=c); _egg(m, (bx + x, a[1] + y - .02, .015), (.05, .07, .02), col=dk)
        _finish(m, 'Paws', 'fur', 'Accessories', 'foot', .008, True)
    else:
        _pipe(m, [(a[0], a[1], a[2] + .3), (a[0], a[1], .26), (bx, a[1] - .12, .15)], [.15, .15, .16], c, 20, 20, wob=lambda t, q: 1 + .05 * np.sin(t * 40))
        for ang, l_ in ((-32, .62), (0, .74), (32, .62), (180, .36)): d = np.array((math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0)); b = np.array((bx, a[1] - .12, .12)); _pipe(m, [b, b + d * l_ * .4 + (0, 0, .05), b + d * l_ * .8 - (0, 0, .02)], [.10, .085, .062], c, 14, 20, wob=lambda t, q: 1 + .07 * np.sin(t * 34)); _pipe(m, [b + d * l_ * .78 - (0, 0, .02), b + d * l_ * 1.0 + (0, 0, .02), b + d * l_ * 1.18 - (0, 0, .10)], [.055, .04, .004], dk, 12, 12)
        _finish(m, 'Talons', 'leather', 'Accessories', 'foot', .007, True)
def muzzle(kind='dog', color="b08a60", nose="2a2024", length=.42):
    "dog, cat, dragon or beak in front of nose and mouth. Leave out mouth()."
    _need(kind in ('dog', 'cat', 'dragon', 'beak'), 'kind is dog, cat, dragon or beak'); V = np.array([v.co for v in OBJ['Head']['o'].data.vertices]); zc = (LAND['nose'] + LAND['mouth']) / 2 - .02; f = V[(abs(V[:, 0]) < .1) & (abs(V[:, 2] - zc) < .12), 1].min(); l_ = _num(length, .1, 1.2, 'length') * (.55 if kind == 'cat' else 1); c = _col(color); n = _col(nose); m = M(); w = dict(dog=.21, cat=.20, dragon=.25, beak=.15)[kind]
    if kind == 'beak': _pipe(m, [(0, f + .12, zc + .07), (0, f - l_ * .5, zc + .06), (0, f - l_, zc - .06)], [w * 1.1, w * .75, .008], c, 22, 26, .8); _pipe(m, [(0, f + .12, zc - .07), (0, f - l_ * .4, zc - .07), (0, f - l_ * .72, zc - .08)], [w * .9, w * .5, .008], c * .85, 22, 22, .5)
    else:
        _pipe(m, [(0, f + .16, zc + .05), (0, f - l_ * .35, zc + .04), (0, f - l_ * .95, zc + .01)], [w * 1.15, w * .92, w * (.66 if kind != 'dragon' else .78)], c, 26, 28, .78); _pipe(m, [(0, f + .14, zc - .11), (0, f - l_ * .35, zc - .12), (0, f - l_ * .80, zc - .11)], [w * .95, w * .72, w * .5], c * .92, 24, 24, .5)
        if kind == 'dragon': [_egg(m, (s * .09, f - l_ * 1.0, zc + .10), (.035, .05, .035), col=n) for s in (1, -1)]
        else: _egg(m, (0, f - l_ * 1.06, zc + .09), (.085, .06, .06), col=n); _pipe(m, [(0, f - l_ * 1.10, zc + .05), (0, f - l_ * 1.10, zc - .06)], .010, n, 8, 8)
    _finish(m, 'Muzzle', 'skin' if kind != 'beak' else 'leather', 'Head', 'head', .007, False)

# ---------- animal tails, wings, tails in place of legs
TAILS_ = dict(cat=(2.9, .10, (1, 1, 1, .95, .8), 0), fox=(3.0, .10, (.8, 2.0, 3.5, 3.0, .12), 1), wolf=(2.5, .11, (.8, 1.8, 2.6, 2.0, .12), 1), horse=(3.2, .09, (.8, 2.2, 2.6, 2.4, .5), 1), rabbit=(.45, .17, (.8, 1.5, 1.6, 1.2, .3), 1), dragon=(4.4, .34, (1, .80, .55, .30, .06), 0), lizard=(3.8, .24, (1, .85, .6, .32, .04), 0), devil=(3.6, .075, (1, .9, .75, .6, .5), 0), fish=(2.6, .26, (1, .8, .55, .38, .25), 0), monkey=(3.6, .09, (1, .95, .85, .75, .6), 0))
def creature_tail(style='cat', color="8a5a34", length=None, width=None, tip=None, curl=0, name='Tail', height='hip+.35', spread=0, count=1):
    "A tail with its own bones, on the lower back. curl: + bends the end up, - down. count: several tails in a fan."
    _need(style in TAILS_, f'style is one of {", ".join(TAILS_)}'); L0, w0, prof, furry = TAILS_[style]; L_ = _num(length or L0, .2, 9, 'length'); w = _num(width or w0, .03, .9, 'width'); c = _col(color); tc = _col(tip) if tip else c * (1 if not furry else 1); z0 = _h(height); n_ = int(_num(count, 1, 9, 'count')); cu = math.radians(_num(curl, -160, 220, 'curl'))
    for q in range(n_):
        nm = name if n_ == 1 else f'{name} {q + 1}'; fan = 0 if n_ == 1 else (q / (n_ - 1) - .5) * 2; a = math.radians(-38 if style in ('dragon', 'lizard', 'fish') else -30 if style != 'rabbit' else 10) + abs(fan) * .1; p = _where('Torso', 180, z0) - np.array((0, .12 + w * .9, 0)); pts = [p]; st = 14
        for i in range(st): t = (i + 1) / st; el = a - (.75 if style not in ('rabbit',) else 0) * math.sin(min(1, t * 1.6) * math.pi / 2) * (1 if curl <= 0 else .8) + (.55 + cu) * t ** 1.6 * (1 if curl >= 0 else .3) + (cu * t if curl < 0 else 0) + (.55 * (1 - abs(fan) * .4) if n_ > 1 else 0) * 1.6; yaw = fan * 1.05; d = np.array((math.sin(yaw) * math.cos(el), math.cos(yaw) * math.cos(el), math.sin(el))); pts.append(pts[-1] + d * L_ / st)
        P = np.array(pts); low = P[:, 2].min(); P[:, 2] = np.maximum(P[:, 2], .12 + w * prof[-1]) if low < .12 else P[:, 2]; t = np.linspace(0, 1, len(P)); r = w * np.interp(t, (0, .25, .55, .82, 1), prof); m = M(); C_ = np.stack([c + (tc - c) * ss((x - (.68 if furry else .80)) / .10) for x in t]) if tip else c
        if furry:
            _pipe(m, P, r * .72, C_ * .8 if tip else c * .8, 18, 60); g = _rg(nm + style); p_ = crom(P, 90); T_ = np.gradient(p_, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; R_ = np.interp(np.linspace(0, 1, 90), t, r)
            for i in range(0, 86, 2):                                                       # overlapping tufts, root to tip
                k = max(6, int(9 + 34 * R_[i])); u_ = _dir(np.cross(T_[i], (1, 0, .01))); v_ = np.cross(T_[i], u_); x = i / 89; cc = c + (tc - c) * float(ss((x + g.uniform(-.05, .05) - .66) / .08)) if tip else c
                for j in range(k): b = (j + .5 * (i % 4 == 0)) / k * TAU + g.uniform(-.1, .1); o_ = u_ * math.cos(b) + v_ * math.sin(b); s_ = R_[i]; ln = max(.10, s_ * 1.15) * g.uniform(.8, 1.15) * (L_ / 3) ** .4; e = min(89, i + int(ln / L_ * 89)); q0 = p_[i] + o_ * s_ * .62; q1 = p_[(i + e) // 2] + o_ * R_[(i + e) // 2] * 1.0; q2 = p_[e] + o_ * R_[e] * .86 + (T_[i] * ln * .15 if e == 89 else 0); lock(m, np.array([q0, q1, q2]), np.array([.55, 1., .04]) * max(.035, s_ * .30), .4, np.clip(cc * g.uniform(.86, 1.12), 0, 1), nrm=np.tile(o_, (3, 1)) if False else None, center=tuple(p_[i]), n=8, k=6)
        else: _pipe(m, P, r, C_, 22, 80, .92 if style != 'fish' else .75, wob=(lambda x, a_: 1 + .03 * abs(math.sin(x * 70))) if style in ('dragon', 'lizard') else None)
        if style == 'devil': e, f = P[-1], _dir(P[-1] - P[-2]); s_ = _dir(np.cross(f, (0, 0, 1.))) ; plate_ = [(0, .0), (.17, -.06), (.10, .10), (0, .34), (-.10, .10), (-.17, -.06)]; q_ = np.array([e + s_ * x * 1.2 + f * y * 1.2 for x, y in plate_]); nn = np.cross(s_, f); k = len(m.v); m.v += [tuple(x) for x in np.vstack([q_ + nn * .03, q_ - nn * .03])]; m.f += [tuple(k + i for i in range(6)), tuple(k + 11 - i for i in range(6))] + [(k + i, k + 6 + i, k + 6 + (i + 1) % 6, k + (i + 1) % 6) for i in range(6)]; m.c += [tuple(tc)] * 12; m.w += [1.] * 12
        bones(nm, P, 'hips', count=2 if style == 'rabbit' else 7, weight=.35 if furry else .5, settle=.7); CH[nm]['r'] = r; CH[nm]['base'] = name
        _finish(m, nm + ' body', 'fur' if furry else 'skin' if style in ('devil', 'monkey', 'cat') else 'leather', 'Accessories', nm, .008, False, fix=not furry)
        if style == 'fish': _fluke(nm, P, _col(tip) if tip else c * .8, w * 4.2)
def _fluke(nm, P, c, size, flat_=False):
    e, f = P[-1], _dir(P[-1] - P[-3]); m = M(); sd = np.array((1., 0, 0)); nn = _dir(np.cross(sd, f))
    for s in (1, -1):
        G = []; K = []
        for t in np.linspace(0, 1, 12):                                                   # one half fin, with rays
            a = math.radians(6 + 60 * t); l_ = size * (.55 + .75 * math.sin(math.pi * (.18 + .72 * t))); G.append([e - f * .05 + (f * math.cos(a) + sd * s * math.sin(a)) * l_ * x + nn * .05 * math.sin(x * 3) * size for x in np.linspace(0, 1, 9)]); K.append([c * (.72 + .5 * x) * (1 - .16 * (int(t * 11) % 2)) for x in np.linspace(0, 1, 9)])
        m.grid(np.array(G), np.clip(np.array(K), 0, 1), closed=False, caps=False)
    _finish(m, nm + ' fin', 'silk', 'Accessories', nm, .007, False, thick=.03, fix=False)
def lower_body(kind='snake', color="4a7a50", belly=None, length=15.0, fin=None, name='Tail'):
    "In place of the legs: a snake's body that lies in a curve on the floor, or a fish tail (mermaid). Leave out trousers and boots."
    _need(kind in ('snake', 'fish'), "kind is 'snake' or 'fish'"); _need(BODY and not FIG.get('nolegs'), 'figure() comes first, and only one lower_body()'); c = _col(color); b = _col(belly) if belly else np.minimum(c * 1.5 + .05, 1); H = LAND['hip']; V = BODY['V']; me = OBJ['Body']['o'].data; T0 = V[(abs(V[:, 2] - H) < .06) & np.isin(BODY['tag'], ('Torso', 'Leg'))]; hw = abs(T0[:, 0]).max(); yf, yb = T0[:, 1].min(), T0[:, 1].max(); cy = (yf + yb) / 2
    if kind == 'snake':
        L_ = _num(length, 5, 20, 'length'); K = [(0, cy, H + .35), (0, cy, H - .3), (0, cy + .05, H * .62), (0, cy + .05, H * .30), (.10, cy + .55, .62), (.75, cy + 1.5, .46), (1.75, cy + 1.75, .42), (2.45, cy + .85, .40), (2.1, cy - .35, .36), (1.0, cy - .95, .32), (-.4, cy - 1.05, .28), (-1.5, cy - .55, .22), (-2.1, cy + .4, .16), (-2.5, cy + 1.1, .09)]; P = np.array(K); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; P = crom(P, 60); D_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; e = min(L_, D_[-1]); q = np.linspace(0, e, 40); P = np.stack([np.interp(q, D_, P[:, j]) for j in range(3)], 1); r = np.interp(q / e, (0, .06, .25, .5, .8, 1), (hw * .97, hw * .99, .60, .46, .27, .035)); P[:, 2] = np.where(q > H * 1.05, r * .92 + .01, P[:, 2]); n = 14
    else: P = crom(np.array([(0, cy, H + .35), (0, cy, H - .3), (0, cy - .05, H * .62), (0, cy + .05, H * .34), (0, cy + .10, .95)]), 40); r = np.interp(np.linspace(0, 1, 40), (0, .1, .35, .7, 1), (hw * .97, hw * .99, .62, .34, .17)); n = 8
    m = M(); k = 40; sg_ = -1 if np.cross((1., 0, 0), _dir(P[1] - P[0]))[1] > 0 else 1; T_ = np.gradient(P, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; a = np.linspace(0, TAU, k, endpoint=False); G = []; C_ = []; X = np.array((1., 0, 0)); f0 = (yb - yf) / 2 / hw
    for i in range(len(P)): X = _dir(X - T_[i] * (X @ T_[i])); B = np.cross(X, T_[i]); B = B if i else B; fl = f0 + (.96 - f0) * ss(i / 9); G.append(P[i] + np.outer(np.sin(a) * r[i], X) + np.outer(np.cos(a) * r[i] * fl, B)); C_.append(np.stack([c * (.92 + .08 * math.sin(i * 1.7)) + (b - c) * float(ss((math.cos(x) * sg_ - .45) / .25)) * (kind == 'snake') for x in a]))
    m.grid(np.array(G), np.clip(np.array(C_), 0, 1)); top = H + .30; lg = np.isin(BODY['tag'], ('Leg', 'Foot', 'Torso')); w = ss((H - .02 - V[:, 2]) / .25) * lg; W_ = V.copy(); tgt = np.stack([V[:, 0] * .35, cy + (V[:, 1] - cy) * .35, np.maximum(V[:, 2], H - .55)], 1); W_ += (tgt - W_) * w[:, None]; BODY['V'] = W_; me.vertices.foreach_set('co', W_.ravel()); me.update(); _VER['n'] += 1; FIG['nolegs'] = 1
    bones(name, P[3:], 'hips', count=n, weight=.4, settle=.6); CH[name]['r'] = r[3:]; _finish(m, name + ' body', 'leather', 'Accessories', name, .010, False)
    k = M(); g = []; nr = 9 if kind == 'snake' else 7                                       # scales run out over the hips
    if kind == 'fish': _fluke(name, P, _col(fin) if fin else c * .85, 1.55)
    A = np.arange(0, 360, 9.)
    for j in range(5):
        for i, x in enumerate(A + (4.5 if j % 2 else 0)): p = spot('Torso', x, H + .02 + j * .085); nn = _dir(spot('Torso', x, H + .02 + j * .085, .1) - p); s_ = np.cross((0, 0, -1.), nn); q = 1 - .13 * j; k_ = np.linspace(0, 1, 5); G = np.array([[p + s_ * u * .092 * q * wd + np.array((0, 0, -1.)) * .17 * q * v + nn * (.012 + .02 * v + .015 * (1 - u * u)) for u in np.linspace(-1, 1, 5)] for v, wd in zip(k_, (.6, 1, .95, .6, .08))]); k.grid(G, c * (1 + .1 * math.sin(i * 7.3 + j)), closed=False, caps=False)
    _finish(k, name + ' scales', 'leather', 'Accessories', 'hips', .004, False, fix=False)
def wings(style='feathered', color="f2ece4", span=3.6, tip=None, bone_color=None, up=35, back=30, height='shoulder-.35', name='Wings'):
    "feathered, bat (also dragon) or insect. span: length of one wing. up: how far they are raised, back: swept back, in degrees."
    _need(style in ('feathered', 'bat', 'insect'), 'style is feathered, bat or insect'); S_ = _num(span, .6, 9, 'span'); c = _col(color); tc = _col(tip) if tip else c * .85; bc = _col(bone_color) if bone_color else c * .7; g = _rg(name + style); z0 = _h(height); p = _where('Torso', 168, z0) - np.array((0, .05, 0)); U = math.radians(_num(up, -40, 80, 'up')); B = math.radians(_num(back, 0, 80, 'back')); X = np.array((math.cos(U) * math.cos(B), math.cos(U) * math.sin(B), math.sin(U))); dn = _dir(np.array((.10, .10, -1.)) - X * (np.array((.10, .10, -1.)) @ X)); nn = _dir(np.cross(X, dn)); nn = nn * (1 if nn[1] > 0 else -1); at = lambda x, y, z=0: p + (X * x + dn * y + nn * z) * S_; m = M()
    J = [at(0, 0), at(.16, -.10), at(.42, -.24), at(.72, -.14), at(1.0, .05)] if style != 'insect' else [at(0, 0), at(.35, -.08), at(.7, -.10), at(1., 0)]
    bones(name, J, 'chest', count=4, mirror=True, weight=.35, settle=.4)
    for q_ in CH.values():
        if q_['base'] == name: f_ = np.array((1 if q_['side'] > 0 else -1, 1, 1)); q_['wing'] = (X * f_, dn * f_, nn * f_)
    if style == 'feathered':
        E = crom(np.array(J), 60)
        for row, (n, l0, l1, w_, off, k0) in enumerate(((17, .40, .62, .060, .000, 1.0), (15, .25, .36, .058, .012, .97), (16, .13, .19, .05, .024, 1.03), (18, .07, .10, .042, .034, 1.0))):       # long feathers below, small ones on top
            for i in range(n):
                t = (i + .5) / n; r = E[int(t * 59)]; a_ = math.radians(np.interp(t, (0, .45, .75, 1), (8, 14, 38, 74))); d = _dir(dn * math.cos(a_) + X * math.sin(a_)); L_ = S_ * (l0 + (l1 - l0) * math.sin(math.pi * min(1, t * .75))) * g.uniform(.96, 1.04); sd = np.cross(d, nn); w2 = S_ * w_ * (1.05 if t < .7 else .85); G = []; K = []; q = nn * S_ * (off + .0016 * (i % 2)); cc = c * k0 * g.uniform(.96, 1.03)
                for v, wd in zip(np.linspace(0, 1, 9), (.35, .7, .92, 1, 1, .95, .82, .55, .06)): G.append([r + q + d * L_ * v + sd * u * w2 * wd * .62 - nn * S_ * .03 * v * v + nn * w2 * .10 * (1 - abs(u)) for u in (-1, -.5, 0, .5, 1)]); K.append([(cc + (tc - cc) * float(ss((v - .55) / .4))) * (.86 if u == 0 else 1) for u in (-1, -.5, 0, .5, 1)])
                m.grid(np.array(G), np.clip(np.array(K), 0, 1), closed=False, caps=False)
        _pipe(m, J, np.array([.045, .05, .042, .03, .012]) * S_ * .75, c, 14, 40); mat = 'cloth'; th = .012
    elif style == 'bat':
        tips = [at(1.0, .05), at(.86, .52), at(.58, .68), at(.30, .62)]; w0 = J[2]; root = at(.02, .42); F_ = [J[4]] + tips[1:] + [root]; edge = []
        for i, (a_, b_) in enumerate(zip(F_, F_[1:])): t = np.linspace(0, 1, 9)[:, None]; mid = (a_ + b_) / 2 + (w0 - (a_ + b_) / 2) * .24; edge += list(((1 - t) ** 2 * a_ + 2 * t * (1 - t) * mid + t ** 2 * b_)[: 9 if i == len(F_) - 2 else 8])
        inner = crom(np.array([w0, w0, (w0 + J[1]) / 2, J[1], J[0]]), len(edge)); G = [[a_ + (b_ - a_) * v + nn * S_ * .035 * math.sin(math.pi * v) for v in np.linspace(0, 1, 9)] for a_, b_ in zip(inner, edge)]; K = [[c * (.78 + .35 * v) for v in np.linspace(0, 1, 9)] for _ in edge]; m.grid(np.array(G), np.clip(np.array(K), 0, 1), closed=False, caps=False)
        B_ = crom(np.array(J), 81)[40:]; L_ = np.linspace(0, 1, 41)[:, None]; L_ = w0 + (J[4] - w0) * L_; m.grid(np.array([[a_ + (b_ - a_) * v + dn * S_ * .02 * v for v in np.linspace(0, 1, 3)] for a_, b_ in zip(B_, L_)]), c * .95, closed=False, caps=False); k = M(); _pipe(k, J, np.array([.05, .046, .036, .022, .008]) * S_ * .8, bc, 14, 40)
        for t in tips[1:]: _pipe(k, [w0, (w0 + t) / 2 + nn * S_ * .05, t], np.array([.022, .015, .005]) * S_, bc, 10, 16)
        _pipe(k, [w0, w0 - dn * S_ * .06 + X * S_ * .01, w0 - dn * S_ * .12 + X * S_ * .05], np.array([.022, .015, .003]) * S_, _col("e8dcc8"), 10, 10); _finish(k, name + ' frame', 'leather', 'Accessories', name, .008, True); mat = 'leather'; th = .015
    else:
        for (l_, w_, a_, o_) in ((1.0, .20, -6, 0), (.72, .16, 34, .02)):
            d = _dir(X * math.cos(math.radians(a_)) + dn * math.sin(math.radians(a_))); sd = np.cross(d, nn); G = []; K = []
            for v in np.linspace(0, 1, 22): wd = w_ * S_ * math.sin(math.pi * v ** .75) ** .8 + .006; G.append([p + nn * S_ * o_ + d * S_ * l_ * v + sd * wd * u for u in np.linspace(-1, 1, 11)]); K.append([(c + (tc - c) * v) * (.55 if (j in (0, 10) or (j == 5) or (i_ := int(v * 21)) % 5 == j % 5 and j % 2) else 1) for j in range(11)])
            m.grid(np.array(G), np.clip(np.array(K), 0, 1), closed=False, caps=False)
        mat = 'silk'; th = .01
    _finish(m, name, mat, 'Accessories', name, .006, True, thick=th, fix=False)
API.update(bones=bones, wag=wag, flap=flap, own_pose=own_pose, keys=_keys2, scales=scales, fur=fur, feathers=feathers, pattern=pattern, horns=horns, spikes=spikes, claws=claws, feet=feet, muzzle=muzzle, creature_tail=creature_tail, lower_body=lower_body, wings=wings)
