# Does a rendered film show the swing, stored and not stored? blender -b FILE -P film_test.py -- stored|raw|play|off, then python film_test.py
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); P=HERE+'/renders/rig/faces/film_'; LAST=26
if '--' not in sys.argv:
    from PIL import Image; import numpy as np
    r=lambda n:np.array(Image.open(P+n+'.png').convert('RGBA')).astype(int); c=lambda a,b:int((np.abs(r(a)-r(b)).max(2)>30).sum()); l='%04d'%LAST; print('FILM pixels that differ from the played picture: stored film',c('stored'+l,'play'),', film without storing',c('raw'+l,'play'),', no swing',c('off','play'))
else:
    m=sys.argv[-1]
    for f in('posing','film'): exec(open(f'{HERE}/{f}.py',encoding='utf8').read())
    film(); H=PB['head']; aim(-20,3,(0,0,5.35),6.6,270,480); H['Swing']=float(m!='off'); upd(); sc.frame_end=LAST
    if m in('stored','raw'):
        if m=='stored': H['Swing']=0.; store_swing(); print('FILM slider after storing',H['Swing'])
        sc.render.filepath=P+m; bpy.ops.render.render(animation=True)
    else:
        for f in range(1,LAST+1): sc.frame_set(f)
        snap(P+m+'.png')
