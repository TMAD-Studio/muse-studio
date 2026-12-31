# What is inside, as in an anatomy atlas: skeleton, muscles, brain, mouth and throat, digestion, lungs, heart and vessels, kidneys and bladder, reproductive organs, nerves.
# Hollow organs can hold a fluid with a level; organs give a little and fluids slosh when she moves. None of it shows in the normal pictures: the views inside, inside_side, inside_back, skeleton, muscles, cutaway, trunk_inside and head_inside show it.
IN = {}                                               # name -> dict(o, sys, W, hollow, ...)
INB = {}                                              # soft organs: bone -> dict(parent, at, hz, lim)
FLUID = dict(acid='b6c437', bile='6f8a2a', chyme='a8763a', food='9a6a3c', urine='e2bc3c', water='58a8dc', blood='a3161c', mucus='d6dcae', saliva='cfe6ee', air='e4eef4')
SYSTEMS = ('skeleton', 'muscles', 'brain', 'nerves', 'mouth', 'throat', 'digestion', 'lungs', 'blood', 'urinary', 'reproduction', 'glands')
def _glass():
    m = toon('Organ see-through', 'b09a98', LINE, .10, .5, rim=.30).copy(); t = m.node_tree; N, L = t.nodes, t.links; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); s = o.inputs[0].links[0].from_socket; x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = .36; tr = N.new('ShaderNodeBsdfTransparent'); L.new(tr.outputs[0], x.inputs[1]); L.new(s, x.inputs[2]); L.new(x.outputs[0], o.inputs[0]); m.surface_render_method = 'BLENDED'; m.use_backface_culling = True; m.show_transparent_back = False; return m
def _in(m, name, system, bone, soft=None, hollow=None, see=False, outline=.006):
    "Keeps one inner piece. soft: (swings a second, how far) for organs that give."
    if 'organ' not in MATS: MATS['organ'] = toon('Organ', 'a8848c', LINE, .12, .42, rim=.22); MATS['bone'] = toon('Bone', 'b0a49c', LINE, .16, .3); C['Inside'] = coll('Inside')
    _need(name not in IN, f'{name} is there already'); mat = MATS['bone'] if system == 'skeleton' else MATS['organ']; before = set(C.keys()) if hasattr(C, 'keys') else (); o = m.obj('in ' + name, mat, 'Inside', outline, True); o.hide_render = True; o.visible_shadow = False; V = np.array([v.co for v in o.data.vertices]); d = dict(o=o, sys=system, bone=bone, V=V, hollow=hollow)
    if soft: b = 'organ ' + name; INB[b] = dict(parent=bone, at=V.mean(0), hz=soft[0], lim=soft[1]); d['soft'] = b
    IN[name] = d; return d
def _room():
    "The room inside the trunk at every height: front, back and half width, from the skin itself."
    V = BODY['V']; T = np.isin(BODY['tag'], ('Torso', 'Leg')); Z = np.linspace(LAND['crotch'] - .05, LAND['neck'] - .05, 50); R = []
    for z in Z:
        s = V[T & (np.abs(V[:, 2] - z) < .06)]; c = s[np.abs(s[:, 0]) < .09]; c = c if len(c) > 3 else s; f, b = c[:, 1].min(), c[:, 1].max(); q = s[s[:, 1] > f + .45 * (b - f)]; R.append((f, b, np.abs(q[:, 0]).max()))
    R = np.array(R); R = np.stack([np.convolve(np.pad(R[:, i], 3, 'edge'), np.ones(7) / 7, 'valid') for i in range(3)], 1); return lambda z: np.array([np.interp(z, Z, R[:, i]) for i in range(3)])
def _blob(m, C_, r, col, bumps=0, k=30, n=22, bend=0, s=1):
    a = np.linspace(0, TAU, k, endpoint=False); G = []
    for t in np.linspace(.03, math.pi - .03, n): w = 1 + bumps * np.sin(a * 7 + t * 9) * np.sin(t * 11 + a * 3); G.append(np.stack([C_[0] + s * (r[0] * math.sin(t) * np.sin(a) * w + bend * math.cos(t) ** 2), C_[1] - r[1] * math.sin(t) * np.cos(a) * w, C_[2] + r[2] * math.cos(t) * (1 + 0 * a)], 1))
    m.grid(np.array(G), col)
def inside(*systems, sex='female', see_through=('stomach', 'bladder', 'gallbladder')):
    "Builds the organs. No names, or 'all': everything. sex: female, male or none (for the inner reproductive organs)."
    _need(BODY and 'Head' in OBJ, 'figure() comes first'); S = [str(s).lower() for s in systems] or ['all']; S = list(SYSTEMS) if 'all' in S else S; [_need(s in SYSTEMS, f'{s!r} is unknown: {", ".join(SYSTEMS)} or all') for s in S]; _need(sex in ('female', 'male', 'none'), "sex is 'female', 'male' or 'none'"); L = LAND; J = {k: (np.array(v[0], float), np.array(v[1], float)) for k, v in JOINTS.items()}; room = _room(); c_ = _col
    P = lambda u, v, z: np.array((u * room(z)[2] * .86, room(z)[0] + (room(z)[1] - room(z)[0]) * (.12 + .76 * v), z)); sh, ch, wa, be, hi, cr, nk = (L[k] for k in ('shoulder', 'chest', 'waist', 'belly', 'hip', 'crotch', 'neck')); dia = wa + (ch - wa) * .42; low = cr + .22; HV = OBJ['Head']['o'].data; HV = np.array([v.co for v in HV.vertices]); up = HV[HV[:, 2] > L['brow']]; hx, hy0, hy1 = np.abs(up[:, 0]).max(), up[:, 1].min(), up[:, 1].max(); hc = np.array((0, (hy0 + hy1) / 2, L['brow'] + .10)); hr = np.array((hx, (hy1 - hy0) / 2, HV[:, 2].max() - L['brow'])); face = lambda z: HV[(np.abs(HV[:, 2] - z) < .05) & (np.abs(HV[:, 0]) < .1), 1].min()
    bonec = c_('efe4cc'); mk = lambda f, *a, **k: (lambda m: (f(m), _in(m, *a, **k)))(M())
    if 'skeleton' in S:
        def spine(m):
            for i, z in enumerate(np.linspace(hi + .10, nk + .32, 24)):
                w = np.interp(i, (0, 23), (.115, .062)); q = P(0, .80, min(z, nk - .1)); y = q[1] if z < nk - .1 else q[1] + (.10 - q[1]) * ss((z - nk + .1) / .4); h_ = (nk + .22 - hi) / 24 * .36; _blob(m, (0, y, z), (w, w * .85, h_), bonec, n=8, k=14); _pipe(m, [(0, y + w * .5, z), (0, y + w * 1.7, z - h_)], [w * .3, w * .16], bonec * .94, 8, 5); [_pipe(m, [(s * w * .5, y + w * .4, z), (s * w * 1.6, y + w * .75, z)], [w * .24, w * .16], bonec * .94, 8, 5) for s in (1, -1)]
        def ribs(m):
            for i in range(12):
                zb = sh - .12 - i * (sh - dia + .10) / 11.5; zf = zb - .16 - .022 * i; R = room(zb); w = R[2] * np.interp(i, (0, 2, 7, 11), (.50, .74, .86, .78)); y1 = P(0, .80, zb)[1]; y0 = P(0, .10, zf)[1]; end = 1. if i < 7 else np.interp(i, (7, 9, 10, 11), (.86, .78, .52, .42))
                for s in (1, -1): t = np.linspace(0, end, 11); _pipe(m, [(s * (.05 + (w - .05) * math.sin(math.pi * x) ** .75 + .04 * x), (y1 + y0) / 2 + (y1 - y0) / 2 * math.cos(math.pi * x), zb + (zf - zb) * x - .05 * math.sin(math.pi * x)) for x in t], .030, bonec, 9, 26, .6)
            _pipe(m, [P(0, .08, sh - .22), P(0, .08, ch - .02), P(0, .10, dia + .28)], [.075, .065, .03], bonec, 14, 18, .45)
            for s in (1, -1): x, y, z = J['upperarm.L'][0]; _pipe(m, [(s * .06, P(0, .1, sh - .15)[1], sh - .10), (s * x * .5, P(0, .15, sh - .1)[1], sh + .02), (s * x * .92, y - .02, z + .10)], [.045, .033, .042], bonec, 10, 20)
            for s in (1, -1): _pipe(m, [(s * x * .90, y + .02, z + .06), (s * x * .62, P(0, .95, sh - .35)[1], sh - .34), (s * x * .50, P(0, .95, ch)[1], ch - .02)], [.07, .17, .04], bonec, 14, 18, .22)
        def pelvis(m):
            for s in (1, -1): hx_ = J['thigh.L'][0][0]; w = room(hi)[2]; _pipe(m, [(s * .10, P(0, .80, hi)[1], hi + .06), (s * w * .52, P(0, .62, hi)[1], hi + .32), (s * w * .66, P(0, .40, hi)[1], hi + .20), (s * hx_, P(0, .45, hi)[1], hi - .02), (s * .16, P(0, .22, cr + .3)[1], cr + .20), (s * .02, P(0, .20, cr + .3)[1], cr + .22)], [.12, .20, .15, .15, .07, .06], bonec, 16, 40, .42); _pipe(m, [(s * hx_, P(0, .5, hi)[1], hi - .06), (s * .24, P(0, .60, cr + .2)[1], cr + .04), (s * .10, P(0, .3, cr + .2)[1], cr + .14)], [.10, .075, .05], bonec, 12, 20)
            _pipe(m, [P(0, .84, hi + .08), P(0, .92, hi - .18), P(0, .80, hi - .44)], [.15, .11, .025], bonec, 14, 18, .5)
        from mathutils import Vector; from mathutils.bvhtree import BVHTree; hm = OBJ['Head']['o'].data; bv = BVHTree.FromPolygons([tuple(v.co) for v in hm.vertices], [tuple(p.vertices) for p in hm.polygons]); ex = .30 * hx / .7
        def skin(az, el):                                                              # how far the head's surface is from its middle, that way (az 0 = the face); ears are left out
            d = np.array((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); h = bv.ray_cast(Vector(hc + d * 4), Vector(-d)); e = 1 / np.linalg.norm(d / (hr * (1.0, 1.08, 1.04) if el > 0 else (hx * 1.0, hr[1] * 1.08, 9.))); return d, min(4 - h[3] if h[0] is not None else e, e)
        def skull(m):
            G = []; A = np.linspace(-math.pi, math.pi, 72, endpoint=False); zb = lambda a: (L['mouth'] + .05) * (w := 1 - ss((abs(a) - .75) / .7)) + (L['ear'] - .06) * (1 - w)
            lo = [math.atan2(zb(a) - hc[2], skin(a, -.6)[1] * .75) for a in A]
            for v in np.linspace(0, 1, 40): G.append([math.pi / 2 * .985 * (1 - v) + l * v for l in lo])
            R = np.array([[skin(a, e)[1] for a, e in zip(A, r)] for r in G]); [R.__setitem__(slice(None), (R + np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 3) for _ in range(2)]; Q = []
            for r, g in zip(R, G):
                row = []
                for a, e, q in zip(A, g, r):
                    d = np.array((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); p = hc + d * q * .90
                    if p[1] < hc[1]:
                        k = .19 * math.exp(-(((abs(p[0]) - ex) / .125) ** 2 + ((p[2] - L['eye']) / .115) ** 2) ** 2); k += .13 * math.exp(-((p[0] / .05) ** 2 + ((p[2] - L['nose'] - .03) / .08) ** 2) ** 2); k += .09 * math.exp(-(((abs(p[0]) - hx * .62) / .13) ** 2 + ((p[2] - L['mouth'] - .06) / .10) ** 2)); k -= .03 * math.exp(-(((abs(p[0]) - hx * .60) / .16) ** 2 + ((p[2] - L['eye'] + .16) / .05) ** 2)); p = p - d * k
                    row.append(p)
                Q.append(row)
            Q += [[hc * (1, 1, 0) + (0, 0, p[2] + .02) + (p - hc) * (.55, .55, 0) for p in Q[-1]], [np.array((0, hc[1], p[2] + .05)) + (p - hc) * (.02, .02, 0) for p in Q[-1]]]; Q = np.array(Q); m.grid(Q[:, ::-1], bonec)
            for s in (1, -1): _blob(m, (s * ex, face(L['eye']) + .225, L['eye']), (.135, .055, .125), c_('4a3a38'), k=18, n=10)
            _blob(m, (0, face(L['nose']) + .20, L['nose'] + .03), (.045, .035, .065), c_('4a3a38'), k=12, n=8)
        def jaw(m):
            Z = [(a, L['chin'] + .10 + (L['mouth'] - .02 - L['chin'] - .10) * ss((abs(a) - .5) / .75) + (L['ear'] - .03 - L['mouth'] + .02) * ss((abs(a) - 1.2) / .35)) for a in np.linspace(-1.55, 1.55, 23)]; T = []
            for a, z in Z: q = skin(a, math.atan2(z - hc[2], .45))[1]; h = min(q * math.cos(math.atan2(z - hc[2], .45)), hx * 1.05 if abs(a) > .9 else 9) * .84; T.append((math.sin(a) * h, hc[1] - math.cos(a) * h, z))
            T = np.array(T); T[:, 0] = (T[:, 0] - T[::-1, 0]) / 2; T[:, 1] = (T[:, 1] + T[::-1, 1]) / 2; _pipe(m, T, np.interp(np.linspace(0, 1, 23), np.linspace(0, 1, 13), [.035, .05, .06, .06, .06, .065, .07, .065, .06, .06, .06, .05, .035]), bonec, 14, 60)
        mk(spine, 'spine', 'skeleton', 'auto'); mk(ribs, 'ribcage', 'skeleton', 'chest'); mk(pelvis, 'pelvis', 'skeleton', 'hips'); mk(skull, 'skull', 'skeleton', 'head'); mk(jaw, 'jaw', 'skeleton', 'head')
        for s in ('.L', '.R'):
            def long(b, r, n=1, off=.0, gap=.05):
                a, e = J[b + s]
                def f(m):
                    for i in range(n): o = np.array(((i - .5) * off if n > 1 else 0, 0, 0)); q = lambda t: a + (e - a) * t + o; _pipe(m, [q(gap), q(gap + .06), q(.3), q(.7), q(.94 - gap / 2), q(1 - gap / 2)], np.array([1.1, 1.45, .72, .66, 1.25, .95]) * r / (1 if n == 1 else 1.35), bonec, 14, 40)
                return f
            mk(long('upperarm', .062), 'upper arm bone' + s, 'skeleton', 'upperarm' + s); mk(long('forearm', .055, 2, .085), 'forearm bones' + s, 'skeleton', 'forearm' + s); mk(long('thigh', .098), 'thigh bone' + s, 'skeleton', 'thigh' + s); mk(long('shin', .080, 2, .13), 'shin bones' + s, 'skeleton', 'shin' + s); a, e = J['shin' + s]; mk(lambda m: _blob(m, (a[0], a[1] - .17, a[2] + .02), (.085, .045, .10), bonec, k=16, n=10), 'kneecap' + s, 'skeleton', 'shin' + s)
            sg = 1 if s == '.L' else -1; w = J['hand' + s][0]
            def hand(m):
                for f, q in FIG['fingers'].items(): q = np.array(q) * (sg, 1, 1); q = [w + (q[0] - w) * .22, *q]; [_pipe(m, [x + (y - x) * .07, x + (y - x) * .5, x + (y - x) * .93], [.026, .015, .023], bonec, 8, 10) for x, y in zip(q, q[1:])]
            def foot(m):
                a_, t_ = J['foot' + s]; b = lambda u, v, z: np.array((a_[0] + sg * u, a_[1] + v, z)); _pipe(m, [b(0, .16, .10), b(0, .02, .20), b(.01, -.16, .19)], [.075, .10, .07], bonec, 12, 14); [(_pipe(m, [b(u * .6, -.16, .17), b(u, -.42, .085)], [.030, .024], bonec, 8, 10), _pipe(m, [b(u, -.44, .08), b(u * 1.05, -.56 + abs(u) * .3, .06)], [.026, .017], bonec, 8, 8)) for u in (-.075, -.025, .025, .07, .115)]
            mk(hand, 'hand bones' + s, 'skeleton', 'hand' + s); mk(foot, 'foot bones' + s, 'skeleton', 'foot' + s)
    if 'muscles' in S:                                                                    # the skin a little deeper, with fibres along the limbs and pale tendons at the joints
        V, N = BODY['V'], BODY['N']; m = M(); V2 = V - N * .035; T = BODY['tag']; a = np.arctan2(V[:, 0], -V[:, 1]); jt = np.array([L['knee'], L['ankle'], L['elbow'], L['wrist']]); red, pale = c_('a8322e'), c_('e6cdb8'); limb = np.isin(T, ('Leg', 'Arm', 'Foot')); lx = np.where(T == 'Arm', V[:, 0] - np.sign(V[:, 0]) * np.interp(V[:, 2], [L['wrist'], L['elbow'], sh], [J['hand.L'][0][0], J['forearm.L'][0][0], J['upperarm.L'][0][0]]), np.abs(V[:, 0]) - J['thigh.L'][0][0]); la = np.arctan2(lx, -V[:, 1]); ph = np.where(limb, la * 26 + np.sin(V[:, 2] * 2.1) * 2.0, np.where(V[:, 1] < 0, (V[:, 2] - np.abs(V[:, 0]) * .8) * 46, (V[:, 2] + np.abs(V[:, 0]) * 1.1) * 42)); f = .82 + .18 * np.sin(ph); gp = np.where(limb, np.exp(-(np.sin(la * 2.5 + V[:, 2] * .35) / .10) ** 2), np.exp(-(V[:, 0] / .022) ** 2)); td = np.zeros(len(V))
        for i, z in enumerate(jt): td = np.maximum(td, np.exp(-((V[:, 2] - z) / (.20 if i < 2 else .13)) ** 2) * (np.isin(T, ('Leg', 'Foot')) if i < 2 else T == 'Arm'))
        abd = (V[:, 1] < 0) & (np.abs(V[:, 0]) < .24) & (V[:, 2] < dia + .1) & (V[:, 2] > cr + .5) & ~limb; bandz = np.exp(-(np.sin((V[:, 2] - wa) * math.pi / .42) / .13) ** 2) * abd; k_ = red * (f * (1 - .45 * gp))[:, None]; w = np.clip(np.maximum(td * .85, bandz * .8), 0, 1)[:, None]; m.add(V2, BODY['F'], np.clip(k_ * (1 - w) + pale * w, 0, 1)); d = _in(m, 'muscles', 'muscles', 'body', outline=.005)
    if 'brain' in S:
        pk = c_('d99a9c')
        def brain(m):
            for s in (1, -1):
                a = np.linspace(0, TAU, 60, endpoint=False); G = []; K = []; b0 = hc + (s * hr[0] * .30, .03, hr[2] * .08); r = hr * (.33, .72, .55)
                for t in np.linspace(.03, math.pi - .03, 46): x, y, z = math.sin(t) * np.sin(a), -math.sin(t) * np.cos(a), math.cos(t) + 0 * a; f = np.sin(9 * x + 5 * np.sin(4.2 * y + 3 * z) + 2.4 * z) * np.sin(8 * z + 4 * np.sin(5 * y) + 1.7 * x); g = np.abs(f) ** .45; w = 1 - .10 * (1 - g); G.append(np.stack([b0[0] + s * np.maximum(r[0] * x * w * s, -r[0] * .80), b0[1] + r[1] * y * w, b0[2] + r[2] * z * w], 1)); K.append(pk * (.62 + .42 * g)[:, None])
                m.grid(np.array(G), np.clip(np.array(K), 0, 1))
        base = hc + (0, hr[1] * .42, -hr[2] * .30); mk(brain, 'brain', 'brain', 'head', soft=(6, .02)); mk(lambda m: _blob(m, base, (hr[0] * .50, hr[1] * .28, hr[2] * .20), c_('c98488'), bumps=.04, k=40), 'cerebellum', 'brain', 'head'); mk(lambda m: _pipe(m, [hc + (0, hr[1] * .12, -hr[2] * .24), hc + (0, hr[1] * .20, -hr[2] * .62), (0, .10, nk + .25)], [.12, .10, .06], c_('e4c0a8'), 14, 20), 'brain stem', 'brain', 'head'); [mk(lambda m: (_blob(m, (s * .29 * hx / .7, face(L['eye']) + .23, L['eye']), (.115, .115, .115), c_('f2eee8'), k=20, n=14), _pipe(m, [(s * .27 * hx / .7, face(L['eye']) + .28, L['eye']), (s * .08, hc[1], L['eye'] + .05)], [.022, .02], c_('e8d49a'), 8, 10)), 'eyeball' + n, 'brain', 'head') for s, n in ((1, '.L'), (-1, '.R'))]
    if 'nerves' in S:
        ye = c_('ecd060')
        def nerves(m):
            _pipe(m, [(0, .10, nk + .3), P(0, .80, sh), P(0, .80, ch), P(0, .80, wa), P(0, .80, hi + .15)], [.040, .036, .034, .032, .018], ye, 10, 50)
            for z in np.linspace(hi + .3, sh, 11): [_pipe(m, [P(0, .8, z), P(s * .4, .84, z - .06), P(s * .85, .62, z - .16)], [.014, .010, .004], ye, 6, 12) for s in (1, -1)]
        mk(nerves, 'spinal cord and nerves', 'nerves', 'auto', outline=.003)
        for s, n in ((1, '.L'), (-1, '.R')): mir = (s, 1, 1); a, e, w = (J[k + '.L'][0] for k in ('upperarm', 'forearm', 'hand')); h, k, f = (J[k_ + '.L'][0] for k_ in ('thigh', 'shin', 'foot')); mk(lambda m: _pipe(m, np.array([P(0, .8, sh - .05), a + (-.05, .03, -.02), e + (0, .04, 0), w]) * mir, [.018, .015, .011, .006], ye, 7, 40), 'arm nerve' + n, 'nerves', 'auto', outline=.003); mk(lambda m: _pipe(m, np.array([P(0, .8, hi + .1), h + (0, .10, -.1), k + (0, .08, 0), f]) * mir, [.022, .019, .013, .006], ye, 7, 40), 'leg nerve' + n, 'nerves', 'auto', outline=.003)
    fm = face(L['mouth']); my = np.array((0, fm + .08, L['mouth'])); ph = np.array((0, hc[1] + .06, L['mouth'] - .02)); red = c_('c4555a')
    if 'mouth' in S:
        def cavity(m): _pipe(m, [my + (0, .11, 0), my + (0, .20, .02), (my + ph) / 2 + (0, .08, .03), ph], [.12, .20, .20, .11], c_('a8404a'), 24, 24, .62)
        def tongue(m): _pipe(m, [ph + (0, -.02, -.12), (my + ph) / 2 + (0, .10, -.05), my + (0, .20, -.06), my + (0, .09, -.075)], [.10, .15, .13, .05], c_('d9787c'), 20, 24, .45)
        def teeth(m):
            for z, s in ((.055, 1), (-.07, -1)): [_blob(m, (math.sin(a_) * .155, my[1] + .27 - math.cos(a_) * .20, my[2] + z), (.020, .016, .036), c_('f8f2e4'), k=8, n=6) for a_ in np.linspace(-1.5, 1.5, 14)]; _pipe(m, [(math.sin(a_) * .158, my[1] + .275 - math.cos(a_) * .20, my[2] + z + s * .042) for a_ in np.linspace(-1.55, 1.55, 9)], .030, c_('d88a8a'), 8, 26)
        mk(cavity, 'mouth', 'mouth', 'head', hollow='saliva', see=True); IN['mouth']['view'] = 1; mk(tongue, 'tongue', 'mouth', 'head', soft=(6, .02)); mk(teeth, 'teeth and gums', 'mouth', 'head', outline=.003); mk(lambda m: (_pipe(m, [(0, fm + .22, L['nose'] + .02), (0, hc[1] - .10, L['nose'] + .08), ph + (0, .02, .14)], [.04, .08, .07], c_('c8787c'), 14, 18)), 'nasal passage', 'mouth', 'head')
    gy = lambda v, z: P(0, v, z)
    if 'throat' in S or 'digestion' in S: mk(lambda m: _pipe(m, [ph + (0, .02, .16), ph, (0, .04, L['chin'] - .02), (0, .03, nk + .10)], [.09, .11, .085, .055], red, 18, 24), 'throat', 'throat', 'auto', hollow='saliva'); mk(lambda m: _pipe(m, [(0, .03, nk + .12), gy(.62, sh), gy(.66, ch), gy(.60, dia + .12), P(.22, .50, dia - .02)], [.050, .046, .046, .046, .05], c_('c87a72'), 16, 50, wob=lambda t, a: 1 + .06 * np.sin(t * 90)), 'gullet', 'throat', 'auto', hollow='food')
    if 'throat' in S or 'lungs' in S: mk(lambda m: (_blob(m, (0, -.075, nk + .24), (.085, .075, .10), c_('e8d8c0'), k=18, n=12), _pipe(m, [(0, -.06, nk + .18), (0, gy(.42, sh)[1], sh - .05), P(0, .46, ch + (sh - ch) * .45)], [.060, .060, .060], c_('e6d2c4'), 16, 60, wob=lambda t, a: 1 + .08 * np.sin(t * 100)), [_pipe(m, [P(0, .46, ch + (sh - ch) * .45), P(s * .20, .48, ch + (sh - ch) * .25), P(s * .42, .50, ch)], [.052, .040, .022], c_('e6d2c4'), 12, 24) for s in (1, -1)]), 'windpipe', 'throat', 'auto')
    if 'lungs' in S:
        for s, n in ((1, '.L'), (-1, '.R')):
            def lung(m):
                a = np.linspace(0, TAU, 32, endpoint=False); G = []
                for t in np.linspace(0, 1, 24): z = sh - .10 + (dia + .02 - sh + .10) * t; R = room(z); w = R[2] * .40 * (min(1, t / .10 + .12) ** .5 * math.sin(math.pi * min(1, .14 + t * .81)) ** .45) * (.92 if s < 0 else .84); d_ = (R[1] - R[0]) * .34 * (min(1, t / .10 + .12) ** .5 * math.sin(math.pi * min(1, .14 + t * .76)) ** .5); c0 = np.array((s * (R[2] * .47), R[0] + (R[1] - R[0]) * .52, z)); G.append(np.stack([c0[0] + w * np.sin(a) * (1 - .22 * (np.sin(a) * s < -.5) * (t > .45)), c0[1] - d_ * np.cos(a), np.full(32, z) - .05 * t * np.cos(a)], 1))
                m.grid(np.array(G), c_('d98a90'))
            mk(lung, 'lung' + n, 'lungs', 'chest', soft=(5, .025), hollow='water')
        mk(lambda m: m.grid(np.array([[(x * room(dia)[2] * .74 * r_, room(dia)[0] + (room(dia)[1] - room(dia)[0]) * (.5 + .34 * r_ * y), dia + .20 * (1 - r_ ** 2) ** .8 - .10) for x, y in zip(np.sin(np.linspace(0, TAU, 36, endpoint=False)), -np.cos(np.linspace(0, TAU, 36, endpoint=False)))] for r_ in np.linspace(1, .03, 9)]), c_('b04a44')), 'diaphragm', 'lungs', 'chest')
    if 'digestion' in S:
        st = [P(.22, .50, dia - .02), P(.46, .46, dia + .02), P(.52, .42, dia - .22), P(.34, .32, dia - .46), P(.02, .30, dia - .48), P(-.16, .38, dia - .40)]
        mk(lambda m: _pipe(m, st, [.06, .17, .20, .165, .09, .055], c_('d98078'), 30, 44), 'stomach', 'digestion', 'chest', soft=(3.4, .05), hollow='acid', see=True)
        mk(lambda m: (_pipe(m, [P(-.72, .42, dia - .10), P(-.40, .36, dia - .10), P(.0, .30, dia - .05), P(.26, .28, dia - .04)], [.18, .20, .14, .03], c_('8a3028'), 26, 34, 1.0)), 'liver', 'digestion', 'chest', soft=(4.5, .03)); mk(lambda m: _pipe(m, [P(-.36, .22, dia - .26), P(-.40, .20, dia - .38), P(-.36, .20, dia - .48)], [.030, .065, .05], c_('5a8a3c'), 16, 18), 'gallbladder', 'digestion', 'chest', soft=(5, .02), hollow='bile', see=True)
        mk(lambda m: _pipe(m, [P(-.20, .55, dia - .44), P(.10, .58, dia - .38), P(.52, .62, dia - .24)], [.075, .055, .03], c_('e2b070'), 14, 26, wob=lambda t, a: 1 + .10 * np.sin(t * 40 + a * 3)), 'pancreas', 'digestion', 'chest'); mk(lambda m: _blob(m, P(.78, .66, dia - .12), (.075, .13, .17), c_('7a2a3c')), 'spleen', 'digestion', 'chest', soft=(5, .02))
        t0, b0 = dia - .56, low + .32; rows = 6; path = [P(-.16, .38, dia - .40), P(-.30, .55, dia - .58)]
        for i in range(rows):
            z = t0 - .06 + (b0 - t0) * i / (rows - 1); sg = 1 if i % 2 == 0 else -1
            for x in np.linspace(-1, 1, 7): path.append(P(sg * x * (.44 - .10 * (i == rows - 1)), .30 + .16 * math.sin(x * 5 + i * 2) + .08 * (i % 2), z - .03 * math.sin(x * 6 + i)))
        path += [P(-.46, .42, b0 + .06)]; mk(lambda m: _pipe(m, path, .084, c_('e0a090'), 14, 330, wob=lambda t, a: 1 + .05 * np.sin(t * 420)), 'small intestine', 'digestion', 'hips', soft=(3.2, .05), hollow='chyme')
        co = [P(-.52, .36, b0 - .12), P(-.62, .40, b0 + .08), P(-.66, .42, (t0 + b0) / 2), P(-.62, .40, t0 + .02), P(-.36, .20, t0 + .04), P(0, .14, t0 - .05), P(.38, .20, t0 + .08), P(.66, .44, t0 + .12), P(.68, .50, (t0 + b0) / 2), P(.62, .48, b0 + .02), P(.38, .46, b0 - .16), P(.14, .62, b0 - .14), P(.02, .80, b0 - .10)]
        mk(lambda m: _pipe(m, co, [.075] + [.098] * 9 + [.085, .075, .07], c_('c88478'), 20, 220, wob=lambda t, a: 1 - .16 * abs(math.cos(t * 62)) ** 6), 'large intestine', 'digestion', 'hips', soft=(3.6, .03), hollow='chyme'); mk(lambda m: _pipe(m, [P(-.52, .34, b0 - .16), P(-.46, .30, b0 - .26), P(-.40, .34, b0 - .34)], [.03, .024, .014], c_('c88478'), 10, 12), 'appendix', 'digestion', 'hips')
        mk(lambda m: _pipe(m, [P(.02, .80, b0 - .10), P(0, .84, low + .12), P(0, .78, low - .02), P(0, .80, cr + .10)], [.072, .095, .070, .045], c_('b86a62'), 18, 30, wob=lambda t, a: 1 + (.05 * np.sin(a * 6) if t > .7 else 0)), 'rectum and anal canal', 'digestion', 'hips', hollow='chyme')
    if 'urinary' in S:
        zk = dia - .28
        for s, n in ((1, '.L'), (-1, '.R')): mk(lambda m: (_pipe(m, [P(s * .36, .80, zk + .17), P(s * .47, .78, zk), P(s * .36, .80, zk - .17)], [.07, .098, .07], c_('8e3a36'), 18, 24), _blob(m, P(s * .32, .76, zk + .25), (.06, .035, .04), c_('e0b060'), k=14, n=8)), 'kidney' + n, 'urinary', 'spine', soft=(6, .015)); mk(lambda m: _pipe(m, [P(s * .32, .76, zk - .02), P(s * .26, .74, wa - .2), P(s * .24, .66, hi), P(s * .10, .36, low + .16)], [.026, .018, .018, .018], c_('e4c87a'), 9, 50), 'ureter' + n, 'urinary', 'auto', outline=.003)
        mk(lambda m: (_blob(m, P(0, .24, low + .17), (.165, .14, .15), c_('e0b49a'))), 'bladder', 'urinary', 'hips', soft=(4, .03), hollow='urine', see=True); mk(lambda m: _pipe(m, [P(0, .26, low + .03), P(0, .28, cr + .14)], [.030, .020], c_('e0b49a'), 10, 10), 'urethra', 'urinary', 'hips', outline=.003)
    if 'reproduction' in S and sex == 'female':
        u = P(0, .46, low + .36); mk(lambda m: _pipe(m, [u + (0, -.08, .10), u, P(0, .52, low + .16)], [.115, .095, .045], c_('c8606c'), 20, 26, .75), 'uterus', 'reproduction', 'hips', soft=(4.5, .02)); mk(lambda m: _pipe(m, [P(0, .52, low + .17), P(0, .50, cr + .12)], [.045, .036], c_('d08088'), 14, 14, .55), 'birth canal', 'reproduction', 'hips', outline=.003)
        for s, n in ((1, '.L'), (-1, '.R')): mk(lambda m: (_pipe(m, [u + (s * .08, -.06, .15), P(s * .30, .46, low + .56), P(s * .46, .52, low + .50), P(s * .42, .54, low + .40)], [.020, .016, .022, .045], c_('dc8c90'), 10, 26)), 'fallopian tube' + n, 'reproduction', 'hips', outline=.003); mk(lambda m: _blob(m, P(s * .36, .56, low + .40), (.058, .045, .042), c_('ecc8b0')), 'ovary' + n, 'reproduction', 'hips')
    if 'reproduction' in S and sex == 'male': mk(lambda m: _blob(m, P(0, .34, low - .02), (.085, .07, .06), c_('c88078')), 'prostate', 'reproduction', 'hips'); [mk(lambda m: (_pipe(m, [P(s * .12, .44, low + .10), P(s * .05, .42, low + .01)], [.038, .018], c_('e0b890'), 10, 10), _pipe(m, [P(s * .30, .16, cr + .16), P(s * .34, .30, low + .26), P(s * .10, .42, low + .14)], .014, c_('e8d0b8'), 8, 26)), 'seminal vesicle and duct' + n, 'reproduction', 'hips', outline=.003) for s, n in ((1, '.L'), (-1, '.R'))]
    if 'glands' in S: mk(lambda m: [_blob(m, (s * .065, -.085, nk + .12), (.045, .035, .075), c_('c05a50'), k=14, n=10) for s in (1, -1)], 'thyroid', 'glands', 'neck')
    if 'blood' in S:
        ar, ve = c_('c2242a'), c_('3a5a9c'); hz_ = ch + (sh - ch) * .02; h0 = P(.10, .34, hz_)
        def heart(m): a = np.linspace(0, TAU, 32, endpoint=False); m.grid(np.array([np.stack([h0[0] + (.06 - .0) * (t - .2) + .175 * w * np.sin(a) * (1 + .12 * np.cos(2 * a) * (1 - t)), h0[1] - .04 * t - .135 * w * np.cos(a), np.full(32, h0[2] + .19 - .42 * t) + .03 * np.abs(np.sin(a)) * (1 - t)], 1) for t, w in zip(np.linspace(0, 1, 22), np.interp(np.linspace(0, 1, 22), (0, .12, .35, .7, .92, 1), (.35, .82, 1, .74, .34, .05)))]), c_('b0282c'))
        mk(heart, 'heart', 'blood', 'chest', soft=(5, .02), hollow='blood'); mk(lambda m: (_pipe(m, [h0 + (0, 0, .15), h0 + (-.03, .02, .32), h0 + (.06, .14, .36), P(.10, .72, hz_ + .15), P(.05, .72, dia), P(.04, .72, wa), P(.03, .70, hi + .18)], [.050, .055, .050, .042, .036, .034, .030], ar, 14, 70), [_pipe(m, [h0 + (0, .06, .36), (s * .08, .0, nk + .05), (s * .11, .0, L['chin'] + .10), (s * .18, hc[1], L['brow'])], [.026, .024, .020, .008], ar, 9, 34) for s in (1, -1)]), 'aorta', 'blood', 'auto', outline=.004)
        mk(lambda m: (_pipe(m, [P(-.10, .40, hz_ + .42), P(-.09, .42, hz_), P(-.07, .66, dia), P(-.05, .68, wa), P(-.03, .68, hi + .18)], [.040, .046, .042, .038, .032], ve, 14, 50), [_pipe(m, [P(-.10, .40, hz_ + .42), (s * .15, .03, nk + .05), (s * .17, .03, L['chin'] + .08)], [.030, .024, .014], ve, 9, 26) for s in (1, -1)]), 'great veins', 'blood', 'auto', outline=.004)
        for s, n in ((1, '.L'), (-1, '.R')):
            mir = np.array((s, 1, 1)); a, e, w = (J[k + '.L'][0] for k in ('upperarm', 'forearm', 'hand')); h, k, f = (J[k_ + '.L'][0] for k_ in ('thigh', 'shin', 'foot')); fi = np.array(FIG['fingers']['middle'][1])
            for cl, o_, nm in ((ar, -.035, 'arteries'), (ve, .045, 'veins')): o = np.array((o_, -.02, 0)); mk(lambda m: _pipe(m, np.array([P(.06, .42, sh - .08), a + o + (-.06, 0, -.04), (a + e) / 2 + o, e + o, w + o * .5, fi]) * mir, [.026, .024, .021, .018, .012, .004], cl, 9, 50), f'arm {nm}' + n, 'blood', 'auto', outline=.003); mk(lambda m: _pipe(m, np.array([P(.03, .70, hi + .20), h + o + (-.06, -.10, -.05), (h + k) / 2 + o, k + o + (0, .06, 0), (k + f) / 2 + o, f + o, f + (0, -.35, -.25)]) * mir, [.030, .028, .025, .020, .016, .012, .005], cl, 9, 60), f'leg {nm}' + n, 'blood', 'auto', outline=.003)
    for n in see_through: _clear_organ(n)
    report['inside'] = sorted(IN)
def _clear_organ(n):
    for k in [k for k in IN if k == n or k.startswith(n + '.')]:
        if 'glass' not in MATS: MATS['glass'] = _glass()
        IN[k]['o'].data.materials[0] = MATS['glass']; IN[k]['glass'] = 1
def fill(organ, level=.5, fluid=None, color=None):
    "Fluid in a hollow organ, 0 empty to 1 full. fluid: acid, bile, chyme, food, urine, water, blood, mucus, saliva, or a colour of your own. The organ becomes see-through."
    import bmesh
    ks = [k for k in IN if (k == organ or k.startswith(organ + '.') and k[-2:] in ('.L', '.R')) and IN[k]['hollow']]; _need(ks, f'{organ!r} cannot be filled; these can: {", ".join(sorted({re.sub(r"[.][LR]$", "", k) for k, d in IN.items() if d["hollow"]})) or "none yet, call inside() first"}'); lv = _num(level, .02, 1, 'level'); _need(fluid is None or fluid in FLUID, f'fluid is one of {", ".join(FLUID)}')
    for k in ks:
        _need('fluid in ' + k not in IN, f'{k} is filled already'); d = IN[k]; col = _col(color) if color else _col(FLUID[fluid or d['hollow']]); me = d['o'].data; b = bmesh.new(); b.from_mesh(me); b.normal_update(); th = .012 if np.ptp(d['V'], 0).min() < .25 else .02
        for v in b.verts: v.co = v.co - v.normal * th
        z = d['V'][:, 2]; zc = z.min() + th + (np.ptp(z) - 2 * th) * lv; r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, zc), plane_no=(0, 0, 1), clear_outer=True); ed = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if ed: bmesh.ops.holes_fill(b, edges=ed)
        b.verts.index_update(); m = M(); m.v = [tuple(v.co) for v in b.verts]; m.f = [tuple(v.index for v in f.verts) for f in b.faces]; Z = np.array(m.v)[:, 2]; m.c = [tuple(np.minimum(col * (1.35 if zc - q < .004 else 1.), 1)) for q in Z]; m.w = [1.] * len(m.v); b.free(); q = _in(m, 'fluid in ' + k, d['sys'], d['bone'], outline=.0); q.update(soft=d.get('soft'), top=zc, deep=max(float(zc - Z.min()), .05)); _clear_organ(k)
        if np.ptp(np.array(m.v)[:, 0]) < 1.1 and k not in ('small intestine', 'large intestine'): bn = 'fluid ' + k; top = np.array(m.v)[Z > zc - .03].mean(0); INB[bn] = dict(parent=d.get('soft') or d['bone'], at=top, hz=2.4, lim=0, slosh=1); q['slosh'] = bn
    report['filled'] = report.get('filled', []) + [f'{k}: {lv:.0%} {fluid or color or IN[k]["hollow"]}' for k in ks]

# ---------- bones and weights of what is inside
def inside_bones(ad):
    for b, d in INB.items():
        pa = d['parent']; pa = 'chest' if pa == 'auto' else pa; d['parent'] = pa; e = ad.edit_bones.new(b); e.head = d['at']; e.tail = d['at'] + np.array((0, 0, .12)); e.parent = ad.edit_bones[pa]
def inside_weights():
    ax = {k: (np.array(v[0], float), np.array(v[1], float)) for k, v in JOINTS.items()}
    for n, d in IN.items():
        V, o, b = d['V'], d['o'], d['bone']
        if b == 'body': W = {k: WB[:, i] for i, k in enumerate(names + list(SOFT))}
        elif b == 'auto':
            K = ['hips', 'spine', 'chest', 'neck', 'head'] if not n.endswith(('.L', '.R')) or 'ureter' in n else [k for k in JOINTS if k.endswith(n[-2:])] + ['hips', 'chest']; D = np.stack([np.linalg.norm(V - ax[k][0] - np.clip((V - ax[k][0]) @ (ax[k][1] - ax[k][0]) / ((ax[k][1] - ax[k][0]) @ (ax[k][1] - ax[k][0]) + 1e-9), 0, 1)[:, None] * (ax[k][1] - ax[k][0]), axis=1) * (1.6 if k in ('hips', 'chest') and n.endswith(('.L', '.R')) else 1) + .02 for k in K], 1)
            if n in ('spine', 'aorta', 'great veins', 'spinal cord and nerves', 'gullet', 'throat', 'windpipe') or 'ureter' in n: D = np.abs(V[:, 2:3] - np.array([[(ax[k][0][2] + ax[k][1][2]) / 2 for k in K]])) + .05
            w = (D.min(1)[:, None] / D) ** 5; w[w < .04] = 0; w /= w.sum(1)[:, None]; W = {k: w[:, i] for i, k in enumerate(K)}
        else: W = {d.get('soft') or b: np.ones(len(V))}
        if 'slosh' in d: w = np.clip((V[:, 2] - d['top'] + d['deep'] * .8) / (d['deep'] * .8), 0, 1); W = {k: x * (1 - w) for k, x in W.items()}; W[d['slosh']] = w
        for k, w in W.items():
            if np.max(w) <= 0: continue
            g = o.vertex_groups.new(name=k); r = np.round(np.broadcast_to(w, (len(V),)), 2); [g.add([int(i) for i in np.nonzero(r == x)[0]], float(x), 'REPLACE') for x in np.unique(r) if x > 0]
        md = o.modifiers.new('Rig', 'ARMATURE'); md.object = rig; o.modifiers.move(len(o.modifiers) - 1, 0)
def inside_motion(Q, P, R0, T, still=False):
    "Organs hang on soft springs; the surface of a fluid stays level under gravity and swings after every push."
    N = len(T); dt = 1 / (FPS * SUB); R = {}; out = []
    for b, d in INB.items():
        pa = d['parent']; Qp, Pp, R0p = R[pa] if pa in R else (Q[pa], P[pa], R0[pa]); at = Pp + _ap(Qp, d['at'] - R0p)
        if still or N < 3: R[b] = (Qp, at, d['at']); continue
        if 'slosh' in d:
            ac = _soft(np.gradient(np.gradient(at, dt, axis=0), dt, axis=0), .03); g = np.array((0, 0, GRAV)) + ac; w = TAU * d['hz'] * max(GRAV / G0, .05) ** .5; n = np.tile((0., 0., 1.), (N, 1)); v = np.zeros(3); x = np.array((0, 0, 1.))
            for i in range(N): t = g[i] / max(np.linalg.norm(g[i]), 6.); t = t if t[2] > .15 else np.array((t[0], t[1], .15)); v = v + dt * (w * w * (t - x) - 2 * .13 * w * v); x = x + dt * v; n[i] = x
            loc = np.einsum('Nji,Nj->Ni', Qp, _un(n)); tilt = np.degrees(np.arccos(np.clip(loc[:, 2], -1, 1))); f = np.minimum(1, 26 * np.tanh(tilt / 26) / np.maximum(tilt, 1e-6)); ax_ = _un(np.stack([-loc[:, 1], loc[:, 0], 0 * tilt], 1) + 1e-12); a_ = np.radians(tilt * f); K = np.zeros((N, 3, 3)); K[:, 0, 2], K[:, 2, 0], K[:, 1, 2], K[:, 2, 1] = ax_[:, 1], -ax_[:, 1], -ax_[:, 0], ax_[:, 0]; q = np.eye(3) + np.sin(a_)[:, None, None] * K + (1 - np.cos(a_))[:, None, None] * (K @ K); R[b] = (Qp @ q, at, d['at']); out.append((b, 'tilt', tilt * f))
        else:
            w = TAU * d['hz']; x = at[0].copy(); v = np.zeros(3); X = np.zeros((N, 3)); va = np.gradient(at, dt, axis=0)
            for i in range(N): v = v + dt * (-w * w * (x - at[i]) - 2 * .22 * w * (v - va[i]) + .5 * (np.array((0, 0, -GRAV)) + Qp[i] @ np.array((0, 0, G0)))); x = x + dt * v; X[i] = x
            X = X - at; m = np.linalg.norm(X, axis=1); X = X * (d['lim'] * np.tanh(m / d['lim']) / np.maximum(m, 1e-9))[:, None]; R[b] = (Qp, at + _soft(X, .015), d['at']); out.append((b, 'way', np.linalg.norm(X, axis=1)))
    if out:
        top = lambda k: sorted(((float(m.max()), b.partition(' ')[2]) for b, t, m in out if t == k), reverse=True)[:4]; report['inside_moves'] = ['organs give by up to: ' + ', '.join(f'{b} {m * 17:.1f} cm' for m, b in top('way'))] + (['fluids tilt by up to: ' + ', '.join(f'{b} {m:.0f} degrees' for m, b in top('tilt'))] if top('tilt') else [])
    return R

# ---------- pictures of it
IN_VIEWS = dict(inside=(0, None, 'muscles'), inside_side=(-90, None, 'muscles'), inside_back=(180, None, 'muscles'), skeleton=(-20, None, 'only skeleton'), muscles=(-20, None, 'only muscles'), cutaway=(0, 'half', 'muscles'), trunk_inside=(0, None, 'muscles skeleton'), head_inside=(-90, 'middle', 'muscles'))
def _shown(o, plane, way=-1):
    "A copy of a piece with everything on one side of the middle taken away."
    import bmesh
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); b = bmesh.new(); b.from_mesh(me); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(plane, 0, 0), plane_no=(way, 0, 0), clear_outer=True); b.to_mesh(me); b.free(); k = bpy.data.objects.new('cut', me); k.matrix_world = o.matrix_world; k.visible_shadow = False; C['Stage'].objects.link(k); return k
def show_inside(v):
    "Switches to an inside view; gives back the way out."
    ang, cut, rule = IN_VIEWS[v]; outer = [q['o'] for q in OBJ.values()] + [o for o in bpy.data.objects if o.name.startswith('in ')]; old = {o: o.hide_render for o in outer}; made = []
    for q in OBJ.values(): q['o'].hide_render = cut is None
    for n_, d in IN.items(): d['o'].hide_render = (d['sys'] != rule[5:] and (n_ != 'teeth and gums' or rule != 'only skeleton')) if rule.startswith('only') else d['sys'] in rule
    if cut:                                                                               # the half towards the viewer's left stays dressed, the other is open
        sg = 0. if cut == 'half' else .012
        for n, q in OBJ.items():
            if q['V'][:, 0].min() < sg - .02: made.append(_shown(q['o'], sg)) if q['V'][:, 0].max() > sg + .01 else None; q['o'].hide_render = True
        for d in IN.values():                                                             # and the inside only shows on the open side
            if not d['o'].hide_render: w_ = -1 if cut == 'middle' else 1; e_ = d['V'][:, 0] * -w_; made.append(_shown(d['o'], 0., w_)) if e_.max() > .01 else None; d['o'].hide_render = True
    def out_():
        for o, h in old.items(): o.hide_render = h
        for k in made: me = k.data; bpy.data.objects.remove(k); bpy.data.meshes.remove(me)
    return ang, out_
def inside_shot(v):
    if not IN: return
    pose(''); ang, back_ = show_inside(v); tr = (LAND['shoulder'] + LAND['crotch']) / 2
    try: shot(v, ang, '', 0, **(dict(c=(0, 0, LAND['eye'] - .05), wide=2.6, tall=2.6, px=320) if v == 'head_inside' else dict(c=(0, 0, tr), wide=3.6, tall=4.0, px=230) if v == 'trunk_inside' else {}))
    finally: back_()
API.update(inside=inside, fill=fill)
