# Widths of the saved model against edges read by hand from the drawings: blender -b cerberus.blend -P extents.py. Half widths and depths in px; "+" = model wider.
import bpy,numpy as np
dg=bpy.context.evaluated_depsgraph_get()
for a in bpy.data.objects:
    if a.type=='ARMATURE': a.data.pose_position='REST'
bpy.context.view_layer.update()
def P(n):
    o=bpy.data.objects[n].evaluated_get(dg); me=o.to_mesh(); v=np.array([o.matrix_world@q.co for q in me.vertices]); e=np.array([q.vertices for q in me.edges]); return v,e
def at(names,row):
    z=(1005-row)/100; r=[]
    for n in names:
        if n not in bpy.data.objects: continue
        v,e=P(n); a,b=v[e[:,0]],v[e[:,1]]; k=(a[:,2]-z)*(b[:,2]-z)<0; t=((z-a[k,2])/(b[k,2]-a[k,2]))[:,None]; r.append(a[k]+(b[k]-a[k])*t)
    return np.concatenate(r)
SH=['Shoe.L','Toe cap.L','Heel cup.L','Shoe trim.L','Shoe gems.L']
T=[('Bodice','w',{290:56,300:53.5,310:51,320:48,330:45.5,336:45,345:47.5}),('Bodice','b',{325:250,335:255,345:257,355:253}),('Body','w',{370:57,380:62.5,388:65}),('Body','f',{320:320,330:320,345:318.5,360:317,380:316}),('Body','b',{372:247,380:246}),('Shorts','w',{455:85,470:86}),
 ('Boot.L','o',{540:89,560:84.5,580:81,600:77.5,620:74.5,650:72,690:72,730:79.5,745:81,760:79.5,780:74,800:69,820:65.5,840:63}),('Boot.L','i',{550:10.5,580:12,620:16,660:16.5,710:19.5,730:20.5,760:20,780:23.5,800:28.5,820:30,840:31}),('Boot.L','b',{540:221,560:222,590:225,620:227,650:229,690:223,710:217,730:211,760:210,780:213,800:219,830:227,855:231}),(SH,'o',{880:64,900:66,930:64,950:63,980:70,990:67}),(SH,'i',{880:26,900:24,930:18,950:28,980:26,990:27}),('Boot.L','f',{590:291.5,620:288,800:262,830:261.5,855:262})]
for n,k,d in T:
    out=[]
    for r,t in d.items():
        p=at([n] if isinstance(n,str) else n,r); m=dict(w=np.abs(p[:,0]).max()*100,o=p[:,0].max()*100,i=p[:,0].min()*100,f=255-100*p[:,1].min(),b=255-100*p[:,1].max())[k]; e=m-t if k in'wof' else t-m; out.append(f'{r}:{e:+.1f}')
    print('EXT',n if isinstance(n,str) else 'Shoe with plates',dict(w='half width',o='outer',i='inner',f='front',b='back')[k],' '.join(out))
