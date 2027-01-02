# Builds a character from its parts/*.py, checks it and takes pictures. Run by muse.py:
#   blender -b --factory-startup -P build.py -- <character folder> <out folder> <view,view,...> [save.blend] [export.fbx]
# Each part file runs by itself, so one mistake does not stop the others. The commands a part can use are in COMMANDS.md.
import sys, os, re, json, math, glob, traceback
ARGS = sys.argv[sys.argv.index('--') + 1:]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'cerberus'))
sys.dont_write_bytecode = True
sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['none']
from lib import *                                   # the kit's shells, strands, toon shading and drawn outlines
from mathutils import Matrix

CHAR, OUTDIR, VIEWS = ARGS[0], ARGS[1], [v for v in ARGS[2].split(',') if v]
SAVE = ARGS[3] if len(ARGS) > 3 and ARGS[3] != '-' else ''
FBX = ARGS[4] if len(ARGS) > 4 else ''
os.makedirs(OUTDIR, exist_ok=True)

LEAF = flat('Line soft', '4a2a2a', True)
MATS = {'skin': toon('Skin', 'e0b09a', LSKIN, .16, .22), 'hair': toon('Hair', 'a8909a', LINE), 'cloth': toon('Cloth', 'a69aa6', LINE),
        'leather': toon('Leather', '8a7a84', LINE, rim=.035), 'metal': toon('Metal', '868290', LINE, rim=.45), 'plain': flat('Plain')}
OBJ = {}                                            # name -> dict(o=object, bone=..., part=file)
CUR = {'file': ''}
JOINTS = {}
COVER = []                                          # what clothes hide: (body piece, bottom, top)
RINGS = {}                                          # name -> its slices, top to bottom: clothes and hair are fitted to them
NOTES = []

class PartError(Exception): pass

def _need(ok, text):
    if not ok: raise PartError(text)

def _col(c):
    c = str(c).lstrip('#')
    _need(len(c) == 6 and all(x in '0123456789abcdefABCDEF' for x in c), f'colour must be six hex digits such as "c03040", got {c!r}')
    return lin(c)

def _pts(P, n=3, least=2, what='points'):
    try: A = np.array([[float(x) for x in p] for p in P])
    except Exception: raise PartError(f'{what} must be a list of {n}-number tuples')
    _need(A.ndim == 2 and A.shape[1] == n, f'{what} need {n} numbers each'); _need(len(A) >= least, f'{what}: at least {least} are needed, got {len(A)}')
    return A

def _ends(G, on):
    "Rounds both ends of a row of rings, so that no limb, neck or skull ends in a flat cut."
    if not on: return G
    G = [np.array(g) for g in G]; out = []
    for g, nx in ((G[0], G[1]), (G[-1], G[-2])):
        c = g.mean(0); d = c - nx.mean(0); d /= np.linalg.norm(d) + 1e-9; h = .55 * np.linalg.norm(g - c, axis=1).min()
        out.append([c + (g - c) * math.cos(a) + d * h * math.sin(a) for a in np.radians((20, 40, 58, 74, 86))])
    return out[0][::-1] + G + out[1]

def _finish(m, name, mat, where, bone, outline, mirror, thick=0, fix=True):
    _need(mat in MATS, f'mat must be one of {", ".join(MATS)}; got {mat!r}')
    made = []
    for L, s in ((('.L', 1), ('.R', -1)) if mirror else (('', 1),)):
        n = name + L; _need(n not in OBJ, f'the name {n!r} is already used by {OBJ[n]["part"] if n in OBJ else ""}')
        q = M(); q.v = [(x * s, y, z) for x, y, z in m.v]; q.f = [f if s > 0 else f[::-1] for f in m.f]; q.c = list(m.c); q.w = list(m.w)
        o = q.obj(n, MATS[mat], where, 0 if mat == 'plain' else outline, fix); o.visible_shadow = False
        if thick:
            t = o.modifiers.new('Thickness', 'SOLIDIFY'); t.thickness = thick; t.offset = 0
            while o.modifiers[0] != t: o.modifiers.move(len(o.modifiers) - 1, 0)
        OBJ[n] = dict(o=o, bone=(bone + L if mirror and bone not in ('auto', 'head', 'neck', 'chest', 'spine', 'hips') else bone), part=CUR['file']); made.append(o)
    bpy.context.view_layer.update()
    return made

# ---------- commands for the parts
def adopt(obj, name, color, mat='cloth', bone='auto', mirror=False, outline=.007):
    "A piece modelled freely with bpy or bmesh joins the figure: its modifiers are applied, it gets the toon material, the drawn outline and the skeleton."
    _need(isinstance(obj, bpy.types.Object) and obj.type in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META'), 'adopt() needs a Blender object such as bpy.context.object'); _need(name not in OBJ and name + '.L' not in OBJ, f'the name {name!r} is already used')
    bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get(); e = obj.evaluated_get(g); me = e.to_mesh(); W = obj.matrix_world.copy(); m = M(); V = [tuple(W @ v.co) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; _need(F, f'{name}: the object has no faces'); m.add(np.array(V), F, _col(color)); e.to_mesh_clear(); bpy.data.objects.remove(obj)
    made = _finish(m, name, mat, 'Accessories', bone, outline, mirror); return made
def loft(name, rings, color, mat='skin', mirror=False, bone='auto', outline=.018, power=2.0, around=40, round_ends=None):
    "rings from top to bottom: (z, x_centre, half_width, y_front, y_back)."
    R = _pts(rings, 5, 2, 'rings'); R = R[np.argsort(-R[:, 0])]
    _need((R[:, 2] > 0).all(), 'half_width must be above 0'); _need((R[:, 3] < R[:, 4]).all(), 'y_front must be smaller than y_back (she faces -y)')
    n = max(12, len(R) * 6); Q = crom(R, n); Q[:, 2] = np.maximum(Q[:, 2], .004); a = np.linspace(0, 2 * np.pi, around, endpoint=False); e = 2 / power
    cx, sy = np.sign(np.cos(a)) * abs(np.cos(a)) ** e, np.sign(np.sin(a)) * abs(np.sin(a)) ** e
    G = [np.stack([x + w * cx, np.full(around, 0) + (f + b) / 2 + max(b - f, .004) / 2 * sy, np.full(around, z)], 1) for z, x, w, f, b in Q]
    RINGS[name] = np.array(G); m = M(); m.grid(_ends(G, mat in ('skin', 'hair') if round_ends is None else round_ends), _col(color)); return _finish(m, name, mat, 'Clothes', bone, outline, mirror)

def tube(name, points, radius, color, mat='skin', mirror=False, bone='auto', outline=.018, flat_=1.0, around=20, round_ends=None):
    "A limb, strap, cord or ring along points. radius: one number or one per point. flat_: thickness against width."
    P = _pts(points); r = np.array(radius, float).ravel(); r = np.repeat(r, len(P)) if len(r) == 1 else r
    _need(len(r) == len(P), f'radius needs 1 number or one for each of the {len(P)} points, got {len(r)}'); _need((r > 0).all(), 'radius must be above 0')
    closed = np.allclose(P[0], P[-1]); n = max(16, len(P) * 8); p = crom(P, n); w = np.maximum(crom(r, n)[:, 0], .003)
    T = np.gradient(p, axis=0)
    if closed: T[0] = T[-1] = (p[1] - p[-2]) / 2
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; a = np.linspace(0, 2 * np.pi, around, endpoint=False); G = []; N = None
    for i in range(n):
        N = (np.cross(T[i], (1, 0, 0) if abs(T[i][0]) < .9 else (0, 1, 0)) if N is None else N); N = N - T[i] * (N @ T[i]); N /= np.linalg.norm(N) + 1e-9; B = np.cross(T[i], N)
        G.append(p[i] + w[i] * (np.outer(np.cos(a), B) + flat_ * np.outer(np.sin(a), N)))
    RINGS[name] = np.array(G); m = M(); m.grid(_ends(G, not closed and (mat in ('skin', 'hair') if round_ends is None else round_ends)), _col(color)); return _finish(m, name, mat, 'Clothes', bone, min(outline, float(w.min()) * .5 + .004), mirror)

def ball(name, center, size, color, mat='skin', mirror=False, bone='auto', outline=.018):
    "size: one number or (half x, half y, half z)."
    c = _pts([center], 3, 1, 'center')[0]; s = np.array(size, float).ravel(); s = np.repeat(s, 3) if len(s) == 1 else s; _need(len(s) == 3 and (s > 0).all(), 'size is one number or three, all above 0')
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False); G = [c + s * np.stack([np.cos(a) * math.sin(t), np.sin(a) * math.sin(t), np.full(28, math.cos(t))], 1) for t in np.linspace(.02, math.pi - .02, 18)]
    m = M(); m.grid(G, _col(color)); return _finish(m, name, mat, 'Clothes', bone, min(outline, float(s.min()) * .25), mirror)

def plate(name, outline_points, color, bulge=.05, thick=.03, mat='metal', mirror=False, bone='auto', outline=.014):
    "A stiff curved plate: the points of its edge in order; the middle is raised outwards by bulge."
    P = _pts(outline_points, 3, 3, 'outline_points'); Q = np.vstack([P, P[:1]]); c = P.mean(0)
    E = np.concatenate([np.linspace(Q[i], Q[i + 1], 7)[:-1] for i in range(len(P))])
    nrm = sum(np.cross(Q[i] - c, Q[i + 1] - c) for i in range(len(P))); nrm = nrm / (np.linalg.norm(nrm) + 1e-9)
    near = min((o for o in OBJ.values()), key=lambda q: abs((np.array(q['o'].bound_box).mean(0) - c)).sum(), default=None)
    if near is not None and nrm @ (c - np.array(near['o'].bound_box).mean(0)) < 0: nrm = -nrm
    k = 7; m = M(); G = [c + (E - c) * t + nrm * bulge * (1 - t * t) for t in np.linspace(1, 0.02, k)]
    m.grid(G, _col(color), caps=False); i = (k - 1) * len(E); m.f.append(tuple(range(i, i + len(E))))
    return _finish(m, name, mat, 'Clothes', bone, outline, mirror, thick=thick)

def strand(name, points, width, color, thick=.45, mat='hair', mirror=False, bone='head', center=(0, .1, 8.9), outline=.014):
    "One lock of hair, root to tip. width: half width, one number or one per point (small at the tip). It lies flat against the head around center."
    P = _pts(points); w = np.array(width, float).ravel(); w = np.array([w[0]] * (len(P) - 1) + [w[0] * .08]) if len(w) == 1 else w
    _need(len(w) == len(P), f'width needs 1 number or one for each of the {len(P)} points, got {len(w)}')
    if bone == 'head' and 'Hair cap' in RINGS and mat == 'hair':
        d = np.linalg.norm(RINGS['Hair cap'].reshape(-1, 3) - P[0], axis=1).min()
        if d > .13: report['warnings'].append(f'{name} starts on bare skin, {d:.2f} away from the hair: move its first point up into the hair')
    m = M(); lock(m, P, w, thick, _col(color), center=center, n=max(20, len(P) * 7)); return _finish(m, name, mat, 'Hair', bone, outline, mirror)

def cloth(name, top, bottom, color, back=None, folds=0, depth=.05, mat='cloth', mirror=False, bone=None, outline=.014, thick=.02):
    "A sheet between a top and a bottom edge (cape, skirt panel, sleeve end, ribbon). folds: number of waves that grow towards the bottom."
    A, B = _pts(top, what='top'), _pts(bottom, what='bottom'); bone = bone or ('chest' if A[:, 2].min() > 6.5 else 'auto'); n = max(24, folds * 10); A, B = crom(A, n), crom(B, n); m = M(); G = []; u = np.linspace(0, 1, n)
    for t in np.linspace(0, 1, 16):
        p = A + (B - A) * t; d = np.gradient(p, axis=0); q = np.cross(d, B - A); q /= np.linalg.norm(q, axis=1)[:, None] + 1e-9; G.append(p + q * (depth * t * np.sin(u * folds * 2 * np.pi))[:, None])
    m.grid(G, _col(color), closed=False, caps=False)
    if back:
        k = M(); k.v = list(m.v); k.f = [f[::-1] for f in m.f]; k.c = [tuple(_col(back))] * len(m.v); k.w = list(m.w); V = np.array(m.v).reshape(16, n, 3); N = np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; N *= -1 if (N * (V * (1, 1, 0))).sum() > 0 else 1      # the back colour faces the body
        k.v = [tuple(x) for x in (V + N * thick).reshape(-1, 3)]; _finish(k, name + ' back', mat, 'Clothes', bone, 0, mirror, fix=False)
    return _finish(m, name, mat, 'Clothes', bone, outline, mirror, thick=thick, fix=False)

def paint(name, points, color, on, side='front', layer=1, mirror=False, bone='head', smooth=True):
    "A flat drawn shape laid on the surface of another object: eyes, brows, mouth, marks. points: its edge as (x, z) for side front/back, or (y, z) for left/right. Higher layers lie on top."
    P = _pts(points, 2, 3); T = [on] if isinstance(on, str) else list(on)
    for t in T: _need(t in OBJ, f'on={t!r} does not exist yet; objects so far: {", ".join(OBJ) or "none"}')
    if smooth: P = crom(np.vstack([P, P[:1]]), len(P) * 8)[:-1]
    c = P.mean(0); d = dict(front=(0, 1, 0), back=(0, -1, 0), left=(-1, 0, 0), right=(1, 0, 0)); _need(side in d, 'side is front, back, left or right'); d = np.array(d[side], float)
    trees = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in (OBJ[t]['o'] for t in T)]
    def drop(u, z):
        s = np.array((u, 0, z) if d[1] else (0, u, z), float) - d * 20; H = [h for h in (t.ray_cast(Vector(s), Vector(d)) for t in trees) if h[0]]
        if not H: raise PartError(f'the shape leaves the surface of {on} at ({u:.2f}, {z:.2f}); move it or make it smaller')
        return np.array(min(H, key=lambda h: h[3])[0]) - d * (.004 + .005 * layer)
    G = [[drop(*(c + (p - c) * t)) for p in P] for t in (1, .8, .6, .4, .2, .02)]; m = M(); m.grid(G, _col(color), caps=False); i = 5 * len(P); m.f.append(tuple(range(i, i + len(P))))
    return _finish(m, name, 'plain', 'Face', bone, 0, mirror)

def skeleton(**joints):
    "Joint positions on her left: neck, chin, crown, chest, hips, shoulder, elbow, wrist, fingertips, hip, knee, ankle, toe."
    want = 'crown chin neck chest hips shoulder elbow wrist fingertips hip knee ankle toe'.split()
    miss = [w for w in want if w not in joints]; _need(not miss, 'skeleton still needs: ' + ', '.join(miss))
    J = {k: _pts([v], 3, 1, k)[0] for k, v in joints.items()}; JOINTS.clear()
    waist = (J['hips'] + J['chest']) / 2
    JOINTS.update(hips=(J['hips'], waist, None), spine=(waist, J['chest'], 'hips'), chest=(J['chest'], J['neck'], 'spine'), neck=(J['neck'], J['chin'], 'chest'), head=(J['chin'], J['crown'], 'neck'))
    for L, s in (('.L', 1), ('.R', -1)):
        q = lambda k: J[k] * (s, 1, 1)
        for n, a, b, p in (('upperarm', 'shoulder', 'elbow', 'chest'), ('forearm', 'elbow', 'wrist', 'upperarm'), ('hand', 'wrist', 'fingertips', 'forearm'), ('thigh', 'hip', 'knee', 'hips'), ('shin', 'knee', 'ankle', 'thigh'), ('foot', 'ankle', 'toe', 'shin')):
            JOINTS[n + L] = (q(a), q(b), p + L if p + L in JOINTS else p)

# ---------- ready-made pieces: the craft is in here, the design comes from the numbers
def figure(skin="f2cdb4", shoulder=.72, chest=.50, waist=.40, hip=.55, chest_depth=.36, arm=.125, leg=.25, head=1.0, legs=5.25):
    "A complete bare figure with head, hands, feet and skeleton. Half widths in units."
    for k, v, lo, hi in (('shoulder', shoulder, .5, 1.1), ('chest', chest, .35, .85), ('waist', waist, .25, .8), ('hip', hip, .38, .85), ('chest_depth', chest_depth, .22, .6), ('arm', arm, .08, .26), ('leg', leg, .16, .42), ('head', head, .85, 1.25), ('legs', legs, 4.4, 5.8)): _need(lo <= v <= hi, f'{k}={v} is outside {lo}..{hi}')
    c = _col(skin); k = head; Z = lambda z: 10 - (10 - z) * k; chin = Z(8.33); nk = chin - .5; H = legs; s = shoulder; d = chest_depth
    mid = lambda t: H + (nk - H) * t                                                      # height between hip joint (0) and base of the neck (1)
    loft('Head', [(Z(z), 0, w * k, f * k, b * k) for z, w, f, b in ((10.03, .02, .06, .10), (10.005, .17, -.10, .265), (9.94, .325, -.27, .43), (9.82, .475, -.44, .59), (9.62, .605, -.59, .72), (9.30, .675, -.665, .79), (9.02, .665, -.69, .76), (8.80, .605, -.69, .62), (8.60, .475, -.68, .36), (8.46, .315, -.655, .11), (8.37, .19, -.63, -.12), (8.325, .095, -.575, -.27), (8.31, .02, -.45, -.40))], skin, mat='skin', bone='head', power=2.15, around=56, round_ends=False)
    P = {'Torso': [(nk + .10, 0, .19, -.10, .22), (nk - .02, 0, .27, -.14, .25), (nk - .14, 0, s * .60, -.18, .27), (nk - .30, 0, s * .82, -.24, .30), (mid(.80), 0, chest * 1.20, -d * .92, .31), (mid(.66), 0, chest, -d, .29), (mid(.52), 0, (chest + waist) / 2, -d * .82, .24), (mid(.36), 0, waist, -.27, .20), (mid(.18), 0, (waist + hip) / 2, -.29, .27), (mid(.02), 0, hip, -.31, .37), (H - .30, 0, hip * .93, -.27, .36), (H - .46, 0, hip * .55, -.15, .22)]}
    sh = np.array((s - arm * .9, .04, nk - .36)); el = sh + (.27, .05, -1.38); wr = el + (.17, -.16, -1.22); hx = hip * .54; kn = np.array((hx + .03, -.05, .53 * H)); an = np.array((hx + .05, .06, .42))
    loft('Torso', P['Torso'], skin, bone='auto', power=2.25)
    tube('Arm', [sh + (-.10, 0, .03), sh + (.03, 0, -.12), sh * .6 + el * .4, el, el * .65 + wr * .35, wr + (0, 0, -.05)], [arm * .95, arm * 1.18, arm * 1.05, arm * .84, arm * .88, arm * .56], skin, mirror=True)
    tube('Leg', [(hx * .98, .03, H - .02), (hx, .02, H - .55), (hx + .01, -.02, H * .74), kn + (0, 0, .12), kn + (.005, .02, -.35), kn * .55 + an * .45 + (0, .06, 0), an + (0, 0, .30), an], [leg * 1.02, leg * 1.08, leg * .90, leg * .64, leg * .62, leg * .66, leg * .40, leg * .38], skin, mirror=True)
    tube('Neck', [(0, .06, chin + .45), (0, .05, chin - .1), (0, .06, nk - .15)], [.19, .175, .22], skin)
    merge('Body', ['Torso', 'Arm.L', 'Arm.R', 'Leg.L', 'Leg.R', 'Neck'], c)
    m = M(); w = wr + (0, 0, -.02); dn = (wr - el) / np.linalg.norm(wr - el); fwd = np.array((0, -1., 0)); fwd -= dn * (fwd @ dn); fwd /= np.linalg.norm(fwd); out = np.cross(dn, fwd)
    def finger(a, b, r):
        n = 9; p = crom([a, (a * .45 + b * .55) + out * .012, b], n); q = r * np.array([1, 1, 1, .97, .94, .9, .82, .62, .15]); u = np.linspace(0, 2 * np.pi, 12, endpoint=False); e = (b - a) / np.linalg.norm(b - a); f1 = np.cross(e, out); f1 /= np.linalg.norm(f1); f2 = np.cross(e, f1); m.grid([p[i] + q[i] * (np.outer(np.cos(u), f1) + np.outer(np.sin(u), f2)) for i in range(n)], c)
    u = np.linspace(0, 2 * np.pi, 20, endpoint=False); m.grid([w + dn * z + np.outer(np.cos(u) * a, fwd) + np.outer(np.sin(u) * b, out) for z, a, b in ((-.05, .066, .055), (.05, .085, .058), (.16, .115, .055), (.27, .122, .046), (.33, .105, .036))], c)
    for i, ln in enumerate((.27, .31, .29, .23)): o = fwd * (.088 - .058 * i); finger(w + dn * .29 + o, w + dn * (.31 + ln) + o * 1.05 - out * .05, .030)
    finger(w + dn * .10 + fwd * .07, w + dn * .33 + fwd * .20 - out * .04, .033); _finish(m, 'Hand', 'skin', 'Clothes', 'hand', .008, True)
    loft('Foot', [(.50, an[0], .100, an[1] - .10, an[1] + .11), (.34, an[0], .105, an[1] - .18, an[1] + .14), (.20, an[0], .125, an[1] - .46, an[1] + .17), (.09, an[0], .140, an[1] - .66, an[1] + .17), (.02, an[0], .130, an[1] - .66, an[1] + .15)], skin, mirror=True, bone='foot', round_ends=False)
    skeleton(crown=(0, .05, 10), chin=(0, 0, chin), neck=(0, .06, nk), chest=(0, .03, mid(.60)), hips=(0, .03, H + .12), shoulder=sh, elbow=el, wrist=wr, fingertips=wr + dn * .6, hip=(hx, .02, H - .05), knee=kn, ankle=an, toe=an + (0, -.55, -.32))

def merge(name, parts, col):
    "Joins overlapping skin pieces into one smooth skin without seams. Remembers which piece each point came from, for the weights."
    from mathutils.kdtree import KDTree
    bpy.ops.object.select_all(action='DESELECT'); S = []; tag = []
    for n in parts: o = OBJ.pop(n)['o']; S += [v.co.copy() for v in o.data.vertices]; tag += [n] * len(o.data.vertices); o.modifiers.clear(); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.join(); o = bpy.context.view_layer.objects.active
    q = o.modifiers.new('R', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .026; q = o.modifiers.new('S', 'SMOOTH'); q.factor = .5; q.iterations = 9
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); m = M(); m.add([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons], col); bpy.data.objects.remove(o)
    kd = KDTree(len(S)); [kd.insert(v, i) for i, v in enumerate(S)]; kd.balance(); _finish(m, name, 'skin', 'Clothes', 'auto', .018, False); OBJ[name]['tags'] = [tag[kd.find(v)[1]] for v in m.v]

def _src(on):
    k = on if on in RINGS else on.split('.')[0]
    if k not in RINGS and k == 'Body': raise PartError('fit clothes to "Torso", "Arm", "Leg", "Neck", "Foot" or "Head", not to "Body"')
    _need(k in RINGS, f'nothing called {on!r} to fit to; there are: {", ".join(RINGS)}'); return k
def wear(name, on, top, bottom, color, loose=.03, mat='cloth', bone='auto', mirror=None, outline=.014, thick=.02, folds=0):
    "Clothing fitted to a body piece between two heights. loose: distance from the skin, one number or a list from top to bottom."
    k = _src(on); G = RINGS[k]; z = G[:, :, 2].mean(1); G = G[np.argsort(-z)]; z = np.sort(z)[::-1]; mirror = k in ('Arm', 'Leg', 'Foot', 'Hand') if mirror is None else mirror
    _need(top > bottom, 'top must be higher than bottom'); _need(top > z[-1] and bottom < z[0], f'{k} goes from z={z[0]:.2f} down to z={z[-1]:.2f}; top={top}, bottom={bottom} lies outside'); a, b = min(top, z[0]), max(bottom, z[-1])
    n = max(10, int((a - b) * 14)); h = np.linspace(a, b, n); L = np.array(loose, float).ravel(); L = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(L)), L) if len(L) > 1 else np.repeat(L, n); u = np.linspace(0, 2 * np.pi, G.shape[1], endpoint=False); R = []
    for i, x in enumerate(h):
        j = np.clip(np.searchsorted(-z, -x) - 1, 0, len(z) - 2); s = (z[j] - x) / (z[j] - z[j + 1] + 1e-9); g = G[j] + (G[j + 1] - G[j]) * s; c = g.mean(0); d = g - c; ln = np.linalg.norm(d, axis=1)[:, None]; R.append(g + d / (ln + 1e-9) * (L[i] + (.018 * folds and .02 * np.sin(u * folds)[:, None] * i / n)))
    if bottom < z[-1] - .02 and k == 'Torso':                                             # goes on below the hips as a skirt or coat tail
        g = R[-1]; c = g.mean(0); w = L[-1]
        for x in np.linspace(b, bottom, max(4, int((b - bottom) * 12)))[1:]: q = (b - x); f = (g - c) * (1 + q * .22) + c; f[:, 2] = x; R.append(f + ((g - c) / np.linalg.norm(g - c, axis=1)[:, None]) * (w * 0 + .035 * np.sin(u * folds)[:, None] * min(1, q)))
    m = M(); m.grid(R, _col(color), caps=False); made = _finish(m, name, mat, 'Clothes', bone, outline, mirror, thick=thick); RINGS[name] = np.array(R)
    for o in made: OBJ[o.name]['tag'] = k
    COVER.append((k, b, a))
    return made

def _on_head(ang, z, off):
    "A point of the head: ang 0 front, 90 her left, 180 back; z height; off distance from the skin."
    G = RINGS['Head']; zz = G[:, :, 2].mean(1); c = G.mean(1); x = np.clip(z, zz.min() + .01, zz.max() - .01); j = int(np.clip(np.searchsorted(-zz, -x) - 1, 0, len(zz) - 2)); s = (zz[j] - x) / (zz[j] - zz[j + 1] + 1e-9); g = G[j] + (G[j + 1] - G[j]) * s; c = g.mean(0)
    d = np.array((math.sin(math.radians(ang)), -math.cos(math.radians(ang)))); v = g[:, :2] - c[:2]; t = np.degrees(np.arctan2(v[:, 0], -v[:, 1])); o = np.argsort(t); rr = np.interp(((ang + 180) % 360) - 180, t[o], np.linalg.norm(v, axis=1)[o], period=360); return np.array((*(c[:2] + d * (rr + off)), z))
def hair_cap(color, front=9.62, side=9.0, back=8.35, volume=.09, parting=0, name='Hair cap'):
    "The hair close to the head. front, side, back: height of its lower edge there. It leaves the face free."
    _need('Head' in RINGS, 'the Head is missing'); H = RINGS['Head']; top = H[:, :, 2].mean(1).max() - .011; mid = H[np.argmax(H[:, :, 0].max(1))].mean(0); G = []; A = np.linspace(-180, 180, 72, endpoint=False); lo = np.interp(abs(A), [0, 38, 72, 105, 140, 180], [front, front - .06, side + .12, side - .15, back + .05, back])
    for t in np.linspace(0, 1, 26) ** 1.7:
        row = []
        for a, l in zip(A, lo): z = top - (top - l) * t; p = np.array(_on_head(a, z, 0), float); d = p - mid; d[2] = max(0, d[2]); row.append(p + d / (np.linalg.norm(d) + 1e-9) * volume * (1 if t < .85 else 1 - (t - .85) * 2.2))
        G.append(row)
    g = np.array(G[0]); q = g.mean(0); w = np.linalg.norm(g - q, axis=1).mean(); G = [q + (g - q) * s + np.array((0, 0, w * .10 * (1 - s * s))) for s in (.05, .35, .7)] + G
    m = M(); m.grid(G, _col(color)); _finish(m, name, 'hair', 'Hair', 'head', .016, False); RINGS[name] = np.array(G)
def locks(name, count, start, end, root, tip, width, color, sweep=0, out=.12, flick=0, vary=.08, thick=.35):
    "A row of locks lying on the head. start, end: angles round the head (0 front, 90 her left, -90 her right, 180 back). root, tip: heights. sweep: degrees the tips move sideways. root, tip and sweep may each be two values, for the first and the last lock of the row. flick: tips turn outwards."
    _need('Head' in RINGS, 'the Head is missing'); _need(1 <= count <= 60, 'count is 1 to 60'); two = lambda v, k: (_need(np.ndim(v) == 0 or len(v) == 2, f'{k} is one number or two: first and last lock'), np.broadcast_to(np.array(v, float), 2))[1]; R2, T2, S2 = two(root, 'root'), two(tip, 'tip'), two(sweep, 'sweep'); _need((R2 > T2).all(), 'root must be higher than tip'); g = np.random.default_rng(sum(map(ord, name))); m = M(); lowest = RINGS['Head'][:, :, 2].min(); c = _col(color); chin = RINGS['Head'][-1].mean(0)[2]
    for i in range(count):
        q = .5 if count == 1 else i / (count - 1); root, tip, sweep = (v[0] + (v[1] - v[0]) * q for v in (R2, T2, S2)); a = start + (end - start) * q; a += g.uniform(-1, 1) * 2; ln = 1 + g.uniform(-1, 1) * vary; tz = root - (root - tip) * ln; P = []
        for t in (0, .22, .45, .7, 1):
            z = root - (root - tz) * t; an = a + sweep * t ** 1.4; wide = 8.95; q = _on_head(an, max(z, wide) if abs(((an + 180) % 360) - 180) > 55 else max(z, lowest + .02), (out + .02 * (i % 2)) * min(1, .1 + t * 3.2) + flick * t ** 3); q[2] = z; P.append(q)
        w = width * (1 + g.uniform(-.12, .12)); lock(m, P, [w * .75, w, w * .95, w * .7, w * .04], thick, c * (1 + .05 * (i % 3 - 1)), center=(0, .08, 9.2), n=24)
    _finish(m, name, 'hair', 'Hair', 'head', .012, False)

def eyes(iris, z=8.93, x=.265, width=.27, height=.25, lash="2a1c22", brow=None, tilt=.02, lid=.12, look=0, brow_z=None, brow_tilt=0, white="fbf7f4"):
    "Both eyes with white, iris, pupil, light, lashes and brows. x: middle of the eye; tilt: outer corner higher; lid: 0 wide open to .5 half shut."
    w, h = width / 2, height / 2; _need(.15 <= x <= .45 and .1 <= width <= .42 and .08 <= height <= .42, 'x .15-.45, width .1-.42, height .08-.42'); _need(0 <= lid <= .6, 'lid is 0 to .6'); T = h * (1 - lid * 1.5)
    up = lambda u: T * (1 - abs(u) ** 2.4) + tilt * u; dn = lambda u: -h * (1 - abs(u) ** 2.2) * .92 + tilt * u; U = np.linspace(-1, 1, 13); E = [(x + w * u, z + up(u)) for u in U] + [(x + w * u, z + dn(u)) for u in U[::-1][1:-1]]
    paint('Eye white', E, white, 'Head', layer=1, mirror=True, smooth=False)
    r = min(w * .62, h * .98); cx = x - w * .06 + look
    def disc(n, r1, r2, dz, col, layer, dx=0):
        a = np.linspace(0, 2 * np.pi, 28, endpoint=False); P = [];
        for t in a:
            px, pz = cx + dx + r1 * math.cos(t), z + dz + r2 * math.sin(t); u = np.clip((px - x) / w, -.97, .97); P.append((px, float(np.clip(pz, z + dn(u) + .004, z + up(u) - .004))))
        paint(n, P, col, 'Head', layer=layer, mirror=True, smooth=False)
    ic = _col(iris); hx = lambda c: ''.join(f'{int(round(255 * float(np.clip(12.92 * v if v < .0031308 else 1.055 * v ** (1 / 2.4) - .055, 0, 1)))):02x}' for v in c)
    disc('Iris edge', r, h * 1.0, -.005, hx(ic * .28), 2); disc('Iris', r * .86, h * .86, -.012, iris, 3); disc('Iris light', r * .60, h * .34, -h * .48, hx(np.clip(ic * 1.9 + .03, 0, 1)), 4); disc('Pupil', r * .40, h * .44, .008, hx(ic * .10), 5)
    a = np.linspace(0, 2 * np.pi, 16, endpoint=False); paint('Eye light', [(cx - r * .34 + r * .24 * math.cos(t), z + T * .42 + h * .19 * math.sin(t)) for t in a], 'ffffff', 'Head', layer=8, mirror=False if False else True, smooth=False)
    V = np.linspace(-1.05, 1.16, 15); th = lambda u: h * .20 * (.45 + .75 * (u + 1.05) / 2.2) * (1 - max(0, (u - .98) / .2)); f = lambda u: up(np.clip(u, -1, 1)) + (max(0, u - 1) * .10) - max(0, -1 - u) * .1
    paint('Lash', [(x + w * u, z + f(u) + th(u)) for u in V] + [(x + w * u, z + f(u) - h * .05) for u in V[::-1]], lash, 'Head', layer=7, mirror=True, smooth=False)
    V = np.linspace(-.35, .85, 9); paint('Lower lash', [(x + w * u, z + dn(u) + .006) for u in V] + [(x + w * u, z + dn(u) - .010) for u in V[::-1]], lash, 'Head', layer=6, mirror=True, smooth=False)
    bz = brow_z or z + h + .15; V = np.linspace(-1.0, 1.1, 11); b = lambda u: bz + .035 * (1 - (u - .25) ** 2) + brow_tilt * u; paint('Brow', [(x + w * u, b(u) + .020 * (1 - max(0, u) * .7)) for u in V] + [(x + w * u, b(u) - .020 * (1 - max(0, u) * .7)) for u in V[::-1]], brow or lash, 'Head', layer=6, mirror=True, smooth=False)
def mouth(z=8.53, width=.17, smile=.01, color="8a4a44", open_=0, nose=True):
    "A small drawn mouth, and a hint of a nose. smile: corners up (minus: down). open_: height of an open mouth."
    w = width / 2; V = np.linspace(-1, 1, 13); c = lambda u: z + smile * u * u; paint('Mouth', [(w * u, c(u) + .007 * (1 - u * u * .6)) for u in V] + [(w * u, c(u) - .007 * (1 - u * u * .6) - open_ * (1 - u * u)) for u in V[::-1]], color, 'Head', layer=2, smooth=False)
    if nose: paint('Nose', [(-.004, z + .205), (.018, z + .172), (.004, z + .160), (-.010, z + .170)], 'b8786a', 'Head', layer=2)

def gloves(color, top=5.15, loose=.03, mat='leather', name='Glove'):
    "Gloves over both hands and wrists. top: height where the cuff ends (elbow is about 6.1)."
    _need('Hand.L' in OBJ, 'the hands are missing: start with figure()'); me = OBJ['Hand.L']['o'].data; me.update(); m = M(); m.add([v.co + v.normal * .012 for v in me.vertices], [p.vertices[:] for p in me.polygons], _col(color)); _finish(m, name, mat, 'Clothes', 'hand', .008, True)
    wear(name + ' cuff', 'Arm', top, RINGS['Arm'][:, :, 2].mean(1).min() + .01, color, loose=[loose + .03, loose, .02], mat=mat)
def cape(name, top, bottom, color, back=None, spread=80, flare=.55, folds=7, depth=.06, off=.12, mat='cloth', thick=.02):
    "A cape lying round the shoulders and falling down the back. spread: degrees to each side of the back (80 stays behind the arms, 130 covers the shoulders)."
    _need('Torso' in RINGS, 'the Torso is missing: start with figure()'); _need(top > bottom + .5, 'top must be well above bottom'); _need(20 <= spread <= 175, 'spread is 20 to 175'); T = RINGS['Torso']; z = T[:, :, 2].mean(1); T = T[np.argsort(-z)]; z = np.sort(z)[::-1]; hw = T[:, :, 0].max(1); yb = T[:, :, 1].max(1); yf = T[:, :, 1].min(1); n = 72; A = np.radians(np.linspace(180 - spread, 180 + spread, n)); G = []; big = np.maximum.accumulate
    W, B, F = big(hw), big(yb), -big(-yf)
    for t in np.linspace(0, 1, 26) ** 1.25:
        h = top - (top - bottom) * t; q = min(1, max(0, (7.3 - h) / 5)); i = lambda v: float(np.interp(-h, -z, v)); w, b, f = i(W) + off + flare * q * .8, i(B) + off + flare * q, i(F) - off; c = (b + f) / 2
        G.append([(w * math.sin(a) * (1 + 0 * q), c - (b - f) / 2 * math.cos(a) + depth * min(1, t * 1.6) * math.sin((a - math.pi) * folds) * 1.0, h - .03 * math.cos((a - math.pi) * folds) * t) for a in A])
    m = M(); m.grid(G, _col(color), closed=False, caps=False); V = np.array(G); N = np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0)); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; N *= -1 if (N * (V * (1, 1, 0))).sum() > 0 else 1; k = M(); k.grid(V + N * thick, _col(back or color), closed=False, caps=False)
    for q in (_finish(k, name + ' lining', mat, 'Clothes', 'chest', 0, False, fix=False) + _finish(m, name, mat, 'Clothes', 'chest', .014, False, thick=thick, fix=False)): OBJ[q.name]['cape'] = 1
def _spot(on, x, z, side):
    o = OBJ[on]['o'] if on in OBJ else None; _need(o, f'on={on!r} does not exist; objects so far: {", ".join(OBJ)}'); d = dict(front=(0, 1, 0), back=(0, -1, 0), left=(-1, 0, 0), right=(1, 0, 0)); _need(side in d, 'side is front, back, left or right'); d = np.array(d[side], float); s = np.array((x, 0, z) if d[1] else (0, x, z), float) - d * 20
    tr = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]); across = np.array((1, 0, 0) if d[1] else (0, 1, 0)); h = (None,)
    for k in np.linspace(0, .3, 13):                                                       # a little beside it still counts
        for q in ((0, k), (0, -k), (k, 0), (-k, 0)):
            h = tr.ray_cast(Vector(s + across * q[0] + np.array((0, 0, q[1]))), Vector(d))
            if h[0]: break
        if h[0]: break
    _need(h[0], f'there is nothing of {on!r} at ({x}, {z}) on the {side}'); g = np.array(h[1]); return np.array(h[0]), g * (-1 if g @ d > 0 else 1)
def badge(name, on, x, z, size, color, shape='round', height=.05, mat='metal', side='front', bone=None, mirror=False):
    "A raised piece sitting on a surface: button, clasp, buckle, gem, kneecap. shape: round, square, diamond, drop. size: half size, one number or (across, up). x is y for side left/right."
    p, g = _spot(on, x, z, side); s = np.array(size, float).ravel(); s = np.repeat(s, 2) if len(s) == 1 else s; e = dict(round=1, square=.35, diamond=2, drop=1); _need(shape in e, 'shape is round, square, diamond or drop'); a = np.linspace(0, 2 * np.pi, 40, endpoint=False); f = lambda v: np.sign(v) * abs(v) ** e[shape]; u = np.cross((0, 0, 1.), g); u /= np.linalg.norm(u) + 1e-9; w = np.cross(g, u); X, Z = f(np.cos(a)), f(np.sin(a))
    if shape == 'drop': X = X * np.where(Z > 0, 1 - Z * .75, 1)
    m = M(); m.grid([p + np.outer(X * s[0] * k, u) + np.outer(Z * s[1] * k, w) + g * h for k, h in ((1, -.03), (1, height * .6), (.86, height), (.5, height * 1.15), (.03, height * 1.2))], _col(color)); b = bone or OBJ[on]['bone']; b = b[:-2] if mirror and b[-2:] in ('.L', '.R') else b; _finish(m, name, mat, 'Accessories', b, .010, mirror); _hold(name, on, p, mirror)
def pouch(name, on, x, z, size, color, side='front', flap=None, mat='leather', mirror=False):
    "A small bag hanging on a surface. size: (width, height, depth). x is y for side left/right."
    p, g = _spot(on, x, z, side); W, H, B = size; u = np.cross((0, 0, 1.), g); u /= np.linalg.norm(u) + 1e-9; q = np.array((g[0], g[1], 0)); q /= np.linalg.norm(q) + 1e-9; a = np.linspace(0, 2 * np.pi, 36, endpoint=False); c = lambda v: np.sign(v) * abs(v) ** .4
    def block(n, top, bot, w, d, o, col): m = M(); m.grid([p + q * (d / 2 + o - .02) + np.outer(c(np.cos(a)) * w / 2 * k, u) + np.outer(c(np.sin(a)) * d / 2 * k, q) + np.array((0, 0, h)) for h, k in ((top, .8), (top - .02, .97), ((top + bot) / 2, 1.04), (bot + .03, .98), (bot, .8))], _col(col)); _finish(m, n, mat, 'Accessories', OBJ[on]['bone'], .010, mirror); _hold(n, on, p, mirror)
    block(name, H / 2, -H / 2, W, B, 0, color); block(name + ' flap', H / 2 + .015, H * .05, W * 1.08, B * 1.1, .005, flap or color)
def _hold(name, on, p, mirror):
    "A stiff piece moves with the bone nearest to where it sits."
    for n in ((name + '.L', name + '.R') if mirror else (name,)): OBJ[n]['stiff'] = np.array(p) * ((-1, 1, 1) if n.endswith('.R') else (1, 1, 1))

def belt(name, on, z, height, color, loose=.05, mat='leather', bone='auto'):
    "A closed band round a body or clothing piece at height z."
    return wear(name, on, z + height / 2, z - height / 2, color, loose=loose, mat=mat, bone=bone, thick=.035)

# ---------- run the parts
API = dict(adopt=adopt, gloves=gloves, cape=cape, badge=badge, pouch=pouch, figure=figure, wear=wear, belt=belt, hair_cap=hair_cap, locks=locks, eyes=eyes, mouth=mouth, loft=loft, tube=tube, ball=ball, plate=plate, strand=strand, cloth=cloth, paint=paint, skeleton=skeleton, math=math, np=np)
report = {'errors': [], 'objects': [], 'warnings': [], 'pictures': []}
exec(compile(open(os.path.join(HERE, 'forms.py'), encoding='utf8').read(), 'forms.py', 'exec'))
exec(compile(open(os.path.join(HERE, 'dress.py'), encoding='utf8').read(), 'dress.py', 'exec'))
exec(compile(open(os.path.join(HERE, 'motion.py'), encoding='utf8').read(), 'motion.py', 'exec'))
exec(compile(open(os.path.join(HERE, 'features.py'), encoding='utf8').read(), 'features.py', 'exec'))
exec(compile(open(os.path.join(HERE, 'insides.py'), encoding='utf8').read(), 'insides.py', 'exec'))
exec(compile(open(os.path.join(HERE, 'real.py'), encoding='utf8').read(), 'real.py', 'exec'))
exec(compile(open(os.path.join(HERE, 'pieces.py'), encoding='utf8').read(), 'pieces.py', 'exec'))
exec(compile(open(os.path.join(HERE, 'anime.py'), encoding='utf8').read(), 'anime.py', 'exec'))
from studio_quality import settings as quality_settings
QUALITY=quality_settings(CHAR)
VARIANT=os.environ.get('MUSE_VARIANT','clothed') if QUALITY['pro'] else 'clothed'
if QUALITY['pro']:
    exec(compile(open(os.path.join(HERE,'professional.py'),encoding='utf8').read(),'professional.py','exec'))
else:
    class OuterDone(Exception): pass
for f in sorted(glob.glob(os.path.join(CHAR, 'parts', '*.py'))):
    if VARIANT=='base' and os.path.basename(f) in ('40_outfit.py','50_details.py'): continue
    if VARIANT=='inner' and os.path.basename(f)=='50_details.py' and 'outer_layer(' not in open(f,encoding='utf8').read(): continue
    CUR['file'] = os.path.basename(f)
    try: exec(compile(open(f, encoding='utf8').read(), CUR['file'], 'exec'), dict(API))
    except OuterDone: pass
    except Exception as e:
        ln = [t.lineno for t in traceback.extract_tb(e.__traceback__) if t.filename == CUR['file']] or [getattr(e, 'lineno', '?')]
        report['errors'].append(f'{CUR["file"]}, line {ln[-1]}: {type(e).__name__}: {e}'.replace('PartError: ', ''))

# ---------- skin under clothes draws in a little, so that it does not come through when a joint bends
finish_face(); settle()
if VARIANT!='clothed' or (QUALITY['pro'] and REAL.get('on') and not any(q.get('part')=='40_outfit.py' for q in OBJ.values())):
    # Keep exposed adult wardrobe exports illustrative. No photoreal skin or skin maps.
    graphic = _toonmat('Illustrated skin', edge=(.98,.76,.62), shade=(.65,.41,.39),rim=0).m
    for item in OBJ.values():
        for slot in item['o'].material_slots:
            if slot.material and slot.material.name.lower().startswith(('real skin','real face','skin')):
                slot.material=graphic
if QUALITY['pro']:
    facial_channels()
    report['wardrobe'] = {n:q.get('part') for n,q in OBJ.items() if q.get('part') in ('40_outfit.py','50_details.py')}
if 'Body' in OBJ and COVER:
    q = OBJ['Body']; me = q['o'].data; me.update(); N = [v.normal.copy() for v in me.vertices]
    for v, n, tg in zip(me.vertices, N, q['tags']):
        z = v.co.z; d = max([min(z - lo, hi - z) for k, lo, hi in COVER if k == tg.split('.')[0]], default=-1)
        if d > .04: v.co -= n * .045 * min(1, (d - .04) / .12)
    me.update()

# ---------- facts a picture may not show: size, floating pieces, pieces nobody can see
dg = bpy.context.evaluated_depsgraph_get(); trees = {}
for n, q in OBJ.items():
    o = q['o']; V = np.array([v.co for v in o.data.vertices]); q['V'] = V; lo, hi = V.min(0), V.max(0); q['wide'] = lo[0] < -.1 and hi[0] > .1
    trees[n] = BVHTree.FromPolygons([Vector(v) for v in V], [p.vertices[:] for p in o.data.polygons])
    report['objects'].append(dict(name=n, file=q['part'], x=[round(float(lo[0]), 2), round(float(hi[0]), 2)], y=[round(float(lo[1]), 2), round(float(hi[1]), 2)], z=[round(float(lo[2]), 2), round(float(hi[2]), 2)]))
for n, q in OBJ.items():
    V = q['V'][::max(1, len(q['V']) // 150)]; best = 9e9; to = ''
    fs = [p.vertices[:] for p in q['o'].data.polygons]; few = BVHTree.FromPolygons([Vector(v) for v in q['V']], fs[::max(1, len(fs) // 1500)])      # a sample is enough to see that two pieces touch, and stays quick with close layers
    for k, t in trees.items():
        if k == n or k.startswith(n) or n.startswith(k): continue
        if t.overlap(few): best = 0; break
        d = min((t.find_nearest(Vector(v))[3] or 9e9) for v in V)
        if d < best: best, to = d, k
    if .03 < best < .3 and trees[to].overlap(trees[n]): best = 0      # the sample can miss a small crossing: look at all faces before warning
    if len(OBJ) > 1 and not n.endswith((' edge', ' sole.L', ' sole.R', ' lines')) and best > (.12 if 'src' in q or 'tag' in q or q.get('cape') or n in RINGS or n[:-2] in RINGS else .06 if n.endswith(' trim') else .03) and q['o'].users_collection[0].name != 'Face': report['warnings'].append(f'{n} floats: {best:.2f} away from the nearest piece ({to})')
def one_side(o, V, host, hw, w):
    "The edge of a sleeve takes nothing from the hem beside it, and the hem nothing from the sleeve."
    from mathutils.kdtree import KDTree
    arm = np.array([x.startswith('Arm') for x in host.get('tags') or []])
    if len(arm) != len(host['V']) or arm.all() or not arm.any(): return w
    KD = []
    for m_ in (~arm, arm):
        ix = np.nonzero(m_)[0]; kd = KDTree(len(ix)); [kd.insert(host['V'][i], int(i)) for i in ix]; kd.balance(); KD.append(kd)
    E = np.array([e.vertices[:] for e in o.data.edges]); c = np.arange(len(V))
    while True:
        a = c.copy(); np.minimum.at(a, E[:, 0], c[E[:, 1]]); np.minimum.at(a, E[:, 1], c[E[:, 0]]); a = a[a]
        if (a == c).all(): break
        c = a
    near = np.array([KD[1].find(Vector(v))[2] < KD[0].find(Vector(v))[2] for v in V]); w = w.copy()
    for r in np.unique(c):
        ix = np.nonzero(c == r)[0]; f = near[ix].mean()
        if .15 < f < .85: continue                                                    # an armhole or an open front belongs to both
        for i in ix: w[i] = hw[[j for _, j, _ in KD[int(f >= .5)].find_n(Vector(V[i]), 3)]].mean(0)
    return w
def torn(v):
    "Pieces of clothing that are drawn out into threads in the pose that is set now."
    L = [n for n, q in OBJ.items() if ('src' in q or 'like' in q or q.get('tag') in ('Torso', 'Arm', 'Leg')) and n != 'Body']; R = {}
    def long_():
        g = bpy.context.evaluated_depsgraph_get(); out = {}
        for n in L:
            m = OBJ[n]['o'].evaluated_get(g).data; P = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', P); P = P.reshape(-1, 3); E = np.empty(len(m.edges) * 2, np.int32); m.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); out[n] = (np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1), P[E].mean(1))
        return out
    B = long_(); pose(''); A = long_(); pose(S[v][1])
    for n in L:
        if len(A[n][0]) != len(B[n][0]): continue
        d = B[n][0] - A[n][0]; k = int(d.argmax()) if len(d) else 0
        if len(d) and d[k] > .3: report['warnings'].append(f'in the pose {v.rstrip("_")}, {n} is drawn out into a thread near height {A[n][1][k][2]:.1f}: two pieces lie too close together there. End one of them higher or lower, or make it narrower')
def poking():
    "Garments that pass through each other: the later one lies outside in one place and inside in another."
    soft = lambda n: bool(OBJ[n].get('cape') or OBJ[n].get('tag') == 'Skirt'); band_ = lambda n: 'src' not in OBJ[n] and not soft(n); r_ = any(q.get('over') == '.R' for q in OBJ.values())
    L = [n for n, q in OBJ.items() if ('src' in q or q.get('cape') or q.get('tag') in ('Skirt', 'Torso', 'Arm', 'Leg')) and n != 'Body' and not n.endswith((' trim', ' trim.L', ' trim.R', ' lining', ' lines', ' stitching', ' edge', ' tie', ' strap', ' brooch', ' buckle', ' gem')) and len(q['V']) > 200 and not n.endswith('.L' if r_ else '.R')]; out = []; side_ = {}
    for n in L:
        m_ = OBJ[n]['o'].data; c = np.array([p.center[:] for p in m_.polygons]); k = np.array([p.normal[:] for p in m_.polygons]); u = c - c.mean(0); u[:, 2] = 0; side_[n] = 1 if OBJ[n].get('src') is not None or (k * u).sum() > 0 else -1
    for i, a in enumerate(L):
        A = OBJ[a]['V']; lo, hi = A.min(0) - .02, A.max(0) + .02
        for b in L[i + 1:]:
            if (band_(a) and not soft(b)) or (band_(b) and not soft(a)): continue            # cuffs and belts only against what hangs over them
            V = OBJ[b]['V']; V = V[((V > lo) & (V < hi)).all(1) & (V[:, 2] > .5)]; V = V[::max(1, len(V) // 1500)]; S = []; Z_ = []
            for v in V:
                p, k, _, d = trees[a].find_nearest(Vector(v), .15)
                if p is None or d < .004: continue
                s = (Vector(v) - p).dot(k) * side_[a] / d
                if abs(s) > .8: S.append(s); Z_.append(v[2])
            S = np.array(S)
            if len(S) > 60 and (.02 if soft(a) or soft(b) else .05) < (S < 0).mean() < (.98 if soft(a) or soft(b) else .95) and min((S < 0).sum(), (S > 0).sum()) > 25: out.append((min((S < 0).mean(), (S > 0).mean()), a, b, float(np.median(np.array(Z_)[(S < 0) == ((S < 0).mean() < .5)]))))
    done = {(a, b) for _, a, b, _ in out}
    for a in [n for n in L if OBJ[n].get('cape')]:                                         # an edge that shows through a cape
        for b, q in OBJ.items():
            if not b.endswith((' trim', ' trim.L', ' trim.R')) or q.get('cape') or q.get('tag') == 'Skirt' or b.endswith('.L' if r_ else '.R'): continue
            if any(b.replace(' trim', '') in p and a in p for p in done): continue
            V = q['V'][::max(1, len(q['V']) // 3000)]; S = []; Z_ = []
            for v in V:
                p, k, _, d = trees[a].find_nearest(Vector(v), .12)
                if p is None or d < .006: continue
                s = (Vector(v) - p).dot(k) * side_[a] / d
                if abs(s) > .9: S.append(s); Z_.append(v[2])
            S = np.array(S)
            if len(S) and (S > 0).sum() > 12 and (S < 0).sum() > 12: out.append((.5, b, a, float(np.median(np.array(Z_)[S > 0]))))
    for _, a, b, z in sorted(out, reverse=True)[:3]: report['warnings'].append(f'{a} comes through {b} near height {z:.1f}: they pass through each other, which shows as spots and torn edges. Write the garment that lies outside later in the file (a cape after everything it covers, epaulettes and cuffs too), make it looser (a larger loose=, for a cape off=), or let one of them end before the other begins')
if OBJ and LAND: poking()
if OBJ:
    Z = np.concatenate([q['V'][:, 2] for q in OBJ.values()]); report['height'] = [round(float(Z.min()), 2), round(float(Z.max()), 2)]
    if Z.min() < -.15: report['warnings'].append(f'something goes below the floor (z={Z.min():.2f}; the soles stand at z=0)')
if JOINTS:
    J = JOINTS; report['heights'] = {k: round(v, 2) for k, v in LAND.items()} if LAND else {k: round(float(v), 2) for k, v in dict(chin=J['head'][0][2], neck_base=J['neck'][0][2], shoulder=J['upperarm.L'][0][2], elbow=J['forearm.L'][0][2], wrist=J['hand.L'][0][2], waist=(J['hips'][0][2] + J['chest'][0][2]) / 2 + .1, hip=J['thigh.L'][0][2], knee=J['shin.L'][0][2], ankle=J['foot.L'][0][2]).items()}
if 'Eyes and mouth' in OBJ and LAND:                                                      # can the eyes be seen from the front?
    V_ = OBJ['Eyes and mouth']['V']; z_ = LAND['eye']; bpy.context.view_layer.update(); g_ = bpy.context.evaluated_depsgraph_get(); H_ = [BVHTree.FromObject(q['o'], g_) for n, q in OBJ.items() if n not in ('Eyes and mouth', 'Head', 'Body', 'Eye gloss', 'Eyelashes')]
    for s_, t_ in ((1, 'left'), (-1, 'right')):
        P_ = V_[(V_[:, 0] * s_ > .10) & (V_[:, 0] * s_ < .30) & (np.abs(V_[:, 2] - z_) < .07)][::7]; hid = np.mean([any(h.ray_cast(Vector(p) + Vector((0, -.012, 0)), Vector((0, -1, 0)), 3)[0] is not None for h in H_) for p in P_]) if len(P_) else 0
        report.setdefault('eyes_hidden', []).append(round(float(hid), 2))
        if hid > .35: report['warnings'].append(f'{hid * 100:.0f} percent of her {t_} eye is covered from the front (by hair or a piece in front of it). If the brief does not want that, shorten or move what covers it')
report['triangles'] = int(sum(len(p.vertices) - 2 for q in OBJ.values() for p in q['o'].data.polygons))

# ---------- skeleton and weights
rig = None; CAPES = []
if QUALITY['pro'] and MO['on'] and 'Body' in OBJ and LAND:
    for region,amount in [('belly',.22),('thighs',.18),('arms',.14),('seat',.32)]:
        if region not in MO['spring']: spring(region,amount=amount)
    if BUST[0]>.4 and 'bust' not in MO['spring']: spring('bust',amount=.35)
    if HAIRS and 'hair' not in MO['swing']: swing('hair',amount=.7)
    if any(q.get('cape') for q in OBJ.values()) and 'cape' not in MO['swing']: swing('cape')
    if any(q.get('tag')=='Skirt' for q in OBJ.values()) and 'skirt' not in MO['swing']: swing('skirt')
if QUALITY['pro'] and QUALITY['dynamics']!='standard':
    damp,gain=(.68,.7) if QUALITY['dynamics']=='stable' else (1.15,1.18)
    for group in (MO['spring'],MO['swing']):
        for key,(speed,settle,amount) in group.items():
            group[key]=(speed,max(.2,min(3,settle*damp)),min(2,amount*gain))
if MO['on'] or MO['spring'] or MO['swing']: soft_places(); sheets(); torso_shape()
if JOINTS:
    ad = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', ad); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, (a, b, p) in JOINTS.items():
        e = ad.edit_bones.new(n); e.head = a; e.tail = b if np.linalg.norm(b - a) > .01 else b + np.array((0, 0, .1))
        if p: e.parent = ad.edit_bones[p]
    CAPES = [n for n, q in OBJ.items() if q.get('cape') and q['bone'] == 'chest']
    if CAPES:                                                                            # two bones that swing a cape open behind the arms
        for L, s in (('.L', 1), ('.R', -1)): e = ad.edit_bones.new('cape' + L); z_ = JOINTS['upperarm.L'][0][2]; e.head = (s * .1, 0, z_); e.tail = (s * .1, 0, z_ - 1.2); e.parent = ad.edit_bones['chest']
    soft_bones(ad); chain_bones(ad); inside_bones(ad); bpy.ops.object.mode_set(mode='OBJECT'); ad.display_type = 'STICK'; rig.show_in_front = True
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    names = list(JOINTS); JN = list(JOINTS); WB = KB = None
    for n, q in OBJ.items():
        o, V = q['o'], q['V']; b = q['bone']
        if b in CH: W = chain_weights(b, V); b = 'done'
        elif 'wt' in q and n != 'Body' and b in ('head', 'hand.L', 'hand.R'):
            W = {k: w_ for k, w_ in q['wt'].items() if w_.max() > .001}
            if b != 'head': h_ = W.pop(b, 0); W.update({k: w_ * h_ for k, w_ in finger_weights(V, b).items()})
            b = 'done'
        elif b in ('hand.L', 'hand.R') and n.startswith(('Hand', 'Glove', 'Claws')): W = finger_weights(V, b); b = 'done'
        elif b != 'auto' and b not in JOINTS: report['warnings'].append(f'{n}: bone {b!r} does not exist, auto is used; bones: {", ".join(names)}'); b = 'auto'
        if b == 'done': pass
        elif WB is not None and ('src' in q or 'like' in q or q.get('tag') in ('Torso', 'Arm', 'Leg', 'Neck') or (b == 'auto' and 'stiff' in q)):       # what lies on the body moves exactly as the skin under it
            host = OBJ.get(n[:-5]) if 'like' in q and n.endswith(' trim') else None
            if 'src' in q:
                w = WB[q['src']]
                if q.get('tags') and not any(x.startswith('Arm') for x in q['tags']):     # sleeveless: the armhole keeps its shape instead of being drawn out by the arm
                    E_ = np.array([e.vertices[:] for e in o.data.edges]); cnt = np.maximum(np.bincount(E_.ravel(), minlength=len(V)), 1)[:, None]
                    for _ in range(10): s_ = np.zeros_like(w); np.add.at(s_, E_[:, 0], w[E_[:, 1]]); np.add.at(s_, E_[:, 1], w[E_[:, 0]]); w = .5 * w + .5 * s_ / cnt
                    w /= w.sum(1)[:, None]; q['w'] = w
            elif host and 'src' in host:                                                  # an edge moves with the garment it is sewn to
                from mathutils.kdtree import KDTree
                kh = KDTree(len(host['V'])); [kh.insert(v, i) for i, v in enumerate(host['V'])]; kh.balance(); hw = host['w'] if 'w' in host else WB[host['src']]; w = np.array([hw[[i for _, i, _ in kh.find_n(Vector(v), 3)]].mean(0) for v in V]); w = one_side(o, V, host, hw, w)
            elif 'stiff' in q: i = KB.find(Vector(q['stiff']))[1]; w = np.zeros((len(V), WB.shape[1])); w[:, int(WB[i].argmax())] = 1
            else: kd = KBT if q.get('tag') in ('Torso', 'Neck') else KBA[n[-1]] if q.get('tag') == 'Arm' and n[-2:] in ('.L', '.R') else KB; w = np.array([WB[[i for _, i, _ in kd.find_n(Vector(v), 3)]].mean(0) for v in V])
            W = {k: w[:, i] for i, k in enumerate(names + list(SOFT))}; b = 'done'
        elif b == 'auto' and 'stiff' in q:
            tg = next((k for k in ('Arm', 'Leg') if abs(q['stiff'][0]) > .85 and k == 'Arm'), None); near = {}
            for k in JN:
                if k[:-2] in ('hand', 'forearm', 'upperarm') and tg != 'Arm': continue
                if k[-2:] in ('.L', '.R') and abs(q['stiff'][0]) > .1 and (q['stiff'][0] > 0) != (k[-1] == 'L'): continue
                a, c, _ = JOINTS[k]; d = c - a; t = np.clip((q['stiff'] - a) @ d / (d @ d + 1e-9), 0, 1); near[k] = np.linalg.norm(q['stiff'] - a - t * d)
            b = min(near, key=near.get)
        if b == 'done': pass
        elif b != 'auto': W = {b: np.ones(len(V))}
        else:
            D = []
            for k in JN:
                a, c, _ = JOINTS[k]; d = c - a; t = np.clip((V - a) @ d / (d @ d + 1e-9), 0, 1); x = np.linalg.norm(V - (a + t[:, None] * d), axis=1) + .01
                if k[-2:] in ('.L', '.R'): x = x + np.maximum(0, -(V[:, 0] * (1 if k[-1] == 'L' else -1)) - .02) * 8         # a limb takes nothing from the other side
                if q['wide'] and k[:-2] == 'upperarm': x = x + .22
                D.append(x)
            D = np.array(D).T; ALLOW = {'Skirt': ('hips', 'thigh'), 'Torso': ('hips', 'spine', 'chest', 'neck', 'upperarm', 'thigh'), 'Neck': ('chest', 'neck', 'head'), 'Arm': ('chest', 'upperarm', 'forearm', 'hand'), 'Leg': ('hips', 'thigh', 'shin', 'foot'), 'Foot': ('foot',), 'Head': ('head',)}
            tags = q.get('tags') or ([q['tag']] * len(V) if q.get('tag') in ALLOW else None)
            if tags:
                for i, tg in enumerate(tags): tg, _, sd = tg.partition('.'); D[i] += [0 if (k[:-2] if k[-2] == '.' else k) in ALLOW[tg] else 50 for k in JN]
                if any(x.startswith('Torso') for x in tags): ix = [i for i, k in enumerate(JN) if k[:-2] == 'upperarm']; on = np.array([x.startswith('Torso') for x in tags]); D[np.ix_(on, ix)] += .16 + 1.5 * np.maximum(0, JOINTS['upperarm.L'][0][2] - .40 - V[on, 2])[:, None]      # below the armpit the trunk does not follow the arm
            near = np.bincount(D.argmin(1), minlength=len(JN)) / len(V)
            for grp in (('upperarm', 'forearm', 'hand'), ('thigh', 'shin', 'foot')):                                                  # a hip beside the hand does not follow the hand
                ix = [i for i, k in enumerate(JN) if k[:-2] in grp]; lower = [i for i in ix if JN[i][:-2] != grp[0]]
                if tags: break
                if near[ix].sum() < .5 : D[:, lower] += 9
                if near[ix].sum() < .02: D[:, ix] += 9
            w = (D.min(1)[:, None] / D) ** 6; w[w < .04] = 0; w /= w.sum(1)[:, None]
            if q.get('tags'):                                                                                                         # soften where arm and leg meet the trunk
                E_ = np.array([e.vertices[:] for e in o.data.edges]); cnt = np.bincount(E_.ravel(), minlength=len(V))[:, None]
                for _ in range(14): s_ = np.zeros_like(w); np.add.at(s_, E_[:, 0], w[E_[:, 1]]); np.add.at(s_, E_[:, 1], w[E_[:, 0]]); w = .5 * w + .5 * s_ / np.maximum(cnt, 1)
                w /= w.sum(1)[:, None]
            if 'wt' in q: w = np.stack([q['wt'].get(k, np.zeros(len(V))) for k in JN], 1); w /= w.sum(1)[:, None] + 1e-9     # the realistic skin brings its own
            W = {k: w[:, i] for i, k in enumerate(JN)}
            if n == 'Body':
                from mathutils.kdtree import KDTree
                for d_ in SOFT.values(): sw_ = soft_weight(V, d_); w = np.c_[w * (1 - sw_)[:, None], sw_]
                W = {k: w[:, i] for i, k in enumerate(names + list(SOFT))}
                WB = w.copy(); KB = KDTree(len(V)); [KB.insert(v, i) for i, v in enumerate(V)]; KB.balance(); T_ = [i for i, g_ in enumerate(q['tags']) if not g_.startswith('Arm')]; KBT = KDTree(len(T_)); [KBT.insert(V[i], i) for i in T_]; KBT.balance(); KBA = {}
                for s_, sg_ in (('L', 1), ('R', -1)):                                       # a cuff beside the hip moves with its arm only
                    A_ = [i for i, g_ in enumerate(q['tags']) if g_.startswith(('Arm', 'Hand')) and V[i][0] * sg_ > 0]; KBA[s_] = KDTree(len(A_)) if A_ else KB; [KBA[s_].insert(V[i], i) for i in A_]; KBA[s_].balance() if A_ else None
        if n in CAPES:
            sm_ = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0, 1)); w = sm_((np.degrees(np.arctan2(abs(V[:, 0]), V[:, 1])) - 25) / 65) * sm_((JOINTS['upperarm.L'][0][2] + .05 - V[:, 2]) / .6)
            W = {'chest': 1 - w, 'cape.L': w * (V[:, 0] > 0), 'cape.R': w * (V[:, 0] <= 0)}
            if q.get('over'):                                                             # a cape on one shoulder lies on that arm and is lifted by it
                L = q['over']; ze = JOINTS['forearm' + L][0][2]; x = np.abs(V[:, 0]); w = sm_((x - .45) / .60) * sm_((JOINTS['upperarm.L'][0][2] + .10 - V[:, 2]) / .5) * .95; lo_ = sm_((ze + .15 - V[:, 2]) / .5) * .85; W = {'chest': 1 - w, 'upperarm' + L: w * (1 - lo_), 'forearm' + L: w * lo_}
        W = sheet_weights(n, V, W)
        if n in CAPES and MO['on']: W = on_shoulders(V, W)
        for k, w in W.items():
            if w.max() <= 0: continue
            g = o.vertex_groups.new(name=k); r = np.round(w, 2)
            for x in np.unique(r):
                if x > 0: g.add([int(i) for i in np.nonzero(r == x)[0]], float(x), 'REPLACE')
        md = o.modifiers.new('Rig', 'ARMATURE'); md.object = rig; o.modifiers.move(len(o.modifiers) - 1, 0)
        if QUALITY['pro'] and QUALITY['anatomy']=='adaptive':
            md.use_deform_preserve_volume=True
            correct_bends(o,rig)

if rig and IN: inside_weights()
def pose(p):
    if not rig: return
    bones_to(p); place_soft()
def bones_to(p):
    B = rig.pose.bones
    for b in B: b.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    if p.startswith('own:'): set_own_pose(p[4:]); return
    def turn(n, ax, deg): b = B[n]; h = b.matrix.translation.copy(); b.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-h) @ b.matrix; bpy.context.view_layer.update()
    def cape(l, r):                                                                      # opened by l and r degrees, and a little away from the arms
        if 'cape.L' in B:
            for n, a, s in (('cape.L', l, 1), ('cape.R', -r, -1)):
                turn(n, 'Z', a)
                if a: B[n].matrix = Matrix.Translation((s * .20, .10, 0)) @ B[n].matrix; bpy.context.view_layer.update()
    if p == 'raise': cape(0, 34)
    if p == 'sit': cape(42, 42)
    if p == 'step':
        cape(0, 42)
        if 'cape.L' in B: turn('cape.L', 'X', 15); B['cape.L'].matrix = Matrix.Translation((.30, .36, 0)) @ B['cape.L'].matrix; bpy.context.view_layer.update()                                        # an arm that swings back takes its side of the cape along
    if p == 'raise': turn('upperarm.R', 'Y', 68); turn('forearm.R', 'Y', 35); turn('head', 'Y', -5)
    if p == 'sit':
        for L in '.L', '.R': turn('thigh' + L, 'X', -84); turn('shin' + L, 'X', 84); turn('upperarm' + L, 'X', -25); turn('forearm' + L, 'X', -40)
    if p == 'step': turn('thigh.L', 'X', -32); turn('shin.L', 'X', 25); turn('thigh.R', 'X', 20); turn('shin.R', 'X', 30); turn('upperarm.L', 'X', 13); turn('upperarm.R', 'X', -24); turn('forearm.L', 'X', -20); turn('forearm.R', 'X', -20)

# ---------- light, camera, pictures (as in the kit)
w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.16, .16, .16, 1)
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 3.2; sun.angle = .05; so = bpy.data.objects.new('Sun', sun); C['Stage'].objects.link(so)
real_stage(w, so)
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); C['Stage'].objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
sc.view_settings.view_transform = 'AgX' if REAL.get('on') else 'Standard'; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'
TOP = max(10.2, report.get('height', [0, 10])[1])
_X = np.concatenate([q['V'] for q in OBJ.values()]) if OBJ else np.zeros((1, 3)); WIDE = max(5.6, 2 * float(np.hypot(_X[:, 0], _X[:, 1]).max()) + .4)
def shot(name, ang, p='', el=0, c=None, wide=None, tall=None, px=80):
    if QUALITY['pro'] and not name.startswith('film'): px*=QUALITY['scale']
    c = c or (0, 0, TOP / 2 - .05); tall = tall or TOP + .6; wide = wide or WIDE; pose(p); turn_face(ang); a, e = math.radians(ang), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); cam.location = Vector(c) + d * 30; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = max(wide, tall)
    so.rotation_euler = (-(Matrix.Rotation(a + math.radians(-32), 3, 'Z') @ Vector((0, -1, .95)))).to_track_quat('-Z', 'Y').to_euler(); real_light(a)
    sc.render.resolution_x = round(wide * px); sc.render.resolution_y = round(tall * px); f = os.path.join(OUTDIR, name + '.png'); sc.render.filepath = f; bpy.ops.render.render(write_still=True); report['pictures'].append(name)
head = dict(c=(0, 0, 8.8), wide=3.2, tall=3.2, px=220)
S = dict(front=(0,), side=(-90,), back=(180,), three=(-40,), three_back=(140,), head_front=(0, '', 0), head_side=(-90, '', 0), head_three=(-40, '', 0), head_back=(180, '', 0), upper=(0,), upper_three=(-40,), lower=(0,), lower_three=(-40,), raise_=(-20, 'raise', 3), sit=(-50, 'sit', 6), step=(-60, 'step', 3))
def still_film():
    "One turn all round, then a wave, a step and a rest, with soft changes between them. 24 pictures a second."
    F = os.path.join(OUTDIR, 'film'); os.makedirs(F, exist_ok=True); [os.remove(x) for x in glob.glob(F + '/f*.png')]
    n = 0; KEEP = {}
    def grab(p): pose(p); return {b.name: b.matrix_basis.copy() for b in rig.pose.bones} if rig else {}
    for p in ('', 'raise', 'step'): KEEP[p] = grab(p)
    if rig:
        pose('raise'); b = rig.pose.bones['forearm.R']; h = b.matrix.translation.copy(); b.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(28), 4, 'Y') @ Matrix.Translation(-h) @ b.matrix; bpy.context.view_layer.update(); KEEP['wave'] = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    else: KEEP['wave'] = {}
    keys = [(0, ''), (72, ''), (88, 'raise'), (95, 'wave'), (102, 'raise'), (109, 'wave'), (116, 'raise'), (132, 'step'), (142, 'step'), (158, ''), (168, '')]
    old = pose
    def mixed(p):
        k = max(i for i, q in enumerate(keys) if q[0] <= n); k = min(k, len(keys) - 2); (f0, a), (f1, b) = keys[k], keys[k + 1]; t = (n - f0) / (f1 - f0); t = t * t * (3 - 2 * t)
        if rig:
            for q in rig.pose.bones: q.matrix_basis = KEEP[a][q.name].lerp(KEEP[b][q.name], t)
            bpy.context.view_layer.update()
    globals()['pose'] = mixed
    try:
        for n in range(168): ang = -30 + 360 * min(n, 72) / 72; shot(os.path.join('film', f'f{n:03d}'), ang, 'film', 3, wide=9.2, px=70); report['pictures'].pop()
    finally: globals()['pose'] = old
    report['film'] = 168

if MO['on'] and rig: make_motion()
if QUALITY['pro'] and MO['on'] and rig: animate_face()
for v in VIEWS:
    if v.startswith('look:'):                                                            # one spot, large
        _, a_, h_, w_, p_ = v.split(':'); w_ = float(w_)
        if not OBJ: break
        try: z_ = float(h_)
        except ValueError: z_ = _h(h_) if LAND else 5.
        if re.fullmatch(r'\d+\.?\d*', p_) and MO['on'] and rig:                                 # a moment of the motion, in seconds
            f_ = min(round(float(p_) * FPS), MO['frames'] - 1); F_ = _soft(MO['bodyxy'], .35); o_ = OUTDIR; motion_frame('look', f_, F_, float(a_), z=z_, wide=w_, tall=w_, px=900 / w_, el=0); rig.animation_data.action = None; sc.frame_set(1); continue
        shot('look', float(a_), {'raise': 'raise', 'sit': 'sit', 'step': 'step', **{f'pose{i + 1}': 'own:' + q[0] for i, q in enumerate(POSES)}}.get(p_, ''), 0, (0, 0, z_), w_, w_, 900 / w_); continue
    if v == 'film':
        if OBJ and MO['on'] and rig: motion_views('film')
        elif OBJ: still_film()
        continue
    if v == 'film_inside':                                                               # the same film, seen without skin
        if OBJ and IN and MO['on'] and rig: _, out_ = show_inside('inside'); motion_views('film'); out_()
        continue
    if v == 'motion':
        if OBJ and MO['on'] and rig: motion_views('strips')
        else: report['warnings'].append('there is no motion yet: write parts/60_motion.py')
        continue
    v = 'raise_' if v == 'raise' else v
    if re.fullmatch(r'pose[1-6]', v):                                                  # poses of the character's own
        i_ = int(v[4]) - 1
        if i_ < len(POSES) and rig and OBJ: shot(v, POSES[i_][1], 'own:' + POSES[i_][0], 4, c=(0, 0, TOP / 2 + .3), wide=max(7.4, WIDE), tall=TOP + 2)
        continue
    if v in IN_VIEWS:
        if OBJ: inside_shot(v)
        continue
    if v not in S: report['warnings'].append(f'no view called {v!r}; there are: {", ".join(S)}'); continue
    if not OBJ: break
    if v in ('raise_', 'sit', 'step') and rig:                                           # do limbs pass through a hanging cape in this pose?
        pose(S[v][1]); g_ = bpy.context.evaluated_depsgraph_get(); T_ = {n: BVHTree.FromObject(q['o'], g_) for n, q in OBJ.items() if q.get('cape') and not n.endswith((' trim', ' lining')) or n.startswith(('Hand.', 'Glove.'))}
        torn(v)
        for n in T_:
            if OBJ[n].get('cape'): hit = [k for k in T_ if not OBJ[k].get('cape') and T_[n].overlap(T_[k])]; report['warnings'] += [f'in the pose {v.rstrip("_")}, {hit[0]} goes through {n}: ' + ('let this small cape end above the hand, for example bottom="wrist+.3"' if OBJ[n].get('over') else 'a cape with spread below 95 leaves the arms free')] if hit else []
    shot(v, *S[v], **(head if v.startswith('head_') else dict(c=(0, 0, 6.6), wide=4.2, tall=4.2, px=190) if v.startswith('upper') else dict(c=(0, 0, 2.7), wide=3.8, tall=5.8, px=140) if v.startswith('lower') else dict(wide=7.4) if v in ('raise_', 'sit', 'step') else {}))
pose(''); turn_face(0)
if MO['on'] and rig: rig.animation_data.action = MO['act']; sc.frame_set(1)
if QUALITY['pro']:
    inspect_rig()
    if SAVE: controls(rig)
if SAVE and QUALITY['pro'] and FBX:
    for image in bpy.data.images:
        if image.users and image.source=='FILE' and not image.packed_file:
            try: image.pack()
            except RuntimeError: report['warnings'].append('Could not pack '+image.name)
if SAVE: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SAVE))
turn_face(0)
if FBX and not QUALITY['pro'] and not REAL.get('on'):
    for q in OBJ.values():
        if q['o'].data.shape_keys: q['o'].shape_key_clear()                                  # the shapes per view are for pictures
if FBX and QUALITY['pro'] and QUALITY['target'] in ('game','vrchat','all'): game_weights()
if FBX and REAL.get('on'): real_export(FBX)
DRAWN = not REAL.get('on') and (QUALITY['pro'] or REAL.get('anime') or any('pic_node' in m for m in bpy.data.materials))
if FBX and DRAWN: drawn_export()
if FBX: bpy.ops.export_scene.fbx(filepath=os.path.abspath(FBX), object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=not QUALITY["pro"], add_leaf_bones=False, **(dict(path_mode='COPY', embed_textures=True) if REAL.get('on') or DRAWN else {}))
if FBX and QUALITY['pro']:
    import export_check
    export_check.verify(FBX, report, QUALITY)
json.dump(report, open(os.path.join(OUTDIR, 'report.json'), 'w', encoding='utf8'), indent=1)
print('BUILT', len(OBJ), 'objects', len(report['errors']), 'errors')
