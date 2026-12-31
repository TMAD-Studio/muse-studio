# How far the nose tip stands from the near pupil, in px of the head sheet, video against model, at the turntable's angles -> prints a table. Run after ./video.sh. Video numbers read off renders/video_face.png by hand, so +-2.
import os,json,numpy as np; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); VID={'v54':(73,47),'v65':(75,48.5),'v80':(66,46.5),'w56':(78,48.5),'w78':(44,43)}
for n,(dx,dy) in VID.items():
    r=np.asarray(Image.open(f'{H}/renders/build/{n}.png').convert('RGBA')).astype(int); q=json.load(open(f'{H}/renders/build/{n}.json'))[0 if n[0]=='v' else 1]; z=r.shape[1]/(1.24/.39*108); cy=518-(8.66-8.26)/.39*108
    s=1 if n[0]=='v' else -1; skin=(r[...,3]>200)&(r[...,0]>225)&(r[...,1]>185)&(r[...,2]>150)&(r[...,2]<215); best=None
    for row in np.arange(q[1]+36,q[1]+62,.5):
        x=np.nonzero(skin[int(r.shape[0]/2+(row-cy)*z)])[0]
        if len(x): e=((x.max() if s>0 else x.min())-r.shape[1]/2)/z; best=max(best or (-1e9,0),(s*(e-q[0]),-row))
    print(f'{n}: across video {dx:5.1f} model {best[0]:5.1f}   down video {dy:5.1f} model {-best[1]-q[1]:5.1f}')
