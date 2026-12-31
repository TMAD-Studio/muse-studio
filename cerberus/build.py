# Whole character so far: the body (body.py) with the head from head.py and hair.py. Run: blender -b --factory-startup -P build.py -- [views]   (./build.sh does it all)
# Writes cerberus-still.blend (the model without the rig; cerberus.blend is made from approved/05-outfit.blend by rig.sh) and renders/build/*.png. BALD=1 leaves the hair out (to judge the face).
import os; HERE=os.path.dirname(os.path.abspath(__file__)); src=open(HERE+'/body.py',encoding='utf8').read()
def cut(a,b,new=''):
    global src
    assert src.count(a)==1,(src.count(a),a); i=src.index(a); j=src.index(b,i); src=src[:i]+new+src[j:]
def swap(a,b):
    global src
    assert src.count(a)==1,(src.count(a),a); src=src.replace(a,b)
cut("m=M(); H=np.array([(48","m=M(); solid(m,torso,(203,452)","NS=dict(globals()); NS['NS']=NS; exec(compile(open(HERE+'/head.py',encoding='utf8').read(),'head.py','exec'),NS)\n")
cut("# ---------- hair: bob","# ---------- collar")
cut("# ---------- collar, bodice","# ---------- armature and weights","exec(compile(open(HERE+'/outfit.py',encoding='utf8').read(),'outfit.py','exec'),globals())\n")
swap("pose(p); a=math.radians(ang)","pose(p); face_to(ang,el); a=math.radians(ang)"); swap("/renders/block/","/renders/build/"); swap("cerberus-block.blend') if","cerberus-still.blend') if")
swap("SK=toon('Skin','e0a48e',LSKIN)","SK=toon('Skin','ecbda6',flat('Line body','5a2a26',True),lo=.16,hi=.22)"); swap("skin='f6d3b8'","skin='f7d6bd'"); swap("add(union(m,'Body',SK,'Head',.028,6),'body')","""o_=union(m,'Body',SK,'Head',.028,16,.010); add(o_,'body')                       # the neck lies in the shade of the head
for v,c in zip(o_.data.vertices,o_.data.color_attributes['Col'].data): t=float(ss((v.co.z-z_(203))/.10))*(abs(v.co.x)<.3); c.color=(*(K['skin']+(lin('cf9c84')-K['skin'])*t),1)
def calm(v):                                                                     # upper back and shoulders are lit as one plane: the drawn back is clean, and the hollows by the arms made blotches
    p,n=np.array(v.co),np.array(v.normal); r=1005-100*p[2]; k=.85*ss((r-205)/12)*ss((312-r)/16)*ss((p[1]-.02)/.14)*ss((n[1]+.15)/.35); q=n*(1-k)+np.array((0,.96,.28))*k; return tuple(q/np.linalg.norm(q))
o_.data.normals_split_custom_set_from_vertices([calm(v) for v in o_.data.vertices])""")
i_=src.index("TAIL=np.array("); j_=src.index("TP=np.stack(",i_); src=src[:i_]+"""T_=[(78,.555,51,.120,.120),(74,.645,57,.136,.138),(77,.765,60,.140,.160),(90,.84,60,.118,.17),(115,.885,63,.12,.19),(150,.93,69,.125,.22),(196,1.02,77,.148,.235),(236,1.175,92,.175,.25),(270,1.40,110,.18,.225),(300,1.66,121,.20,.215),(332,1.79,126,.20,.20),(372,1.72,114,.18,.195),(408,1.67,127,.175,.195),(436,1.74,137,.195,.195),(464,1.90,126,.21,.19),(490,1.95,121,.21,.185),(515,2.00,137,.205,.19),(540,2.14,149,.225,.21),(565,2.25,142,.19,.185),(590,2.18,122,.175,.175),(612,2.02,121,.17,.17),(636,1.84,142,.14,.14),(660,1.92,154,.095,.095),(684,2.16,148,.045,.045),(702,2.22,128,.012,.012)]
_q=lambda r:float(np.interp(r,[84,200,300,400,500,600,700],[40,78,112,122,128,133,140]))
TAIL=np.array([(r,x,255-(y-.25*_q(r)),a,b) for r,x,y,a,b in T_])         # row, front centre, side px, half widths. The mean depth is .75 of the side drawing's (or it stands off too far at 45 degrees), the waves are the drawn size
"""+src[j_:]
swap("    if k=='arm': up,el","""    if k=='leg':                                                     # a boot belongs to one leg: near the middle nothing of it may follow the other
        o={}
        for n,w in weights(P,'body').items(): n=n[:-1]+L if n[:5]=='thigh' or n[:4]=='shin' else n; o[n]=o.get(n,0)+w
        return o
    if k=='arm': up,el""")
swap("if VIEWS[0]!='none':","S.update(HEADV)\nif VIEWS[0]!='none':")
swap("# ---------- light, camera, render","""def face_to(ang,el=0):
    "Face shape for a camera at this angle, allowing for how the head itself is turned."
    a,e=math.radians(ang),math.radians(el); pb=rig.pose.bones['head']; d=(pb.matrix@pb.bone.matrix_local.inverted()).to_3x3().inverted()@Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e))); NS['facing'](math.degrees(math.atan2(d.x,-d.y)))
    if VIEWS[0][0] in 'vw':                                                        # where the pupils land, for video_face.py
        import json; bpy.context.view_layer.update(); o=NS['fp'].evaluated_get(bpy.context.evaluated_depsgraph_get()); me=o.to_mesh(); q=[sum((o.matrix_world@me.vertices[i].co for i in range(x,y)),Vector())/(y-x) for x,y,_ in NS['IRIS']]; o.to_mesh_clear(); json.dump([[(p.x*math.cos(a)+(p.y+.17)*math.sin(a))*108/.39,518-(p.z-8.26)/.39*108] for p in q],open(f'{HERE}/renders/build/{"v" if ang<=0 else "w"}{abs(round(ang))}.json','w'))
_h=lambda a,w=2.312,z=8.94,r=960:(a,'sheet',0,(0,-.17,z),w,r,r)
HEADV=dict(h_front=_h(0),h_q_right=_h(-38),h_right=_h(-90),h_back=_h(180),h_left=_h(90),h_q_left=_h(38),c_front=_h(0,1.24,8.66,1700),c_q=_h(-38,1.24,8.66,1700),c_right=_h(-90,1.24,8.66,1700),c_ql=_h(38,1.24,8.66,1700),**{f't{a}':_h(-a) for a in(12,25,50,62,75)},**{f'l{a}':_h(a) for a in(20,55,72)},**{f'v{a}':_h(-a,1.24,8.66,1000) for a in range(0,91)},**{f'w{a}':_h(a,1.24,8.66,1000) for a in range(0,91)},tail_f=(0,'sheet',0,(0,0,7.6),5.0,1300,1400),tail_s=(-90,'sheet',0,(0,0,7.6),5.0,1300,1400),tail_b=(180,'sheet',0,(0,0,7.6),5.0,1300,1400),tail_3=(-38,'sheet',0,(0,0,7.6),5.0,1300,1400))
BOX=dict(cape=dict(front=(20,380,260,940),side=(100,380,310,940),back=(50,380,260,940)),arm=dict(front=(75,240,195,530),side=(195,240,275,530),back=(75,240,195,530)),top=dict(front=(165,170,330,375),side=(215,170,340,375),back=(170,170,340,375)),legs=dict(front=(140,495,256,775),side=(195,495,320,775),back=(170,495,256,775)),feet=dict(front=(160,770,250,1012),side=(200,770,330,1012),back=(165,770,250,1012)),hips=dict(front=(135,370,300,530),side=(210,370,340,530),back=(155,370,320,530)))                       # px boxes of the views, for outfit_sheet.py: region_front, region_side, region_back
for _r,_b in BOX.items():
    for _v,(x0,y0,x1,y1) in _b.items():
        q=(x0+x1)/2; _k=min(12,1900/(y1-y0),1900/(x1-x0)); c_=dict(front=((q-247)/100,0),side=(0,-(q-255)/100),back=(-(q-254)/100,0))[_v]; HEADV[f'{_r}_{_v}']=(dict(front=0,side=-90,back=180)[_v],'sheet',0,(*c_,(1005-(y0+y1)/2)/100),(x1-x0)/100,int((x1-x0)*_k),int((y1-y0)*_k))
_r=0.,-.1                                                                                   # near views between the drawn angles, and close to the joints in the poses
for _r,(c_,w_,h_) in dict(arm=((-1.02,.2,6.2),1.5,3.2),top=((0,-.1,7.35),1.9,2.3),hips=((0,-.1,5.55),2.3,2.0),legs=((-.48,0,3.7),1.15,3.0),feet=((-.48,-.1,1.1),1.4,2.4)).items():
    for _v,_a in dict(q1=-40,q2=40,q3=-140,q4=140).items(): HEADV[f'{_r}_{_v}']=(_a,'sheet',0,c_,w_,int(1100*w_/h_),1100)
for _n,_p,_a,c_,w_ in (('sit_hips','sit',-50,(0,-.6,5.4),2.8),('sit_knee','sit',-50,(0,-1.9,5.1),2.2),('sit_back','sit',150,(0,0,5.4),3.),('sit_hem','sit',-50,(-.55,.05,5.3),1.1),('step_hips','step',-60,(0,0,5.4),2.8),('step_hips2','step',60,(0,0,5.4),2.8),('step_knee','step',-60,(-.4,-.3,3.4),3.4),('raise_arm','raise',-25,(-1.6,0,8.),2.6),('raise_arm2','raise',150,(-1.6,0,8.),2.6)): HEADV[_n]=(_a,_p,4,c_,w_,1000,1000)
HEADV['step']=(-60,'step',3,(0,0,4.9),7.6,1540,2200)
# ---------- light, camera, render""")
exec(compile(src,'body.py','exec'))
