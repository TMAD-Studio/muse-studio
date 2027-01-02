"""Exercise the actual landmarker and VMC loopback without a camera."""
import sys,socket
from pathlib import Path
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'muse'))
import tracker

class Frames:
    ready=True
    def isOpened(self): return True
    def read(self):
        if not self.ready: raise StopIteration
        self.ready=False
        return True,np.zeros((128,128,3),np.uint8)
    def release(self): pass

cv2.VideoCapture=lambda index: Frames()
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as receiver:
    receiver.bind(('127.0.0.1',0))
    receiver.settimeout(2)
    try: tracker.main(receiver.getsockname()[1],0)
    except StopIteration: pass
    for packet in tracker.packets(tracker.channels({}),(0.,0.,0.,1.)):
        # The smoothing loop has no fixed key order.
        got=receiver.recv(4096)
        assert got.split(b'\0')[0]==packet.split(b'\0')[0]
        assert len(got)%4==0
assert tracker.channels({'eyeBlinkLeft':.8})['Blink_L']==.8
blob=tracker.vrchat({'jawOpen':1.,'eyeBlinkLeft':.5})
assert blob.startswith(b'/tracking/face/v1\0') and len(blob)==132
assert blob[28+36]==255 and blob[28+9]==128
print('MediaPipe and VRChat OSC and VMC loopback passed')
