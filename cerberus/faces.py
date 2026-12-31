# Expressions from several angles -> renders/rig/faces1.png, faces2.png. Run: ./faces.sh
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); OUT=HERE+'/renders/rig/faces/'
E_=[('Neutral',{}),('Blink .25',dict(Blink=.25)),('Blink .5',dict(Blink=.5)),('Blink .75',dict(Blink=.75)),('Blink',dict(Blink=1)),('Wink left',dict(Blink_left=1,Smile=1)),('Happy',dict(Happy_eyes=1,Grin=1)),('Surprised',dict(Wide_eyes=1,Mouth_O=.8,Brows_up=1)),('Angry',dict(Brows_angry=1,Frown=1)),('Sad',dict(Brows_sad=1,Frown=.7,Blink=.25)),
 ('Smile',dict(Smile=1)),('Grin',dict(Grin=1)),('A',dict(Mouth_A=1)),('I',dict(Mouth_I=1)),('U',dict(Mouth_U=1)),('E',dict(Mouth_E=1)),('O',dict(Mouth_O=1)),('Look left',dict(look=(1,0))),('Look right',dict(look=(-1,0))),('Look up',dict(look=(0,1))),('Look down',dict(look=(0,-1))),('Half + left',dict(Blink=.4,look=(1,0)))]
ANG=(0,-38,38,-54,-62,-90); W=340
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw,ImageFont
    f=ImageFont.truetype('arial.ttf',22)
    for j,r in enumerate((range(0,11),range(11,22))):
        S=Image.new('RGB',(W*len(ANG)+130,W*len(r)),(228,228,230)); d=ImageDraw.Draw(S)
        for y,i in enumerate(r):
            d.text((8,W*y+W//2),E_[i][0],(30,30,30),f)
            for k,a in enumerate(ANG): p=Image.open(f'{OUT}{i}_{a}.png').convert('RGBA'); S.paste(p,(130+W*k,W*y),p)
        S.save(f'{HERE}/renders/rig/faces{j+1}.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); a_,n_=map(int,sys.argv[sys.argv.index('--')+1:][:2]); pose('sheet')
    for i,(t,k) in enumerate(E_):
        if i%n_==a_:
            face(**k)
            for a in ANG: aim(a,0,(-.12*math.sin(math.radians(a))*0,-.3,8.66),1.0,W,W); snap(f'{OUT}{i}_{a}.png')
