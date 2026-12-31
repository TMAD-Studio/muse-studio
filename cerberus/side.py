# Bent thighs from the side and at 45 degrees: is the dark contour whole, on the raised leg AND the standing one? A check in the neutral pose or from the front cannot see that.   blender -b --factory-startup FILE -P side.py -- NAME  -> renders/rig/sd_NAME_*.png (about 20 s)
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(chr(92),'/')          # the folder that holds cerberus and cerberus-vrchat
import sys; HERE=ROOT+'/cerberus'; W=HERE+'/renders/rig/'
for f in('posing','film'): exec(open(f'{HERE}/{f}.py',encoding='utf8').read())
t=sys.argv[-1]; D=bpy.data.objects
for n in D: 
    if n.type=='MESH' and n.name.startswith(('Twin tail','Tail lines','Cape','Edge Cape','Hand','Gauntlet','Wrist','Elbow','Arm ','Upper arm','Swept')): n.hide_render=True
M=[o for o in D if o.type=='MESH' and not o.hide_viewport]; film(); store_swing(); [setattr(o,'hide_viewport',False) for o in M]
def shots(k,L='L'):
    z=PB['DEF-thigh.'+L].head
    for a in(90,45): aim(a,2,(z[0],z[1]-.15,z[2]-.35),1.7,600,600); snap(f'{W}sd_{t}_{k}_{a}.png')
sc.frame_set(118); shots('crouch'); z=PB['DEF-thigh.L'].head; aim(20,2,(z[0]+.02,z[1],z[2]-.17),.75,900,500); snap(f'{W}sd_{t}_zoom.png')
rig.animation_data.action=None; PB['head']['Swing']=0.; sc.frame_set(1); reset(); fk('thigh','L'); fk('thigh','R'); turn('thigh.L','X',-55); upd(); shots('raised'); 
reset(); fk('thigh','L'); fk('thigh','R'); turn('thigh.R','X',-55); upd(); shots('standing'); print('ANG',PB['DEF-thigh.R'].matrix.to_quaternion().rotation_difference(PB['STILL-thigh.R'].matrix.to_quaternion()).angle)
