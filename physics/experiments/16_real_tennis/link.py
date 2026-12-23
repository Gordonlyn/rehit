"""把候选点连成出球轨迹：从片尾往回找画面上方远去的球，按近似匀速往回连，直到球速方向反转（击球）。"""
import numpy as np, glob, pathlib, json
def link(z):
    n=int(z['n']); C=[z['cand'][z['cand'][:,0]==i][:,1:] for i in range(n)]; best=None; bs=0
    for e in range(n-1,n-25,-1):
        for a in C[e]:
            if a[1]>420: continue
            for b in C[e-1]:
                v=a[:2]-b[:2]
                if not(-28<v[1]<-2.5 and abs(v[0])<40): continue
                tr={e:a,e-1:b}; vel=-v; last=b[:2]; miss=0; k=e-2; acc=np.zeros(2)
                while k>=0 and miss<4:
                    pr=last+(vel+acc)*(miss+1); g=6+.35*np.hypot(*vel)*(miss+1); c=C[k]
                    if len(c):
                        d=np.hypot(*(c[:,:2]-pr).T); j=int(d.argmin())
                        if d[j]<min(g,16+.12*np.hypot(*vel)) and c[j,1]>last[1]-1.5 and np.hypot(*(c[j,:2]-last))<95*(miss+1):
                            nv=(c[j,:2]-last)/(miss+1); acc=.5*acc+.5*np.clip(nv-vel,-6,6)
                            vel=nv; last=c[j,:2]; tr[k]=c[j]; miss=0; k-=1; continue
                    miss+=1; k-=1
                y=[tr[q][1] for q in tr]; sc=(max(y)-min(y)) if len(tr)>=9 else 0
                if sc:
                    q=sorted(tr)[3:]; tt=np.array(q)-q[0]; rs=[np.abs(np.polyval(np.polyfit(tt,[tr[u][c] for u in q],4),tt)-[tr[u][c] for u in q]).max() for c in (0,1)]
                    if max(rs)>12: sc*=.2
                if best is None or sc>bs: best=tr; bs=sc
    if best is None: return np.zeros((0,4))
    ks=sorted(best); t=np.array([(k,*best[k][:3]) for k in ks])
    # 开头常粘上球拍：用后段四次曲线往前检查，偏离超过 6 px 的开头点去掉
    while len(t)>9:
        m=t[3:]; e=np.hypot(*[np.polyval(np.polyfit(m[:,0]-m[0,0],m[:,c],4),t[:3,0]-m[0,0])-t[:3,c] for c in (1,2)])
        if e[2]>6: t=t[3:]
        elif e[1]>9: t=t[2:]
        elif e[0]>14: t=t[1:]
        else: break
    return t
if __name__=='__main__':
    out={}
    for f in sorted(glob.glob('trk/O*.npz')):
        z=np.load(f); t=link(z); out[pathlib.Path(f).stem]=t.tolist(); print(pathlib.Path(f).stem,'n',int(z['n']),'track',int(t[0,0]),'-',int(t[-1,0]),'pts',len(t),'first',t[0,1:3].round(0),'last',t[-1,1:3].round(0),'max step',np.hypot(*np.diff(t[:,1:3],axis=0).T).max().round(0))
    json.dump(out,open('tracks.json','w'))
