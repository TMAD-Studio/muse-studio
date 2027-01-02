# The realistic style. Run by build.py after the other commands, inside its namespace. realistic(...) in 10_body.py switches it on; without it nothing here is used.
# The figure is base/base.npz (see base/make_base.py), reshaped to the character's values. It hands over the same skin, landmarks and joints as figure(), so clothes, poses and physics work as always.
import bmesh
REAL = {}
_BASE = os.path.join(HERE, 'base')
_DY = -.28                                                                              # the base stands a little further back than the kit's figures
_REF = dict(shoulder=.89, chest=.62, bust=1.6, waist=.567, hip=.958, arm=.20, leg=.50, seat=1.5, neck=1.0, head=1.0)
_smooth = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def _base():
    if 'D' not in REAL: REAL['D'] = dict(np.load(os.path.join(_BASE, 'base.npz'))); REAL['I'] = json.load(open(os.path.join(_BASE, 'base.json'), encoding='utf8'))
    return REAL['D'], REAL['I']
def _pic(n, data=False):
    i = bpy.data.images.load(os.path.join(_BASE, 'tex', n), check_existing=True); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i

# ---------- materials
class _Net:
    "A short way to write a material."
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.N = s.m.node_tree.nodes; s.L = s.m.node_tree.links; s.N.clear(); s.b = s.N.new('ShaderNodeBsdfPrincipled'); s.o = s.N.new('ShaderNodeOutputMaterial'); s.L.new(s.b.outputs[0], s.o.inputs[0]); s.m['line_mat'] = LINE; s.uv = None
    def put(s, k, v):
        i = s.b.inputs[k] if isinstance(k, str) else k
        if hasattr(v, 'is_output'): s.L.new(v, i)
        else: i.default_value = (*v, 1) if np.ndim(v) and len(v) == 3 and len(i.default_value) == 4 else v
    def tex(s, n, data=False, out='Color'):
        if s.uv is None: s.uv = s.N.new('ShaderNodeUVMap'); s.uv.uv_map = 'UVMap'
        t = s.N.new('ShaderNodeTexImage'); t.image = _pic(n, data); s.L.new(s.uv.outputs[0], t.inputs[0]); return t.outputs[out]
    def mix(s, a, b, f, kind='MIX'): x = s.N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind; [s.put(x.inputs[k], v) for k, v in ((0, f), (6, a), (7, b))]; return x.outputs[2]
    def math(s, op, a, b=0.): x = s.N.new('ShaderNodeMath'); x.operation = op; s.put(x.inputs[0], a); s.put(x.inputs[1], b); return x.outputs[0]
    def span(s, v, a, b, c, d): x = s.N.new('ShaderNodeMapRange'); [s.put(x.inputs[i], q) for i, q in enumerate((v, a, b, c, d))]; return x.outputs[0]
    def attr(s, n, out='Color'): x = s.N.new('ShaderNodeAttribute'); x.attribute_name = n; return x.outputs[out]
    def sep(s, c): x = s.N.new('ShaderNodeSeparateColor'); s.put(x.inputs[0], c); return x.outputs
    def noise(s, scale, detail=3, stretch=(1, 1, 1), kind='ShaderNodeTexNoise'): v = s.attr('rest', 'Vector'); p = s.N.new('ShaderNodeMapping'); p.inputs['Scale'].default_value = stretch; s.L.new(v, p.inputs[0]); t = s.N.new(kind); t.inputs['Scale'].default_value = scale; s.L.new(p.outputs[0], t.inputs['Vector']); (('Detail' in t.inputs) and s.put(t.inputs['Detail'], detail)); return t.outputs[0]
    def bump(s, h, strength, dist, normal=None): x = s.N.new('ShaderNodeBump'); s.put(x.inputs['Strength'], strength); s.put(x.inputs['Distance'], dist); s.L.new(h, x.inputs['Height']); (normal is not None) and s.L.new(normal, x.inputs['Normal']); s.put('Normal', x.outputs[0]); return x.outputs[0]
    def nmap(s, n, strength=1.): x = s.N.new('ShaderNodeNormalMap'); x.uv_map = 'UVMap'; s.L.new(s.tex(n, True), x.inputs['Color']); s.put(x.inputs['Strength'], strength); return x.outputs[0]
def _skinmat(name, pic, mean, c, head=False):
    "The painted skin in this character's colour, with light going softly into it."
    n = _Net(name); t = n.mix(n.tex(pic + '_color.jpg'), tuple(np.minimum(c / mean, 8)), 1., 'MULTIPLY'); plain = n.attr('Plain', 'Fac'); t = n.mix(t, tuple(c), plain); r = n.math('MULTIPLY', n.sep(n.tex(pic + '_rough.jpg', True))[0], REAL['rough'])
    if head:
        q = n.sep(n.tex('head_masks.png', True)); al = n.tex('head_masks.png', True, 'Alpha'); REAL['headnet'] = (n, t, q, al)
    n.put('Base Color', t); n.put('Roughness', n.span(n.math('MAXIMUM', r, .28), 0, 1, 0, 1)); n.put('Subsurface Weight', 1.); n.put('Subsurface Radius', (1., .32, .18)); n.put('Subsurface Scale', .055); n.put('Specular IOR Level', .42); a = n.nmap(pic + '_normal.jpg', n.span(plain, 0, 1, .9, 0)); n.bump(n.noise(95, 2), .05, .02, a); return n.m
def _cloths():
    "What clothes, leather and metal are made of. The colour is the garment's own."
    def make(name, rough, metal=0., grain=None, sheen=0., coat=0., spec=.5, wear=.12):
        n = _Net(name); c = n.attr('Col'); v = n.span(n.noise(5, 5), .3, .7, 1 - wear, 1 + wear * .5); n.put('Base Color', n.mix(c, n.N.new('ShaderNodeCombineColor').outputs[0], 1., 'MULTIPLY')); k = n.N[-1]; k = next(x for x in n.N if x.type == 'COMBINE_COLOR'); [n.L.new(v, k.inputs[i]) for i in range(3)]; n.put('Metallic', metal); n.put('Roughness', n.math('ADD', rough, n.span(n.noise(9, 6), .3, .7, -.09, .09))); n.put('Specular IOR Level', spec); n.put('Sheen Weight', sheen); n.put('Sheen Roughness', .4); n.put('Coat Weight', coat); n.put('Coat Roughness', .22)
        if grain == 'weave': cr = n.bump(n.noise(3.2, 4, (1.3, 1.3, .6)), .15, .03); w = [n.noise(260, 0, s_, 'ShaderNodeTexNoise') for s_ in ((1, 1, .12), (.12, .12, 1))]; n.bump(n.math('ADD', *w), .16, .006, cr)
        elif grain == 'crease': n.bump(n.noise(7, 6, (1, 1, .45)), .35, .05)
        elif grain == 'hide': n.bump(n.noise(85, 0, (1, 1, 1), 'ShaderNodeTexVoronoi'), .13, .006, n.bump(n.noise(4, 5), .22, .03))
        elif grain == 'brushed': n.bump(n.noise(40, 4), .07, .01)
        elif grain == 'fine': n.bump(n.noise(150, 2), .15, .008)
        return n.m
    MATS.update(cloth=make('Real cloth', .82, grain='weave', sheen=.35, spec=.25), silk=make('Real silk', .34, grain='fine', sheen=.25, coat=.15, wear=.05), leather=make('Real leather', .42, grain='hide', coat=.12, wear=.22), suede=make('Real suede', .9, grain='fine', sheen=.6, spec=.2), silver=make('Real silver', .24, 1., 'brushed'), gold=make('Real gold', .22, 1., 'brushed'), fur=make('Real fur', .75, grain='fine', sheen=.5), gem=make('Real gem', .06, 0., coat=1., spec=.8, wear=.05)); MATS['metal'] = MATS['silver']; MATS['plain'] = make('Real paint', .6, wear=0.); s = _Net('Real horn'); s.put('Base Color', s.attr('Col')); s.put('Roughness', .5); s.put('Subsurface Weight', .3); s.put('Subsurface Scale', .05); MATS['skin'] = s.m
def _hairstuff(name, c, tip=None):
    "Fine painted strands on see-through strips. Solid parts (no strip) take a deep tone of the same colour."
    n = _Net(name); q = n.sep(n.tex('hair.png', True)); al = n.tex('hair.png', True, 'Alpha'); f = n.sep(n.attr('Col')); card = n.math('GREATER_THAN', f[2], 1.5); var = n.math('SUBTRACT', f[2], 2.); lum = float(c @ (.21, .72, .07)); lt = np.minimum(c * 1.55 + .012, 1); dk = c * (.42 if lum > .02 else .6); k = n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', q[0], .75), n.math('MULTIPLY', q[1], .45)), n.math('ADD', .72, n.math('MULTIPLY', var, .6))); col = n.mix(tuple(dk), tuple(lt), n.span(k, .12, .85, 0, 1)); run = n.sep(n.attr('Run'))[0]
    if tip is not None: col = n.mix(col, n.mix(tuple(tip * .5), tuple(np.minimum(tip * 1.4, 1)), n.span(k, .12, .85, 0, 1)), n.span(run, .45, .95, 0, 1))
    col = n.mix(col, tuple(dk * .8), n.span(run, 0., .16, .45, 0.)); n.put('Base Color', n.mix(tuple(c * .30), col, card)); n.put('Roughness', n.mix((.75,) * 3, (.47,) * 3, card)); n.put('Specular IOR Level', .20); n.put('Anisotropic', .75); n.put('Anisotropic Rotation', .25); n.put('Alpha', n.math('MAXIMUM', n.math('SUBTRACT', 1., card), n.span(al, .06, .62, 0, 1))); n.put('Normal', n.nmap('hair_normal.jpg', n.math('MULTIPLY', card, .7))); n.m.surface_render_method = 'DITHERED'; n.m.use_transparent_shadow = True; return n.m
def _pbr(kind, look, tint=None, name=None):
    "Finished pieces with their own pictures; tint gives them another colour."
    n = _Net(name or 'Real ' + kind); p = look.lower(); has = Image_alpha(p); c = n.tex(p + '_color.png'); q = n.sep(n.tex(p + '_mra.jpg', True))
    if tint is not None:
        h = n.N.new('ShaderNodeRGBToBW'); n.L.new(c, h.inputs[0]); g = n.span(h.outputs[0], 0, .28, .12, 1.25); k = n.N.new('ShaderNodeCombineColor'); [n.L.new(g, k.inputs[i]) for i in range(3)]; c = n.mix(n.mix(k.outputs[0], tuple(tint), 1., 'MULTIPLY'), c, n.span(q[0], .4, .7, 0, 1))
    n.put('Base Color', c); n.put('Metallic', q[0]); n.put('Roughness', n.math('MAXIMUM', q[1], .16)); n.put('Normal', n.nmap(p + '_normal.jpg'));
    if has: n.put('Alpha', n.tex(p + '_color.png', out='Alpha')); n.m.surface_render_method = 'DITHERED'
    return n.m
def Image_alpha(p): return bpy.data.images.load(os.path.join(_BASE, 'tex', p + '_color.png'), check_existing=True).channels == 4

# ---------- the reshaping, the same for skin, hands, head and finished pieces
def _shape(v):
    "Gives a function that moves points (with their bone weights) from the base to this figure, and the joints and landmarks that go with it."
    D, I = _base(); BN = I['bones']; J = {k: np.array(p) for k, p in I['joints'].items()}; ix = {n: i for i, n in enumerate(BN)}; col = lambda W, *n: sum(W[:, ix[k]] for k in n); H0, N0 = 5.77, 8.53; H = v['legs'] + .32; hk = v['head']; crown = 9.95; nk = crown - (10.0 - N0) * hk; lift = v['heel']; az0, bz0 = J['foot_l'][2], J['ball_l'][2]
    drop = lambda e: math.radians(np.interp(lift, [0, .5], [34, 0]))                                       # flat soles without heels
    def feet(V, W):
        V = V.copy()
        for e, s in (('.L', '_l'), ('.R', '_r')):
            A, B = J['foot' + s], J['ball' + s]; a = drop(e); c, s_ = math.cos(a), math.sin(a); R = np.array(((1, 0, 0), (0, c, s_), (0, -s_, c))).T if False else np.array(((1, 0, 0), (0, c, -s_), (0, s_, c))); R = R.T; wf, wb = W[:, ix['foot' + e]][:, None], W[:, ix['ball' + e]][:, None]; f = (V - A) @ R.T + A; B2 = (B - A) @ R.T + A; b = V - B + B2; V = V * (1 - wf - wb) + f * wf + b * wb
        return V
    allV, allW = D['body/V'].astype(float), D['body/W'].astype(float); low = feet(allV, allW)[:, 2].min(); r = {k: v[k] / _REF[k] for k in ('shoulder', 'chest', 'waist', 'hip', 'arm', 'leg')}; sho = (v['shoulder'] - v['arm']) / (_REF['shoulder'] - _REF['arm']); Z = [5.3, 5.8, 6.3, 6.85, 7.25, 7.8, 8.3, 8.6]; X = [r['hip'], r['hip'], r['hip'] * .8 + r['waist'] * .2, r['waist'], r['chest'], r['chest'] * .7 + sho * .3, sho, v['neck']]
    from_z = lambda z: np.where(z > H0, H + (z - H0) * (nk - H) / (N0 - H0), low * 0 + (z - low) * H / (H0 - low)); fw = lambda z: np.interp(z, Z, X); fd = lambda z: 1 + .6 * (fw(z) - 1); mid = lambda z: np.interp(z, [5.4, 6.3, 6.85, 7.4, 8.3, 8.6], [.34, .22, .10, .08, .30, .34]); kb = max(.10, (v['bust'] / _REF['bust']) ** .75) if v['bust'] > .02 else .06; fl_ = float(_smooth(np.clip(1 - v['bust'] / .8, 0, 1))); kb = kb * (1 - fl_) + fl_; ks = (max(v['seat'], .05) / _REF['seat']) ** .6
    def soft(V):
        "Bust and seat grow or shrink from the ribs and the hips."
        V = V.copy()
        for s in (1, -1):
            C_ = np.array((s * .43, -.12, 7.66)); d = np.linalg.norm((V - C_) / (.50, .75, .58), axis=1); w = (1 - _smooth((d - .55) / .60)) * _smooth((-V[:, 1] + .02) / .25) * _smooth((V[:, 0] * s + .03) / .10); k = kb; Q = np.stack([C_[0] + (V[:, 0] - C_[0]) * (1 + (min(k, 1.6) - 1) * .75), np.where(V[:, 1] < -.36, -.36 + (V[:, 1] + .36) * k, V[:, 1]), C_[2] + (V[:, 2] - C_[2]) * (1 + (k - 1) * (.6 if k > 1 else .25))], 1); V = V + (Q - V) * w[:, None]
            C_ = np.array((s * .42, .42, 5.85)); d = np.linalg.norm((V - C_) / (.62, .85, .80), axis=1); w = (1 - _smooth((d - .45) / .70)) * _smooth((V[:, 1] - .30) / .25); V[:, 1] += (V[:, 1] - .30) * (ks - 1) * w
        return V
    def T(V): z = V[:, 2]; m = mid(z); return np.stack([V[:, 0] * fw(z), m + (V[:, 1] - m) * fd(z) + _DY, from_z(z)], 1)
    def axis(P, z): P = np.array(P); return np.interp(z, P[:, 2], P[:, 0]), np.interp(z, P[:, 2], P[:, 1])
    def Lg(V, s): z = V[:, 2]; cx, cy = axis([J['ball_l'] * (1, 0, 0) + (0, J['foot_l'][1], 0), J['foot_l'], J['calf_l'], J['thigh_l'] + (0, 0, 0)], z); return np.stack([s * cx * r['hip'] + (V[:, 0] - s * cx) * r['leg'], cy + (V[:, 1] - cy) * r['leg'] + _DY, from_z(z)], 1)
    S0 = J['upperarm_l'][None]; S1 = T(S0)[0]; dz = (nk - H) / (N0 - H0) * .5 + .5; ad = J['hand_l'] - S0[0]; ad /= np.linalg.norm(ad)
    def Ar(V, s, hand=False): q = V * (s, 1, 1) - S0[0]; t = q @ ad; p = q - t[:, None] * ad; g = r['arm'] if not hand else .75 + .25 * r['arm']; return (S1 + (t * dz)[:, None] * ad + p * g) * (s, 1, 1)
    N1 = np.array((0, J['neck'][1], N0)); Hd = lambda V: (V - N1) * hk + (0, J['neck'][1] + _DY, nk)
    def f(V, W):
        V = soft(feet(V, W)); out = T(V) * col(W, 'hips', 'spine', 'chest')[:, None] + Hd(V) * col(W, 'head')[:, None]; nw = col(W, 'neck')[:, None]; t = _smooth((V[:, 2] - 8.45) / .35)[:, None]; nq = Hd(V) * t + T(V) * (1 - t); nc = np.array((0, .22 + _DY, 0)); nq[:, :2] = nc[:2] + (nq[:, :2] - nc[:2]) * (1 + (v['neck'] - 1) * t); out += nq * nw
        for e, s in (('.L', 1), ('.R', -1)): out += Lg(V, s) * col(W, 'thigh' + e, 'shin' + e, 'foot' + e, 'ball' + e)[:, None] + Ar(V, s) * col(W, 'upperarm' + e, 'forearm' + e)[:, None] + Ar(V, s, True) * col(W, 'hand' + e)[:, None]
        return out
    one = lambda p, n: f(np.array(p, float)[None], np.eye(len(BN))[[ix[n]]])[0]; return dict(f=f, T=T, at=one, J=J, H=H, nk=nk, hz=lambda z: nk + (z - N0) * hk, tz=lambda z: float(from_z(np.array(float(z)))), hk=hk)

def _object(name, V, F, UV, mats, where='Clothes', mi=None, plain=None, normal=None, W=None, col=None, bone='auto', **k):
    "A mesh with its place in the pictures."
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(map(int, f)) for f in F]); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(UV, 'f4').ravel()); a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.broadcast_to((1, 1, 1) if col is None else col, (len(V), 3)), np.ones(len(V))].astype('f4').ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); [me.materials.append(m) for m in mats]
    if mi is not None: me.polygons.foreach_set('material_index', np.minimum(mi, len(mats) - 1).astype(int).tolist())
    if plain is not None: me.attributes.new('Plain', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(plain, 'f4'))
    me.update()
    if normal is not None: me.normals_split_custom_set_from_vertices(np.asarray(normal, float).tolist())
    o = bpy.data.objects.new(name, me); C[where].objects.link(o); _need(name not in OBJ, f'the name {name!r} is already used'); OBJ[name] = dict(o=o, bone=bone, part=CUR['file'], real=1, **k)
    if W is not None: OBJ[name]['wt'] = W
    return o
def _normals(V, F): n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); N = np.zeros_like(V); [np.add.at(N, F[:, i], n) for i in range(4)]; return N
def _flat_chest(D):
    "The base with a flat chest: the skin there drawn tight between collar bones, ribs and sides, with a little of the muscle left."
    V = D['body/V'].astype(float); F = D['body/F'].astype(int); w = np.zeros(len(V))
    for s in (1, -1): w = np.maximum(w, 1 - _smooth((np.linalg.norm((V - (s * .43, -.30, 7.66)) / (.52, .62, .62), axis=1) - .80) / .22))
    w *= _smooth((.02 - V[:, 1]) / .18); on = w > .02; t3 = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); t3 = t3[on[t3].any(1)]; a, b, cw = [], [], []
    for i in range(3): p, q, o = t3[:, i], t3[:, (i + 1) % 3], t3[:, (i + 2) % 3]; u, v = V[p] - V[o], V[q] - V[o]; c = np.clip((u * v).sum(1) / (np.linalg.norm(np.cross(u, v), axis=1) + 1e-12), .05, 20); a += [p, q]; b += [q, p]; cw += [c, c]      # weights after the real spacing, so that dense places stay open
    a, b, cw = (np.concatenate(x) for x in (a, b, cw)); k = on[a]; a, b, cw = a[k], b[k], cw[k]; n = np.bincount(a, cw, len(V)); P = V.copy()
    A = lambda X: (n * X - np.bincount(a, cw * (X * on)[b], len(V))) * on                                  # solved to the end: every point in the middle of its neighbours
    for i in range(3):
        rhs = np.bincount(a, cw * (V[:, i] * ~on)[b], len(V)) * on; x = V[:, i] * on; r = rhs - A(x); p = r.copy(); q = r @ r
        for _ in range(1500):
            Ap = A(p); al = q / (p @ Ap + 1e-30); x += al * p; r -= al * Ap; q2 = r @ r
            if q2 < 1e-9: break
            p = r + q2 / q * p; q = q2
        P[:, i] = np.where(on, x, V[:, i])
    t = BVHTree.FromPolygons(P.tolist(), F.tolist()); X, Z = np.arange(-1.1, 1.101, .025), np.arange(6.6, 8.7, .025); g = np.array([[(lambda h: h[1] if h else .3)(t.ray_cast((float(x), -3, float(z)), (0, 1, 0))[0]) for x in X] for z in Z]); e = np.exp(-.5 * (np.arange(-14, 15) * .025 / .11) ** 2); e /= e.sum()      # then one soft form over the whole front, without a rim
    for ax in (0, 1): g = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 14, 'edge'), e, 'valid'), ax, g)
    w2 = np.zeros(len(V))
    for s in (1, -1): w2 = np.maximum(w2, 1 - _smooth((np.linalg.norm((V - (s * .40, -.30, 7.66)) / (.62, .80, .82), axis=1) - .62) / .38))
    w2 *= _smooth((.0 - V[:, 1]) / .22); i, j = np.clip((P[:, 2] - Z[0]) / .025, 0, len(Z) - 1.01), np.clip((P[:, 0] - X[0]) / .025, 0, len(X) - 1.01); i0, j0 = i.astype(int), j.astype(int); fi, fj = i - i0, j - j0; y = (g[i0, j0] * (1 - fj) + g[i0, j0 + 1] * fj) * (1 - fi) + (g[i0 + 1, j0] * (1 - fj) + g[i0 + 1, j0 + 1] * fj) * fi; P[:, 1] += (y - P[:, 1]) * w2
    for s in (1, -1): d = np.linalg.norm((V - (s * .40, -.45, 7.85)) / (.40, 9, .34), axis=1); P[:, 1] -= .055 * (1 - _smooth(d)) * w2
    return P
def _halves(D):
    "Points on the body's open edges that lie half way between two points of the head or a hand."
    if 'half' in REAL: return REAL['half']
    from mathutils.kdtree import KDTree
    from collections import Counter
    rim = lambda F: sorted({i for e, n in Counter(tuple(sorted(e)) for f in F.tolist() for e in zip(f, f[1:] + f[:1])).items() if n == 1 for i in e}); B = D['body/V']; mine = rim(D['body/F']); out = []
    for n in ('head', 'hand.L', 'hand.R'):
        V = D[n + '/V']; R = rim(D[n + '/F']); kd = KDTree(len(R)); [kd.insert(V[i], i) for i in R]; kd.balance()
        for i in mine:
            (_, a, x), (_, b, y) = kd.find_n(B[i], 2)
            if x > 1e-4 and x < .06 and np.linalg.norm((V[a] + V[b]) / 2 - B[i]) < .012: out.append((i, a, b, n))
    REAL['half'] = out; return out
def _kitw(W): 
    "Weights of the base on the bones of the kit."
    BN = REAL['I']['bones']; Q = {n: W[:, i].copy() for i, n in enumerate(BN)}
    for e in ('.L', '.R'): Q['foot' + e] += Q.pop('ball' + e)
    return Q

def realistic(skin="e8bfa8", shoulder=.84, chest=.60, bust=1.2, waist=.54, hip=.90, arm=.185, leg=.47, head=1.0, legs=5.45, heel=0, neck=1.0, seat=1.2, gloss=1.0):
    "The realistic style: a complete figure with modelled face, hands and feet. The same values as figure()."
    for k, v, lo, hi in (('shoulder', shoulder, .65, 1.25), ('chest', chest, .45, .95), ('bust', bust, 0, 2.6), ('seat', seat, 0, 2.4), ('waist', waist, .38, .95), ('hip', hip, .6, 1.15), ('arm', arm, .13, .30), ('leg', leg, .34, .62), ('head', head, .9, 1.2), ('legs', legs, 4.8, 5.9), ('heel', heel, 0, .6), ('neck', neck, .8, 1.7), ('gloss', gloss, .3, 2)): _need(lo <= v <= hi, f'{k}={v} is outside {lo}..{hi}')
    D, I = _base(); v = dict(shoulder=shoulder, chest=chest, bust=bust, waist=waist, hip=hip, arm=arm, leg=leg, head=head, legs=legs, heel=heel, neck=neck, seat=seat); c = _col(skin) * (1.03, .93, .85); REAL.update(on=True, v=v, skin=c, rough=1.0 / gloss ** .5, G=_shape(v), face={}, eyes=None, mouth=None, hairs=[]); BUST[0] = float(bust); G = REAL['G']; _cloths(); sk = _skinmat('Real skin', 'body', np.array((.64, .32, .25)), c); hd = _skinmat('Real face', 'head', np.array((.64, .32, .25)), c, True)
    raw = {n: D[n + '/V'].astype(float) for n in ('body', 'hand.L', 'hand.R', 'head')}; flat_ = float(np.clip(1 - bust / .8, 0, 1))
    if flat_: raw['body'] = raw['body'] + (_flat_chest(D) - raw['body']) * _smooth(flat_)
    P = {n: G['f'](raw[n], D[n + '/W'].astype(float)) for n in ('body', 'hand.L', 'hand.R', 'head')}; N = {n: _normals(P[n], D[n + '/F']) for n in P}; half = _halves(D)
    for i, a, b, n in half: P['body'][i] = (P[n][a] + P[n][b]) / 2
    from mathutils.kdtree import KDTree                                                                # one skin: where pieces meet they share their shading
    al = np.concatenate(list(P.values())); an = np.concatenate(list(N.values())); own = np.concatenate([np.full(len(q), i) for i, q in enumerate(P.values())]); key = np.round(np.concatenate([D[n + '/V'] for n in P]), 4); u, inv = np.unique(key, axis=0, return_inverse=True); S_ = np.zeros((len(u), 3)); np.add.at(S_, inv.ravel(), an); an = S_[inv.ravel()]; an /= np.linalg.norm(an, axis=1)[:, None] + 1e-12; at = 0
    for n in P: N[n] = an[at:at + len(P[n])].copy(); at += len(P[n])
    for i, a, b, n in half: q = N[n][a] + N[n][b]; N['body'][i] = q / np.linalg.norm(q)
    W = D['body/W'].astype(float); BN = I['bones']; big = np.array(BN)[W.argmax(1)]; tag = [('Neck' if b == 'neck' else 'Torso' if b in ('hips', 'spine', 'chest', 'head') else 'Arm' + b[-2:] if b[:-2] in ('upperarm', 'forearm', 'hand') else 'Foot' + b[-2:] if b[:-2] in ('foot', 'ball') else 'Leg' + b[-2:]) for b in big]
    _object('Body', P['body'], D['body/F'], D['body/UV'], [sk], plain=D['body/plain'], normal=N['body'], W=_kitw(W), tags=tag)
    for e in ('.L', '.R'): _object('Hand' + e, P['hand' + e], D[f'hand{e}/F'], D[f'hand{e}/UV'], [sk], plain=D[f'hand{e}/plain'], normal=N['hand' + e], W=_kitw(D[f'hand{e}/W'].astype(float)), bone='hand' + e)
    REAL['head'] = dict(V=D['head/V'].astype(float), W=D['head/W'].astype(float)); _object('Head', P['head'], D['head/F'], D['head/UV'], [hd], 'Head', plain=D['head/plain'], normal=N['head'], W=_kitw(D['head/W'].astype(float)), bone='head')
    J = G['J']; at = G['at']; hz = G['hz']; tz = G['tz']; chin = hz(8.79); nk = G['nk']; sh, el, wr = at(J['upperarm_l'], 'upperarm.L'), at(J['lowerarm_l'], 'upperarm.L'), at(J['hand_l'], 'forearm.L'); feet = P['body'][[i for i, t in enumerate(tag) if t == 'Foot.L']]; kn = at(J['calf_l'], 'thigh.L'); an_ = at(J['foot_l'], 'shin.L'); hx = J['thigh_l'][0] * hip / _REF['hip']; fin = {k: [at(J[f'{a}_0{i}_l'], 'hand.L') for i in (1, 2, 3)] for k, a in (('index', 'index'), ('middle', 'middle'), ('ring', 'ring'), ('little', 'pinky'), ('thumb', 'thumb'))}; fin = {k: q + [q[2] + (q[2] - q[1]) * .9] for k, q in fin.items()}; ring = np.linspace(0, TAU, 48, endpoint=False)
    RINGS['Neck'] = np.array([np.stack([.24 * neck * np.cos(ring), -.05 + .25 * neck * np.sin(ring), np.full(48, z)], 1) for z in np.linspace(chin + .05, nk - .05, 12)])
    skeleton(crown=(0, -.10, 9.92), chin=at(J['head'], 'head'), neck=at(J['neck'], 'neck'), chest=(0, J['spine_02'][1] + _DY, tz(7.25)), hips=(0, J['pelvis'][1] + _DY, G['H'] + .20), shoulder=sh, elbow=el, wrist=wr, fingertips=fin['middle'][3], hip=(hx, J['thigh_l'][1] + _DY, G['H']), knee=kn, ankle=an_, toe=(an_[0] + .07, feet[:, 1].min() + .12, .08))
    H = G['H']; zt = lambda r_: H + (468 - np.asarray(r_, float)) / 265 * (nk - H); zl = lambda r_: np.interp(np.asarray(r_, float), [400, 468, 690, 888, 915], [H + 68 * (H - kn[2]) / 222, H, kn[2], an_[2], an_[2] - .24])
    LAND.update(crown=10.0, hairline=hz(9.76), brow=hz(9.46), eye=hz(9.34), ear=hz(9.27), nose=hz(9.13), mouth=hz(8.98), chin=chin, neck=nk, shoulder=tz(8.28), chest=tz(7.62), waist=tz(6.85), belly=tz(6.42), hip=tz(5.85), crotch=tz(5.40), thigh=tz(4.7), knee=float(kn[2]), calf=tz(2.6), shin=tz(1.75), ankle=float(an_[2]), floor=0., elbow=float(el[2]), wrist=float(wr[2]))
    y0, y1 = feet[:, 1].min(), feet[feet[:, 2] < an_[2]][:, 1].max(); Y = np.linspace(y1, y0, 9); FW = []; FB = []
    for y in Y: q = feet[np.abs(feet[:, 1] - y) < .07]; FW.append(np.ptp(q[:, 0]) / 2); FB.append(q[:, 2].min())
    FIG.update(sc=(10.0 - chin) / 3.30, chin=chin, sh=sh, el=el, wr=wr, kn=kn, an=an_, heel=heel, zt=zt, zl=zl, hx=hx, foot=(Y, np.array(FW), np.array(FB)), fl=leg / .40, fingers=fin); _skin()

# ---------- the face
def _near_eye(V, s): return 1 - _smooth((np.linalg.norm((V - (s * .174, -.36, 9.335)) / (.150, .22, .115), axis=1) - .55) / .75)
def _features(V, eye=None):
    "The face's own forms, in the space of the base. eye: 1 or -1 for what belongs to one eyeball and must stay round."
    f = REAL['face']; e = REAL['eyes'] or {}; V = V.copy(); g = lambda k: f.get(k, 1.) - 1.
    def zone(c, r_, soft_=.5): return 1 - _smooth((np.linalg.norm((V - np.array(c)) / np.array(r_), axis=1) - soft_) / (1 - soft_ + .35))
    front = _smooth((-V[:, 1] + .12) / .35)
    w = _smooth((9.16 - V[:, 2]) / .26) * _smooth((V[:, 2] - 8.62) / .16) * _smooth((.25 - V[:, 1]) / .35); V[:, 0] *= 1 + g('jaw') * .55 * w
    w = zone((0, -.36, 8.82), (.16, .22, .13)); V += np.stack([V[:, 0] * g('chin') * .35, 0 * w - g('chin') * .055, -g('chin') * .09 + 0 * w], 1) * w[:, None]
    for s in (1, -1): w = zone((s * .33, -.24, 9.16), (.17, .24, .17)); V += np.array((s * .06, -.05, 0)) * g('cheeks') * w[:, None]
    w = zone((0, -.46, 9.14), (.105, .17, .13)); V[:, 0] *= 1 + g('nose') * .55 * w; V[:, 1] -= (-.38 - V[:, 1]).clip(0) * -g('nose') * .45 * w; w = zone((0, -.44, 9.12), (.11, .15, .10)); V[:, 2] -= g('nose_length') * .11 * w
    w = zone((0, -.42, 8.975), (.15, .13, .085)); V[:, 2] = 8.975 + (V[:, 2] - 8.975) * (1 + g('lips') * .55 * w); V[:, 1] -= g('lips') * .035 * w
    m = REAL['mouth'] or {}; w = zone((0, -.38, 8.975), (.20, .20, .11)); V[:, 0] *= 1 + (m.get('width', 1.) - 1) * .8 * w
    if e:
        k = 1 + (e['size'] - 1) * .75
        for s in (1, -1):
            w = np.ones(len(V)) * (eye == s) if eye is not None else _near_eye(V, s); c = np.array((s * .174, -.27, 9.335)); V = V + ((V - c) * (k - 1)) * w[:, None]; V[:, 2] += e['tilt'] * (V[:, 0] * s - .174) * .32 * w * (eye is None); V[:, 0] += s * g('eye_distance') * .07 * (w if eye is None else w)
    w = zone((0, -.38, 9.50), (.40, .30, .13)); V[:, 1] -= g('brow_ridge') * .05 * w; return V
def face(jaw=1.0, chin=1.0, cheeks=1.0, nose=1.0, nose_length=1.0, lips=1.0, eye_distance=1.0, brow_ridge=1.0, makeup=None, makeup_strength=.7, blush=.5):
    "Realistic style only: what makes this face its own. 1 is the usual form, .6 less, 1.4 more. makeup: colour round the eyes, or None."
    _need(REAL.get('on'), 'face() belongs to the realistic style: 10_body.py must use realistic(...)'); q = dict(jaw=jaw, chin=chin, cheeks=cheeks, nose=nose, nose_length=nose_length, lips=lips, eye_distance=eye_distance, brow_ridge=brow_ridge)
    for k, x in q.items(): _need(.4 <= x <= 1.8, f'{k}={x} is outside .4 to 1.8')
    REAL['face'] = dict(q, makeup=_col(makeup) if makeup else None, mk=makeup_strength, blush=blush)
def _real_face():
    "Puts the values of eyes(), mouth() and face() into the head."
    D, I = _base(); G = REAL['G']; e = REAL['eyes'] or dict(iris=_col('6a5a40'), size=1, height=1, lid=0, tilt=0, lash=_col('1c1412'), brow=_col('3a2a22'), bt=0, bh=0, bk=1, white=_col('fbf4ec')); REAL['eyes'] = e; m = REAL['mouth'] or dict(smile=0, width=1, lips=None, open=0); REAL['mouth'] = m; f = REAL['face']
    V_ = {'eyesBlink': max(0, e['lid'] * 1.15) + max(0, 1 - e['height']) * .45, 'eyeWideLeft': max(0, e['height'] - 1) * 1.4, 'eyeWideRight': max(0, e['height'] - 1) * 1.4, 'browDownLeft': max(0, e['bt']) * .9 + max(0, -e['bh']) * .5, 'browDownRight': max(0, e['bt']) * .9 + max(0, -e['bh']) * .5, 'browInnerUp': max(0, -e['bt']) + max(0, e['bh']) * .5, 'browOuterUpLeft': max(0, e['bh']) * .7 + max(0, e['bt']) * .3, 'browOuterUpRight': max(0, e['bh']) * .7 + max(0, e['bt']) * .3, 'mouthSmile': max(0, m['smile']) * .85, 'mouthFrownLeft': max(0, -m['smile']), 'mouthFrownRight': max(0, -m['smile']), 'cheekSquintLeft': max(0, m['smile']) * .35, 'cheekSquintRight': max(0, m['smile']) * .35, 'JawOpen': m['open'] * .8}
    KEEP = {'eyesBlink': 'Blink', 'eyeBlinkLeft': 'Blink left', 'eyeBlinkRight': 'Blink right', 'mouthSmile': 'Smile', 'JawOpen': 'Mouth open', 'mouthFunnel': 'Mouth O', 'mouthPucker': 'Mouth U', 'mouthStretchLeft': 'Stretch left', 'mouthStretchRight': 'Stretch right', 'browInnerUp': 'Brows sad', 'browDownLeft': 'Brow stern left', 'browDownRight': 'Brow stern right', 'browOuterUpLeft': 'Brow up left', 'browOuterUpRight': 'Brow up right', 'eyeWideLeft': 'Eye wide left', 'eyeWideRight': 'Eye wide right', 'mouthFrownLeft': 'Frown left', 'mouthFrownRight': 'Frown right', 'cheekPuff': 'Cheeks puffed'}
    HV = REAL['head']['V']; HW = REAL['head']['W']; hw = np.zeros((1, HW.shape[1])); hw[0, I['bones'].index('head')] = 1
    def set_(n, V, W, eye=None):
        q = V.copy()
        for k, x in V_.items():
            d = D.get(f'{n}/K/{k}')
            if d is not None and x: q += d.astype(float) * min(x, 1.2)
        return G['f'](_features(q, eye), W), q
    P, raw_ = set_('head', HV, HW); o = OBJ['Head']['o']; me = o.data; me.vertices.foreach_set('co', P.ravel()); me.update(); body = OBJ['Body']['o'].data; n0 = np.empty(len(P) * 3); F = D['head/F']; N = _normals(P, F); from_ = REAL.setdefault('seam', None)
    old = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', old); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); on = np.zeros((len(P), 3)); on[vi] = old.reshape(-1, 3); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; w = _smooth((HV[:, 2] - 8.80) / .06)[:, None]; N = N * w + on * (1 - w); me.normals_split_custom_set_from_vertices(N.tolist())
    def keys_(o, n, V, W, P):
        o.shape_key_add(name='Basis')
        for k, t in KEEP.items():
            d = D.get(f'{n}/K/{k}')
            if d is None: continue
            q = G['f'](_features(V + d.astype(float)), W); s = o.shape_key_add(name=t); s.data.foreach_set('co', q.ravel()); s.value = 0
    keys_(o, 'head', raw_, HW, P); part = CUR['file']; CUR['file'] = '20_face.py'; ic = e['iris']
    def piece(n, name, mats, W=hw, col=None):
        L = D[n + '/L'].astype(int); I_ = D[n + '/I']; at = np.r_[0, np.cumsum(L)]; F = [I_[a:b] for a, b in zip(at, at[1:])]; V = D[n + '/V'].astype(float); W = np.repeat(W, len(V), 0)
        if n in ('eyes', 'cornea'): R = np.where(V[:, 0] > 0, 1, -1); q = np.zeros_like(V); raw = V; q0 = {s: set_('none', V, W, s)[0] for s in (1, -1)}; P = np.where((R > 0)[:, None], q0[1], q0[-1])
        else: P, raw = set_(n, V, W)
        ob = _object(name, P, F, D[n + '/U'], mats, 'Face', mi=D[n + '/M'], bone='head', col=col)
        if n == 'lashes': keys_(ob, n, raw, W, P)
        return ob
    n = _Net('Real eye'); q = n.tex('eye_color.jpg'); uv = n.N.new('ShaderNodeVectorMath'); uv.operation = 'DISTANCE'; n.L.new(n.uv.outputs[0], uv.inputs[0]); uv.inputs[1].default_value = (.5, .5, 0); dist = uv.outputs['Value']; h = n.N.new('ShaderNodeRGBToBW'); n.L.new(q, h.inputs[0]); inside = n.span(dist, .192, .206, 1, 0); g = n.span(h.outputs[0], .01, .30, .05, 1.5); k = n.N.new('ShaderNodeCombineColor'); [n.L.new(g, k.inputs[i]) for i in range(3)]; sat = np.minimum(ic * 1.5 + .02, 1); iris = n.mix(k.outputs[0], tuple(sat), 1., 'MULTIPLY'); white = n.mix(n.mix(q, tuple(e['white']), .55), (.78, .74, .72), .25); n.put('Base Color', n.mix(white, n.mix(iris, (.004, .004, .005), n.span(dist, .055, .068, 1, 0)), inside)); n.put('Roughness', .12); n.put('Coat Weight', 1.); n.put('Coat Roughness', .02); n.put('Subsurface Weight', .15); n.put('Subsurface Scale', .02); piece('eyes', 'Eyes and mouth', [n.m])
    g = _Net('Real eye gloss'); g.put('Base Color', (1, 1, 1)); g.put('Roughness', .03); g.put('Alpha', .10); g.put('Specular IOR Level', 1.); g.m.surface_render_method = 'BLENDED'; z = _Net('Real eye shade'); z.put('Base Color', (.05, .02, .02)); z.put('Alpha', z.math('MULTIPLY', z.tex('eye_shade.png', out='Alpha'), .75)); z.put('Roughness', .9); z.m.surface_render_method = 'BLENDED'; piece('cornea', 'Eye gloss', [g.m, z.m])
    l = _Net('Real lashes'); l.put('Base Color', tuple(e['lash'] * .6)); l.put('Roughness', .5); l.put('Alpha', l.tex('hair.png', True, 'Alpha')); l.m.surface_render_method = 'DITHERED'; piece('lashes', 'Eyelashes', [l.m]); CUR['file'] = part
    n, t, mk, al = REAL['headnet']; mix = n.mix; c = REAL['skin']; hair = REAL.get('scalp', c * .35); under = mix(t, tuple(c * (1.0, .94, .92)), n.math('MULTIPLY', mk[2], .80 if f.get('makeup') is None else .55))
    if f.get('makeup') is not None: under = mix(under, tuple(f['makeup']), n.math('MULTIPLY', mk[2], .75 * f['mk']))
    lip = m['lips'] if m.get('lips') is not None else c * np.array((.80, .50, .50)); col = mix(under, tuple(lip), n.math('MULTIPLY', mk[0], .82)); col = mix(col, tuple(e['brow'] * .8), n.math('MULTIPLY', n.math('MINIMUM', n.math('MULTIPLY', n.math('SUBTRACT', mk[1], .14), 1.35 * e['bk']), 1.), .92)); col = mix(col, tuple(hair), n.math('MULTIPLY', al, 1. if HAIR else 0.)); n.put('Base Color', col); r = n.b.inputs['Roughness'].links[0].from_socket; n.put('Roughness', mix(r, (.34,) * 3, n.math('MULTIPLY', mk[0], .8)))

# ---------- hair of strand strips
_CELLS = dict(full=[(.7005, .8105, .025, .465), (.8480, .9580, .025, .465)], mid=[(.7280, .8010, .505, .985), (.8680, .9400, .505, .985)], thin=[(.0450, .1100, .505, .985), (.1720, .2420, .505, .985)], few=[(.3260, .3680, .515, .975), (.4540, .4920, .515, .975), (.5350, .5790, .505, .970)])
class _Strips(M):
    def __init__(s): super().__init__(); s.uv = []; s.run = []
def _strip(m, P, N, w, g, kind='full', bow=.18, tone=0.):
    "One strip along points P with outward normals N and half widths w. u runs across, v from root to tip."
    n = len(P); u0, u1, v0, v1 = _CELLS[kind][g.integers(len(_CELLS[kind]))]; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; B = np.cross(T, N); B /= np.linalg.norm(B, axis=1)[:, None] + 1e-9; N = np.cross(B, T); k = 5; a = np.linspace(-1, 1, k); G = P[:, None] + B[:, None] * (a[None, :, None] * w[:, None, None]) - N[:, None] * ((a ** 2)[None, :, None] * w[:, None, None] * bow * 2); st = len(m.v); m.v += [tuple(x) for x in G.reshape(-1, 3)]; t = np.linspace(0, 1, n); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = d / d[-1]; flip = g.random() < .5
    U = u0 + (u1 - u0) * ((a if not flip else -a) + 1) / 2; m.uv += [(x, v1 + (v0 - v1) * y) for y in t for x in U]; m.run += [(y, 0, 0) for y in t for _ in U]; m.c += [(1, 1, 2.35 + tone)] * (n * k); m.w += [1.] * (n * k); m.f += [(st + i * k + j, st + i * k + j + 1, st + (i + 1) * k + j + 1, st + (i + 1) * k + j) for i in range(n - 1) for j in range(k - 1)]
def _skull_r():
    "The real skull, in the head units the hair is planned in."
    if 'skull' not in REAL:
        V = np.array([v.co for v in OBJ['Head']['o'].data.vertices]); s, o = FIG['sc'], _hoff(); q = (V - o) / s; T_ = BVHTree.FromPolygons([Vector(p) for p in q], [tuple(p.vertices) for p in OBJ['Head']['o'].data.polygons]); c = np.array((0, .42, 1.95)); A = np.radians(np.arange(0, 360, 6.)); E_ = np.radians(np.arange(-40, 91, 5.)); R = np.full((len(E_), len(A)), np.nan)
        for i, e in enumerate(E_):
            for j, a in enumerate(A):
                d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); h = T_.ray_cast(Vector(c) + d * 6, -d, 6)
                if h[0] is not None: R[i, j] = 6 - h[3]
        R = np.where(np.isfinite(R), R, np.nanmedian(R)); ear = [j for j, a in enumerate(np.degrees(A)) if 60 < a < 125 or 235 < a < 300]
        for i, e in enumerate(np.degrees(E_)):                                                          # without the ears
            if -30 < e < 22: R[i, ear] = np.minimum(R[i, ear], np.interp(ear, [ear[0] - 1, ear[len(ear) // 2 - 1] + 1, ear[len(ear) // 2] - 1, ear[-1] + 1], [R[i, ear[0] - 1], R[i, ear[len(ear) // 2 - 1] + 1], R[i, ear[len(ear) // 2] - 1], R[i, (ear[-1] + 1) % len(A)]]))
        REAL['skull'] = (c, R)
    return REAL['skull']
def _on_skull(p, lift=.03):
    "Hair is planned on the kit's round form; here it comes down onto the real skull. World units."
    s, o = FIG['sc'], _hoff(); c, R = _skull_r(); q = (np.asarray(p, float) - o) / s; d = q - c; l = np.linalg.norm(d, axis=-1) + 1e-9; e = np.degrees(np.arcsin(np.clip(d[..., 2] / l, -1, 1))); a = np.degrees(np.arctan2(d[..., 0], -d[..., 1])) % 360; i = np.clip((e + 40) / 5, 0, R.shape[0] - 1.001); j = a / 6; i0, j0 = i.astype(int), j.astype(int) % R.shape[1]; fi, fj = i - i0, j - np.floor(j); j1 = (j0 + 1) % R.shape[1]; r = (R[i0, j0] * (1 - fj) + R[i0, j1] * fj) * (1 - fi) + (R[i0 + 1, j0] * (1 - fj) + R[i0 + 1, j1] * fj) * fi; d2 = q - _CC; egg = 1 / np.linalg.norm(d2 / np.where(d2[..., 2:3] > 0, (1.40, 1.45, 1.46), (1.40, 1.45, 1.80)), axis=-1) * np.linalg.norm(d2, axis=-1); over = np.maximum(np.linalg.norm(d2, axis=-1) - egg, 0); want = r + lift / s + over; k = _smooth((e + 38) / 30); return o + s * (c + d / l[..., None] * (l + (want - l) * k)[..., None])
def _real_wisp(m, lines, P, w, thk, h, g, j=0, z0=2.40, nlines=2, amt=.8, dark=.45, root=0., nrm=None, n=60, k=26, ink=.35, center=None):
    "A lock becomes a bundle of thin strips."
    if not isinstance(m, _Strips): m.__class__ = _Strips; m.uv = [(0, 0)] * len(m.v); m.run = [(0, 0, 0)] * len(m.v)
    m.uv += [(0, 0)] * (len(m.v) - len(m.uv)); m.run += [(0, 0, 0)] * (len(m.v) - len(m.run)); P = crom(P, 22); W = np.maximum(crom(w, 22)[:, 0], .002); wide = float(W.max()); c0 = _hoff() + _CC * FIG['sc'] if center is None else np.array(center); tail_ = nrm is not None
    if not tail_: P = _on_skull(P); P = np.array([_clear(p, .035) for p in P]); P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
    N = P - (c0 if not tail_ else 0) if not tail_ else np.asarray(crom(nrm, 22) if np.ndim(nrm) == 2 else np.tile(nrm, (22, 1)), float)
    if not tail_: N[:, 2] *= np.where(P[:, 2] < c0[2], np.clip(1 - (c0[2] - P[:, 2]), .02, 1) * .3, 1)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; B = np.cross(T, N); t = np.linspace(0, 1, 22); body = np.maximum(W, wide * .55 * np.interp(t, [0, .1, 1], [.8, 1, .75])); many = 2 if wide < .03 else 5 if wide > .06 else 3
    for i in range(many):
        off = 0 if many < 3 else (i / (many - 1) - .5) * 1.5 * wide; up = g.uniform(-.012, .016) + .006 * (i % 2); fan = 1 + .35 * t; cut = 22 - int(g.uniform(0, 5)); Q = P + B * (off * fan)[:, None] + N * (up + .012 * np.sin(t * 3 + i))[:, None]; _strip(m, Q[:cut], N[:cut], body[:cut] * g.uniform(.65, 1.0) * (1.25 if i % 2 == 0 else .8), g, 'mid' if i < many * .6 else ('thin' if i % 2 else 'few'), tone=j * 2 + g.uniform(-.12, .12) - (.25 if amt == 0 else 0))
def _hairpiece(m, name, mirror=False, mat=None):
    made = []
    for L, s in ((('.L', 1), ('.R', -1)) if mirror else (('', 1),)):
        n = name + L; m.uv += [(0, 0)] * (len(m.v) - len(m.uv)); m.run += [(0, 0, 0)] * (len(m.v) - len(m.run)); F = [f if s > 0 else f[::-1] for f in m.f]; uv = np.array(m.uv, 'f4'); o = _object(n, np.array(m.v) * (s, 1, 1), F, np.concatenate([uv[list(f)] for f in F]), [mat or MATS['hair']], 'Hair', col=np.array(m.c, float), bone='head'); a = o.data.color_attributes.new('Run', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[np.array(m.run, 'f4'), np.ones(len(m.v))].astype('f4').ravel()); made.append(o)
    return made
_flat_place = _place
def _place(m, name, mat, bone='auto', at=None, mirror=False, outline=.007, where='Clothes', sharp=0, thick=0):
    if REAL.get('on') and mat == 'hair' and isinstance(m, _Strips): return _hairpiece(m, name, mirror)
    if REAL.get('on') and (name.endswith(' lines') and where == 'Hair' or not len(m.v)): return []
    return _flat_place(m, name, mat, bone, at, mirror, 0 if REAL.get('on') else outline, where, sharp, thick)
_flat_wisp = _wisp
def _wisp(m, lines, *a, **k): return (_real_wisp if REAL.get('on') else _flat_wisp)(m, lines, *a, **k)
_flat_hairmat = _hairmat
def _hairmat(h):
    if REAL.get('on'): MATS['hair'] = _hairstuff('Real hair ' + _hex(h['c']), h['c'], h.get('tip')); REAL['scalp'] = h['c'] * .5
    else: _flat_hairmat(h)
_flat_cap = hair_cap
def hair_cap(color, part=0, volume=1.0, shine=None, front='hairline', side='eye', back='chin', name='Hair', locks_=26, up=False):
    if not REAL.get('on'): return _flat_cap(color, part, volume, shine, front, side, back, name, locks_, up)
    "Realistic: strips combed from the parting over the skull, in three layers."
    _need('Head' in OBJ, 'realistic() comes first'); h = _hues(color, shine); h['tip'] = None; HAIR.update(h=h, vol=volume, part=part, name=name); _hairmat(h); g = _rg(name); s, o = FIG['sc'], _hoff(); F0, S0, B0 = _hu(front), _hu(side), _hu(back); ps = math.sin(math.radians(part)) * .55; m = _Strips(); c = _CC
    for ly, (step, lift, kind) in enumerate(((5, .012, 'full'), (6, .030, 'full'), (7, .045, 'mid'))):
        for a in np.arange(-180, 180, step) + ly * 2.3:
            aa = abs((a + 180) % 360 - 180); z1 = float(np.interp(aa, [0, 30, 48, 62, 82, 105, 135, 180], [F0, F0 - .05, F0 - .25, S0 + .25, S0, S0 - .2, B0 + .1, B0])); z1 -= g.uniform(0, .12) * (aa > 50); y0 = float(np.interp(aa, [0, 45, 90, 135, 180], [-.95, -.75, -.1, .7, .95])) if not up else -1.1; sd = math.copysign(1, math.sin(math.radians(a)) or 1); st = np.array((ps + sd * .02, y0, 0.)); st[2] = 1.46 * math.sqrt(max(.03, 1 - (st[0] / 1.4) ** 2 - ((st[1] - .3) / 1.45) ** 2)); e = _hp(a, max(z1, .0), 1.) - c; u, v = st, e; u = u / np.linalg.norm(u) if up else (u - (0, .0, 0)) / np.linalg.norm(u); v = v / np.linalg.norm(v); w_ = math.acos(np.clip(u @ v, -1, 1)); t = np.linspace(0, 1, 18)
            if not up and aa < 56:
                fr = c + 1.45 * _un(_hp(a, F0 + g.uniform(-.05, .05), 1.) - c); en = c + 1.45 * _un(_hp(sd * (72 + aa * .75), S0 + g.uniform(-.15, .1), 1.) - c); tp = c + 1.45 * _un(np.array((ps + sd * (.30 + aa * .008), -.55 + aa * .004, 1.))); q = np.array([c + 1.45 * _un((1 - x) ** 2 * (fr - c) + 2 * x * (1 - x) * (tp - c) + x * x * (en - c)) for x in t])
            elif up: q = np.array([c + 1.45 * _un((1 - x) ** 2 * v + 2 * x * (1 - x) * np.array((v[0] * .9, .35, .75)) + x * x * np.array((v[0] * .12, 1.0, .10))) for x in t])
            else: q = np.array([c + 1.45 * (math.sin((1 - x) * w_) * u + math.sin(x * w_) * v) / max(math.sin(w_), 1e-6) for x in t])
            Pw = q * s + o; Pw = _on_skull(Pw, lift + (volume - 1) * .10 + .035 * volume * _smooth((Pw[:, 2] - LAND['eye']) / .4)[:, None][:, 0]); N = Pw - (c * s + o); N /= np.linalg.norm(N, axis=1)[:, None]; r = max(.25, math.cos(math.radians(max(0, (aa - 180) * 0)))); _strip(m, Pw, N, np.interp(t, [0, .25, 1], [.055, .075, .085]) * (1.15 if kind == 'full' else .8), g, kind, .12, g.uniform(-.12, .12) - .15 * (ly == 0))
    _hairpiece(m, name); RINGS['Hair cap'] = np.array([[[0, 0, 9.]] * 4])
def hairstyle(kind='long', color="2a1c16", tip_color=None, front=True, name='Hair', width=1.0, length=1.0):
    "Realistic style only: a finished hairstyle, fitted to this head. kind: long (straight, over the back), ponytail (high). front: with the parted hair that frames the face. width, length: .8 to 1.3."
    _need(REAL.get('on'), 'hairstyle() belongs to the realistic style'); _need(kind in ('long', 'ponytail', 'front'), 'kind is long, ponytail or front'); h = _hues(color, None, tip_color); HAIR.update(h=h, vol=1., part=0, name=name); _hairmat(h); D, I = _base()
    for n, nm in ([('hair_front', name + ' front')] if front or kind == 'front' else []) + ([('hair_' + kind, name + ' ' + kind)] if kind != 'front' else []):
        V, F, U, mi = _loose(n); hw = np.zeros((len(V), len(I['bones']))); hw[:, I['bones'].index('head')] = 1; z = 9.3; V[:, 2] = np.where(V[:, 2] < z, z + (V[:, 2] - z) * length, V[:, 2]); V[:, 0] *= (1 + (width - 1) * _smooth((9.6 - V[:, 2]) / .6)) * (np.interp(V[:, 2], [3, 5.3, 6.5, 7.7, 8.6, 9.1], [.34, .36, .42, .60, .82, 1]) if kind == 'long' else 1); 
        if n == 'hair_long': V[:, 2] -= .85 * (1 - np.clip(np.abs(V[:, 0]) / .80, 0, 1) ** 2) * _smooth((7.6 - V[:, 2]) / 2.4)          # the ends in one soft line
        P = REAL['G']['f'](V, hw)
        keep = mi == 0; f = [q for q, k in zip(F, keep) if k]; uv = np.concatenate([q for q, k in zip(U, keep) if k]); rn = np.zeros((len(P), 3)); 
        for q, u in zip(F, U): rn[q, 0] = np.clip(1 - ((u[:, 1] - .025) / .44 if u[:, 1].mean() < .485 else (u[:, 1] - .505) / .48), 0, 1)
        ob = _object(nm, P, f, uv, [MATS['hair']], 'Hair', col=np.array((1, 1, 2.35)), bone='head', hangs='front' if n == 'hair_front' else 'back'); a = ob.data.color_attributes.new('Run', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[rn, np.ones(len(P))].astype('f4').ravel()); g = [q for q, k in zip(F, keep) if not k]
        if g: gu = np.concatenate([q for q, k in zip(U, keep) if not k]); _object(nm + ' tie', P, g, gu, [_pbr('tie', 'Cirlet')], 'Hair', bone='head')
def _hang():
    "Long hair lies outside the back (or the front) of everything that is worn."
    todo = [q for q in OBJ.values() if q.get('hangs')]
    if not todo: return
    T_ = []
    for n, q in OBJ.items():
        if n in ('Head', 'Eyes and mouth', 'Eye gloss', 'Eyelashes') or q['o'].name in C['Hair'].objects or not len(q['o'].data.polygons): continue
        me = q['o'].data; T_.append(BVHTree.FromPolygons([v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
    for q in todo:
        me = q['o'].data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); sg = 1 if q['hangs'] == 'back' else -1; dy = np.zeros(len(V)); low = np.nonzero(V[:, 2] < LAND['neck'] + .05)[0]; e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); a, b = np.r_[e.reshape(-1, 2), e.reshape(-1, 2)[:, ::-1]].T; n = np.bincount(a, minlength=len(V)) + 1e-9
        for i in low:
            x, y, z = V[i].tolist()
            for t in T_:
                h = t.ray_cast((x, 6 * sg, z), (0, -sg, 0), 12)
                if h[0] is not None: dy[i] = max(dy[i], (h[0][1] - y) * sg + .035)
        dy = np.minimum(dy, 1.6); own = dy.copy()
        for _ in range(60): dy = np.maximum(own, .3 * dy + .7 * np.bincount(a, dy[b], len(V)) / n) * _smooth((LAND['chin'] - V[:, 2]) / .25)
        V[:, 1] += sg * dy * 1.03; me.vertices.foreach_set('co', V.ravel()); me.update()
def _loose(n):
    D, _ = _base(); L = D[n + '/L'].astype(int); I_ = D[n + '/I']; at = np.r_[0, np.cumsum(L)]; U = D[n + '/U']; return D[n + '/V'].astype(float).copy(), [I_[a:b] for a, b in zip(at, at[1:])], [U[a:b] for a, b in zip(at, at[1:])], D[n + '/M']

# ---------- finished pieces
_READY = dict(bunny_ears='Cirlet', circlet='Cirlet', earrings='Cirlet', choker='Suit', gloves='Suit', glove_ribbons='Suit', heels='Suit', hip_plates='Suit', leotard='Suit', leotard_metal='Suit', thigh_strap='Suit', bunny_tail='Tail', stockings='Stocking', thigh_highs='Stocking', veil='Veil')
def ready(kind, name=None, color=None):
    "Realistic style only: a finished piece from the library, fitted to this body. color: its cloth in another colour; metal parts stay metal."
    _need(REAL.get('on'), 'ready() belongs to the realistic style'); _need(kind in _READY, f'kind is one of {", ".join(_READY)}'); D, I = _base(); V, F, U, mi = _loose(kind); from mathutils.kdtree import KDTree
    B = np.concatenate([D[n + '/V'] for n in ('body', 'hand.L', 'hand.R', 'head')]).astype(float); Wb = np.concatenate([D[n + '/W'] for n in ('body', 'hand.L', 'hand.R', 'head')]).astype(float); st = 3; kd = KDTree(len(B[::st])); [kd.insert(v, i) for i, v in enumerate(B[::st])]; kd.balance(); q = [kd.find_n(v, 6) for v in V]; W = np.array([np.average(Wb[::st][[i for _, i, _ in x]], 0, [1 / (d + .02) for *_, d in x]) for x in q])
    if kind in ('bunny_ears', 'circlet', 'earrings', 'veil'): W[:] = 0; W[:, I['bones'].index('head')] = 1
    n = name or kind.replace('_', ' ').capitalize(); P = REAL['G']['f'](V, W)
    if kind in ('stockings', 'thigh_highs', 'leotard', 'leotard_metal', 'heels', 'thigh_strap', 'choker', 'gloves'):
        F0 = np.concatenate([D[k + '/F'].astype(int) + o_ for k, o_ in zip(('body', 'hand.L', 'hand.R'), np.cumsum([0, len(D['body/V']), len(D['hand.L/V'])]))]); Vn = np.concatenate([np.array([v.co for v in OBJ[k]['o'].data.vertices]) for k in ('Body', 'Hand.L', 'Hand.R')]); t0, t1 = (BVHTree.FromPolygons(X.tolist(), F0.tolist()) for X in (B[:len(Vn)], Vn)); far = lambda t, X: [t.find_nearest(x) for x in X.tolist()]; h = far(t0, V); d0 = np.array([(Vector(x) - q[0]).dot(q[1]) for x, q in zip(V, h)]); want = np.maximum(d0, .010); shoe = kind == 'heels'
        for _ in range(3): h = far(t1, P); d1 = np.array([(Vector(x) - q[0]).dot(q[1]) for x, q in zip(P, h)]); P = P + np.array([q[1][:] for q in h]) * (np.clip(want - d1, 0, .12) * (np.abs(d1) < .15))[:, None]
        t2 = BVHTree.FromPolygons(P.tolist(), [f.tolist() for f in F]); X = BODY['V']; lo, hi = P.min(0) - .05, P.max(0) + .05; near = np.nonzero(((X > lo) & (X < hi)).all(1))[0]; r_ = [t2.ray_cast(Vector(X[i]), Vector(BODY['N'][i]), .12) for i in near]; BODY['cover'][near] = np.maximum(BODY['cover'][near], [(q[3] + .004) if q[0] is not None else 0 for q in r_])
    _object(n, P, F, np.concatenate(U), [_pbr(kind, _READY[kind], _col(color) if color else None, 'Real ' + n)], W=_kitw(W), bone='head' if kind in ('bunny_ears', 'circlet', 'earrings', 'veil') else 'auto')

# ---------- the kit's own commands in the realistic style
_flat_eyes, _flat_mouth, _flat_finish, _flat_ears, _flat_settle, _flat_turn = eyes, mouth, finish_face, ears, settle, turn_face
def eyes(iris, size=1.0, height=1.0, lid=0, tilt=0, lash="21110e", brow=None, brow_tilt=0, brow_height=0, brow_thick=1.0, white="fbf4ec", **old):
    if not REAL.get('on'): return _flat_eyes(iris, size, height, lid, tilt, lash, brow, brow_tilt, brow_height, brow_thick, white, **old)
    _need(.7 <= size <= 1.4 and .6 <= height <= 1.5 and 0 <= lid <= .6 and abs(tilt) <= 1 and abs(brow_tilt) <= 1, 'size .7-1.4, height .6-1.5, lid 0-.6, tilt and brow_tilt -1 to 1'); REAL['eyes'] = dict(iris=_col(iris), size=size, height=height, lid=lid, tilt=tilt, lash=_col(lash), brow=_col(brow or lash), bt=brow_tilt, bh=brow_height, bk=brow_thick, white=_col(white))
def mouth(smile=0, width=1.0, color="6a342c", lips=None, open_=0, **old):
    if not REAL.get('on'): return _flat_mouth(smile, width, color, lips, open_, **old)
    _need(abs(smile) <= 1 and 0 <= open_ <= 1 and .6 <= width <= 1.5, 'smile -1 to 1, open_ 0 to 1, width .6 to 1.5'); REAL['mouth'] = dict(smile=smile, width=width, lips=_col(lips) if lips else None, open=open_)
def ears(kind='human', skin="f6d3b8", color=None, inner="d8a0a0", size=1.0):
    if REAL.get('on') and kind == 'human': return                                           # the realistic head has them
    _flat_ears(kind, skin, color, inner, size)
def finish_face():
    if not REAL.get('on'): return _flat_finish()
    _real_face()
def turn_face(deg):
    if not REAL.get('on'): _flat_turn(deg)
def settle():
    _flat_settle()
    if REAL.get('on'):
        _hang()
        for n in [n for n, q in OBJ.items() if n.endswith(' edge')]: bpy.data.objects.remove(OBJ.pop(n)['o'])     # drawn lines have no place here
        for q in OBJ.values():
            o = q['o']; o.visible_shadow = True; [o.modifiers.remove(x) for x in list(o.modifiers) if x.name == 'Outline']
            if 'rest' not in o.data.attributes: a = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.array([v.co for v in o.data.vertices], 'f4').ravel())
def real_stage(world, sun):
    "Soft studio light that turns with the camera, and a natural film response."
    if not REAL.get('on'): return
    next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.40, .42, .46, 1); next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND').inputs[1].default_value = .42; sun.data.energy = 3.6; sun.data.angle = .35; sun.data.color = (1, .96, .90)
    for n, e, col, rot in (('Fill', .75, (.80, .88, 1), (0, 62, 0)), ('Rim', 2.6, (.92, .95, 1), (0, 172, 0))): l = bpy.data.lights.new(n, 'SUN'); l.energy = e; l.color = col; l.angle = .3; b = bpy.data.objects.new(n, l); C['Stage'].objects.link(b); REAL.setdefault('lights', []).append((b, rot[1]))
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Punchy'
    except TypeError: pass
    sc.view_settings.exposure = .22; e = sc.eevee
    for k, v in (('use_raytracing', True), ('taa_render_samples', 48), ('use_shadows', True)):
        if hasattr(e, k): setattr(e, k, v)
def real_light(a):
    for b, t in REAL.get('lights', []): b.rotation_euler = (-(Matrix.Rotation(a + math.radians(-32 + (75 if t == 62 else 185)), 3, 'Z') @ Vector((0, -1, .35 if t == 62 else .75)))).to_track_quat('-Z', 'Y').to_euler()
def _hair_noted(k): f = globals()[k]; return _noted(k, f)
API.update(realistic=realistic, face=face, ready=ready, eyes=eyes, mouth=mouth, ears=ears, hair_cap=_noted('hair_cap', hair_cap), hairstyle=_noted('locks', hairstyle))

def _drape(R, u, f2, E, cnt, d, loose, hold):
    "The garment relaxes like a sheet under tension that cannot pass through the body: it goes straight over hollows, creases and toes. hold: 1 where its own form stays (puffed sleeves). Tight things (loose below .012) follow the body."
    if loose < .012:
        R = R.copy()
        for q in (np.array(q) for q in _loops(f2)):
            for _ in range(30): R[q] += .5 * (.5 * (R[np.roll(q, 1)] + R[np.roll(q, -1)]) - R[q])
        return R
    feet = BODY['tag'][u] == 'Foot'; foot = feet.mean() > .2; V, N, F, cov = _obstacle(foot); key = 'tree_foot' if foot else 'tree'
    if key not in REAL: REAL[key] = BVHTree.FromPolygons([Vector(v) for v in V], [tuple(int(i) for i in dict.fromkeys(f)) for f in F.tolist()])
    tr = REAL[key]; P = R.copy(); lp = [np.array(q) for q in _loops(f2)]; edge = np.zeros(len(P), bool); [edge.__setitem__(q, True) for q in lp]; pull = (.55 * (1 - hold) * ~edge)[:, None]; e0, e1 = E.T; old = P.copy(); add_ = lambda X: np.stack([np.bincount(e0, X[e1, i], len(X)) for i in range(3)], 1)
    for k in range(60):
        for _ in range(4):
            new = P + (add_(P) / cnt - P) * pull + .86 * (P - old) * ~edge[:, None]; old, P = P, new
            if k < 6:
                for q in lp: P[q] += .5 * (.5 * (P[np.roll(q, 1)] + P[np.roll(q, -1)]) - P[q])
        if k % 5 == 0 or k > 56:                                                            # the nearest place on the body is looked up now and then; in between its plane is enough
            hit = [tr.find_nearest(p) for p in P.tolist()]; Q = np.array([h[0][:] for h in hit]); fi = F[[h[2] for h in hit]]; w = 1 / (np.linalg.norm(V[fi] - Q[:, None], axis=2) + 1e-4); w /= w.sum(1)[:, None]; nq = (N[fi] * w[:, :, None]).sum(1); nq /= np.linalg.norm(nq, axis=1)[:, None] + 1e-9; need = (cov[fi] * w).sum(1) + loose * .85
        go = np.maximum(need - ((P - Q) * nq).sum(1), 0)[:, None]; P = P + nq * go; old = np.where(go > 0, P, old)
    if foot and REAL.get('anime'):                                                    # a drawn shoe has a smooth cap: what lay between the toes is spread out evenly
        t = feet & (BODY['V'][u][:, 1] < FIG['foot'][0].min() + .50) & ~edge; ti = np.nonzero(t)[0]
        for k in range(12):
            for _ in range(14): P[ti] = .35 * P[ti] + .65 * (add_(P) / cnt)[ti]
            hit = [tr.find_nearest(p) for p in P[ti].tolist()]; Q = np.array([h[0][:] for h in hit]); fi = F[[h[2] for h in hit]]; w = 1 / (np.linalg.norm(V[fi] - Q[:, None], axis=2) + 1e-4); w /= w.sum(1)[:, None]; nq = (N[fi] * w[:, :, None]).sum(1); nq /= np.linalg.norm(nq, axis=1)[:, None] + 1e-9; P[ti] += nq * np.maximum(loose * .85 - ((P[ti] - Q) * nq).sum(1), 0)[:, None]
    return P
def _obstacle(foot):
    "What a garment lies on: the skin and what is worn already, without hard steps at hems below; for shoes a closed toe form in place of the toes."
    V, N, F, cov = BODY['V'], BODY['N'], np.array(BODY['F']), BODY['cover'].copy()
    if cov.any():
        if 'pairs' not in REAL: E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); REAL['pairs'] = np.r_[E, E[:, ::-1]]
        a, b = REAL['pairs'].T; n = np.bincount(a, minlength=len(V)) + 1e-9; own = cov
        for _ in range(70): cov = np.maximum(own, .25 * cov + .75 * np.bincount(a, cov[b], len(V)) / n)
    if not foot: return V, N, F, cov
    if 'last' not in REAL:
        Y = FIG['foot'][0]; y1 = Y.min() + .42; toe = (BODY['tag'] == 'Foot') & (V[:, 1] < y1); keep = ~toe[F].all(1); vs, ns, fs, at = [V], [N], [F[keep]], len(V)
        for s in (1, -1):
            b = bmesh.new(); [b.verts.new(p) for p in V[toe & (BODY['side'] == s)].tolist()]; r_ = bmesh.ops.convex_hull(b, input=b.verts); lone = [v for v in b.verts if not v.link_faces]; bmesh.ops.delete(b, geom=lone, context='VERTS'); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.normal_update(); b.verts.index_update(); vs.append(np.array([v.co[:] for v in b.verts])); ns.append(np.array([v.normal[:] for v in b.verts])); fs.append(np.array([([v.index for v in f.verts] + [f.verts[-1].index])[:4] for f in b.faces]) + at); at += len(b.verts); b.free()
        REAL['last'] = np.concatenate(vs), np.concatenate(ns), np.concatenate(fs)
    V2, N2, F2 = REAL['last']; return V2, N2, F2, np.r_[cov, np.zeros(len(V2) - len(V))]
def _outward(o, n):
    "The outside of a garment is the side away from the skin."
    me = o.data; q = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', q); v = np.array([p.vertices[0] for p in me.polygons])
    if (q.reshape(-1, 3) * n[v]).sum() < 0: me.flip_normals(); me.update()
def _sole(name, color, R, up=.075):
    "A flat sole after the outline of the shoe itself."
    m = M(); c = _col(color); q = R[(R[:, 2] < .22) & (R[:, 0] > 0)]; o = np.median(q[:, :2], 0); a = np.linspace(0, TAU, 72, endpoint=False); d = np.stack([np.sin(a), -np.cos(a)], 1); y0, y1 = q[:, 1].min(), q[:, 1].max(); ys = np.linspace(y0 - .012, y1 + .012, 40); lo = np.array([q[np.abs(q[:, 1] - y) < .05][:, 0].min() for y in np.clip(ys, y0, y1)]); hi = np.array([q[np.abs(q[:, 1] - y) < .05][:, 0].max() for y in np.clip(ys, y0, y1)])
    k = np.ones(5) / 5; sm = lambda v: np.convolve(np.pad(v, 2, 'edge'), k, 'valid'); mid = (sm(lo) + sm(hi)) / 2; half = (sm(hi) - sm(lo)) / 2 + .016; t = np.linspace(-1, 1, 40); half = half * np.minimum(1, (1 - t ** 2) ** .5 * 2.3 + .02); ring = lambda g, z: np.vstack([np.stack([mid + half * g, ys, np.full(40, z)], 1), np.stack([mid - half * g, ys, np.full(40, z)], 1)[::-1]]); m.grid([ring(.05, .002), ring(.95, .002), ring(1., .014), ring(1., up), ring(.97, up + .008), ring(.6, up + .008)], c, caps=False); _place(m, name + ' sole', 'leather', 'foot', None, True, 0, sharp=50)
def _wrinkles(P, tag, d, name, amount):
    "Creases as cloth makes them: many small sharp ridges where it bends or is held, hardly any where it is stretched."
    g = _rg(name + 'w'); x, y, z = P.T; L = LAND; a = np.arctan2(np.abs(x) - .4, -y) * np.where(x > 0, 1, .82) + np.where(np.isin(tag, ('Leg', 'Foot', 'Arm')), np.sign(x) * 1.3, x * .9); out = np.zeros(len(P)); warp = .5 * np.sin(z * 3.1 + x * 2 + g.uniform(0, 6)) + .4 * np.sin(y * 4 + z * 1.7 + g.uniform(0, 6)); near = lambda h, w: np.exp(-((z - h) / w) ** 2)
    where = np.where(np.isin(tag, ('Leg', 'Foot')), near(L['knee'], .32) + near(L['crotch'], .45) + .9 * near(L['ankle'] + .15, .30), np.where(tag == 'Arm', near(L['elbow'], .32) + .7 * near(L['shoulder'] - .25, .25) + .6 * near(L['wrist'] + .1, .2), 1.1 * near(L['waist'], .32) + .2 * near(L['chest'] - .5, .14) + .4 * near(L['shoulder'] - .3, .2))) + .10
    for f_, tilt, amp in ((11, .9, 1.), (17, -1.3, .75), (27, .6, .45), (38, -.8, .3)): q = np.sin(f_ * z + tilt * 4 * a + 3.2 * warp + g.uniform(0, 6)); gate = .5 + .5 * np.sin(a * g.uniform(1, 2.2) + z * g.uniform(1.5, 3) + g.uniform(0, 6)); out += amp * (1 - np.abs(q)) ** 2.2 * gate
    return amount * .030 * out * np.minimum(where, 1.2) * _smooth(np.maximum(d, 0) / .10)

def real_limbs(K):
    "What moving cloth keeps clear of, as thick as this body with what it wears."
    V = BODY['V'] + BODY['N'] * BODY['cover'][:, None]; W = OBJ['Body']['wt']; out = []
    for b, p, q, r, tags in K:
        w = W.get(b)
        if w is not None and (w > .6).sum() > 30:
            X = V[w > .6]; p_, q_ = np.asarray(p, float), np.asarray(q, float); d = q_ - p_; t = np.clip((X - p_) @ d / (d @ d), 0, 1); r = max(r if b.startswith(('upperarm', 'forearm')) else 0, float(np.percentile(np.linalg.norm(X - p_ - t[:, None] * d, axis=1), 96)) + .07)
        out.append((b, p, q, r, tags))
    return out
def real_export(path):
    "Other programs do not know Blender's materials: each one's colour becomes a picture, and its surface a plain one that uses it."
    T = os.path.splitext(os.path.abspath(path))[0] + ' textures'; os.makedirs(T, exist_ok=True); sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'; sc.render.bake.margin = 6; done = {}
    if QUALITY['device']!='cpu':
        prefs=bpy.context.preferences.addons['cycles'].preferences
        for backend in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
            try:
                prefs.compute_device_type=backend
                prefs.refresh_devices()
                if not any(d.type==backend for d in prefs.devices): continue
                for d in prefs.devices: d.use=d.type==backend
                sc.cycles.device='GPU'
                break
            except (TypeError,RuntimeError): continue
        if sc.cycles.device=='CPU' and QUALITY['device']=='gpu':
            report['warnings'].append('No supported Cycles GPU. Baking on CPU.')
    report['bake_device']=sc.cycles.device
    try: bpy.ops.object.mode_set(mode='OBJECT')
    except RuntimeError: pass
    for q in OBJ.values():
        o = q['o']; me = o.data
        if 'UVMap' not in me.uv_layers: continue
        for si, slot in enumerate(o.material_slots):
            m = slot.material
            if m is None or m.name in done or not m.name.startswith('Real '): continue
            nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            if b is None: continue
            size = 2048 if m.name in ('Real skin', 'Real face') or 'hair' in m.name else 1024; safe = re.sub(r'\W+', '_', m.name); pics = {}
            if QUALITY['pro']: size=QUALITY['bake']
            channels=[('color','Base Color'),('alpha','Alpha')]
            if QUALITY['pro']: channels.extend([('rough','Roughness'),('metal','Metallic')])
            for what,k in channels:
                i = b.inputs[k]
                if what == 'alpha' and not i.is_linked:
                    if i.default_value < 1: pics['alpha'] = np.full((size * size, 1), i.default_value, 'f4')
                    continue
                im = bpy.data.images.new(f'{safe}_{what}', size, size); im.colorspace_settings.name = 'sRGB' if what == 'color' else 'Non-Color'; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; em = nt.nodes.new('ShaderNodeEmission')
                if i.is_linked: nt.links.new(i.links[0].from_socket, em.inputs[0])
                else: em.inputs[0].default_value = i.default_value if i.type=='RGBA' else (i.default_value,)*3+(1,)
                nt.links.new(em.outputs[0], out.inputs[0]); [setattr(n, 'select', False) for n in nt.nodes]; t.select = True; nt.nodes.active = t; spare = []
                for sj, s2 in enumerate(o.material_slots):                                    # the other materials of the piece need somewhere to go
                    if sj != si and s2.material and s2.material is not m: n2 = s2.material.node_tree.nodes; x = n2.new('ShaderNodeTexImage'); x.image = bpy.data.images.new('spare', 8, 8); n2.active = x; spare.append((n2, x))
                for x in bpy.context.view_layer.objects: x.select_set(False)
                for c_, o2 in enumerate([o] + [x['o'] for x in OBJ.values() if x['o'] is not o and m.name in [y.material.name for y in x['o'].material_slots if y.material] and 'UVMap' in x['o'].data.uv_layers]):      # skin of body and hands shares one picture
                    hid = o2.hide_render, o2.hide_get(); o2.hide_render = False; o2.hide_set(False); o2.data.uv_layers.active = o2.data.uv_layers['UVMap']; [x.select_set(False) for x in bpy.context.view_layer.objects]; o2.select_set(True); bpy.context.view_layer.objects.active = o2; bpy.ops.object.bake(type='EMIT', use_clear=c_ == 0); o2.hide_render = hid[0]; o2.hide_set(hid[1])
                [n2.remove(x) for n2, x in spare]; a = np.empty(size * size * 4, 'f4'); im.pixels.foreach_get(a); pics[what] = a.reshape(-1, 4); nt.nodes.remove(t); nt.nodes.remove(em)
            a = pics['color'].copy(); a[:, 3] = pics['alpha'][:, 0] if 'alpha' in pics else 1; im = bpy.data.images.new(safe, size, size, alpha='alpha' in pics); im.pixels.foreach_set(a.ravel()); im.filepath_raw = os.path.join(T, safe + '.png'); im.file_format = 'PNG'; im.save(); new = bpy.data.materials.new(m.name + ' plain'); new.use_nodes = True; N = new.node_tree; p = N.nodes['Principled BSDF']; t = N.nodes.new('ShaderNodeTexImage'); t.image = im; N.links.new(t.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .5; ('alpha' in pics) and N.links.new(t.outputs[1], p.inputs['Alpha']); nr = next((n for n in nt.nodes if n.type == 'NORMAL_MAP'), None)
            if nr: t2 = N.nodes.new('ShaderNodeTexImage'); t2.image = nr.inputs['Color'].links[0].from_node.image; r = N.nodes.new('ShaderNodeNormalMap'); N.links.new(t2.outputs[0], r.inputs['Color']); N.links.new(r.outputs[0], p.inputs['Normal'])
            for channel,socket in [('rough','Roughness'),('metal','Metallic')]:
                if channel not in pics: continue
                packed=bpy.data.images.new(safe+'_'+channel,size,size)
                packed.colorspace_settings.name='Non-Color'
                packed.pixels.foreach_set(pics[channel].ravel())
                packed.filepath_raw=os.path.join(T,safe+'_'+channel+'.png')
                packed.file_format='PNG'
                packed.save()
                tex=N.nodes.new('ShaderNodeTexImage')
                tex.image=packed
                N.links.new(tex.outputs[0],p.inputs[socket])
            done[m.name] = new
    for q in OBJ.values():
        for slot in q['o'].material_slots:
            if slot.material and slot.material.name in done: slot.material = done[slot.material.name]
    for q in OBJ.values():                                                                        # garments: one colour each, their finer shades stay in the vertex colours
        me = q['o'].data
        if 'UVMap' in me.uv_layers or 'Col' not in me.color_attributes: continue
        c = np.empty(len(me.color_attributes['Col'].data) * 4, 'f4'); me.color_attributes['Col'].data.foreach_get('color', c); c = c.reshape(-1, 4); d = np.median(c, 0)
        for slot in q['o'].material_slots:
            if not slot.material: continue
            b = next((n for n in slot.material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None); new = bpy.data.materials.new(q['o'].name + ' colour'); new.use_nodes = True; p = new.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*[float(x) for x in d[:3]], 1); p.inputs['Metallic'].default_value = b.inputs['Metallic'].default_value if b else 0; p.inputs['Roughness'].default_value = .3 if b and b.inputs['Metallic'].default_value > .5 else .7; new.diffuse_color = p.inputs['Base Color'].default_value; slot.material = new
    report['textures'] = len(done)
