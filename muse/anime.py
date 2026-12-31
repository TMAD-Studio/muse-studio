# The anime style. Run by build.py after real.py and pieces.py, inside its namespace. anime(...) in 10_body.py switches it on; without it only example pieces on cartoon figures use the shading below.
# The sculpted body and hands of the realistic style, with the drawn head of the cartoon style, and light that falls in clean steps as in anime games: a lit tone, a warmer edge, a cooler shadow, a thin line round everything.
def _toonmat(name, base=None, edge=(.96, .80, .78), shade=(.66, .56, .72), lo=.20, hi=.27, line=None, metal=0., rough=.6, rim=.10, soft=.0, calm=None):
    "Drawn light on a colour or a picture. edge, shade: what the colour is multiplied with where the light ends and in the shadow."
    n = _Net(name); N, L = n.N, n.L; N.remove(n.b); d = N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1); s = N.new('ShaderNodeShaderToRGB'); L.new(d.outputs[0], s.inputs[0]); r = N.new('ShaderNodeValToRGB'); L.new(s.outputs[0], r.inputs[0]); e = r.color_ramp.elements
    w = hi - lo + soft; e[0].position = lo; e[0].color = (*shade, 1); e[1].position = hi + soft; e[1].color = (1, 1, 1, 1); x = e.new(lo + w * .45); x.color = (*edge, 1)
    c = base if base is not None else n.attr('Col'); out = n.mix(c, r.outputs[0], n.math('SUBTRACT', 1., n.attr(calm, 'Fac')) if calm else 1., 'MULTIPLY')
    if rim: f = N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = .35; k = n.math('MULTIPLY', n.span(f.outputs['Facing'], .62, .70, 0, 1), n.span(s.outputs[0], hi, hi + .05, 0, rim)); out = n.mix(out, n.mix(c, (1, 1, 1), .45), k)          # a light edge on the lit side
    if hasattr(metal, 'is_output') or metal > .3:                                               # metal: a dark and a bright band that wander with the view
        g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .22; s2 = N.new('ShaderNodeShaderToRGB'); L.new(g.outputs[0], s2.inputs[0]); b = n.mix(n.mix(c, (.42, .42, .52), 1., 'MULTIPLY'), n.mix(c, (1, 1, 1), .55), n.span(s2.outputs[0], .22, .55, 0, 1)); out = n.mix(out, b, n.math('MULTIPLY', metal, .7))
    elif not hasattr(rough, 'is_output') and rough < .35:
        g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .25; s2 = N.new('ShaderNodeShaderToRGB'); L.new(g.outputs[0], s2.inputs[0]); out = n.mix(out, (1, 1, 1), n.span(s2.outputs[0], .75, .95, 0, .16))
    m = N.new('ShaderNodeEmission'); L.new(out, m.inputs[0]); L.new(m.outputs[0], n.o.inputs[0]); n.em = m; n.m['line_mat'] = line or LINE; return n
def _inked(o, thick):
    "The thin line round a piece."
    if not thick or o.modifiers.get('Outline'): return
    k = len(o.data.materials); o.data.materials.append(o.data.materials[0].get('line_mat') or LINE); q = o.modifiers.new('Outline', 'SOLIDIFY'); q.thickness = thick; q.offset = 1; q.use_flip_normals = True; q.use_rim = False; q.material_offset = k
    me = o.data; e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); le = np.empty(len(me.loops), int); me.loops.foreach_get('edge_index', le); n = np.bincount(le, minlength=len(e)); w = np.ones(len(me.vertices)); w[e[n == 1].ravel()] = 0
    if (w == 0).any():                                                                         # no line along an open edge: it would cut across what the piece lies on
        for _ in range(2): m = np.ones(len(w)); np.minimum.at(m, e[:, 0], w[e[:, 1]] + .45); np.minimum.at(m, e[:, 1], w[e[:, 0]] + .45); w = np.minimum(w, m)
        g = o.vertex_groups.new(name='Line'); [g.add(np.nonzero(np.isclose(w, x))[0].tolist(), float(x), 'REPLACE') for x in np.unique(np.round(w, 2)) if x > 0]; q.vertex_group = 'Line'
def _holes(n, a):
    "Lets the picture's holes through a drawn material."
    t = n.N.new('ShaderNodeBsdfTransparent'); x = n.N.new('ShaderNodeMixShader'); n.put(x.inputs[0], a); n.L.new(t.outputs[0], x.inputs[1]); n.L.new(n.em.outputs[0], x.inputs[2]); n.L.new(x.outputs[0], n.o.inputs[0]); n.m.surface_render_method = 'DITHERED'; n.m.use_transparent_shadow = True

def _calm(o, w):
    "Where w is 1 the skin keeps one calm tone from every side, like the drawn face."
    o.data.attributes.new('Calm', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(w, 'f4'))
_real_figure = realistic
def anime(skin="f8dccb", shoulder=.80, chest=.56, bust=1.1, waist=.47, hip=.82, arm=.165, leg=.41, head=1.10, legs=5.55, heel=0, neck=.88, seat=1.0):
    "The anime style of modern games: a sculpted slender body, a drawn face with large eyes, light in clean steps. The same values as figure()."
    keep = {k: MATS[k] for k in MATS}; _real_figure(skin=skin, shoulder=shoulder, chest=chest, bust=bust, waist=waist, hip=hip, arm=arm, leg=leg, head=head, legs=legs, heel=heel, neck=neck, seat=seat); MATS.clear(); MATS.update(keep); c = _col(skin); REAL.update(on=False, anime=True)
    warm = np.clip(c * (.80, .52, .50) / np.maximum(c, 1e-3), 0, 1); sk = _toonmat('Anime skin', edge=(.98, .70, .62), shade=tuple(warm), lo=.16, hi=.23, line=LSKIN, rim=.0, calm='Calm').m; MATS['skin'] = sk
    bpy.data.objects.remove(OBJ.pop('Head')['o']); chin = FIG['chin']; s = FIG['sc']; nk = LAND['neck']
    for n in ('Body', 'Hand.L', 'Hand.R'):
        o = OBJ[n]['o']; me = o.data; me.materials.clear(); me.materials.append(sk); V = np.array([v.co for v in me.vertices]); f = (_smooth((V[:, 2] - (nk + .02)) / .2) * (np.abs(V[:, 0]) < .5) * (1 - .35 * _smooth((V[:, 1] - .05) / .2)))[:, None] if n == 'Body' else 0; _calm(o, _smooth((V[:, 2] - (nk - .06)) / .16) * (np.abs(V[:, 0]) < .55) if n == 'Body' else np.zeros(len(V))); col = np.broadcast_to(c * (1 - f * np.array((.20, .40, .46))), (len(V), 3)); me.color_attributes['Col'].data.foreach_set('color', np.c_[col, np.ones(len(V))].astype('f4').ravel()); o.visible_shadow = False; _inked(o, .010 if n == 'Body' else .007)
    q = np.array([v.co for v in OBJ['Body']['o'].data.vertices]); q = q[(np.abs(q[:, 0]) < .5) & (q[:, 2] > chin - .12)]; yc = float((q[:, 1].min() + q[:, 1].max()) / 2); r = float(np.ptp(q[:, 0]) / 2)
    m = M(); _limb(m, [(0, yc + .01, q[:, 2].max() - .16), (0, yc - .03, chin + .12), (0, yc - .08, chin + .40)], np.array([1., .97, .82]) * r, np.array([1., .97, .82]) * r, ref=(0, 1, 0)); m.c = [c * (.80, .60, .54)] * len(m.v); _finish(m, 'Neck', 'skin', 'Clothes', 'neck', 0, False); _calm(OBJ['Neck']['o'], np.ones(len(OBJ['Neck']['o'].data.vertices)))
    _head(c, s, chin, yc - .20); FIG['at'] = 1; at_ = np.array((0, yc - .20, chin)); globals()['_hoff'] = lambda: at_.copy()
    for k, a in dict(cloth={}, silk=dict(rough=.3), leather=dict(rim=.18), suede={}, fur={}, silver=dict(metal=1.), gold=dict(metal=1.)).items(): MATS[k] = _toonmat('Anime ' + k, shade=(.60, .54, .72), edge=(.86, .80, .88), soft=.03, **a).m
    MATS['metal'] = MATS['silver']; globals()['_PAINTED'] = ()
API['anime'] = anime

_real_mat = _example_mat
def _example_mat(M_, i, color, name):
    "Example pieces on a cartoon or anime figure keep their pictures and get drawn light."
    m = _real_mat(M_, i, color, name)
    if REAL.get('on'): return m
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); src = lambda k: b.inputs[k].links[0].from_socket if b.inputs[k].is_linked else None; C_, A_ = src('Base Color'), src('Alpha'); q = M_['materials'][i] if i >= 0 else {}; n = _Net.__new__(_Net); n.m = m; n.N = m.node_tree.nodes; n.L = m.node_tree.links; n.uv = None
    return _drawn_from(n, b, C_ if C_ is not None else tuple(b.inputs['Base Color'].default_value)[:3], A_ if A_ is not None else b.inputs['Alpha'].default_value, src('Metallic') or q.get('metal', 0.), q.get('rough', .6))
def _drawn_from(n, b, c, a, metal, rough):
    N, L = n.N, n.L; out = next(x for x in N if x.type == 'OUTPUT_MATERIAL'); t = _toonmat('t', c if isinstance(c, tuple) else (1, 1, 1), metal=0. if hasattr(metal, 'is_output') else metal, rough=rough); src = t.m.node_tree; new = {}
    for x in src.nodes:                                                                          # the drawn light, moved into the piece's own material
        if x.type == 'OUTPUT_MATERIAL': continue
        y = N.new(x.bl_idname); new[x.name] = y
        for k in ('data_type', 'blend_type', 'operation'):
            if hasattr(x, k): setattr(y, k, getattr(x, k))
        if x.type == 'VALTORGB':
            E = y.color_ramp.elements; F = x.color_ramp.elements; E.new(.5)
            for p, q in zip(E, F): p.position = q.position
            for p, q in zip(E, F): p.color = q.color
        for p, q in zip(x.inputs, y.inputs):
            if hasattr(p, 'default_value') and p.type != 'SHADER': q.default_value = p.default_value
    for l in src.links:
        if l.to_node.type == 'OUTPUT_MATERIAL': continue
        L.new(new[l.from_node.name].outputs[list(l.from_node.outputs).index(l.from_socket)], new[l.to_node.name].inputs[list(l.to_node.inputs).index(l.to_socket)])
    if not isinstance(c, tuple):
        for x in new.values():
            if x.type == 'MIX' and not x.inputs[6].is_linked: L.new(c, x.inputs[6])
    n.m['pic_node'] = c.node.name if not isinstance(c, tuple) else ''; n.m['flat'] = [float(x) for x in c] if isinstance(c, tuple) else [1., 1., 1.]
    bpy.data.materials.remove(t.m); N.remove(b); n.em = next(x for x in new.values() if x.type == 'EMISSION'); n.o = out; n.m['line_mat'] = LINE
    if hasattr(a, 'is_output') or a < 1: _holes(n, a)
    else: L.new(n.em.outputs[0], out.inputs[0])
    return n.m
_real_piece = piece
def piece(model, part, name=None, *a, **k):
    old = set(OBJ); r = _real_piece(model, part, name, *a, **k)
    if not REAL.get('on'):
        for n in set(OBJ) - old:
            o = OBJ[n]['o']; o.visible_shadow = False
            if not any(m.surface_render_method != 'OPAQUE' and m.use_transparent_shadow for m in o.data.materials if m): _inked(o, .007)
    return r

def drawn_export():
    "Other programs do not know drawn light, and many ignore colours at the points. Example pieces go out with their picture on a plain material; everything else gets one picture with all its colours."
    done = {}; g = np.arange(32) / 31; q_ = np.zeros((128, 256, 4), 'f4'); k = np.arange(32768); q_[k // 256, k % 256] = np.stack([g[k >> 10], g[(k >> 5) & 31], g[k & 31], np.ones(32768)], 1); T = os.path.splitext(os.path.abspath(FBX))[0] + ' textures'; os.makedirs(T, exist_ok=True); im = bpy.data.images.new('colours', 256, 128); im.pixels.foreach_set(q_.ravel()); im.filepath_raw = os.path.join(T, 'colours.png'); im.file_format = 'PNG'; im.save(); im.filepath = im.filepath_raw
    def plain(name, pic=None, flat=None, clear=False):
        p = bpy.data.materials.new(name); p.use_nodes = True; N = p.node_tree; b = next(y for y in N.nodes if y.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .2
        if pic: t = N.nodes.new('ShaderNodeTexImage'); t.image = pic; N.links.new(t.outputs[0], b.inputs['Base Color']); clear and N.links.new(t.outputs[1], b.inputs['Alpha'])
        else: b.inputs['Base Color'].default_value = (*flat, 1)
        return p
    for q in OBJ.values():
        o = q['o']; me = o.data; own = [x.material for x in o.material_slots if x.material and 'pic_node' in x.material]; drop = o.modifiers.get('Outline')
        if drop: o.modifiers.remove(drop)                                                   # a line of the drawing, not a part of the model
        if not own and 'Col' in me.color_attributes:
            a = np.empty(len(me.vertices) * 4, 'f4'); c = me.color_attributes['Col']
            if c.domain == 'POINT':
                c.data.foreach_get('color', a); lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); n = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', n); at = np.r_[0, np.cumsum(n)][:-1]; f = np.add.reduceat(a.reshape(-1, 4)[lv, :3], at) / n[:, None]; f = np.clip(f, 0, 1); f = np.where(f < .0031308, f * 12.92, 1.055 * f ** (1 / 2.4) - .055); k = np.round(f * 31).astype(int); k = (k[:, 0] << 10) + (k[:, 1] << 5) + k[:, 2]; uv = np.stack([(k % 256 + .5) / 256, (k // 256 + .5) / 128], 1).repeat(n, 0)
                L_ = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); L_.data.foreach_set('uv', uv.astype('f4').ravel()); me.color_attributes.remove(c); m = done.setdefault('Colours', None) or done.update({'Colours': plain('Colours', im)}) or done['Colours']; me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index', [0] * len(me.polygons)); me.update(); continue
        for x in o.material_slots:
            m = x.material
            if m is None: continue
            if m.name not in done:
                N = m.node_tree.nodes; T_ = [y for y in N if y.type == 'TEX_IMAGE' and y.image]; k = N.get(m['pic_node']) if m.get('pic_node') else None; k = k if k is not None and k.type == 'TEX_IMAGE' else next((y for y in T_ if y.image.colorspace_settings.name == 'sRGB'), None); done[m.name] = plain(m.name + ' plain', k.image if k else None, None if k else list(m.get('flat', (.05, .03, .04))), any(y.type == 'BSDF_TRANSPARENT' for y in N))
            x.material = done[m.name]
