# The turntable's own frames above, the model at the same angle below, at one scale and lined up on the near pupil -> renders/video_face.png. Needs renders/build/v*.png and w*.png (./video.sh). The video turns unevenly: A holds the angle fitted for each frame.
import os,json,av; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); K=1.36; N=520; S=N/200; BG=(222,222,222); fr=[f.to_image() for f in av.open(H+'/references/turntable-head.mp4').decode(video=0)]
A=[('v',f,a,x,y) for f,a,x,y in((0,0,356.3,275.7),(6,11,385.5,274.6),(12,25,416,272.6),(16,33,435,270.7),(20,40,456,266.5),(24,46,474,263.7),(28,54,490,263.7),(32,65,504,264.5),(36,80,515,267.6))]+[('w',f,a,x,y) for f,a,x,y in((117,20,409,275.3),(111,38,362,274.6),(108,48,340.6,271.5),(105,56,317.6,270.3),(99,78,274,270.3))]
if __name__=='__main__':
    c=5; rows=(len(A)+c-1)//c; W=Image.new('RGB',(c*N,rows*(2*N+12)),BG)
    for i,(k,f,a,x,y) in enumerate(A):
        X,Y=i%c*N,i//c*(2*N+12); fx=70 if k=='v' else 130; m=S*K; W.paste(fr[f].transform((N,N),Image.AFFINE,(1/m,0,x-fx/K,0,1/m,y-62/K),Image.BICUBIC),(X,Y)); p=f'{H}/renders/build/{k}{a}'
        if os.path.exists(p+'.png'):
            r=Image.open(p+'.png'); b=Image.new('RGB',r.size,(232,232,232)); b.paste(r,(0,0),r); q=json.load(open(p+'.json'))[0 if k=='v' else 1]; z=r.width/(1.24/.39*108); cy=518-(8.66-8.26)/.39*108; W.paste(b.transform((N,N),Image.AFFINE,(z/S,0,r.width/2+(q[0]-fx)*z,0,z/S,r.height/2+(q[1]-62-cy)*z),Image.BICUBIC,fillcolor=(232,232,232)),(X,Y+N))
    W.save(H+'/renders/video_face.png')
