# Posing and picture tools for cerberus.blend. From Blender's own Python: exec(open(r'...\posing.py').read()) after opening the file.
import bpy,math,os,sys,numpy as np
from mathutils import Matrix,Vector
sc=bpy.context.scene; rig=bpy.data.objects['Rig']; PB=rig.pose.bones; cam=bpy.data.objects['Camera']; OPEN_=26                    # her arms are modelled 26 degrees away from the drawn pose
FKN={**{n+'.'+L:n+'_fk.'+L for n in('upperarm','forearm','hand','thigh','shin','foot') for L in'LR'},'spine':'spine_fk','chest':'chest_fk'}
upd=lambda:(rig.update_tag(),bpy.context.view_layer.update())
def turn(n,axis,deg):
    "Turn a body part about a world axis (x to her left, y backwards, z up). Parents first. Arms and legs through their FK controls."
    pb=PB[FKN.get(n,n)]; h=pb.matrix.translation.copy(); pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,axis)@Matrix.Translation(-h)@pb.matrix; upd()
def move(n,x=0,y=0,z=0): pb=PB[n]; pb.matrix=Matrix.Translation((x,y,z))@pb.matrix; upd()
def fk(part,L,on=True): PB[part+'_parent.'+L]['IK_FK']=float(on); upd()                                          # part: upperarm or thigh; on: FK (turn each joint), off: IK (move the hand or foot)
def reset():
    for pb in PB: pb.matrix_basis=Matrix()
    for L in'LR': fk('upperarm',L); fk('thigh',L)
    face(); upd()
def face(look=(0,0),**k):
    "face(Blink=1, Smile=.6, look=(x,z)); underscores for spaces; whatever is not named goes to 0. look: -1..1, x to her left, z up."
    h=PB['head']; k={a.replace('_',' '):v for a,v in k.items()}
    for n in h.keys():
        if n.split()[0] in('Blink','Happy','Wide','Smile','Frown','Grin','Mouth','Brows'): h[n]=float(k.pop(n,0))
    assert not k,k; PB['eyes'].location=(look[0]*.12*(1 if PB['eyes'].bone.matrix_local.to_3x3().col[0].x>0 else -1),look[1]*.12,0); upd()
def curl(L,a,fingers=('index','middle','ring','little','thumb')):
    "0 as built (a little bent), 1 fist, -.3 flat"
    for f in fingers: PB[f'{f}1_master.{L}'].scale.y=1-a*(.45 if f=='thumb' else .62)
    upd()
def grab(L):
    "Put the IK hand control where the hand is now, then switch to IK."
    a,h=[PB[n+'_fk.'+L].matrix.copy() for n in('upperarm','hand')]; PB['upperarm_ik.'+L].matrix=a; upd(); PB['hand_ik.'+L].matrix=h; upd(); fk('upperarm',L,False)
def stand():
    reset()
    for L,s in(('L',1),('R',-1)): turn('upperarm.'+L,'Y',s*OPEN_); fk('thigh',L,False)
def pose(n):
    if n=='sheet': stand(); return
    if n in('ready','greet','walk','howl'): globals()[n](); return
    reset()
    if n=='raise':
        turn('upperarm.L','Y',OPEN_); turn('chest','Y',4); turn('head','Y',-6); turn('shoulder.R','Y',18); turn('upperarm.R','Y',66); turn('forearm.R','Y',58); turn('forearm.R','X',-15)
    elif n=='sit':
        for L,s in(('L',1),('R',-1)): turn('thigh.'+L,'X',-84); turn('shin.'+L,'X',84); turn('upperarm.'+L,'Y',s*(OPEN_-4)); turn('upperarm.'+L,'X',-22); turn('forearm.'+L,'X',-40); turn('hand.'+L,'X',14)
        turn('spine','X',-4); turn('head','X',6)
    elif n=='step':
        turn('thigh.L','X',-38); turn('shin.L','X',30); turn('foot.L','X',8); turn('thigh.R','X',22); turn('shin.R','X',38); turn('foot.R','X',-6); turn('chest','Z',10)
        for L,s,f in(('L',1,24),('R',-1,-22)): turn('upperarm.'+L,'Y',s*OPEN_*.8); turn('upperarm.'+L,'X',f); turn('forearm.'+L,'X',-26); turn('cape1.'+L,'X',12)
    elif n=='lunge':                                                                 # feet and hands moved directly
        stand(); move('torso',z=-.5,y=-.1); move('foot_ik.L',y=-1.2,z=.9); move('foot_ik.R',y=.9,z=.15); turn('foot_ik.R','X',30)
        for L,s in(('L',1),('R',-1)): grab(L); move('hand_ik.'+L,x=-s*.35,y=-1.3,z=1.2+.5*s)
    elif n=='up':
        for L,s in(('L',1),('R',-1)): turn('shoulder.'+L,'Y',-s*20); turn('upperarm.'+L,'Y',-s*100); turn('forearm.'+L,'Y',-s*25)
    elif n=='ahead':
        for L,s in(('L',1),('R',-1)): turn('upperarm.'+L,'Y',s*OPEN_); turn('upperarm.'+L,'X',-85); curl(L,1)
    elif n=='swing':
        stand(); turn('head','Z',25); turn('head','X',12)
        for L,s in(('L',1),('R',-1)): turn('tail1.'+L,'X',14); turn('tail1.'+L,'Y',-s*14); turn('ear.'+L,'Y',s*22); turn('cape1.'+L,'X',18)
def look3(n,frm,to):
    "Swing a control so that the direction frm (world) becomes to, about its own root."
    pb=PB[FKN.get(n,n)]; q=Vector(frm).rotation_difference(Vector(to)).to_matrix().to_4x4(); h=pb.matrix.translation.copy(); pb.matrix=Matrix.Translation(h)@q@Matrix.Translation(-h)@pb.matrix; upd()
def limb(L,up,lo,hand=None):
    "Point upper arm, forearm (and hand) in world directions."
    for n,d in(('upperarm',up),('forearm',lo),('hand',hand)):
        if d is not None: pb=PB[f'{n}_fk.{L}']; look3(f'{n}.{L}',pb.tail-pb.head,d)
def about(n,axis,deg):
    "Like turn, about any axis."
    pb=PB[FKN.get(n,n)]; h=pb.matrix.translation.copy(); pb.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,Vector(axis))@Matrix.Translation(-h)@pb.matrix; upd()
def palm_dir(L): q=PB['DEF-hand.'+L]; return (q.matrix@q.bone.matrix_local.inverted()).to_3x3()@Vector((math.cos(math.radians(OPEN_))*(1 if L=='R' else -1),0,-math.sin(math.radians(OPEN_))))
def palm(L,to):
    "Roll the hand about its own length until the palm faces the direction to. The forearm takes half of the turn, as a real one does."
    q=PB['hand_fk.'+L]; a=(q.tail-q.head).normalized(); f=lambda v:(v-a*v.dot(a)).normalized(); u,v=f(palm_dir(L)),f(Vector(to)); r=math.degrees(math.atan2(u.cross(v).dot(a),u.dot(v))); about('hand.'+L,a,r); m=q.matrix.copy(); f=PB['forearm_fk.'+L]; about('forearm.'+L,(f.tail-f.head).normalized(),r/2); q.matrix=m; upd()
def splay(L,deg,a='index',b='middle'):
    "Spread two fingers apart."
    t=lambda:(PB[f'DEF-{a}3.{L}'].tail-PB[f'DEF-{b}3.{L}'].tail).length
    n=palm_dir(L); d0=t(); about(f'{a}1.{L}',n,deg/2); k=1 if t()>d0 else -1
    if k<0: about(f'{a}1.{L}',n,-deg)
    about(f'{b}1.{L}',n,-k*deg/2)
def swing(**k):
    "Swing hair, cape or ears: control=(degrees about x, about y), a dot in the name written as _. A control bends every joint after it as well: small angles."
    for n,(x,y) in k.items(): n=n.replace('_','.'); turn(n,'X',x) if x else 0; turn(n,'Y',y) if y else 0
def ready():
    "Low stance, one hand forward."
    stand(); move('torso',z=-.42,y=.05); turn('torso','Z',-18); turn('torso','X',8)
    move('foot_ik.L',x=.25,y=-1.0); turn('foot_ik.L','Z',6); move('foot_ik.R',x=-.45,y=.75,z=.05); turn('foot_ik.R','Z',-34); turn('foot_ik.R','X',10)
    turn('chest','X',5); turn('chest','Z',-10); turn('head','Z',22); turn('head','X',-9)
    limb('L',(.45,-.75,-.45),(-.10,-.85,.42),(-.05,-.75,.65)); palm('L',(-.2,-1,-.2)); curl('L',.45); splay('L',12)
    limb('R',(-.55,.62,-.55),(-.25,-.72,-.40),(.05,-.9,-.1)); palm('R',(.6,0,-.8)); curl('R',.75)
    swing(tail1_L=(6,-11),tail1_R=(9,5),tail3_L=(-4,0),tail3_R=(-4,0),cape1_L=(13,0),cape1_R=(13,0),ear_L=(-8,0),ear_R=(-8,0)); face(Brows_angry=.8,Blink=.12)
def greet():
    "Weight on one leg, a small wave, other hand on the hip."
    stand(); move('torso',x=.14,z=-.05); turn('hips','Y',4); move('foot_ik.R',x=-.08,y=-.30); turn('foot_ik.R','Z',-16); turn('chest','Y',-6); turn('head','Y',7); turn('head','Z',-6)
    limb('R',(-.72,-.25,-.62),(-.18,-.45,.88),(-.05,-.15,1)); palm('R',(.05,-1,0)); curl('R',-.3); splay('R',9)
    limb('L',(.80,.35,-.55),(-.60,-.22,-.72),(-.75,-.45,-.45)); curl('L',.35)
    swing(tail1_L=(0,-2),tail1_R=(0,-3),ear_R=(0,-6)); face(Smile=1,Blink_left=0)
def walk():
    "A step, everything loose swinging."
    stand(); move('torso',z=-.17,y=-.05); turn('torso','X',4)
    move('foot_ik.L',y=-1.05,z=.10); turn('foot_ik.L','X',-14); move('foot_ik.R',y=1.10,z=.32); turn('foot_ik.R','X',32)
    turn('hips','Z',-8); turn('chest','Z',13); turn('head','Z',-6); turn('head','X',-3)
    for L,s in(('L',1),('R',-1)): turn('upperarm.'+L,'X',26*s); turn('forearm.'+L,'X',-26 if s<0 else -14); curl(L,.35)
    swing(tail1_L=(7,0),tail1_R=(7,0),tail4_L=(-6,0),tail4_R=(-6,0),cape1_L=(9,0),cape1_R=(6,0)); face(look=(.4,0))
def howl():
    "Arms stretched up, eyes shut, laughing."
    stand(); turn('chest','X',-7); turn('head','X',-10); turn('head','Y',6)
    for L,s in(('L',1),('R',-1)): turn('shoulder.'+L,'Y',-s*16); limb(L,(s*.55,-.05,.83),(-s*.30,.10,.95),(-s*.4,.0,.9)); curl(L,.8)
    swing(tail1_L=(-4,-3),tail1_R=(-4,3),ear_L=(0,5),ear_R=(0,-5)); face(Happy_eyes=1,Mouth_A=.85)
def store_swing():
    "Store the swing of the finished animation, or a rendered film shows none (Blender works it out only while playing). Again after every change."
    exec(compile(bpy.data.texts['Store the swing'].as_string(),'Store the swing','exec'),{})
def aim(ang,el=0,c=(0,0,4.93),wide=5.12,rx=1024,ry=2048):
    "Camera round her: ang 0 front, -90 her right side, 180 back; el degrees up; c the middle of the picture; wide in units (she is 10 tall)."
    a,e=math.radians(ang),math.radians(el); d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))); cam.location=Vector(c)+d*30; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=wide*ry/rx if ry>rx else wide
    sc.render.resolution_x=rx; sc.render.resolution_y=ry; upd()
def snap(path): sc.render.filepath=path; bpy.ops.render.render(write_still=True)
