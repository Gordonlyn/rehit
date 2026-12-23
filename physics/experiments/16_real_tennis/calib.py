import numpy as np
from scipy.optimize import least_squares
N=11.885
P=[(0,5.485,0,206.3,974),(0,-5.485,0,1731.8,984.7),(5.485,4.115,0,553.3,481),(5.485,-4.115,0,1385,484.7),(5.485,0,0,967.2,481.8),(0,4.115,0,398.7,973),(0,-4.115,0,1537,983),
   (N,6.40,1.07,458,89),(N,6.40,0,475,165),(N,-6.40,1.07,1490,89),(N,-6.40,0,1472.5,161.5),(N,0,.914,971.7,96)]
L=[(-5.485,1388,147),(-5.485,1330,0),(-4.115,1280,140),(-4.115,1240,0),(4.115,660,148),(4.115,706,0),(5.485,617,0),(0,972,10),(-5.485,1409.5,197),(-5.485,1520,470),(-5.485,1592,645),(-4.115,1299,195),(-4.115,1433,648),(4.115,645,193),(5.485,526,215),(5.485,325,690),(5.485,411,488),(0,970,195)]
P=np.array(P,float);L=np.array(L,float)
def rot(a):
    import cv2; return cv2.Rodrigues(np.asarray(a,float))[0]
def project(th,X):
    f,k=th[0],th[1]; Y=(np.atleast_2d(X)-th[2:5])@rot(th[5:8]).T; u=Y[:,:2]/Y[:,2:]; r=(u*u).sum(1); return u*(1+k*r)[:,None]*f+[960,540]
def res(th,kon=1):
    a=(project(th,P[:,:3])-P[:,3:])
    s=np.linspace(-1,24,260); b=[]
    for y,u,v in L:
        q=project(th,np.stack([s,0*s+y,0*s],1)); i=np.argmin(((q-[u,v])**2).sum(1)); i=min(max(i,1),len(s)-2); d=q[i+1]-q[i-1]; b.append(((u-q[i,0])*d[1]-(v-q[i,1])*d[0])/np.hypot(*d))
    return np.concatenate([a.ravel(),b,[th[1]/.05]])
def start(h=10,xb=-9,f=1500,look=(6,0,0)):
    c=np.array([xb,0,h],float); z=np.array(look)-c; z/=np.linalg.norm(z); x=np.cross(z,[0,0,1]); x/=np.linalg.norm(x); y=np.cross(z,x); import cv2
    return np.r_[f,0,c,cv2.Rodrigues(np.stack([x,y,z]))[0].ravel()]
if __name__=='__main__':
    best=min((least_squares(res,start(h,xb,f),x_scale=[100,.01,1,1,1,.1,.1,.1],loss='soft_l1',f_scale=2) for h in (8,12) for xb in (-6,-12) for f in (1300,1800)),key=lambda r:r.cost)
    th=best.x; r=res(th); print('f,k1,cam',th[:5].round(3)); print('pt res',r[:24].reshape(-1,2).round(1).tolist()); print('line res',r[24:42].round(1)); 
    J=best.jac; c=np.linalg.inv(J.T@J)*2; print('sd',np.sqrt(np.diag(c)).round(3)); np.save('th_ref.npy',th)
