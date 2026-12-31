# Something is changed, or the picture jumps, in the middle of playing: does the swing go wrong? ./restart.sh FILE runs every case in a Blender of its own (once played, Blender only replays what it stored). Changes nothing in FILE.
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); m=sys.argv[-1]
for f in('posing','film'): exec(open(f'{HERE}/{f}.py',encoding='utf8').read())
for o in bpy.data.objects:
    if o.type=='MESH' and o.name!='Swing': o.hide_viewport=True
film(); H=PB['head']; H['Swing']=1.; upd(); vl=bpy.context.view_layer; O={}
def play(a,b):
    for f in range(a,b): sc.frame_set(f); q=PB['DEF-soft.thigh.L']; p=q.parent; O[f]=[(q.matrix.translation-p.matrix@p.bone.matrix_local.inverted()@q.bone.head_local).length,(PB['DEF-tail5.L'].tail-PB['ORG-tail5.L'].tail).length]
def sl(k,*v):
    for x in v: H[k]=x; vl.update()
sc.frame_set(1)
if m=='undisturbed': play(1,90)
if m=='softness': play(1,49); sl('Softness',.3,1.); play(49,90)
if m=='smile': play(1,49); sl('Smile',.5,0.); play(49,90)
if m=='swing_off_on': play(1,49); sl('Swing',0.,1.); play(49,90)
if m=='jump_ahead': play(1,20); sc.frame_set(49); play(50,90)
if m=='jump_back': play(1,60); sc.frame_set(20); play(21,90)
if m=='posed': play(1,49); turn('head','X',12); vl.update(); play(49,90)
if m=='refresh': play(1,49); rig.update_tag(); upd(); play(49,90)
print('RESTART',m.ljust(13),'flesh',max(O[f][0] for f in range(50,88)).__round__(3),'| tail end behind at 50 55 60 70 80:',[round(O[f][1],2) for f in(50,55,60,70,80)])
