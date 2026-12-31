# Do hair, cape and cords stay on her when she is posed by hand AFTER the animation was played (or stored)? blender -b FILE -P swing_pose.py. Gap at the root of each chain; must be 0. Saves nothing.
import os; HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/posing.py',encoding='utf8').read()); PB['head']['Outlines while posing']=0.; first=PB['head']['Swing']
def gap(): return {n:round((PB[d+'.L'].matrix.translation-PB[c+'.L'].matrix.translation).length,3) for n,d,c in(('tail','DEF-tail1','ORG-tail1'),('cape','DEF-cape1','ORG-cape1'),('cord','DEF-cord','cord'))}|{'flesh':round(max(((lambda q,p:(q.matrix.translation-p.matrix@p.bone.matrix_local.inverted()@q.bone.head_local).length)(PB['DEF-soft.'+n],PB['DEF-soft.'+n].parent)) for n in('thigh.L','thigh.R','belly','hip.L','hip.R')),3)}
def start():
    pose('sheet'); h=PB['head']; h.rotation_mode='XYZ'
    for f,a in((1,0),(10,20),(30,20)): h.rotation_euler=(0,math.radians(a),0); h.keyframe_insert('rotation_euler',frame=f)
def by_hand(t): turn('head','Z',30); turn('torso','X',15); print('POSE',t,gap())
print('POSE slider as saved',first)
for on in(first,1.,0.):
    PB['head']['Swing']=on; start()
    for f in range(1,31): sc.frame_set(f)
    print('POSE slider',on,'played to 30',gap()); by_hand('  then posed by hand')
PB['head']['Swing']=1.; start(); sc.frame_end=40; store_swing(); sc.frame_set(30); print('POSE stored: slider',PB['head']['Swing']); by_hand('stored, then posed by hand'); PB['head']['Swing']=0.; upd(); print('POSE   slider to 0',gap())
