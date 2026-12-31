# Control rig of Cerberus, made by Rigify on the APPROVED model: opens approved/05-outfit.blend, never rebuilds a shape, writes cerberus.blend. Run: ./rig.sh
# Deform bones are "DEF-"+the old name, one straight segment each. Controls: posing.py. Face shapes follow the camera as facing.py says.
import bpy,os,sys,math,io,contextlib,numpy as np
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.abspath(__file__)); sc=bpy.context.scene; ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
FACING={}; exec(open(HERE+'/facing.py',encoding='utf8').read(),FACING); KEYS=FACING['KEYS']
old=bpy.data.objects['Rig']; OB=[o for o in bpy.data.objects if o.type=='MESH']; J={b.name:(np.array(b.head_local),np.array(b.tail_local),b.parent.name if b.parent else None,b.use_connect) for b in old.data.bones}
OPEN=math.radians(26); HALF={'knee':('shin','thigh'),'elbow':('forearm','upperarm')}                      # half-way bones: which one they half follow, and what they hang on
for L in'LR':                                                                                       # the drawn knee joint lies a little behind the line from hip to ankle, so a foot moved by itself bent the knee backwards: .05 before the line now
    a,k=J['thigh.'+L][0],J['shin.'+L][1]; y=a[1]+(k[1]-a[1])*(J['shin.'+L][0][2]-a[2])/(k[2]-a[2])-.05; x=a[0]+(k[0]-a[0])*(J['shin.'+L][0][2]-a[2])/(k[2]-a[2])+(.007 if L=='L' else -.007)      # and it lay as far to the outside: in a crouch her knees went apart by 40 degrees. Now 8
    for q in(J['thigh.'+L][1],J['shin.'+L][0],J['knee.'+L][0]): q[1]=y; q[0]=x
bpy.ops.preferences.addon_enable(module='rigify')
LEAF=.5
FINGERS=('index','middle','ring','little','thumb')
eye=np.array((0,-1.12,8.74)); J['eyes']=(eye,eye+(0,0,.18),'head',False)
def co(o): P=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',P); return P.reshape(-1,3)
ad=bpy.data.armatures.new('Meta'); mo=bpy.data.objects.new('Meta',ad); sc.collection.objects.link(mo); bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=mo; mo.select_set(True)
bpy.ops.armature.rigify_add_color_sets(); BC={}; cs={c.name:i+1 for i,c in enumerate(ad.rigify_colors)}
def bc(n,row,color,title=''): c=ad.collections.new(n); c.rigify_ui_row=row; c.rigify_ui_title=title; c.rigify_color_set_id=color; BC[n]=c
bc('Face',1,cs['Special']); bc('Ears',1,cs['Extra']); bc('Torso',2,cs['Special']); bc('Torso (tweak)',2,cs['Tweak'],'(tweak)')
for L in'LR': bc(f'Arm.{L} (IK)',3,cs['IK']); bc(f'Arm.{L} (FK)',4,cs['FK']); bc(f'Arm.{L} (tweak)',5,cs['Tweak'])
bc('Fingers',6,cs['Extra']); bc('Fingers (each joint)',6,cs['FK'])
for L in'LR': bc(f'Leg.{L} (IK)',7,cs['IK']); bc(f'Leg.{L} (FK)',8,cs['FK']); bc(f'Leg.{L} (tweak)',9,cs['Tweak'])
bc('Hair',10,cs['Extra']); bc('Cape',10,cs['Extra']); bc('Hair (tweak)',11,cs['Tweak']); bc('Cape (tweak)',11,cs['Tweak']); bc('Root',12,cs['Root'])
bpy.ops.object.mode_set(mode='EDIT')
for n,(a,b,p,con) in J.items():
    if n[:-2] in HALF: continue
    e=ad.edit_bones.new(n); e.head=a; e.tail=b
    if p: e.parent=ad.edit_bones[p]; e.use_connect=con and not n.startswith(('neck','upperarm.','thigh.','tail1','cape1','shoulder.','ear.','eyes')) and n[:-2] not in [f+'1' for f in FINGERS]
    s=1 if n[-1]=='L' else -1
    if n.startswith(FINGERS): f=np.array((-s*math.cos(OPEN),0,-math.sin(OPEN))); e.align_roll(Vector(f*(.7 if n[0]=='t' else 1)+np.array((0,.7 if n[0]=='t' else 0,0))))        # curls about its own X, towards the palm
    if n.startswith(('tail','cape','ear')): e.align_roll(Vector((0,-1,0)))
for s,L in((1,'L'),(-1,'R')):
    P=co(bpy.data.objects['Shoe.'+L]); P=P[P[:,2]<.12]; y=float(P[:,1].max()); x=float(P[P[:,1]>y-.15,0].mean()); e=ad.edit_bones.new('heel.'+L); e.head=(x-s*.16,y,0); e.tail=(x+s*.16,y,0); e.parent=ad.edit_bones['foot.'+L]
bpy.ops.object.mode_set(mode='OBJECT'); mp=mo.pose.bones
def rt(n,t,fk=None,tweak=None,**k):
    mp[n].rigify_type=t; q=mp[n].rigify_parameters
    for a,v in k.items(): setattr(q,a,v)
    for nm,c in(('fk',fk),('tweak',tweak)):
        if c: getattr(q,nm+'_coll_refs').add().set_collection(BC[c])
def put(c,*ns):
    for n in ns: BC[c].assign(ad.bones[n])
rt('hips','spines.basic_spine',tweak='Torso (tweak)',fk='Torso (tweak)',pivot_pos=1); rt('neck','spines.super_head',tweak='Torso (tweak)'); put('Torso','hips','spine','chest','neck','head')
one=lambda n,c,w,d=True:(rt(n,'basic.super_copy',make_control=True,make_widget=True,super_copy_widget_type=w,make_deform=d),put(c,n))
chain=lambda q,c:(rt(q[0],'limbs.simple_tentacle',tweak=c+' (tweak)',roll_alignment='manual',copy_rotation_axes=(True,False,True)),put(c,*q))
for L in'LR':
    one('shoulder.'+L,'Torso','shoulder'); one('ear.'+L,'Ears','bone')
    rt('upperarm.'+L,'limbs.arm',f'Arm.{L} (FK)',f'Arm.{L} (tweak)',segments=1,bbones=1); put(f'Arm.{L} (IK)',*[n+'.'+L for n in('upperarm','forearm','hand')])
    rt('thigh.'+L,'limbs.leg',f'Leg.{L} (FK)',f'Leg.{L} (tweak)',segments=1,bbones=1); put(f'Leg.{L} (IK)',*[n+'.'+L for n in('thigh','shin','foot','toe','heel')])
    for f in FINGERS: rt(f'{f}1.{L}','limbs.super_finger',tweak='Fingers (each joint)',primary_rotation_axis='X',bbones=1); put('Fingers',*[f'{f}{i}.{L}' for i in(1,2,3)])
    chain([f'tail{i}.{L}' for i in range(1,6)],'Hair'); chain([f'cape{i}.{L}' for i in(1,2,3)],'Cape')
one('eyes','Face','circle',False)
with contextlib.redirect_stdout(io.StringIO()): bpy.ops.pose.rigify_generate()
rig=bpy.context.object; bpy.data.objects.remove(old); rig.name='Rig'; rig.data.name='Rig'; bpy.data.objects.remove(mo); bpy.data.armatures.remove(ad); PB=rig.pose.bones
for q in rig.data.bones:
    if q.use_deform: q.bbone_segments=1
for q in PB:
    for k,v in(('IK_Stretch',0.),('neck_follow',1.),('head_follow',1.)):
        if k in q.keys(): q[k]=v
rig.show_in_front=True
# ---------- helper bones: half-way knee and elbow for the plates, and three that show which way her head faces
bpy.ops.object.mode_set(mode='EDIT'); eb=rig.data.edit_bones; o_=np.array((0,-.17,8.74))
for L in'LR':
    for n,(f,p) in HALF.items(): e=eb.new(f'DEF-{n}.{L}'); q=eb[f'DEF-{f}.{L}']; e.head=q.head; e.tail=q.tail; e.roll=q.roll; e.parent=eb[f'DEF-{p}.{L}']; e.use_deform=True
for L in'LR':                                                                          # the plate on the back of the hand rolls with it and bends half as far as the wrist does; the ring under it rolls too, but stays square to the arm
    q=eb['DEF-thigh.'+L]; e=eb.new('DEF-leaf.'+L); e.head=q.head; e.tail=q.tail; e.roll=q.roll; e.parent=q.parent; e.use_deform=True      # the gold leaf in the fold of the hip: half of the way of the thigh
    s=1 if L=='L' else -1; e=eb.new('DEF-belt.'+L); e.head=(s*.38,-.5,5.77); e.tail=(s*.38,-.8,5.77); e.parent=eb['DEF-hips']; e.use_deform=True      # the gold leaf on the belt: rides on the hips, out of the way of a raised thigh
    for n in('cord.','DEF-cord.'): e=eb.new(n+L); e.head=(s*.3,.02,5.75); e.tail=(s*1.2,.1,5.42); e.parent=eb['ORG-hips']; e.use_deform=n[0]=='D'      # the gold cord round the hip swings about the line between its two ends
    f,h=eb['DEF-forearm.'+L],eb['DEF-hand.'+L]; u=(f.tail-f.head).normalized()
    for n,p,a,d in(('DEF-cuff.','DEF-forearm.',h.head,True),('DEF-wrist.','DEF-cuff.',h.head,True),('MCH-wrist.','DEF-hand.',h.head,False),('MCH-wristaim.','DEF-forearm.',h.head+u,False)): e=eb.new(n+L); e.head=a; e.tail=a+u*.3; e.roll=f.roll; e.parent=eb[p+L]; e.use_deform=d
for s,L in((1,'L'),(-1,'R')):                                                         # where upper arm and thigh are in the approved picture: how far a limb is from there drives the joint fixes
    for n,f,p in(('STILL-upperarm.','upperarm.','DEF-chest'),('STILL-thigh.','thigh.','DEF-hips')):
        q=eb['DEF-'+f+L]; e=eb.new(n+L); M_=(Matrix.Translation(q.head)@Matrix.Rotation(s*OPEN if f[0]=='u' else 0,4,'Y')@Matrix.Translation(-q.head))@q.matrix; e.head=q.head; e.tail=q.tail; e.matrix=M_; e.length=q.length; e.parent=eb[p]; e.use_deform=False
for n,p,a in(('thigh.L','thigh.L',(.5,-.03,4.95)),('thigh.R','thigh.R',(-.5,-.03,4.95)),('belly','spine',(0,-.55,6.5)),('hip.L','hips',(.5,-.03,5.05)),('hip.R','hips',(-.5,-.03,5.05))): e=eb.new('DEF-soft.'+n); e.head=a; e.tail=np.array(a)+(0,-.3,0); e.parent=eb['DEF-'+p]; e.use_deform=True      # flesh: carries a share of every layer there, only shifts
for n,d in(('VIEW_o',(0,0,0)),('VIEW_f',(0,-1,0)),('VIEW_l',(1,0,0))): e=eb.new(n); e.head=o_+np.array(d); e.tail=e.head+Vector((0,0,.1)); e.parent=eb['DEF-head']; e.use_deform=False
bpy.ops.object.mode_set(mode='OBJECT'); PB=rig.pose.bones; CL=rig.data.collections_all
for L in'LR':
    for n,(f,p) in HALF.items(): q=PB[f'DEF-{n}.{L}'].constraints.new('COPY_ROTATION'); q.target=rig; q.subtarget=f'DEF-{f}.{L}'; q.owner_space=q.target_space='LOCAL'; q.influence=.5; CL['DEF'].assign(rig.data.bones[f'DEF-{n}.{L}'])
for L in'LR': q=PB['DEF-leaf.'+L].constraints.new('COPY_ROTATION'); q.target=rig; q.subtarget='DEF-thigh.'+L; q.owner_space=q.target_space='LOCAL'; q.influence=LEAF; CL['DEF'].assign(rig.data.bones['DEF-leaf.'+L])
for L in'LR':
    q=PB['DEF-cord.'+L].constraints.new('COPY_TRANSFORMS'); q.target=rig; q.subtarget='cord.'+L; [CL['DEF'].assign(rig.data.bones[n+L]) for n in('DEF-cord.','DEF-belt.')]; CL['Cape'].assign(rig.data.bones['cord.'+L]); q=PB['cord.'+L]; e=PB['ear.'+L]; q.custom_shape=e.custom_shape; q.lock_location=(True,)*3; q.lock_scale=(True,)*3; q.rotation_mode=e.rotation_mode; q.bone.color.palette=e.bone.color.palette
    if e.bone.color.palette=='CUSTOM': [setattr(q.bone.color.custom,k,getattr(e.bone.color.custom,k)) for k in('normal','select','active')]
for L in'LR':                                                                    # Rigify takes the roll out of upper arm and thigh; the drawn pose has 1.2 degrees of it in the arms, so they keep all of it. A thigh keeps half: hip and knee share it
    for n,i in(('upperarm',1.),('thigh',.5)): q=PB[f'MCH-{n}_tweak.{L}'].constraints.new('COPY_ROTATION'); q.target=rig; q.subtarget=f'ORG-{n}.{L}'; q.influence=i
for L in'LR':
    for n,i in(('cuff.',1.),('wrist.',.5)): q=PB['DEF-'+n+L].constraints.new('COPY_ROTATION'); q.target=rig; q.subtarget='MCH-wrist.'+L; q.influence=i; CL['DEF'].assign(rig.data.bones['DEF-'+n+L])
    q=PB['DEF-cuff.'+L].constraints.new('DAMPED_TRACK'); q.target=rig; q.subtarget='MCH-wristaim.'+L; q.track_axis='TRACK_Y'
    [CL['MCH'].assign(rig.data.bones[n+L]) for n in('MCH-wrist.','MCH-wristaim.')]
for n in('VIEW_o','VIEW_f','VIEW_l','STILL-upperarm.L','STILL-upperarm.R','STILL-thigh.L','STILL-thigh.R'): CL['MCH'].assign(rig.data.bones[n])
# ---------- the parts hang on the new bones with their old weights
for o in OB:
    for g in o.vertex_groups:
        if g.name in J: g.name='DEF-'+g.name; assert g.name in rig.data.bones,g.name
    o.parent=rig; o.matrix_parent_inverse=Matrix()
    for q in o.modifiers:
        if q.type=='ARMATURE': q.object=rig
def setw(o,W):
    "Replace the weights of a part: {bone: weight per point}"
    for g in list(o.vertex_groups):
        if g.name[:4]=='DEF-': o.vertex_groups.remove(g)
    for n,w in W.items():
        g=o.vertex_groups.new(name='DEF-'+n); w=np.round(w,2)
        for x in np.unique(w[w>0]): g.add([int(i) for i in np.nonzero(w==x)[0]],float(x),'REPLACE')
def getw(o):
    W={g.name[4:]:np.zeros(len(o.data.vertices)) for g in o.vertex_groups if g.name[:4]=='DEF-'}; N={g.index:g.name[4:] for g in o.vertex_groups if g.name[:4]=='DEF-'}
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in N: W[N[g.group]][v.index]=g.weight
    return W
D_=bpy.data.objects
def pieces(o):
    "For every point the number of the piece it hangs together with"
    N=len(o.data.vertices); E_=np.empty(len(o.data.edges)*2,int); o.data.edges.foreach_get('vertices',E_); E_=E_.reshape(-1,2); l_=np.arange(N)
    while 1:
        m_=np.minimum(l_[E_[:,0]],l_[E_[:,1]]); k_=l_.copy(); np.minimum.at(k_,E_[:,0],m_); np.minimum.at(k_,E_[:,1],m_); k_=k_[k_]
        if (k_==l_).all(): return l_
        l_=k_
for L in'LR':
    for n in('Thigh strap.','Edge Thigh strap.'): o=D_[n+L]; setw(o,{'thigh.'+L:np.ones(len(o.data.vertices))})                      # stiff silver: it was bent like cloth between hip and leg
    s=1 if L=='L' else -1; c_=np.array(bpy.data.objects['Edge Thigh cord.'+L].bound_box).mean(0)
    for n in('Thigh cord.','Edge Thigh cord.'):                                                   # leaf stiff on its own bone, the silver strip from it up to the belt, the cord from it round to the thigh
        o=D_[n+L]; P=co(o); G=pieces(o); W={k:np.zeros(len(P)) for k in('leaf.'+L,'hips','thigh.'+L)}
        for g in np.unique(G):
            i=G==g; q=P[i]; size=np.ptp(q,axis=0).max(); up=ss((q[:,2]-5.47)/.14); out=ss((np.linalg.norm(q-c_,axis=1)-.08)/.5)
            if 'Edge' in n or (size<.2 and np.linalg.norm(q.mean(0)-c_)<.12): W['leaf.'+L][i]=1
            elif q[:,2].min()>5.3: W['hips'][i]=up; W['leaf.'+L][i]=1-up
            else: W['thigh.'+L][i]=out; W['leaf.'+L][i]=1-out
            print('RIG',o.name,int(i.sum()),q.min(0).round(2),q.max(0).round(2)) if n[0]=='T' and L=='L' else 0
        setw(o,W)
    for n in('Hip cord.','Edge Hip cord.'):
        o=D_[n+L]; P=co(o); G=pieces(o); k=ss((np.abs(P[:,0])-.5)/.45)*(0 if 'Edge' in n else 1)
        for g in np.unique(G):
            i=G==g
            if np.ptp(P[i],axis=0).max()<.35 and P[i][:,1].max()<0: k[i]=0
        fr=(P[:,1]<0)*1.; setw(o,{'cord.'+L:k,'belt.'+L:(1-k)*fr,'hips':(1-k)*(1-fr)})
    w_=[o for o in OB if o.name.endswith('.'+L) and o.name.replace('Edge ','')[:5]=='Wrist']; assert len(w_)>=4,w_
    f_=rig.data.bones['DEF-forearm.'+L]; u_=np.array((f_.tail_local-f_.head_local).normalized()); c_=np.array(rig.data.bones['DEF-hand.'+L].head_local)
    for o in w_:
        N=len(o.data.vertices); l_=pieces(o)
        t_=(co(o)-c_)@u_; W={n:np.zeros(N) for n in('forearm.'+L,'cuff.'+L,'wrist.'+L)}
        for g in np.unique(l_): i=l_==g; W[('forearm.' if t_[i].min()<-.6 else 'cuff.' if t_[i].max()<-.05 else 'wrist.')+L][i]=1                  # plate and straps of the forearm, the ring, the plate over the hand
        print('RIG',o.name,{n:int(w.sum()) for n,w in W.items()}); setw(o,W)                                                                        # it stayed with the forearm, and a hand turned over came through it
    a_,b_=J['tail1.'+L][:2]; u_=(b_-a_)/np.linalg.norm(b_-a_)
    for n in('Twin tail.','Tail lines.'): o=D_[n+L]; W=getw(o); k=ss((co(o)-a_)@u_/.35); setw(o,{**{m:w*k for m,w in W.items()},'head':1-k})   # the first bit stays in the hair tie
# the fine lines on the backs of the ears are part of the hair lines: they go with the ear
o=D_['Strand lines']; P=co(o); n=len(P); up_=np.arange(n)
def root(i):
    while up_[i]!=i: up_[i]=up_[up_[i]]; i=up_[i]
    return i
for e in o.data.edges: a_,b_=root(e.vertices[0]),root(e.vertices[1]); up_[a_]=b_
G_=np.array([root(i) for i in range(n)]); W={'head':np.ones(n)}; cnt=0
from mathutils.bvhtree import BVHTree
def tree(x): return BVHTree.FromPolygons([tuple(p) for p in co(x)],[tuple(f.vertices) for f in x.data.polygons])
hair_=[tree(D_[x]) for x in('Swept hair','Fringe')]
for L in'LR':
    T=tree(D_['Ear.'+L]); w=np.zeros(n); near=np.nonzero(np.linalg.norm(P-(J['ear.'+L][0]+J['ear.'+L][1])/2,axis=1)<.6)[0]
    for g in np.unique(G_[near]):
        i=np.nonzero(G_==g)[0]; d=np.mean([T.find_nearest(P[k])[3] for k in i[::3]]); h=np.mean([min(t.find_nearest(P[k])[3] for t in hair_) for k in i[::3]])
        if d<.02 and d<h: w[i]=1; cnt+=1
    W['ear.'+L]=w; W['head']-=w
setw(o,W); print('RIG ear lines:',cnt)
exec(open(HERE+'/expressions.py',encoding='utf8').read())
# ---------- drivers. Only simple expressions, so they work without allowing scripts in Blender's preferences.
def drive(owner,path,expr,index=None,**vs):
    "vs: ('head',slider) | ('obj',object,property) | ('bone',bone,'LOC_X','WORLD_SPACE') | ('scene',path)"
    d=(owner.driver_add(path) if index is None else owner.driver_add(path,index)).driver; d.type='SCRIPTED'
    for n,v in vs.items():
        q=d.variables.new(); q.name=n
        if v[0]=='bone': q.type='TRANSFORMS'; t=q.targets[0]; t.id=rig; t.bone_target=v[1]; t.transform_type=v[2]; t.transform_space=v[3]
        elif v[0]=='diff': q.type='ROTATION_DIFF'; [(setattr(t,'id',rig),setattr(t,'bone_target',b)) for t,b in zip(q.targets,v[1:])]
        elif v[0]=='scene': q.type='CONTEXT_PROP'; q.targets[0].context_property='ACTIVE_SCENE'; q.targets[0].data_path=v[1]
        else: q.targets[0].id=rig if v[0]=='head' else v[1]; q.targets[0].data_path=f'pose.bones["head"]["{v[1]}"]' if v[0]=='head' else f'["{v[2]}"]'
    d.expression=expr; assert d.is_valid and d.is_simple_expression and len(expr)<256,(path,expr)
H=bpy.data.objects['Head']
def number(name_,expr_,**vs): H[name_]=0.; drive(H,f'["{name_}"]',expr_,**vs)
for a,m in zip('xyz',(0,1,2)): number('d'+a,'(n if t==1 else c-o)+0*frame',n=('scene',f'camera.matrix_world[2][{m}]'),c=('scene',f'camera.matrix_world[3][{m}]'),t=('scene','camera.data.type'),o=('bone','VIEW_o','LOC_'+a.upper(),'WORLD_SPACE'))
B=lambda b,p:{p+a:('bone',b,'LOC_'+a.upper(),'WORLD_SPACE') for a in'xyz'}
number('angle','degrees(atan2(x*(lx-ox)+y*(ly-oy)+z*(lz-oz),x*(fx-ox)+y*(fy-oy)+z*(fz-oz)))',**{k:('obj',H,'d'+k) for k in'xyz'},**B('VIEW_o','o'),**B('VIEW_f','f'),**B('VIEW_l','l'))
g=dict(g=('obj',H,'angle')); S_='smoothstep(51,66,abs(g))'; Q_='smoothstep(0,36,abs(g))'                       # the ramps of facing.py; still.py compares the two
VIEW={1:S_}
for i,e in((2,f'{Q_}*(1-{S_})'),(4,f'{Q_}*(1-smoothstep(55,60,abs(g)))'),(6,f'smoothstep(47,50.5,abs(g))*(1-{S_})')): VIEW[i]=e+'*(g<0)'; VIEW[i+1]=e+'*(g>=0)'
VIEW[8]=f'{S_}*(1-smoothstep(57.6,59.8,abs(g)))'
for i,e in VIEW.items(): number(f'view {i}',e,**g)
for o in OB+[mth]:
    if o.data.shape_keys:
        for k in [k for k in o.data.shape_keys.key_blocks[1:] if k.name in KEYS.values()]: drive(k,'value','v',v=('obj',H,'view %d'%{n:i for i,n in KEYS.items()}[k.name]))
# sliders on the head control, gaze by the eyes control
SLIDERS={'Blink':'Both eyes closed. 0.5 is half-lidded','Blink right':'Her right eye','Blink left':'Her left eye','Happy eyes':'Closed in an upward arc','Wide eyes':'Surprised','Brows up':'','Brows down':'Serious','Brows angry':'','Brows sad':'','Smile':'Closed mouth, corners up','Frown':'Corners down','Grin':'Open smile','Mouth A':'ah','Mouth I':'ee','Mouth U':'oo','Mouth E':'eh','Mouth O':'oh'}
h_=PB['head']
for n,t in SLIDERS.items(): h_[n]=0.; h_.id_properties_ui(n).update(min=0.,max=1.,soft_min=0.,soft_max=1.,description=t)
q=PB['eyes'].constraints.new('LIMIT_LOCATION'); q.owner_space='LOCAL'; q.use_transform_limit=True
for a,v in(('x',.12),('y',.12),('z',0.)): setattr(q,'use_min_'+a,True); setattr(q,'use_max_'+a,True); setattr(q,'min_'+a,-v); setattr(q,'max_'+a,v)
PB['eyes'].lock_rotation=(True,)*3; PB['eyes'].lock_scale=(True,)*3; sg=1 if PB['eyes'].bone.matrix_local.to_3x3().col[0].x>0 else -1; ex={n:('head',n) for n in SLIDERS}
for L in('right','left'):
    lid=dict(a=('head','Blink'),b=('head','Blink '+L),h=('head','Happy eyes')); kx=dict(k=('bone','eyes','LOC_X','LOCAL_SPACE')); kz=dict(k=('bone','eyes','LOC_Y','LOCAL_SPACE')); no='*(1-max(max(a,b),h))'; ST={'':'*max(0,1-2*max(a,b))*(1-h)',' half':'*(1-abs(2*max(a,b)-1))*(1-h)',' shut':'*max(0,2*max(a,b)-1)*(1-h)',' happy':'*(h+0*a+0*b)'}
    look=[(f'Look {n}{t}',f'clamp({e},0,1)'+w,k) for n,e,k in(('left',f'{sg}*k/.12',kx),('right',f'{-sg}*k/.12',kx),('up','k/.12',kz),('down','-k/.12',kz)) for t,w in ST.items()]            # the gaze stays where it is while the lid moves
    for n,e,m in[('Blink half','(1-abs(2*max(a,b)-1))*(1-h)',{}),('Blink','max(0,2*max(a,b)-1)*(1-h)',{}),('Happy','h+0*a+0*b',{}),('Wide','w'+no,dict(w=('head','Wide eyes'))),('Brow down','min(1,d+.45*max(a,b)*(1-h))',dict(d=('head','Brows down')))]+look:      # a brow dips a little with its own eye
        number(f'{n} {L}',e,**lid,**m); ex[f'{n} {L}']=('obj',H,f'{n} {L}')
number('Chin','min(1,'+'+'.join(f'{w}*{c}' for (n,w),c in zip(JAW.items(),'abcde'))+')',**{c:('head',n) for n,c in zip(JAW,'abcde')}); drive(H.data.shape_keys.key_blocks['Chin'],'value','v+0',v=('obj',H,'Chin'))
for L,c in(('right','g>=0'),('left','g<0')): number(f'far {L}',f'smoothstep(55.6,57,abs(g))*({c})',**g); drive(D_['Face paint'].data.shape_keys.key_blocks[f'Shut far {L}'],'value','min(1,3*max(max(a,b),h))*v',a=('head','Blink'),b=('head','Blink '+L),h=('head','Happy eyes'),v=('obj',H,f'far {L}'))
for L,c in(('right','g'),('left','-g')): number(f'forth Brow {L}',f'min(1,4*(a+b+c+d)+2*max(e,f))*(1-smoothstep(46,54,{c}))',**g,a=('head','Brows up'),b=('head','Brows down'),c=('head','Brows angry'),d=('head','Brows sad'),e=('head','Blink'),f=('head','Blink '+L))
number('forth Mouth','min(1,4*('+'+'.join('abcdef'[:len(OPEN_M)])+'))*smoothstep(46,54,abs(g))*(1-smoothstep(72,80,abs(g)))',**g,**{c:('head',n) for c,n in zip('abcdef',OPEN_M)})
for k,n,ax in FORTH_K: drive(k,'value','k*'+('sin' if ax=='x' else 'cos')+'(radians(g))',**g,k=('obj',H,'forth '+n))
for k,n,v in EXPR: drive(k,'value','e*v' if v else 'e+0',e=ex[n],**(dict(v=('obj',H,f'view {v}')) if v else {}))
# ---------- hair, cape and cords swing by themselves: a row of points per chain, each hooked to its bone as posed by hand; swing_nodes.py moves them, the bones of the model then turn towards the points.
# Hooks to single bones, not an armature modifier: with that the rig would wait for itself. Two more points show which way is up for head and hips, pairs of points are the capsules hair and cape keep out of.
exec(open(HERE+'/swing_nodes.py',encoding='utf8').read()); TAIL,CAPE,CORD=(6,.4,.6,.35),(6,.4,.6,.35),(11,.25,.5,.6)      # speed (rad/s), damping, how much it hangs, bend per joint: a tail swings once in about 31 pictures; a real one of her length takes 40
SW=[([f'tail{i}.{L}' for i in range(1,6)],TAIL,24,.2) for L in'LR']+[([f'cape{i}.{L}' for i in(1,2,3)],CAPE,26,.05) for L in'LR']+[(['cord.'+L],CORD,26,0.) for L in'LR']
CAPS=[('head',(0,.05,9.15),(0,.12,8.75),.62),('chest',(0,.05,7.75),(0,-.05,6.7),.55),('spine',(0,0,6.6),(0,-.05,6.1),.45),('hips',(-.3,0,5.45),(.3,0,5.45),.62)]+[(f'{n}.{L}',(s*a[0],)+a[1:],(s*b[0],)+b[1:],r) for L,s in(('L',1),('R',-1)) for n,a,b,r in(('upperarm',(.64,.22,7.77),(1.62,.29,6.58),.27),('forearm',(1.62,.29,6.58),(2.62,.22,5.6),.27),('thigh',(.44,-.03,5.37),(.49,-.03,3.15),.42),('shin',(.49,-.03,3.15),(.46,.07,1.17),.36))]
V_=[]; Hk=[]; CH_=[]
for ns,_,_,_ in SW:
    CH_.append(list(range(len(V_),len(V_)+len(ns)+1)))
    for i in range(len(ns)+1): b=rig.data.bones['DEF-'+ns[min(i,len(ns)-1)]]; V_.append(tuple(b.head_local if i<len(ns) else b.tail_local)); Hk.append(('ORG-' if ns[0][:4]!='cord' else '')+ns[min(i,len(ns)-1)])
assert len(V_)==24
for n,z in(('head',8.4),('hips',5.4)): V_+=[(0,0,z),(0,0,z+1)]; Hk+=['ORG-'+n]*2
for n,p,q,r in CAPS: V_+=[p,q]; Hk+=['ORG-'+n]*2
S0=len(V_); T_=(31.,.35,.08); SOFT={'thigh.L':('DEF-thigh.L',(.5,-.03,4.95),(*T_,S0)),'thigh.R':('DEF-thigh.R',(-.5,-.03,4.95),(*T_,S0+1)),'belly':('DEF-spine',(0,-.55,6.5),(33.,.4,.03,S0+2)),'hip.L':('DEF-hips',(.5,-.03,5.05),(*T_,S0)),'hip.R':('DEF-hips',(-.5,-.03,5.05),(*T_,S0+1))}      # flesh: bone it hangs on, middle, (speed 5 a second, damping, furthest, whose shift). hip: what hangs on the hips just above the thigh shifts exactly as the thigh does, or the layers come apart. Real flesh shakes faster than 24 pictures a second can show
for b,p,_ in SOFT.values(): V_.append(p); Hk.append(b)
me=bpy.data.meshes.new('Swing'); me.from_pydata(V_,[],[]); so_=bpy.data.objects.new('Swing',me); sc.collection.objects.link(so_); h_['Swing']=0.; h_.id_properties_ui('Swing').update(min=0.,max=1.,soft_min=0.,soft_max=1.,description='1: hair, cape and hip cords swing by themselves when the animation is played from its first frame. 0: they stay exactly as posed. Pose with 0')
for i,b in enumerate(Hk):
    so_.vertex_groups.new(name=f'p{i}').add([i],1.,'REPLACE'); m=so_.modifiers.new(f'p{i}','HOOK'); m.object=rig; m.subtarget=b; m.vertex_indices_set([i]); m.matrix_inverse=(rig.matrix_world@rig.data.bones[b].matrix_local).inverted()
P_=np.array(V_,float); m=so_.modifiers.new('Swing','NODES'); R_=reach(P_,CH_,[(np.array(p,float),np.array(q,float),r) for _,p,q,r in CAPS],[q[3] for q in SW]); R_[20:,[k+j for k,q in enumerate(CAPS) for j in(0,len(CAPS)) if q[0] not in('hips','thigh.L','thigh.R')]]=0.      # the short hip cords keep off hips and thighs only: her hanging arms would push them
for k in(1,7): R_[k,1:len(CAPS)]=R_[k,len(CAPS)+1:]=0.; R_[k+1,len(CAPS)+1:]=0.      # the tied top of a tail follows the head; pushed by a shoulder it stood out like a handle
m.node_group=swing_nodes(so_,CH_,[q[2] for q in SW],28,[q[1] for q in SW],R_,{S0+k:q[2] for k,q in enumerate(SOFT.values())})
for a in('show_viewport','show_render'): drive(m,a,'v>.001',v=('head','Swing'))
so_.hide_render=True; so_.hide_select=True; so_.hide_viewport=True; i=0
for ns,_,_,_ in SW:
    for k,n in enumerate(ns):
        for t in('COPY_LOCATION','DAMPED_TRACK')[k==0:]:                                            # each bone sits on the end of the one before and only turns to its point: a point left behind (she is posed after playing) can't pull the hair off her head
            q=PB['DEF-'+n].constraints.new(t); q.name='Swing '+t[:4].lower(); drive(q,'influence','v+0',v=('head','Swing'))
            if t[0]=='C': q.target=rig; q.subtarget='DEF-'+ns[k-1]; q.head_tail=1.
            else: q.target=so_; q.subtarget=f'p{i+k+1}'
    i+=len(ns)+1
h_['Softness']=1.; h_.id_properties_ui('Softness').update(min=0.,max=1.,soft_min=0.,soft_max=1.,description='How much thighs and belly give when she lands or stops, while Swing is on. 0: firm')
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def soft_share(n,P):
    if n=='belly': return sm((P[:,2]-6.14)/.22)*sm((6.92-P[:,2])/.3)*sm((.36-np.abs(P[:,0]))/.26)*sm((-.25-P[:,1])/.2)
    x=P[:,0]*(1 if n[-1]=='L' else -1); s=sm((P[:,2]-3.95)/.85)*sm((5.42-P[:,2])/.5)*sm((x+.02)/.14)
    d=np.sqrt(np.clip(.8-x,0,9)**2+np.clip(np.maximum(-.26-P[:,1],P[:,1]-.2),0,9)**2+np.clip(np.maximum(4.89-P[:,2],P[:,2]-5.48),0,9)**2); b=1-sm(d/.22)      # the stiff silver strap holds what is under it
    return s*(1-b)+.2*b*(x>0)
for k,(n,(b,p,_)) in enumerate(SOFT.items()):
    CL['DEF'].assign(rig.data.bones['DEF-soft.'+n]); q=PB['DEF-soft.'+n].constraints.new('COPY_LOCATION'); q.name='Soft'; q.target=so_; q.subtarget=f'p{S0+k}'; drive(q,'influence','v*s'+('' if n=='belly' else '*(1-.8*smoothstep(.75,1.4,a))'),v=('head','Swing'),s=('head','Softness'),**({} if n=='belly' else dict(a=('diff','DEF-thigh.'+n[-1],'STILL-thigh.'+n[-1]))))      # a bent hip presses the flesh: it gives less
    for o in OB:
        g_=o.vertex_groups.get(b)
        if not g_ or n=='belly' and o.name not in('Body','Navel'): continue
        if o.name.replace('Edge ','').startswith(('Hip plate','Hip inlay','Hip gem','Belt')): continue      # stiff
        P=co(o); s_=soft_share(n,P)
        u_=next((b_ for a_,b_ in(('Shorts hem','Shorts'),('Shorts lines','Shorts'),('Shorts seams','Shorts'),('Boot trim','Boot.'+o.name[-1]),('Boot lines','Boot.'+o.name[-1])) if o.name.replace('Edge ','').startswith(a_)),None)
        if u_ and n!='belly':                                                                     # what lies on cloth takes the share of the cloth right under it
            B_=D_[u_]; PB_=co(B_); T_=BVHTree.FromPolygons(PB_.tolist(),[tuple(f.vertices) for f in B_.data.polygons]); SB=soft_share(n,PB_)
            for i,p in enumerate(P): q_,_,f_,_=T_.find_nearest(p.tolist()); vs=list(B_.data.polygons[f_].vertices); s_[i]=np.dot(poly_3d_calc([Vector(PB_[j]) for j in vs],q_),SB[vs])
        w=np.zeros(len(P))
        if 'strap' in o.name: s_[:]=.2                                                     # silver stays stiff: one share for the whole piece
        for v in o.data.vertices:
            for x in v.groups:
                if x.group==g_.index: w[v.index]=x.weight
        I=np.nonzero(w*s_>.002)[0]
        if len(I):
            t_=o.vertex_groups.new(name='DEF-soft.'+n)
            for i in I: g_.add([int(i)],float(w[i]*(1-s_[i])),'REPLACE'); t_.add([int(i)],float(w[i]*s_[i]),'REPLACE')
            print('RIG soft',n,o.name,len(I),'points, most',round(float((w*s_).max()),2))
BAKE='''# Stores the swing of hair, cape and cords, so that a rendered film shows it. Press the Run button (the triangle above) when the animation is ready, and again after every change to it.
# The timeline should begin at least a few frames before the first movement. It sets the slider "Swing" on the head control to 1; set it back to 0 to go on posing.
import bpy
s=bpy.context.scene; o=bpy.data.objects['Swing']; r=bpy.data.objects['Rig']; m=o.modifiers['Swing']; h=r.pose.bones['head']; was=h['Outlines while posing']; f=s.frame_current; h['Swing']=1.; h['Outlines while posing']=0.; r.update_tag(); bpy.context.view_layer.update()
b=m.bakes[0]; b.bake_target='PACKED'; b.use_custom_simulation_frame_range=True; b.frame_start=s.frame_start; b.frame_end=max(s.frame_end,s.frame_start+1)
try: bpy.ops.object.geometry_node_bake_delete_single(session_uid=o.session_uid,modifier_name='Swing',bake_id=b.bake_id)
except RuntimeError: pass
bpy.ops.object.geometry_node_bake_single(session_uid=o.session_uid,modifier_name='Swing',bake_id=b.bake_id)
h['Outlines while posing']=was; r.update_tag(); s.frame_set(f); print('Swing stored for frames',b.frame_start,'to',b.frame_end)
'''
t_=bpy.data.texts.new('Store the swing'); t_.write(BAKE); t_.use_fake_user=True; sc.sync_mode='NONE'                                                      # every frame is played: a skipped one would spoil the swing
# joint fixes: nothing in the approved pose, more the further the limb is turned away from it
b=D_['Body']; P=co(b)
for i,L in enumerate('LR'):
    d=np.linalg.norm(P-J['upperarm.'+L][0],axis=1); w=np.round(1-np.clip((d-.42)/.34,0,1),2); g_=b.vertex_groups.new(name='Smooth arm.'+L)
    for x in np.unique(w[w>0]): g_.add([int(k) for k in np.nonzero(w==x)[0]],float(x),'REPLACE')
    q=b.modifiers.new('Smooth arm.'+L,'CORRECTIVE_SMOOTH'); q.vertex_group=g_.name; q.iterations=200; q.smooth_type='LENGTH_WEIGHTED'; b.modifiers.move(len(b.modifiers)-1,1+i); av=dict(a=('diff','DEF-upperarm.'+L,'STILL-upperarm.'+L)); drive(q,'factor','.9*smoothstep(.1,1.5,a)',**av); drive(q,'show_viewport','a>.1',**av); drive(q,'show_render','a>.1',**av)     # asleep while the arm is down: two at work cost a third of the speed
    w=np.round(np.clip((.55-d)/.25,0,1),2); g_=b.vertex_groups.new(name='Shoulder.'+L)                    # what is left of the fold when the arm is overhead: a notch on the shoulder line. This one smooths without putting the old bumps back
    for x in np.unique(w[w>0]): g_.add([int(k) for k in np.nonzero(w==x)[0]],float(x),'REPLACE')
    q=b.modifiers.new('Shoulder.'+L,'CORRECTIVE_SMOOTH'); q.vertex_group=g_.name; q.use_only_smooth=True; q.iterations=60; q.smooth_type='LENGTH_WEIGHTED'; b.modifiers.move(len(b.modifiers)-1,[m.type for m in b.modifiers].index('SOLIDIFY')); drive(q,'factor','.5*smoothstep(.8,1.8,a)',**av); drive(q,'show_viewport','a>.8',**av); drive(q,'show_render','a>.8',**av)
    v_=rig.data.bones['DEF-wrist.'+L].matrix_local.to_3x3().inverted()@Vector((math.cos(OPEN)*(1 if L=='L' else -1),0,math.sin(OPEN)))                   # away from the back of the hand: a bent wrist would press into the plate
    for i in range(3): drive(PB['DEF-wrist.'+L],'location',f'{v_[i]*.05:.5f}*smoothstep(.12,.6,a)',index=i,a=('diff','MCH-wrist.'+L,'DEF-cuff.'+L))
    v_=rig.data.bones['DEF-leaf.'+L].matrix_local.to_3x3().inverted()@Vector((.35*(1 if L=='L' else -1),-.69,.62)).normalized()                    # and out of the fold as it closes
    for i in range(3): drive(PB['DEF-leaf.'+L],'location',f'{v_[i]:.5f}*(.025*smoothstep(.1,.35,a)+.12*smoothstep(.7,1.5,a)+.09*smoothstep(1.3,1.75,a))',index=i,a=('diff','DEF-thigh.'+L,'STILL-thigh.'+L))
    v_=rig.data.bones['DEF-belt.'+L].matrix_local.to_3x3().inverted()@Vector((0,-.3,.95))                                                             # leaf.py measures both leaves over the whole way of the leg
    for i in range(3): drive(PB['DEF-belt.'+L],'location',f'{v_[i]:.5f}*.14*smoothstep(1.1,1.65,a)',index=i,a=('diff','DEF-thigh.'+L,'STILL-thigh.'+L))
    o=D_['Shorts hem.'+L]; q=o.modifiers.new('Lift','DISPLACE'); q.mid_level=0; o.modifiers.move(len(o.modifiers)-1,1); drive(q,'strength','.016*smoothstep(.1,1.2,a)',a=('diff','DEF-thigh.'+L,'STILL-thigh.'+L))     # a bent hip draws the cloth in and the skin came through its edge
so=bpy.data.objects['Sun']; so.rotation_mode='XYZ'; so.rotation_euler=(-Vector((0,-1,.95))).to_track_quat('-Z','Y').to_euler(); so['Follow camera']=1.; so['Turn']=0.; so.id_properties_ui('Follow camera').update(min=0.,max=1.); so.id_properties_ui('Turn').update(min=-180.,max=180.)
drive(so,'rotation_euler','f*atan2(x,-y)+radians(t-32)+0*frame',2,x=('scene','camera.matrix_world[2][0]'),y=('scene','camera.matrix_world[2][1]'),f=('obj',so,'Follow camera'),t=('obj',so,'Turn'))     # the light turns with the camera, as in every picture so far
# skin swells over the edge of the shorts when the hip bends and swallowed the hem with its outline: it draws in under the cloth. And the gold cord arcs over a thigh raised above 60 degrees
from mathutils.kdtree import KDTree
b=D_['Body']; P=co(b)
for L in'LR':
    H_=co(D_['Shorts hem.'+L]); k_=KDTree(len(H_)); [k_.insert(p,i) for i,p in enumerate(H_)]; k_.balance(); low=np.array([H_[k_.find(p)[1]][2] for p in P]); d=np.array([k_.find(p)[2] for p in P]); s=1 if L=='L' else -1
    w=np.where(P[:,2]>low,sm((.45-d)/.3),sm((.34-d)/.32))*(P[:,0]*s>0); g_=b.vertex_groups.new(name='Under hem.'+L); [g_.add([int(i)],float(w[i]),'REPLACE') for i in np.nonzero(w>.01)[0]]
    q=b.modifiers.new('Under hem.'+L,'DISPLACE'); q.mid_level=0; q.vertex_group=g_.name; b.modifiers.move(len(b.modifiers)-1,1); av=dict(a=('diff','DEF-thigh.'+L,'STILL-thigh.'+L)); drive(q,'strength','-.028*smoothstep(.15,.8,a)',**av)
    if L=='L': qo=next(m for m in b.modifiers if m.type=='SOLIDIFY'); qo.vertex_group='Line'; b.vertex_groups.new(name='Line').add(list(range(len(P))),1.,'REPLACE')     # the skin's own outline showed as crumbs at the hem: it fades under the shorts and, in front only, just below them.
    fr_=sm((-np.array([v.normal.y for v in b.data.vertices])-.3)/.35); line=np.where(P[:,2]>low,np.where(P[:,2]<5.6,0.,1.),1-fr_*sm((.12+.08-d)/.08)); line=np.where((d<.4)&(P[:,0]*s>0),line,1.)     # each leg by itself, or the standing leg loses its contour too: look from the SIDE (side.py)
    g_=b.vertex_groups.new(name='Line.'+L); [g_.add([int(i)],float(line[i]),'REPLACE') for i in np.nonzero(line<1)[0]]
    q=b.modifiers.new('Line.'+L,'VERTEX_WEIGHT_MIX'); q.vertex_group_a='Line'; q.vertex_group_b=g_.name; q.default_weight_b=1.; q.mix_mode='MUL'; q.mix_set='ALL'; b.modifiers.move(len(b.modifiers)-1,b.modifiers.find(qo.name)); drive(q,'mask_constant','smoothstep(.1,.4,a)',**av)
    for n in('Hip cord.','Edge Hip cord.'):
        o=D_[n+L]; Q=co(o); x=Q[:,0]*s; w=sm((x-.4)/.4)*sm((1.12-x)/.25)*sm((.05-Q[:,1])/.2); g_=o.vertex_groups.new(name='Over thigh'); [g_.add([int(i)],float(w[i]),'REPLACE') for i in np.nonzero(w>.01)[0]]
        for ax,f in(('Y',-.5),('Z',.87)): q=o.modifiers.new('Over thigh '+ax,'DISPLACE'); q.mid_level=0; q.vertex_group='Over thigh'; q.direction=ax; o.modifiers.move(len(o.modifiers)-1,0); drive(q,'strength',f'{f*.42:.3f}*smoothstep(1.,1.75,a)',**av)      # before the bones: along the hips' own axes
# the arm smoothing walks over every point of a mesh 200 times: on the whole body 183 of 196 ms a picture. Each side works on a small hidden copy of its shoulder instead, both at once, and hands the points back
import bmesh
b=D_['Body']; nt=bpy.data.node_groups.new('Shoulders','GeometryNodeTree'); nt.is_modifier=True; [nt.interface.new_socket('Geometry',in_out=q,socket_type='NodeSocketGeometry') for q in('INPUT','OUTPUT')]
g=G(nt); gi=g.new('NodeGroupInput').outputs[0]; ps=g.new('GeometryNodeInputPosition').outputs[0]; out=ps
for L in'LR':
    v0=b.vertex_groups['Smooth arm.'+L].index; bm=bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table(); dl=bm.verts.layers.deform.active; keep={v for v in bm.verts if v0 in v[dl] or b.vertex_groups['Shoulder.'+L].index in v[dl]}
    for _ in range(4): keep|={e.other_vert(v) for v in keep for e in v.link_edges}
    ids=sorted(v.index for v in keep); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context='VERTS'); me=bpy.data.meshes.new('Shoulder.'+L); bm.to_mesh(me); bm.free(); assert len(me.vertices)==len(ids)
    P=co(b); assert max((me.vertices[k].co-Vector(P[i])).length for k,i in enumerate(ids))<1e-5
    o=bpy.data.objects.new('Shoulder.'+L,me); sc.collection.objects.link(o); o.parent=rig; [o.vertex_groups.new(name=q.name) for q in b.vertex_groups]; o.hide_render=True
    for n in('Armature','Smooth arm.'+L,'Shoulder.'+L):
        q=b.modifiers[n]; m=o.modifiers.new(n,q.type)
        for p in q.bl_rna.properties:
            if not p.is_readonly and p.identifier not in('name','show_viewport','show_render','factor'): setattr(m,p.identifier,getattr(q,p.identifier))
        if n!='Armature':
            a_=dict(a=('diff','DEF-upperarm.'+L,'STILL-upperarm.'+L)); x='.9*smoothstep(.1,1.5,a)' if n[1]=='m' else '.5*smoothstep(.8,1.8,a)'; y='a>.1' if n[1]=='m' else 'a>.8'; drive(m,'factor',x,**a_); drive(m,'show_viewport',y,**a_); drive(m,'show_render',y,**a_)
            for k in('factor','show_viewport','show_render'): q.driver_remove(k)
            b.modifiers.remove(q)
    o.hide_viewport=True; ix=np.full(len(P),-1,np.int32); ix[ids]=np.arange(len(ids)); b.data.attributes.new('in_'+L,'INT','POINT').data.foreach_set('value',ix); at=g.attr('in_'+L,'INT')
    oi=g.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value=o; sa=g.new('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT'); g.put(sa.inputs['Geometry'],oi.outputs['Geometry']); g.put(sa.inputs['Value'],g.new('GeometryNodeInputPosition').outputs[0]); g.put(sa.inputs['Index'],at)
    out=g.add(out,g.switch(g.m('GREATER_THAN',at,-.5),(0,0,0),g.sub(sa.outputs[0],ps))); print('RIG shoulder',L,len(ids),'of',len(P),'points')
sp_=g.new('GeometryNodeSetPosition'); g.put(sp_.inputs['Geometry'],gi); g.put(sp_.inputs['Position'],out); g.put(g.new('NodeGroupOutput').inputs[0],sp_.outputs[0]); q=b.modifiers.new('Shoulders','NODES'); q.node_group=nt; b.modifiers.move(len(b.modifiers)-1,1)
# a switch for posing: without outlines the view is several times faster. Pictures always have them
h_['Outlines while posing']=1.; h_.id_properties_ui('Outlines while posing').update(min=0.,max=1.,soft_min=0.,soft_max=1.,description='0 hides the drawn outlines in the view, which is much faster. Rendered pictures always have them')
for o in OB:
    for q in o.modifiers:
        if q.type=='SOLIDIFY': drive(q,'show_viewport','v>.5',v=('head','Outlines while posing'))
for sr in bpy.data.screens:
    for ar in sr.areas:
        if ar.type=='VIEW_3D': sp=ar.spaces[0]; sp.region_3d.view_perspective='CAMERA'; sp.lock_camera=True; sp.shading.type='MATERIAL'; sp.shading.use_scene_lights=True; sp.shading.use_scene_world=True; sp.show_region_ui=True
# ---------- save in the sheet pose
exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet'); aim(0)
bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.context.view_layer.objects.active=rig; bpy.ops.wm.save_as_mainfile(filepath=os.environ.get('OUT',HERE+'/cerberus.blend'))
print('RIG',len(OB),'parts',len(rig.data.bones),'bones',sum(b.use_deform for b in rig.data.bones),'deform')
