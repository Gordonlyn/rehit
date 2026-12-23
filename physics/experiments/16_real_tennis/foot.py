"""击球前后球员脚的位置：前景大块的最低点投到地面。"""
import cv2,numpy as np,json,calib
from scipy.optimize import least_squares
H=json.load(open('hits.json')); out={}
for n,h in H.items():
    if not h: continue
    z=np.load(f'trk/{n}.npz'); c=cv2.VideoCapture(f'clips/{n}.mp4'); k=int(round(h[0])); c.set(1,k); o,f=c.read(); med=z['med']
    c.set(1,0); _,f0=c.read()
    # 背景用远离击球的几帧中位数会残留人影，这里直接用击球帧与片头、片尾帧的差的较小者
    c.set(1,int(z['n'])-1); _,f1=c.read(); f1=f0 if f1 is None else f1
    d=np.minimum(np.abs(f.astype(int)-f0).sum(2),np.abs(f.astype(int)-med).sum(2)*3).astype(int); m=(d>70).astype(np.uint8); m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3))),cv2.MORPH_CLOSE,np.ones((25,25)))
    m[:300]=0; q,lab,st,ce=cv2.connectedComponentsWithStats(m); j=1+np.argmax(st[1:,4]); ys,xs=np.where(lab==j); yb=ys.max()-4; xb=np.median(xs[ys>ys.max()-25])
    g=least_squares(lambda a:(calib.project(z['th'],[a[0],a[1],0])[0]-[xb,yb]),[0,0]).x; out[n]=dict(foot=g.tolist(),px=[float(xb),float(yb)],area=int(st[j,4])); print(n,g.round(2),int(xb),yb,int(st[j,4]))
json.dump(out,open('foot.json','w'))
