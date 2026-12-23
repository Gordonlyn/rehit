"""真实网球：用出手后画面里看到的飞行（约 0.3–0.5 秒）反推出球参数，预测落点。这一步不读落点表。
再造「模拟孪生」：同样的机位、帧数、像素误差、站位误差，用 world.py 的球（含风、侧旋、升阻力波动）做同样的预测。"""
import numpy as np, json, sys, pathlib
HERE=pathlib.Path(__file__).parent; D=HERE/'data'; sys.path[:0]=[str(HERE.parents[1]),str(HERE.parent)]; J=lambda n: json.load(open(D/n))
from rehit_physics.flight import simulate, launch_to_vectors
import calib
from scipy.optimize import least_squares
FPS=60000/1001; RHO=1.17; DT=1/240
T,H,F,CAM=J('tracks.json'),J('hits.json'),J('foot.json'),J('cams.json')
MU=np.array([0,0,.95,28,8,0,1700,.51]); SD=np.array([.5,3,.4,8,8,20,500,.05]); STEP=np.array([1e-3,1e-3,1e-3,1e-2,1e-2,1e-2,5,1e-3])
def path(q,ts):
    v,w=launch_to_vectors(q[:,3],q[:,4],q[:,5],q[:,6]); s=simulate(q[:,:3],v,w,rho=RHO,cd=q[:,7],dt=DT,t_max=ts.max()+2*DT,frame_every=1)
    f=s['frames']; i=np.floor(ts/DT).astype(int); a=(ts/DT-i)[None,:,None]; return f[:,i]*(1-a)+f[:,i+1]*a
def land(q): v,w=launch_to_vectors(q[:,3],q[:,4],q[:,5],q[:,6]); return simulate(q[:,:3],v,w,rho=RHO,cd=q[:,7])['land']
def fit(ts,px,cam,foot,sig,mu=MU,sd=SD):
    m=mu.copy(); m[0]=foot[0]+.3; m[1]=foot[1]-.6; best=None      # 击球点大致在脚前 0.3 米、右侧 0.6 米；先验给得很宽
    def res(Q):
        P=path(Q,ts); u=calib.project(cam,P.reshape(-1,3)).reshape(len(Q),-1,2); e=((u-px)/sig).reshape(len(Q),-1); e=np.sign(e)*np.sqrt(2*(np.sqrt(1+(e/3)**2)-1))*3; return np.concatenate([e,(Q-m)/sd],1)
    fun=lambda q:res(q[None])[0]
    def jac(q): r=res(np.vstack([q,q+np.diag(STEP)])); return ((r[1:]-r[0])/STEP[:,None]).T
    for sp in (22,32):
        q0=m.copy(); q0[3]=sp; r=least_squares(fun,q0,jac=jac,x_scale=sd,bounds=([-5,-9,.05,8,-20,-60,-1000,.2],[5,9,3,70,50,60,5000,1.]),max_nfev=40)
        if best is None or r.cost<best.cost: best=r
    return best.x,np.linalg.inv(best.jac.T@best.jac),best
def smooth(t): return float(np.sqrt(np.mean([np.sum((np.polyval(np.polyfit(t[:,0]-t[0,0],t[:,c],4),t[:,0]-t[0,0])-t[:,c])**2)/(len(t)-5) for c in (1,2)])))
if __name__=='__main__':
    out={}
    for n,t in T.items():
        if n=='OCT15': continue
        t=np.array(t); t=t[t[:,0]>H[n][0]+.2]; cam=np.array(CAM[n]); s=smooth(t); ts=(t[:,0]-H[n][0])/FPS
        q,c,b=fit(ts,t[:,1:3],cam,F[n]['foot'],2.); r=calib.project(cam,path(q[None],ts)[0])-t[:,1:3]; L=land(q[None])[0]
        out[n]=dict(theta=q.tolist(),sd=np.sqrt(np.diag(c)).tolist(),land=L.tolist(),window=float(ts[-1]),frames=len(t),jitter=s,resid=float(np.sqrt(np.mean(r**2)))); z=out[n]
        print(n,'窗口%.2f 帧%d 抖动%.2f 残差%.2f'%(ts[-1],len(t),s,z['resid']),q.round(2),'落点',L.round(2),flush=True)
    json.dump(out,open(D/'pred.json','w'),indent=1)
