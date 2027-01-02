"""Reads one example model. Run by models.py:  blender -b --factory-startup --disable-autoexec -P model_read.py -- MODEL OUT
Nothing inside the model is run: scripts and drivers in it stay off. Writes model.npz, model.json, pictures and sheet.jpg into OUT."""
import bpy, sys, os, re, json, math, numpy as np
from mathutils import Matrix, Vector
SRC, OUT, *ROOT = sys.argv[sys.argv.index('--') + 1:][:3]; os.makedirs(OUT, exist_ok=True); ext = os.path.splitext(SRC)[1].lower()
bpy.context.preferences.filepaths.use_scripts_auto_execute = False
if ext == '.blend': bpy.ops.wm.open_mainfile(filepath=SRC, use_scripts=False, load_ui=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    {'.fbx': lambda: bpy.ops.import_scene.fbx(filepath=SRC), '.glb': lambda: bpy.ops.import_scene.gltf(filepath=SRC), '.gltf': lambda: bpy.ops.import_scene.gltf(filepath=SRC), '.obj': lambda: bpy.ops.wm.obj_import(filepath=SRC), '.stl': lambda: bpy.ops.wm.stl_import(filepath=SRC), '.ply': lambda: bpy.ops.wm.ply_import(filepath=SRC),
     '.usd': lambda: bpy.ops.wm.usd_import(filepath=SRC), '.usdz': lambda: bpy.ops.wm.usd_import(filepath=SRC), '.usdc': lambda: bpy.ops.wm.usd_import(filepath=SRC)}[ext]()
sc = bpy.context.scene; vl = bpy.context.view_layer
FILES = {}                                                                                     # the pictures that came with it: in its own folder, or right beside it
for r, _, F in (os.walk(ROOT[0]) if ROOT and ROOT[0] else ((d, 0, os.listdir(d)) for d in (os.path.dirname(SRC), os.path.join(os.path.dirname(SRC), 'textures')) if os.path.isdir(d))):
    for f in F:
        if f.lower().endswith(('.png', '.jpg', '.jpeg', '.tga', '.tif', '.tiff', '.bmp', '.exr', '.webp', '.dds')): FILES.setdefault(f.lower(), os.path.join(r, f))
for i in bpy.data.images:                                                                      # pictures that lie beside the model instead of in it
    if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath)):
        n = os.path.basename(i.filepath.replace('\\', '/')).lower()
        if n in FILES: i.filepath = FILES[n]

# ---------- the skeleton: its bones by what they are called
KIT = ['hips', 'spine', 'chest', 'neck', 'head'] + [b + e for e in ('.L', '.R') for b in ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot')]
KNEE = any('knee' in b.name.lower() for a in bpy.data.objects if a.type == 'ARMATURE' for b in a.data.bones)      # leg, knee, ankle instead of thigh, shin, foot
def kit_bone(name):
    n = re.sub(r'^(mixamorig\d*[:_]?|bip\d*[ _]|valvebiped[._]bip01[_ ]?|def[-_ ]|j_(bip|sec|adj)_|armature[_|])', '', name.lower()); side = ''
    if re.search(r'left|(^|[ ._-])l([ ._-]|\d*$)', n): side = '.L'
    if re.search(r'right|(^|[ ._-])r([ ._-]|\d*$)', n): side = '.R'
    k = re.sub(r'left|right|(^|[ ._-])[lr](?=[ ._-]|\d*$)|[^a-z]', '', n); has = lambda *w: any(x in k for x in w)
    if has('ik', 'pole', 'target', 'ctrl', 'root', 'weapon', 'prop') and not has('hips'): return None
    if side:
        if has('toe', 'foot', 'ankle', 'ball'): return 'foot' + side
        if has('thigh', 'upleg', 'upperleg', 'legupper'): return 'thigh' + side
        if k == 'leg' and KNEE: return 'thigh' + side
        if has('shin', 'calf', 'lowerleg', 'leglower', 'knee') or k == 'leg': return 'shin' + side
        if has('forearm', 'lowerarm', 'elbow', 'armlower'): return 'forearm' + side
        if has('hand', 'wrist', 'finger', 'thumb', 'index', 'middle', 'pinky', 'little') or k.startswith('ring'): return 'hand' + side
        if has('upperarm', 'armupper') or k == 'arm': return 'upperarm' + side
        if has('shoulder', 'clavicle', 'collar', 'breast', 'bust'): return 'chest'
        if has('eye', 'brow', 'lid', 'cheek', 'lip', 'mouth', 'ear'): return 'head'
    if has('head', 'face', 'jaw', 'tongue', 'teeth'): return 'head'
    if has('neck'): return 'neck'
    if has('hips', 'pelvis') or k == 'hip': return 'hips'
    if has('chest', 'ribcage'): return 'chest'
    if has('upperbody', 'upperchest'): return 'chest' if 'chest' in k else 'spine'
    if has('spine', 'torso', 'waist', 'abdomen'): return 'spine' if not re.search(r'[1-9]', re.sub(r'^\D*?(?=spine)', '', n).replace('0', '').replace('1', '', 1) if 'spine_0' in n else re.sub(r'spine[_. ]?0*$', '', n)) else 'chest'
    return None
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o.name in vl.objects]; rig = max(arms, key=lambda o: sum(kit_bone(b.name) is not None for b in o.data.bones), default=None); MAP, J = {}, {}
for a in arms: a.data.pose_position = 'REST'
for o in bpy.data.objects:                                                                     # the shapes as they are at rest
    if o.type == 'MESH' and o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks[1:]:
            try: k.value = 0
            except AttributeError: pass
if rig:
    for b in rig.data.bones:
        k = kit_bone(b.name); p = b
        while k is None and p.parent: p = p.parent; k = kit_bone(p.name)
        MAP[b.name] = k or 'hips'
        own = kit_bone(b.name)
        if own and not re.search('twist|roll|helper|adj|corrective|end$', b.name.lower()):
            deep = len(b.parent_recursive)
            if own not in J or deep < J[own][0]: J[own] = (deep, np.array(rig.matrix_world @ b.head_local), np.array(rig.matrix_world @ b.tail_local))
    J = {k: v[1:] for k, v in J.items()}
whole = {'hips', 'neck', 'head', 'upperarm.L', 'forearm.L', 'hand.L', 'thigh.L', 'shin.L', 'foot.L'} <= set(J)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()

# ---------- the pieces
def picture(sock, seen=None):
    "The picture a value comes from, however many nodes lie between."
    seen = seen or set()
    for l in sock.links:
        n = l.from_node
        if n in seen: continue
        seen.add(n)
        if n.type == 'TEX_IMAGE' and n.image: return n.image
        for i in sorted(n.inputs, key=lambda s: ('Color' not in s.name and s.name not in 'AB', s.name.startswith('Fac'))):
            if i.is_linked and (r := picture(i, seen)): return r
    return None
def plain(sock, vc, seen=None):
    "A colour without a picture: what the nodes before it are set to, times the colours painted on the points."
    seen = seen or set()
    for l in sock.links:
        n = l.from_node
        if n in seen: continue
        seen.add(n)
        if n.type in ('VERTEX_COLOR', 'ATTRIBUTE'): return np.array(vc if vc is not None else (.6, .6, .6))
        if n.type == 'RGB': return np.array(n.outputs[0].default_value[:3])
        R = [i for i in n.inputs if i.type == 'RGBA' and (i.is_linked or n.type != 'MIX' or n.data_type == 'RGBA')]; C = [plain(i, vc, seen) if i.is_linked else np.array(i.default_value[:3]) for i in R]
        if C: return np.prod(C, 0) if getattr(n, 'blend_type', '') == 'MULTIPLY' else C[0]
        if (r := next((plain(i, vc, seen) for i in n.inputs if i.is_linked), None)) is not None: return r
    return None
USES = dict(pic='basecolou?r|base_colou?r|albedo|diffuse|diff|colou?r|col|bc|d', normal='normal(?:_?(?:gl|opengl|dx|directx))?|nrm|norm|nor|n', rough='roughness|rough|r', metal='metallic|metalness|metal|m', alpha='opacity|alpha|mask', orm='occlusionroughnessmetallic|orm|arm')
def key(n): n = re.sub(r'\.\d{3}$', '', n.lower()); n = re.sub(r'^(mi|mat|m|t|tx|tex)[_ ]', '', n); return re.sub(r'[^a-z0-9]', '', n).rstrip('s')
SETS = {}
for f, p in FILES.items():
    s = re.sub(r'[_. -](1k|2k|4k|8k|1001|\d{3,4})$', '', os.path.splitext(f)[0])
    for u, r in USES.items():
        if m := re.fullmatch(rf'(.+?)[_. -](?:{r})', s): SETS.setdefault(key(m[1]), {}).setdefault(u, p); break
def loose(p, data=False):
    if not p: return None
    i = bpy.data.images.load(p, check_existing=not data)
    if data: i.colorspace_settings.name = 'Non-Color'
    return i
def channel(sock):
    "Which of the three colours of a picture a number is taken from."
    while sock.links:
        l = sock.links[0]
        if l.from_node.type in ('SEPARATE_COLOR', 'SEPRGB'): return {'R': 0, 'G': 1, 'B': 2}.get(l.from_socket.name[0], 0)
        if not (sock := next((i for i in l.from_node.inputs if i.is_linked), None)): break
    return 0
MATS = []; IDX = {}; PIX = {}
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from studio_quality import settings as quality_settings
quality=quality_settings()
def save_pic(i, name, data=False, most=2048):
    if quality['pro']: most=quality['texture']
    "At most 2048 across."
    if not i or not i.size[0]: return None
    try:
        c = i.copy(); w, h = c.size; k = min(1, most / max(w, h)); k < 1 and c.scale(max(1, round(w * k)), max(1, round(h * k))); s = sc.render.image_settings; f = os.path.join(OUT, name + '.png'); a = np.empty(c.size[0] * c.size[1] * 4, 'f4'); c.pixels.foreach_get(a); data is not False and data is not True and a.reshape(-1, 4).__setitem__((slice(None), slice(0, 3)), a.reshape(-1, 4)[:, [data]].copy()); n = bpy.data.images.new(name, *c.size, alpha=True); n.pixels.foreach_set(a); n.filepath_raw = f; n.file_format = 'PNG'; n.save(); see = float((a[3::4] < .5).mean()); q = max(1, max(c.size) // 512); PIX[name] = a.reshape(c.size[1], c.size[0], 4)[::q, ::q].copy(); mean = [float(x) for x in np.average(a.reshape(-1, 4)[:, :3], 0, a[3::4] + 1e-6)]; mean = mean if data is not False else [x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in mean]; bpy.data.images.remove(n); bpy.data.images.remove(c); return os.path.basename(f), see, mean
    except Exception as e: print('picture', i.name, e); return None
def material(m, vc=None):
    if m is None: return None
    if m.name in IDX: return IDX[m.name]
    k = len(MATS); d = dict(name=m.name, color=[.6, .6, .6], metal=0., rough=.6); IDX[m.name] = k; MATS.append(d)
    if not m.node_tree: d['color'] = list(m.diffuse_color[:3]); return k
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None); any_ = b or next((n for n in m.node_tree.nodes if n.type in ('BSDF_DIFFUSE', 'EMISSION', 'BSDF_TOON', 'GROUP')), None)
    if any_ is None: return k
    c = any_.inputs.get('Base Color') or any_.inputs.get('Color') or next((i for i in any_.inputs if i.type == 'RGBA'), None)
    if c is not None:
        p = save_pic(picture(c), f'm{k}_color') if c.is_linked else None
        if p: d['pic'], d['clear'], d['color'] = p
        elif c.is_linked: q = plain(c, vc); d['color'] = [float(x) for x in q] if q is not None else d['color']
        elif c.type == 'RGBA': d['color'] = list(c.default_value[:3])
    if b:
        for s, t in (('Metallic', 'metal'), ('Roughness', 'rough')):
            if not b.inputs[s].is_linked: d[t] = float(b.inputs[s].default_value)
            elif p := save_pic(picture(b.inputs[s]), f'm{k}_{t}', channel(b.inputs[s]), 1024): d[t + '_pic'], _, q = p; d[t] = q[0]
        n = b.inputs['Normal']; p = save_pic(picture(n), f'm{k}_normal', True) if n.is_linked else None
        if p: d['normal'] = p[0]
        a = b.inputs['Alpha']
        if a.is_linked and (p := save_pic(picture(a), f'm{k}_alpha')): 
            same = c is not None and c.is_linked and picture(c) and os.path.basename(picture(c).filepath) == os.path.basename(picture(a).filepath); by = a.links[0].from_socket.name
            if p[1] > .004 or (f'm{k}_alpha' in PIX and (PIX[f'm{k}_alpha'][..., 3] < .95).mean() > .004): d['alpha'], d['alpha_from'] = p[0], 'Alpha'                                 # it has a fourth channel in use
            elif not same and by != 'Alpha': d['alpha'], d['alpha_from'] = p[0], 'Color'                                                             # a picture of its own, black and white
        elif not a.is_linked: d['see'] = float(a.default_value)
    S = SETS.get(key(m.name), {}) if 'pic' not in d else {}                                     # nothing was joined to it, but pictures with its name came along
    if S.get('pic') and (p := save_pic(loose(S['pic']), f'm{k}_color')):
        d['pic'], clear, d['color'] = p; d['clear'] = clear
        if 'normal' not in d and S.get('normal') and (p := save_pic(loose(S['normal'], True), f'm{k}_normal', True)): d['normal'] = p[0]
        for t, c in (('rough', 1), ('metal', 2)):
            f, c = (S[t], 0) if t in S else (S.get('orm'), c)
            if t + '_pic' not in d and f and (p := save_pic(loose(f, True), f'm{k}_{t}', c, 1024)): d[t + '_pic'], _, q = p; d[t] = q[0]
        if 'alpha' not in d and S.get('alpha') and (p := save_pic(loose(S['alpha'], True), f'm{k}_alpha', 0)) and p[2][0] < .98: d['alpha'], d['alpha_from'] = p[0], 'Color'
        elif 'alpha' not in d and .02 < clear < .98: d['alpha'], d['alpha_from'] = d['pic'], 'Alpha'
    return k
RAW = []; left = 0
for o in list(vl.objects):
    if o.type not in ('MESH', 'CURVE', 'CURVES', 'SURFACE') or o.hide_render or o.name.startswith(('WGT', 'cs_', 'Icosphere')) or not o.visible_get(): continue
    if any(m.type in ('SUBSURF', 'MULTIRES') and max(m.levels if m.type == 'SUBSURF' else 0, getattr(m, 'sculpt_levels', 0)) > 1 for m in getattr(o, 'modifiers', [])):
        for m in o.modifiers:
            if m.type == 'SUBSURF': m.levels = min(m.levels, 1)
        vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    try: me = e.to_mesh()
    except RuntimeError: continue
    if me is None or len(me.polygons) < 4: continue
    if len(me.polygons) > 400000: left += 1; continue
    n = len(me.vertices); V = np.empty(n * 3); me.vertices.foreach_get('co', V); M = np.array(o.matrix_world); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; L = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', L); I = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', I); mi = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', mi); u = me.uv_layers.active; U = np.zeros(len(I) * 2)
    if u: u.data.foreach_get('uv', U)
    if np.linalg.det(M[:3, :3]) < 0:                                                            # a mirrored object has its faces the wrong way round
        at = np.r_[0, np.cumsum(L)]; q = np.concatenate([np.arange(b - 1, a - 1, -1) for a, b in zip(at, at[1:])]); I = I[q]; U = U.reshape(-1, 2)[q].ravel()
    W = np.zeros((n, len(KIT)))
    if rig and o.vertex_groups:
        g = [KIT.index(MAP[x.name]) if x.name in MAP else -1 for x in o.vertex_groups]
        for v in me.vertices:
            for x in v.groups:
                if x.group < len(g) and g[x.group] >= 0: W[v.index, g[x.group]] += x.weight
    if rig and o.parent_type == 'BONE' and o.parent_bone in MAP: W[:, KIT.index(MAP[o.parent_bone])] = 1
    s = W.sum(1); W[s > 0] /= s[s > 0][:, None]
    ca = me.color_attributes.active_color or (me.color_attributes[0] if len(me.color_attributes) else None); vc = None
    if ca and len(ca.data): q = np.empty(len(ca.data) * 4, 'f4'); ca.data.foreach_get('color', q); vc = np.median(q.reshape(-1, 4)[:, :3], 0)
    mats = [material(x.material, vc) for x in o.material_slots] or [None]; RAW.append(dict(name=o.name, V=V, L=L, I=I, U=U.reshape(-1, 2), M=np.minimum(mi, len(mats) - 1), mats=mats, W=W)); e.to_mesh_clear()
if not RAW: print('READ no shapes'); sys.exit(3)
def cut(r, faces, name, mats=None):
    at = np.r_[0, np.cumsum(r['L'])]; lp = np.concatenate([np.arange(at[f], at[f + 1]) for f in faces]); use, inv = np.unique(r['I'][lp], return_inverse=True); k, m = np.unique(r['M'][faces], return_inverse=True); return dict(name=name, V=r['V'][use], L=r['L'][faces], I=inv, U=r['U'][lp], M=m.ravel(), mats=[r['mats'][j] for j in k], W=r['W'][use])
P = []
for r in RAW:                                                                                  # one object made of many materials falls apart into them
    k = [j for j in np.unique(r['M']) if r['mats'][j] is not None]
    if len(k) > 2 or (len(RAW) < 4 and len(k) > 1): P += [cut(r, np.nonzero(r['M'] == j)[0], MATS[r['mats'][j]]['name']) for j in k]
    else: P.append(r)

def under(p):
    "The colour and clearness of the pictures at the middle of each face."
    at = np.r_[0, np.cumsum(p['L'])][:-1]; uv = np.stack([np.add.reduceat(p['U'][:, k], at) / p['L'] for k in (0, 1)], 1); C = np.ones((len(at), 4))
    for j in np.unique(p['M']):
        m = p['mats'][j]; f = p['M'] == j
        if m is None: continue
        t = PIX.get(f'm{m}_color') if 'pic' in MATS[m] else None
        if t is None: C[f, :3] = MATS[m]['color']; continue
        u = uv[f] % 1; C[f] = t[(u[:, 1] * (t.shape[0] - 1)).astype(int), (u[:, 0] * (t.shape[1] - 1)).astype(int)]
        if 'mean' not in MATS[m]: MATS[m]['mean'] = 1
        C[f, :3] = np.where(C[f, :3] < .04045, C[f, :3] / 12.92, ((C[f, :3] + .055) / 1.055) ** 2.4)
    return C
seen_ = {}
for p in P:                                                                                   # many games keep something else than clearness in the fourth channel
    p['C'] = under(p)
    for j in np.unique(p['M']):
        if p['mats'][j] is not None: seen_.setdefault(p['mats'][j], []).append(p['C'][p['M'] == j, 3])
for m, A_ in seen_.items():
    a_ = np.concatenate(A_); d = MATS[m]; d.pop('mean', None)
    if d.get('alpha') and d['alpha_from'] == 'Alpha' and (((a_ > .08) & (a_ < .92)).mean() > .3 or (a_ < .08).mean() > .6): del d['alpha'], d['alpha_from']; print('its fourth channel is not clearness:', d['name'])
def islands(p):
    "Parts of a piece that do not hang together, as a number for each face."
    q = np.unique(np.round(p['V'] / max(np.ptp(p['V'], 0).max(), 1e-9), 5), axis=0, return_inverse=True)[1].ravel()[p['I']]; at = np.r_[0, np.cumsum(p['L'])]; b = np.roll(q, -1); b[at[1:] - 1] = q[at[:-1]]; c = np.arange(q.max() + 1)
    while True:
        m = np.minimum(c[q], c[b]); d = c.copy(); np.minimum.at(d, q, m); np.minimum.at(d, b, m); np.minimum.at(d, c[q], m); np.minimum.at(d, c[b], m); d = d[d]
        if (d == c).all(): return np.unique(c[q[at[:-1]]], return_inverse=True)[1]
        c = d
def is_skin(c): r, g, b = (12.92 * x if x < .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in c); return r > .35 and r > g >= b * .92 and .06 < (r - b) / max(r, 1e-6) < .62 and g / max(r, 1e-6) > .55
PLACES = (('head', ('head', 'neck')), ('body', ('hips', 'spine', 'chest', 'upperarm')), ('arms', ('forearm', 'hand')), ('legs', ('thigh', 'shin')), ('feet', ('foot',)))
if whole:
    Q = []; tall = np.concatenate([p['V'] for p in P if p['W'].any()]); up_ = int(np.abs(J['head'][0] - J['hips'][0]).argmax()); tall = np.ptp(tall[:, up_])
    for p in P:                                                                               # body and clothes in one: taken apart
        if not p['W'].any() or np.ptp(p['V'][:, up_]) < .55 * tall or re.search('hair|skin', p['name'].lower()) or any(k in p['name'] for k in '髪发髮肌'): Q.append(p); continue
        g = islands(p); n = g.max() + 1
        if n < 3: Q.append(p); continue
        at = np.r_[0, np.cumsum(p['L'])]; fw = np.add.reduceat(p['W'][p['I']], at[:-1], axis=0); B_ = {}
        for i in range(n):
            f = np.nonzero(g == i)[0]; w = fw[f].sum(0); t = {k: sum(w[KIT.index(b)] for b in KIT if b.split('.')[0] in bs) for k, bs in PLACES}; c = np.median(p['C'][f, :3], 0); B_.setdefault('skin' if is_skin(c) and len(f) > 30 else max(t, key=t.get), []).append((len(f), i))
        for k, X in B_.items():
            X.sort(reverse=True); big = [i for m, i in X if m > .03 * len(g)][:4] if k != 'skin' else []; rest = [i for _, i in X if i not in big]
            if big and rest:                                                                   # small things go with the large one they lie on
                mid = lambda i: p['V'][p['I'][np.concatenate([np.arange(at[f], at[f + 1]) for f in np.nonzero(g == i)[0]])]]; A_ = {i: mid(i)[::7] for i in big}; own = {i: [i] for i in big}
                for i in rest: c = mid(i).mean(0); own[min(big, key=lambda b: np.linalg.norm(A_[b] - c, axis=1).min())].append(i)
                G_ = list(own.values())
            else: G_ = [[i] for i in big] or [rest]
            for j, I_ in enumerate(G_):
                fs = np.nonzero(np.isin(g, I_))[0]; q = cut(p, fs, f"{p['name']} {k}" + (f' {j + 1}' if len(G_) > 1 else '')); q['C'] = p['C'][fs]; q['as'] = 'body' if k == 'skin' else 'worn'; Q.append(q)
    P = Q

# ---------- 10 units tall, feet on the floor, facing -y, as the kit's figures
if whole: up = J['head'][0] - J['hips'][0]; lft = J['upperarm.L'][0] - J['upperarm.R'][0] if 'upperarm.R' in J else J['upperarm.L'][0] - J['chest' if 'chest' in J else 'hips'][0]
else: up, lft = np.array((0, 0, 1.)), np.array((1., 0, 0))
z = up / np.linalg.norm(up); z = np.eye(3)[np.abs(z).argmax()] * np.sign(z[np.abs(z).argmax()]); x = lft - z * (lft @ z); x = np.eye(3)[np.abs(x).argmax()] * np.sign(x[np.abs(x).argmax()]); y = np.cross(z, x); R = np.stack([x, y, z]); turn = lambda p: p @ R.T
word = lambda t, *w: any(re.search(r'(?<![a-z])' + q, t) for q in w)
CJK = {'上衣': 'top', '衣': 'clothes', '服': 'clothes', '裙': 'skirt', '裤': 'trousers', '鞋': 'shoes', '靴': 'boots', '袜': 'stockings', '手套': 'gloves', '帽': 'hat', '饰': 'ornament', '飾': 'ornament', '髪': 'hair', '发': 'hair', '髮': 'hair', '颜': 'face', '顔': 'face', '脸': 'face', '目光': 'eye light', '目影': 'eye shade', '目': 'eye', '眼': 'eye', '眉': 'brow', '睫': 'lash', '口': 'mouth', '舌': 'tongue', '歯': 'teeth', '齿': 'teeth', '肌': 'skin', '皮肤': 'skin', '身体': 'body', '体': 'body', '武器': 'weapon', '尾': 'tail', '耳': 'ear', '表情': 'expression'}
def english(n):
    for a in sorted(CJK, key=len, reverse=True): n = n.replace(a, f' {CJK[a]} ')
    return n
for p in P: p['name'] = english(p['name'])
def kind(p):
    "What a piece is: by its own name, and only then by its materials."
    if p.get('as'): return p['as']
    if whole and not p['W'].any() and not word(p['name'].lower(), 'body', 'skin', 'hair', 'head', 'face'): return 'held'          # it stands beside the figure
    for t in (p['name'], english(' '.join(MATS[m]['name'] for m in p['mats'] if m is not None))):
        t = re.sub(r'([a-z])([A-Z])', r'\1 \2', t).replace('_', ' ').lower()
        if word(t, 'eye(?! ?patch)', 'iris', 'cornea', 'lash', 'brow', 'teeth', 'tooth', 'tongue', 'gum', 'mouth'): return 'face part'
        if word(t, 'hair', 'bang', 'ponytail', 'fringe', 'braid', 'wig'): return 'hair'
        if word(t, 'sword', 'gun', 'weapon', 'blade', 'staff', 'shield', 'bow(?!s)', 'knife', 'axe'): return 'held'
        if word(t, 'coat', 'shirt', 'dress', 'suit', 'boot', 'shoe', 'glove', 'sock', 'stocking', 'skirt', 'pants', 'trouser', 'jacket', 'armou?r', 'belt', 'hat', 'cape', 'cloak', 'mask', 'face ?mask'): return 'worn'
        if word(t, 'body', 'skin', 'head(?! ?(band|dress|gear|piece|set|phone))', 'face', 'torso', 'base mesh', 'human'): return 'body'
    return 'worn'
for p in P: p['V'] = turn(p['V']); p['kind'] = kind(p)
J = {k: tuple(turn(q) for q in v) for k, v in J.items()}; core = [p for p in P if p['kind'] in ('body', 'face part')] or [p for p in P if p['kind'] != 'held'] or P; A = np.concatenate([p['V'] for p in core]); lo, hi = A[:, 2].min(), A[:, 2].max()
if whole:                                                                                     # from the lowest point of the feet to the top of the skull or its hair, without hats and horns
    f_ = [KIT.index(b) for b in ('foot.L', 'foot.R')]; X = [p['V'][p['W'][:, f_].sum(1) > .5, 2] for p in P]; X = np.concatenate(X); Y = np.concatenate([p['V'][p['W'][:, KIT.index('head')] > .5, 2] for p in P if p['kind'] in ('body', 'hair') or p['kind'] == 'face part' and not any(q['kind'] == 'hair' for q in P)] or [np.zeros(0)])
    if len(X): lo = X.min()
    if len(Y): hi = Y.max()
k = 10 / max(hi - lo, 1e-9); c = np.array(((J['hips'][0][0] if whole else (A[:, 0].min() + A[:, 0].max()) / 2), (J['hips'][0][1] if whole else np.median(A[:, 1])), lo)); fit = lambda q: (q - c) * k
for p in P: p['V'] = fit(p['V'])
J = {n: tuple(fit(q) for q in v) for n, v in J.items()}; A = fit(A)

# ---------- what can be learned from it
D = dict(file=os.path.basename(SRC), rig=bool(whole), bones=KIT, joints={k: [q.round(4).tolist() for q in v] for k, v in J.items()}, materials=MATS, pieces=[], too_large=left)
D['source_rig'] = dict(bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,
    mapped=MAP.get(b.name),deform=b.use_deform) for b in rig.data.bones] if rig else [],
    shapes={o.name:[k.name for k in o.data.shape_keys.key_blocks[1:]]
            for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys},
    materials=[m.name for m in bpy.data.materials])
torso = [KIT.index(b) for b in ('hips', 'spine', 'chest')]; sk = [p for p in P if p['kind'] == 'body']; T_ = lambda L: sum((p['W'][:, torso].sum(1) > .55).sum() for p in L)
dressed = bool(whole and T_(sk) < 60)
if dressed: sk = [p for p in P if p['kind'] in ('worn', 'body')]                               # no bare body: at every height the layer that lies closest
def inner(s, snug):
    "Of a slice through all layers, the points nearest to its middle, all round. snug: at the chest, where layers lie close, the usual one."
    c = np.array((0., (np.percentile(s[:, 1], 5) + np.percentile(s[:, 1], 95)) / 2)); d = s[:, :2] - c; r = np.linalg.norm(d, axis=1); a = ((np.arctan2(d[:, 0], -d[:, 1]) + np.pi) / (2 * np.pi) * 24).astype(int) % 24; m = np.full(24, np.inf)
    for j in np.unique(a[r > .12]): m[j] = np.percentile(r[(a == j) & (r > .12)], 55 if snug else 0)
    return s[(r <= m[a] * (1.03 if snug else 1.12) + .01) & (r > .12)]
if whole and sk:
    B = np.concatenate([p['V'] for p in sk]); W = np.concatenate([p['W'] for p in sk]); T = W[:, torso + [KIT.index('thigh.L'), KIT.index('thigh.R')]].sum(1) > .55; hz, nz = J['thigh.L'][0][2], J['neck'][0][2]; Z = np.linspace(hz - .1, nz, 40); H = np.full((40, 3), np.nan); out_ = np.full(40, np.nan)
    for i, q in enumerate(Z):
        s = B[T & (np.abs(B[:, 2] - q) < .09)]
        if len(s) > 6: out_[i] = np.percentile(s[np.abs(s[:, 0]) < .5, 1], 3) if dressed and (np.abs(s[:, 0]) < .5).sum() > 6 else s[:, 1].min()
        if dressed and len(s) > 24: s = inner(s, (q - hz) / (nz - hz) > .5)
        if len(s) > 6: H[i] = np.abs(s[:, 0]).max(), s[:, 1].min(), s[:, 1].max()
    if np.isfinite(H).all(1).sum() > 20:
        ok = np.isfinite(H).all(1); H = np.stack([np.interp(Z, Z[ok], H[ok, i]) for i in range(3)], 1); H = np.stack([np.convolve(np.pad(H[:, i], 2, 'edge'), (.1, .2, .4, .2, .1), 'valid') for i in range(3)], 1) if dressed else H; f = (Z - hz) / (nz - hz); mid = (f > .25) & (f < .6); wi = np.nonzero(mid)[0][H[mid, 0].argmin()]; up_ = (f > .55) & (f < .9); rad = lambda b, a0, a1: (lambda s, a, e: float(np.percentile(np.linalg.norm(s - a - np.clip(((s - a) @ (e - a)) / ((e - a) @ (e - a)), 0, 1)[:, None] * (e - a), axis=1), 35 if dressed else 60)) if len(s) > 8 else None)(B[W[:, KIT.index(b)] > .7], J[a0][0], J[a1][0])
        proud = max(0., float(H[wi, 1] - (np.nanmin(out_[up_]) + (.04 if dressed else 0)))); head_ = 10 - J['head'][0][2]; ar, le = rad('upperarm.L', 'upperarm.L', 'forearm.L'), rad('thigh.L', 'thigh.L', 'shin.L'); cl = lambda x, a, b: round(float(np.clip(x, a, b)), 2)
        D['body'] = dict(legs=cl(hz - .32, 4.8, 5.9), waist=cl(H[wi, 0], .38, .95), hip=cl(H[f < .3, 0].max(), .6, 1.15), chest=cl(H[up_, 0].mean() * .92, .45, .95), bust=cl(1.6 * (proud / .38) ** 1.33 if proud > .06 else 0, 0, 2.6), shoulder=cl(J['upperarm.L'][0][0] + (ar or .18), .65, 1.25), **({'arm': cl(ar * 1.05, .13, .30)} if ar else {}), **({'leg': cl(le * 1.05, .34, .62)} if le else {})); D['profile'] = [[round(float(a), 3) for a in (q, *h)] for q, h in zip(Z, H)]
def shades(p, m):
    "Its main colours: of each material, or the two that cover most of its picture."
    if len(m) != 1 or 'pic' not in MATS[m[0]]: return [np.median(p['C'][np.isin([-1 if p['mats'][j] is None else p['mats'][j] for j in p['M']], [x]), :3], 0) if 'pic' in MATS[x] else MATS[x]['color'] for x in m[:3]]
    c = p['C'][p['C'][:, 3] > .3, :3] if (p['C'][:, 3] > .3).sum() > 9 else p['C'][:, :3]; l = c.sum(1); a = [np.median(c[l >= np.median(l)], 0), np.median(c[l < np.median(l)], 0)] if len(c) > 9 else [c.mean(0)]; return a if len(a) > 1 and np.abs(np.sqrt(a[0]) - np.sqrt(a[1])).max() > .18 else a[:1]
npz = {}
tidy = lambda n: re.sub(r'\s+', ' ', re.sub(r'[_.]+', ' ', re.sub(r'^(SM|SK|M|MI|mesh|geo)_', '', n))).strip()[:40] or 'piece'; seen = set()
for i, p in enumerate(sorted(P, key=lambda p: -len(p['L']))):
    n = tidy(p['name']); b = n; j = 2
    while n.lower() in seen: n = f'{b} {j}'; j += 1
    seen.add(n.lower()); w = p['W'].sum(0); on = [KIT[q] for q in np.argsort(-w)[:3] if w[q] > .08 * max(w.sum(), 1e-9)]; m = [x for x in dict.fromkeys(p['mats'][q] for q in np.unique(p['M'])) if x is not None]
    D['pieces'].append(dict(id=i, name=n, kind=p['kind'], on=on, lo=p['V'].min(0).round(2).tolist(), hi=p['V'].max(0).round(2).tolist(), faces=int(len(p['L'])), mats=[x if x is not None else -1 for x in p['mats']], colors=[[round(float(q), 3) for q in c] for c in shades(p, m)]))
    npz.update({f'{i}/V': p['V'].astype('f4'), f'{i}/L': p['L'].astype('u2'), f'{i}/I': p['I'].astype('u4'), f'{i}/U': p['U'].astype('f4'), f'{i}/M': p['M'].astype('u1'), f'{i}/W': p['W'].astype('f2')}); p['name'] = n
np.savez_compressed(os.path.join(OUT, 'model.npz'), **npz)

# ---------- a sheet: the whole from the front and the back, and the largest pieces by themselves
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; tex = {}
for i, m in enumerate(MATS):
    q = bpy.data.materials.new(m['name']); q.use_nodes = True; N = q.node_tree; b = N.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*m['color'], 1); b.inputs['Metallic'].default_value = m['metal'] * .6; b.inputs['Roughness'].default_value = max(m['rough'], .35)
    if 'pic' in m: t = N.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(OUT, m['pic'])); N.links.new(t.outputs[0], b.inputs['Base Color'])
    for t_, s_ in (('rough_pic', 'Roughness'), ('metal_pic', 'Metallic')):
        if t_ in m: t = N.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(OUT, m[t_])); t.image.colorspace_settings.name = 'Non-Color'; N.links.new(t.outputs[0], b.inputs[s_])
    if 'alpha' in m: t = N.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(OUT, m['alpha'])); N.links.new(t.outputs[m['alpha_from']], b.inputs['Alpha']); q.surface_render_method = 'DITHERED'
    elif m.get('see', 1) < 1: b.inputs['Alpha'].default_value = max(m['see'], .15); q.surface_render_method = 'BLENDED'
    tex[i] = q
O = {}
for p in P:
    me = bpy.data.meshes.new(p['name']); at = np.r_[0, np.cumsum(p['L'])]; me.from_pydata(p['V'].tolist(), [], [p['I'][a:b].tolist() for a, b in zip(at, at[1:])]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); [me.materials.append(tex.get(m)) for m in p['mats']]
    if len(me.loops) == len(p['U']): me.uv_layers.new().data.foreach_set('uv', p['U'].astype('f4').ravel()); me.polygons.foreach_set('material_index', p['M'].astype(int).tolist())
    me.update(); o = bpy.data.objects.new(p['name'], me); sc.collection.objects.link(o); O[p['name']] = o
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .56, .6, 1); s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 3; s.data.angle = .3; sc.collection.objects.link(s); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 500; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False; sc.eevee.taa_render_samples = 12; shots = []
def shot(name, show, back, px, py):
    for n, o in O.items(): o.hide_render = n not in show
    q = np.concatenate([np.array(O[n].bound_box) for n in show]); lo, hi = q.min(0), q.max(0); mid = (lo + hi) / 2; d = Vector((.45, -1, .18) if not back else (-.45, 1, .18)).normalized(); cam.location = Vector(mid) + d * 60; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); s.rotation_euler = (-(d + Vector((.5, 0, .7)))).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = max((hi[2] - lo[2]) * max(1, px / py), np.hypot(hi[0] - lo[0], hi[1] - lo[1]) * max(1, py / px)) * 1.08; sc.render.resolution_x, sc.render.resolution_y = px, py; f = os.path.join(OUT, name + '.png'); sc.render.filepath = f; bpy.ops.render.render(write_still=True); shots.append(name)
every = [p['name'] for p in P if p['kind'] != 'held'] or [p['name'] for p in P]; shot('front', every, False, 420, 760); shot('back', every, True, 420, 760)
for q in [q for q in D['pieces'] if q['kind'] in ('hair', 'worn', 'held')][:12]: shot(f'piece{q["id"]}', [q['name']], False, 300, 300)
json.dump(D, open(os.path.join(OUT, 'model.json'), 'w', encoding='utf8'), indent=1); print('READ', len(P), 'pieces', 'rig' if whole else 'no rig')
