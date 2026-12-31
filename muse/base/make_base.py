# Makes the realistic base (base.npz and tex/) from Ryan Reos' "Bunny Irelia", bought by the user, who has the maker's permission to reuse it here.
#   blender -b --factory-startup --disable-autoexec BunnyIrelia_Blender.blend -P make_base.py -- <folder for the result>
# The base is a neutral mannequin: the areas under underwear are cut out, closed smoothly and get plain skin. Arms are lowered to the standing pose of this kit.
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix, Vector
OUT = sys.argv[sys.argv.index('--') + 1]; S = 5.8                                  # metres -> units of the kit
A = bpy.data.objects['Armature']; out = {}; names = lambda n: bpy.data.objects['BunnyIrelia_' + n]

# ---------- the standing pose: arms hang, 17 degrees from the body
bpy.context.view_layer.objects.active = A; A.data.pose_position = 'POSE'
for b in A.pose.bones: b.matrix_basis = Matrix()
bpy.context.view_layer.update(); IW = A.matrix_world.inverted()
def turn(n, ax, deg):
    b = A.pose.bones[n]; h = A.matrix_world @ b.matrix.translation; R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h); b.matrix = IW @ R @ A.matrix_world @ b.matrix; bpy.context.view_layer.update()
for e, s in (('l', 1), ('r', -1)):
    turn('clavicle_' + e, 'Y', s * 5); p = [A.matrix_world @ A.pose.bones[n + e].matrix.translation for n in ('upperarm_', 'hand_')]; d = p[1] - p[0]; turn('upperarm_' + e, 'Y', s * (math.degrees(math.atan2(-d.z, abs(d.x))) * -1 + 73))
J = {b.name: list((A.matrix_world @ b.matrix.translation) * S) for b in A.pose.bones if not b.name.startswith(('hair', 'genital', 'vagina', 'nipple'))}

def posed(o):
    "Points in the standing pose, in kit units, without shape keys."
    if o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks: k.value = 0
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); V = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get('co', V); M_ = np.array(o.matrix_world); return (lambda q: q / (100 if np.abs(q).max() > 60 else 1))((V.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3]) * S)
def raw(o):
    m = o.data; F = [tuple(p.vertices) for p in m.polygons]; mi = np.array([p.material_index for p in m.polygons]); uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); UV = [uv[p.loop_start:p.loop_start + p.loop_total] for p in m.polygons]; return F, mi, UV
def keys(o, skip=()):
    if not o.data.shape_keys: return {}
    K = o.data.shape_keys.key_blocks; g = lambda k: (lambda a: (k.data.foreach_get('co', a), a.reshape(-1, 3))[1])(np.empty(len(k.data) * 3)); b = g(K[0]); R = np.array(o.matrix_world)[:3, :3]; return {k.name: (g(k) - b) @ R.T * S for k in K[1:] if k.name not in skip}

# ---------- the body
o = names('Body_FullNude'); V = posed(o); F, mi, UV = raw(o); K = keys(o); GN = [g.name for g in o.vertex_groups]; Wt = np.zeros((len(V), len(GN)))
for v in o.data.vertices:
    for g in v.groups: Wt[v.index, g.group] = g.weight
private = Wt[:, [i for i, n in enumerate(GN) if n.startswith(('genital', 'vagina'))]].sum(1) > .05
for k in ('VaginaOpen', 'AnusOpen'): private |= np.linalg.norm(K.pop(k), axis=1) > .004 * S / 5
private &= V[:, 2] < 1.15 * S
tips = Wt[:, [i for i, n in enumerate(GN) if n.startswith('nipple')]].sum(1) > .12
for k in ('Heels', 'ThighStraps', 'Gloves', 'Leotard', 'tongueOut'): K.pop(k, None)
def grow(m, n):
    for _ in range(n):
        q = m.copy()
        for f in F:
            if m[list(f)].any(): q[list(f)] = True
        m = q
    return m
cut = grow(private, 1) | grow(tips, 1); wide = grow(private, 2) | grow(tips, 3); out['clean/UV'] = np.concatenate([np.r_[u, u[-1:]][:4] if len(u) == 3 else u[:4] for f, u, m_ in zip(F, UV, mi) if m_ == 1 and wide[list(f)].any()]).reshape(-1, 4, 2).astype('f4'); keep = [i for i, f in enumerate(F) if not cut[list(f)].any()]
par = np.arange(len(V))
def root(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for i in keep:
    r = root(F[i][0])
    for a in F[i][1:]: par[root(a)] = r
lab = np.array([root(i) for i in range(len(V))]); used = np.zeros(len(V), bool); used[[a for i in keep for a in F[i]]] = True; ids, ct = np.unique(lab[used], return_counts=True); main = ids[ct.argmax()]
keep = [i for i in keep if lab[F[i][0]] == main or V[F[i][0], 2] > 1.45 * S]                     # loose inner parts below the neck go, teeth and tongue stay
F = [F[i] for i in keep]; mi = mi[keep]; UV = [UV[i] for i in keep]
def loops(F):
    E = {(a, b) for f in F for a, b in zip(f, f[1:] + f[:1])}; nx = {}
    for a, b in E:
        if (b, a) not in E: nx.setdefault(b, []).append(a)
    R = []
    while nx:
        s = next(iter(nx)); r = [s]; c = s
        while c in nx:
            d = nx[c].pop()
            if not nx[c]: del nx[c]
            if d == s: break
            r.append(d); c = d
        R.append(r)
    return R
extra = dict(plain=np.zeros(len(V))); cents = []; T = [V, Wt, *K.values()]; plainuv = None; n0 = len(V); newF = []
skinuv = None
side = np.argmin(np.linalg.norm(V - np.array((.62, -.02, .72 * S)), axis=1))                    # a plain spot of thigh, its place in the picture
for f, u in zip(F, UV):
    if side in f: skinuv = u[f.index(side)]; break
holes = [r for r in loops(F) if V[r][:, 2].max() < 1.42 * S and V[r][:, 2].min() > .8 * S]; print('HOLES', [(len(r), V[r].mean(0).round(2).tolist()) for r in holes])
for r in holes:
    c = V[r].mean(0); R_ = 7; prev = r; base = V[r]
    for k in range(1, R_ + 1):
        t = k / (R_ + 1); st = len(V); V = np.vstack([V, base * (1 - t) + c * t]); prev2 = list(range(st, st + len(r))); newF += [(prev[i], prev[(i + 1) % len(r)], prev2[(i + 1) % len(r)], prev2[i]) for i in range(len(r))]; prev = prev2
    V = np.vstack([V, c]); m = len(V) - 1; newF += [(prev[i], prev[(i + 1) % len(r)], m) for i in range(len(r))]
    rad = np.linalg.norm(base - c, axis=1); cents.append((c, float(rad.max())))
F2 = F + newF; add = len(V) - n0
# a fair surface: the new points, and three rings round them, take the smoothest form their surroundings allow
ed = {(min(a, b), max(a, b)) for f in F2 for a, b in zip(f, f[1:] + f[:1])}; nb = [[] for _ in V]
for a, b in ed: nb[a].append(b); nb[b].append(a)
free = set(range(n0, len(V)))
for _ in range(3): free |= {b for a in free for b in nb[a]}
free = sorted(free); near = set(free)
for _ in range(2): near |= {b for a in near for b in nb[a]}
near = sorted(near); ix = {a: i for i, a in enumerate(near)}; rows = [a for a in near if all(b in ix for b in nb[a])]; L = np.zeros((len(near), len(near)))
for a in near: q = [b for b in nb[a] if b in ix]; L[ix[a], ix[a]] = 1; L[ix[a], [ix[b] for b in q]] = -1 / len(q)
B = (L @ L)[[ix[a] for a in rows]]; fr = [ix[a] for a in free]; fx = [i for i in range(len(near)) if near[i] not in set(free)]
def fair(X):                                                                                    # a soap film first, then rounds of smoothing that do not shrink it
    X = X.copy(); new = [ix[a] for a in range(n0, len(X))]; old = [i for i in range(len(near)) if near[i] < n0]; X[n0:] = np.linalg.solve(L[np.ix_(new, new)], -L[np.ix_(new, old)] @ X[[near[i] for i in old]]); Y = X[near]; m = np.zeros(len(near)); m[fr] = 1
    for i in range(400): Y = Y - (m * (.5 if i % 2 == 0 else -.52))[:, None] * (L @ Y)
    X[near] = Y; return X
V = fair(V); Wt = np.vstack([Wt, np.zeros((add, Wt.shape[1]))]); Wt = np.clip(fair(Wt), 0, None); Wt /= Wt.sum(1)[:, None] + 1e-9; K = {k: np.vstack([d, np.zeros((add, 3))]) for k, d in K.items()}
plain = np.zeros(len(V)); sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
from mathutils.kdtree import KDTree
kd = KDTree(add); [kd.insert(V[n0 + i], i) for i in range(add)]; kd.balance(); gap = np.array([kd.find(v)[2] for v in V])
for c, r in cents:
    d = np.linalg.norm(V - c, axis=1)
    if c[2] < 1.2 * S: plain = np.maximum(plain, np.where(V[:, 2] < 1.15 * S, 1 - sm((gap - .05) / .12), 0)); continue
    plain = np.maximum(plain, 1 - sm((d - r * 1.9 - .05) / .14)); q = (d > .24) & (d < .48); X = V[q]; k = np.linalg.lstsq(np.c_[2 * X, np.ones(len(X))], (X ** 2).sum(1), rcond=None)[0]; o_ = k[:3]; R_ = math.sqrt(k[3] + o_ @ o_); e = V - o_; w = (1 - sm((d - .20) / .26))[:, None]; V = V + (o_ + e / np.linalg.norm(e, axis=1)[:, None] * R_ - V) * w      # the round form goes on over the closed place
plain[n0:] = 1
for f in newF:
    q = V[list(f)]; UV.append(np.asarray(skinuv) + (q[:, [0, 1 if cents and q[0, 2] < 1.15 * S else 2]] - q[0, [0, 1 if q[0, 2] < 1.15 * S else 2]]) * .02)
mi = np.r_[mi, np.full(len(newF), 1)]; F = F2

def subdivided(V, F, UV, mi, attrs, simple=False):
    "One step of subdivision. It is linear, so every row of values can be carried through as if it were a place."
    me = bpy.data.meshes.new('t'); me.from_pydata(V.tolist(), [], F); me.polygons.foreach_set('material_index', mi); u = me.uv_layers.new(name='u'); u.data.foreach_set('uv', np.concatenate([np.asarray(q) for q in UV]).ravel()); [me.materials.append(bpy.data.materials.new(x)) for x in 'ab']; ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob); d = ob.modifiers.new('s', 'SUBSURF'); d.levels = 1; d.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'; res = []
    for i, X in enumerate([V] + attrs):
        me.vertices.foreach_set('co', np.asarray(X, float).ravel()); me.update(); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.data; q = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', q); res.append(q.reshape(-1, 3))
        if i == 0: f = [tuple(p.vertices) for p in m.polygons]; mm = np.array([p.material_index for p in m.polygons]); uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 4, 2)
    bpy.data.objects.remove(ob); return res[0], np.array(f), uv, mm, res[1:]
# bones of the kit
def bone(n):
    e = '.L' if n.endswith('_l') else '.R' if n.endswith('_r') else ''; b = n[:-2] if e else n
    for k, t in (('clavicle', [('chest', 1)]), ('breast', [('chest', 1)]), ('nipple', [('chest', 1)]), ('butt', [('hips', 1)]), ('upperarm', [('upperarm' + e, 1)]), ('lowerarm_elbow', [('upperarm' + e, .5), ('forearm' + e, .5)]), ('lowerarm', [('forearm' + e, 1)]), ('thigh', [('thigh' + e, 1)]), ('knee', [('thigh' + e, .5), ('shin' + e, .5)]), ('calf', [('shin' + e, 1)]), ('foot', [('foot' + e, 1)]), ('ball', [('ball' + e, 1)]), ('pelvis', [('hips', 1)]), ('genital', [('hips', 1)]), ('vagina', [('hips', 1)]), ('spine_01', [('spine', 1)]), ('spine_02', [('spine', .5), ('chest', .5)]), ('spine_03', [('chest', 1)]), ('neck', [('neck', 1)])):
        if b.startswith(k): return t
    return [('hand' + e, 1)] if b.startswith(('hand', 'ring', 'pinky', 'thumb', 'index', 'middle')) else [('head', 1)]
BN = ['hips', 'spine', 'chest', 'neck', 'head'] + [k + e for e in ('.L', '.R') for k in ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot', 'ball')]; W2 = np.zeros((len(V), len(BN)))
for i, n in enumerate(GN):
    for b, w in bone(n): W2[:, BN.index(b)] += Wt[:, i] * w
pad = np.c_[W2, plain, np.zeros((len(V), (-W2.shape[1] - 1) % 3))]; KN = list(K); V1, F1, U1, M1, R1 = subdivided(V, F, UV, mi, [pad[:, i:i + 3] for i in range(0, pad.shape[1], 3)] + [K[k] for k in KN]); n3 = pad.shape[1] // 3
P1 = np.concatenate(R1[:n3], 1); W1 = np.clip(P1[:, :len(BN)], 0, 1); W1 /= W1.sum(1)[:, None]; pl = np.clip(P1[:, len(BN)], 0, 1); K1 = dict(zip(KN, R1[n3:]))
hand = W1[:, BN.index('hand.L')] + W1[:, BN.index('hand.R')]; fh = hand[F1].mean(1) > .55; part = np.where(M1 == 0, 'head', np.where(fh, np.where(V1[F1].mean(1)[:, 0] > 0, 'hand.L', 'hand.R'), 'body'))
def store(n, V, F, U, **q): out.update({f'{n}/V': V.astype('f4'), f'{n}/F': np.asarray(F).astype('i4'), f'{n}/UV': np.asarray(U).astype('f4'), **{f'{n}/{k}': v for k, v in q.items()}})
for n in ('head', 'hand.L', 'hand.R', 'body'):
    f = F1[part == n]; u = U1[part == n]; use = np.unique(f); ix = np.full(len(V1), -1); ix[use] = np.arange(len(use)); f = ix[f]; v, w, p = V1[use], W1[use], pl[use]
    if n == 'body':
        q = np.c_[w, p, np.zeros((len(v), (-w.shape[1] - 1) % 3))]; v, f, u, _, r = subdivided(v, [tuple(map(int, a)) for a in f], list(u), np.zeros(len(f), int), [q[:, i:i + 3] for i in range(0, q.shape[1], 3)], True); r = np.concatenate(r, 1); w = r[:, :len(BN)]; p = r[:, len(BN)]
    store(n, v, f, u, W=w.astype('f2'), plain=p.astype('f2'))
    if n == 'head':
        for k in KN:
            d = K1[k][use]
            if np.abs(d).max() > .002: out[f'head/K/{k}'] = d.astype('f2')

# ---------- eyes, lashes, hair, clothes, props: as they are, in the standing pose
PIECES = {'eyes': 'Eyes', 'cornea': 'EyesCornea', 'lashes': 'Eyelashes', 'hair_front': 'Hair_Front', 'hair_long': 'Hair_Back_Long', 'hair_ponytail': 'Hair_Back_Ponytail', 'bunny_ears': 'BunnyEars', 'circlet': 'Cirlet', 'earrings': 'Earrings', 'choker': 'Suit_Choker', 'gloves': 'Suit_Gloves', 'glove_ribbons': 'Suit_Gloves_Tail', 'heels': 'Suit_Heels', 'hip_plates': 'Suit_HipPlates', 'leotard': 'Suit_Leotard', 'leotard_metal': 'Suit_Leotard_MetalParts', 'thigh_strap': 'Suit_ThighStrap', 'bunny_tail': 'Tail', 'stockings': 'Stockings_FullNude', 'thigh_highs': 'ThighHighs_FullNude', 'veil': 'Veil', 'blade': 'Weapon_01', 'bottle': 'Prop_Bottle', 'glass': 'Prop_Glass_01', 'plate': 'Prop_Plate'}
info = {}
for n, src in PIECES.items():
    o = names(src); v = posed(o); f, m, u = raw(o); ln = np.array([len(q) for q in f]); out.update({f'{n}/V': v.astype('f4'), f'{n}/L': ln.astype('i2'), f'{n}/I': np.array([i for q in f for i in q], 'i4'), f'{n}/U': np.concatenate(u).astype('f4'), f'{n}/M': m.astype('i1')}); info[n] = [x.name.split('.')[0].replace('BunnyIrelia_', '') for x in o.data.materials if x]
    if n in ('cornea', 'lashes'):
        for k, d in keys(o).items():
            if np.abs(d).max() > .002: out[f'{n}/K/{k}'] = d.astype('f2')
os.makedirs(OUT, exist_ok=True); np.savez_compressed(os.path.join(OUT, 'base.npz'), **out); json.dump(dict(bones=BN, joints=J, materials=info, holes=len(cents)), open(os.path.join(OUT, 'base.json'), 'w'), indent=1)
for n in ('head', 'hand.L', 'hand.R', 'body', *PIECES): v = out[n + '/V']; print('PART', n, len(v), v.min(0).round(2).tolist(), v.max(0).round(2).tolist(), sum(k.startswith(n + '/K') for k in out))
