"""和尺量落点比。只在预测全部写完之后运行。"""
import json,csv,numpy as np,pathlib
D=pathlib.Path(__file__).parent/'data'; P=json.load(open(D/'pred.json')); L={}
for f,k,s in ((D/'landing_straight.csv','OST',-1),(D/'landing_crosscourt.csv','OCT',1)):
    for r in list(csv.reader(open(f)))[1:]:
        if len(r)==3: L[f'{k}{int(r[0]):02d}']=np.array([23.77-float(r[2]),s*(5.485-float(r[1]))])
def main():
    E=[]
    for n in P:
        e=np.array(P[n]['land'])-L[n]; E.append(e); print(n,'预测',np.round(P[n]['land'],2),'尺量',L[n].round(2),'差',e.round(2),round(float(np.hypot(*e)),2))
    E=np.array(E); N=list(P); d=np.hypot(*E.T)
    def s(m,t): print(t,'n',m.sum(),'中位 %.2f 均方根 %.2f 九成 %.2f | 纵向 偏 %.2f 散 %.2f | 横向 偏 %.2f 散 %.2f'%(np.median(d[m]),np.sqrt(np.mean(d[m]**2)),np.quantile(d[m],.9),*[v for c in (0,1) for v in (E[m,c].mean(),E[m,c].std())]))
    hi=np.array([(n[:3]=='OCT' and int(n[3:])<=10) or (n[:3]=='OST' and int(n[3:])<=9) for n in N]); s(hi|~hi,'全部'); s(hi,'高机位9.8m'); s(~hi,'低机位7.1m'); st=np.array([n[:3]=='OST' for n in N]); s(st,'直线'); s(~st,'斜线')
    X=np.array([[*P[n]['land'],*L[n]] for n in N]); print('相关 纵',np.corrcoef(X[:,0],X[:,2])[0,1],'横(直/斜)',np.corrcoef(X[st,1],X[st,3])[0,1],np.corrcoef(X[~st,1],X[~st,3])[0,1])
    print('永远猜平均落点（分直线斜线）的误差: 中位 %.2f 均方根 %.2f'%(lambda q:(np.median(q),np.sqrt(np.mean(q**2))))(np.concatenate([np.hypot(*(X[m,2:]-X[m,2:].mean(0)).T) for m in (st,~st)])))
if __name__=='__main__': main()
