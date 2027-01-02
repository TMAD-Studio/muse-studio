"""Local webcam -> MediaPipe -> VMC OSC. Frames never leave this process."""
import math, socket, struct, sys, time
from pathlib import Path
START=time.perf_counter()

def string(s):
    b=s.encode()+b'\0'
    return b+b'\0'*(-len(b)%4)

def message(path,*values):
    tags=','+''.join('s' if isinstance(v,str) else 'f' for v in values)
    return string(path)+string(tags)+b''.join(string(v) if isinstance(v,str) else struct.pack('>f',float(v)) for v in values)

def packets(weights,rotation=None):
    yield string('/VMC/Ext/OK')+string(',i')+struct.pack('>i',1)
    yield message('/VMC/Ext/T',time.perf_counter()-START)
    for name,value in weights.items():
        yield message('/VMC/Ext/Blend/Val',name,min(1.,max(0.,float(value))))
    yield message('/VMC/Ext/Blend/Apply')
    if rotation is not None:
        yield message('/VMC/Ext/Bone/Pos','Head',0.,0.,0.,*rotation)

def vrchat(w):
    # VRChat Unified Expressions byte indices, OSC blob v1.
    values=bytearray(102)
    for offset,fields in (
        (0,'eyeLookOutRight eyeLookInRight eyeLookUpRight eyeLookDownRight eyeLookOutLeft eyeLookInLeft eyeLookUpLeft eyeLookDownLeft eyeBlinkRight eyeBlinkLeft'),
        (14,'eyeSquintRight eyeSquintLeft eyeWideRight eyeWideLeft'),
        (20,'browDownRight browDownLeft browInnerUp browInnerUp browOuterUpRight browOuterUpLeft'),
        (30,'cheekSquintRight cheekSquintLeft cheekPuff cheekPuff'),
        (36,'jawOpen jawRight jawLeft jawForward'),(43,'mouthClose'),
        (44,'mouthRollUpper mouthRollUpper mouthRollLower mouthRollLower'),
        (50,'mouthFunnel '*4+'mouthPucker '*4+'mouthUpperUpRight mouthUpperUpLeft'),
        (62,'noseSneerRight noseSneerLeft mouthLowerDownRight mouthLowerDownLeft mouthRight mouthLeft mouthRight mouthLeft mouthSmileRight mouthSmileLeft'),
        (74,'mouthFrownRight mouthFrownLeft mouthStretchRight mouthStretchLeft mouthDimpleRight mouthDimpleLeft mouthShrugUpper mouthShrugLower mouthPressRight mouthPressLeft')):
        for i,key in enumerate(fields.split(),offset):
            values[i]=round(255*max(0,min(1,w.get(key,0))))
    return string('/tracking/face/v1')+string(',b')+struct.pack('>I',102)+values+b'\0\0'

def channels(scores):
    w={k:float(v) for k,v in scores.items() if k!='_neutral'}
    def mean(name): return (w.get(name+'Left',0)+w.get(name+'Right',0))/2
    jaw=w.get('jawOpen',0)
    w.update(Blink_L=w.get('eyeBlinkLeft',0),Blink_R=w.get('eyeBlinkRight',0),
             Joy=mean('mouthSmile'),Angry=mean('browDown'),Sorrow=mean('mouthFrown'),
             A=jaw*(1-w.get('mouthFunnel',0)),I=mean('mouthStretch'),U=w.get('mouthPucker',0),
             E=mean('mouthSmile')*jaw,O=w.get('mouthFunnel',0),LookUp=mean('eyeLookUp'),
             LookDown=mean('eyeLookDown'),LookLeft=w.get('eyeLookOutLeft',0),LookRight=w.get('eyeLookOutRight',0))
    return w

def quaternion(m):
    import cv2, numpy as np
    r=cv2.Rodrigues(m[:3,:3])[0].reshape(3)
    a=float(np.linalg.norm(r))
    x,y,z=r*(math.sin(a/2)/max(a,1e-9))
    return (-x,-y,z,math.cos(a/2))

def main(port,index,output='vmc'):
    import cv2, mediapipe as mp
    runtime=Path(__file__).resolve().parents[1]/'.runtime'
    model=runtime/'face_landmarker.task'
    vision=mp.tasks.vision
    options=vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=model.read_bytes()),
        output_face_blendshapes=True,output_facial_transformation_matrixes=True,
        running_mode=vision.RunningMode.VIDEO,num_faces=1)
    endpoint=('127.0.0.1',port)
    with vision.FaceLandmarker.create_from_options(options) as tracker, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as udp:
        camera=cv2.VideoCapture(index)
        old={}
        try:
            if not camera.isOpened(): raise RuntimeError('Camera unavailable')
            print('Ready',flush=True)
            last=0
            while True:
                ok,frame=camera.read()
                if not ok: raise RuntimeError('No camera frames')
                now=max(last+1,int(time.monotonic()*1000))
                last=now
                image=mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
                result=tracker.detect_for_video(image,now)
                scores={s.category_name:s.score for s in result.face_blendshapes[0]} if result.face_blendshapes else {}
                current=channels(scores)
                old={k:.65*current.get(k,0)+.35*old.get(k,0) for k in old.keys()|current.keys()}
                rotation=quaternion(result.facial_transformation_matrixes[0]) if result.facial_transformation_matrixes else (0.,0.,0.,1.)
                if output=='vrchat': udp.sendto(vrchat(old),endpoint)
                else:
                    for data in packets(old,rotation): udp.sendto(data,endpoint)
                time.sleep(max(0.,.033-(time.monotonic()-now/1000)))
        finally:
            camera.release()

if __name__=='__main__': main(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else 'vmc')
