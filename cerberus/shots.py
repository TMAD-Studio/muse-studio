# Pictures from the saved rig: blender -b FILE -P shots.py -- name [name ...] -> renders/rig/<name>.png. Through ./shoot.sh. name: pose_view, listed in V; or pose@angle@el@x@y@z@width
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/posing.py',encoding='utf8').read())
V=dict(sit_all=('sit',-50,8,(0,-.6,4.9),8,1100,1700),sit_hips=('sit',-50,4,(0,-.6,5.4),2.8),sit_side=('sit',-90,2,(0,-.6,5.3),2.8),sit_front=('sit',0,10,(0,-.6,5.3),3),sit_back=('sit',150,4,(0,0,5.4),3.),sit_left=('sit',50,4,(0,-.6,5.4),2.8),sit_hem=('sit',-50,4,(-.55,.05,5.3),1.1),sit_knee=('sit',-50,4,(0,-1.9,5.1),2.2),
 step_all=('step',-60,3,(0,0,4.9),6,1100,1700),step_hips=('step',-60,4,(0,0,5.4),2.8),step_hips2=('step',60,4,(0,0,5.4),2.8),raise_all=('raise',-25,4,(-.4,0,6),6,1100,1700),raise_arm=('raise',-25,4,(-1.,0,7.9),2.2),raise_arm2=('raise',150,4,(-1.,0,7.9),2.2),raise_arm3=('raise',-90,4,(-1.,0,7.9),2.2),raise_front=('raise',0,0,(-1.,0,7.9),2.2))
V.update(lunge_all=("lunge",-50,4,(0,-.3,5),7,1100,1700),lunge_side=("lunge",-90,2,(0,-.3,5),7,1100,1700),up_all=("up",0,0,(0,0,6),7,1100,1700),up_arm=("up",-20,4,(-.9,0,7.9),2.2),up_back=("up",160,4,(-.9,0,7.9),2.2),ahead_all=("ahead",-50,4,(0,-.5,6),7,1100,1700),ahead_arm=("ahead",-40,4,(-.8,-.2,7.8),2.2),ahead_hand=("ahead",-60,4,(-.7,-2.1,7.6),1.6),swing_all=("swing",-30,4,(0,.3,5.6),7,1100,1700),swing_head=("swing",-20,4,(0,0,9),3),swing_back=("swing",150,4,(0,.3,5.6),7,1100,1700))
V.update({f'{p}{k}':(p,a,3,(0,0,5.3),8,1100,1700) for p in('ready','greet','walk','howl') for k,a in(('',-28),('_s',-75),('_b',155),('_l',40))})
V['ready']=('ready',-28,3,(-.45,0,5.3),8.2,1100,1700)
def one(n):
    if '@' in n: p,*q=n.split('@'); a,e,x,y,z,w=map(float,q); v=(p,a,e,(x,y,z),w)
    else: v=V[n]
    pose(v[0]) if v[0]!=one.p else 0; one.p=v[0]; aim(v[1],v[2],v[3],v[4],*(v[5:] or(900,900))); snap(f'{HERE}/renders/rig/{n}.png')
one.p=''
if __name__=='__main__' and '--' in sys.argv:
    for n in sorted(sys.argv[sys.argv.index('--')+1:]): one(n)
