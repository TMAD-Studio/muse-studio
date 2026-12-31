# Which face shape shows for a camera deg from her nose (+ her left). The one place for these ramps: head.py uses it for pictures, inside.py for the saved file, and the rig's drivers must copy it.
KEYS={1:'Side view',2:'45 from her right',3:'45 from her left',4:'Far locks from her right',5:'Far locks from her left',6:'Turning from her right',7:'Turning from her left',8:'Nose waits'}
def weights(deg):
    g=abs(deg); f=lambda x:(lambda t:t*t*(3-2*t))(min(max(x,0.),1.)); side=f((g-51)/15); q=f(g/36)*(1-side); far=f(g/36)*(1-f((g-55)/5)); md=f((g-47)/3.5)*(1-side); r=deg<0
    return {1:side,2:q*r,3:q*(not r),4:far*r,5:far*(not r),6:md*r,7:md*(not r),8:side*(1-f((g-57.6)/2.2))}
