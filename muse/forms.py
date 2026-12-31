# The sculpted forms: body, hands, feet, head and painted face. Run by build.py inside its own namespace.
# The shapes are the measured tables of the kit's Cerberus example (cerberus/body.py and head.py), made adjustable.
TAU = 2 * math.pi
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
sm = lambda x: float(ss(x))
pw = lambda v, p: np.sign(v) * np.abs(v) ** p
def tab(T, r_):
    "Smooth reading between the measured rows."
    r_ = np.atleast_1d(np.asarray(r_, float)); r = T[:, 0]; i = np.clip(np.searchsorted(r, r_, 'right') - 1, 0, len(r) - 2); h = (r[i + 1] - r[i])[:, None]; t = ((np.clip(r_, r[0], r[-1]) - r[i])[:, None]) / h
    d = np.gradient(T[:, 1:], r, axis=0); a, b, da, db = T[i, 1:], T[i + 1, 1:], d[i] * h, d[i + 1] * h; return (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * da + (3 * t ** 2 - 2 * t ** 3) * b + (t ** 3 - t ** 2) * db
# row (100 rows = 1 unit, from the top), half width, front, back
T_TORSO = np.array([(203, .235, -.17, .24), (212, .44, -.21, .33), (222, .56, -.27, .375), (240, .575, -.36, .375), (262, .565, -.435, .32), (285, .54, -.485, .235), (300, .515, -.505, .175), (312, .485, -.51, .125), (324, .452, -.505, .085), (336, .432, -.495, .06), (346, .436, -.49, .055), (356, .462, -.49, .075), (366, .508, -.495, .11), (377, .558, -.505, .155), (390, .612, -.515, .22), (405, .668, -.52, .29), (425, .738, -.515, .365), (450, .803, -.495, .42), (470, .842, -.475, .43), (485, .835, -.45, .41)])
# row, centre x, half width, front, back: a bare leg with knee, calf and ankle (the example's own leg was measured with its boots on)
T_LEG = np.array([(455, .435, .395, -.49, .42), (480, .438, .405, -.495, .42), (505, .455, .402, -.495, .405), (530, .468, .393, -.485, .378), (560, .468, .366, -.455, .335), (590, .458, .329, -.41, .292), (620, .448, .287, -.36, .258), (650, .441, .250, -.31, .232), (675, .438, .227, -.275, .218), (695, .438, .216, -.235, .228), (715, .446, .232, -.185, .285), (738, .456, .252, -.145, .352), (762, .458, .244, -.12, .358), (790, .454, .205, -.095, .308), (820, .450, .157, -.075, .238), (850, .452, .124, -.058, .19), (880, .456, .108, -.05, .165), (915, .46, .106, -.05, .165)])
# row, x, y, radius
T_ARM = np.array([(222, .62, .21, .140), (250, .672, .22, .146), (275, .725, .23, .138), (300, .785, .24, .130), (350, .925, .26, .121), (378, 1.00, .27, .117), (398, 1.08, .27, .124), (415, 1.15, .27, .123), (440, 1.245, .26, .108), (470, 1.36, .25, .088), (494, 1.43, .24, .078)])
LAND = {}                                            # landmarks: heights by name
BODY = {}                                            # the finished skin, from which clothes are cut
FIG = {}
def _h(v, what='height'):
    'A height: a number, or a landmark with or without a step: "waist", "knee+.3", "chin-.1".'
    if not isinstance(v, str): return float(v)
    import re; m = re.fullmatch(r'\s*([a-z_]+)\s*(?:([+-])\s*(\d*\.?\d+))?\s*', v); _need(m and m[1] in LAND, f'{what}={v!r}: use a number or one of {", ".join(LAND) or "(figure() comes first)"}, such as "waist" or "knee+.3"'); return LAND[m[1]] + (0 if not m[2] else float(m[3]) * (1 if m[2] == '+' else -1))

def _mesh_union(m, vox, it):
    "Overlapping shells become one smooth skin. Gives vertices, faces and for each vertex the nearest source vertex."
    from mathutils.kdtree import KDTree
    me = bpy.data.meshes.new('u'); me.from_pydata(m.v, [], m.f); me.update(); o = bpy.data.objects.new('u', me); sc.collection.objects.link(o)
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = vox; q = o.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = it
    k = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = np.empty(len(k.vertices) * 3); k.vertices.foreach_get('co', V); V = V.reshape(-1, 3); F = [tuple(p.vertices) for p in k.polygons]; bpy.data.objects.remove(o)
    kd = KDTree(len(m.v)); [kd.insert(v, i) for i, v in enumerate(m.v)]; kd.balance(); return V, F, np.array([kd.find(v)[1] for v in V])

def _limb(m, pts, rx, ry=None, s=1, k=20, n=30, ref=(1, 0, 0), col=(1, 1, 1)):
    P = crom(pts, n); X = np.maximum(crom(rx, n)[:, 0], .004); Y = X if ry is None else np.maximum(crom(ry, n)[:, 0], .004); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; a = np.linspace(0, TAU, k, endpoint=False); G = []
    for q, x, y, t in zip(P, X, Y, T): u = np.array(ref, float) - t * np.dot(ref, t); u /= np.linalg.norm(u); v = np.cross(t, u); G.append(q + np.outer(x * np.cos(a), u) + np.outer(y * np.sin(a), v))
    m.grid(np.array(G) * (s, 1, 1), col)
def _egg(m, c, r, s=1, n=16, k=24, col=(1, 1, 1)): a = np.linspace(0, TAU, k, endpoint=False); m.grid(np.array([np.stack([c[0] + r[0] * math.sin(t) * np.sin(a), c[1] - r[1] * math.sin(t) * np.cos(a), np.full(k, c[2] + r[2] * math.cos(t))], 1) for t in np.linspace(.02, math.pi - .02, n)]) * (s, 1, 1), col)

def figure(skin="f6d3b8", shoulder=.785, chest=.515, bust=.8, waist=.43, hip=.84, arm=.145, leg=.40, head=1.05, legs=5.45, heel=0, neck=1.0, seat=1.0):
    "A complete bare figure with head, hands, feet and skeleton. Half widths in units."
    for k, v, lo, hi in (('shoulder', shoulder, .6, 1.2), ('chest', chest, .4, .95), ('bust', bust, 0, 2.6), ('seat', seat, 0, 2.2), ('waist', waist, .32, .9), ('hip', hip, .5, 1.05), ('arm', arm, .10, .28), ('leg', leg, .24, .55), ('head', head, .85, 1.35), ('legs', legs, 4.6, 6), ('heel', heel, 0, .8), ('neck', neck, .7, 1.8)): _need(lo <= v <= hi, f'{k}={v} is outside {lo}..{hi}')
    c = _col(skin); sc_ = .39 * head; chin = 9.92 - 3.30 * sc_; nk = chin - .26; H = legs; az = .42 + heel; K = az + (H - az) * .475
    zt = lambda r: H + (468 - np.asarray(r, float)) / 265 * (nk - H)                                                                  # table row -> height, trunk and arms
    zl = lambda r: np.interp(np.asarray(r, float), [400, 468, 690, 888, 915], [H + 68 * (H - K) / 222, H, K, az, az - .24])                            # and legs
    fa, fl = arm / .145, leg / .40; sx = (shoulder - arm) / .64
    wf = lambda r: np.interp(r, [203, 214, 240, 292, 312, 336, 360, 430, 485], [neck, sx, sx, chest / .515, (chest / .515 + waist / .43) / 2, waist / .43, (waist / .43 * .7 + hip / .84 * .3), hip / .84, hip / .84])
    df = lambda r: 1 + .55 * (wf(r) - 1)
    def torso(a, r, off=0): hw, f, b = tab(T_TORSO, r).T; mid, d = (f + b) / 2, (b - f) / 2 * df(r); return np.stack([(hw * wf(r) + off) * pw(np.sin(a), .92), mid - (d + off) * pw(np.cos(a), .92), zt(r)], -1)
    lx = hip / .84
    def legs_(a, r): cx, hw, f, b = tab(T_LEG, r).T; return np.stack([cx * lx + hw * fl * np.sin(a), (f + b) / 2 - (b - f) / 2 * fl * np.cos(a), zl(r)], -1)
    ax = lambda x: x + .64 * (sx - 1)
    A = T_ARM.copy(); A[:, 1] = ax(A[:, 1]); A[:, 3] *= fa
    m = M(); tag = []; ring = np.linspace(0, TAU, 48, endpoint=False)
    def part(n, f): k = len(m.v); f(); tag.extend([n] * (len(m.v) - k))
    part('Torso', lambda: m.grid([torso(ring, np.full(48, r)) for r in np.linspace(203, 466, 70)] + [(lambda g: (g - g.mean(0)) * (1 - .62 * (1 - math.cos(t)), 1 - .45 * (1 - math.cos(t)), 1) + g.mean(0) - (0, 0, .17 * math.sin(t)))(torso(ring, np.full(48, 466.))) for t in np.radians((18, 36, 54, 72, 88))], c))
    part('Neck', lambda: _limb(m, [(0, .06, zt(222)), (0, .03, zt(203)), (0, -.03, chin - .02), (0, -.045, chin + .20), (0, -.02, chin + .5)], np.array([.23, .185, .165, .155, .12]) * neck, np.array([.21, .185, .17, .155, .11]) * neck))
    yk = lambda r: float(np.interp(r, T_ARM[:, 0], A[:, 2])); hx = .44 * lx; sh = np.array((ax(.64), .22, zt(228))); el = np.array((ax(1.0), .27, zt(378))); wr = np.array((ax(1.43), .24, zt(494)))
    kn = np.array((.450 * lx, .02, K)); an = np.array((.46 * lx, .07, az))
    fy = np.array([.225, .17, .07, -.05, -.18, -.31, -.42, -.52, -.585]) + an[1] - .07; ramp = np.interp(fy, [an[1] - .40, an[1] + .04], [0, 1]) * heel; fb = .05 + ramp * np.array([1, 1, 1, 1, 1, 1, 0, 0, 0])
    fw = np.array([.04, .115, .130, .115, .125, .148, .148, .115, .04]) * (.8 + .2 * fl); fh = np.array([.05, .20, .30, .27, .20, .15, .115, .085, .03])
    for s, L in ((1, '.L'), (-1, '.R')):
        part('Leg' + L, lambda: m.grid(np.array([legs_(ring, np.full(48, r)) for r in np.linspace(455, 915, 96)]) * (s, 1, 1), c))
        part('Arm' + L, lambda: _limb(m, np.stack([A[:, 1], A[:, 2], zt(A[:, 0])], 1), A[:, 3], None, s, 24, 60))
        part('Arm' + L, lambda: _egg(m, (ax(.645), .21, float(zt(238))), (.152 * fa, .175 * fa, .20 * fa), s))
        part('Torso', lambda: _limb(m, [(.15, .08, zt(216)), (.40 * sx, .13, zt(224)), (ax(.61), .19, zt(231))], [.10, .115 * fa, .14 * fa], [.12, .14 * fa, .17 * fa], s, ref=(0, 1, 0)))
        part('Torso', lambda: _limb(m, [(.07, .07, zt(196)), (.22 * sx, .10, zt(210)), (.44 * sx, .15, zt(222))], [.10, .11, .09], [.10, .12, .10], s, ref=(0, 1, 0)))      # neck runs into the shoulder
        part('Torso', lambda: _egg(m, (.385 * lx, .10 + .09 * seat, float(zt(461))), (.37 * lx + .02 * seat, .30 + .08 * seat, .58 + .05 * seat), s))                                                                         # seat
        if bust > .02:
            R_ = (.185 + .115 * bust) * min(1, bust / .3); by = float(tab(T_TORSO, 276)[0, 1]) * float(df(276)) + .10 * (1 - .35 * bust); bx = max(.275 * chest / .515, R_ * .86)
            part('Torso', lambda: _egg(m, (bx, by, float(zt(281))), (R_, R_ * 1.02, R_ * .98), s)); part('Torso', lambda: _limb(m, [(bx * .88, by + .27, zt(226)), (bx * .95, by + .10, zt(252)), (bx, by, zt(276))], [R_ * .42, R_ * .72, R_ * .93], None, s))
        def foot():
            G = []; u = np.linspace(0, TAU, 24, endpoint=False); n = 34; Y, W, Hh, Bt = (crom(q, n)[:, 0] for q in (fy, fw, fh, fb))
            for y, w, h_, b_ in zip(Y, W, Hh, Bt): t = np.clip((an[1] - y) / .6, 0, 1); G.append(np.stack([(an[0] + .045 * t + max(w, .01) * pw(np.cos(u), .8)), np.full(24, y), b_ + max(h_, .02) / 2 * (1 + pw(np.sin(u), .75))], 1))
            m.grid(np.array(G) * (s, 1, 1), c)
        part('Foot' + L, foot)
    V, F, near = _mesh_union(m, .026, 6); E_ = np.array([(a, b) for f in F for a, b in zip(f, f[1:] + f[:1])]); cn = np.bincount(E_[:, 0], minlength=len(V))[:, None] + 1e-9; x_, z_ = np.abs(V[:, 0]), V[:, 2]; cr = float(zl(503)); tg_ = np.array([tag[i].split('.')[0] for i in near])
    def relax(V, w, n):
        for _ in range(n): q_ = np.zeros_like(V); np.add.at(q_, E_[:, 0], V[E_[:, 1]]); V = V + np.asarray(w, float)[:, None] * .6 * (q_ / cn - V)
        return V
    band_ = lambda v, a, b, e: ss((v - a + e) / e) * ss((b + e - v) / e)
    trunk = np.where(tg_ == 'Arm', 0., 1.)
    V = relax(V, trunk * band_(z_, cr - .10, H + .95, .45), 170)                                                                           # hip and crotch: one form
    V = relax(V, band_(x_, ax(.64) - .24, ax(.64) + .16, .16) * ss((z_ - float(zt(318))) / .3), 34)                                          # shoulder and armpit
    V = relax(V, trunk * band_(z_, float(zt(350)), float(zt(222)), .2) * (V[:, 1] < .1), 24)                                                # ribs under the bust
    V = relax(V, np.where(tg_ == "Leg", 1., 0.) * ss((z_ - az - .1) / .3), 60)
    V = relax(V, np.where(tg_ == 'Foot', .3, 1.), 14)                                                                                       # no ripples anywhere
    sh_ = ss((V[:, 2] - (nk + .03)) / .16) * (np.abs(V[:, 0]) < .5) * (1 - .35 * ss((V[:, 1] - .05) / .2)); k = M(); k.add(V, F, c * (1 - sh_[:, None] * np.array((.24, .42, .50)))); _finish(k, 'Body', 'skin', 'Clothes', 'auto', .012, False); OBJ['Body']['tags'] = [tag[i] for i in near]
    # relaxed hand of the example, scaled to this wrist
    W0 = np.array((-1.66, .24, 5.25)); MI = np.array((-1, 1, 1)); HK = .70 * (.75 + .25 * fa); hd = lambda p: wr + (np.array(p, float) - W0) * HK * MI; m = M()
    FT = dict(index=(((-1.80, -.02, 4.86), (-1.86, -.05, 4.68), (-1.78, -.06, 4.56), (-1.62, -.06, 4.52)), .062), middle=(((-1.84, .12, 4.85), (-1.92, .11, 4.62), (-1.85, .10, 4.47), (-1.72, .09, 4.39)), .063), ring=(((-1.83, .25, 4.88), (-1.92, .25, 4.64), (-1.95, .24, 4.47), (-1.94, .23, 4.33)), .060), little=(((-1.78, .37, 4.94), (-1.86, .39, 4.74), (-1.89, .38, 4.59), (-1.88, .36, 4.46)), .052), thumb=(((-1.58, .04, 5.08), (-1.50, -.10, 4.95), (-1.52, -.16, 4.80), (-1.585, -.18, 4.67)), .068))
    FIG['fingers'] = {k: [hd(p) for p in q] for k, (q, _) in FT.items()}
    aw = .088 * fa; _limb(m, [wr + (-.05, .01, .16), wr, hd((-1.735, .20, 5.06)), hd((-1.79, .175, 4.90)), hd((-1.82, .17, 4.80))], [aw * .82, aw * .97, .135, .155, .12], [aw * .82, aw * .94, .075, .072, .055], 1, 20, 24, (0, 1, 0))
    _limb(m, [hd((-1.68, .17, 5.16)), hd(FT['thumb'][0][0]), hd(FT['thumb'][0][1])], [.05, .07, .05], None, 1, 14, 12, (0, 1, 0))
    for q, r in FT.values(): r *= HK * .98; q = [hd(p) for p in q]; _limb(m, [q[0] + (wr - q[0]) * .25, *q], [r, r * 1.04, r * .96, r * .86, r * .5], None, 1, 14, 24, (0, 1, 0))
    HV_, HF, _n = _mesh_union(m, .013, 3); k = M(); k.add(HV_, HF, c); _finish(k, 'Hand', 'skin', 'Clothes', 'hand', .008, True)
    _head(c, sc_, chin)
    RINGS['Neck'] = np.array([np.stack([.19 * neck * np.cos(ring), .02 + .19 * neck * np.sin(ring), np.full(48, z)], 1) for z in np.linspace(chin + .05, nk - .05, 12)])
    mid = lambda t: H + (nk - H) * t
    skeleton(crown=(0, -.05, 9.92), chin=(0, -.02, chin + .05), neck=(0, .05, nk), chest=(0, -.10, zt(322)), hips=(0, -.03, H + .05), shoulder=sh, elbow=el, wrist=wr, fingertips=hd(FT['middle'][0][3]), hip=(hx, -.03, H), knee=kn, ankle=an, toe=(an[0] + .04, an[1] - .58, .08))
    E = lambda r: chin + (518 - r) / 108 * sc_
    LAND.update(crown=10.0, hairline=E(240), brow=E(337), eye=E(383), ear=E(395), nose=E(428), mouth=E(465), chin=chin, neck=nk, shoulder=float(zt(225)), chest=float(zt(275)), waist=float(zt(338)), belly=float(zt(375)), hip=H, crotch=float(zl(503)), thigh=float(zl(580)), knee=K, calf=float(zl(742)), shin=float(zl(800)), ankle=az, floor=0., elbow=float(el[2]), wrist=float(wr[2]))
    FIG.update(sc=sc_, chin=chin, sh=sh, el=el, wr=wr, kn=kn, an=an, heel=heel, zt=zt, zl=zl, hx=hx, foot=(fy, fw, fb), fl=fl)
    _skin()

def _skin():
    "Keeps the bare skin, and slices of it that skirts and capes hang from."
    me = OBJ['Body']['o'].data; me.update(); n = len(me.vertices); V = np.empty(n * 3); N = np.empty(n * 3); me.vertices.foreach_get('co', V); me.vertices.foreach_get('normal', N); V = V.reshape(-1, 3); N = N.reshape(-1, 3); T = np.array(OBJ['Body']['tags'])
    F = [tuple(p.vertices) for p in me.polygons]; BODY.update(V=V, N=N, F=F, tag=np.array([t.split('.')[0] for t in T]), side=np.where(V[:, 0] >= 0, 1, -1), cover=np.zeros(n))
    a = np.linspace(0, TAU, 72, endpoint=False); keep = {k: [f for f in F if all(BODY['tag'][i] in w for i in f)] for k, w in (('Torso', ('Torso', 'Leg')),)}; tr = BVHTree.FromPolygons([Vector(v) for v in V], keep['Torso']); R = []
    for z in np.linspace(LAND['neck'] - .05, LAND['crotch'] + .1, 60):
        y0 = float(np.interp(z, [LAND['hip'], LAND['waist'], LAND['shoulder']], [-.05, -.30, .05])); g = []
        for t in a:
            d = Vector((math.sin(t), -math.cos(t), 0)); h = tr.ray_cast(Vector((0, y0, z)) + d * 3, -d)[0]; g.append(h[:] if h else None)
        ok = [i for i, q in enumerate(g) if q]
        if len(ok) < 40: continue
        r = np.array([math.hypot(g[i][0], g[i][1] - y0) for i in ok]); r = np.interp(np.arange(72), ok, r, period=72)
        P = np.stack([r * np.sin(a), y0 - r * np.cos(a)], 1)                                                                        # cloth spans the hollows: outward hull
        best = r.copy()
        for i in range(72):
            for j in range(1, 15):
                p, q = P[(i - j) % 72], P[(i + j) % 72]; d = np.array((math.sin(a[i]), -math.cos(a[i]))); e = q - p; o = np.array((0, y0)); den = d[0] * e[1] - d[1] * e[0]
                if abs(den) > 1e-9: best[i] = max(best[i], ((p - o)[0] * e[1] - (p - o)[1] * e[0]) / den)
        R.append(np.stack([best * np.sin(a), y0 - best * np.cos(a), np.full(72, z)], 1))
    RINGS['Torso'] = np.array(R)

# ---------- head and face: the example's own builder (cerberus/head.py), which draws the face apart for front, 45 degrees and side and blends between them
MATS['face'] = toon('Face skin', 'ecbda6', flat('Line face', '5a2a26', True), lo=.05, hi=.11)
FACE = {}
def _swap(t, *E):
    for a, b in E:
        if a not in t: raise RuntimeError('cerberus/head.py has changed: ' + a[:60])
        t = t.replace(a, b)
    return t
def _head(c, s, chin, y=-.17):
    T = open(os.path.join(os.path.dirname(HERE), 'cerberus', 'head.py'), encoding='utf8').read(); a = T.index('SC=.39;'); b = T.index('VN=((1,'); e = T.index('PV=[]'); g = T.index('h,HV,_=FC[0]')
    H = {k: v for k, v in globals().items() if not k.startswith('__')}; H['add'] = lambda o, rule: o; off = np.array((0, y, chin)); FACE.clear(); FACE.update(H=H, eyes=None, mouth=None, code=T[e:g])
    A = _swap(T[a:b], ("(-.012,.02,-.79,-.70),(.01,.08,-.83,-.55),(.07,.20,-.87,-.35),(.17,.365,-.89,-.05),(.26,.485,-.90,.10),(.35,.59,-.91,.25)", "(-.012,.02,-.69,-.62),(.01,.08,-.735,-.50),(.07,.20,-.775,-.30),(.17,.365,-.815,-.03),(.26,.485,-.845,.12),(.35,.59,-.88,.26)"),
        ("lin('e9b99c')", "sk*np.array((.87,.71,.60))"), ("[lin(c) for c in('3d211b','6a3c33','965544','c47355','e39069','f6b188')]", "IC"), ("lin('fbf4ec'),lin('cbb5ae'),lin('21110e'),lin('150807')", "WHC,WHC*np.array((.60,.47,.45)),LAC,IC[0]*.35"), ("lin('4a261d')-c", "IC[1]-c"), ("lin('4a231c'),44", "BRC,44"), ("[.25,1.1,1.3,1.25,1.1,.8,.1]", "[v*BRT for v in(.25,1.1,1.3,1.25,1.1,.8,.1)]"),
        ("ms=[(95,466),(100,465.8),(105,465.4),(110,465)]", "mp=SMI(mp,0,22); mq=SMI(mq,67,17)"), ("[(-20,465.6),(-14,465.4),(-9,465),(0,465),(9,465),(14,465.4),(20,465.6)]", "SMI([(-20,465.6),(-14,465.4),(-9,465),(0,465),(9,465),(14,465.4),(20,465.6)],0,20)"),
        ("if v==0: stroke(lambda a,b,o:onview(0,1,a,b,o),mp,mw", "if v==0: LIP(stroke,lambda a,b,o:onview(0,1,a,b,o),mp,mw"), ("elif v==1: stroke(lambda a,b,o:onview(1,-1 if a<0", "elif v==1: LIP(stroke,lambda a,b,o:onview(1,-1 if a<0"), ("else: stroke(lambda a,b,o:onview(v,1,a,b,o),mq", "else: LIP(stroke,lambda a,b,o:onview(v,1,a,b,o),mq"), ("lin('6a342c'),42)", "MOC,42)"))
    exec(compile(A, 'head.py', 'exec'), H); H.update(SC=s, OFF=off, sk=c); exec(compile(T[b:e], 'head.py', 'exec'), H); FC = H['FC']; h, HV, _ = FC[0]
    pre = np.array(h.v); lv = lambda v: np.array(FC[v][0].v, float); H0 = lv(0); keys = [(n, lv(v)) for v, n in H['VN']] + [(n, H0 + H['soft'](lv(v), {2: 1, 3: -1}[v]) - lv(v)) for n, v in (('Turning from her right', 2), ('Turning from her left', 3))] + [('Nose waits', H0 + H['soft'](np.array(H['F8'][0].v, float), 0) - lv(1))]
    o = h.obj('Head', MATS['face'], 'Head', .0075); OBJ['Head'] = dict(o=o, bone='head', part=CUR['file']); o.visible_shadow = False; _keys(o, keys)
    o.data.normals_split_custom_set_from_vertices([Vector((p[0] / 1.25 ** 2, (p[1] - .05) / 1.5 ** 2, (p[2] - 1.35) / 2.3 ** 2)).normalized() for p in pre]); RINGS['Head'] = (pre.reshape(-1, 200, 3) * s + off)[::-1]; FIG['at'] = 1
def _keys(o, K):
    s, off = FIG_SC(); o.shape_key_add(name='Basis')
    for n, co in K: q = o.shape_key_add(name=n); q.data.foreach_set('co', (np.asarray(co, float) * s + off).ravel()); q.value = 0
def FIG_SC(): H = FACE['H']; return H['SC'], H['OFF']
_mixc = lambda a, b, t: a + (b - a) * t
def eyes(iris, size=1.0, height=1.0, lid=0, tilt=0, lash="21110e", brow=None, brow_tilt=0, brow_height=0, brow_thick=1.0, white="fbf4ec", **old):
    "Both eyes and brows, drawn for every angle. size: 1 as in the example. height: rounder above 1, narrower below. lid: 0 open to .6 half shut. tilt: outer corners up. brow_tilt: + stern (inner ends down), - sad."
    _need(FACE, 'figure() comes first'); _need(.7 <= size <= 1.4 and .6 <= height <= 1.5 and 0 <= lid <= .6 and abs(tilt) <= 1 and abs(brow_tilt) <= 1, 'size .7-1.4, height .6-1.5, lid 0-.6, tilt and brow_tilt -1 to 1'); FACE['eyes'] = dict(iris=_col(iris), size=size, height=height, lid=lid, tilt=tilt, lash=_col(lash), brow=_col(brow or lash), bt=brow_tilt, bh=brow_height, bk=brow_thick, white=_col(white))
def mouth(smile=0, width=1.0, color="6a342c", lips=None, open_=0, **old):
    "Mouth and nose, drawn for every angle. smile: -1 to 1. open_: 0 shut to 1 wide. lips: colour of a soft lip tint."
    _need(FACE, 'figure() comes first'); _need(abs(smile) <= 1 and 0 <= open_ <= 1 and .6 <= width <= 1.5, 'smile -1 to 1, open_ 0 to 1, width .6 to 1.5'); FACE['mouth'] = dict(smile=smile, width=width, color=_col(color), lips=_col(lips) if lips else None, open=open_)
def _shape_eye(E, e):
    "One drawn eye with this character's size, opening and slant."
    E = {k: list(v) if isinstance(v, list) else v for k, v in E.items()}; d = 1 if E['UT'][-1][0] > E['UT'][0][0] else -1; cx = E['PU'][0]; cy = (E['UP'][3][1] + E['LO'][-3][1]) / 2; k, h = e['size'], e['size'] * e['height']; top = min(b for _, b in E['UP']); low = max(b for _, b in E['LO']); L = e['lid'] * (low - top) * .9
    f = lambda x, r_, lid=0: (cx + (x - cx) * k, cy + (r_ + lid - cy) * h - e['tilt'] * (x - cx) * d * .20); W = max(abs(a - cx) for a, _ in E['UP']) * 1.25; up = lambda x: L * max(0, 1 - ((x - cx) / W) ** 2)
    for n in ('UT', 'LL', 'UP', 'CR'): E[n] = [f(a, b, up(a) * (.8 if n == 'CR' else 1)) for a, b in E[n]]
    for n in ('LO', 'CO', 'LD'): E[n] = [f(a, b) for a, b in E[n]]
    m = f(cx, top, L)[1] + 1.2; E['IR'] = [(max(f(cx, r_)[1], m + .01 * i), cx + (a - cx) * k, cx + (b - cx) * k) for i, (r_, a, b) in enumerate(E['IR'])]
    for n in ('PU', 'HI'): x, r_, a, b = E[n]; q = f(x, r_, L * (.35 if n == 'PU' else .8)); E[n] = (q[0], q[1], a * k * (1.25 if n == 'HI' else 1), b * h * (1.15 if n == 'HI' else 1))
    c0 = E['BR'][3][0]; E['BR'] = [(a, b - (h - 1) * 14 - e['bh'] * 30 + e['bt'] * (c0 - a) * d * .22) for a, b in E['BR']]; return E
def finish_face():
    "Draws eyes, brows, nose and mouth for all views, once both commands have spoken."
    if not FACE or not (FACE['eyes'] or FACE['mouth']): return
    H = FACE['H']; e = FACE['eyes'] or dict(iris=_col('7a5a40'), size=1, height=1, lid=0, tilt=0, lash=_col('21110e'), brow=_col('4a231c'), bt=0, bh=0, bk=1, white=_col('fbf4ec')); q = FACE['mouth'] or dict(smile=0, width=1, color=_col('6a342c'), lips=None, open=0); ic = e['iris']; one = np.ones(3)
    H.update(IC=[ic * .10, ic * .26, ic * .55, ic * .95, np.minimum(_mixc(ic * 1.2, one, .10), 1), np.minimum(_mixc(ic * 1.4, one, .28), 1)], WHC=e['white'], LAC=e['lash'], BRC=e['brow'], BRT=e['bk'], MOC=q['color'])
    H['SMI'] = lambda P, c, w: [(c + (a - c) * q['width'], b - q['smile'] * 5.5 * min(1.2, ((a - c) / w) ** 2)) for a, b in P]
    def LIP(stroke, put, P, w, off, col, n):
        o = q['open']; l = q['lips']; B = [.02, .55, .95, 1., .95, .55, .02]; X = [(P[3][0] + (a - P[3][0]) * .74, b) for a, b in P]
        if l is not None: stroke(put, [(a, b - 1.7) for a, b in X], [v * 1.5 for v in B], .022, l * .92, n); stroke(put, [(a, b + 2.6 + o * 13) for a, b in X], [v * 2.4 for v in B], .022, l, n)
        if o > .03: stroke(put, [(a, b + o * 6.5) for a, b in X], [v * o * 7 for v in B], .025, col * .45, n)
        stroke(put, P, w, off, col, n)
    H['LIP'] = LIP
    for n in ('FRONT_', 'NEAR_', 'FAR_', 'SIDE_E', 'MID_'): H.setdefault('_0' + n, H[n]); H[n] = _shape_eye(H['_0' + n], e)
    exec(compile(FACE['code'][:FACE['code'].index('def viewkeys')], 'head.py', 'exec'), H); PV, PM = H['PV'], H['PM']; P = H['P']; o = P.obj('Face paint', MATS['plain'], 'Face', 0, fix=False); o.visible_shadow = False
    _keys(o, [(n, PV[v]) for v, n in H['VN']] + [(n, PV[0] + PM[v] - PV[v]) for n, v in (('Turning from her right', 2), ('Turning from her left', 3))] + [('Nose waits', H['N8'])]); OBJ['Eyes and mouth'] = dict(o=o, bone='head', part='20_face.py')
_W = {}; exec(compile(open(os.path.join(os.path.dirname(HERE), 'cerberus', 'facing.py'), encoding='utf8').read().split('def facing')[0], 'facing.py', 'exec'), _W)
def turn_face(deg):
    "Sets the face to the camera: deg from her nose, + her left."
    w = _W['weights']((deg + 180) % 360 - 180)
    for q in OBJ.values():
        k = q['o'].data.shape_keys
        if k:
            for i, n in _W['KEYS'].items():
                if n in k.key_blocks: k.key_blocks[n].value = w[i]
API.update(figure=figure, eyes=eyes, mouth=mouth)
