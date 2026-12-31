# Does the swing move as it should? blender -b FILE -P swing.py -- pose|film. Changes nothing in the file.
# pose: at rest and posed; pulled aside and let go: pictures per swing, how much is left. film: which joint follows when, bends, how near to arms and legs, speed.
import os,sys,time; HERE=os.path.dirname(os.path.abspath(__file__))
for f in('posing','film'): exec(open(f'{HERE}/{f}.py',encoding='utf8').read())
N={'tail':5,'cape':3,'cord':0}; H=PB['head']; H['Outlines while posing']=0.; nm=lambda n,k:f'{n}{k or ""}'
def tips(p='DEF-'): return np.array([[(PB[(p if n!='cord' or p=='DEF-' else '')+nm(n,k)+'.'+L].tail)[:] for k in(range(1,m+1) if m else(0,))][-1] for n,m in N.items() for L in'LR'])
def off(): return dict(zip([n+'.'+L for n in N for L in'LR'],np.linalg.norm(tips()-tips('ORG-'),axis=1).round(3).tolist()))
def chain(n,L,p='DEF-'): q=[PB[p+f'{n}{k}.{L}'] for k in range(1,N[n]+1)]; return np.array([b.head[:] for b in q]+[q[-1].tail[:]])
if sys.argv[-1]=='pose':
    H['Swing']=1.; pose('sheet'); sc.frame_set(1); upd(); print('SWING standing still, moved by',off()); 
    for n,k,ax in(('tail',1,'X'),('cape',1,'X'),('cord',0,'X')):
        c=nm(n,k)+'.L'; p=PB[c]; m=p.rotation_mode; p.rotation_mode='QUATERNION'
        for f,a in((1,25),(4,25),(5,0)): p.matrix_basis=Matrix(); upd(); turn(c,ax,a); p.keyframe_insert('rotation_quaternion',frame=f)
        p.animation_data if 0 else None; i=list(N).index(n)*2; o=[]
        for f in range(1,110): sc.frame_set(f); d=(tips()-tips('ORG-'))[i]; o.append(d[1])
        o=np.array(o[4:]); z=[j for j in range(1,len(o)) if o[j-1]*o[j]<0]; pk=[round(float(abs(o[a:b]).max()/abs(o[0])),2) for a,b in zip(z,z[1:]+[len(o)])]; print('SWING',n,'let go: through the middle after',z[:5],'pictures; swings out to',pk[:4],'of the start')
        rig.animation_data_clear if 0 else [rig.animation_data.action.fcurves.remove(x) for x in list(getattr(rig.animation_data.action,'fcurves',[]))]; rig.animation_data.action=None; p.matrix_basis=Matrix(); p.rotation_mode=m; sc.frame_set(1); upd()
    H['Swing']=0.; pose('sheet'); turn('head','X',20); print('SWING slider off, head bowed',off())
else:
    film(); H['Swing']=1.; upd(); sc.frame_set(1); A={(n,L):[] for n in('tail','cape') for L in'LR'}; O={k:[] for k in A}; B={k:[] for k in((n,L) for n in('upperarm','forearm','hand','thigh','shin') for L in'LR')}; t=time.time()
    for f in range(1,END+1):
        sc.frame_set(f); [A[k].append(chain(*k)) for k in A]; [O[k].append(chain(*k,'ORG-')) for k in O]; [B[k].append((np.array(PB['DEF-%s.%s'%k].head),np.array(PB['DEF-%s.%s'%k].tail))) for k in B]
    print('SWING pictures a second',round(END/(time.time()-t),1)); s=np.linspace(0,1,13)[:,None]
    for k in A:
        a=np.array(A[k]); e=np.linalg.norm(a-np.array(O[k]),axis=2)[:,1:]; d=np.diff(a,axis=1); d/=np.linalg.norm(d,axis=2,keepdims=True); bend=np.degrees(np.arccos(np.clip((d[:,1:]*d[:,:-1]).sum(2),-1,1)))
        print('SWING',k,'behind the stiff one at most',e.max(0).round(2).tolist(),'first peak at',(e[12:44].argmax(0)+13).tolist(),'| largest bend',bend.max(0).round().tolist(),'drawn',bend[0].round().tolist(),'| left at the end',e[-1,-1].round(2))
        for b,v in B.items():
            m=[min(np.linalg.norm((p0+(p1-p0)*s)[:,None]-(q0+(q1-q0)*s)[None],axis=2).min() for p0,p1 in zip(a[f],a[f][1:])) for f in range(END) for q0,q1 in[v[f]]]
            if min(m)<.3: print('SWING    near',b,round(float(min(m)),2),'at',int(np.argmin(m))+1,'| pictures under .2:',sum(x<.2 for x in m),'| at the start',round(float(m[0]),2))
