# The upper face through the turn, model only: both sides, 46 to 66 degrees -> renders/mid.png. After: FACE=1 SAVE=no V1="v46 v50 v52 v54 v56" V2="v58 v60 v63 v66 w46 w50 w52" V3="w54 w56 w58 w60 w63 w66" ./build.sh
from PIL import Image
def B(n): i=Image.open(f'renders/build/{n}.png').convert('RGBA'); b=Image.new('RGB',i.size,(232,232,232)); b.paste(i,(0,0),i); return b
A=(46,50,52,54,56,58,60,63,66); W=Image.new('RGB',(len(A)*330,1120))
for j,s in enumerate('vw'):
    for i,a in enumerate(A): c=(500,40,900,718) if s=='v' else (100,40,500,718); W.paste(B(f'{s}{a}').crop(c).resize((330,560),3),(i*330,j*560))
W.save('renders/mid.png')
