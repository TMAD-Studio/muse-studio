# Any renders side by side on grey, for a quick look: contact.py out.png columns size names...
import sys,os; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); o,c,n,*v=sys.argv[1:]; c=int(c); n=int(n); W=Image.new('RGB',(c*n,-(-len(v)//c)*n),(232,232,232))
for k,x in enumerate(v): i=Image.open(f'{H}/renders/build/{x}.png'); i=i.resize((n*i.width//max(i.size),n*i.height//max(i.size)),Image.LANCZOS); W.paste(i,(k%c*n,k//c*n),i)
W.save(f'{H}/renders/{o}')
