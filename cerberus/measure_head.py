# Enlarged measuring grids of the head sheet's views -> renders/hgrid_*.png. Pixel numbers count inside each 1088x928 view.
import os; from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__)); s=Image.open(H+'/references/head-sheet.png').convert('RGB'); f=ImageFont.truetype('arial.ttf',15)
N=dict(front=(0,0),q_right=(1,0),right=(2,0),back=(0,1),left=(1,1),q_left=(2,1))
V={n:s.crop((c*1088,r*928,c*1088+1088,r*928+928)) for n,(c,r) in N.items()}
for n,v in V.items(): v.save(f'{H}/references/head-{n}.png')
def grid(n,x0,y0,x1,y1,k,step,name):
    i=V[n].crop((x0,y0,x1,y1)).resize((int((x1-x0)*k),int((y1-y0)*k)),Image.LANCZOS); d=ImageDraw.Draw(i)
    for x in range(-(-x0//step)*step,x1,step): d.line([((x-x0)*k,0),((x-x0)*k,i.height)],fill=(0,90,255) if x%100 else (255,0,200)); d.text(((x-x0)*k+2,1),str(x),fill=(0,0,160),font=f)
    for y in range(-(-y0//step)*step,y1,step): d.line([(0,(y-y0)*k),(i.width,(y-y0)*k)],fill=(0,90,255) if y%100 else (255,0,200)); d.text((1,(y-y0)*k+1),str(y),fill=(0,0,160),font=f)
    i.save(f'{H}/renders/hgrid_{name}.png'); return i.size
if __name__=='__main__':
    print(grid('front',300,40,790,620,2,20,'front'),grid('right',280,20,860,620,2,20,'right'),grid('back',300,40,790,620,2,20,'back'),grid('q_right',300,0,860,620,2,20,'q_right'))
    print(grid('front',430,330,660,530,6,10,'face'),grid('right',600,300,800,520,6,10,'rface'),grid('q_right',560,290,790,520,6,10,'qface'))
