"""模拟孪生与短窗口。用法：twin.py real <秒> | twin.py sim <像素噪声> <种子>"""
import sys,json,numpy as np,pathlib
OUT=pathlib.Path(__file__).parents[2]/'results'
from predict import *
import world as Wd
from compare import L
from scipy.optimize import least_squares
if sys.argv[1]=='real':
    w=float(sys.argv[2]); e=[]
    for n,t in T.items():
        if n=='OCT15': continue
        t=np.array(t); t=t[(t[:,0]>H[n][0]+.2)&((t[:,0]-H[n][0])/FPS<=w)]
        if len(t)<5: continue
        q,_,_=fit((t[:,0]-H[n][0])/FPS,t[:,1:3],np.array(CAM[n]),F[n]['foot'],2.); e.append((land(q[None])[0]-L[n]).tolist())
    json.dump(e,open(OUT/f'16_tw_real_{w}.json','w'))
else:
    s,seed=float(sys.argv[2]),int(sys.argv[3]); g=np.random.default_rng(seed); P=json.load(open(D/'pred.json')); N=list(P); Q=np.array([P[n]['theta'] for n in N]); m=len(N)
    thr=np.array(CAM['ref']); b=least_squares(calib.res,thr,x_scale=[100,.01,1,1,1,.1,.1,.1]); CC=np.linalg.inv(b.jac.T@b.jac)*4      # 角点误差 2 px 对应的相机误差
    t=dict(p0=Q[:,:3],speed=Q[:,3],elev=Q[:,4],azim=Q[:,5],spin=g.normal(1700,450,m),side=g.normal(0,300,m),cd=g.normal(.53,.03,m),cd_spin=g.uniform(0,1,m),cl_scale=g.normal(1,.15,m),cl_off=g.normal(0,.02,m),rho=np.full(m,RHO)*g.normal(1,.015,m),tau=np.full(m,6.),
           wind=np.stack([g.normal(0,1.5,m),g.normal(0,1.5,m),np.zeros(m)],1)); sim=Wd.fly(t,dt=DT,t_max=2.5,frame_every=1); e=[]
    for i,n in enumerate(N):
        k=np.array(T[n]); k=k[k[:,0]>H[n][0]+.2]; ts=(k[:,0]-H[n][0])/FPS; f=np.clip(ts/DT,0,None); j=np.floor(f).astype(int); a=(f-j)[:,None]; X=sim['frames'][i]; X=X[j]*(1-a)+X[j+1]*a
        th=np.array(CAM[n]); px=calib.project(th,X); rho=np.exp(-1/FPS/.04); w=np.zeros_like(px); w[0]=g.normal(size=2)
        for u in range(1,len(px)): w[u]=rho*w[u-1]+np.sqrt(1-rho**2)*g.normal(size=2)
        px=px+s*np.sqrt(.5)*(w+g.normal(size=px.shape)); q,_,_=fit(ts+g.normal(0,.2)/FPS,px,th+g.multivariate_normal(np.zeros(8),CC),Q[i,:2]+[-.3,.6]+g.normal(0,.36,2),2.)
        e.append((land(q[None])[0]-sim['land'][i]).tolist())
    json.dump(e,open(OUT/f'16_tw_sim_{s}_{seed}.json','w'))
