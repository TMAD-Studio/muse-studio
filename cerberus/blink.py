# Numbers for the face: blender -b FILE -P blink.py. How much of a sideways look is left at every stage of a blink, how far the brow dips, where the shut lid lies, how far the chin goes, updates a second
import os,time; HERE=os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet'); F,H_=bpy.data.objects['Face paint'],bpy.data.objects['Head']
def pts(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q=np.empty(len(e.data.vertices)*3); e.data.vertices.foreach_get('co',q); return q.reshape(-1,3)[:len(o.data.vertices)]
E_=np.array([e.vertices[:] for e in F.data.edges]); l=np.arange(len(F.data.vertices))
while 1:                                                                         # the drawn pieces, told apart by their number of points (paint() in head.py)
    m=np.minimum(l[E_[:,0]],l[E_[:,1]]); k=l.copy(); np.minimum.at(k,E_[:,0],m); np.minimum.at(k,E_[:,1],m); k=k[k]
    if (k==l).all(): break
    l=k
piece=lambda n:[np.nonzero(l==g)[0] for g in np.unique(l) if (l==g).sum()==n]; iris,lash,white,brow=piece(612),piece(1050),piece(900),piece(176); assert [len(x) for x in(iris,lash,white,brow)]==[2]*4
for ang in(0,-38,38,-54):
    aim(ang); r=math.radians(ang); X=np.array((math.cos(r),math.sin(r),0)); s=lambda **k:(face(**k),pts(F))[1]; o=s(); full=[((s(look=(1,0))-o)@X)[i].mean() for i in iris]
    print('BLINK',ang,'look to her left, % left at blink 0 .25 .5 .75 .95, happy .5 (her right eye, her left eye):',[[round(100*((s(look=(1,0),**k)-s(**k))@X)[i].mean()/f) for i,f in zip(iris,full)] for k in[dict(Blink=b) for b in(0,.25,.5,.75,.95)]+[dict(Happy_eyes=.5)]])
    c=s(Blink=1); print('BLINK',ang,'brow dips',[round(float((o-c)[i,2].mean()),4) for i in brow],'shut lash, lowest point: % of the way from upper to lower lid',[round(100*(o[w,2].max()-c[i,2].min())/(o[w,2].max()-o[w,2].min())) for i,w in zip(lash,white)])
aim(0); face(); a=pts(H_)[:,2].min(); print('BLINK chin drops by',{m:round(float(a-(face(**{m:1}),pts(H_))[1][:,2].min()),4) for m in('Mouth_A','Mouth_O','Mouth_E','Grin','Mouth_U','Mouth_I')})
for out in(1.,0.):
    PB['head']['Outlines while posing']=out; upd(); t=time.time(); n=0
    while time.time()-t<4: PB['head']['Blink']=(n%10)/10; PB['chest_fk'].rotation_euler.x=n%7*.01; upd(); n+=1
    print('BLINK updates a second, outlines',out,round(n/4,1))
