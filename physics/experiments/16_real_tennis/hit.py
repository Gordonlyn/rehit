"""没有声音，击球时刻从画面估计：来球轨迹和出球轨迹在图像上最接近的时刻。同时估计球员脚的位置。"""
import numpy as np, json, cv2, calib
from numpy.polynomial import polynomial as Pn
T=json.load(open('tracks.json')); out={}
for n,t in T.items():
    t=np.array(t); z=np.load(f'trk/{n}.npz'); C=z['cand']; k0=int(t[0,0]); best=None
    for e in range(k0-1,k0-16,-1):                       # 来球：从击球前往回连，图像上往上走
        for a in C[C[:,0]==e]:
            if np.hypot(*(a[1:3]-t[0,1:3]))>330: continue
            for b in C[C[:,0]==e-1]:
                v=b[1:3]-a[1:3]
                if not(-32<v[1]<-2.5 and abs(v[0])<20): continue
                tr=[a,b]; last=b[1:3]; vel=v; k=e-2; miss=0
                while k>=max(0,e-22) and miss<3:
                    c=C[C[:,0]==k]; pr=last+vel*(miss+1)
                    if len(c):
                        d=np.hypot(*(c[:,1:3]-pr).T); j=d.argmin()
                        if d[j]<4+2*miss: vel=.6*vel+.4*(c[j,1:3]-last)/(miss+1); last=c[j,1:3]; tr.append(c[j]); miss=0; k-=1; continue
                    miss+=1; k-=1
                if best is None or len(tr)>len(best): best=tr
    h=None
    if best is not None and len(best)>=8:
        q=np.array(best); f=lambda s,d,m: [Pn.polyfit(s[:m,0]-k0,s[:m,c],d) for c in (1,2)]
        A=f(q,2,12); B=f(t,2,8); g=np.linspace(-14,0,561); D=np.hypot(*[Pn.polyval(g,A[c])-Pn.polyval(g,B[c]) for c in (0,1)]); i=D.argmin(); h=(float(g[i]+k0),float(D[i]),len(best),int(q[0,0]))
    out[n]=h; print(n,'out0',k0,'hit',None if h is None else [round(x,2) for x in h])
json.dump(out,open('hits.json','w'))
