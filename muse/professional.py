"""Blender-side part commands, evaluated in build.py's namespace."""
def _points_of(o):
    v = np.empty((len(o.data.vertices),3),dtype='f4')
    o.data.vertices.foreach_get('co',v.ravel())
    return v

def _brush(o,center,radius,delta):
    v = _points_of(o)
    _need(np.all(np.asarray(radius)>0),'positive brush radius required')
    t = np.clip(1-np.linalg.norm((v-center)/radius,axis=1),0,1)
    _need(t.max()>0,'brush missed the mesh')
    return (t*t*(3-2*t))[:,None]*np.asarray(delta)

def sculpt(name,center,radius,delta):
    o = OBJ[name]['o']
    d = _brush(o,center,radius,delta)
    keys = o.data.shape_keys
    if keys:
        for k in keys.key_blocks:
            x = np.empty_like(d,dtype='f4')
            k.data.foreach_get('co',x.ravel())
            k.data.foreach_set('co',(x+d).astype('f4').ravel())
    o.data.vertices.foreach_set('co',(_points_of(o)+d).astype('f4').ravel())
    o.data.update()

def expression(name,center,radius,delta,mesh='Head'):
    o=OBJ[mesh]['o']
    d=_brush(o,center,radius,delta)
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    k=o.shape_key_add(name=name,from_mix=False)
    k.value=0.0
    k.data.foreach_set('co',(_points_of(o)+d).astype('f4').ravel())

def gradient(name,bottom_hex,top_hex,highlight=0.):
    o=OBJ[name]['o']
    z=_points_of(o)[:,2]
    u=((z-z.min())/max(float(np.ptp(z)),1e-6))[:,None]
    c=(1-u)*_col(bottom_hex)+u*_col(top_hex)
    c+=(1-c)*highlight*np.exp(-((u-.68)/.07)**2)
    attr=o.data.color_attributes.get('Col')
    _need(attr and attr.domain=='POINT','gradient needs point colours')
    attr.data.foreach_set('color',np.c_[c,np.ones(len(z))].astype('f4').ravel())

def hair_lock(name,points,widths,root,tip):
    strand(name,points,widths,root)
    HAIRS[name]='locks'
    gradient(name,tip,root,.22)

def raised_seam(name,points,color,radius=.008,bone='auto'):
    tube(name,points,radius,color,mat='cloth',bone=bone,outline=0,around=8)

def textile(name,base_hex,accent_hex,repeats=8,pattern='diamond'):
    o=OBJ[name]['o']
    me=o.data
    if not me.uv_layers:
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active=o
        bpy.ops.object.mode_set(mode='EDIT')
        try:
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(island_margin=.015)
        finally: bpy.ops.object.mode_set(mode='OBJECT')
        me.uv_layers.active.name='UVMap'
    n=min(2048,QUALITY['texture']//2)
    u=np.arange(n,dtype='f4')[None,:]/n*repeats
    v=u.T
    if pattern=='stripe': d=(u+v)%1
    elif pattern=='scallop': d=(v+.25*np.cos(2*np.pi*u))%1
    else: d=np.minimum((u+v)%1,(u-v)%1)
    mix=np.clip((.085-d)*n/max(1,repeats),0,1)
    rgba=np.ones((n,n,4),'f4')
    for i,(a,b) in enumerate(zip(_col(base_hex),_col(accent_hex))):
        rgba[:,:,i]=a+(b-a)*mix
    img=bpy.data.images.new(name+' woven',n,n)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    mat=bpy.data.materials.new(name+' patterned')
    mat.use_nodes=True
    nt=mat.node_tree
    pic=nt.nodes.new('ShaderNodeTexImage')
    pic.image=img
    mat['pic_node']=pic.name
    bs=nt.nodes.get('Principled BSDF')
    nt.links.new(pic.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.52
    bs.inputs['Sheen Weight'].default_value=.25
    me.materials[0]=mat

class OuterDone(Exception): pass
def outer_layer():
    if VARIANT=='inner': raise OuterDone()

_face_tracks={}
def facial_track(name,points):
    _need(points and all(t>=0 and 0<=v<=1 for t,v in points),'give seconds and values in 0 to 1')
    _face_tracks[name]=sorted(points)

def animate_face():
    tracks=dict(_face_tracks)
    if 'Blink' not in tracks and not any('blink' in n.lower() for n in tracks):
        tracks['Blink']=[(t+dt,v) for t in np.arange(1.4,MO['frames']/FPS-.22,3.6)
                         for dt,v in [(0.,0.),(.07,1.),(.19,0.)]]
    used=set()
    for q in OBJ.values():
        keys=q['o'].data.shape_keys
        if not keys: continue
        for n,points in tracks.items():
            k=keys.key_blocks.get(n)
            if k is None: continue
            used.add(n)
            for t,v in points:
                k.value=v
                k.keyframe_insert('value',frame=1+round(t*FPS))
            k.value=0
    for n in set(_face_tracks)-used: report['warnings'].append('No facial target named '+n)

def illustrated_face():
    # Deform the drawn features with the same landmark system used by forms.py.
    if REAL.get('on') or 'Eyes and mouth' not in OBJ or not LAND: return
    o=OBJ['Eyes and mouth']['o']
    if not o.data.shape_keys or 'eye' not in LAND: return
    pts=_points_of(o)
    x,y,z=pts.T
    mid=LAND['eye']
    eye=(abs(z-mid)<.20)&(abs(x)>.08)&(abs(x)<.64)
    lip=(z<mid-.23)&(abs(x)<.21)&(z>LAND.get('chin',mid-.8)+.04)
    def add(n,delta):
        if n in o.data.shape_keys.key_blocks or not np.any(delta): return
        p=pts.copy()
        p[:,2]+=delta
        key=o.shape_key_add(name=n,from_mix=False)
        key.value=0.0
        key.data.foreach_set('co',p.ravel())
    close=(mid-.04-z)*eye*.96
    add('Blink',close)
    add('Blink left',close*(x>0))
    add('Blink right',close*(x<0))
    if lip.any():
        cy=float(np.median(z[lip]))
        add('Smile',.065*lip*np.clip(abs(x)/.16,0,1)**2)
        add('Mouth open',np.where(z<cy,-.06,.018)*lip)
        add('Mouth O',np.where(z<cy,-.04,.03)*lip)
        add('Mouth U',np.where(z<cy,-.025,.012)*lip)

def facial_channels():
    illustrated_face()
    # Blend the authored lip and blink targets where available.
    mixes={'vrc.v_aa':{'Mouth open':.95},'vrc.v_oh':{'Mouth O':.85,'Mouth open':.36},
           'vrc.v_ou':{'Mouth U':.9},'vrc.v_ih':{'Smile':.4,'Mouth open':.25},
           'vrc.v_E':{'Stretch left':.55,'Stretch right':.55,'Mouth open':.36},
           'jawOpen':{'Mouth open':1},'eyeBlinkLeft':{'Blink left':1},'eyeBlinkRight':{'Blink right':1}}
    for label,weights in {'sil':(0,0,0),'PP':(0,.12,0),'FF':(.12,0,.2),'TH':(.21,0,.07),
                          'DD':(.28,0,.08),'kk':(.44,.07,0),'CH':(.12,.52,0),'SS':(.09,0,.35),
                          'nn':(.16,.04,.15),'RR':(.23,.31,0)}.items():
        mixes['vrc.v_'+label]=dict(zip(('Mouth open','Mouth U','Smile'),weights))
    mixes.update(Angry={'Brow stern left':1,'Brow stern right':1},Sad={'Brows sad':1},
                 mouthFunnel={'Mouth O':1},mouthPucker={'Mouth U':1},cheekPuff={'Cheeks puffed':1})
    for q in OBJ.values():
        o=q['o']
        if not o.data.shape_keys: continue
        keys=o.data.shape_keys.key_blocks
        base=np.empty_like(_points_of(o))
        keys[0].data.foreach_get('co',base.ravel())
        for name,mix in mixes.items():
            if name=='vrc.v_E' and 'Stretch left' not in keys: mix={'Smile':.68,'Mouth open':.35}
            if name in keys or not all(k in keys for k in mix): continue
            pts=base.copy()
            for k,w in mix.items():
                a=np.empty_like(base)
                keys[k].data.foreach_get('co',a.ravel())
                pts+=(a-base)*w
            key=o.shape_key_add(name=name,from_mix=False)
            key.value=0.0
            key.data.foreach_set('co',pts.ravel())

def correct_bends(o,rig):
    pts=_points_of(o)
    for end in ('forearm.L','forearm.R','shin.L','shin.R'):
        if end not in o.vertex_groups: continue
        a,b,parent=JOINTS[end]
        if parent not in o.vertex_groups: continue
        axis=b-a
        length=np.linalg.norm(axis)
        axis=axis/max(length,1e-6)
        delta=pts-a
        radial=delta-(delta@axis)[:,None]*axis
        falloff=np.maximum(0,1-(delta*delta).sum(1)/max(.001,(length*.24)**2))**2
        if not np.any(falloff): continue
        if not o.data.shape_keys: o.shape_key_add(name='Basis')
        k=o.shape_key_add(name='Bend '+end,from_mix=False)
        k.value=0.0
        k.data.foreach_set('co',(pts+.15*radial*falloff[:,None]).astype(np.float32).ravel())
        d=k.driver_add('value').driver
        var=d.variables.new()
        var.name='angle'
        var.type='TRANSFORMS'
        t=var.targets[0]
        t.id=rig
        t.bone_target=end
        t.transform_space='LOCAL_SPACE'
        t.rotation_mode='SWING_TWIST_Y'
        t.transform_type='ROT_W'
        d.expression='min(1,max(0,(abs(angle)-0.25)/1.5))'
        report.setdefault('joint_correctives',[]).append(o.name+' '+end)

def controls(r):
    # Optional IK starts at zero influence to preserve FK motion and neutral pose.
    if not r: return
    for end in ('forearm.L','forearm.R','shin.L','shin.R'):
        pb=r.pose.bones.get(end)
        if not pb: continue
        target=bpy.data.objects.new('IK '+end,None)
        sc.collection.objects.link(target)
        target.empty_display_type='CUBE'
        target.empty_display_size=.11
        target.location=r.matrix_world@pb.tail
        target.hide_render=True
        con=pb.constraints.new('IK')
        con.name='Muse IK (raise influence to pose)'
        con.target=target
        con.chain_count=2
        con.use_stretch=False
        con.influence=0

def game_weights():
    # Run on the export copy only. Keep masks and other non-bone groups intact.
    if not rig: return
    changed=0
    for q in OBJ.values():
        o=q['o']
        valid={g.index:g for g in o.vertex_groups if g.name in rig.data.bones}
        for v in o.data.vertices:
            influences=sorted(((x.weight,x.group) for x in v.groups if x.group in valid and x.weight>0),reverse=True)
            if not influences: continue
            total=sum(w for w,g in influences[:4])
            if len(influences)<=4 and abs(total-1)<.0001: continue
            for w,g in influences[4:]: valid[g].remove([v.index])
            for w,g in influences[:4]: valid[g].add([v.index],w/total,'REPLACE')
            changed+=1
    report['quality']['export_weights_normalized']=changed

def inspect_rig():
    counts=dict(meshes=len(OBJ),bones=len(rig.data.bones) if rig else 0,unweighted=0,
                over_four=0,without_uv=0,degenerate=0,shapes=[],materials=0)
    materials=set()
    for q in OBJ.values():
        o=q['o']
        me=o.data
        materials.update(m.name for m in me.materials if m)
        counts['without_uv']+=int(not me.uv_layers)
        if me.shape_keys: counts['shapes']+= [k.name for k in me.shape_keys.key_blocks[1:]]
        if not np.isfinite(_points_of(o)).all(): report['errors'].append(o.name+' has nonfinite vertices')
        counts['degenerate']+=sum(p.area<1e-12 for p in me.polygons)
        if rig and o.find_armature():
            valid={g.index for g in o.vertex_groups if g.name in rig.data.bones}
            for v in me.vertices:
                n=sum(g.group in valid and g.weight>1e-5 for g in v.groups)
                counts['unweighted']+=int(n==0)
                counts['over_four']+=int(n>4)
    counts['shapes']=sorted(set(counts['shapes']))
    counts['materials']=len(materials)
    if counts['unweighted']: report['warnings'].append(str(counts['unweighted'])+' unweighted vertices')
    if QUALITY['target'] in ('all','vrchat','game') and counts['over_four']:
        report['warnings'].append(str(counts['over_four'])+' vertices exceed four bone influences')
    report['quality']=counts

API.update(facial_track=facial_track,joint_rig=skeleton,sculpt=sculpt,expression=expression,gradient=gradient,textile=textile,hair_lock=hair_lock,
           raised_seam=raised_seam,outer_layer=outer_layer)
if QUALITY['reuse']!='adapt': API.pop('piece',None)

