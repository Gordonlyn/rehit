"""追球：每帧配准到参考帧（地面特征），减背景，找黄绿色小球。输出 npz：每帧候选点（配准到本片第 0 帧）和相机。"""
import cv2, numpy as np, sys, pathlib
from scipy.optimize import least_squares
import calib
def feats(g, mask=None):
    s=cv2.SIFT_create(4000,contrastThreshold=.02); return s.detectAndCompute(g,mask)
def homo(ka,da,kb,db,th=3):
    m=cv2.BFMatcher().knnMatch(da,db,k=2); m=[a for a,b in m if a.distance<.75*b.distance]
    H,i=cv2.findHomography(np.float32([ka[a.queryIdx].pt for a in m]),np.float32([kb[a.trainIdx].pt for a in m]),cv2.RANSAC,th); return H,int(i.sum())
def run(path, ref, out):
    c=cv2.VideoCapture(str(path)); F=[]
    while True:
        o,f=c.read()
        if not o: break
        F.append(f)
    G=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in F]; k0,d0=feats(G[0]); Hs=[np.eye(3)]
    # 片内：光流配准到第 0 帧
    p0=np.float32([k.pt for k in k0])[:1500].reshape(-1,1,2)
    for g in G[1:]:
        p,s,_=cv2.calcOpticalFlowPyrLK(G[0],g,p0,None,winSize=(21,21),maxLevel=3); s=s.ravel()==1; H,_=cv2.findHomography(p[s],p0[s],cv2.RANSAC,1.5); Hs.append(H)
    W=[cv2.warpPerspective(f,H,(1920,1080)) for f,H in zip(F,Hs)]
    med=np.median(np.stack(W[::max(1,len(W)//25)]),0).astype(np.uint8); C=[]
    for w in W:
        d=w.astype(int)-med; m=((d[...,1]>18)&(w[...,1].astype(int)-w[...,0]>25)&(np.abs(d).sum(2)>50)).astype(np.uint8)
        n,lab,st,ce=cv2.connectedComponentsWithStats(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3))))
        C.append([(ce[j][0],ce[j][1],st[j][4],st[j][2],st[j][3]) for j in range(1,n) if 6<=st[j][4]<=900])
    # 片间：参考片的地面特征 -> 本片，重新解相机
    kr,dr,thr=ref; H,ni=homo(kr,dr,k0,d0); q=cv2.perspectiveTransform(np.float32(calib.project(thr,GR))[None],H)[0]; ok=(q[:,0]>0)&(q[:,0]<1920)&(q[:,1]>0)&(q[:,1]<1080)
    fr=lambda a:(calib.project(np.r_[thr[:2],a],GR[ok])-q[ok]).ravel()
    s=least_squares(fr,thr[2:],x_scale=[1,1,1,.1,.1,.1]); th=np.r_[thr[:2],s.x]
    np.savez(out,th=th,inl=ni,reproj=float(np.sqrt(np.mean(s.fun**2)*2)),n=len(F),drift=float(np.max([np.abs(H[:2,2]).max() for H in Hs])),cand=np.array([(i,*x) for i,cc in enumerate(C) for x in cc],float),med=med)
    return th,ni,float(np.sqrt(np.mean(s.fun**2)*2))
GR=np.array([(x,y,0) for x in np.linspace(0,11.5,8) for y in np.linspace(-6,6,7)],float)
if __name__=='__main__':
    thr=np.load('th_ref.npy'); k,d=feats(cv2.cvtColor(cv2.imread('f_01.png'),cv2.COLOR_BGR2GRAY)); pathlib.Path('trk').mkdir(exist_ok=True)
    for p in sys.argv[1:]:
        p=pathlib.Path(p); th,ni,e=run(p,(k,d,thr),f'trk/{p.stem}.npz'); print(p.stem,'inliers',ni,'reproj',round(e,2),'cam',th[2:5].round(2),flush=True)
