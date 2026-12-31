# How well the outlines agree: share of the joint area that drawing and model have in common, per view and per third of the height.
import os; from PIL import Image; import numpy as np
H=os.path.dirname(os.path.abspath(__file__))
for n,cx in (('front',247),('side',255),('back',254)):
    d=np.asarray(Image.open(f'{H}/references/{n}-view.png').convert('RGB')).astype(int); d=abs(d-d[6,6]).max(2)>32; d=np.roll(d,256-cx,1); m=np.asarray(Image.open(f'{H}/renders/block/{n}.png').resize((512,1024)))[...,3]>128
    f=lambda a,b:(d&m)[a:b].sum()/(d|m)[a:b].sum(); print(f'{n}: whole {f(0,1024):.0%}  head {f(0,190):.0%}  trunk and arms {f(190,520):.0%}  legs and cape {f(520,1024):.0%}   rows drawing {np.flatnonzero(d.any(1))[[0,-1]]} model {np.flatnonzero(m.any(1))[[0,-1]]}')
